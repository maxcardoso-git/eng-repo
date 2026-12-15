"""Admin do método (escopo `administrar`): os grafos dos ritos, o caminho de cada rito, o texto do
método que os nós de IA leem e as propostas de mudança nele.

O fluxo do rito continua sendo código — o admin mostra o grafo como ele é, tirado do próprio
LangGraph, e classifica cada passo pelo código do nó (chama a IA com qual agente, espera alguém,
ou é regra). O que se edita é o conteúdo: o `SKILL.md` de cada agente, a constituição e `comum/`.
Toda edição é uma proposta; quem aprova não é quem propôs, e a aprovada vira um ramo no git.
"""

# Sem `from __future__ import annotations`, como em app.py: o FastAPI lê as anotações das rotas
# (a dependência `administrar` vem de criar_app).
import difflib
import hashlib
import inspect
import re
from collections.abc import Callable
from dataclasses import asdict, dataclass, fields
from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Any, Literal

from fastapi import Body, FastAPI, HTTPException
from fastapi.responses import PlainTextResponse

from prumo_motor.api.publicacao import (
    PublicacaoRecusada,
    publicar,
    ramo_da_proposta,
)
from prumo_motor.api.registro import PropostaMetodo
from prumo_motor.biblioteca.modelo import _MOTIVADORES_VAGOS, normalizar
from prumo_motor.dominio.limiares import Limiares
from prumo_motor.dominio.ritos import Agente
from prumo_motor.grafos import ciclo_de_controle, encerramento, entrada, pedido_fora_da_base
from prumo_motor.grafos.rito import EntradaRecusada

if TYPE_CHECKING:
    from prumo_motor.api.app import Componentes
    from prumo_motor.api.autenticacao import Principal

CorpoNova = Annotated[dict[str, str], Body()]
CorpoMotivo = Annotated[dict[str, str] | None, Body()]

# --- grafos ------------------------------------------------------------------------------------

RITOS: dict[str, tuple[str, Callable[..., Any]]] = {
    "entrada": ("Rito de entrada — Abertura e Assunção", entrada.construir_grafo),
    "pedido": ("Pedido fora da base", pedido_fora_da_base.construir_grafo),
    "controle": ("Ciclo de controle — G3", ciclo_de_controle.construir_grafo),
    "encerramento": ("Encerramento — G4", encerramento.construir_grafo),
}

# O que cada passo faz, em uma linha, para quem lê o grafo. Um teste exige que todo nó tenha.
RESUMO_DO_PASSO: dict[str, str] = {
    "catalogar_fontes": "Cataloga cada fonte entregue (FON) e separa o que se leu do ilegível.",
    "ler_pedido": "Lê o pedido como chegou: necessidade, dor e para quem — o que não está "
    "escrito fica como hipótese.",
    "levantar_evidencias": "Procura nas fontes os fatos que decidem entre Abertura e Assunção, "
    "com o trecho de cada um.",
    "confirmar_rito": "Sem fato que decida, pergunta com hipótese; fonte nova reabre a evidência.",
    "levantar_mandato": "Extrai das fontes mandato, alçada, teto e marcos, citando o trecho.",
    "mapear_riscos": "Mapeia riscos novos com probabilidade, impacto e reserva (EMV).",
    "analisar": "Monta a análise e o checklist do portão a partir do que foi conferido.",
    "publicar_acervo": "Publica na biblioteca os artefatos do rito, com cabeçalho e bases.",
    "avaliar_portao": "Avalia o portão (G0 ou GA) item a item e chega à recomendação.",
    "montar_resposta": "Escreve a resposta do escritório: leitura, análise e a decisão pedida.",
    "decidir": "Espera a decisão nominal de quem tem alçada (Art. 2) e confere a resposta.",
    "registrar_decisao": "Registra a decisão em ata (GOV), com quem decidiu e quem registrou.",
    "enquadrar": "Separa necessidade de solução embutida antes de qualquer estimativa.",
    "exigir_estimativa": "Sem estimativa de quem executa, pergunta — o escritório não estima.",
    "consultar_base": "Confere na EAP e no registro de riscos se o pedido já está na base.",
    "classificar": "Classifica pela regra das três caixas (Art. 5) e calcula o custo total.",
    "alternativas": "Propõe alternativas com efeito em custo e prazo e recomenda uma.",
    "publicar_analise": "Publica a análise (CUS) e os riscos criados pelo pedido (RIS).",
    "coletar_periodo": "Reúne o período: pendências do acervo e o registro de riscos vigente; a "
    "medição, a série e a linha de base chegam no retrato tirado ao abrir.",
    "varrer_acervo": "Roda a varredura de saúde da biblioteca — o único momento recorrente do "
    "projeto.",
    "avaliar_g3": "Avalia custo, risco, prazo, escopo e mudanças pelos limiares do G3 e chega ao "
    "veredito (custo e risco 🔴 seguram: Art. 5).",
    "publicar_parecer": "Publica o parecer do G3 (GOV), no mesmo formato a cada ciclo.",
    "coletar_encerramento": "Reúne as pendências abertas; o retrato final (medição, base, "
    "entregas, marcos, riscos, reserva) chega tirado do registro ao abrir.",
    "avaliar_g4": "Confere o checklist do G4 item a item; sem revisão de benefício, não encerra.",
    "publicar_relatorio": "Publica o relatório final (ENC): escopo, prazo, custo real × base, "
    "riscos residuais, benefício, lições.",
    "encaminhar": "Abre as pendências da decisão — ressalvas, corte, nova linha de base, riscos "
    "materializados — com dono e prazo (Art. 9).",
}

_CHAMADA_IA = re.compile(r"chamar_agente\(\s*\w+\s*,\s*Agente\.([A-Z_]+)")
_AGENTE = re.compile(r"Agente\.([A-Z_]+)")


def _fonte_do_no(no: Any) -> str:
    funcao = getattr(no.data, "func", None) or getattr(no.data, "afunc", None)
    try:
        return inspect.getsource(funcao) if funcao else ""
    except (OSError, TypeError):
        return ""


@cache
def estrutura(tipo: str) -> dict[str, Any]:
    """Nós e arestas do grafo compilado, com o tipo de cada passo lido do código do nó."""
    if tipo not in RITOS:
        raise KeyError(tipo)
    nome, construir = RITOS[tipo]
    grafo = construir(None, None).get_graph()
    nos = []
    for id_, no in grafo.nodes.items():
        if id_ in ("__start__", "__end__"):
            nos.append({"id": id_, "tipo": "inicio" if id_ == "__start__" else "fim"})
            continue
        fonte = _fonte_do_no(no)
        chamados = sorted({Agente[a].value for a in _CHAMADA_IA.findall(fonte)})
        citados = sorted({Agente[a].value for a in _AGENTE.findall(fonte)} - set(chamados))
        tipo_no = "ia" if chamados else ("pausa" if "interrupt(" in fonte else "codigo")
        nos.append(
            {
                "id": id_,
                "tipo": tipo_no,
                "agentes": chamados,
                "autores": citados,
                "resumo": RESUMO_DO_PASSO.get(id_, ""),
            }
        )
    arestas = [
        {"origem": a.source, "destino": a.target, "condicional": bool(a.conditional)}
        for a in grafo.edges
    ]
    return {"tipo": tipo, "nome": nome, "nos": nos, "arestas": arestas}


# --- o texto do método --------------------------------------------------------------------------


def _sha(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def arquivos_do_metodo(raiz: Path) -> list[dict[str, str]]:
    """O que o admin pode ler e propor mudar: a constituição, o SKILL.md de cada agente e comum/."""
    candidatos = [raiz / "CONSTITUICAO.md"]
    candidatos += sorted(raiz.glob("prumo-*/SKILL.md"))
    candidatos += sorted((raiz / "comum").glob("*.md"))
    saida = []
    for c in candidatos:
        if not c.is_file():
            continue
        rel = c.relative_to(raiz).as_posix()
        grupo = "constituicao" if rel == "CONSTITUICAO.md" else rel.split("/")[0]
        saida.append(
            {
                "arquivo": rel,
                "grupo": "agente" if grupo.startswith("prumo-") else grupo,
                "agente": grupo if grupo.startswith("prumo-") else "",
                "sha256": _sha(c.read_text(encoding="utf-8")),
            }
        )
    return saida


def ler_arquivo(raiz: Path, arquivo: str) -> str:
    """Só lê o que `arquivos_do_metodo` lista: nada de caminho de fora do método."""
    if arquivo not in {a["arquivo"] for a in arquivos_do_metodo(raiz)}:
        raise KeyError(arquivo)
    return (raiz / arquivo).read_text(encoding="utf-8")


def limiares() -> list[dict[str, Any]]:
    padrao = Limiares()
    return [
        {
            "nome": f.name,
            "valor": getattr(padrao, f.name).valor,
            "origem": getattr(padrao, f.name).origem.value,
        }
        for f in fields(padrao)
    ]


FONTE_DOS_LIMIARES = "comum/glossario-e-convencoes.md"


# --- propostas ----------------------------------------------------------------------------------

TAMANHO_MAXIMO = 300_000


def diff(arquivo: str, antes: str, depois: str) -> str:
    """Diff unificado no formato do git (aplica com `git apply`)."""
    linhas = difflib.unified_diff(
        antes.splitlines(keepends=True),
        depois.splitlines(keepends=True),
        fromfile=f"a/{arquivo}",
        tofile=f"b/{arquivo}",
    )
    corpo = "".join(linhas)
    return f"diff --git a/{arquivo} b/{arquivo}\n{corpo}" if corpo else ""


def _mesma_pessoa(p: PropostaMetodo, quem: "Principal") -> bool:
    return p.autor_id == quem.id or normalizar(p.autor) == normalizar(quem.nome)


def proposta_json(p: PropostaMetodo, raiz: Path, com_diff: bool = False) -> dict[str, Any]:
    d = {
        k: (v.isoformat() if hasattr(v, "isoformat") else v)
        for k, v in asdict(p).items()
        if k not in ("base", "texto")
    }
    try:
        atual = _sha(ler_arquivo(raiz, p.arquivo))
    except KeyError:
        atual = None
    d["desatualizada"] = p.estado in ("aberta", "aprovada") and atual != p.base_sha256
    if com_diff:
        d["diff"] = diff(p.arquivo, p.base, p.texto)
    return d


@dataclass(frozen=True)
class NovaProposta:
    arquivo: str
    base_sha256: str
    texto: str
    motivo: str


def validar_nova(raiz: Path, n: NovaProposta) -> tuple[str, list[str]]:
    problemas: list[str] = []
    try:
        atual = ler_arquivo(raiz, n.arquivo)
    except KeyError:
        raise EntradaRecusada([f"arquivo: {n.arquivo} não é um arquivo do método"]) from None
    if _sha(atual) != n.base_sha256:
        raise HTTPException(
            409, f"{n.arquivo} mudou desde que você abriu — recarregue e refaça a proposta"
        )
    texto = n.texto.replace("\r\n", "\n")
    motivo = " ".join(n.motivo.split())
    if texto == atual:
        problemas.append("texto: igual ao arquivo atual — não há o que propor")
    if not texto.strip():
        problemas.append("texto: vazio — apagar o arquivo não é proposta de conteúdo")
    if len(texto) > TAMANHO_MAXIMO:
        problemas.append(f"texto: acima de {TAMANHO_MAXIMO} caracteres")
    if len(motivo) < 10 or normalizar(motivo) in _MOTIVADORES_VAGOS:
        problemas.append(
            'motivo: diga o que muda e por quê — "atualização" ou "ajuste" não é motivo (§5)'
        )
    return atual, problemas


# --- rotas --------------------------------------------------------------------------------------


def rotas_admin(app: FastAPI, c: "Componentes", administrar: Any) -> None:
    """Rotas em /admin, todas com o escopo `administrar` (o `administrar` é a dependência)."""

    @app.get("/admin/grafos")
    def listar_grafos(_: administrar) -> list[dict[str, Any]]:
        return [
            {"tipo": t, "nome": estrutura(t)["nome"], "passos": len(estrutura(t)["nos"]) - 2}
            for t in RITOS
        ]

    @app.get("/admin/grafos/{tipo}")
    def ver_grafo(tipo: str, _: administrar) -> dict[str, Any]:
        if tipo not in RITOS:
            raise HTTPException(404, f"rito {tipo} não tem grafo no motor")
        return estrutura(tipo)

    @app.get("/admin/ritos/{rito_id}/caminho")
    def caminho(rito_id: str, _: administrar) -> dict[str, Any]:
        return c.execucao.caminho(rito_id)

    @app.get("/admin/metodo")
    def listar_metodo(_: administrar) -> dict[str, Any]:
        return {
            "arquivos": arquivos_do_metodo(c.metodo),
            "limiares": limiares(),
            "fonte_dos_limiares": FONTE_DOS_LIMIARES,
            "publicacao": "git" if c.git else "patch",
        }

    @app.get("/admin/metodo/{arquivo:path}")
    def ver_arquivo(arquivo: str, _: administrar) -> dict[str, Any]:
        try:
            texto = ler_arquivo(c.metodo, arquivo)
        except KeyError:
            raise HTTPException(404, f"{arquivo} não é um arquivo do método") from None
        return {"arquivo": arquivo, "sha256": _sha(texto), "conteudo": texto}

    @app.get("/admin/propostas")
    def listar_propostas(_: administrar, arquivo: str | None = None) -> list[dict[str, Any]]:
        return [proposta_json(p, c.metodo) for p in reversed(c.registro.propostas(arquivo))]

    def _proposta(id_: int) -> PropostaMetodo:
        p = c.registro.proposta(id_)
        if p is None:
            raise HTTPException(404, f"proposta {id_} não existe")
        return p

    @app.get("/admin/propostas/{id_}")
    def ver_proposta(id_: int, _: administrar) -> dict[str, Any]:
        return proposta_json(_proposta(id_), c.metodo, com_diff=True)

    @app.get("/admin/propostas/{id_}/patch", response_class=PlainTextResponse)
    def patch(id_: int, _: administrar) -> PlainTextResponse:
        p = _proposta(id_)
        return PlainTextResponse(
            diff(p.arquivo, p.base, p.texto),
            media_type="text/x-diff",
            headers={
                "content-disposition": f'attachment; filename="{ramo_da_proposta(id_)[7:]}.patch"'
            },
        )

    @app.post("/admin/propostas", status_code=201)
    def propor(corpo: CorpoNova, quem: administrar) -> dict[str, Any]:
        n = NovaProposta(**corpo)
        base, problemas = validar_nova(c.metodo, n)
        if problemas:
            raise EntradaRecusada(problemas)
        p = c.registro.gravar_proposta(
            PropostaMetodo(
                arquivo=n.arquivo,
                base_sha256=n.base_sha256,
                base=base,
                texto=n.texto.replace("\r\n", "\n"),
                motivo=" ".join(n.motivo.split()),
                autor=quem.nome,
                autor_id=quem.id,
                criado_em=c.agora(),
            )
        )
        return proposta_json(p, c.metodo, com_diff=True)

    def _decidir(
        id_: int, estado: Literal["aprovada", "recusada"], motivo: str | None, quem: "Principal"
    ) -> dict[str, Any]:
        p = _proposta(id_)
        if p.estado != "aberta":
            raise HTTPException(409, f"proposta {id_} já está {p.estado}")
        if _mesma_pessoa(p, quem):
            raise EntradaRecusada(
                ["quem propôs não aprova nem recusa a própria proposta: revisão independente"]
            )
        if estado == "recusada" and not (motivo or "").strip():
            raise EntradaRecusada(["motivo: recusa sem motivo não ensina nada a quem propôs"])
        if estado == "aprovada" and proposta_json(p, c.metodo)["desatualizada"]:
            raise HTTPException(
                409,
                f"{p.arquivo} mudou depois da proposta {id_} — recuse e proponha de novo "
                "sobre a versão atual",
            )
        decidida = c.registro.decidir_proposta(
            id_, estado, quem.nome, quem.id, c.agora(), (motivo or "").strip() or None
        )
        if decidida is None:
            raise HTTPException(409, f"proposta {id_} já foi decidida")
        return proposta_json(decidida, c.metodo, com_diff=True)

    @app.post("/admin/propostas/{id_}/aprovar")
    def aprovar(id_: int, quem: administrar, corpo: CorpoMotivo = None) -> dict[str, Any]:
        return _decidir(id_, "aprovada", (corpo or {}).get("motivo"), quem)

    @app.post("/admin/propostas/{id_}/recusar")
    def recusar(id_: int, quem: administrar, corpo: CorpoMotivo = None) -> dict[str, Any]:
        return _decidir(id_, "recusada", (corpo or {}).get("motivo"), quem)

    @app.post("/admin/propostas/{id_}/publicar")
    def publicar_no_git(id_: int, _: administrar) -> dict[str, Any]:
        p = _proposta(id_)
        if c.git is None:
            raise HTTPException(
                409,
                "publicação no git não configurada neste servidor (PRUMO_GIT_REMOTO) — "
                "baixe o patch e aplique no repositório",
            )
        if p.estado != "aprovada":
            raise HTTPException(409, f"proposta {id_} está {p.estado}: só se publica aprovada")
        try:
            ramo, commit = publicar(c.git, p)
        except PublicacaoRecusada as e:
            raise HTTPException(409, str(e)) from e
        publicada = c.registro.publicar_proposta(id_, ramo, commit, c.agora())
        if publicada is None:
            raise HTTPException(409, f"proposta {id_} mudou de estado durante a publicação")
        return proposta_json(publicada, c.metodo)
