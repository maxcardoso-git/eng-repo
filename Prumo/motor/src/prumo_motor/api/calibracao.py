"""Calibração do G1 como dado: os limiares de cada projeto, com a fonte.

`gates-de-validacao.md`: "Todos os números deste arquivo são **default**. No G1, calibre com o
patrocinador e registre no plano de custos e no plano de riscos. Enquanto não houver calibração
registrada, os defaults valem — **e o veredito precisa dizer que são defaults**." Projeto assumido
em operação ratifica a calibração na GA.

- Cada versão registra só o que muda do default (e a cadência de controle, se não for mensal), com
  a fonte: a ata do G1 ou da GA (`GOV`), ou o plano de custos/riscos aprovado (`CUS`, `RIS`);
- recalibrar é registrar a versão seguinte, que vale daqui para a frente;
- painel, faróis, maturidade do IDC, riscos, G3, G4 e avisos usam os limiares do projeto — e
  declaram se são calibrados ou defaults (Art. 6).
"""

# Sem `from __future__ import annotations`, como em app.py: o FastAPI lê as anotações das rotas.
from datetime import date
from typing import TYPE_CHECKING, Annotated, Any

from fastapi import Body, FastAPI
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from prumo_motor.api.registro import CalibracaoRegistrada
from prumo_motor.biblioteca.modelo import RefVersao, Tema
from prumo_motor.dominio.limiares import Limiares, limiares_de
from prumo_motor.grafos.rito import EntradaRecusada, problemas_pydantic

if TYPE_CHECKING:
    from prumo_motor.api.app import Componentes

# nome do limiar → (rótulo, mínimo, máximo, inteiro)
PARAMETROS: dict[str, tuple[str, float, float, bool]] = {
    "tolerancia_custo": ("Limite de custo T (fração do ONT)", 0.01, 0.5, False),
    "idc_atencao": ("IDC de atenção", 0.5, 1.0, False),
    "idc_bloqueio": ("IDC de bloqueio", 0.5, 1.0, False),
    "idp_atencao": ("IDP de atenção", 0.5, 1.0, False),
    "idp_bloqueio": ("IDP de bloqueio", 0.5, 1.0, False),
    "periodos_sustentado": ("Períodos para 'sustentado'", 1, 12, True),
    "va_minimo_idc": ("VA mínimo para o IDC valer como bloqueio", 0.05, 0.5, False),
    "score_risco_alto": ("Score de risco alto (P × I)", 1, 25, True),
    "impacto_custo_alto": ("Impacto de custo alto (nota)", 1, 5, True),
    "nivel_confianca_reserva": ("Nível de confiança da reserva", 0.5, 0.95, False),
    "riscos_altos_bloqueio": ("Riscos altos sem resposta que bloqueiam", 1, 10, True),
    "reserva_vs_avanco_pp": ("Reserva à frente do avanço (p.p.)", 0.01, 0.5, False),
}
CADENCIA_PADRAO = 30


class NovaCalibracao(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    valores: dict[str, float] = Field(default_factory=dict)
    cadencia_dias: int | None = Field(default=None, ge=7, le=92)
    vigente_desde: date
    fonte: str = Field(min_length=1, description="ata do G1/GA (GOV) ou plano aprovado (CUS/RIS)")
    motivo: str = Field(min_length=10)


def vigente_em(cals: list[CalibracaoRegistrada], dia: date) -> CalibracaoRegistrada | None:
    valendo = [x for x in cals if x.vigente_desde <= dia]
    return max(valendo, key=lambda x: x.versao) if valendo else None


def calibracao_json(x: CalibracaoRegistrada | None) -> dict[str, Any] | None:
    if x is None:
        return None
    return {
        "versao": x.versao,
        "valores": x.valores,
        "cadencia_dias": x.cadencia_dias,
        "vigente_desde": x.vigente_desde.isoformat(),
        "fonte": x.fonte,
        "motivo": x.motivo,
        "registrado_por": x.registrado_por,
    }


def do_projeto(
    c: "Componentes", slug: str, dia: date | None = None
) -> tuple[Limiares, dict[str, Any] | None]:
    """Os limiares do projeto numa data (hoje, se não disser) e a calibração de onde saíram."""
    cal = calibracao_json(vigente_em(c.registro.calibracoes(slug), dia or c.bib.hoje()))
    return limiares_de(cal), cal


def cadencia(cal: dict[str, Any] | None) -> int:
    return (cal or {}).get("cadencia_dias") or CADENCIA_PADRAO


def validar(c: "Componentes", slug: str, n: NovaCalibracao) -> tuple[int, list[str]]:
    problemas: list[str] = []
    cals = c.registro.calibracoes(slug)
    versao = len(cals) + 1
    if n.vigente_desde > c.bib.hoje():
        problemas.append("vigente_desde: no futuro — registre a calibração já aprovada")
    if cals and n.vigente_desde < cals[-1].vigente_desde:
        problemas.append(f"vigente_desde: antes da versão {cals[-1].versao}")
    if not n.valores and n.cadencia_dias is None:
        problemas.append("valores: diga o que muda do default (ou a cadência)")
    for nome, valor in n.valores.items():
        if nome not in PARAMETROS:
            problemas.append(f"valores.{nome}: limiar desconhecido")
            continue
        rotulo, minimo, maximo, inteiro = PARAMETROS[nome]
        if not minimo <= valor <= maximo:
            problemas.append(f"valores.{nome}: {rotulo} fora de {minimo}–{maximo}")
        if inteiro and valor != int(valor):
            problemas.append(f"valores.{nome}: {rotulo} é um número inteiro")
    lim = Limiares()
    for atencao, bloqueio in (("idc_atencao", "idc_bloqueio"), ("idp_atencao", "idp_bloqueio")):
        a = n.valores.get(atencao, getattr(lim, atencao).valor)
        b = n.valores.get(bloqueio, getattr(lim, bloqueio).valor)
        if b >= a:
            problemas.append(f"valores.{bloqueio}: o bloqueio fica abaixo da atenção ({a})")
    try:
        ref = RefVersao.ler(n.fonte)
    except ValueError:
        problemas.append("fonte: escreva a referência, como GOV-001 v1")
        return versao, problemas
    acervo = c.bib.acervo(slug)
    a = acervo.artefato(ref.id)
    if a is None or acervo.versao(ref) is None:
        problemas.append(f"fonte: {ref} não está no catálogo do projeto (Art. 4)")
    elif a.tema not in (Tema.GOVERNANCA, Tema.CUSTOS, Tema.RISCOS):
        problemas.append(
            f"fonte: {ref} não é ata (GOV) nem plano de custos ou de riscos — a calibração se "
            "registra na ata do G1 (ou da GA) e nos planos"
        )
    elif ref.versao not in a.aprovacoes:
        problemas.append(f"fonte: {ref} não está aprovado — calibração vale aprovada")
    return versao, problemas


CorpoCalibracao = Annotated[dict[str, Any], Body()]


def rotas_calibracao(app: FastAPI, c: "Componentes", ler: Any, operar: Any) -> None:
    @app.get("/projetos/{slug}/calibracao")
    def listar(slug: str, _: ler) -> dict[str, Any]:
        c.bib.acervo(slug)
        lim, atual = do_projeto(c, slug)
        return {
            "atual": atual,
            "versoes": [calibracao_json(x) for x in c.registro.calibracoes(slug)],
            "parametros": {k: v[0] for k, v in PARAMETROS.items()},
            "defaults": {k: getattr(Limiares(), k).valor for k in PARAMETROS},
            "declaracao": lim.declaracao(),
        }

    @app.post("/projetos/{slug}/calibracao", status_code=201)
    def registrar(slug: str, corpo: CorpoCalibracao, quem: operar) -> dict[str, Any]:
        try:
            n = NovaCalibracao.model_validate(corpo)
        except ValidationError as e:
            raise EntradaRecusada(problemas_pydantic(e)) from e
        versao, problemas = validar(c, slug, n)
        if problemas:
            raise EntradaRecusada(problemas)
        x = c.registro.gravar_calibracao(
            CalibracaoRegistrada(
                projeto=slug,
                versao=versao,
                registrado_por=quem.nome,
                registrado_em=c.agora(),
                **n.model_dump(),
            )
        )
        return calibracao_json(x) or {}
