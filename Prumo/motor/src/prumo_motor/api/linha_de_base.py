"""Linha de base de custo controlada: o ONT tem fonte e só muda por decisão registrada.

`prumo-controle`, Frente 2: "Toda alteração que mexa em linha de base de escopo, prazo ou custo
entra no log antes de executar. Mudança em execução sem aprovação é achado." Aqui isso vira regra:

- a versão 1 sai do documento de custos (`CUS`) **aprovado** no catálogo do projeto;
- da versão 2 em diante, além do documento de custos novo, a **ata da decisão** (`GOV`) que mudou a
  base — quem decide é a alçada; quem registra só registra (Art. 2);
- versão registrada não se reescreve: mudar é registrar a seguinte (o banco não deixa);
- a medição usa o ONT da versão vigente na data de corte. ONT diferente volta com o problema: ou o
  status está errado, ou houve mudança sem a decisão registrada — e isso é achado, não ajuste.

Medição registrada antes de existir linha de base continua como está; o painel mostra se ela confere
com a base vigente na data dela.
"""

# Sem `from __future__ import annotations`, como em app.py: o FastAPI lê as anotações das rotas.
from datetime import date
from typing import TYPE_CHECKING, Annotated, Any

from fastapi import Body, FastAPI
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from prumo_motor.api.registro import LinhaDeBaseRegistrada
from prumo_motor.biblioteca.modelo import RefVersao, Tema
from prumo_motor.grafos.rito import EntradaRecusada, problemas_pydantic

if TYPE_CHECKING:
    from prumo_motor.api.app import Componentes


class NovaLinhaDeBase(BaseModel):
    """O que se registra: o ONT da versão, desde quando vale, de onde saiu e quem decidiu mudar."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    ont: float = Field(gt=0)
    contingencia: float | None = Field(default=None, ge=0)
    vigente_desde: date
    fonte: str = Field(min_length=1, description="ref do documento de custos aprovado: CUS-001 v1")
    decisao: str | None = Field(
        default=None, description="ref da ata da decisão (GOV): obrigatória da versão 2 em diante"
    )
    motivo: str = Field(min_length=10)


def vigente_em(linhas: list[LinhaDeBaseRegistrada], dia: date) -> LinhaDeBaseRegistrada | None:
    """A versão que valia no dia: a de maior número entre as que já tinham começado."""
    valendo = [x for x in linhas if x.vigente_desde <= dia]
    return max(valendo, key=lambda x: x.versao) if valendo else None


def _artefato_do_catalogo(
    c: "Componentes", slug: str, texto: str, campo: str, tema: Tema, oque: str
) -> tuple[RefVersao | None, list[str]]:
    try:
        ref = RefVersao.ler(texto)
    except ValueError:
        exemplo = f"{tema.prefixo}-001 v1"
        return None, [f"{campo}: escreva a referência {oque}, como {exemplo}"]
    acervo = c.bib.acervo(slug)
    artefato = acervo.artefato(ref.id)
    if artefato is None or acervo.versao(ref) is None:
        return None, [f"{campo}: {ref} não está no catálogo do projeto (Art. 4)"]
    if artefato.tema is not tema:
        return None, [f"{campo}: {ref} não é {oque} ({tema.value})"]
    return ref, []


def validar(c: "Componentes", slug: str, n: NovaLinhaDeBase) -> tuple[int, list[str]]:
    """A versão que esta registraria e os problemas que a impedem."""
    linhas = c.registro.linhas_de_base(slug)
    versao = len(linhas) + 1
    anterior = linhas[-1] if linhas else None
    problemas: list[str] = []
    if n.vigente_desde > c.bib.hoje():
        problemas.append("vigente_desde: no futuro — registre quando a decisão já valer")
    ref, erros = _artefato_do_catalogo(
        c, slug, n.fonte, "fonte", Tema.CUSTOS, "do documento de custos"
    )
    problemas += erros
    if ref is not None:
        artefato = c.bib.acervo(slug).artefato(ref.id)
        if artefato is not None and ref.versao not in artefato.aprovacoes:
            problemas.append(
                f"fonte: {ref} não está aprovado — linha de base só vale aprovada "
                "(o documento passa por aprovação antes)"
            )
    if anterior is None:
        if n.decisao:
            _, erros = _artefato_do_catalogo(
                c, slug, n.decisao, "decisao", Tema.GOVERNANCA, "da ata da decisão"
            )
            problemas += erros
        return versao, problemas
    if not n.decisao:
        problemas.append(
            f"decisao: a versão {versao} muda a linha de base — cite a ata da decisão (GOV) que a "
            "aprovou. Mudança sem aprovação é achado (prumo-controle, Frente 2)"
        )
    else:
        _, erros = _artefato_do_catalogo(
            c, slug, n.decisao, "decisao", Tema.GOVERNANCA, "da ata da decisão"
        )
        problemas += erros
    if n.vigente_desde < anterior.vigente_desde:
        problemas.append(
            f"vigente_desde: antes da versão {anterior.versao} (desde "
            f"{anterior.vigente_desde:%d/%m/%Y}) — a base nova vale daqui para a frente"
        )
    if ref is not None and str(ref) == anterior.fonte:
        problemas.append(
            f"fonte: {ref} é o mesmo documento da versão {anterior.versao} — a base nova sai do "
            "documento de custos replanejado (uma versão nova dele)"
        )
    return versao, problemas


def linha_json(x: LinhaDeBaseRegistrada) -> dict[str, Any]:
    return {
        "versao": x.versao,
        "ont": x.ont,
        "contingencia": x.contingencia,
        "vigente_desde": x.vigente_desde.isoformat(),
        "fonte": x.fonte,
        "decisao": x.decisao,
        "motivo": x.motivo,
        "registrado_por": x.registrado_por,
        "registrado_em": x.registrado_em.isoformat(),
    }


def conferir_ont(
    linhas: list[LinhaDeBaseRegistrada], data_corte: date, ont: float
) -> dict[str, Any] | None:
    """Como a medição fica diante da base vigente na data dela; None se não havia base."""
    base = vigente_em(linhas, data_corte)
    if base is None:
        return None
    return {"versao": base.versao, "ont": base.ont, "confere": abs(base.ont - ont) < 0.005}


CorpoLinhaDeBase = Annotated[dict[str, Any], Body()]


def rotas_linha_de_base(app: FastAPI, c: "Componentes", ler: Any, operar: Any) -> None:
    @app.get("/projetos/{slug}/linha-de-base")
    def listar(slug: str, _: ler) -> list[dict[str, Any]]:
        c.bib.acervo(slug)
        return [linha_json(x) for x in c.registro.linhas_de_base(slug)]

    @app.post("/projetos/{slug}/linha-de-base", status_code=201)
    def registrar(slug: str, corpo: CorpoLinhaDeBase, quem: operar) -> dict[str, Any]:
        try:
            n = NovaLinhaDeBase.model_validate(corpo)
        except ValidationError as e:
            raise EntradaRecusada(problemas_pydantic(e)) from e
        versao, problemas = validar(c, slug, n)
        if problemas:
            raise EntradaRecusada(problemas)
        x = c.registro.gravar_linha_de_base(
            LinhaDeBaseRegistrada(
                projeto=slug,
                versao=versao,
                registrado_por=quem.nome,
                registrado_em=c.agora(),
                **n.model_dump(),
            )
        )
        return linha_json(x)
