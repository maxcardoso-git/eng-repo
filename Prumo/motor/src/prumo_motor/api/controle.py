"""Ciclo de controle pela API: o retrato do período e o início do rito.

O retrato é tirado do registro na hora de abrir o ciclo e vai no estado inicial do rito — o G3
cita exatamente os números que usou, mesmo que alguém retifique a medição depois:

- a medição vigente na data de corte (com a fonte e os índices) e a série até ela;
- a linha de base vigente na data;
- os pedidos fora da base aguardando decisão (mudanças em aberto);
- quantas medições têm ONT diferente da base (mudança sem aprovação é achado).
"""

# Sem `from __future__ import annotations`, como em app.py: o FastAPI lê as anotações das rotas.
from datetime import date
from typing import TYPE_CHECKING, Annotated, Any

from fastapi import Body, FastAPI, Request, Response

from prumo_motor.api.calibracao import do_projeto as limiares_do_projeto
from prumo_motor.api.entregas import resumo as resumo_entregas
from prumo_motor.api.linha_de_base import linha_json, vigente_em
from prumo_motor.api.marcos import marcos_json
from prumo_motor.api.painel import com_prazo_agregado, medicao_json, vigentes
from prumo_motor.api.papeis import conferir_revisor
from prumo_motor.api.riscos import resumo as resumo_riscos
from prumo_motor.grafos.rito import EntradaRecusada

if TYPE_CHECKING:
    from prumo_motor.api.app import Componentes


def retrato(c: "Componentes", slug: str, data_corte: date) -> dict[str, Any]:
    # os limiares do projeto como estavam na data de corte: o G3 do período usa os mesmos
    lim, cal = limiares_do_projeto(c, slug, data_corte)
    linhas = c.registro.linhas_de_base(slug)
    corte = data_corte.isoformat()
    ate = com_prazo_agregado(
        [
            medicao_json(m, n, lim, linhas)
            for m, n in vigentes(c.registro.medicoes(slug))
            if m.data_corte <= data_corte
        ],
        linhas,
    )
    medicao = next((m for m in ate if m["data_corte"] == corte), None)
    serie = [
        {
            "data_corte": m["data_corte"],
            "idc": m["indicadores"]["idc"],
            "idp": m["indicadores"]["idp"],
        }
        for m in ate
    ]
    mudancas = []
    for r in c.registro.ritos(slug):
        if r.tipo != "pedido":
            continue
        s = c.execucao.situacao_do_grafo(r.id)
        if s is not None and s.aguardando == "decisao":
            mudancas.append(
                {
                    "rito": r.id,
                    "pedido": (s.estado.get("pedido_texto") or "")[:200],
                    "desde": r.criado_em.date().isoformat(),
                }
            )
    base = vigente_em(linhas, data_corte)
    return {
        "medicao": medicao,
        "fonte_medicao": medicao["fonte"] if medicao else None,
        "serie": serie,
        "serie_idc": [x["idc"] for x in serie if x["idc"] is not None],
        "base": linha_json(base) if base else None,
        "mudancas": mudancas,
        "ont_divergentes": sum(1 for m in ate if m["base"] and not m["base"]["confere"]),
        "calibracao": cal,
        "marcos": marcos_json(c, slug, ate=data_corte),
        "riscos_registrados": resumo_riscos(
            c.registro.riscos(slug),
            c.registro.movimentos_reserva(slug),
            base.contingencia if base else None,
            (medicao["va"] / medicao["ont"]) if medicao else None,
            data_corte,
            lim,
        ),
        "entregas": resumo_entregas(
            c.registro.eventos_entrega(slug),
            data_corte,
            base.ont if base else (medicao["ont"] if medicao else None),
        ),
    }


def retrato_final(c: "Componentes", slug: str, dia: date) -> dict[str, Any]:
    """O que o G4 olha: a última medição, a linha de base, entregas, marcos, riscos abertos e a
    reserva — como estão na data do encerramento."""
    r = retrato(c, slug, dia)
    ate = [m for m in vigentes(c.registro.medicoes(slug)) if m[0].data_corte <= dia]
    ultima = None
    if ate:
        lim, _ = limiares_do_projeto(c, slug, dia)
        linhas = c.registro.linhas_de_base(slug)
        m, n = ate[-1]
        ultima = medicao_json(m, n, lim, linhas, c.registro.eventos_entrega(slug))
    riscos = r["riscos_registrados"]
    return {
        "medicao": ultima,
        "fonte_medicao": ultima["fonte"] if ultima else None,
        "base": r["base"],
        "entregas": resumo_entregas(
            c.registro.eventos_entrega(slug),
            dia,
            (r["base"] or {}).get("ont") or (ultima["ont"] if ultima else None),
        ),
        "marcos": r["marcos"],
        "riscos_abertos": [x for x in riscos["itens"] if x["situacao"] == "aberto"],
        "reserva": riscos["reserva"],
    }


def rotas_controle(app: FastAPI, c: "Componentes", operar: Any, anotar: Any) -> None:
    @app.post("/ritos/encerramento", status_code=202)
    def iniciar_encerramento(
        request: Request,
        response: Response,
        corpo: Annotated[dict[str, Any], Body()],
        p: operar,
    ) -> dict[str, Any]:
        try:
            dia = date.fromisoformat(str(corpo.get("data")))
        except ValueError:
            raise EntradaRecusada(["data: a data do encerramento, AAAA-MM-DD"]) from None
        slug = str(corpo.get("projeto") or "")
        c.bib.acervo(slug)  # ProjetoInexistente vira 404
        if problemas := conferir_revisor(c.registro, slug, corpo):
            raise EntradaRecusada(problemas)
        rito_id = c.execucao.iniciar_encerramento(corpo, retrato_final(c, slug, dia), p)
        anotar(request, rito_id=rito_id)
        response.headers["Location"] = f"/ritos/{rito_id}"
        return c.execucao.situacao(rito_id)

    @app.post("/ritos/controle", status_code=202)
    def iniciar_controle(
        request: Request,
        response: Response,
        corpo: Annotated[dict[str, Any], Body()],
        p: operar,
    ) -> dict[str, Any]:
        try:
            data_corte = date.fromisoformat(str(corpo.get("data_corte")))
        except ValueError:
            raise EntradaRecusada(["data_corte: a data de corte do período, AAAA-MM-DD"]) from None
        slug = str(corpo.get("projeto") or "")
        c.bib.acervo(slug)  # ProjetoInexistente vira 404
        if problemas := conferir_revisor(c.registro, slug, corpo):
            raise EntradaRecusada(problemas)
        rito_id = c.execucao.iniciar_controle(corpo, retrato(c, slug, data_corte), p)
        anotar(request, rito_id=rito_id)
        response.headers["Location"] = f"/ritos/{rito_id}"
        return c.execucao.situacao(rito_id)
