"""Rito "Pedido fora da base" — `prumo-orquestrador/references/ritos.md` §4, ponta a ponta.

O fluxo é código; a IA entra só dentro dos nós marcados com (IA)::

    ler_pedido (IA) ─┬─ solução embutida ─▶ enquadrar (IA) ─┐
                     └──────────────────────────────────────┴─▶ exigir_estimativa ⟲ interrupção
    ─▶ consultar_base (IA + trecho conferido) ─▶ mapear_riscos (IA + tabelas §5)
    ─▶ classificar ─▶ alternativas (IA) ─▶ publicar_analise ─▶ montar_resposta
    ─▶ decidir ⟲ interrupção ─▶ registrar_decisao ─▶ FIM

Quem decide é gente, em duas interrupções: a estimativa (de quem executa — o escritório não estima
no lugar, Art. 9) e a decisão (de quem tem alçada, Art. 2). Entre uma e outra o rito fica parado no
checkpoint, e pode ser retomado por outro processo (F4: checkpointer em Postgres).

O estado é só JSON (dict, list, str, número, bool): serializa em qualquer checkpointer sem pickle.
Interrupções ficam em nós sem efeito colateral, porque o nó que interrompe roda de novo do começo
na retomada.
"""

from __future__ import annotations

import operator
import re
import uuid
from collections.abc import Callable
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
    Estado,
    Motivador,
    RefVersao,
    Tema,
)
from prumo_motor.biblioteca.operacoes import PedidoPublicacao
from prumo_motor.biblioteca.servico import Biblioteca
from prumo_motor.dominio import custos, evm, riscos
from prumo_motor.dominio.numero import Metrica
from prumo_motor.dominio.ritos import Agente
from prumo_motor.grafos import pedido_fora_da_base_texto as texto
from prumo_motor.grafos.comum import (
    chamar_agente,
    json_do_modelo,
    publicar_uma_vez,
    slug_do_titulo,
    trecho_ancorado,
)
from prumo_motor.grafos.esquemas import (
    Alternativas,
    ConsultaBase,
    ContextoPedido,
    Decisao,
    Enquadramento,
    Estimativa,
    Leitura,
    RiscosDoPedido,
    validar_alternativas,
    validar_consulta,
    validar_enquadramento,
    validar_leitura,
    validar_riscos,
)
from prumo_motor.grafos.rito import (
    EntradaRecusada,
    PortaDoRito,
    RitoNaoAguarda,
    Situacao,
    metrica_json,
    problemas_pydantic,
)
from prumo_motor.grafos.rito import achado as _achado
from prumo_motor.ia.adaptador import IA

__all__ = ["EntradaRecusada", "PedidoForaDaBase", "RitoNaoAguarda", "Situacao", "limite_t"]


class EstadoRito(TypedDict, total=False):
    rito_id: str
    projeto: str
    projeto_nome: str
    pedido_texto: str
    solicitante: str
    data: str
    contexto: dict[str, Any]
    limiares: str
    estimativa: dict[str, Any] | None
    problemas_estimativa: list[str]
    leitura: dict[str, Any]
    enquadramento: dict[str, Any] | None
    consulta_base: dict[str, Any]
    riscos_novos: list[dict[str, Any]]
    classificacao: dict[str, Any]
    alternativas: dict[str, Any]
    publicados: dict[str, str]
    resposta: str
    decisao: dict[str, Any] | None
    problemas_decisao: list[str]
    contraria: bool
    data_decisao: str
    ata: str
    resposta_final: str
    achados: Annotated[list[dict[str, Any]], operator.add]
    chamadas: Annotated[list[dict[str, Any]], operator.add]


TEMA_DAS_REFS = {
    "eap": Tema.PLANEJAMENTO,
    "registro_riscos": Tema.RISCOS,
    "linha_de_base_custos": Tema.CUSTOS,
    "fonte_medicao": Tema.CONTROLE,
}

BASES_QUE_PRECISAM_DE_APROVACAO = ("eap", "linha_de_base_custos")


def _ctx(e: EstadoRito) -> ContextoPedido:
    return ContextoPedido.model_validate(e["contexto"])


def limite_t(ctx: ContextoPedido) -> Metrica:
    """T = tolerância de custo × ONT (glossário §5). O default vale, e o veredito diz que é."""
    tol = ctx.limiares_dominio().tolerancia_custo
    origem = f"calibrada: {tol.fonte}" if tol.fonte else "default do framework"
    return Metrica(
        "T",
        tol.valor * ctx.medicao.ont,
        "tolerância de custo × ONT",
        "R$",
        (f"tolerância {tol.valor:.0%} ({origem})", f"ONT da medição em {ctx.fonte_medicao}"),
    )


def construir_grafo(
    bib: Biblioteca, ia: IA, checkpointer: BaseCheckpointSaver | None = None
) -> Any:
    def conteudo(e: EstadoRito, ref: str) -> str:
        versao = bib.acervo(e["projeto"]).versao(RefVersao.ler(ref))
        assert versao is not None, f"{ref} validada no início do rito e sumiu"
        return versao.conteudo

    # -- nós --------------------------------------------------------------------------------

    def ler_pedido(e: EstadoRito) -> dict:
        pedido = texto.pedido_leitura(e)
        saida, chamada = chamar_agente(
            ia,
            Agente.ORQUESTRADOR,
            "ler_pedido",
            Leitura,
            pedido,
            partial(validar_leitura, recebido=pedido),
        )
        return {"leitura": json_do_modelo(saida), "chamadas": [chamada]}

    def enquadrar(e: EstadoRito) -> dict:
        saida, chamada = chamar_agente(
            ia,
            Agente.RESOLUCAO,
            "enquadrar",
            Enquadramento,
            texto.pedido_enquadramento(e),
            validar_enquadramento,
        )
        return {"enquadramento": json_do_modelo(saida), "chamadas": [chamada]}

    def exigir_estimativa(e: EstadoRito) -> dict:
        if e.get("estimativa"):
            return {}
        valor = interrupt(
            {
                "tipo": "estimativa",
                "pergunta": "Qual a estimativa do incremento, de quem executa? Informe valor "
                "(R$), base e quem estimou.",
                "lacuna": texto.lacuna_estimativa(e),
                "problemas": e.get("problemas_estimativa") or [],
                "resposta": texto.moldura_sem_estimativa(e),
            }
        )
        try:
            est = Estimativa.model_validate(valor)
        except pydantic.ValidationError as erro:
            return {"problemas_estimativa": problemas_pydantic(erro)}
        return {"estimativa": json_do_modelo(est), "problemas_estimativa": []}

    def consultar_base(e: EstadoRito) -> dict:
        ctx = _ctx(e)
        eap, registro = conteudo(e, ctx.eap), conteudo(e, ctx.registro_riscos)
        r, chamada = chamar_agente(
            ia,
            Agente.CUSTOS,
            "consultar_base",
            ConsultaBase,
            texto.pedido_consulta(e, eap, registro),
            validar_consulta,
        )
        prazo = f"antes da decisão de {ctx.alcada}"
        achados = []
        na_base = r.consta_na_linha_de_base and trecho_ancorado(r.trecho_da_eap, eap)
        if r.consta_na_linha_de_base and not na_base:
            achados.append(
                _achado(
                    "consultar_base",
                    f"A IA afirmou que o pedido consta na EAP, mas o trecho citado não está em "
                    f"{ctx.eap}: tratado como fora da linha de base (Art. 1).",
                    "conferir com o dono da EAP; se o item existir, rodar o rito de novo",
                    ctx.gp,
                    prazo,
                )
            )
        risco = (r.risco_correspondente or "").strip() or None
        ancorado = (
            risco is not None
            and trecho_ancorado(r.trecho_do_registro, registro)
            and re.search(rf"\b{re.escape(risco)}\b", r.trecho_do_registro or "", re.I)
        )
        if risco and not ancorado:
            achados.append(
                _achado(
                    "consultar_base",
                    f"A IA apontou o risco {risco} como correspondente, mas a linha citada não "
                    f"está em {ctx.registro_riscos}: tratado como sem risco correspondente.",
                    "conferir com o dono do registro de riscos",
                    ctx.gp,
                    prazo,
                )
            )
        consulta = {
            "na_linha_de_base": na_base,
            "item_da_eap": r.item_da_eap if na_base else None,
            "trecho_da_eap": r.trecho_da_eap if na_base else None,
            "risco_correspondente": risco if ancorado else None,
            "trecho_do_registro": r.trecho_do_registro if ancorado else None,
            "justificativa": r.justificativa,
        }
        return {"consulta_base": consulta, "achados": achados, "chamadas": [chamada]}

    def mapear_riscos(e: EstadoRito) -> dict:
        ctx = _ctx(e)
        t = limite_t(ctx)
        r, chamada = chamar_agente(
            ia,
            Agente.RISCOS,
            "mapear_riscos",
            RiscosDoPedido,
            texto.pedido_riscos(e, metrica_json(t), conteudo(e, ctx.registro_riscos)),
            validar_riscos,
        )
        novos = []
        for n, x in enumerate(r.riscos, 1):
            p = riscos.probabilidade(x.nota_p)
            i = riscos.impacto_custo(x.nota_i, t.valor)
            novos.append(
                {
                    "id": f"R-novo-{n}",
                    **x.model_dump(mode="json"),
                    "p": p.valor,
                    "formula_p": p.formula,
                    "impacto": i.valor,
                    "formula_i": i.formula,
                    "emv": p.valor * i.valor,
                    "dono": "[PENDENTE — a designar]",
                }
            )
        achados = []
        if novos:
            achados.append(
                _achado(
                    "mapear_riscos",
                    f"{len(novos)} risco(s) novo(s) com ID provisório e sem dono.",
                    "incorporar ao registro de riscos com ID definitivo, dono e resposta",
                    ctx.gp,
                    "na próxima versão do registro de riscos",
                )
            )
        return {"riscos_novos": novos, "achados": achados, "chamadas": [chamada]}

    def classificar(e: EstadoRito) -> dict:
        ctx = _ctx(e)
        lim = ctx.limiares_dominio()
        med = ctx.medicao.dominio()
        est, cons = e["estimativa"], e["consulta_base"]
        assert est is not None
        novos = [
            riscos.Risco(r["id"], r["p"], r["impacto"], r["nota_p"], r["nota_i"])
            for r in e["riscos_novos"]
        ]
        pedido = custos.Pedido(
            e["leitura"]["pedido"],
            est["valor"],
            f"{est['base']} — {est['quem']}",
            cons["na_linha_de_base"],
            cons["risco_correspondente"],
        )
        c = custos.classificar_pedido(
            pedido,
            custos.ContextoCusto(
                medicao=med,
                serie_idc=ctx.serie_idc,
                vp_restante_periodo=ctx.vp_restante_periodo,
                comprometido_periodo=ctx.comprometido_periodo,
                limiares=lim,
                plano_de_recuperacao=ctx.plano_de_recuperacao,
                contingencia_disponivel_com_dono=ctx.contingencia_disponivel_com_dono,
                riscos_novos=novos,
            ),
        )
        folga = ctx.vp_restante_periodo - ctx.comprometido_periodo
        classificacao = {
            "caixa": c.caixa.value,
            "caixa_nome": c.caixa.name,
            "farol": c.farol.value,
            "recomendacao": c.recomendacao.value,
            "recomendacao_nome": c.recomendacao.name,
            "custo_total": metrica_json(c.custo_total),
            "motivos": list(c.motivos),
            "folga": folga,
            "cabe_no_vp": folga >= est["valor"],
            "idc": evm.idc(med).valor,
            "va_acumulado": evm.va_acumulado(med).valor,
            "maturidade": evm.maturidade_idc(med, lim).value,
            "idc_sustentado": evm.idc_sustentado_abaixo(ctx.serie_idc, lim),
            "periodos_sustentado": evm.periodos_consecutivos_abaixo(
                ctx.serie_idc, lim.idc_bloqueio.valor
            ),
            "exposicao": sum(r.p * r.impacto for r in novos),
            "limiares": lim.declaracao(),
            "limite_t": metrica_json(limite_t(ctx)),
        }
        return {"classificacao": classificacao}

    def alternativas(e: EstadoRito) -> dict:
        recomendar = e["classificacao"]["recomendacao_nome"] == custos.Recomendacao.RECOMENDAR.name
        minimo = 1 if recomendar else 2
        r, chamada = chamar_agente(
            ia,
            Agente.GATES,
            "alternativas",
            Alternativas,
            texto.pedido_alternativas(e, minimo),
            partial(validar_alternativas, minimo=minimo),
        )
        dados = json_do_modelo(r)
        for a in dados["alternativas"]:
            a["letra"] = a["letra"].strip().upper()
        dados["recomendada"] = dados["recomendada"].strip().upper()
        if dados.get("continuidade"):
            dados["continuidade"] = dados["continuidade"].strip().upper()
        return {"alternativas": dados, "chamadas": [chamada]}

    def publicar_analise(e: EstadoRito) -> dict:
        ctx = _ctx(e)
        slug, rito = e["projeto"], e["rito_id"]
        nome = slug_do_titulo(e["leitura"]["titulo_curto"])
        motivador = Motivador(
            CategoriaMotivador.SOLICITACAO,
            f"pedido de {e['solicitante']} em {e['data']}: {e['leitura']['titulo_curto']}",
        )

        def pedido(documento: str, tema: Tema, autor: str, bases: list[str], corpo: str):
            return PedidoPublicacao(
                documento=documento,
                motivador=motivador,
                autor=autor,
                conteudo=corpo,
                classificacao=ctx.classificacao,
                bases=tuple(RefVersao.ler(b) for b in bases),
                tema=tema,
                tipo="provisorio",  # publicar_uma_vez escolhe o tipo livre
                estado=Estado.EM_REVISAO,
                solicitado_por=ctx.gp,
            )

        publicados: dict[str, str] = {}
        estado_parcial = {**e, "publicados": publicados}
        if e.get("enquadramento"):
            ref = publicar_uma_vez(
                bib,
                slug,
                rito,
                "enquadramento",
                f"enquadramento-pedido-{nome}",
                pedido(
                    f"Enquadramento do pedido — {e['leitura']['titulo_curto']}",
                    Tema.DIAGNOSTICOS,
                    Agente.RESOLUCAO.value,
                    [ctx.eap],
                    texto.artefato_enquadramento(estado_parcial),
                ),
            )
            publicados["enquadramento"] = str(ref)
        if e["riscos_novos"]:
            ref = publicar_uma_vez(
                bib,
                slug,
                rito,
                "riscos",
                f"riscos-pedido-{nome}",
                pedido(
                    f"Riscos criados pelo pedido — {e['leitura']['titulo_curto']}",
                    Tema.RISCOS,
                    Agente.RISCOS.value,
                    [ctx.registro_riscos],
                    texto.artefato_riscos(estado_parcial),
                ),
            )
            publicados["riscos"] = str(ref)
        bases = [ctx.eap, ctx.registro_riscos, ctx.linha_de_base_custos, ctx.fonte_medicao]
        bases += [publicados[k] for k in ("enquadramento", "riscos") if k in publicados]
        ref = publicar_uma_vez(
            bib,
            slug,
            rito,
            "analise",
            f"analise-pedido-{nome}",
            pedido(
                f"Análise do pedido fora da base — {e['leitura']['titulo_curto']}",
                Tema.CUSTOS,
                Agente.CUSTOS.value,
                bases,
                texto.artefato_analise(estado_parcial),
            ),
        )
        publicados["analise"] = str(ref)
        return {"publicados": publicados}

    def montar_resposta(e: EstadoRito) -> dict:
        return {"resposta": texto.resposta_analise(e)}

    def decidir(e: EstadoRito) -> dict:
        if e.get("decisao"):
            return {}
        alt = e["alternativas"]
        letras = [a["letra"] for a in alt["alternativas"]]
        valor = interrupt(
            {
                "tipo": "decisao",
                "pergunta": f"Decisão de {e['contexto']['alcada']}: qual alternativa?",
                "opcoes": letras,
                "recomendada": alt["recomendada"],
                "continuidade": alt.get("continuidade"),
                "analise": e["publicados"]["analise"],
                "problemas": e.get("problemas_decisao") or [],
                "resposta": e["resposta"],
            }
        )
        try:
            d = Decisao.model_validate(valor)
        except pydantic.ValidationError as erro:
            return {"problemas_decisao": problemas_pydantic(erro)}
        problemas = []
        if d.escolha not in letras:
            problemas.append(f"escolha '{d.escolha}' não está entre as alternativas {letras}")
        contraria = d.escolha != alt["recomendada"]
        if contraria and not (d.risco_aceito or "").strip():
            problemas.append(
                "decisão contrária à recomendação: informe o risco aceito e a reserva afetada "
                "(Art. 2) — é o que encerra o assunto"
            )
        if problemas:
            return {"problemas_decisao": problemas}
        return {
            "decisao": json_do_modelo(d),
            "contraria": contraria,
            "data_decisao": bib.hoje().isoformat(),
            "problemas_decisao": [],
        }

    def registrar_decisao(e: EstadoRito) -> dict:
        ctx = _ctx(e)
        d = e["decisao"]
        assert d is not None
        bases = [e["publicados"]["analise"]]
        bases += [e["publicados"][k] for k in ("riscos",) if k in e["publicados"]]
        ref = publicar_uma_vez(
            bib,
            e["projeto"],
            e["rito_id"],
            "ata",
            f"ata-decisao-pedido-{slug_do_titulo(e['leitura']['titulo_curto'])}",
            PedidoPublicacao(
                documento=f"Ata de decisão — pedido fora da base: {e['leitura']['titulo_curto']}",
                motivador=Motivador(
                    CategoriaMotivador.DECISAO,
                    f"{d['quem']} ({d['papel']}) decidiu {d['escolha']} em {e['data_decisao']}",
                ),
                autor=Agente.GATES.value,
                conteudo=texto.artefato_ata(e),
                classificacao=ctx.classificacao,
                bases=tuple(RefVersao.ler(b) for b in bases),
                tema=Tema.GOVERNANCA,
                tipo="provisorio",
                estado=Estado.APROVADO,
                aprovador=d["quem"],
                solicitado_por=ctx.gp,
            ),
        )
        achados = []
        if e["contraria"]:
            achados.append(
                _achado(
                    "registrar_decisao",
                    f"Decisão contrária à recomendação, registrada em {ref}.",
                    "registrar a questão e o risco aceito no registro de questões",
                    ctx.gp,
                    "até o próximo ciclo de controle",
                )
            )
        final = {**e, "ata": str(ref), "achados": [*e.get("achados", []), *achados]}
        return {
            "ata": str(ref),
            "achados": achados,
            "resposta_final": texto.resposta_decisao(final),
        }

    # -- arestas ----------------------------------------------------------------------------

    g = StateGraph(EstadoRito)
    for no in (
        ler_pedido,
        enquadrar,
        exigir_estimativa,
        consultar_base,
        mapear_riscos,
        classificar,
        alternativas,
        publicar_analise,
        montar_resposta,
        decidir,
        registrar_decisao,
    ):
        g.add_node(no.__name__, no)
    g.add_edge(START, "ler_pedido")
    g.add_conditional_edges(
        "ler_pedido",
        lambda e: "enquadrar" if e["leitura"]["solucao_embutida"] else "exigir_estimativa",
        ["enquadrar", "exigir_estimativa"],
    )
    g.add_edge("enquadrar", "exigir_estimativa")
    g.add_conditional_edges(
        "exigir_estimativa",
        lambda e: "consultar_base" if e.get("estimativa") else "exigir_estimativa",
        ["consultar_base", "exigir_estimativa"],
    )
    for a, b in (
        ("consultar_base", "mapear_riscos"),
        ("mapear_riscos", "classificar"),
        ("classificar", "alternativas"),
        ("alternativas", "publicar_analise"),
        ("publicar_analise", "montar_resposta"),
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


# ---------------------------------------------------------------------------------------------
# Porta do rito


class PedidoForaDaBase(PortaDoRito):
    """Porta do rito Pedido fora da base (iniciar; retomar e consultar vêm de `PortaDoRito`)."""

    def __init__(
        self,
        bib: Biblioteca,
        ia: IA,
        checkpointer: BaseCheckpointSaver | None = None,
        novo_id: Callable[[], str] = lambda: uuid.uuid4().hex,
    ) -> None:
        super().__init__(bib, construir_grafo(bib, ia, checkpointer), novo_id)

    def _validar(
        self, projeto: str, ctx: ContextoPedido
    ) -> tuple[str, list[str], list[dict[str, Any]]]:
        """Problemas impedem o rito; achados seguem com ele (crítica ao dado que chegou)."""
        try:
            acervo = self.bib.acervo(projeto)
        except ProjetoInexistente:
            return "", [f"projeto '{projeto}' não existe"], []
        problemas: list[str] = []
        achados: list[dict[str, Any]] = []
        for campo, tema in TEMA_DAS_REFS.items():
            ref = RefVersao.ler(getattr(ctx, campo))
            a = acervo.artefato(ref.id)
            if a is None:
                problemas.append(f"{campo}: {ref.id} não está no catálogo")
            elif a.tema is not tema:
                problemas.append(f"{campo}: {ref.id} é de {a.tema}, esperado {tema}")
            elif not a.vigente:
                problemas.append(f"{campo}: {ref.id} está {a.estado}")
            elif a.ultima.numero != ref.versao:
                problemas.append(f"{campo}: {ref} não é a versão vigente ({a.ultima.ref})")
            elif campo in BASES_QUE_PRECISAM_DE_APROVACAO and a.estado is not Estado.APROVADO:
                achados.append(
                    _achado(
                        "iniciar",
                        f"{ref} ({campo}) está {a.estado}: a classificação usa uma linha de base "
                        "que ainda não foi aprovada.",
                        "aprovar a linha de base (G1) ou tratar esta classificação como provisória",
                        ctx.gp,
                        f"antes da decisão de {ctx.alcada}",
                    )
                )
        return acervo.projeto.nome, problemas, achados

    def iniciar(
        self,
        projeto: str,
        pedido: str,
        solicitante: str,
        contexto: ContextoPedido | dict[str, Any],
        estimativa: Estimativa | dict[str, Any] | None = None,
        rito_id: str | None = None,
    ) -> Situacao:
        return self.comecar(
            *self.preparar(projeto, pedido, solicitante, contexto, estimativa, rito_id)
        )

    def preparar(
        self,
        projeto: str,
        pedido: str,
        solicitante: str,
        contexto: ContextoPedido | dict[str, Any],
        estimativa: Estimativa | dict[str, Any] | None = None,
        rito_id: str | None = None,
    ) -> tuple[str, dict[str, Any]]:
        """Confere a entrada; devolve o id do rito e o estado inicial, sem rodar o grafo."""
        problemas: list[str] = []
        try:
            ctx = ContextoPedido.model_validate(contexto)
            est = None if estimativa is None else Estimativa.model_validate(estimativa)
        except pydantic.ValidationError as erro:
            raise EntradaRecusada(problemas_pydantic(erro)) from erro
        if not pedido.strip():
            problemas.append("pedido vazio")
        if not solicitante.strip():
            problemas.append("solicitante sem nome")
        nome, problemas_ctx, achados = self._validar(projeto, ctx)
        problemas += problemas_ctx
        rito_id = self._reservar_id(rito_id, problemas)
        if problemas:
            raise EntradaRecusada(problemas)
        inicial: EstadoRito = {
            "rito_id": rito_id,
            "projeto": projeto,
            "projeto_nome": nome,
            "pedido_texto": pedido.strip(),
            "solicitante": solicitante.strip(),
            "data": self.bib.hoje().isoformat(),
            "contexto": ctx.model_dump(mode="json"),
            "limiares": ctx.limiares_dominio().declaracao(),
            "estimativa": None if est is None else json_do_modelo(est),
            "achados": achados,
            "chamadas": [],
        }
        return rito_id, dict(inicial)
