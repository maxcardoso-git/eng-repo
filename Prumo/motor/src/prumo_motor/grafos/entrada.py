"""Ritos de entrada — Abertura (→ G0) e Assunção (→ GA) — `ritos.md` §1–2, num grafo só.

A sequência é a mesma nos dois (curador → iniciação → riscos → custos → gates); muda o conteúdo.
O rito não é escolhido por quem pede: é escolhido por evidência (AGENTS.md §1)::

    catalogar_fontes ─▶ ler_pedido (IA) ─▶ levantar_evidencias (IA + trechos conferidos)
      ─┬─ evidência decide ──────────────────────────────────────────────┐
       └─▶ confirmar_rito ⟲ interrupção ─┬─ fonte nova ─▶ catalogar_fontes │
                                          └─ escolha de quem sabe ────────┤
    ─▶ levantar_mandato (IA + trechos) ─▶ mapear_riscos (IA + tabelas §5) ─▶ analisar
    ─▶ publicar_acervo ─▶ avaliar_portao ─▶ montar_resposta ─▶ decidir ⟲ ─▶ registrar_decisao

A IA lê as fontes e cita; o código confere cada trecho na fonte e cada número ou data dentro do
trecho. O que não confere não entra como fato. O checklist do portão é avaliado por código, com o
texto do método (`dominio/portoes.py`). Quem decide o portão é o patrocinador — no GA, ele também
fixa a data do marco.
"""

from __future__ import annotations

import operator
import uuid
from collections.abc import Callable
from datetime import date
from functools import partial
from typing import Annotated, Any, TypedDict

import pydantic
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from prumo_motor.biblioteca.armazem import ProjetoInexistente
from prumo_motor.biblioteca.modelo import (
    CategoriaMotivador,
    Classificacao,
    Estado,
    Motivador,
    Precedencia,
    RefVersao,
    Tema,
    TipoPendencia,
    normalizar,
)
from prumo_motor.biblioteca.operacoes import (
    PENDENTE_A_DESIGNAR,
    PedidoPendencia,
    PedidoPublicacao,
)
from prumo_motor.biblioteca.servico import Biblioteca
from prumo_motor.dominio import riscos
from prumo_motor.dominio.gates import Veredito
from prumo_motor.dominio.limiares import Limiares
from prumo_motor.dominio.numero import Metrica, reais
from prumo_motor.dominio.portoes import (
    ITENS,
    TEXTO_VEREDITO,
    Atendimento,
    ItemAvaliado,
    avaliar_portao,
    farol_custo_g0,
    farol_custo_ga,
    farol_riscos_iniciais,
)
from prumo_motor.dominio.ritos import Agente, Gate
from prumo_motor.dominio.roteamento import (
    Acao,
    FatoExecucao,
    InicioProjeto,
    TipoFatoExecucao,
    escolher_rito_de_entrada,
)
from prumo_motor.grafos import entrada_texto as texto
from prumo_motor.grafos.comum import (
    abrir_pendencia_uma_vez,
    canonizar_fontes,
    catalogar_fonte_uma_vez,
    chamar_agente,
    json_do_modelo,
    publicar_uma_vez,
    slug_do_titulo,
    tipo_livre,
    trecho_ancorado,
)
from prumo_motor.grafos.entrada_esquemas import (
    Citado,
    ConfirmacaoRito,
    DecisaoPortao,
    Evidencias,
    Mandato,
    PedidoEntrada,
    RiscosIniciais,
    ValorCitado,
    validar_evidencias,
    validar_mandato,
    validar_riscos_iniciais,
)
from prumo_motor.grafos.esquemas import Leitura, validar_leitura
from prumo_motor.grafos.evidencia import data_confere, valor_confere
from prumo_motor.grafos.rito import (
    EntradaRecusada,
    PortaDoRito,
    Situacao,
    achado,
    metrica_json,
    problemas_pydantic,
)
from prumo_motor.ia.adaptador import IA


class EstadoEntrada(TypedDict, total=False):
    rito_id: str
    projeto: str
    projeto_nome: str
    data: str
    entrada: dict[str, Any]  # PedidoEntrada em JSON
    limiares: str
    fontes: dict[str, dict[str, Any]]  # nome → ref, precedência, origem
    fontes_novas: list[dict[str, Any]]
    declaradas: list[dict[str, Any]]
    leitura: dict[str, Any]
    evidencias: dict[str, Any]
    escolha: dict[str, Any]
    rito: str | None  # "abertura" | "assuncao"
    confirmacao: dict[str, Any] | None
    problemas_confirmacao: list[str]
    fato_declarado: bool
    mandato: dict[str, Any]
    t: dict[str, Any] | None
    riscos: list[dict[str, Any]]
    analise: dict[str, Any]
    pendencias: list[dict[str, Any]]
    publicados: dict[str, str]
    varredura: dict[str, Any]
    portao: dict[str, Any]
    resposta: str
    decisao: dict[str, Any] | None
    problemas_decisao: list[str]
    contraria: bool
    data_decisao: str
    ata: str
    resposta_final: str
    achados: Annotated[list[dict[str, Any]], operator.add]
    chamadas: Annotated[list[dict[str, Any]], operator.add]


GATE = {"abertura": Gate.G0, "assuncao": Gate.GA}
RITO_DO_DOMINIO = {"Abertura": "abertura", "Assunção": "assuncao"}
RECOMENDADA = {
    Veredito.PROSSEGUIR.name: "prosseguir",
    Veredito.COM_RESSALVAS.name: "prosseguir_com_ressalvas",
    Veredito.SEGURAR.name: "segurar",
}
PERGUNTA = {
    Gate.G0: "Podemos iniciar?",
    Gate.GA: "Podemos assumir a gestão deste projeto a partir de hoje — e com o quê, exatamente?",
}


def limiares(e: EstadoEntrada) -> Limiares:
    cal = e["entrada"].get("limiares")
    return Limiares().calibrar(cal["fonte"], **cal["valores"]) if cal else Limiares()


def _ok(c: dict[str, Any] | None) -> bool:
    return bool(c and c["ok"])


def _refs(*cs: dict[str, Any] | None) -> str:
    return ", ".join(sorted({f"`{c['ref']}`" for c in cs if _ok(c)}))


# Fonte declarada e não localizada já é a pendência do que ela sustenta: o inventário não abre
# outra para o mesmo ponto. Termos procurados na descrição e no "sustenta" da declarada.
COBERTURA_DECLARADA: dict[str, tuple[str, ...]] = {
    "custo_incorrido": ("custo incorrido", "consumo", "realizado"),
    "ont": ("valor global", "ont"),
    "mandato_vigente": ("mandato vigente", "aditivo", "contrato em vigor"),
    "escopo_remanescente": ("escopo remanescente",),
    "capacidade": ("capacidade", "cronograma"),
}
_VAZIAS = frozenset(
    {"com", "ate", "para", "por", "uma", "que", "sem", "dos", "das", "nao", "fonte"}
)


def _palavras(texto: str) -> set[str]:
    return {p for p in normalizar(texto).split() if len(p) > 2 and p not in _VAZIAS}


def declarada_que_cobre(chave: str, declaradas: list[dict[str, Any]]) -> int | None:
    """Número da pendência declarada que já cobre a lacuna `chave`, se houver."""
    for d in declaradas:
        alvo = f" {normalizar(d['descricao'] + ' ' + d['sustenta'])} "
        if any(f" {termo} " in alvo for termo in COBERTURA_DECLARADA.get(chave, ())):
            return d["pendencia"]
    return None


def declarada_repetida(descricao: str, declaradas: list[dict[str, Any]]) -> int | None:
    """Lacuna da IA que repete uma declarada — 60% das palavras da descrição dela, ao menos duas:
    a pendência já existe."""
    alvo = _palavras(descricao)
    for d in declaradas:
        delas = _palavras(d["descricao"])
        if len(delas) >= 2 and len(delas & alvo) >= 0.6 * len(delas):
            return d["pendencia"]
    return None


def construir_grafo(
    bib: Biblioteca, ia: IA, checkpointer: BaseCheckpointSaver | None = None
) -> Any:
    def conteudos(e: EstadoEntrada) -> dict[str, str]:
        acervo = bib.acervo(e["projeto"])
        lidos = {}
        for nome, f in e["fontes"].items():
            versao = acervo.versao(RefVersao.ler(f["ref"]))
            assert versao is not None, f"{f['ref']} catalogada no rito e sumiu"
            lidos[nome] = versao.conteudo
        return lidos

    def prazo(e: EstadoEntrada) -> str:
        return e["entrada"]["prazo_lacunas"]

    def gp(e: EstadoEntrada) -> str:
        return e["entrada"]["gp"]

    # -- curador ----------------------------------------------------------------------------

    def catalogar_fontes(e: EstadoEntrada) -> dict:
        ent, slug = e["entrada"], e["projeto"]
        fontes = dict(e.get("fontes") or {})
        for f in [*ent["fontes"], *(e.get("fontes_novas") or [])]:
            if f["nome"] in fontes:
                continue
            ref = catalogar_fonte_uma_vez(
                bib,
                slug,
                PedidoPublicacao(
                    documento=f["nome"],
                    motivador=Motivador(
                        CategoriaMotivador.SOLICITACAO,
                        f"fonte entregue para o rito de entrada por {f['origem']}",
                    ),
                    autor=f["origem"],
                    conteudo=f["conteudo"],
                    classificacao=Classificacao(ent["classificacao"]),
                    tema=Tema.FONTES,
                    tipo=tipo_livre(bib.acervo(slug), "fonte-" + slug_do_titulo(f["nome"])),
                    precedencia=Precedencia.do_rotulo(f["precedencia"]),
                    data_evento=(
                        date.fromisoformat(f["data_documento"]) if f.get("data_documento") else None
                    ),
                    solicitado_por=ent["gp"],
                ),
            )
            fontes[f["nome"]] = {
                "ref": str(ref),
                "precedencia": f["precedencia"],
                "origem": f["origem"],
            }
        declaradas = list(e.get("declaradas") or [])
        if not declaradas:
            for d in ent["fontes_declaradas"]:
                n = abrir_pendencia_uma_vez(
                    bib,
                    slug,
                    PedidoPendencia(
                        tipo=TipoPendencia.FONTE_DECLARADA,
                        descricao=f"{d['descricao']} — declarado por {d['declarado_por']}; "
                        f"procurado em {d['procurado_em']}",
                        por_que_importa=f"Sustenta: {d['sustenta']}",
                        consequencia="Dizer que tem não é ter: bloqueia o que depende dele "
                        f"({d['sustenta']})",
                        dono=d["declarado_por"],
                        prazo=date.fromisoformat(prazo(e)),
                        caminho_esperado=d["caminho_esperado"],
                    ),
                )
                declaradas.append({**d, "pendencia": n})
            for f in ent["fontes_ilegiveis"]:
                declaradas.append(catalogar_ilegivel(e, f))
        return {"fontes": fontes, "fontes_novas": [], "declaradas": declaradas}

    def catalogar_ilegivel(e: EstadoEntrada, f: dict[str, Any]) -> dict[str, Any]:
        """O arquivo existe e recebe ID; o que depende dele fica preso até a versão legível —
        a mesma regra da declarada e não localizada (por isso entra na mesma lista)."""
        ent, slug = e["entrada"], e["projeto"]
        dono = f.get("dono") or ent["gp"]
        ref = catalogar_fonte_uma_vez(
            bib,
            slug,
            PedidoPublicacao(
                documento=f["nome"],
                motivador=Motivador(
                    CategoriaMotivador.SOLICITACAO,
                    f"fonte entregue para o rito de entrada por {f['origem']}",
                ),
                autor=f["origem"],
                conteudo=f"**Encontrado, ilegível** — {f['motivo']}. Nada foi extraído deste "
                "arquivo: ele não entra como fonte em passo nenhum do rito até chegar a versão "
                "legível.",
                classificacao=Classificacao(ent["classificacao"]),
                tema=Tema.FONTES,
                tipo=tipo_livre(bib.acervo(slug), "fonte-" + slug_do_titulo(f["nome"])),
                precedencia=Precedencia.do_rotulo(f["precedencia"]),
                data_evento=(
                    date.fromisoformat(f["data_documento"]) if f.get("data_documento") else None
                ),
                solicitado_por=ent["gp"],
            ),
        )
        caminho = f"99-fontes-externas/{slug_do_titulo(f['nome'])} (versão legível)"
        n = abrir_pendencia_uma_vez(
            bib,
            slug,
            PedidoPendencia(
                tipo=TipoPendencia.FONTE_DECLARADA,
                descricao=f"Versão legível de {f['nome']} — encontrado, ilegível: {f['motivo']}",
                por_que_importa=f"Sustenta: {f['sustenta']}",
                consequencia="Encontrado e ilegível: bloqueia o que depende dele "
                f"({f['sustenta']})",
                dono=dono,
                prazo=date.fromisoformat(prazo(e)),
                referencia=ref,
                caminho_esperado=caminho,
            ),
        )
        return {
            "descricao": f["nome"],
            "declarado_por": dono,
            "caminho_esperado": caminho,
            "procurado_em": "",
            "sustenta": f["sustenta"],
            "pendencia": n,
            "ilegivel": True,
            "motivo": f["motivo"],
            "ref": str(ref),
            "precedencia": f["precedencia"],
        }

    # -- orquestrador -----------------------------------------------------------------------

    def ler_pedido(e: EstadoEntrada) -> dict:
        pedido = texto.pedido_leitura(e, texto.documentos(e, conteudos(e)))
        saida, chamada = chamar_agente(
            ia,
            Agente.ORQUESTRADOR,
            "ler_pedido",
            Leitura,
            pedido,
            partial(validar_leitura, recebido=pedido),
        )
        return {"leitura": json_do_modelo(saida), "chamadas": [chamada]}

    def levantar_evidencias(e: EstadoEntrada) -> dict:
        docs = conteudos(e)
        r, chamada = chamar_agente(
            ia,
            Agente.ORQUESTRADOR,
            "levantar_evidencias",
            Evidencias,
            texto.pedido_evidencias(e, texto.documentos(e, docs)),
            partial(validar_evidencias, nomes=set(e["fontes"])),
            partial(canonizar_fontes, fontes=e["fontes"]),
        )
        hoje = date.fromisoformat(e["data"])
        achados = []

        def nao_confere(o_que: str, encaminhamento: str) -> None:
            achados.append(achado("levantar_evidencias", o_que, encaminhamento, gp(e), prazo(e)))

        inicio = None
        data_inicio = None
        if r.inicio_data and r.inicio_fonte:
            data_inicio = date.fromisoformat(r.inicio_data)
            ref = e["fontes"][r.inicio_fonte]["ref"]
            ok = trecho_ancorado(r.inicio_trecho, docs[r.inicio_fonte]) and data_confere(
                data_inicio, r.inicio_trecho or ""
            )
            inicio = {"data": r.inicio_data, "ref": ref, "trecho": r.inicio_trecho, "ok": ok}
            if not ok:
                nao_confere(
                    f"A IA leu início em {data_inicio} em {ref}, mas o trecho ou a data não "
                    "conferem na fonte: o início fica sem fonte.",
                    "conferir a data de início na fonte",
                )
        declaracao = r.declaracao_inicio
        if declaracao != "nao_diz" and not trecho_ancorado(
            r.declaracao_trecho, e["entrada"]["pedido"]
        ):
            nao_confere(
                "A IA atribuiu ao pedido uma declaração sobre o início que o texto do pedido "
                "não contém: tratada como 'o pedido não diz'.",
                "perguntar a quem pediu se o projeto já começou",
            )
            declaracao = "nao_diz"
        fatos = []
        for f in r.fatos:
            ref = e["fontes"][f.fonte]["ref"]
            if trecho_ancorado(f.trecho, docs[f.fonte]):
                fatos.append(
                    {"tipo": f.tipo, "descricao": f.descricao, "ref": ref, "trecho": f.trecho}
                )
            else:
                nao_confere(
                    f"A IA citou '{f.tipo}' em {ref}, mas o trecho não está na fonte: não conta "
                    "como fato de execução.",
                    "localizar a fonte do fato, se ele existir",
                )

        if _ok(inicio):
            assert data_inicio is not None
            classe = InicioProjeto.FUTURO if data_inicio > hoje else InicioProjeto.PASSADO
        else:
            classe = {
                "futuro": InicioProjeto.FUTURO,
                "passado": InicioProjeto.PASSADO,
                "nao_diz": InicioProjeto.DESCONHECIDO,
            }[declaracao]
        contradicao = None
        if _ok(inicio) and declaracao != "nao_diz" and declaracao != classe.value:
            assert inicio is not None
            contradicao = (
                f'o pedido diz "{r.declaracao_trecho}"; {inicio["ref"]} diz '
                f'"{inicio["trecho"]}" (início em {inicio["data"]}).'
            )
        escolha = escolher_rito_de_entrada(
            classe,
            [FatoExecucao(TipoFatoExecucao(f["tipo"]), f["ref"]) for f in fatos],
            contradicao,
        )
        if _ok(inicio):
            assert inicio is not None
            inicio_texto = f'{inicio["data"]} (`{inicio["ref"]}`: "{inicio["trecho"]}")'
        else:
            inicio_texto = "nenhuma fonte afirma (com trecho conferido)"
        evidencias = {
            "inicio": inicio,
            "inicio_texto": inicio_texto,
            "declaracao": declaracao,
            "declaracao_texto": (
                "nada sobre o início"
                if declaracao == "nao_diz"
                else f'{declaracao} — "{r.declaracao_trecho}"'
            ),
            "fatos": fatos,
            "classe": classe.value,
            "contradicao": contradicao,
            "observacao": r.observacao,
        }
        rito = None
        if escolha.acao is Acao.RODAR_RITO:
            assert escolha.rito is not None
            rito = RITO_DO_DOMINIO[escolha.rito.nome]
        return {
            "evidencias": evidencias,
            "escolha": {
                "acao": escolha.acao.name,
                "rito": escolha.rito.nome if escolha.rito else None,
                "hipotese": escolha.hipotese.nome if escolha.hipotese else None,
                "motivo": escolha.motivo,
            },
            "rito": rito,
            "achados": achados,
            "chamadas": [chamada],
        }

    def confirmar_rito(e: EstadoEntrada) -> dict:
        """Pergunta bloqueante com hipótese. Fonte nova reabre a evidência (a escolha, se vier
        junto, é refeita sobre ela); sem fonte nova, vale a escolha de quem sabe — menos a que
        contraria fato de execução com fonte."""
        if e.get("rito"):
            return {}
        valor = interrupt(
            {
                "tipo": "rito",
                "pergunta": e["escolha"]["motivo"],
                "hipotese": e["escolha"]["hipotese"],
                "contradicao": e["evidencias"]["contradicao"],
                "problemas": e.get("problemas_confirmacao") or [],
                "resposta": texto.resposta_confirmacao(e),
            }
        )
        try:
            c = ConfirmacaoRito.model_validate(valor)
        except pydantic.ValidationError as erro:
            return {"problemas_confirmacao": problemas_pydantic(erro)}
        if c.fontes:
            problemas = [
                f"já existe fonte chamada '{f.nome}'" for f in c.fontes if f.nome in e["fontes"]
            ]
            hoje = date.fromisoformat(e["data"])
            problemas += [
                f"fonte '{f.nome}' com data no futuro ({f.data_documento})"
                for f in c.fontes
                if f.data_documento and f.data_documento > hoje
            ]
            if problemas:
                return {"problemas_confirmacao": problemas}
            return {
                "fontes_novas": [json_do_modelo(f) for f in c.fontes],
                "problemas_confirmacao": [],
            }
        fatos = e["evidencias"]["fatos"]
        if c.escolha == "abertura" and fatos:
            tipos = ", ".join(sorted({f["tipo"] for f in fatos}))
            return {
                "problemas_confirmacao": [
                    f"há fato de execução com fonte ({tipos}): Abertura produziria termo datado de "
                    "hoje para projeto que já corre — responda assuncao, ou traga a fonte que "
                    "mostra que o fato não é deste projeto"
                ]
            }
        achados = []
        fato_declarado = c.escolha == "assuncao" and not fatos
        if fato_declarado:
            achados.append(
                achado(
                    "confirmar_rito",
                    f"Assunção escolhida por {c.quem} sem fato de execução com fonte; a GA exige "
                    "ao menos um.",
                    "trazer a fonte do fato de execução (entrega em produção, time alocado com "
                    "custo, aceite ou aditivo)",
                    gp(e),
                    prazo(e),
                )
            )
        return {
            "rito": c.escolha,
            "confirmacao": json_do_modelo(c),
            "fato_declarado": fato_declarado,
            "problemas_confirmacao": [],
            "achados": achados,
        }

    # -- iniciação --------------------------------------------------------------------------

    def levantar_mandato(e: EstadoEntrada) -> dict:
        docs = conteudos(e)
        r, chamada = chamar_agente(
            ia,
            Agente.INICIACAO,
            "levantar_mandato",
            Mandato,
            texto.pedido_mandato(e, texto.documentos(e, docs)),
            partial(validar_mandato, nomes=set(e["fontes"]), rito=e["rito"]),
            partial(canonizar_fontes, fontes=e["fontes"]),
        )
        nao_conferidos: list[str] = []

        def cit(nome: str, x: Citado | None) -> dict[str, Any] | None:
            # O que não tem fonte não entra: texto da IA sem fonte é opinião, não mandato.
            if x is None or not x.fonte:
                return None
            ok = trecho_ancorado(x.trecho, docs[x.fonte])
            if not ok:
                nao_conferidos.append(nome)
            return {
                "texto": x.texto,
                "ref": e["fontes"][x.fonte]["ref"],
                "trecho": x.trecho,
                "ok": ok,
            }

        def val(nome: str, x: ValorCitado | None) -> dict[str, Any] | None:
            if x is None:
                return None
            ok = trecho_ancorado(x.trecho, docs[x.fonte]) and valor_confere(x.valor, x.trecho)
            if not ok:
                nao_conferidos.append(nome)
            return {
                "valor": x.valor,
                "natureza": x.natureza,
                "ref": e["fontes"][x.fonte]["ref"],
                "trecho": x.trecho,
                "ok": ok,
            }

        def lista(nome: str, xs: list[Citado]) -> list[dict[str, Any]]:
            return [c for i, x in enumerate(xs, 1) if (c := cit(f"{nome}[{i}]", x))]

        alcada = []
        for i, a in enumerate(r.alcada, 1):
            if not a.fonte:
                continue
            ok = trecho_ancorado(a.trecho, docs[a.fonte])
            if not ok:
                nao_conferidos.append(f"alcada[{i}]")
            alcada.append(
                {
                    "decisao": a.decisao,
                    "quem": a.quem,
                    "a_partir_de": a.a_partir_de,
                    "ref": e["fontes"][a.fonte]["ref"],
                    "ok": ok,
                }
            )
        mandato = {
            "objetivo": cit("objetivo", r.objetivo),
            "patrocinador": cit("patrocinador", r.patrocinador),
            "cliente": cit("cliente", r.cliente),
            "alcada": alcada,
            "restricoes": lista("restricoes", r.restricoes),
            "premissas": lista("premissas", r.premissas),
            "partes_interessadas": lista("partes_interessadas", r.partes_interessadas),
            "justificativa": cit("justificativa", r.justificativa),
            "teto": val("teto", r.teto),
            "marcos_contratuais": lista("marcos_contratuais", r.marcos_contratuais),
            "mandato_vigente": cit("mandato_vigente", r.mandato_vigente),
            "em_operacao": lista("em_operacao", r.em_operacao),
            "escopo_remanescente": lista("escopo_remanescente", r.escopo_remanescente),
            "custo_incorrido": val("custo_incorrido", r.custo_incorrido),
            "situacao": r.situacao,
            "lacunas": [json_do_modelo(x) for x in r.lacunas],
        }
        achados = []
        if nao_conferidos:
            achados.append(
                achado(
                    "levantar_mandato",
                    f"Trecho ou número que não confere na fonte citada: {', '.join(nao_conferidos)}"
                    " — fica [A VALIDAR] e não conta no checklist (Art. 1).",
                    "conferir cada item na fonte e trazer o trecho",
                    gp(e),
                    prazo(e),
                )
            )
        return {"mandato": mandato, "achados": achados, "chamadas": [chamada]}

    # -- riscos -----------------------------------------------------------------------------

    def mapear_riscos(e: EstadoEntrada) -> dict:
        docs = conteudos(e)
        base = e["mandato"]["teto"]
        t = None
        if _ok(base):
            tol = limiares(e).tolerancia_custo
            origem = f"calibrada: {tol.fonte}" if tol.fonte else "default do framework"
            nome = "teto" if e["rito"] == "abertura" else "ONT"
            notas = [f"tolerância {tol.valor:.0%} ({origem})", f"{nome} de {base['ref']}"]
            if e["rito"] == "abertura":
                notas.append("ONT ainda não existe: T recalcula no G1")
            t = Metrica(
                "T", tol.valor * base["valor"], f"tolerância de custo × {nome}", "R$", tuple(notas)
            )
        t_json = metrica_json(t) if t else None
        r, chamada = chamar_agente(
            ia,
            Agente.RISCOS,
            "mapear_riscos",
            RiscosIniciais,
            texto.pedido_riscos({**e, "t": t_json}, texto.documentos(e, docs)),
            partial(validar_riscos_iniciais, nomes=set(e["fontes"]), rito=e["rito"]),
            partial(canonizar_fontes, fontes=e["fontes"]),
        )
        lista = []
        for n, x in enumerate(r.riscos, 1):
            p = riscos.probabilidade(x.nota_p)
            i = riscos.impacto_custo(x.nota_i, t.valor) if t else None
            ancorado = bool(x.fonte) and trecho_ancorado(x.trecho, docs[x.fonte or ""])
            lista.append(
                {
                    "id": f"R-{n:02d}",
                    **x.model_dump(mode="json", exclude={"fonte", "trecho"}),
                    "p": p.valor,
                    "impacto": i.valor if i else None,
                    "emv": p.valor * i.valor if i else None,
                    "dono": PENDENTE_A_DESIGNAR,
                    "ref": e["fontes"][x.fonte]["ref"] if ancorado and x.fonte else None,
                }
            )
        achados = [
            achado(
                "mapear_riscos",
                f"{len(lista)} risco(s) inicial(is) sem dono e com resposta apenas sugerida.",
                "designar dono e aprovar a resposta de cada risco, os altos primeiro",
                gp(e),
                prazo(e),
            )
        ]
        return {"t": t_json, "riscos": lista, "achados": achados, "chamadas": [chamada]}

    # -- custos e inventário (determinístico) -----------------------------------------------

    def analisar(e: EstadoEntrada) -> dict:
        lim = limiares(e)
        m, assuncao = e["mandato"], e["rito"] == "assuncao"
        quant = e.get("t") is not None
        dom = [
            riscos.Risco(r["id"], r["p"], r["impacto"] or 0.0, r["nota_p"], r["nota_i"])
            for r in e["riscos"]
        ]
        reserva = riscos.reserva(dom, lim.nivel_confianca_reserva.valor) if quant and dom else None
        contingencia = (
            f"{reais(reserva.valor)} indicativa ({reserva.nome}, riscos iniciais)"
            if reserva
            else f"[A DIMENSIONAR — {gp(e)} — G1] sem T não há exposição em R$"
        )
        remanescente = None
        if assuncao and _ok(m["teto"]) and _ok(m["custo_incorrido"]):
            remanescente = m["teto"]["valor"] - m["custo_incorrido"]["valor"]

        lacunas: list[dict[str, str]] = []
        cobertas: dict[str, int] = {}  # chave da lacuna → pendência declarada que já a cobre

        def falta(chave: str, descricao: str, por_que: str, consequencia: str) -> None:
            n = declarada_que_cobre(chave, e["declaradas"])
            if n is not None:
                cobertas[chave] = n
                return
            lacunas.append(
                {
                    "chave": chave,
                    "descricao": descricao,
                    "por_que_importa": por_que,
                    "consequencia": consequencia,
                    "dono": gp(e),
                }
            )

        if not _ok(m["objetivo"]):
            falta(
                "objetivo",
                "Objetivo autorizado do projeto, com fonte",
                "É o que o termo autoriza e o G4 confere",
                "Termo sem objetivo: o portão perde o primeiro item",
            )
        if not _ok(m["patrocinador"]):
            falta(
                "patrocinador",
                "Patrocinador nomeado numa fonte (nome e cargo)",
                "É quem decide o portão (Art. 2)",
                "Ninguém com alçada rastreável para decidir o portão",
            )
        if not any(a["ok"] for a in m["alcada"]):
            falta(
                "alcada",
                "Alçada: quem decide o quê, a partir de qual valor",
                "Sem alçada, todo veredito do escritório é recomendação (Art. 2)",
                "[SEM ALÇADA FORMALIZADA]: mudança e aceite sem dono",
            )
        if not (m["restricoes"] or m["premissas"]):
            falta(
                "restricoes",
                "Premissas e restrições iniciais, com fonte",
                "Delimitam o escopo e o que o projeto pode mudar",
                "Escopo sem fronteira: todo pedido vira discussão",
            )
        if assuncao:
            if not _ok(m["mandato_vigente"]):
                falta(
                    "mandato_vigente",
                    "Contrato, aditivo ou OS em vigor hoje",
                    "É o que autoriza o escritório a responder pelo projeto",
                    "[SEM MANDATO RASTREÁVEL]: o GA vai no máximo a assumir com ressalvas",
                )
            if not _ok(m["teto"]):
                falta(
                    "ont",
                    "Valor global vigente (ONT total), com fonte",
                    "É a base de T e da linha de base de partida",
                    "[ONT TOTAL NÃO RASTREÁVEL]: sem percentual de avanço e sem T",
                )
            if not _ok(m["custo_incorrido"]):
                falta(
                    "custo_incorrido",
                    "Consumo financeiro até o marco, com fonte",
                    "Sem ele, o envelope remanescente não se calcula",
                    "Nenhum índice de custo se calcula sobre o envelope",
                )
            if not m["em_operacao"]:
                falta(
                    "em_operacao",
                    "O que está em operação na data do marco, com fonte",
                    "É o fato bruto contra o qual o mandato é reconstruído",
                    "O termo de assunção não diz o que o escritório recebe",
                )
            if not m["escopo_remanescente"]:
                falta(
                    "escopo_remanescente",
                    "Escopo remanescente, com fonte",
                    "É o que a linha de base de partida cobre",
                    "Sem escopo remanescente, não há VP pós-marco",
                )
            falta(
                "capacidade",
                "Capacidade do time e cronograma remanescente, com fonte",
                "Mínimo de prumo-planejamento (escopo macro e capacidade)",
                "Sem cronograma remanescente, o VP pós-marco não existe",
            )
            if m["situacao"] in (None, "qualificar"):
                falta(
                    "kickoff",
                    "Kickoff e os responsáveis técnico, de negócio e de testes",
                    "Mínimo de prumo-qualificacao",
                    "A qualificação não opera",
                )
            if e.get("fato_declarado"):
                falta(
                    "fato_execucao",
                    "Fonte do fato de execução (entrega em produção, time alocado com custo, "
                    "aceite ou aditivo)",
                    "A GA exige ao menos um fato de execução com fonte",
                    "Assunção sem fato verificado: o GA não recomenda assumir",
                )
        else:
            if not _ok(m["teto"]):
                falta(
                    "teto",
                    "Orçamento-teto ou ordem de grandeza explícita, com fonte",
                    '"Vamos vendo" não é G0',
                    "Sem teto, custo 🔴 e não há T: riscos sem escala em R$",
                )
            if not _ok(m["justificativa"]):
                falta(
                    "justificativa",
                    "Business case ou justificativa de investimento (quando o porte exigir)",
                    "É a referência da revisão de benefício no G4",
                    "Sem referência, o G4 não confere o benefício",
                )
            if not (_ok(m["patrocinador"]) or m["partes_interessadas"]):
                falta(
                    "partes",
                    "Partes interessadas em nível inicial",
                    "Quem engajar desde o kickoff",
                    "Parte interessada descoberta tarde vira mudança",
                )
        vistas = {normalizar(x["descricao"]) for x in lacunas}
        for n, x in enumerate(m["lacunas"], 1):
            if normalizar(x["descricao"]) in vistas:
                continue
            if declarada_repetida(x["descricao"], e["declaradas"]) is not None:
                continue
            lacunas.append(
                {
                    "chave": f"fontes-{n}",
                    "descricao": x["descricao"],
                    "por_que_importa": x["por_que_importa"],
                    "consequencia": x["consequencia"],
                    "dono": x.get("quem_tem") or gp(e),
                }
            )

        fon = [f["ref"] for f in e["fontes"].values()]
        mapa = []
        if assuncao:
            ini = [m["objetivo"], m["patrocinador"], m["teto"]]
            n_ok = sum(_ok(c) for c in ini)
            mapa = [
                _linha("prumo-curador", "O diretório de trabalho", "🟢", fon, []),
                _linha(
                    "prumo-iniciacao",
                    "Visão/problema, patrocinador, ordem de grandeza",
                    "🟢" if n_ok == 3 else "🟡" if n_ok else "🔴",
                    sorted({c["ref"] for c in ini if _ok(c)}),
                    [
                        k
                        for k, c in zip(("objetivo", "patrocinador", "ont"), ini, strict=True)
                        if not _ok(c)
                    ],
                ),
                _linha(
                    "prumo-qualificacao",
                    "Kickoff e os responsáveis técnico, de negócio e de testes",
                    "🔴" if m["situacao"] in (None, "qualificar") else "—",
                    [],
                    ["kickoff"] if m["situacao"] in (None, "qualificar") else [],
                    None
                    if m["situacao"] in (None, "qualificar")
                    else f"não se aplica: projeto em {texto.SITUACAO[m['situacao']]} — a "
                    "qualificação ficou para trás",
                ),
                _linha(
                    "prumo-planejamento",
                    "Escopo macro e capacidade",
                    "🟡" if m["escopo_remanescente"] else "🔴",
                    sorted({c["ref"] for c in m["escopo_remanescente"] if c["ok"]}),
                    ["capacidade"] + ([] if m["escopo_remanescente"] else ["escopo_remanescente"]),
                ),
                _linha(
                    "prumo-custos",
                    "Linha de base ou teto, e a estimativa do incremento",
                    "🟢" if remanescente is not None else "🟡" if _ok(m["teto"]) else "🔴",
                    sorted({c["ref"] for c in (m["teto"], m["custo_incorrido"]) if _ok(c)}),
                    [
                        k
                        for k, c in (("ont", m["teto"]), ("custo_incorrido", m["custo_incorrido"]))
                        if not _ok(c)
                    ],
                ),
                _linha(
                    "prumo-riscos",
                    "Apetite e limite de custo `T`",
                    "🟡" if quant else "🔴",
                    [],
                    [] if quant else ["ont"],
                    "T = default × ONT até o G1; apetite a decidir (§3)" if quant else None,
                ),
                _linha(
                    "prumo-controle",
                    "Dado de desempenho real",
                    "🔴 até o primeiro período fechado pós-marco",
                    [],
                    [],
                    "entra no Ciclo de controle depois do primeiro período pós-marco",
                ),
                _linha(
                    "prumo-gates", "Qual gate, e evidência real", "🟢 para GA", [], [], "este rito"
                ),
                _linha(
                    "prumo-resolucao",
                    "O problema descrito por quem sente a dor",
                    "—",
                    [],
                    [],
                    "opera sob demanda, quando houver problema descrito por quem sente a dor",
                ),
            ]
        patrocinador = m["patrocinador"]["texto"] if _ok(m["patrocinador"]) else "Patrocinador"
        decisoes = [
            {
                "o_que": "Apetite ao risco e limite `T`",
                "quem": patrocinador,
                "sem_isso": "As escalas de impacto ficam no default"
                if quant
                else "As escalas de impacto não existem",
            },
            {
                "o_que": "Ratificação da Parte B (calibração)",
                "quem": f"{patrocinador}, no G1",
                "sem_isso": "Os limiares seguem os defaults do framework",
            },
        ]
        if assuncao:
            decisoes.insert(
                0,
                {
                    "o_que": "Data do marco de assunção",
                    "quem": patrocinador,
                    "sem_isso": "Nenhum índice tem âncora, e nada pode ser medido",
                },
            )
        altos = [r.id for r in dom if r.alto(lim)] if quant else []
        return {
            "analise": {
                "quantificados": quant,
                "soma_emv": sum(r["emv"] for r in e["riscos"]) if quant else None,
                "reserva": metrica_json(reserva) if reserva else None,
                "altos_sem_resposta": altos,
                "riscos_altos_bloqueio": int(lim.riscos_altos_bloqueio.valor),
                "custos": {
                    "contingencia": contingencia,
                    "gerenciamento": f"[A DEFINIR — {patrocinador} — G1]",
                    "remanescente": remanescente,
                },
                "lacunas": lacunas,
                "cobertas": cobertas,
                "mapa": mapa,
                "decisoes": decisoes,
            }
        }

    # -- publicação -------------------------------------------------------------------------

    def publicar_acervo(e: EstadoEntrada) -> dict:
        ent, slug, rito_id = e["entrada"], e["projeto"], e["rito_id"]
        assuncao = e["rito"] == "assuncao"
        gate = GATE[e["rito"]]
        pendencias = []
        for x in e["analise"]["lacunas"]:
            n = abrir_pendencia_uma_vez(
                bib,
                slug,
                PedidoPendencia(
                    tipo=TipoPendencia.LACUNA,
                    descricao=x["descricao"],
                    por_que_importa=x["por_que_importa"],
                    consequencia=x["consequencia"],
                    dono=x["dono"],
                    prazo=date.fromisoformat(prazo(e)),
                    gate=gate,
                ),
            )
            pendencias.append({**x, "numero": n, "prazo": prazo(e)})
        for d in e["declaradas"]:
            pendencias.append(
                {
                    "chave": f"declarada-{d['pendencia']}",
                    "numero": d["pendencia"],
                    "descricao": f"{d['descricao']} ({texto.situacao_declarada(d)})",
                    "dono": d["declarado_por"],
                    "prazo": prazo(e),
                    "consequencia": f"Bloqueia o que depende dele: {d['sustenta']}",
                    "cobre": sorted(
                        k
                        for k, n in e["analise"].get("cobertas", {}).items()
                        if n == d["pendencia"]
                    ),
                }
            )
        pendencias.sort(key=lambda x: x["numero"])

        publicados: dict[str, str] = {}
        estado = {**e, "pendencias": pendencias, "publicados": publicados}
        motivador = Motivador(
            CategoriaMotivador.GATE, f"rito de {texto.nome_rito(e)} → {gate.value}"
        )
        fon = [RefVersao.ler(f["ref"]) for f in e["fontes"].values()]

        def pub(chave: str, tipo: str, documento: str, tema: Tema, autor: Agente, bases, corpo):
            ref = publicar_uma_vez(
                bib,
                slug,
                rito_id,
                chave,
                tipo,
                PedidoPublicacao(
                    documento=documento,
                    motivador=motivador,
                    autor=autor.value,
                    conteudo=corpo,
                    classificacao=Classificacao(ent["classificacao"]),
                    bases=tuple(bases),
                    tema=tema,
                    tipo="provisorio",  # publicar_uma_vez escolhe o tipo livre
                    gate=gate,
                    estado=Estado.EM_REVISAO,
                    solicitado_por=ent["gp"],
                ),
            )
            publicados[chave] = str(ref)
            return ref

        ini = Agente.INICIACAO
        if assuncao:
            mapa = pub(
                "mapa",
                "mapa-operabilidade",
                "Mapa de operabilidade",
                Tema.INICIACAO,
                ini,
                fon,
                texto.artefato_mapa(estado),
            )
            termo = pub(
                "termo",
                "termo-assuncao",
                "Termo de assunção",
                Tema.INICIACAO,
                ini,
                [*fon, mapa],
                texto.artefato_termo_assuncao(estado),
            )
        else:
            termo = pub(
                "termo",
                "termo-abertura",
                "Termo de abertura",
                Tema.INICIACAO,
                ini,
                fon,
                texto.artefato_termo_abertura(estado),
            )
        pub(
            "constituicao",
            "constituicao-projeto",
            "Constituição do projeto",
            Tema.INICIACAO,
            ini,
            [termo],
            texto.artefato_constituicao(estado),
        )
        pub(
            "contexto",
            "contexto-projeto",
            "Contexto do projeto",
            Tema.INICIACAO,
            ini,
            [termo],
            texto.artefato_contexto(estado),
        )
        ris = pub(
            "riscos",
            "riscos-heranca" if assuncao else "registro-riscos",
            "Riscos de herança" if assuncao else "Registro inicial de riscos",
            Tema.RISCOS,
            Agente.RISCOS,
            [termo],
            texto.artefato_riscos(estado),
        )
        pub(
            "custos",
            "linha-base-partida" if assuncao else "envelope-custos",
            "Linha de base de partida" if assuncao else "Envelope de custos",
            Tema.CUSTOS,
            Agente.CUSTOS,
            [termo, ris],
            texto.artefato_custos(estado),
        )
        v = bib.varrer(slug, gate, ent["gp"])
        return {
            "pendencias": pendencias,
            "publicados": publicados,
            "varredura": {
                "conclusao": v.conclusao.value,
                "vigentes": v.vigentes,
                "pendencias_abertas": v.pendencias_abertas,
            },
        }

    # -- gates ------------------------------------------------------------------------------

    def avaliar(e: EstadoEntrada) -> dict:
        ent, m, pub = e["entrada"], e["mandato"], e["publicados"]
        gate = GATE[e["rito"]]
        lim = limiares(e)
        itens = {i.chave: i for i in ITENS[gate]}
        ok_alcada = [a for a in m["alcada"] if a["ok"]]

        def item(chave: str, cumprido: bool | None, evidencia: str, falta: str) -> ItemAvaliado:
            if cumprido is None:
                return ItemAvaliado(itens[chave], Atendimento.A_DECIDIR, evidencia)
            if cumprido:
                return ItemAvaliado(itens[chave], Atendimento.CUMPRIDO, evidencia)
            return ItemAvaliado(itens[chave], Atendimento.FALTA, falta)

        def pen(*chaves: str) -> str:
            ps = [p for k in chaves if (p := texto.pendencia(e, k))]
            return "falta → " + (", ".join(ps) if ps else "sem pendência")

        alcada = item(
            "alcada",
            bool(ok_alcada),
            f"`{pub['constituicao']}` A.2 — {_refs(*ok_alcada)}",
            f"[SEM ALÇADA FORMALIZADA] {pen('alcada')}",
        )
        biblioteca = (
            "catálogo e histórico; fontes "
            + ", ".join(f"`{f['ref']}`" for f in e["fontes"].values())
            + f"; varredura: {e['varredura']['conclusao']}"
        )
        quant = e["analise"]["quantificados"]
        dom = [
            riscos.Risco(r["id"], r["p"], r["impacto"] or 0.0, r["nota_p"], r["nota_i"], dono=None)
            for r in e["riscos"]
        ]
        risco = farol_riscos_iniciais(dom, lim, quant)
        if gate is Gate.G0:
            teto = m["teto"]
            lista = [
                item(
                    "termo",
                    None if _ok(m["objetivo"]) and _ok(m["patrocinador"]) else False,
                    f"`{pub['termo']}` (Em revisão — aprova o patrocinador neste portão); "
                    f"objetivo e patrocinador de {_refs(m['objetivo'], m['patrocinador'])}",
                    pen("objetivo", "patrocinador"),
                ),
                alcada,
                item(
                    "premissas",
                    bool(m["restricoes"] or m["premissas"]),
                    f"`{pub['constituicao']}` A.3 — {_refs(*m['restricoes'], *m['premissas'])}",
                    pen("restricoes"),
                ),
                item(
                    "partes",
                    _ok(m["patrocinador"]) or bool(m["partes_interessadas"]),
                    f"`{pub['contexto']}` — {_refs(m['patrocinador'], *m['partes_interessadas'])}",
                    pen("partes"),
                ),
                item(
                    "business_case",
                    _ok(m["justificativa"]),
                    f"{_refs(m['justificativa'])}",
                    pen("justificativa"),
                ),
                item(
                    "teto",
                    _ok(teto),
                    f"{reais(teto['valor']) if teto else ''} "
                    f"({(teto or {}).get('natureza', '').replace('_', ' ')}) — `{pub['custos']}`",
                    pen("teto"),
                ),
                item(
                    "riscos",
                    bool(e["riscos"]),
                    f"`{pub['riscos']}`: {len(e['riscos'])} risco(s), de investir e de não "
                    "investir",
                    "nenhum risco inicial nomeado",
                ),
                item("biblioteca", True, biblioteca, ""),
            ]
            custo = farol_custo_g0(
                teto["valor"] if _ok(teto) else None,
                teto["natureza"] if _ok(teto) else None,
                teto["ref"] if _ok(teto) else None,
            )
            nao_aplicaveis: list[str] = []
            proximo = "Rito de Qualificação → **G1** (plano da qualificação) e **G1Q**"
        else:
            numeros = ", ".join(f"#{p['numero']}" for p in e["pendencias"])
            heranca = [r["id"] for r in e["riscos"] if r["categoria"] == "heranca"]
            lista = [
                item(
                    "marco",
                    None,
                    f"{texto.marco_proposto(e)} — fixa o patrocinador neste portão",
                    "",
                ),
                item(
                    "mandato",
                    _ok(m["mandato_vigente"]),
                    f"{_refs(m['mandato_vigente'])}",
                    f"[SEM MANDATO RASTREÁVEL] {pen('mandato_vigente')}",
                ),
                alcada,
                item("mapa", True, f"`{pub['mapa']}`: cada linha aponta fonte ou pendência", ""),
                item(
                    "linha_de_base",
                    True,
                    f"`{pub['custos']}`: declaração de corte no corpo",
                    "",
                ),
                item(
                    "inventario",
                    True,
                    f"{len(e['pendencias'])} item(ns) com dono, prazo e consequência: "
                    f"pendências {numeros or '—'}",
                    "",
                ),
                item(
                    "riscos_heranca",
                    bool(heranca),
                    f"`{pub['riscos']}`: {', '.join(heranca)}",
                    "nenhum risco de herança nomeado",
                ),
                item("biblioteca", True, biblioteca, ""),
            ]
            custo = farol_custo_ga(
                m["teto"]["ref"] if _ok(m["teto"]) else None,
                m["custo_incorrido"]["ref"] if _ok(m["custo_incorrido"]) else None,
            )
            situacao = m["situacao"]
            nao_aplicaveis = ["G0"] if situacao == "qualificar" else ["G0", "G1", "G1Q"]
            proximo = texto.PROXIMO_PORTAO.get(
                situacao or "",
                f"[A VALIDAR — {gp(e)} — {prazo(e)}] a situação do projeto não consta das fontes",
            )
        bloqueios = [
            f"{d['descricao']} — {texto.situacao_declarada(d, condicao=True)} (pendência "
            f"#{d['pendencia']}); sustenta: {d['sustenta']}"
            for d in e["declaradas"]
        ]
        if e.get("fato_declarado"):
            bloqueios.append(
                f"fato de execução com fonte (a GA exige ao menos um) {pen('fato_execucao')}"
            )
        r = avaliar_portao(
            gate,
            lista,
            custo,
            risco,
            lim,
            ent.get("revisor_independente"),
            alcada_formalizada=bool(ok_alcada),
            bloqueios=bloqueios,
        )
        portao = {
            "gate": gate.value,
            "pergunta": PERGUNTA[gate],
            "veredito": r.veredito.value,
            "veredito_nome": r.veredito.name,
            "texto": r.texto,
            "texto_curto": TEXTO_VEREDITO[gate][r.veredito]
            + (" as condições nomeadas" if r.veredito is Veredito.SEGURAR else ""),
            "itens": [
                {
                    "chave": i.item.chave,
                    "texto": i.item.texto,
                    "rotulo": i.item.rotulo,
                    "bloqueia": i.item.bloqueia,
                    "atendimento": i.atendimento.value,
                    "evidencia": i.evidencia,
                }
                for i in r.itens
            ],
            "dimensoes": [
                {"dimensao": d.dimensao.value, "farol": d.farol.value, "evidencia": d.evidencia}
                for d in r.dimensoes
            ],
            "condicoes": list(r.condicoes),
            "ressalvas": list(r.ressalvas),
            "natureza": r.natureza,
            "declaracao_limiares": r.declaracao_limiares,
            "nao_aplicaveis": nao_aplicaveis,
            "razao_nao_aplicavel": "o período anterior ao marco não foi observado pelo escritório",
            "proximo": proximo,
        }
        estado = {**e, "portao": portao}
        ref = publicar_uma_vez(
            bib,
            e["projeto"],
            e["rito_id"],
            "checklist",
            f"checklist-{gate.value.lower()}",
            PedidoPublicacao(
                documento=f"Checklist do {gate.value} e recomendação",
                motivador=Motivador(
                    CategoriaMotivador.GATE, f"{gate.value} do rito de {texto.nome_rito(e)}"
                ),
                autor=Agente.GATES.value,
                conteudo=texto.artefato_checklist(estado),
                classificacao=Classificacao(ent["classificacao"]),
                bases=tuple(RefVersao.ler(v) for v in pub.values()),
                tema=Tema.GOVERNANCA,
                tipo="provisorio",
                gate=gate,
                estado=Estado.EM_REVISAO,
                solicitado_por=ent["gp"],
            ),
        )
        return {"portao": portao, "publicados": {**pub, "checklist": str(ref)}}

    def montar_resposta(e: EstadoEntrada) -> dict:
        return {"resposta": texto.resposta_portao(e)}

    def decidir(e: EstadoEntrada) -> dict:
        if e.get("decisao"):
            return {}
        p = e["portao"]
        recomendada = RECOMENDADA[p["veredito_nome"]]
        assuncao = e["rito"] == "assuncao"
        valor = interrupt(
            {
                "tipo": "decisao",
                "pergunta": f"Decisão do patrocinador no {p['gate']}"
                + (" — e a data do marco de assunção" if assuncao else ""),
                "opcoes": list(RECOMENDADA.values()),
                "recomendada": recomendada,
                "checklist": e["publicados"]["checklist"],
                "problemas": e.get("problemas_decisao") or [],
                "resposta": e["resposta"],
            }
        )
        try:
            d = DecisaoPortao.model_validate(valor)
        except pydantic.ValidationError as erro:
            return {"problemas_decisao": problemas_pydantic(erro)}
        problemas = []
        contraria = d.escolha != recomendada
        if contraria and not (d.risco_aceito or "").strip():
            problemas.append(
                "decisão contrária à recomendação: informe o risco aceito (Art. 2) — é o que "
                "encerra o assunto"
            )
        if assuncao and d.escolha != "segurar" and d.data_marco is None:
            problemas.append("no GA, quem assume fixa a data do marco de assunção (data_marco)")
        if not assuncao and d.data_marco is not None:
            problemas.append("data_marco é do GA: no G0 não há marco de assunção")
        hoje = bib.hoje()
        if assuncao and d.data_marco is not None and d.data_marco < hoje:
            problemas.append(
                f"data_marco ({d.data_marco}) é anterior a hoje ({hoje}): não há assunção "
                "retroativa — o escritório responde pelo projeto a partir do GA"
            )
        if problemas:
            return {"problemas_decisao": problemas}
        achados = []
        pat = e["mandato"]["patrocinador"]
        if not (_ok(pat) and normalizar(d.quem) in normalizar(pat["texto"])):
            quem_fontes = f"{pat['texto']} (`{pat['ref']}`)" if _ok(pat) else "sem fonte"
            achados.append(
                achado(
                    "decidir",
                    f"Decisão por {d.quem} ({d.papel}); o patrocinador nas fontes é {quem_fontes}.",
                    "confirmar a alçada de quem decidiu e registrar a fonte",
                    gp(e),
                    prazo(e),
                )
            )
        return {
            "decisao": json_do_modelo(d),
            "contraria": contraria,
            "data_decisao": bib.hoje().isoformat(),
            "problemas_decisao": [],
            "achados": achados,
        }

    def registrar_decisao(e: EstadoEntrada) -> dict:
        ent, d, pub = e["entrada"], e["decisao"], e["publicados"]
        assert d is not None
        gate = GATE[e["rito"]]
        ref = publicar_uma_vez(
            bib,
            e["projeto"],
            e["rito_id"],
            "ata",
            f"ata-{gate.value.lower()}",
            PedidoPublicacao(
                documento=f"Ata de decisão — {gate.value}",
                motivador=Motivador(
                    CategoriaMotivador.DECISAO,
                    f"{d['quem']} ({d['papel']}) decidiu {d['escolha']} no {gate.value} em "
                    f"{e['data_decisao']}",
                ),
                autor=Agente.GATES.value,
                conteudo=texto.artefato_ata(e),
                classificacao=Classificacao(ent["classificacao"]),
                bases=(RefVersao.ler(pub["checklist"]),),
                tema=Tema.GOVERNANCA,
                tipo="provisorio",
                gate=gate,
                estado=Estado.APROVADO,
                aprovador=d["quem"],
                solicitado_por=ent["gp"],
            ),
        )
        if d["escolha"] != "segurar":
            termo = RefVersao.ler(pub["termo"]).id
            artefato = bib.acervo(e["projeto"]).artefato(termo)
            if artefato is not None and artefato.estado is not Estado.APROVADO:
                bib.aprovar(e["projeto"], termo, d["quem"], ent["gp"])
        achados = []
        if e["contraria"]:
            achados.append(
                achado(
                    "registrar_decisao",
                    f"Decisão contrária à recomendação do {gate.value}, registrada em {ref}.",
                    "registrar a questão e o risco aceito no registro de questões",
                    gp(e),
                    "até o próximo portão",
                )
            )
        final = {**e, "ata": str(ref), "achados": [*e.get("achados", []), *achados]}
        return {
            "ata": str(ref),
            "achados": achados,
            "resposta_final": texto.resposta_decisao(final),
        }

    # -- arestas ----------------------------------------------------------------------------

    g = StateGraph(EstadoEntrada)
    for nome, no in (
        ("catalogar_fontes", catalogar_fontes),
        ("ler_pedido", ler_pedido),
        ("levantar_evidencias", levantar_evidencias),
        ("confirmar_rito", confirmar_rito),
        ("levantar_mandato", levantar_mandato),
        ("mapear_riscos", mapear_riscos),
        ("analisar", analisar),
        ("publicar_acervo", publicar_acervo),
        ("avaliar_portao", avaliar),
        ("montar_resposta", montar_resposta),
        ("decidir", decidir),
        ("registrar_decisao", registrar_decisao),
    ):
        g.add_node(nome, no)
    g.add_edge(START, "catalogar_fontes")
    g.add_conditional_edges(
        "catalogar_fontes",
        lambda e: "levantar_evidencias" if e.get("leitura") else "ler_pedido",
        ["ler_pedido", "levantar_evidencias"],
    )
    g.add_edge("ler_pedido", "levantar_evidencias")
    g.add_conditional_edges(
        "levantar_evidencias",
        lambda e: "levantar_mandato" if e.get("rito") else "confirmar_rito",
        ["levantar_mandato", "confirmar_rito"],
    )
    g.add_conditional_edges(
        "confirmar_rito",
        lambda e: (
            "catalogar_fontes"
            if e.get("fontes_novas")
            else "levantar_mandato"
            if e.get("rito")
            else "confirmar_rito"
        ),
        ["catalogar_fontes", "levantar_mandato", "confirmar_rito"],
    )
    for a, b in (
        ("levantar_mandato", "mapear_riscos"),
        ("mapear_riscos", "analisar"),
        ("analisar", "publicar_acervo"),
        ("publicar_acervo", "avaliar_portao"),
        ("avaliar_portao", "montar_resposta"),
        ("montar_resposta", "decidir"),
    ):
        g.add_edge(a, b)
    g.add_conditional_edges(
        "decidir",
        lambda e: "registrar_decisao" if e.get("decisao") else "decidir",
        ["registrar_decisao", "decidir"],
    )
    g.add_edge("registrar_decisao", END)
    return g.compile(checkpointer=checkpointer or InMemorySaver())


def _linha(
    agente: str,
    minimo: str,
    farol: str,
    fontes: list[str],
    faltam: list[str],
    nota: str | None = None,
) -> dict[str, Any]:
    return {
        "agente": agente,
        "minimo": minimo,
        "farol": farol,
        "fontes": fontes,
        "faltam": faltam,
        "nota": nota,
    }


# ---------------------------------------------------------------------------------------------
# Porta do rito


class RitoDeEntrada(PortaDoRito):
    """Abertura ou Assunção — o rito escolhe pela evidência, não por quem chama."""

    def __init__(
        self,
        bib: Biblioteca,
        ia: IA,
        checkpointer: BaseCheckpointSaver | None = None,
        novo_id: Callable[[], str] = lambda: uuid.uuid4().hex,
    ) -> None:
        super().__init__(bib, construir_grafo(bib, ia, checkpointer), novo_id)

    def iniciar(
        self, entrada: PedidoEntrada | dict[str, Any], rito_id: str | None = None
    ) -> Situacao:
        return self.comecar(*self.preparar(entrada, rito_id))

    def preparar(
        self, entrada: PedidoEntrada | dict[str, Any], rito_id: str | None = None
    ) -> tuple[str, dict[str, Any]]:
        """Confere a entrada e cria o projeto; devolve o id do rito e o estado inicial, sem rodar
        o grafo. Entrada que não serve levanta `EntradaRecusada` e não grava nada."""
        try:
            ent = PedidoEntrada.model_validate(entrada)
        except pydantic.ValidationError as erro:
            raise EntradaRecusada(problemas_pydantic(erro)) from erro
        hoje = self.bib.hoje()
        problemas = []
        if not ent.fontes:
            problemas.append(
                "nenhuma fonte: traga ao menos o documento que autoriza (contrato, OS, e-mail do "
                "patrocinador) — sem fonte não há o que conferir"
            )
        if ent.prazo_lacunas < hoje:
            problemas.append(f"prazo_lacunas ({ent.prazo_lacunas}) já passou")
        if ent.marco_proposto and ent.marco_proposto.data < hoje:
            problemas.append(
                f"marco proposto ({ent.marco_proposto.data}) já passou: não há assunção "
                "retroativa — proponha hoje ou depois"
            )
        problemas += [
            f"fonte '{f.nome}' com data no futuro ({f.data_documento})"
            for f in ent.fontes
            if f.data_documento and f.data_documento > hoje
        ]
        try:
            self.bib.acervo(ent.projeto)
            problemas.append(
                f"projeto '{ent.projeto}' já existe no escritório: Abertura e Assunção são para "
                "projeto sem constituição — para o que já existe, rode o rito do evento"
            )
        except ProjetoInexistente:
            pass
        rito_id = self._reservar_id(rito_id, problemas)
        if problemas:
            raise EntradaRecusada(problemas)
        self.bib.criar_projeto(ent.projeto, ent.nome_projeto, ent.gp)
        inicial: EstadoEntrada = {
            "rito_id": rito_id,
            "projeto": ent.projeto,
            "projeto_nome": ent.nome_projeto,
            "data": hoje.isoformat(),
            "entrada": ent.model_dump(mode="json"),
            "limiares": limiares({"entrada": ent.model_dump(mode="json")}).declaracao(),
            "fontes": {},
            "declaradas": [],
            "achados": [],
            "chamadas": [],
        }
        return rito_id, dict(inicial)


__all__ = ["EntradaRecusada", "RitoDeEntrada", "Situacao", "construir_grafo"]
