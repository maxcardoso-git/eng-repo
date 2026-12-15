"""Avisos e conformidade do portfólio: o que pede ação agora, e quem está seguindo o método.

Os avisos saem do que está registrado — nada se digita aqui:

- pendência vencida (🔴) ou vencendo na semana (🟡) — Art. 9: lacuna tem dono e prazo;
- decisão parada: rito aguardando a alçada há mais de 7 dias (🟡), 14 (🔴);
- status atrasado: projeto em execução sem medição no último mês fechado (🟡) — `prumo-controle`:
  sem dado, o status é "sem medição", e essa é a informação;
- IDC abaixo do bloqueio pelo número de períodos do método (🔴) — o gatilho do G3;
- marco contratual vencido (🔴) ou a 15 dias (🟡) — multa e pleito;
- entrega verificada esperando aceite há mais de 14 dias (🟡);
- riscos altos sem resposta e sem decisão do CCB: um (🟡), dois ou mais (🔴);
- reserva à frente do avanço além do limite (🟡), esgotada (🔴).

A cadência e os limiares são os calibrados no G1 de cada projeto; sem calibração, mensal e defaults.
A entrega por Teams ou Slack é a F7: o conector lê `GET /avisos` — o canal ainda é decisão em
aberto.
"""

# Sem `from __future__ import annotations`, como em app.py: o FastAPI lê as anotações das rotas.
from datetime import date, timedelta
from typing import TYPE_CHECKING, Any

from fastapi import FastAPI

from prumo_motor.api.calibracao import CADENCIA_PADRAO
from prumo_motor.api.calibracao import do_projeto as limiares_do_projeto
from prumo_motor.api.painel import projeto_json
from prumo_motor.dominio.limiares import Limiares

if TYPE_CHECKING:
    from prumo_motor.api.app import Componentes

DIAS_DECISAO_ATENCAO = 7
DIAS_DECISAO_CRITICO = 14
DIAS_PENDENCIA_VENCENDO = 7
DIAS_MARCO_PROXIMO = 15
DIAS_ACEITE_PARADO = 14
DIAS_CADENCIA = 45  # um ciclo mensal com folga para fechar o mês


def _fim_do_mes_anterior(hoje: date) -> date:
    return hoje.replace(day=1) - timedelta(days=1)


def _aviso(
    gravidade: str, tipo: str, slug: str, nome: str, titulo: str, detalhe: str, link: str
) -> dict[str, str]:
    return {
        "gravidade": gravidade,
        "tipo": tipo,
        "projeto": slug,
        "projeto_nome": nome,
        "titulo": titulo,
        "detalhe": detalhe,
        "link": link,
    }


def avisos_e_conformidade(
    c: "Componentes", slug: str, lim: Limiares
) -> tuple[list[dict[str, str]], dict[str, Any]]:
    hoje = c.bib.hoje()
    acervo = c.bib.acervo(slug)
    lim, _ = limiares_do_projeto(c, slug)  # os calibrados no G1, ou os defaults
    p = projeto_json(c, slug, lim, acervo)
    cad = p["cadencia_dias"]
    janela = cad + 15  # a cadência, com folga para fechar o período
    nome = p["nome"]
    foco = f"/painel?foco={slug}"
    avisos: list[dict[str, str]] = []

    abertas = [x for x in acervo.pendencias if x.aberta]
    for x in abertas:
        if x.prazo < hoje:
            avisos.append(
                _aviso(
                    "vermelho",
                    "pendencia",
                    slug,
                    nome,
                    f"Pendência {x.numero} vencida em {x.prazo:%d/%m/%Y}",
                    f"{x.descricao} — {x.dono}",
                    f"/projetos/{slug}",
                )
            )
        elif x.prazo <= hoje + timedelta(days=DIAS_PENDENCIA_VENCENDO):
            avisos.append(
                _aviso(
                    "amarelo",
                    "pendencia",
                    slug,
                    nome,
                    f"Pendência {x.numero} vence em {x.prazo:%d/%m/%Y}",
                    f"{x.descricao} — {x.dono}",
                    f"/projetos/{slug}",
                )
            )

    ritos = c.registro.ritos(slug)
    for r in ritos:
        s = c.execucao.situacao_do_grafo(r.id)
        if s is None or s.aguardando != "decisao":
            continue
        dias = (hoje - r.criado_em.date()).days
        if dias > DIAS_DECISAO_ATENCAO:
            avisos.append(
                _aviso(
                    "vermelho" if dias > DIAS_DECISAO_CRITICO else "amarelo",
                    "decisao",
                    slug,
                    nome,
                    f"Decisão parada há {dias} dias",
                    f"{r.tipo}: o rito espera a alçada (Art. 2)",
                    f"/ritos/{r.id}",
                )
            )

    medicoes = p["medicoes"]
    em_execucao = bool(medicoes) or p["linha_de_base"] is not None
    fechado = _fim_do_mes_anterior(hoje)
    if cad == CADENCIA_PADRAO:  # mensal: o mês fechado tem de estar medido
        status_em_dia = any(
            date.fromisoformat(m["data_corte"]) >= fechado.replace(day=1) for m in medicoes
        )
        titulo_status = f"Sem medição de {fechado:%m/%Y}"
    else:  # cadência calibrada no G1
        status_em_dia = any(
            date.fromisoformat(m["data_corte"]) >= hoje - timedelta(days=janela) for m in medicoes
        )
        titulo_status = f"Sem medição na cadência de {cad} dias"
    if em_execucao and not status_em_dia:
        avisos.append(
            _aviso(
                "amarelo",
                "status",
                slug,
                nome,
                titulo_status,
                "o status do período é 'sem medição' — registrar a partir do CTL do mês",
                foco,
            )
        )
    if p["idc_abaixo_do_bloqueio"] >= lim.periodos_sustentado.valor:
        avisos.append(
            _aviso(
                "vermelho",
                "g3",
                slug,
                nome,
                f"IDC abaixo do bloqueio há {p['idc_abaixo_do_bloqueio']} medições",
                "gatilho sustentado do G3: rodar o ciclo de controle",
                foco,
            )
        )

    for m in p["marcos"]:
        if not m["contratual"] or m["concluido_em"]:
            continue
        alvo = date.fromisoformat(m["previsto"] or m["data_base"])
        if m["vencido"]:
            avisos.append(
                _aviso(
                    "vermelho",
                    "marco",
                    slug,
                    nome,
                    f"Marco contratual {m['codigo']} vencido",
                    f"{m['nome']} — multa e pleito: notificar no prazo do contrato",
                    foco,
                )
            )
        elif alvo <= hoje + timedelta(days=DIAS_MARCO_PROXIMO):
            avisos.append(
                _aviso(
                    "amarelo",
                    "marco",
                    slug,
                    nome,
                    f"Marco contratual {m['codigo']} em {alvo:%d/%m/%Y}",
                    m["nome"],
                    foco,
                )
            )

    for e in p["entregas"]["itens"]:
        if e["verificada_em"] and not e["aceita_em"]:
            dias = (hoje - date.fromisoformat(e["verificada_em"])).days
            if dias > DIAS_ACEITE_PARADO:
                avisos.append(
                    _aviso(
                        "amarelo",
                        "aceite",
                        slug,
                        nome,
                        f"Entrega {e['codigo']} verificada há {dias} dias, sem aceite",
                        f"{e['nome']} — o VA dela segue pela regra até o aceite (5.5)",
                        foco,
                    )
                )

    riscos = p["riscos"]
    altos = riscos["altos_sem_resposta"]
    if altos:
        avisos.append(
            _aviso(
                "vermelho" if len(altos) >= lim.riscos_altos_bloqueio.valor else "amarelo",
                "risco",
                slug,
                nome,
                f"{len(altos)} risco(s) alto(s) sem resposta",
                ", ".join(altos) + " — sem resposta e sem decisão do CCB",
                foco,
            )
        )
    reserva = riscos["reserva"]
    if reserva["esgotada"]:
        avisos.append(
            _aviso("vermelho", "reserva", slug, nome, "Contingência esgotada", "replanejar", foco)
        )
    elif reserva["folga_pp"] is not None and reserva["folga_pp"] >= reserva["limite_pp"]:
        avisos.append(
            _aviso(
                "amarelo",
                "reserva",
                slug,
                nome,
                f"Reserva {round(reserva['folga_pp'] * 100)} p.p. à frente do avanço",
                "consumo da contingência acima do avanço do VA",
                foco,
            )
        )

    limite = hoje - timedelta(days=janela)
    ciclos = [r for r in ritos if r.tipo == "controle" and r.criado_em.date() >= limite]
    varredura = acervo.varreduras[-1] if acervo.varreduras else None
    riscos_recentes = any(date.fromisoformat(x["data"]) >= limite for x in riscos["itens"])
    criterios = {
        "linha_de_base": {
            "ok": p["linha_de_base"] is not None,
            "nota": f"v{p['linha_de_base']['versao']}" if p["linha_de_base"] else "sem base",
        },
        "status_do_mes": {
            "ok": status_em_dia or not em_execucao,
            "nota": "em dia"
            if status_em_dia
            else ("sem medição do mês" if em_execucao else "não iniciado"),
        },
        "ciclo_g3": {
            "ok": bool(ciclos),
            "nota": f"{len(ciclos)} ciclo(s) nos últimos {janela} dias"
            if ciclos
            else "nenhum ciclo recente",
        },
        "pendencias": {
            "ok": not any(x.prazo < hoje for x in abertas),
            "nota": f"{sum(1 for x in abertas if x.prazo < hoje)} vencida(s) de {len(abertas)}",
        },
        "varredura": {
            "ok": bool(
                varredura
                and varredura.data >= limite
                and varredura.conclusao.value == "acervo confiável"
            ),
            "nota": f"{varredura.data:%d/%m/%Y} · {varredura.conclusao.value}"
            if varredura
            else "nunca varrida",
        },
        "riscos": {
            "ok": riscos_recentes,
            "nota": "reavaliados na cadência" if riscos_recentes else "sem reavaliação recente",
        },
        "marcos": {
            "ok": bool(p["marcos"]),
            "nota": f"{len(p['marcos'])} marco(s)" if p["marcos"] else "sem marcos",
        },
        "papeis": {
            "ok": any(x["papel"] == "patrocinador" for x in p["papeis"]),
            "nota": (
                f"{len(p['papeis'])} papel(is), com patrocinador"
                if any(x["papel"] == "patrocinador" for x in p["papeis"])
                else (
                    f"{len(p['papeis'])} papel(is), sem patrocinador"
                    if p["papeis"]
                    else "sem alçada formalizada"
                )
            ),
        },
    }
    return avisos, {"slug": slug, "nome": nome, "criterios": criterios}


CRITERIOS = {
    "linha_de_base": "Linha de base registrada",
    "status_do_mes": "Status do mês medido",
    "ciclo_g3": "Ciclo de controle na cadência",
    "pendencias": "Sem pendência vencida",
    "varredura": "Varredura em dia e confiável",
    "riscos": "Riscos reavaliados",
    "marcos": "Marcos registrados",
    "papeis": "Alçada formalizada (papéis)",
}
ORDEM = {"vermelho": 0, "amarelo": 1}


def rotas_avisos(app: FastAPI, c: "Componentes", ler: Any) -> None:
    lim = Limiares()

    @app.get("/avisos")
    def avisos(_: ler) -> dict[str, Any]:
        todos: list[dict[str, str]] = []
        conformidade = []
        for projeto in c.bib.projetos():
            a, conf = avisos_e_conformidade(c, projeto.slug, lim)
            todos += a
            conformidade.append(conf)
        resumo = {
            k: (
                sum(1 for x in conformidade if x["criterios"][k]["ok"]) / len(conformidade)
                if conformidade
                else None
            )
            for k in CRITERIOS
        }
        return {
            "hoje": c.bib.hoje().isoformat(),
            "criterios": CRITERIOS,
            "avisos": sorted(todos, key=lambda x: (ORDEM[x["gravidade"]], x["projeto_nome"])),
            "conformidade": conformidade,
            "resumo": resumo,
            "cadencia_dias": DIAS_CADENCIA,
        }
