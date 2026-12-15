"""Riscos e reserva vivos: o registro de riscos como dado e a reserva comparada ao avanço.

`prumo-riscos`: risco é incerto — o que aconteceu é **questão** e sai do registro; toda resposta tem
dono; sem dono, o risco não está gerenciado. `gates-de-validacao.md` (G3): **reserva se compara ao
avanço, não ao calendário** — consumo de contingência acima do avanço do VA em ≥ 15 p.p. é atenção;
esgotada sem replanejamento bloqueia; ≥ 2 riscos altos sem resposta e sem decisão do CCB bloqueia.

- Cada reavaliação de um risco é uma posição nova (notas de P e I, dono, resposta, situação), com a
  fonte; a última vale. "Alto" quem diz é o motor, pelos limiares (score ≥ 12 ou impacto ≥ 4).
- Materializado abre a pendência de tratá-lo como questão — não fica no registro como incerteza.
- Cada uso de reserva é um movimento: contingência (de um risco identificado) ou de gerenciamento
  (só com a decisão do patrocinador), com valor, justificativa e fonte.
"""

# Sem `from __future__ import annotations`, como em app.py: o FastAPI lê as anotações das rotas.
from datetime import date, timedelta
from typing import TYPE_CHECKING, Annotated, Any, Literal

from fastapi import Body, FastAPI
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from prumo_motor.api.registro import MovimentoReserva, RiscoRegistrado
from prumo_motor.biblioteca.modelo import RefVersao, Tema, TipoPendencia
from prumo_motor.biblioteca.operacoes import PedidoPendencia
from prumo_motor.dominio.limiares import Limiares
from prumo_motor.grafos.comum import abrir_pendencia_uma_vez
from prumo_motor.grafos.esquemas import _nome_de_pessoa
from prumo_motor.grafos.rito import EntradaRecusada, problemas_pydantic

if TYPE_CHECKING:
    from prumo_motor.api.app import Componentes

Estrategia = Literal[
    "evitar", "mitigar", "transferir", "aceitar", "explorar", "melhorar", "compartilhar"
]
Situacao = Literal["aberto", "materializado", "encerrado"]
DIAS_DE_PRAZO_DA_QUESTAO = 14


class PosicaoRisco(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    codigo: str = Field(pattern=r"^R-\d{2,3}$", description="R-07, R-18…")
    descricao: str = Field(min_length=5, description="causa → evento → consequência")
    nota_p: int = Field(ge=1, le=5)
    nota_i: int = Field(ge=1, le=5)
    impacto: float | None = Field(default=None, ge=0, description="R$, se estimado com fonte")
    dono: str | None = None
    estrategia: Estrategia | None = None
    resposta: str | None = None
    com_resposta: bool = False
    decisao_ccb: str | None = None
    situacao: Situacao = "aberto"
    data: date
    fonte: str = Field(min_length=1)

    @field_validator("dono")
    @classmethod
    def _dono(cls, v: str | None) -> str | None:
        return _nome_de_pessoa(v, "dono") if v and v.strip() else None


class NovoMovimento(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    data: date
    valor: float = Field(gt=0)
    tipo: Literal["contingencia", "gerenciamento"]
    risco: str | None = None
    justificativa: str = Field(min_length=10)
    fonte: str = Field(min_length=1)
    decisao: str | None = None


def vigentes(riscos: list[RiscoRegistrado], ate: date | None = None) -> list[RiscoRegistrado]:
    atual: dict[str, RiscoRegistrado] = {}
    for r in riscos:
        if ate is not None and r.data > ate:
            continue
        a = atual.get(r.codigo)
        if a is None or (r.data, r.id or 0) >= (a.data, a.id or 0):
            atual[r.codigo] = r
    return sorted(atual.values(), key=lambda x: x.codigo)


def alto(r: RiscoRegistrado, lim: Limiares) -> bool:
    return (
        r.nota_p * r.nota_i >= lim.score_risco_alto.valor
        or r.nota_i >= lim.impacto_custo_alto.valor
    )


def consumido(movs: list[MovimentoReserva], tipo: str, ate: date | None = None) -> float:
    return sum(m.valor for m in movs if m.tipo == tipo and (ate is None or m.data <= ate))


def resumo(
    riscos: list[RiscoRegistrado],
    movs: list[MovimentoReserva],
    contingencia: float | None,
    avanco: float | None,
    ate: date | None,
    lim: Limiares,
) -> dict[str, Any]:
    """O registro e a reserva numa data: matriz P×I dos abertos, altos sem resposta, materializados,
    e a contingência consumida contra o avanço do VA."""
    atuais = vigentes(riscos, ate)
    abertos = [r for r in atuais if r.situacao == "aberto"]
    matriz = [[0] * 5 for _ in range(5)]
    for r in abertos:
        matriz[r.nota_p - 1][r.nota_i - 1] += 1
    usado = consumido(movs, "contingencia", ate)
    consumo = usado / contingencia if contingencia else None
    folga = consumo - avanco if consumo is not None and avanco is not None else None
    return {
        "itens": [
            {
                "codigo": r.codigo,
                "descricao": r.descricao,
                "nota_p": r.nota_p,
                "nota_i": r.nota_i,
                "score": r.nota_p * r.nota_i,
                "alto": alto(r, lim),
                "impacto": r.impacto,
                "dono": r.dono,
                "estrategia": r.estrategia,
                "resposta": r.resposta,
                "com_resposta": r.com_resposta,
                "decisao_ccb": r.decisao_ccb,
                "situacao": r.situacao,
                "data": r.data.isoformat(),
                "fonte": r.fonte,
            }
            for r in atuais
        ],
        "matriz": matriz,
        "altos_sem_resposta": [
            r.codigo for r in abertos if alto(r, lim) and not r.com_resposta and not r.decisao_ccb
        ],
        "sem_dono": [r.codigo for r in abertos if not r.dono],
        "materializados": [r.codigo for r in atuais if r.situacao == "materializado"],
        "reserva": {
            "contingencia": contingencia,
            "consumida": usado,
            "gerenciamento_usada": consumido(movs, "gerenciamento", ate),
            "saldo": None if contingencia is None else contingencia - usado,
            "consumo": consumo,
            "avanco": avanco,
            "folga_pp": folga,
            "esgotada": bool(contingencia) and usado >= (contingencia or 0),
            "limite_pp": lim.reserva_vs_avanco_pp.valor,
        },
        "movimentos": [
            {
                "data": m.data.isoformat(),
                "valor": m.valor,
                "tipo": m.tipo,
                "risco": m.risco,
                "justificativa": m.justificativa,
                "fonte": m.fonte,
                "decisao": m.decisao,
            }
            for m in movs
            if ate is None or m.data <= ate
        ],
    }


def _ref(c: "Componentes", slug: str, texto: str, campo: str, temas: tuple[Tema, ...]):
    try:
        ref = RefVersao.ler(texto)
    except ValueError:
        return None, [f"{campo}: escreva a referência, como {temas[0].prefixo}-001 v1"]
    acervo = c.bib.acervo(slug)
    a = acervo.artefato(ref.id)
    if a is None or acervo.versao(ref) is None:
        return None, [f"{campo}: {ref} não está no catálogo do projeto (Art. 4)"]
    if a.tema not in temas:
        return None, [f"{campo}: {ref} não é de {' ou '.join(t.value for t in temas)}"]
    return ref, []


def validar_risco(c: "Componentes", slug: str, n: PosicaoRisco) -> list[str]:
    problemas: list[str] = []
    if n.data > c.bib.hoje():
        problemas.append("data: no futuro — a reavaliação é do que já se sabe")
    anteriores = [r for r in c.registro.riscos(slug) if r.codigo == n.codigo]
    temas = (Tema.RISCOS,) if not anteriores else (Tema.RISCOS, Tema.CONTROLE, Tema.GOVERNANCA)
    problemas += _ref(c, slug, n.fonte, "fonte", temas)[1]
    if anteriores and n.data < max(r.data for r in anteriores):
        problemas.append(f"data: antes da última reavaliação de {n.codigo}")
    if n.com_resposta and not (n.resposta and n.dono):
        problemas.append(
            "resposta: resposta implementada tem ação e dono — sem dono, o risco não está "
            "gerenciado (prumo-riscos)"
        )
    if n.decisao_ccb:
        problemas += _ref(c, slug, n.decisao_ccb, "decisao_ccb", (Tema.GOVERNANCA,))[1]
    return problemas


def validar_movimento(c: "Componentes", slug: str, n: NovoMovimento) -> list[str]:
    problemas: list[str] = []
    if n.data > c.bib.hoje():
        problemas.append("data: no futuro — registre o uso que já aconteceu")
    problemas += _ref(
        c, slug, n.fonte, "fonte", (Tema.CONTROLE, Tema.GOVERNANCA, Tema.CUSTOS, Tema.RISCOS)
    )[1]
    if n.tipo == "contingencia":
        codigos = {r.codigo for r in c.registro.riscos(slug)}
        if not n.risco:
            problemas.append(
                "risco: contingência é para risco identificado — diga qual (uso de reserva "
                "justificado, G3)"
            )
        elif n.risco not in codigos:
            problemas.append(f"risco: {n.risco} não está no registro de riscos do projeto")
    else:
        if not n.decisao:
            problemas.append(
                "decisao: reserva de gerenciamento é do patrocinador — cite a ata da decisão (GOV)"
            )
    if n.decisao:
        problemas += _ref(c, slug, n.decisao, "decisao", (Tema.GOVERNANCA,))[1]
    return problemas


def registrar_posicao(c: "Componentes", slug: str, n: PosicaoRisco, quem: str) -> RiscoRegistrado:
    """Grava a posição já validada. Materializado abre a pendência de tratá-lo como questão."""
    r = c.registro.gravar_risco(
        RiscoRegistrado(
            projeto=slug, registrado_por=quem, registrado_em=c.agora(), **n.model_dump()
        )
    )
    if r.situacao == "materializado":
        abrir_pendencia_uma_vez(
            c.bib,
            slug,
            PedidoPendencia(
                tipo=TipoPendencia.LACUNA,
                descricao=f"Risco {r.codigo} materializado: tratar como questão "
                "(registro de questões)",
                por_que_importa="O que aconteceu é questão, não incerteza (prumo-riscos)",
                consequencia="o risco segue contado como incerteza e a reserva, como intacta",
                dono=r.dono or c.bib.acervo(slug).projeto.curador,
                prazo=c.bib.hoje() + timedelta(days=DIAS_DE_PRAZO_DA_QUESTAO),
                referencia=RefVersao.ler(r.fonte),
            ),
        )
    return r


CorpoRisco = Annotated[dict[str, Any], Body()]


def rotas_riscos(app: FastAPI, c: "Componentes", ler: Any, operar: Any) -> None:
    lim = Limiares()

    @app.post("/projetos/{slug}/riscos", status_code=201)
    def reavaliar(slug: str, corpo: CorpoRisco, quem: operar) -> dict[str, Any]:
        try:
            n = PosicaoRisco.model_validate(corpo)
        except ValidationError as e:
            raise EntradaRecusada(problemas_pydantic(e)) from e
        problemas = validar_risco(c, slug, n)
        if problemas:
            raise EntradaRecusada(problemas)
        r = registrar_posicao(c, slug, n, quem.nome)
        return {"codigo": r.codigo, "situacao": r.situacao, "alto": alto(r, lim)}

    @app.post("/projetos/{slug}/reserva", status_code=201)
    def usar_reserva(slug: str, corpo: CorpoRisco, quem: operar) -> dict[str, Any]:
        try:
            n = NovoMovimento.model_validate(corpo)
        except ValidationError as e:
            raise EntradaRecusada(problemas_pydantic(e)) from e
        problemas = validar_movimento(c, slug, n)
        if problemas:
            raise EntradaRecusada(problemas)
        m = c.registro.gravar_movimento_reserva(
            MovimentoReserva(
                projeto=slug,
                registrado_por=quem.nome,
                registrado_em=c.agora(),
                **n.model_dump(),
            )
        )
        return {"data": m.data.isoformat(), "valor": m.valor, "tipo": m.tipo}
