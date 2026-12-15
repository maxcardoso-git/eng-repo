"""Marcos do cronograma: prazo medido por marcos, como o método pede perto do fim.

`prumo-planejamento`: marcos marcando **quais são contratuais** — origem de multa e de pleito.
`gates-de-validacao.md` (G3): perto do encerramento, prazo por marcos/caminho crítico — o IDP
degenera para 1,0. Aqui:

- o marco entra pela linha de base de cronograma (`PLA`) **aprovada**, com a data-base;
- cada status (`CTL`) registra a posição: previsto ou realizado — nada se reescreve, a última
  posição de cada código é a que vale;
- mudar a data-base (ou deixar de ser contratual) é mudar a linha de base de prazo: pede a ata da
  decisão (`GOV`), como a linha de base de custo.

O farol de cada marco: realizado no prazo 🟢; deslize ou vencido sem conclusão 🟡 — 🔴 se o marco é
contratual ou se venceu sem conclusão.
"""

# Sem `from __future__ import annotations`, como em app.py: o FastAPI lê as anotações das rotas.
from datetime import date
from typing import TYPE_CHECKING, Annotated, Any

from fastapi import Body, FastAPI
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from prumo_motor.api.registro import MarcoRegistrado
from prumo_motor.biblioteca.modelo import RefVersao, Tema
from prumo_motor.grafos.rito import EntradaRecusada, problemas_pydantic

if TYPE_CHECKING:
    from prumo_motor.api.app import Componentes


class PosicaoMarco(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    codigo: str = Field(pattern=r"^M-\d{2,3}$", description="M-01, M-02…")
    nome: str = Field(min_length=3)
    contratual: bool = False
    data_base: date
    previsto: date | None = None
    concluido_em: date | None = None
    data_corte: date = Field(description="a data do status que traz esta posição")
    fonte: str = Field(min_length=1)
    decisao: str | None = None
    observacao: str | None = None


def vigentes(marcos: list[MarcoRegistrado]) -> dict[str, MarcoRegistrado]:
    """A posição que vale de cada marco: a de data de corte mais recente (e, nela, a última)."""
    atual: dict[str, MarcoRegistrado] = {}
    for m in marcos:
        a = atual.get(m.codigo)
        if a is None or (m.data_corte, m.id or 0) >= (a.data_corte, a.id or 0):
            atual[m.codigo] = m
    return atual


def marco_json(m: MarcoRegistrado, hoje: date, historico: list[MarcoRegistrado]) -> dict[str, Any]:
    referencia = m.concluido_em or m.previsto or m.data_base
    deslize = (referencia - m.data_base).days
    concluido = m.concluido_em is not None
    vencido = not concluido and referencia < hoje
    if concluido and deslize <= 0:
        farol = "verde"
    elif vencido:
        farol = "vermelho"
    elif deslize > 0:
        farol = "vermelho" if m.contratual else "amarelo"
    else:
        farol = "verde"
    bases = sorted({x.data_base for x in historico if x.codigo == m.codigo})
    return {
        "codigo": m.codigo,
        "nome": m.nome,
        "contratual": m.contratual,
        "data_base": m.data_base.isoformat(),
        "previsto": m.previsto.isoformat() if m.previsto else None,
        "concluido_em": m.concluido_em.isoformat() if m.concluido_em else None,
        "data_corte": m.data_corte.isoformat(),
        "fonte": m.fonte,
        "decisao": m.decisao,
        "situacao": "concluido" if concluido else ("previsto" if m.previsto else "sem_posicao"),
        "deslize_dias": deslize,
        "vencido": vencido,
        "farol": farol,
        "bases_anteriores": [b.isoformat() for b in bases if b != m.data_base],
        "registrado_por": m.registrado_por,
    }


def marcos_json(c: "Componentes", slug: str, ate: date | None = None) -> list[dict[str, Any]]:
    """A posição de cada marco hoje — ou como estava numa data (o retrato do G3 do período)."""
    todos = [m for m in c.registro.marcos(slug) if ate is None or m.data_corte <= ate]
    hoje = ate or c.bib.hoje()
    return [
        marco_json(m, hoje, todos)
        for m in sorted(vigentes(todos).values(), key=lambda x: (x.data_base, x.codigo))
    ]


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
        nomes = " ou ".join(t.value for t in temas)
        return None, [f"{campo}: {ref} não é de {nomes}"]
    return (ref, a), []


def validar(c: "Componentes", slug: str, n: PosicaoMarco) -> list[str]:
    problemas: list[str] = []
    hoje = c.bib.hoje()
    if n.data_corte > hoje:
        problemas.append("data_corte: no futuro — a posição é do status que já saiu")
    if n.previsto and n.concluido_em:
        problemas.append("previsto e concluído juntos: marco concluído não tem previsão")
    if n.concluido_em and n.concluido_em > n.data_corte:
        problemas.append("concluido_em: depois da data do status — o realizado já aconteceu")
    anteriores = [m for m in c.registro.marcos(slug) if m.codigo == n.codigo]
    atual = vigentes(anteriores).get(n.codigo)
    if atual is None:
        achado, erros = _ref(c, slug, n.fonte, "fonte", (Tema.PLANEJAMENTO,))
        problemas += erros
        if achado is not None:
            ref, artefato = achado
            if ref.versao not in artefato.aprovacoes:
                problemas.append(
                    f"fonte: {ref} não está aprovado — o marco entra pela linha de base de "
                    "cronograma aprovada"
                )
        return problemas
    _, erros = _ref(c, slug, n.fonte, "fonte", (Tema.CONTROLE, Tema.PLANEJAMENTO))
    problemas += erros
    if n.data_corte < atual.data_corte:
        problemas.append(
            f"data_corte: antes da última posição de {n.codigo} "
            f"({atual.data_corte:%d/%m/%Y}) — a posição anda para a frente"
        )
    mudou_base = n.data_base != atual.data_base or n.contratual != atual.contratual
    if mudou_base and not n.decisao:
        problemas.append(
            f"decisao: {n.codigo} muda a data-base (ou o compromisso contratual) — é mudança de "
            "linha de base de prazo: cite a ata da decisão (GOV). Mudança sem aprovação é achado "
            "(prumo-controle, Frente 2)"
        )
    if n.decisao:
        _, erros = _ref(c, slug, n.decisao, "decisao", (Tema.GOVERNANCA,))
        problemas += erros
    return problemas


CorpoMarco = Annotated[dict[str, Any], Body()]


def rotas_marcos(app: FastAPI, c: "Componentes", ler: Any, operar: Any) -> None:
    @app.get("/projetos/{slug}/marcos")
    def listar(slug: str, _: ler) -> dict[str, Any]:
        c.bib.acervo(slug)
        historico = c.registro.marcos(slug)
        return {
            "marcos": marcos_json(c, slug),
            "historico": [
                {
                    **{k: v for k, v in vars(m).items() if k not in ("registrado_em", "projeto")},
                    "data_base": m.data_base.isoformat(),
                    "data_corte": m.data_corte.isoformat(),
                    "previsto": m.previsto.isoformat() if m.previsto else None,
                    "concluido_em": m.concluido_em.isoformat() if m.concluido_em else None,
                }
                for m in historico
            ],
        }

    @app.post("/projetos/{slug}/marcos", status_code=201)
    def registrar(slug: str, corpo: CorpoMarco, quem: operar) -> dict[str, Any]:
        try:
            n = PosicaoMarco.model_validate(corpo)
        except ValidationError as e:
            raise EntradaRecusada(problemas_pydantic(e)) from e
        problemas = validar(c, slug, n)
        if problemas:
            raise EntradaRecusada(problemas)
        m = c.registro.gravar_marco(
            MarcoRegistrado(
                projeto=slug,
                registrado_por=quem.nome,
                registrado_em=c.agora(),
                **n.model_dump(),
            )
        )
        return marco_json(m, c.bib.hoje(), c.registro.marcos(slug))
