"""Rito Encerramento — fim de fase ou de projeto, fecha no G4.

Fonte: `AGENTS.md` §3 e `prumo-orquestrador/references/ritos.md` §7 (sequência `gates` → `custos` →
`curador`), o checklist do G4 em `prumo-gates/references/gates-de-validacao.md` e a revisão de
benefício de `prumo-gates/SKILL.md`: **o projeto não encerra sem comparar o resultado com o
business case** — e, quando o benefício ainda não é medível, sem registrar quem mede, quando e com
qual métrica.

Como o Ciclo de controle, sem IA: o retrato final (última medição, linha de base, entregas, marcos,
riscos abertos e reserva) vem do registro ao abrir; o resto é código e decisão nominal.

1. `coletar_encerramento` — pendências abertas do acervo;
2. `varrer_acervo` — a varredura final (G4), antes de transferir o acervo;
3. `avaliar_g4` — o checklist do G4 item a item e o veredito;
4. `publicar_relatorio` — o relatório final (`ENC`): escopo, prazo, custo real × linha de base,
   riscos residuais, benefício, lições, contratos, reserva;
5. `decidir` — encerrar, encerrar com ressalvas (plano datado) ou não encerrar ainda;
6. `registrar_decisao` — a ata (`GOV`);
7. `encaminhar` — pendências com dono e prazo: a medição futura do benefício (com quem mede e
   quando), as ressalvas, as ações das lições, o que falta para encerrar.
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
from prumo_motor.dominio.limiares import limiares_de
from prumo_motor.dominio.ritos import Agente, Gate
from prumo_motor.grafos import encerramento_texto as texto
from prumo_motor.grafos.ciclo_de_controle import DecisaoG3
from prumo_motor.grafos.comum import abrir_pendencia_uma_vez, json_do_modelo, publicar_uma_vez
from prumo_motor.grafos.esquemas import Entrada, _nome_de_pessoa
from prumo_motor.grafos.rito import (
    EntradaRecusada,
    PortaDoRito,
    Situacao,
    achado,
    problemas_pydantic,
)

RITO = "Encerramento"
DIAS_DE_PRAZO_SUGERIDO = 14

# ---------------------------------------------------------------------------------------------
# Entrada


class Beneficio(Entrada):
    """A revisão de benefício contra o business case — ou, se ainda não é medível, quem mede,
    quando e com qual métrica."""

    business_case: str | None = Field(default=None, description="ref do business case")
    resultado: str | None = Field(default=None, description="o que foi obtido, com a evidência")
    quem_mede: str | None = None
    quando: date | None = None
    metrica: str | None = None

    @field_validator("quem_mede")
    @classmethod
    def _quem(cls, v: str | None) -> str | None:
        return _nome_de_pessoa(v, "quem_mede") if v and v.strip() else None


class Licao(Entrada):
    """Lição acionável — não retro informal: o que aprendemos, o que muda e quem faz."""

    licao: str = Field(min_length=10)
    acao: str = Field(min_length=5)
    dono: str

    @field_validator("dono")
    @classmethod
    def _dono(cls, v: str) -> str:
        return _nome_de_pessoa(v, "dono")


class Residual(Entrada):
    """O risco que fica aberto ao encerrar passa a ter dono na operação."""

    codigo: str = Field(min_length=1)
    dono_operacional: str

    @field_validator("dono_operacional")
    @classmethod
    def _dono(cls, v: str) -> str:
        return _nome_de_pessoa(v, "dono_operacional")


class EntradaEncerramento(Entrada):
    projeto: str = Field(min_length=1)
    alcance: Literal["projeto", "fase"] = "projeto"
    data: date = Field(description="a data do encerramento")
    gp: str
    alcada: str = Field(min_length=1)
    beneficio: Beneficio = Field(default_factory=Beneficio)
    licoes: list[Licao] = Field(default_factory=list)
    residuais: list[Residual] = Field(default_factory=list)
    contratos: str | None = Field(
        default=None, description="estado explícito dos contratos e pleitos, com a fonte"
    )
    reserva_nao_usada: Literal["devolver", "registrar"] | None = None
    transferencia: str | None = Field(default=None, description="destino do acervo")
    revisor_independente: str | None = None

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


ALTERNATIVAS: dict[str, dict[str, str]] = {
    "E": {"titulo": "Encerrar", "efeito": "o projeto fecha; o benefício segue com quem mede"},
    "R": {
        "titulo": "Encerrar com ressalvas",
        "efeito": "fecha com plano datado para cada item fora do checklist",
    },
    "N": {
        "titulo": "Não encerrar ainda",
        "efeito": "o que falta vira pendência; o G4 roda de novo quando estiver pronto",
    },
}
PEDEM_PLANO = frozenset({"R", "N"})

Veredito = Literal["Recomendo encerrar", "Encerrar com ressalvas", "Não encerrar ainda"]


class EstadoEncerramento(TypedDict, total=False):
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


def _entrada(e: EstadoEncerramento) -> EntradaEncerramento:
    return EntradaEncerramento.model_validate(e["entrada"])


def _dt(iso: str) -> str:
    return date.fromisoformat(iso).strftime("%d/%m/%Y")


def checklist_g4(
    ent: EntradaEncerramento, dados: dict[str, Any], varredura: dict[str, Any]
) -> list[dict[str, Any]]:
    """O checklist do G4 item a item: (item, ok, nota, bloqueia)."""
    entregas = dados.get("entregas") or {}
    itens_e = entregas.get("itens") or []
    nao_aceitas = [x["codigo"] for x in itens_e if x["situacao"] != "aceita"]
    m = dados.get("medicao")
    riscos = dados.get("riscos_abertos") or []
    com_dono = {r.codigo for r in ent.residuais}
    sem_dono_op = [r["codigo"] for r in riscos if r["codigo"] not in com_dono]
    b = ent.beneficio
    medido = bool(b.resultado and b.resultado.strip())
    agendado = bool(b.quem_mede and b.quando and b.metrica)
    saldo = (dados.get("reserva") or {}).get("saldo")
    # o tema 10-encerramento vazio é o que este rito preenche com o relatório final
    pendentes_do_acervo = [
        item
        for v in varredura.get("itens") or []
        for item in v["itens"]
        if not item.startswith(Tema.ENCERRAMENTO.value)
    ]
    projeto = ent.alcance == "projeto"
    return [
        {
            "item": "Entregas aceitas formalmente (termo de aceite)",
            "ok": bool(itens_e) and not nao_aceitas,
            "nota": (
                "nenhuma entrega registrada"
                if not itens_e
                else (f"sem aceite: {', '.join(nao_aceitas)}" if nao_aceitas else "todas aceitas")
            ),
            "bloqueia": projeto and bool(nao_aceitas),
        },
        {
            "item": "Relatório final: escopo, prazo, custo real × linha de base, riscos residuais",
            "ok": m is not None,
            "nota": "sem medição final" if m is None else f"última medição {_dt(m['data_corte'])}",
            "bloqueia": False,
        },
        {
            "item": "Revisão de benefício contra o business case",
            "ok": medido or agendado,
            "nota": (
                "resultado comparado"
                if medido
                else (
                    f"medir: {b.metrica} — {b.quem_mede}, até {b.quando:%d/%m/%Y}"
                    if agendado and b.quando
                    else "sem resultado e sem quem mede, quando e com qual métrica"
                )
            ),
            "bloqueia": not (medido or agendado),
        },
        {
            "item": "Transição: cada risco residual com dono na operação",
            "ok": not sem_dono_op,
            "nota": f"sem dono operacional: {', '.join(sem_dono_op)}" if sem_dono_op else "ok",
            "bloqueia": False,
        },
        {
            "item": "Lições aprendidas acionáveis (não só retro informal)",
            "ok": bool(ent.licoes),
            "nota": f"{len(ent.licoes)} lição(ões) com ação e dono",
            "bloqueia": False,
        },
        {
            "item": "Contratos e pleitos encerrados ou com estado explícito",
            "ok": bool(ent.contratos and ent.contratos.strip()),
            "nota": ent.contratos or "estado dos contratos não informado",
            "bloqueia": False,
        },
        {
            "item": "Reserva não usada tratada (devolver ou registrar)",
            "ok": not saldo or ent.reserva_nao_usada is not None,
            "nota": (
                "sem saldo de reserva"
                if not saldo
                else f"saldo {texto.reais(saldo)}: {ent.reserva_nao_usada or 'sem tratamento'}"
            ),
            "bloqueia": False,
        },
        {
            "item": "Biblioteca encerrada e transferida, com o catálogo como porta de entrada",
            "ok": bool(varredura) and not pendentes_do_acervo and bool(ent.transferencia),
            "nota": (
                f"varredura: {', '.join(pendentes_do_acervo)}"
                if pendentes_do_acervo
                else ("varredura sem achados" if varredura else "varredura não executada")
            )
            + f"; destino: {ent.transferencia or 'não informado'}",
            "bloqueia": False,
        },
    ]


def veredito_g4(checklist: list[dict[str, Any]]) -> Veredito:
    if any(c["bloqueia"] for c in checklist):
        return "Não encerrar ainda"
    if any(not c["ok"] for c in checklist):
        return "Encerrar com ressalvas"
    return "Recomendo encerrar"


ALINHADA: dict[str, str] = {
    "Recomendo encerrar": "E",
    "Encerrar com ressalvas": "R",
    "Não encerrar ainda": "N",
}


# ---------------------------------------------------------------------------------------------
# Grafo


def construir_grafo(
    bib: Biblioteca, ia: Any = None, checkpointer: BaseCheckpointSaver | None = None
) -> Any:
    def coletar_encerramento(e: EstadoEncerramento) -> dict:
        acervo = bib.acervo(e["projeto"])
        abertas = [p for p in acervo.pendencias if p.aberta]
        return {
            "leitura": {
                "pendencias_abertas": [
                    {"numero": p.numero, "descricao": p.descricao, "dono": p.dono} for p in abertas
                ],
                "artefatos_vigentes": len(acervo.vigentes()),
            }
        }

    def varrer_acervo(e: EstadoEncerramento) -> dict:
        if e.get("varredura"):
            return {}
        r = bib.varrer(e["projeto"], Gate.G4, _entrada(e).gp)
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

    def avaliar_g4(e: EstadoEncerramento) -> dict:
        ent = _entrada(e)
        lista = checklist_g4(ent, e["dados"], e.get("varredura") or {})
        v = veredito_g4(lista)
        achados = [
            achado(
                "avaliar_g4",
                f"{c['item']}: {c['nota']}.",
                "resolver antes do encerramento" if c["bloqueia"] else "tratar como ressalva",
                ent.gp,
                "antes do encerramento" if c["bloqueia"] else "no plano das ressalvas",
            )
            for c in lista
            if not c["ok"]
        ]
        if not ent.revisor_independente:
            achados.append(
                achado(
                    "avaliar_g4",
                    "[SEM ASSEGURAÇÃO INDEPENDENTE] no G4.",
                    "registrar o revisor (PMO, QA, delegado do patrocinador)",
                    ent.gp,
                    "antes da decisão",
                )
            )
        recomendada = ALINHADA[v]
        return {
            "avaliacao": {
                "veredito": v,
                "checklist": lista,
                "natureza": f"recomendação — decide {ent.alcada} (Art. 2)",
            },
            "alternativas": {
                "alternativas": [
                    {"letra": k, **ALTERNATIVAS[k], "alinhada": k == recomendada}
                    for k in ("E", "R", "N")
                ],
                "recomendada": recomendada,
                "alinhadas": [recomendada],
            },
            "achados": [*e.get("achados", []), *achados],
        }

    def publicar_relatorio(e: EstadoEncerramento) -> dict:
        if (e.get("publicados") or {}).get("relatorio"):
            return {}
        ent, dados = _entrada(e), e["dados"]
        bases = [dados.get("fonte_medicao"), (dados.get("base") or {}).get("fonte")]
        bases += [ent.beneficio.business_case]
        refs = tuple(dict.fromkeys(RefVersao.ler(b) for b in bases if b))
        ref = publicar_uma_vez(
            bib,
            e["projeto"],
            e["rito_id"],
            "relatorio",
            "relatorio-final",
            PedidoPublicacao(
                documento=f"Relatório final — {e['projeto_nome']}"
                + (" (fase)" if ent.alcance == "fase" else ""),
                motivador=Motivador(
                    CategoriaMotivador.GATE, f"encerramento — G4 em {_dt(e['data'])}"
                ),
                autor=Agente.GATES.value,
                conteudo=texto.relatorio(e),
                classificacao=Classificacao.CONFIDENCIAL_CLIENTE,
                bases=refs,
                tema=Tema.ENCERRAMENTO,
                tipo="relatorio-final",
                gate=Gate.G4,
                solicitado_por=ent.gp,
            ),
        )
        return {"publicados": {**(e.get("publicados") or {}), "relatorio": str(ref)}}

    def montar_resposta(e: EstadoEncerramento) -> dict:
        return {"resposta": texto.resposta(e)}

    def decidir(e: EstadoEncerramento) -> dict:
        if e.get("decisao"):
            return {}
        alt = e["alternativas"]
        letras = [a["letra"] for a in alt["alternativas"]]
        valor = interrupt(
            {
                "tipo": "decisao",
                "pergunta": f"Decisão de {e['entrada']['alcada']} no G4: encerrar?",
                "opcoes": letras,
                "recomendada": alt["recomendada"],
                "alinhadas": alt["alinhadas"],
                "recomendacao": e["avaliacao"]["veredito"],
                "analise": e["publicados"]["relatorio"],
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
            problemas.append(f"escolha '{d.escolha}' não está entre {letras}")
        contraria = d.escolha != alt["recomendada"]
        if contraria and not (d.risco_aceito or "").strip():
            problemas.append(
                "decisão contrária à recomendação: informe o risco aceito (Art. 2) — é o que "
                "encerra o assunto"
            )
        if d.escolha in PEDEM_PLANO and d.prazo is None:
            problemas.append("prazo: a saída escolhida pede plano datado")
        if d.prazo is not None and d.prazo < bib.hoje():
            problemas.append("prazo: no passado")
        if problemas:
            return {"problemas_decisao": problemas}
        return {
            "decisao": json_do_modelo(d),
            "contraria": contraria,
            "data_decisao": bib.hoje().isoformat(),
            "problemas_decisao": [],
        }

    def registrar_decisao(e: EstadoEncerramento) -> dict:
        ent, d = _entrada(e), e["decisao"]
        assert d is not None
        ref = publicar_uma_vez(
            bib,
            e["projeto"],
            e["rito_id"],
            "ata",
            "ata-g4",
            PedidoPublicacao(
                documento=f"Ata do G4 — {e['projeto_nome']}",
                motivador=Motivador(
                    CategoriaMotivador.DECISAO,
                    f"{d['quem']} ({d['papel']}) decidiu {d['escolha']} em {e['data_decisao']}",
                ),
                autor=Agente.GATES.value,
                conteudo=texto.ata(e),
                classificacao=Classificacao.CONFIDENCIAL_CLIENTE,
                bases=(RefVersao.ler(e["publicados"]["relatorio"]),),
                tema=Tema.GOVERNANCA,
                tipo="ata-g4",
                gate=Gate.G4,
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
                    "na transição",
                )
            )
        return {"ata": str(ref), "achados": [*e.get("achados", []), *achados]}

    def encaminhar(e: EstadoEncerramento) -> dict:
        ent, d = _entrada(e), e["decisao"]
        assert d is not None
        ata = RefVersao.ler(e["ata"])
        dono = d.get("dono") or ent.gp
        prazo = (
            date.fromisoformat(d["prazo"])
            if d.get("prazo")
            else bib.hoje() + timedelta(days=DIAS_DE_PRAZO_SUGERIDO)
        )
        itens: list[tuple[str, str, str, str, date]] = []
        b = ent.beneficio
        if not (b.resultado and b.resultado.strip()) and b.quem_mede and b.quando and b.metrica:
            itens.append(
                (
                    f"Medir o benefício: {b.metrica}",
                    "O projeto encerrou sem o benefício medível; a revisão fica agendada (G4)",
                    "o projeto fica sem prova de que valeu",
                    b.quem_mede,
                    b.quando,
                )
            )
        if d["escolha"] in PEDEM_PLANO:
            for c in e["avaliacao"]["checklist"]:
                if not c["ok"]:
                    prefixo = "Ressalva do G4" if d["escolha"] == "R" else "Falta para encerrar"
                    itens.append(
                        (
                            f"{prefixo}: {c['item']} — {c['nota']}",
                            "Checklist do G4",
                            "o encerramento fica sem lastro",
                            dono,
                            prazo,
                        )
                    )
        for lic in ent.licoes:
            itens.append(
                (
                    f"Lição aprendida: {lic.acao}",
                    lic.licao,
                    "a lição fica na retro e não muda nada",
                    lic.dono,
                    prazo,
                )
            )
        for r in ent.residuais:
            itens.append(
                (
                    f"Risco residual {r.codigo} transferido à operação",
                    "Risco que fica aberto ao encerrar passa a ter dono operacional (G4)",
                    "o risco fica sem dono depois do projeto",
                    r.dono_operacional,
                    prazo,
                )
            )
        feitos = []
        for descricao, por_que, consequencia, quem, quando in itens:
            n = abrir_pendencia_uma_vez(
                bib,
                e["projeto"],
                PedidoPendencia(
                    tipo=TipoPendencia.LACUNA,
                    descricao=descricao,
                    por_que_importa=por_que,
                    consequencia=consequencia,
                    dono=quem,
                    prazo=quando,
                    gate=Gate.G4,
                    referencia=ata,
                ),
            )
            feitos.append(
                {"numero": n, "descricao": descricao, "dono": quem, "prazo": quando.isoformat()}
            )
        final = {**e, "encaminhamentos": feitos}
        return {"encaminhamentos": feitos, "resposta_final": texto.resposta_decisao(final)}

    g = StateGraph(EstadoEncerramento)
    for no in (
        coletar_encerramento,
        varrer_acervo,
        avaliar_g4,
        publicar_relatorio,
        montar_resposta,
        decidir,
        registrar_decisao,
        encaminhar,
    ):
        g.add_node(no.__name__, no)
    g.add_edge(START, "coletar_encerramento")
    for a, b in (
        ("coletar_encerramento", "varrer_acervo"),
        ("varrer_acervo", "avaliar_g4"),
        ("avaliar_g4", "publicar_relatorio"),
        ("publicar_relatorio", "montar_resposta"),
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


class Encerramento(PortaDoRito):
    """Porta do rito Encerramento. `dados` é o retrato final tirado do registro."""

    def __init__(
        self,
        bib: Biblioteca,
        ia: Any = None,
        checkpointer: BaseCheckpointSaver | None = None,
        novo_id: Callable[[], str] = lambda: uuid.uuid4().hex,
    ) -> None:
        super().__init__(bib, construir_grafo(bib, ia, checkpointer), novo_id)

    def preparar(
        self,
        entrada: EntradaEncerramento | dict[str, Any],
        dados: dict[str, Any],
        aberto_por: str,
        rito_id: str | None = None,
    ) -> tuple[str, dict[str, Any]]:
        try:
            ent = EntradaEncerramento.model_validate(entrada)
        except pydantic.ValidationError as erro:
            raise EntradaRecusada(problemas_pydantic(erro)) from erro
        problemas: list[str] = []
        try:
            acervo = self.bib.acervo(ent.projeto)
        except ProjetoInexistente:
            raise EntradaRecusada([f"projeto '{ent.projeto}' não existe"]) from None
        if ent.data > self.bib.hoje():
            problemas.append("data: no futuro — o encerramento é do que já aconteceu")
        bc = ent.beneficio.business_case
        if bc:
            try:
                ref = RefVersao.ler(bc)
            except ValueError:
                problemas.append("beneficio.business_case: escreva a referência, como INI-002 v1")
            else:
                if acervo.versao(ref) is None:
                    problemas.append(f"beneficio.business_case: {ref} não está no catálogo")
        if ent.beneficio.quando and ent.beneficio.quando <= ent.data:
            problemas.append("beneficio.quando: a medição do benefício é depois do encerramento")
        abertos = {r["codigo"] for r in dados.get("riscos_abertos") or []}
        for r in ent.residuais:
            if r.codigo not in abertos:
                problemas.append(f"residuais: {r.codigo} não é risco aberto do projeto")
        rito_id = self._reservar_id(rito_id, problemas)
        if problemas:
            raise EntradaRecusada(problemas)
        inicial: EstadoEncerramento = {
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

    def iniciar(
        self,
        entrada: EntradaEncerramento | dict[str, Any],
        dados: dict[str, Any],
        aberto_por: str,
        rito_id: str | None = None,
    ) -> Situacao:
        return self.comecar(*self.preparar(entrada, dados, aberto_por, rito_id))
