"""Painel de indicadores (padrão PMI, valor agregado): medições do período e o que sai delas.

A medição chega com a fonte — o status do período (CTL) de onde VP, VA, CR e ONT saíram — e com
a fórmula de ENT declarada com o porquê (Art. 6: número tem fonte; ENT diz qual fórmula). Os
indicadores (VC, VPr, IDC, IDP, ENT, EPT, VNT, IDPT) são calculados aqui, pelas fórmulas de
`dominio/evm.py`; o farol, pelos limiares do método. Ninguém digita um índice.

O contexto de cada projeto (gerente, solicitantes, portão, decisão pendente) vem dos ritos, e as
pendências, da biblioteca — o painel não guarda nada além das medições.
"""

# Sem `from __future__ import annotations`, como em app.py: o FastAPI lê as anotações das rotas.
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from typing import TYPE_CHECKING, Annotated, Any

from fastapi import Body, FastAPI
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from prumo_motor.api.calibracao import cadencia
from prumo_motor.api.calibracao import do_projeto as limiares_do_projeto
from prumo_motor.api.entregas import resumo as resumo_entregas
from prumo_motor.api.linha_de_base import conferir_ont, linha_json, vigente_em
from prumo_motor.api.marcos import marcos_json
from prumo_motor.api.papeis import papel_json, quorum_json, quorum_vigente
from prumo_motor.api.papeis import vigentes as papeis_vigentes
from prumo_motor.api.registro import EventoEntrega, LinhaDeBaseRegistrada, MedicaoRegistrada
from prumo_motor.api.riscos import consumido
from prumo_motor.api.riscos import resumo as resumo_riscos
from prumo_motor.biblioteca.modelo import Acervo, RefVersao, Tema
from prumo_motor.dominio import evm
from prumo_motor.dominio.limiares import Limiares
from prumo_motor.grafos.rito import EntradaRecusada, problemas_pydantic

if TYPE_CHECKING:
    from prumo_motor.api.app import Componentes

FORMULAS_ENT = {f.name: f.value for f in evm.FormulaENT}
ORDEM_DO_FAROL = {"vermelho": 0, "amarelo": 1, "verde": 2, "indicativo": 3, "sem_dado": 4}


class NovaMedicao(BaseModel):
    """O que a pessoa registra: a medição acumulada até a data de corte e de onde ela saiu."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    data_corte: date
    vp: float = Field(ge=0)
    va: float | None = Field(
        default=None, ge=0, description="sem entregas cobrindo o ONT; com elas, vem da regra"
    )
    cr: float = Field(ge=0)
    ont: float | None = Field(
        default=None, gt=0, description="só sem linha de base: com ela, o ONT vem da base vigente"
    )
    fonte: str = Field(min_length=1, description="ref do status do período, ex.: CTL-001 v1")
    formula_ent: str = Field(description=f"uma de {', '.join(FORMULAS_ENT)}")
    justificativa_ent: str = Field(min_length=10)
    ept_bottom_up: float | None = Field(default=None, ge=0)
    observacao: str | None = None

    @field_validator("formula_ent")
    @classmethod
    def _formula(cls, v: str) -> str:
        if v not in FORMULAS_ENT:
            raise ValueError(f"fórmula de ENT desconhecida: use uma de {', '.join(FORMULAS_ENT)}")
        return v


def _reais(v: float) -> str:
    return f"R$ {v:,.0f}".replace(",", ".")


def validar(
    c: "Componentes", slug: str, n: NovaMedicao
) -> tuple[float | None, float | None, list[str]]:
    """O ONT e o VA que a medição usa e os problemas que a impedem. Com linha de base, o ONT é o
    da versão vigente na data de corte; com entregas cobrindo o ONT, o VA é o que a regra de
    medição delas reconhece ("% que o time acha que fez" não é VA); sem isso, o do status."""
    problemas: list[str] = []
    acervo = c.bib.acervo(slug)  # ProjetoInexistente vira 404
    if n.data_corte > c.bib.hoje():
        problemas.append("data_corte: no futuro — medição é do que já aconteceu")
    base = vigente_em(c.registro.linhas_de_base(slug), n.data_corte)
    ont = n.ont
    if base is not None:
        if n.ont is not None and abs(n.ont - base.ont) >= 0.005:
            problemas.append(
                f"ont: {_reais(n.ont)} diverge da linha de base v{base.versao} "
                f"({_reais(base.ont)}, desde {base.vigente_desde:%d/%m/%Y}, {base.fonte}) — o ONT "
                "só muda por nova versão da linha de base, com a ata da decisão; mudança sem "
                "aprovação é achado (prumo-controle, Frente 2)"
            )
        ont = base.ont
    elif n.ont is None:
        problemas.append(
            "ont: sem linha de base registrada na data de corte — informe o ONT do status, ou "
            "registre a linha de base para ele deixar de ser digitado"
        )
    va = n.va
    entregas = resumo_entregas(c.registro.eventos_entrega(slug), n.data_corte, ont)
    if entregas["estrita"]:
        reconhecido = entregas["va_reconhecido"]
        if n.va is not None and abs(n.va - reconhecido) >= 0.5:
            problemas.append(
                f"va: {_reais(n.va)} diverge do VA que as entregas reconhecem pela regra de "
                f"medição ({_reais(reconhecido)}: {entregas['aceitas']} aceita(s)) — '% que o time "
                "acha que fez' não é VA; registre o avanço ou o aceite da entrega"
            )
        va = reconhecido
    elif n.va is None:
        problemas.append(
            "va: informe o VA do status — as entregas registradas ainda não cobrem o ONT inteiro"
        )
    if ont is not None and va is not None and va > ont:
        problemas.append("va: maior que o ONT — o valor agregado não passa do orçamento total")
    if ont is not None and n.vp > ont:
        problemas.append("vp: maior que o ONT — o planejado acumulado não passa do orçamento total")
    try:
        ref = RefVersao.ler(n.fonte)
    except ValueError:
        problemas.append("fonte: escreva a referência do status do período, como CTL-001 v1")
    else:
        artefato = acervo.artefato(ref.id)
        if acervo.versao(ref) is None or artefato is None:
            problemas.append(f"fonte: {ref} não está no catálogo do projeto (Art. 6)")
        elif artefato.tema is not Tema.CONTROLE:
            problemas.append(
                f"fonte: {ref} não é status do período (07-controle-e-status) — a medição sai dele"
            )
    if n.formula_ent == "BOTTOM_UP" and n.ept_bottom_up is None:
        problemas.append("ept_bottom_up: o ENT bottom-up pede a EPT estimada por quem executa")
    if n.formula_ent != "BOTTOM_UP" and n.ept_bottom_up is not None:
        problemas.append("ept_bottom_up: só vale com a fórmula bottom-up")
    return ont, va, problemas


# --- indicadores -------------------------------------------------------------------------------


def _ou_nada(f: Callable[[], Any]) -> Any:
    try:
        return f()
    except (ValueError, ZeroDivisionError):
        return None


def indicadores(m: MedicaoRegistrada, lim: Limiares) -> dict[str, Any]:
    """Tudo o que sai de uma medição, cada número com a fórmula. O que não se define (IDC com
    CR = 0, IDPT com CR ≥ ONT) fica None — nunca um número inventado."""
    md = evm.Medicao(vp=m.vp, va=m.va, cr=m.cr, ont=m.ont)
    ent = _ou_nada(
        lambda: evm.ent(md, evm.FormulaENT[m.formula_ent], m.justificativa_ent, m.ept_bottom_up)
    )

    def valor(metrica: Any) -> float | None:
        return None if metrica is None else round(metrica.valor, 6)

    return {
        "vc": valor(evm.vc(md)),
        "vpr": valor(evm.vpr(md)),
        "idc": valor(_ou_nada(lambda: evm.idc(md))),
        "idp": valor(_ou_nada(lambda: evm.idp(md))),
        "pct_va": round(m.va / m.ont, 6),
        "pct_vp": round(m.vp / m.ont, 6),
        "maturidade": evm.maturidade_idc(md, lim).value,
        "ent": valor(ent),
        "ent_formula": FORMULAS_ENT[m.formula_ent],
        "ept": valor(_ou_nada(lambda: evm.ept(md, ent)) if ent else None),
        "vnt": valor(_ou_nada(lambda: evm.vnt(md, ent)) if ent else None),
        "idpt": valor(_ou_nada(lambda: evm.idpt_ont(md))),
    }


def farol(valor: float | None, atencao: float, bloqueio: float) -> str:
    if valor is None:
        return "sem_dado"
    if valor >= atencao:
        return "verde"
    return "amarelo" if valor >= bloqueio else "vermelho"


def vigentes(medicoes: list[MedicaoRegistrada]) -> list[tuple[MedicaoRegistrada, int]]:
    """A medição que vale em cada data de corte (a última registrada), com quantas ela retifica."""
    por_data: dict[date, list[MedicaoRegistrada]] = {}
    for m in medicoes:
        por_data.setdefault(m.data_corte, []).append(m)
    return [(lista[-1], len(lista) - 1) for _, lista in sorted(por_data.items())]


def medicao_json(
    m: MedicaoRegistrada,
    retifica: int,
    lim: Limiares,
    linhas: list[LinhaDeBaseRegistrada] | None = None,
    eventos: list[EventoEntrega] | None = None,
) -> dict[str, Any]:
    entregas = resumo_entregas(eventos or [], m.data_corte, m.ont) if eventos else None
    return {
        "id": m.id,
        "data_corte": m.data_corte.isoformat(),
        "vp": m.vp,
        "va": m.va,
        "cr": m.cr,
        "ont": m.ont,
        "fonte": m.fonte,
        "formula_ent": m.formula_ent,
        "justificativa_ent": m.justificativa_ent,
        "ept_bottom_up": m.ept_bottom_up,
        "observacao": m.observacao,
        "registrado_por": m.registrado_por,
        "registrado_em": m.registrado_em.isoformat(),
        "retifica": retifica,
        "base": conferir_ont(linhas or [], m.data_corte, m.ont),
        "va_entregas": (
            {
                "va": entregas["va_reconhecido"],
                "confere": abs(entregas["va_reconhecido"] - m.va) < 0.5,
            }
            if entregas and entregas["estrita"]
            else None
        ),
        "indicadores": indicadores(m, lim),
    }


def com_prazo_agregado(
    serie: list[dict[str, Any]], linhas: list[LinhaDeBaseRegistrada]
) -> list[dict[str, Any]]:
    """Earned Schedule em cada medição (controle-custos-e-desenvolvimento.md §5), contado do início
    da linha de base: o IDP clássico converge a 1,0 no fim; o IDP(t) não. Sem base, não há início
    com fonte — e não se calcula."""
    if not linhas:
        return serie
    inicio = linhas[0].vigente_desde
    pontos: list[tuple[date, float]] = []
    for m in serie:
        corte = date.fromisoformat(m["data_corte"])
        pontos.append((corte, m["vp"]))
        p = evm.earned_schedule(inicio, pontos, corte, m["va"])
        m["indicadores"] |= {
            "idp_t": None if p is None else p.idp_t.valor,
            "es_dias": None if p is None else round(p.es_dias, 1),
            "at_dias": None if p is None else p.at_dias,
            "vpr_t_dias": None if p is None else round(p.vpr_t_dias, 1),
            "es_limitado": bool(p and p.limitado),
        }
    return serie


# --- contexto do projeto (dos ritos e da biblioteca) -------------------------------------------


@dataclass
class LeituraDosRitos:
    """O que os ritos dizem de um projeto: quem é quem, em que portão está, o que pediram."""

    gerentes: list[str] = field(default_factory=list)
    solicitantes: list[str] = field(default_factory=list)
    portao: dict[str, Any] | None = None
    decisao_pendente: bool = False
    ritos: int = 0
    pedidos_fora_da_base: int = 0
    pessoas: list[tuple[str, str, str]] = field(default_factory=list)  # nome, papel, onde
    pedidos: list[tuple[str, str]] = field(default_factory=list)  # rótulo, texto do pedido
    datas: list[date] = field(default_factory=list)


def ler_ritos(c: "Componentes", slug: str) -> LeituraDosRitos:
    lido = LeituraDosRitos()
    ritos = c.registro.ritos(slug)
    lido.ritos = len(ritos)
    for r in ritos:
        lido.datas.append(r.criado_em.date())
        s = c.execucao.situacao_do_grafo(r.id)
        if s is None:
            continue
        e = s.estado
        if s.aguardando == "decisao":
            lido.decisao_pendente = True
        decisao = e.get("decisao") or {}
        if r.tipo == "entrada":
            entrada = e.get("entrada") or {}
            gp, solicitante = entrada.get("gp") or "", entrada.get("solicitante") or ""
            lido.pedidos.append(("Pedido de entrada", entrada.get("pedido") or ""))
            gate = (e.get("portao") or {}).get("gate")
            onde = f"rito de entrada{f' ({gate})' if gate else ''}"
            if gate:
                lido.portao = {
                    "gate": gate,
                    "escolha": decisao.get("escolha"),
                    "data": e.get("data_decisao"),
                }
        elif r.tipo == "pedido":
            lido.pedidos_fora_da_base += 1
            gp = (e.get("contexto") or {}).get("gp") or ""
            solicitante = e.get("solicitante") or ""
            lido.pedidos.append(("Pedido fora da base", e.get("pedido_texto") or ""))
            onde = "pedido fora da base"
        else:
            # ciclo de controle (G3) ou encerramento (G4): o GP abre; quem decide é a alçada
            gp, solicitante = (e.get("entrada") or {}).get("gp") or "", ""
            gate = "G4" if r.tipo == "encerramento" else "G3"
            onde = "encerramento (G4)" if r.tipo == "encerramento" else "ciclo de controle (G3)"
            if r.tipo == "encerramento" and decisao.get("escolha") in ("E", "R"):
                lido.portao = {
                    "gate": gate,
                    "escolha": decisao.get("escolha"),
                    "data": e.get("data_decisao"),
                }
        lido.gerentes.append(gp)
        lido.solicitantes.append(solicitante)
        lido.pessoas += [(gp, "gerente", onde), (solicitante, "solicitante", onde)]
        if decisao.get("quem"):
            lido.pessoas.append((decisao["quem"], "decisor", f"decidiu no {onde}"))
    lido.pessoas = [(n, p, o) for n, p, o in lido.pessoas if n]
    return lido


def contexto(
    c: "Componentes",
    slug: str,
    acervo: Acervo | None = None,
    lido: LeituraDosRitos | None = None,
) -> dict[str, Any]:
    acervo = acervo or c.bib.acervo(slug)
    lido = lido or ler_ritos(c, slug)
    hoje = c.bib.hoje()
    abertas = [p for p in acervo.pendencias if p.aberta]
    return {
        "gerente": next((g for g in reversed(lido.gerentes) if g), acervo.projeto.curador),
        "solicitantes": sorted({x for x in lido.solicitantes if x}),
        "portao": lido.portao,
        "decisao_pendente": lido.decisao_pendente,
        "ritos": lido.ritos,
        "pedidos_fora_da_base": lido.pedidos_fora_da_base,
        "pendencias": {
            "abertas": len(abertas),
            "vencidas": sum(1 for p in abertas if p.prazo < hoje),
        },
    }


def projeto_json(
    c: "Componentes",
    slug: str,
    lim: Limiares,
    acervo: Acervo | None = None,
    lido: LeituraDosRitos | None = None,
) -> dict[str, Any]:
    acervo = acervo or c.bib.acervo(slug)
    # os limiares do projeto: os calibrados no G1 (ou na GA), e os defaults no resto
    lim, cal = limiares_do_projeto(c, slug)
    linhas = c.registro.linhas_de_base(slug)
    eventos = c.registro.eventos_entrega(slug)
    serie = com_prazo_agregado(
        [medicao_json(m, n, lim, linhas, eventos) for m, n in vigentes(c.registro.medicoes(slug))],
        linhas,
    )
    ctx = contexto(c, slug, acervo, lido)
    ultima = serie[-1]["indicadores"] if serie else None
    custo = farol(ultima and ultima["idc"], lim.idc_atencao.valor, lim.idc_bloqueio.valor)
    if ultima and ultima["maturidade"] == "indicativo" and custo != "sem_dado":
        custo = "indicativo"  # VA abaixo do mínimo: o IDC informa, mas não acende alarme (§4.1)
    prazo = farol(ultima and ultima["idp"], lim.idp_atencao.valor, lim.idp_bloqueio.valor)
    pend = ctx["pendencias"]
    governanca = "vermelho" if pend["vencidas"] else ("amarelo" if pend["abertas"] else "verde")
    geral = min((custo, prazo), key=lambda f: ORDEM_DO_FAROL[f])
    idcs = [m["indicadores"]["idc"] for m in serie if m["indicadores"]["idc"] is not None]
    return {
        "slug": slug,
        "nome": acervo.projeto.nome,
        **ctx,
        "farol": {"custo": custo, "prazo": prazo, "governanca": governanca, "geral": geral},
        "idc_abaixo_do_bloqueio": evm.periodos_consecutivos_abaixo(idcs, lim.idc_bloqueio.valor),
        "limiares": limiares_json(lim),
        "calibracao": cal,
        "declaracao_limiares": lim.declaracao(),
        "cadencia_dias": cadencia(cal),
        "papeis": [papel_json(x) for x in papeis_vigentes(c.registro.papeis(slug))],
        "quorum_ccb": quorum_json(quorum_vigente(c.registro, slug)),
        "linha_de_base": (
            linha_json(base) if (base := vigente_em(linhas, c.bib.hoje())) is not None else None
        ),
        "linhas_de_base": [linha_json(x) for x in linhas],
        "marcos": marcos_json(c, slug),
        "riscos": resumo_riscos(
            c.registro.riscos(slug),
            movs := c.registro.movimentos_reserva(slug),
            base.contingencia if (base := vigente_em(linhas, c.bib.hoje())) is not None else None,
            (serie[-1]["va"] / serie[-1]["ont"]) if serie else None,
            None,
            lim,
        ),
        "reserva_serie": [
            {
                "data_corte": m["data_corte"],
                "consumo": (
                    consumido(movs, "contingencia", date.fromisoformat(m["data_corte"]))
                    / b.contingencia
                    if (b := vigente_em(linhas, date.fromisoformat(m["data_corte"])))
                    and b.contingencia
                    else None
                ),
                "avanco": m["va"] / m["ont"],
            }
            for m in serie
        ],
        "entregas": resumo_entregas(
            eventos,
            None,
            base.ont
            if (base := vigente_em(linhas, c.bib.hoje())) is not None
            else (serie[-1]["ont"] if serie else None),
        ),
        "medicoes": serie,
    }


def limiares_json(lim: Limiares) -> dict[str, float]:
    return {
        "idc_atencao": lim.idc_atencao.valor,
        "idc_bloqueio": lim.idc_bloqueio.valor,
        "idp_atencao": lim.idp_atencao.valor,
        "idp_bloqueio": lim.idp_bloqueio.valor,
        "va_minimo_idc": lim.va_minimo_idc.valor,
        "periodos_sustentado": lim.periodos_sustentado.valor,
    }


# --- rotas ---------------------------------------------------------------------------------------

CorpoMedicao = Annotated[dict[str, Any], Body()]


def rotas_painel(app: FastAPI, c: "Componentes", ler: Any, operar: Any) -> None:
    lim = Limiares()  # padrão do framework; a calibração por projeto mora na ata do G1

    @app.get("/painel")
    def painel(_: ler) -> dict[str, Any]:
        return {
            "limiares": limiares_json(lim),
            "origem_dos_limiares": "padrão do framework (comum/glossario-e-convencoes.md §5); "
            "cada projeto calibrado no G1 usa os seus",
            "formulas_ent": FORMULAS_ENT,
            "hoje": c.bib.hoje().isoformat(),
            "projetos": [projeto_json(c, p.slug, lim) for p in c.bib.projetos()],
        }

    @app.get("/projetos/{slug}/medicoes")
    def listar(slug: str, _: ler) -> list[dict[str, Any]]:
        c.bib.acervo(slug)
        linhas = c.registro.linhas_de_base(slug)
        lim_p, _ = limiares_do_projeto(c, slug)
        return com_prazo_agregado(
            [medicao_json(m, n, lim_p, linhas) for m, n in vigentes(c.registro.medicoes(slug))],
            linhas,
        )

    @app.post("/projetos/{slug}/medicoes", status_code=201)
    def registrar(slug: str, corpo: CorpoMedicao, quem: operar) -> dict[str, Any]:
        try:
            n = NovaMedicao.model_validate(corpo)
        except ValidationError as e:
            raise EntradaRecusada(problemas_pydantic(e)) from e
        ont, va, problemas = validar(c, slug, n)
        if problemas or ont is None or va is None:
            raise EntradaRecusada(problemas)
        m = c.registro.gravar_medicao(
            MedicaoRegistrada(
                projeto=slug,
                ont=ont,
                va=va,
                registrado_por=quem.nome,
                registrado_em=c.agora(),
                **n.model_dump(exclude={"ont", "va"}),
            )
        )
        retifica = sum(
            1 for x in c.registro.medicoes(slug) if x.data_corte == m.data_corte and x.id != m.id
        )
        return medicao_json(
            m,
            retifica,
            limiares_do_projeto(c, slug)[0],
            c.registro.linhas_de_base(slug),
            c.registro.eventos_entrega(slug),
        )
