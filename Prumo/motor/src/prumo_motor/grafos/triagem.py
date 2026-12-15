"""Triagem do pedido em texto livre (prumo-orquestrador): a IA propõe, a pessoa confirma.

A IA classifica o pedido num conjunto fechado — os gatilhos da tabela de ritos (AGENTS.md §3) — e
cita o trecho do pedido que o caracteriza. Extrai do texto e dos arquivos só o que está escrito
neles (nome do projeto, GP, solicitante; nome, precedência e data de cada fonte), cada valor com o
trecho de onde saiu. O código decide o resto:

- projeto fora do escritório → rito de entrada; Abertura ou Assunção, o próprio rito escolhe por
  evidência (AGENTS.md §1);
- projeto no escritório e gatilho "Pedido fora da base" → Pedido fora da base, com as referências
  do catálogo já escolhidas e os números da medição em branco, para quem tem a fonte;
- outro gatilho → o motor ainda não roda esse rito: a proposta diz qual é e aponta o plugin.

Campo que a IA não achou fica vazio e entra no que falta. Valor proposto com trecho que não confere
volta como problema (segunda chance da IA) — nada é preenchido por suposição (Art. 9). A proposta
é rascunho: nada começa sem a pessoa revisar e confirmar o formulário.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from functools import partial
from typing import Any, Literal

from pydantic import BaseModel, Field

from prumo_motor.biblioteca.armazem import ProjetoInexistente
from prumo_motor.biblioteca.modelo import RE_SLUG, Acervo, normalizar
from prumo_motor.biblioteca.servico import Biblioteca
from prumo_motor.dominio.ritos import Agente
from prumo_motor.dominio.roteamento import escolher_agente
from prumo_motor.grafos.comum import chamar_agente, slug_do_titulo, trecho_ancorado
from prumo_motor.grafos.entrada_esquemas import RotuloPrecedencia
from prumo_motor.grafos.esquemas import _nome_de_pessoa
from prumo_motor.grafos.evidencia import data_confere
from prumo_motor.grafos.pedido_fora_da_base import TEMA_DAS_REFS
from prumo_motor.ia.adaptador import IA

NO = "triagem"
PRAZO_SUGERIDO_DIAS = 14
LIMITE_POR_ARQUIVO = 60_000
"""Caracteres de cada arquivo que a triagem lê: basta para nome, data e natureza do documento."""

Gatilho = Literal[
    "Abertura ou Assunção",
    "Qualificação",
    "Pedido fora da base",
    "Ciclo de controle",
    "Incidente",
    "Encerramento",
    "nenhum",
]
GATILHOS: dict[str, str] = {
    "Abertura ou Assunção": "projeto novo, ou já em operação, que ainda não está no escritório",
    "Qualificação": "kickoff aprovado; antes de autorizar desenvolvimento",
    "Pedido fora da base": 'feature extra, scope creep, "só mais uma tela"',
    "Ciclo de controle": "cadência de status, comitê, fim de período",
    "Incidente": "algo deu errado; questão materializada",
    "Encerramento": "fim de fase ou de projeto",
    "nenhum": "não é demanda de gerenciamento de projeto, ou não cabe em rito",
}
AgenteCurto = Literal[
    "iniciacao",
    "qualificacao",
    "planejamento",
    "custos",
    "riscos",
    "controle",
    "gates",
    "resolucao",
    "curador",
]
RITO_DO_MOTOR = {"Abertura ou Assunção": "entrada", "Pedido fora da base": "pedido"}


# --- saída da IA ------------------------------------------------------------------------------


class DoTexto(BaseModel):
    valor: str = Field(description="o valor, como está escrito")
    trecho: str = Field(description="trecho literal do pedido ou do arquivo em que o valor aparece")


class FonteProposta(BaseModel):
    arquivo_id: str = Field(description="o id do arquivo, como veio no atributo id")
    nome: str = Field(
        description="como o documento se chama: 'Contrato 112/2025', 'Ata do kickoff'"
    )
    precedencia: RotuloPrecedencia = Field(description="a natureza do documento")
    data_documento: date | None = Field(
        default=None, description="assinatura, envio ou emissão; null se o arquivo não diz"
    )
    data_trecho: str | None = Field(
        default=None, description="trecho literal do arquivo em que a data aparece"
    )


class Triagem(BaseModel):
    gatilho: Gatilho = Field(description="o gatilho da tabela de ritos que o pedido aciona")
    trecho_gatilho: str | None = Field(
        default=None, description="trecho literal do pedido que caracteriza o gatilho"
    )
    agentes: list[AgenteCurto] = Field(
        default_factory=list, description="agentes que o pedido aciona (tabela de roteamento)"
    )
    solucao_embutida: bool = Field(
        default=False, description="o pedido já traz a solução dentro (Art. 7)"
    )
    nome_projeto: DoTexto | None = None
    gp: DoTexto | None = Field(default=None, description="gerente do projeto, se o texto nomeia")
    solicitante: DoTexto | None = Field(default=None, description="quem pede, se o texto nomeia")
    fontes: list[FonteProposta] = Field(default_factory=list)


@dataclass(frozen=True)
class Arquivo:
    id: str
    nome_arquivo: str
    conteudo: str | None
    motivo: str | None = None


def _no(campo: str, valor: DoTexto | None, textos: list[str]) -> list[str]:
    if valor is None:
        return []
    p = []
    if not any(trecho_ancorado(valor.trecho, t) for t in textos):
        p.append(f"{campo}: o trecho citado não está no pedido nem nos arquivos — copie-o literal")
    elif normalizar(valor.valor) not in normalizar(valor.trecho):
        p.append(f"{campo}: o valor '{valor.valor}' não aparece no trecho citado")
    return p


def validar_triagem(t: Triagem, texto: str, arquivos: list[Arquivo]) -> list[str]:
    legiveis = {a.id: a.conteudo for a in arquivos if a.conteudo}
    textos = [texto, *legiveis.values()]
    p: list[str] = []
    if t.gatilho != "nenhum" and not trecho_ancorado(t.trecho_gatilho, texto):
        p.append("trecho_gatilho: cite, literal, o trecho do pedido que caracteriza o gatilho")
    for campo in ("nome_projeto", "gp", "solicitante"):
        p += _no(campo, getattr(t, campo), textos)
    for campo in ("gp", "solicitante"):
        valor = getattr(t, campo)
        if valor is not None:
            try:
                _nome_de_pessoa(valor.valor, campo)
            except ValueError as e:
                p.append(str(e))
    vistos = set()
    for f in t.fontes:
        if f.arquivo_id not in legiveis:
            p.append(f"fonte {f.arquivo_id}: não é um dos arquivos legíveis enviados")
            continue
        vistos.add(f.arquivo_id)
        if f.data_documento is not None and not (
            trecho_ancorado(f.data_trecho, legiveis[f.arquivo_id])
            and data_confere(f.data_documento, f.data_trecho or "")
        ):
            p.append(
                f"fonte {f.arquivo_id}: a data {f.data_documento} precisa de trecho literal do "
                "arquivo em que ela aparece — ou null"
            )
    faltam = sorted(set(legiveis) - vistos)
    if faltam:
        p.append(f"fontes: proponha nome e precedência também para {', '.join(faltam)}")
    return p


def _arquivos(arquivos: list[Arquivo]) -> str:
    partes = []
    for a in arquivos:
        if a.conteudo is None:
            partes.append(
                f'<arquivo id="{a.id}" nome_arquivo="{a.nome_arquivo}" legivel="nao">'
                f"{a.motivo}</arquivo>"
            )
            continue
        corpo = a.conteudo[:LIMITE_POR_ARQUIVO]
        corte = (
            "\n[… arquivo cortado para a triagem]" if len(a.conteudo) > LIMITE_POR_ARQUIVO else ""
        )
        partes.append(
            f'<arquivo id="{a.id}" nome_arquivo="{a.nome_arquivo}" legivel="sim">\n'
            f"{corpo}{corte}\n</arquivo>"
        )
    return "\n\n".join(partes) or "(nenhum arquivo)"


def pedido_triagem(texto: str, arquivos: list[Arquivo], projeto: str | None) -> str:
    gatilhos = "\n".join(f"- {g}: {d}" for g, d in GATILHOS.items())
    onde = (
        f"O pedido chegou dentro do projeto '{projeto}', que já está no escritório."
        if projeto
        else "O pedido chegou sem projeto escolhido."
    )
    return f"""Triagem de um pedido que chegou ao escritório em texto livre. {onde}

Classifique o pedido em um destes gatilhos (tabela de ritos):
{gatilhos}

Regras:
- Cite em trecho_gatilho, literal, o trecho do pedido que caracteriza o gatilho.
- Em agentes, os agentes que o pedido aciona pela tabela de roteamento; solucao_embutida se o
  pedido já traz a solução (Art. 7).
- nome_projeto, gp e solicitante só se o pedido ou um arquivo os nomeia; cada um com o trecho
  literal. Não deduza: o que não está escrito fica null.
- Para cada arquivo legível, proponha nome (como o documento se chama) e precedência; a data só
  com o trecho literal em que aparece. Arquivo ilegível não entra em fontes.

<pedido>
{texto}
</pedido>

<arquivos>
{_arquivos(arquivos)}
</arquivos>"""


# --- proposta (código) --------------------------------------------------------------------------


def _vigentes_por_tema(acervo: Acervo) -> dict[str, list[dict[str, str]]]:
    candidatos: dict[str, list[dict[str, str]]] = {}
    for campo, tema in TEMA_DAS_REFS.items():
        artefatos = [a for a in acervo.vigentes() if a.tema is tema]
        artefatos.sort(key=lambda a: (a.ultima.data_inclusao, a.id), reverse=True)
        candidatos[campo] = [
            {"ref": str(a.ultima.ref), "documento": a.documento, "estado": a.estado.value}
            for a in artefatos
        ]
    return candidatos


def triar(
    bib: Biblioteca,
    ia: IA,
    texto: str,
    arquivos: list[Arquivo],
    projeto: str | None,
    quem: str,
) -> dict[str, Any]:
    """A proposta para a pessoa revisar: rito, rascunho da entrada, o que falta e a chamada à IA."""
    acervo = None
    if projeto:
        try:
            acervo = bib.acervo(projeto)
        except ProjetoInexistente:
            raise ValueError(f"projeto '{projeto}' não existe no escritório") from None
    t, chamada = chamar_agente(
        ia,
        Agente.ORQUESTRADOR,
        NO,
        Triagem,
        pedido_triagem(texto, arquivos, projeto),
        validar=partial(validar_triagem, texto=texto, arquivos=arquivos),
    )
    escolha = escolher_agente({Agente(f"prumo-{a}") for a in t.agentes}, t.solucao_embutida)
    base = {
        "gatilho": t.gatilho,
        "trecho_gatilho": t.trecho_gatilho,
        "agente": {"nome": escolha.agente.value, "motivo": escolha.motivo},
        "chamada": chamada,
    }
    if acervo is None:
        if t.gatilho == "nenhum":
            motivo = "Não identifiquei demanda de gerenciamento de projeto que caiba num rito."
            return {**base, "rito": None, "motivo": motivo, "entrada": None, "faltando": []}
        return {**base, **_proposta_entrada(bib, t, texto, arquivos, quem)}
    if t.gatilho == "Pedido fora da base":
        solicitante = t.solicitante.valor if t.solicitante else None
        return {**base, **_proposta_pedido(acervo, texto, solicitante)}
    motivo = (
        f"'{acervo.projeto.nome}' já está no escritório: rito de entrada não se repete."
        if t.gatilho == "Abertura ou Assunção"
        else "Não identifiquei demanda de gerenciamento de projeto que caiba num rito."
        if t.gatilho == "nenhum"
        else f"O pedido aciona o rito {t.gatilho}, que o motor ainda não roda — use o plugin "
        "(/prumo:prumo-orquestrador) para ele."
    )
    return {**base, "rito": None, "motivo": motivo, "entrada": None, "faltando": []}


def rascunho_entrada(
    bib: Biblioteca, quem: str, texto: str = "", arquivos: list[Arquivo] | None = None
) -> dict[str, Any]:
    """O formulário do rito de entrada sem triagem: nada vem da IA."""
    return {"gatilho": None, **_proposta_entrada(bib, None, texto, arquivos or [], quem)}


def rascunho_pedido(bib: Biblioteca, projeto: str, texto: str = "") -> dict[str, Any]:
    """O formulário do Pedido fora da base sem triagem: referências do catálogo, números em
    branco."""
    return {"gatilho": None, **_proposta_pedido(bib.acervo(projeto), texto, None)}


def _proposta_entrada(
    bib: Biblioteca,
    t: Triagem | None,
    texto: str,
    arquivos: list[Arquivo],
    quem: str,
) -> dict[str, Any]:
    def valor(campo: str) -> str | None:
        v = getattr(t, campo) if t else None
        return v.valor if v else None

    motivo = "O projeto não está no escritório: começa pelo rito de entrada — Abertura ou "
    motivo += "Assunção, escolhida pelo próprio rito pela evidência das fontes (AGENTS.md §1)."
    if t and t.gatilho != "Abertura ou Assunção":
        motivo += (
            f" O pedido também aciona {t.gatilho}, que vem depois. Se o projeto já está no "
            "escritório, abra o pedido dentro dele."
        )
    nome = valor("nome_projeto")
    slug = slug_do_titulo(nome) if nome else None
    faltando = []
    if slug and not RE_SLUG.match(slug):
        slug = None
    if slug and slug in {p.slug for p in bib.projetos()}:
        faltando.append(
            f"projeto: já existe um projeto '{slug}' no escritório — escolha outro slug"
        )
    origem = f"enviado por {quem} pela web"
    propostas = {f.arquivo_id: f for f in t.fontes} if t else {}
    fontes, ilegiveis = [], []
    for a in arquivos:
        if a.conteudo is None:
            ilegiveis.append(
                {
                    "arquivo_id": a.id,
                    "nome": a.nome_arquivo,
                    "precedencia": None,
                    "origem": origem,
                    "motivo": a.motivo,
                    "sustenta": None,
                }
            )
            faltando.append(f"{a.nome_arquivo}: ilegível ({a.motivo}) — diga o que ele sustenta")
            continue
        f = propostas.get(a.id)
        fontes.append(
            {
                "arquivo_id": a.id,
                "nome": f.nome if f else a.nome_arquivo,
                "precedencia": f.precedencia if f else None,
                "origem": origem,
                "data_documento": f.data_documento.isoformat() if f and f.data_documento else None,
            }
        )
    entrada = {
        "projeto": slug,
        "nome_projeto": nome,
        "gp": valor("gp"),
        "pedido": texto,
        "solicitante": valor("solicitante"),
        "fontes": fontes,
        "fontes_ilegiveis": ilegiveis,
        "fontes_declaradas": [],
        "marco_proposto": None,
        "revisor_independente": None,
        "prazo_lacunas": (bib.hoje() + timedelta(days=PRAZO_SUGERIDO_DIAS)).isoformat(),
        "classificacao": "Confidencial — cliente",
    }
    for campo, rotulo in (
        ("nome_projeto", "nome do projeto"),
        ("projeto", "slug do projeto"),
        ("gp", "gerente do projeto"),
        ("solicitante", "solicitante"),
        ("pedido", "pedido"),
    ):
        if not entrada[campo]:
            faltando.append(f"{rotulo}: o pedido não diz" if t else f"{rotulo}: preencha")
    if not fontes:
        faltando.append("fontes: sem arquivo legível, o rito não tem do que tirar evidência")
    faltando += [f"{x['nome']}: precedência" for x in fontes if not x["precedencia"]]
    return {
        "rito": "entrada",
        "motivo": motivo,
        "entrada": entrada,
        "faltando": faltando,
        "sugeridos": ["prazo_lacunas", "classificacao"],
    }


def _proposta_pedido(acervo: Acervo, texto: str, solicitante: str | None) -> dict[str, Any]:
    candidatos = _vigentes_por_tema(acervo)
    contexto: dict[str, Any] = {
        "gp": acervo.projeto.curador,
        "alcada": None,
        **{campo: (c[0]["ref"] if c else None) for campo, c in candidatos.items()},
        "medicao": {"vp": None, "va": None, "cr": None, "ont": None},
        "serie_idc": [],
        "vp_restante_periodo": None,
        "comprometido_periodo": None,
        "contingencia_disponivel_com_dono": 0,
        "classificacao": "Confidencial — cliente",
    }
    faltando = [
        f"{campo}: nenhum artefato vigente do tema" for campo, c in candidatos.items() if not c
    ]
    faltando += [
        "alçada: quem decide (CCB, patrocinador), com a fonte",
        "medição do período (VP, VA, CR, ONT), série do IDC, VP restante e comprometido: do "
        "status do período, que é a fonte desses números",
    ]
    if not solicitante:
        faltando.append("solicitante: quem pede")
    if not texto:
        faltando.append("pedido: o pedido, como chegou")
    return {
        "rito": "pedido",
        "motivo": "Pedido fora da base no projeto: custos → riscos → gates, até a decisão de quem "
        "tem alçada.",
        "entrada": {
            "projeto": acervo.projeto.slug,
            "pedido": texto,
            "solicitante": solicitante,
            "contexto": contexto,
            "estimativa": None,
        },
        "candidatos": candidatos,
        "faltando": faltando,
        "sugeridos": [],
    }
