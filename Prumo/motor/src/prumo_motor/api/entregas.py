"""Entregas e aceite: o VA reconhecido sai da regra de medição, não da opinião.

`prumo-custos`: "VA exige regra de medição declarada no plano (0/100, 50/50, marcos ponderados,
% físico verificável). '% que o time acha que fez' não é VA." `prumo-gates`: a cadeia de aceite é
8.3 Controlar a Qualidade (entrega **verificada**) → 5.5 Validar o Escopo (entrega **aceita**);
entrega que não passou por 8.3 não vai para validação.

Cada entrega tem um histórico só de acréscimo:

- `planejada` — nome, valor (o VP do pacote) e a regra, do plano de custos ou da EAP aprovados;
  replanejar (outro valor ou outra regra) pede a ata da decisão;
- `iniciada`, `percentual` (o físico, com evidência — só na regra percentual);
- `verificada` (8.3), `aceita` (5.5, com o termo de aceite e o nome de quem aceitou).

VA da entrega numa data: aceita = 100%; senão 0/100 = 0, 50/50 = 50% se iniciada, percentual = o
último físico registrado. Quando as entregas cobrem o ONT inteiro (a regra dos 100% da EAP), o VA da
medição é o que elas reconhecem — VA acima disso volta com o problema.
"""

# Sem `from __future__ import annotations`, como em app.py: o FastAPI lê as anotações das rotas.
from dataclasses import dataclass
from datetime import date
from typing import TYPE_CHECKING, Annotated, Any, Literal

from fastapi import Body, FastAPI
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from prumo_motor.api.papeis import pode_aceitar
from prumo_motor.api.registro import EventoEntrega
from prumo_motor.biblioteca.modelo import RefVersao, Tema
from prumo_motor.grafos.esquemas import _nome_de_pessoa
from prumo_motor.grafos.rito import EntradaRecusada, problemas_pydantic

if TYPE_CHECKING:
    from prumo_motor.api.app import Componentes

Regra = Literal["0/100", "50/50", "percentual"]
Evento = Literal["planejada", "iniciada", "percentual", "verificada", "aceita"]
TOLERANCIA_COBERTURA = 0.005  # Σ valor das entregas = ONT, a menos de arredondamento

TEMAS_DA_FONTE: dict[str, tuple[Tema, ...]] = {
    "planejada": (Tema.CUSTOS, Tema.PLANEJAMENTO),
    "iniciada": (Tema.CONTROLE, Tema.EXECUCAO),
    "percentual": (Tema.CONTROLE, Tema.EXECUCAO),
    "verificada": (Tema.EXECUCAO, Tema.CONTROLE),
    "aceita": (Tema.EXECUCAO,),
}


@dataclass
class EstadoEntrega:
    codigo: str
    nome: str = ""
    valor: float = 0.0
    regra: str = "0/100"
    planejada_em: date | None = None
    iniciada_em: date | None = None
    percentual: float | None = None
    verificada_em: date | None = None
    aceita_em: date | None = None
    aceita_por: str | None = None
    termo: str | None = None

    @property
    def fracao(self) -> float:
        if self.aceita_em:
            return 1.0
        if self.regra == "50/50":
            return 0.5 if self.iniciada_em else 0.0
        if self.regra == "percentual":
            return min(self.percentual or 0.0, 1.0)
        return 0.0

    @property
    def situacao(self) -> str:
        if self.aceita_em:
            return "aceita"
        if self.verificada_em:
            return "verificada"
        if self.iniciada_em or self.percentual:
            return "em_andamento"
        return "planejada"


def estados(eventos: list[EventoEntrega], ate: date | None = None) -> dict[str, EstadoEntrega]:
    saida: dict[str, EstadoEntrega] = {}
    for ev in sorted(eventos, key=lambda x: (x.data, x.id or 0)):
        if ate is not None and ev.data > ate:
            continue
        e = saida.setdefault(ev.codigo, EstadoEntrega(ev.codigo))
        if ev.evento == "planejada":
            e.nome, e.valor, e.regra = ev.nome or e.nome, ev.valor or e.valor, ev.regra or e.regra
            e.planejada_em = e.planejada_em or ev.data
        elif ev.evento == "iniciada":
            e.iniciada_em = e.iniciada_em or ev.data
        elif ev.evento == "percentual":
            e.percentual = ev.percentual
            e.iniciada_em = e.iniciada_em or ev.data
        elif ev.evento == "verificada":
            e.verificada_em = ev.data
        elif ev.evento == "aceita":
            e.aceita_em, e.aceita_por, e.termo = ev.data, ev.quem, ev.fonte
    return {k: v for k, v in saida.items() if v.planejada_em}


def resumo(eventos: list[EventoEntrega], ate: date | None, ont: float | None) -> dict[str, Any]:
    """As entregas numa data: VA reconhecido pela regra, cobertura do ONT e a cadeia de aceite."""
    es = sorted(estados(eventos, ate).values(), key=lambda x: x.codigo)
    total = sum(e.valor for e in es)
    va = sum(e.valor * e.fracao for e in es)
    cobertura = total / ont if ont else None
    return {
        "itens": [
            {
                "codigo": e.codigo,
                "nome": e.nome,
                "valor": e.valor,
                "regra": e.regra,
                "situacao": e.situacao,
                "fracao": e.fracao,
                "va": e.valor * e.fracao,
                "iniciada_em": e.iniciada_em.isoformat() if e.iniciada_em else None,
                "percentual": e.percentual,
                "verificada_em": e.verificada_em.isoformat() if e.verificada_em else None,
                "aceita_em": e.aceita_em.isoformat() if e.aceita_em else None,
                "aceita_por": e.aceita_por,
                "termo": e.termo,
            }
            for e in es
        ],
        "valor_total": total,
        "va_reconhecido": va,
        "cobertura": cobertura,
        "estrita": cobertura is not None and abs(cobertura - 1) <= TOLERANCIA_COBERTURA,
        "aceitas": sum(1 for e in es if e.aceita_em),
        "verificadas_sem_aceite": sum(1 for e in es if e.verificada_em and not e.aceita_em),
    }


class NovoEvento(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    codigo: str = Field(pattern=r"^E-\d{2,3}$", description="E-01, E-02…")
    evento: Evento
    data: date
    fonte: str = Field(min_length=1)
    nome: str | None = None
    valor: float | None = Field(default=None, gt=0)
    regra: Regra | None = None
    percentual: float | None = Field(default=None, ge=0, le=1)
    quem: str | None = None
    decisao: str | None = None
    observacao: str | None = None

    @field_validator("quem")
    @classmethod
    def _quem(cls, v: str | None) -> str | None:
        return _nome_de_pessoa(v, "quem") if v and v.strip() else None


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
    return (ref, a), []


def validar(c: "Componentes", slug: str, n: NovoEvento) -> list[str]:
    problemas: list[str] = []
    if n.data > c.bib.hoje():
        problemas.append("data: no futuro — registre o que já aconteceu")
    achado, erros = _ref(c, slug, n.fonte, "fonte", TEMAS_DA_FONTE[n.evento])
    problemas += erros
    atual = estados(c.registro.eventos_entrega(slug)).get(n.codigo)

    if n.evento == "planejada":
        if not (n.nome and len(n.nome) >= 3) or n.valor is None or n.regra is None:
            problemas.append("planejada: nome, valor (o VP do pacote) e a regra de medição do VA")
        if achado is not None and achado[0].versao not in achado[1].aprovacoes:
            problemas.append(
                f"fonte: {achado[0]} não está aprovado — a entrega entra pelo plano aprovado"
            )
        if atual is not None:
            mudou = (n.valor, n.regra) != (atual.valor, atual.regra)
            if mudou and not n.decisao:
                problemas.append(
                    f"decisao: {n.codigo} muda de valor ou de regra — é mudança de linha de base: "
                    "cite a ata da decisão (GOV)"
                )
        if n.decisao:
            problemas += _ref(c, slug, n.decisao, "decisao", (Tema.GOVERNANCA,))[1]
        return problemas

    if atual is None:
        return [*problemas, f"{n.codigo}: entrega não planejada — registre o plano dela antes"]
    if atual.planejada_em and n.data < atual.planejada_em:
        problemas.append("data: antes do plano da entrega")
    if atual.aceita_em:
        problemas.append(f"{n.codigo}: já aceita em {atual.aceita_em:%d/%m/%Y}")
    if n.evento == "iniciada" and atual.iniciada_em:
        problemas.append(f"{n.codigo}: já iniciada em {atual.iniciada_em:%d/%m/%Y}")
    if n.evento == "percentual":
        if atual.regra != "percentual":
            problemas.append(
                f"percentual: {n.codigo} mede o VA por {atual.regra} — físico não conta aqui"
            )
        if n.percentual is None:
            problemas.append("percentual: o físico verificável, de 0 a 1")
    if n.evento == "aceita":
        if not atual.verificada_em:
            problemas.append(
                f"{n.codigo}: sem verificação (8.3) — entrega que não passou pela qualidade não "
                "vai para validação"
            )
        elif n.data < atual.verificada_em:
            problemas.append("data: o aceite vem depois da verificação")
        if not n.quem:
            problemas.append("quem: o nome de quem aceitou (5.5) — aceite é nominal")
        elif not pode_aceitar(c.registro, slug, n.quem):
            problemas.append(
                f"quem: {n.quem} não é aceitante nem patrocinador registrado do projeto — o aceite "
                "é de quem tem o papel (5.5, Art. 2)"
            )
    return problemas


CorpoEvento = Annotated[dict[str, Any], Body()]


def rotas_entregas(app: FastAPI, c: "Componentes", ler: Any, operar: Any) -> None:
    @app.get("/projetos/{slug}/entregas")
    def listar(slug: str, _: ler) -> dict[str, Any]:
        c.bib.acervo(slug)
        return resumo(c.registro.eventos_entrega(slug), None, None)

    @app.post("/projetos/{slug}/entregas", status_code=201)
    def registrar(slug: str, corpo: CorpoEvento, quem: operar) -> dict[str, Any]:
        try:
            n = NovoEvento.model_validate(corpo)
        except ValidationError as e:
            raise EntradaRecusada(problemas_pydantic(e)) from e
        problemas = validar(c, slug, n)
        if problemas:
            raise EntradaRecusada(problemas)
        c.registro.gravar_evento_entrega(
            EventoEntrega(
                projeto=slug,
                registrado_por=quem.nome,
                registrado_em=c.agora(),
                **n.model_dump(),
            )
        )
        return resumo(c.registro.eventos_entrega(slug), None, None)
