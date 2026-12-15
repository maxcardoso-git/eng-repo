"""Rito Ciclo de controle — a cadência, fecha no G3.

Fonte: `AGENTS.md` §3 e `prumo-orquestrador/references/ritos.md` §5 (sequência `controle` →
`custos` → `riscos` → `curador` → `gates`), `prumo-controle/SKILL.md` (status, mudanças),
`prumo-gates/references/gates-de-validacao.md` (checklist e limiares do G3) e o veredito de G3 de
`comum/exemplos-preenchidos.md` §3.

O rito não estima nem lê texto com IA: os números do período chegam no estado inicial, tirados
do registro na hora de abrir (a medição com a fonte, a série do IDC, a linha de base vigente, os
pedidos fora da base em aberto) — o G3 cita exatamente o que usou. O resto é código:

1. `coletar_periodo` — pendências do acervo e o registro de riscos vigente;
2. `varrer_acervo` — a varredura de saúde do G3 (o único momento recorrente do projeto);
3. `avaliar_g3` — faróis por dimensão (custo e risco bloqueiam: Art. 5), checklist e veredito;
4. `publicar_parecer` — o parecer (GOV), no mesmo formato a cada ciclo: custo → risco → prazo
   → escopo;
5. `decidir` — a decisão nominal de quem tem alçada (Art. 2);
6. `registrar_decisao` — a ata (GOV);
7. `encaminhar` — as pendências que a decisão cria, com dono e prazo (Art. 9): ressalvas, corte,
   replanejamento da linha de base (citando esta ata como decisão), riscos materializados.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from datetime import date, timedelta
from typing import Any, Literal, Self, TypedDict

import pydantic
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt
from pydantic import Field, field_validator, model_validator

from prumo_motor.biblioteca.armazem import ProjetoInexistente
from prumo_motor.biblioteca.modelo import (
    CategoriaMotivador,
    Classificacao,
    Estado,
    Motivador,
    RefVersao,
    Tema,
    TipoPendencia,
    normalizar,
)
from prumo_motor.biblioteca.operacoes import PedidoPendencia, PedidoPublicacao
from prumo_motor.biblioteca.servico import Biblioteca
from prumo_motor.dominio import evm
from prumo_motor.dominio.gates import (
    AvaliacaoDimensao,
    Dimensao,
    Veredito,
    farol_custo_g3,
    farol_prazo_g3,
    farol_risco_g3,
    veredito,
)
from prumo_motor.dominio.limiares import limiares_de
from prumo_motor.dominio.numero import Farol
from prumo_motor.dominio.riscos import PROBABILIDADE_POR_NOTA, Risco
from prumo_motor.dominio.ritos import Agente, Gate
from prumo_motor.grafos import ciclo_de_controle_texto as texto
from prumo_motor.grafos.comum import abrir_pendencia_uma_vez, json_do_modelo, publicar_uma_vez
from prumo_motor.grafos.esquemas import Decisao, Entrada, _nome_de_pessoa
from prumo_motor.grafos.rito import (
    EntradaRecusada,
    PortaDoRito,
    Situacao,
    achado,
    problemas_pydantic,
)

RITO = "Ciclo de controle"
DIAS_DE_PRAZO_SUGERIDO = 14  # o método não dá prazo padrão (ARQUITETURA, achado 31)

# ---------------------------------------------------------------------------------------------
# Entrada


class RiscoRevisto(Entrada):
    """Um risco do registro, reavaliado no período. "Alto" quem diz é o código, pelas notas."""

    id: str = Field(min_length=1)
    nota_p: int = Field(ge=1, le=5)
    nota_i: int = Field(ge=1, le=5)
    dono: str | None = None
    com_resposta: bool = False
    decisao_ccb: str | None = Field(
        default=None, description="ref da decisão que aceitou o risco sem resposta"
    )
    materializado: bool = False

    def dominio(self) -> Risco:
        return Risco(
            id=self.id,
            p=PROBABILIDADE_POR_NOTA[self.nota_p],
            impacto=0.0,
            nota_p=self.nota_p,
            nota_i=self.nota_i,
            dono=self.dono or None,
            com_resposta=self.com_resposta,
            decisao_ccb=self.decisao_ccb or None,
        )


class DimensaoInformada(Entrada):
    """Escopo/entrega ou qualidade: o farol vem com a evidência — "ok verbal" não passa."""

    farol: Literal["verde", "amarelo", "vermelho"]
    evidencia: str = Field(min_length=5, description="arquivo, ata ou métrica")


class EntradaControle(Entrada):
    projeto: str = Field(min_length=1)
    data_corte: date = Field(description="o período que o ciclo fecha: a data de corte da medição")
    gp: str
    alcada: str = Field(min_length=1, description="quem decide o G3: patrocinador, CCB")
    registro_riscos: str | None = Field(default=None, description="ref do registro de riscos")
    riscos: list[RiscoRevisto] = Field(default_factory=list)
    consumo_contingencia: float | None = Field(
        default=None, ge=0, description="R$ da contingência consumidos até a data de corte"
    )
    fonte_contingencia: str | None = None
    afeta_caminho_critico: bool = True
    trecho_final: bool = False
    escopo: DimensaoInformada | None = None
    qualidade: DimensaoInformada | None = None
    revisor_independente: str | None = None
    fonte_assegurador: str | None = None

    @field_validator("gp")
    @classmethod
    def _gp(cls, v: str) -> str:
        return _nome_de_pessoa(v, "gp")

    @field_validator("revisor_independente")
    @classmethod
    def _revisor(cls, v: str | None) -> str | None:
        return _nome_de_pessoa(v, "revisor_independente") if v and v.strip() else None

    @model_validator(mode="after")
    def _independente(self) -> Self:
        if self.revisor_independente and normalizar(self.revisor_independente) == normalizar(
            self.gp
        ):
            raise ValueError(
                "revisor_independente: não pode ser o GP — quem gerencia não assegura o próprio "
                "projeto (independência)"
            )
        return self


class DecisaoG3(Decisao):
    prazo: date | None = Field(default=None, description="prazo do plano (ressalvas, corte…)")
    dono: str | None = Field(default=None, description="quem conduz o plano; sem nome, o GP")

    @field_validator("dono")
    @classmethod
    def _dono(cls, v: str | None) -> str | None:
        return _nome_de_pessoa(v, "dono") if v and v.strip() else None


# As saídas do G3. Com veredito "segurar", cortar, replanejar e aportar seguem a recomendação —
# escolher entre elas é do patrocinador; "prosseguir" é a decisão contrária (Art. 2).
ALTERNATIVAS: dict[str, dict[str, str]] = {
    "P": {"titulo": "Prosseguir como está", "efeito": "o próximo ciclo acompanha"},
    "R": {
        "titulo": "Prosseguir com ressalvas",
        "efeito": "cada dimensão fora do verde ganha plano com dono e prazo",
    },
    "C": {
        "titulo": "Segurar e cortar escopo",
        "efeito": "cortar escopo equivalente ao déficit previsto (VNT) e registrar no log",
    },
    "L": {
        "titulo": "Segurar e replanejar",
        "efeito": "nova versão da linha de base, com esta ata como decisão ([P6] 4.6)",
    },
    "V": {
        "titulo": "Segurar e aportar verba",
        "efeito": "aporte com origem declarada; nova versão da linha de base com esta ata",
    },
}
ALINHADAS: dict[Veredito, tuple[str, ...]] = {
    Veredito.PROSSEGUIR: ("P",),
    Veredito.COM_RESSALVAS: ("R",),
    Veredito.SEGURAR: ("C", "L", "V"),
}
OPCOES: dict[Veredito, tuple[str, ...]] = {
    Veredito.PROSSEGUIR: ("P", "R", "C", "L", "V"),
    Veredito.COM_RESSALVAS: ("R", "P", "C", "L", "V"),
    Veredito.SEGURAR: ("C", "L", "V", "R", "P"),
}
PEDEM_PLANO = frozenset({"R", "C", "L", "V"})


class EstadoControle(TypedDict, total=False):
    rito_id: str
    projeto: str
    projeto_nome: str
    data: str
    aberto_por: str
    entrada: dict[str, Any]
    dados: dict[str, Any]
    limiares: str
    leitura: dict[str, Any]
    varredura: dict[str, Any]
    avaliacao: dict[str, Any]
    alternativas: dict[str, Any]
    publicados: dict[str, str]
    resposta: str
    decisao: dict[str, Any] | None
    problemas_decisao: list[str]
    contraria: bool
    data_decisao: str
    ata: str
    encaminhamentos: list[dict[str, Any]]
    resposta_final: str
    achados: list[dict[str, Any]]
    chamadas: list[dict[str, Any]]


def _entrada(e: EstadoControle) -> EntradaControle:
    return EntradaControle.model_validate(e["entrada"])


def _dimensao(d: AvaliacaoDimensao) -> dict[str, str]:
    return {"dimensao": d.dimensao.value, "farol": d.farol.name.lower(), "evidencia": d.evidencia}


def _dt(iso: str) -> str:
    return date.fromisoformat(iso).strftime("%d/%m/%Y")


def _br(v: float) -> str:
    return f"{v:.2f}".replace(".", ",")


ORDEM_DO_FAROL = {Farol.VERDE: 0, Farol.AMARELO: 1, Farol.VERMELHO: 2}

# ---------------------------------------------------------------------------------------------
# Grafo


def construir_grafo(
    bib: Biblioteca, ia: Any = None, checkpointer: BaseCheckpointSaver | None = None
) -> Any:

    def coletar_periodo(e: EstadoControle) -> dict:
        ent = _entrada(e)
        acervo = bib.acervo(e["projeto"])
        hoje = bib.hoje()
        abertas = [p for p in acervo.pendencias if p.aberta]
        registro = ent.registro_riscos
        if not registro:
            ris = [a for a in acervo.vigentes() if a.tema is Tema.RISCOS]
            registro = str(ris[0].ultima.ref) if len(ris) == 1 else None
        return {
            "leitura": {
                "pendencias_abertas": len(abertas),
                "pendencias_vencidas": [
                    {"numero": p.numero, "descricao": p.descricao, "dono": p.dono}
                    for p in abertas
                    if p.prazo < hoje
                ],
                "registro_riscos": registro,
            }
        }

    def varrer_acervo(e: EstadoControle) -> dict:
        if e.get("varredura"):
            return {}
        r = bib.varrer(e["projeto"], Gate.G3, _entrada(e).gp)
        return {
            "varredura": {
                "data": r.data.isoformat(),
                "conclusao": r.conclusao.value,
                "itens": [
                    {"verificacao": v.verificacao.value[1], "itens": list(v.itens)}
                    for v in r.verificacoes
                    if v.itens
                ],
            }
        }

    def avaliar_g3(e: EstadoControle) -> dict:
        ent, dados = _entrada(e), e["dados"]
        lim = limiares_de(dados.get("calibracao"))  # os do projeto na data de corte
        m, base = dados.get("medicao"), dados.get("base")
        corte = _dt(ent.data_corte.isoformat())
        prazo = "até o próximo ciclo de controle"
        dims: list[AvaliacaoDimensao] = []
        achados: list[dict[str, Any]] = []

        # custo
        if m is None:
            dims.append(
                AvaliacaoDimensao(
                    Dimensao.CUSTO,
                    Farol.AMARELO,
                    f"sem medição na data de corte {corte}: o status do período é 'sem "
                    "medição' — e essa é a informação do período (Art. 9)",
                )
            )
            achados.append(
                achado(
                    "avaliar_g3",
                    f"Sem medição registrada para {corte}.",
                    "registrar a medição do período a partir do status (CTL)",
                    ent.gp,
                    prazo,
                )
            )
        else:
            med = evm.Medicao(vp=m["vp"], va=m["va"], cr=m["cr"], ont=m["ont"])
            dims.append(farol_custo_g3(med, dados.get("serie_idc") or [], lim))
        if m is not None and base is None:
            achados.append(
                achado(
                    "avaliar_g3",
                    "ONT sem linha de base registrada: vem do status, sem controle de mudança.",
                    "registrar a linha de base a partir do documento de custos aprovado",
                    ent.gp,
                    prazo,
                )
            )

        # risco: os reavaliados no formulário; sem eles, os do registro de riscos (como estavam
        # na data de corte), e a reserva registrada contra o avanço
        registrados = dados.get("riscos_registrados") or {}
        reserva = registrados.get("reserva") or {}
        abertos_reg = [
            Risco(
                id=x["codigo"],
                p=PROBABILIDADE_POR_NOTA[x["nota_p"]],
                impacto=x.get("impacto") or 0.0,
                nota_p=x["nota_p"],
                nota_i=x["nota_i"],
                dono=x.get("dono"),
                com_resposta=x["com_resposta"],
                decisao_ccb=x.get("decisao_ccb"),
            )
            for x in registrados.get("itens") or []
            if x["situacao"] == "aberto"
        ]
        if not ent.riscos and abertos_reg:
            consumo = ent.consumo_contingencia
            if consumo is not None and base and base.get("contingencia"):
                consumo = consumo / base["contingencia"]
            elif consumo is None:
                consumo = reserva.get("consumo")
            else:
                consumo = None
            avanco = m["va"] / m["ont"] if m else 0.0
            d = farol_risco_g3(
                abertos_reg,
                lim,
                consumo,
                avanco,
                contingencia_esgotada_sem_replanejamento=bool(reserva.get("esgotada")),
            )
            materializados = registrados.get("materializados") or []
            dims.append(
                AvaliacaoDimensao(
                    d.dimensao,
                    d.farol,
                    f"registro de riscos (dado): {d.evidencia}"
                    + (f"; materializados: {', '.join(materializados)}" if materializados else ""),
                )
            )
            if reserva.get("esgotada"):
                achados.append(
                    achado(
                        "avaliar_g3",
                        "Contingência esgotada — sem replanejamento, bloqueia a recomendação.",
                        "replanejar (nova linha de base) ou pedir reserva de gerenciamento ao "
                        "patrocinador",
                        ent.gp,
                        prazo,
                    )
                )
        elif not ent.riscos:
            dims.append(
                AvaliacaoDimensao(
                    Dimensao.RISCO,
                    Farol.AMARELO,
                    "riscos não reavaliados no período"
                    + (f" (registro {r})" if (r := e["leitura"].get("registro_riscos")) else ""),
                )
            )
            achados.append(
                achado(
                    "avaliar_g3",
                    "Riscos não reavaliados neste ciclo.",
                    "reavaliar os riscos altos do registro (P×I, dono, resposta)",
                    ent.gp,
                    prazo,
                )
            )
        else:
            consumo = None
            if ent.consumo_contingencia is not None and base and base.get("contingencia"):
                consumo = ent.consumo_contingencia / base["contingencia"]
            avanco = m["va"] / m["ont"] if m else 0.0
            d = farol_risco_g3([r.dominio() for r in ent.riscos], lim, consumo, avanco)
            fonte = e["leitura"].get("registro_riscos")
            dims.append(
                AvaliacaoDimensao(
                    d.dimensao, d.farol, (f"{fonte}: " if fonte else "") + d.evidencia
                )
            )
            if ent.consumo_contingencia is not None and consumo is None:
                achados.append(
                    achado(
                        "avaliar_g3",
                        "Consumo de contingência informado, mas a linha de base não registra a "
                        "contingência: não há saldo para comparar com o avanço.",
                        "registrar a contingência na linha de base",
                        ent.gp,
                        prazo,
                    )
                )

        # prazo: IDP; no trecho final, IDP(t) (Earned Schedule) — e os marcos, sempre
        indic = (m or {}).get("indicadores") or {}
        idp, idp_t = indic.get("idp"), indic.get("idp_t")
        if idp is None:
            prazo_av = AvaliacaoDimensao(
                Dimensao.PRAZO, Farol.AMARELO, "sem IDP no período: sem medição"
            )
        elif ent.trecho_final and idp_t is not None:
            d = farol_prazo_g3(idp_t, lim, ent.afeta_caminho_critico, trecho_final=False)
            onde = "no caminho crítico" if ent.afeta_caminho_critico else "fora do caminho crítico"
            prazo_av = AvaliacaoDimensao(
                Dimensao.PRAZO,
                d.farol,
                f"IDP(t) {_br(idp_t)} — Earned Schedule (ES/AT), VPr(t) "
                f"{indic.get('vpr_t_dias'):+.0f} dias; o IDP clássico ({_br(idp)}) converge a "
                f"1,0 no trecho final; {onde}",
            )
        else:
            prazo_av = farol_prazo_g3(idp, lim, ent.afeta_caminho_critico, ent.trecho_final)
        marcos = dados.get("marcos") or []
        fora = [x for x in marcos if x["farol"] != "verde"]
        if fora:
            pior = Farol.VERMELHO if any(x["farol"] == "vermelho" for x in fora) else Farol.AMARELO
            descricao = "; ".join(
                f"{x['codigo']}{' (contratual)' if x['contratual'] else ''} "
                f"{x['deslize_dias']:+d} dias{' — vencido sem conclusão' if x['vencido'] else ''}"
                for x in fora
            )
            prazo_av = AvaliacaoDimensao(
                Dimensao.PRAZO,
                max(prazo_av.farol, pior, key=ORDEM_DO_FAROL.__getitem__),
                f"{prazo_av.evidencia}; marcos fora do prazo: {descricao}",
            )
            contratuais = [x["codigo"] for x in fora if x["contratual"]]
            if contratuais:
                achados.append(
                    achado(
                        "avaliar_g3",
                        f"Marco contratual fora do prazo ({', '.join(contratuais)}): origem de "
                        "multa e de pleito.",
                        "registrar o evento e notificar no prazo contratual (checklist do G3)",
                        ent.gp,
                        prazo,
                    )
                )
        elif marcos:
            prazo_av = AvaliacaoDimensao(
                Dimensao.PRAZO,
                prazo_av.farol,
                f"{prazo_av.evidencia}; {len(marcos)} marcos no prazo",
            )
        dims.append(prazo_av)

        # escopo e qualidade: o que a pessoa informou, com evidência; sem ela, as entregas
        # registradas falam pelo escopo; sem nada, é lacuna
        entregas = dados.get("entregas") or {}
        for dim, informada in (
            (Dimensao.ESCOPO, ent.escopo),
            (Dimensao.QUALIDADE, ent.qualidade),
        ):
            if not informada and dim is Dimensao.ESCOPO and entregas.get("itens"):
                pendentes = entregas["verificadas_sem_aceite"]
                cobertura = entregas.get("cobertura")
                dims.append(
                    AvaliacaoDimensao(
                        dim,
                        Farol.AMARELO if pendentes else Farol.VERDE,
                        f"{entregas['aceitas']} de {len(entregas['itens'])} entrega(s) aceita(s)"
                        + (
                            f"; {pendentes} verificada(s) aguardando aceite (5.5)"
                            if pendentes
                            else ""
                        )
                        + f"; VA reconhecido {texto.reais(entregas['va_reconhecido'])}"
                        + (f" ({cobertura:.0%} do ONT coberto)" if cobertura else ""),
                    )
                )
                continue
            if informada:
                dims.append(
                    AvaliacaoDimensao(dim, Farol[informada.farol.upper()], informada.evidencia)
                )
            else:
                dims.append(
                    AvaliacaoDimensao(
                        dim, Farol.AMARELO, "sem evidência informada no período — lacuna (Art. 9)"
                    )
                )

        # mudanças: pedido fora da base sem decisão, ONT que diverge da base
        mudancas = dados.get("mudancas") or []
        divergentes = dados.get("ont_divergentes") or 0
        if mudancas or divergentes:
            partes = []
            if mudancas:
                partes.append(f"{len(mudancas)} pedido(s) fora da base aguardando decisão")
            if divergentes:
                partes.append(f"{divergentes} medição(ões) com ONT diferente da linha de base")
            dims.append(AvaliacaoDimensao(Dimensao.MUDANCAS, Farol.AMARELO, "; ".join(partes)))
            if divergentes:
                achados.append(
                    achado(
                        "avaliar_g3",
                        "ONT medido diverge da linha de base: mudança em execução sem "
                        "aprovação (prumo-controle, Frente 2).",
                        "levar a mudança à alçada e registrar a nova versão da base, ou "
                        "corrigir o status",
                        ent.gp,
                        prazo,
                    )
                )
        else:
            dims.append(
                AvaliacaoDimensao(
                    Dimensao.MUDANCAS,
                    Farol.VERDE,
                    "nenhum pedido fora da base aguardando decisão; ONT conforme a linha de base",
                )
            )

        # asseguração independente
        if ent.revisor_independente:
            dims.append(
                AvaliacaoDimensao(
                    Dimensao.ASSEGURACAO,
                    Farol.VERDE,
                    f"revisão de {ent.revisor_independente}"
                    + (f" ({ent.fonte_assegurador})" if ent.fonte_assegurador else ""),
                )
            )

        r = veredito(dims, lim, papel_que_decide=ent.alcada)
        varredura = e.get("varredura") or {}
        if varredura and varredura.get("conclusao") != "acervo confiável":
            achados.append(
                achado(
                    "varrer_acervo",
                    f"Varredura do acervo: {varredura.get('conclusao')}.",
                    "tratar os itens da varredura antes do próximo ciclo",
                    ent.gp,
                    prazo,
                )
            )
        alinhadas = ALINHADAS[r.veredito]
        return {
            "avaliacao": {
                "veredito": r.veredito.value,
                "veredito_chave": r.veredito.name,
                "dimensoes": [_dimensao(d) for d in r.avaliacoes],
                "natureza": r.natureza,
                "pendencias": list(r.pendencias),
                "declaracao_limiares": r.declaracao_limiares,
                "checklist": texto.checklist(ent, dados, varredura, r),
            },
            "alternativas": {
                "alternativas": [
                    {"letra": k, **ALTERNATIVAS[k], "alinhada": k in alinhadas}
                    for k in OPCOES[r.veredito]
                ],
                "recomendada": alinhadas[0] if len(alinhadas) == 1 else None,
                "alinhadas": list(alinhadas),
            },
            "achados": [*e.get("achados", []), *achados],
        }

    def publicar_parecer(e: EstadoControle) -> dict:
        if (e.get("publicados") or {}).get("parecer"):
            return {}
        ent, dados = _entrada(e), e["dados"]
        bases = [b for b in (dados.get("fonte_medicao"), (dados.get("base") or {}).get("fonte"))]
        bases.append(e["leitura"].get("registro_riscos"))
        refs = tuple(dict.fromkeys(RefVersao.ler(b) for b in bases if b))
        ref = publicar_uma_vez(
            bib,
            e["projeto"],
            e["rito_id"],
            "parecer",
            f"parecer-g3-{ent.data_corte.isoformat()}",
            PedidoPublicacao(
                documento=f"Parecer do G3 — período {_dt(ent.data_corte.isoformat())}",
                motivador=Motivador(
                    CategoriaMotivador.CADENCIA,
                    f"ciclo de controle do período {_dt(ent.data_corte.isoformat())}",
                ),
                autor=Agente.GATES.value,
                conteudo=texto.parecer(e),
                classificacao=Classificacao.CONFIDENCIAL_CLIENTE,
                bases=refs,
                tema=Tema.GOVERNANCA,
                tipo="parecer-g3",
                gate=Gate.G3,
                solicitado_por=ent.gp,
            ),
        )
        return {"publicados": {**(e.get("publicados") or {}), "parecer": str(ref)}}

    def montar_resposta(e: EstadoControle) -> dict:
        return {"resposta": texto.resposta(e)}

    def decidir(e: EstadoControle) -> dict:
        if e.get("decisao"):
            return {}
        alt = e["alternativas"]
        letras = [a["letra"] for a in alt["alternativas"]]
        valor = interrupt(
            {
                "tipo": "decisao",
                "pergunta": f"Decisão de {e['entrada']['alcada']} no G3: qual saída?",
                "opcoes": letras,
                "recomendada": alt["recomendada"],
                "alinhadas": alt["alinhadas"],
                "recomendacao": f"{e['avaliacao']['veredito']} — "
                + " ou ".join(
                    f"{a['letra']} ({a['titulo'].lower()})"
                    for a in alt["alternativas"]
                    if a["alinhada"]
                ),
                "analise": e["publicados"]["parecer"],
                "problemas": e.get("problemas_decisao") or [],
                "resposta": e["resposta"],
            }
        )
        try:
            d = DecisaoG3.model_validate(valor)
        except pydantic.ValidationError as erro:
            return {"problemas_decisao": problemas_pydantic(erro)}
        problemas = []
        if d.escolha not in letras:
            problemas.append(f"escolha '{d.escolha}' não está entre as saídas {letras}")
        contraria = d.escolha not in alt["alinhadas"]
        if contraria and not (d.risco_aceito or "").strip():
            problemas.append(
                "decisão contrária à recomendação: informe o risco aceito e a reserva afetada "
                "(Art. 2) — é o que encerra o assunto"
            )
        if d.escolha in PEDEM_PLANO and d.prazo is None:
            problemas.append("prazo: a saída escolhida pede plano datado (G3, 'com ressalvas')")
        if d.prazo is not None and d.prazo < bib.hoje():
            problemas.append("prazo: no passado — o plano é daqui para a frente")
        if problemas:
            return {"problemas_decisao": problemas}
        return {
            "decisao": json_do_modelo(d),
            "contraria": contraria,
            "data_decisao": bib.hoje().isoformat(),
            "problemas_decisao": [],
        }

    def registrar_decisao(e: EstadoControle) -> dict:
        ent, d = _entrada(e), e["decisao"]
        assert d is not None
        corte = _dt(ent.data_corte.isoformat())
        ref = publicar_uma_vez(
            bib,
            e["projeto"],
            e["rito_id"],
            "ata",
            f"ata-g3-{ent.data_corte.isoformat()}",
            PedidoPublicacao(
                documento=f"Ata do G3 — período {corte}",
                motivador=Motivador(
                    CategoriaMotivador.DECISAO,
                    f"{d['quem']} ({d['papel']}) decidiu {d['escolha']} em {e['data_decisao']}",
                ),
                autor=Agente.GATES.value,
                conteudo=texto.ata(e),
                classificacao=Classificacao.CONFIDENCIAL_CLIENTE,
                bases=(RefVersao.ler(e["publicados"]["parecer"]),),
                tema=Tema.GOVERNANCA,
                tipo="ata-g3",
                gate=Gate.G3,
                estado=Estado.APROVADO,
                aprovador=d["quem"],
                solicitado_por=ent.gp,
            ),
        )
        achados = []
        if e["contraria"]:
            achados.append(
                achado(
                    "registrar_decisao",
                    f"Decisão contrária à recomendação, registrada em {ref}.",
                    "registrar a questão e o risco aceito no registro de questões",
                    ent.gp,
                    "até o próximo ciclo de controle",
                )
            )
        return {"ata": str(ref), "achados": [*e.get("achados", []), *achados]}

    def encaminhar(e: EstadoControle) -> dict:
        ent, d, dados = _entrada(e), e["decisao"], e["dados"]
        assert d is not None
        ata = RefVersao.ler(e["ata"])
        dono = d.get("dono") or ent.gp
        prazo = (
            date.fromisoformat(d["prazo"])
            if d.get("prazo")
            else bib.hoje() + timedelta(days=DIAS_DE_PRAZO_SUGERIDO)
        )
        corte = _dt(ent.data_corte.isoformat())
        base = dados.get("base")
        versao_nova = (base["versao"] + 1) if base else 1
        vnt = ((dados.get("medicao") or {}).get("indicadores") or {}).get("vnt")
        itens: list[tuple[str, str, str]] = []  # descrição, por que importa, consequência
        escolha = d["escolha"]
        if escolha == "R":
            for dim in e["avaliacao"]["dimensoes"]:
                if dim["farol"] != "verde":
                    itens.append(
                        (
                            f"Ressalva do G3 ({corte}) — {dim['dimensao']}: {dim['evidencia']}",
                            "'Com ressalvas' exige plano datado para cada dimensão fora do verde",
                            "a ressalva vira achado no próximo G3",
                        )
                    )
        elif escolha == "C":
            itens.append(
                (
                    "Cortar escopo equivalente ao déficit previsto"
                    + (f" (VNT {texto.reais(vnt)})" if vnt is not None else "")
                    + " e registrar no log de mudanças",
                    "Decisão do G3 de segurar novo desenvolvimento fora da linha de base",
                    "o déficit segue projetado no ENT",
                )
            )
        elif escolha in ("L", "V"):
            motivo = "replanejamento" if escolha == "L" else "aporte de verba (origem declarada)"
            itens.append(
                (
                    f"Registrar a linha de base v{versao_nova} ({motivo}) com {ata} como decisão "
                    "e a versão nova do documento de custos",
                    "Mudança de linha de base só vale registrada (prumo-controle, Frente 2)",
                    "as medições seguem contra a base antiga",
                )
            )
        for r in ent.riscos:
            if r.materializado:
                itens.append(
                    (
                        f"Risco {r.id} materializado: tratar como questão (registro de questões)",
                        "Materializado vira questão (G3)",
                        "o risco segue contado como incerteza",
                    )
                )
        if dados.get("medicao") is None:
            itens.append(
                (
                    f"Medição do período {corte} ausente",
                    "Sem medição, o status é 'sem medição' (Art. 9)",
                    "o próximo G3 também fica sem dado",
                )
            )
        feitos = []
        for descricao, por_que, consequencia in itens:
            n = abrir_pendencia_uma_vez(
                bib,
                e["projeto"],
                PedidoPendencia(
                    tipo=TipoPendencia.LACUNA,
                    descricao=descricao,
                    por_que_importa=por_que,
                    consequencia=consequencia,
                    dono=dono,
                    prazo=prazo,
                    gate=Gate.G3,
                    referencia=ata,
                ),
            )
            feitos.append(
                {"numero": n, "descricao": descricao, "dono": dono, "prazo": prazo.isoformat()}
            )
        final = {**e, "encaminhamentos": feitos}
        return {"encaminhamentos": feitos, "resposta_final": texto.resposta_decisao(final)}

    g = StateGraph(EstadoControle)
    for no in (
        coletar_periodo,
        varrer_acervo,
        avaliar_g3,
        publicar_parecer,
        montar_resposta,
        decidir,
        registrar_decisao,
        encaminhar,
    ):
        g.add_node(no.__name__, no)
    g.add_edge(START, "coletar_periodo")
    for a, b in (
        ("coletar_periodo", "varrer_acervo"),
        ("varrer_acervo", "avaliar_g3"),
        ("avaliar_g3", "publicar_parecer"),
        ("publicar_parecer", "montar_resposta"),
        ("montar_resposta", "decidir"),
    ):
        g.add_edge(a, b)
    g.add_conditional_edges(
        "decidir",
        lambda e: "registrar_decisao" if e.get("decisao") else "decidir",
        ["registrar_decisao", "decidir"],
    )
    g.add_edge("registrar_decisao", "encaminhar")
    g.add_edge("encaminhar", END)
    return g.compile(checkpointer=checkpointer or InMemorySaver())


# ---------------------------------------------------------------------------------------------
# Porta do rito


class CicloDeControle(PortaDoRito):
    """Porta do rito Ciclo de controle. `dados` é o retrato do período tirado do registro."""

    def __init__(
        self,
        bib: Biblioteca,
        ia: Any = None,
        checkpointer: BaseCheckpointSaver | None = None,
        novo_id: Callable[[], str] = lambda: uuid.uuid4().hex,
    ) -> None:
        super().__init__(bib, construir_grafo(bib, ia, checkpointer), novo_id)

    def iniciar(
        self,
        entrada: EntradaControle | dict[str, Any],
        dados: dict[str, Any],
        aberto_por: str,
        rito_id: str | None = None,
    ) -> Situacao:
        return self.comecar(*self.preparar(entrada, dados, aberto_por, rito_id))

    def preparar(
        self,
        entrada: EntradaControle | dict[str, Any],
        dados: dict[str, Any],
        aberto_por: str,
        rito_id: str | None = None,
    ) -> tuple[str, dict[str, Any]]:
        try:
            ent = EntradaControle.model_validate(entrada)
        except pydantic.ValidationError as erro:
            raise EntradaRecusada(problemas_pydantic(erro)) from erro
        problemas: list[str] = []
        try:
            acervo = self.bib.acervo(ent.projeto)
        except ProjetoInexistente:
            raise EntradaRecusada([f"projeto '{ent.projeto}' não existe"]) from None
        if ent.data_corte > self.bib.hoje():
            problemas.append("data_corte: no futuro — o ciclo fecha um período que já passou")
        refs = {
            "registro_riscos": (ent.registro_riscos, Tema.RISCOS),
            "fonte_contingencia": (ent.fonte_contingencia, None),
            "fonte_assegurador": (ent.fonte_assegurador, None),
        }
        refs |= {f"riscos.{r.id}.decisao_ccb": (r.decisao_ccb, None) for r in ent.riscos}
        for campo, (valor, tema) in refs.items():
            if not valor:
                continue
            try:
                ref = RefVersao.ler(valor)
            except ValueError:
                problemas.append(f"{campo}: escreva a referência como RIS-001 v1")
                continue
            a = acervo.artefato(ref.id)
            if a is None or acervo.versao(ref) is None:
                problemas.append(f"{campo}: {ref} não está no catálogo do projeto (Art. 4)")
            elif tema is not None and a.tema is not tema:
                problemas.append(f"{campo}: {ref} não é de {tema.value}")
        if ent.consumo_contingencia is not None and not ent.fonte_contingencia:
            problemas.append(
                "fonte_contingencia: o consumo de reserva vem com a fonte (Art. 6) — o status "
                "ou o controle de reservas"
            )
        ids = [r.id for r in ent.riscos]
        if len(ids) != len(set(ids)):
            problemas.append("riscos: o mesmo risco aparece duas vezes")
        rito_id = self._reservar_id(rito_id, problemas)
        if problemas:
            raise EntradaRecusada(problemas)
        inicial: EstadoControle = {
            "rito_id": rito_id,
            "projeto": ent.projeto,
            "projeto_nome": acervo.projeto.nome,
            "data": self.bib.hoje().isoformat(),
            "aberto_por": aberto_por,
            "entrada": json_do_modelo(ent),
            "dados": dados,
            "limiares": limiares_de(dados.get("calibracao")).declaracao(),
            "achados": [],
            "chamadas": [],
        }
        return rito_id, dict(inicial)
