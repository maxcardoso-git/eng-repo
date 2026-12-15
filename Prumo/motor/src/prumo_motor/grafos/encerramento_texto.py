"""Textos do Encerramento: o relatório final (`prumo-gates/templates/relatorio-final.md`, em
forma curta), a ata do G4 e as respostas do escritório. Todo número com a fonte (Art. 6)."""

from __future__ import annotations

from datetime import date
from typing import Any

from prumo_motor.dominio.numero import reais as _reais
from prumo_motor.grafos.comum import registrada_por

Estado = dict[str, Any]
SEQUENCIA = "prumo-gates → prumo-custos → prumo-curador"


def reais(v: float | None) -> str:
    return "—" if v is None else _reais(v)


def _dt(iso: str) -> str:
    return date.fromisoformat(iso).strftime("%d/%m/%Y")


def _pct(v: float | None) -> str:
    return "—" if v is None else f"{v:.0%}"


def _custo(e: Estado) -> list[str]:
    d = e["dados"]
    m, base, res = d.get("medicao"), d.get("base"), d.get("reserva") or {}
    if m is None:
        return ["Sem medição final registrada: custo real × linha de base não se compara (Art. 9)."]
    i = m["indicadores"]
    fonte_ont = f"linha de base v{base['versao']} ({base['fonte']})" if base else "status"
    return [
        "| Medida | Valor | Fonte |",
        "|---|---|---|",
        f"| Custo real (CR) | {reais(m['cr'])} | {m['fonte']} |",
        f"| Valor agregado (VA) | {reais(m['va'])} | {m['fonte']} |",
        f"| ONT | {reais(m['ont'])} | {fonte_ont} |",
        f"| CR / ONT | {_pct(m['cr'] / m['ont'])} | CR ÷ ONT |",
        f"| ENT ({i.get('ent_formula') or '—'}) | {reais(i.get('ent'))} | {m['fonte']} |",
        f"| VNT | {reais(i.get('vnt'))} | ONT − ENT |",
        f"| Contingência consumida | {reais(res.get('consumida'))} de "
        f"{reais(res.get('contingencia'))} | movimentos de reserva |",
    ]


def _escopo(e: Estado) -> list[str]:
    itens = (e["dados"].get("entregas") or {}).get("itens") or []
    if not itens:
        return ["Nenhuma entrega registrada como dado."]
    linhas = ["| Entrega | Situação | Aceite |", "|---|---|---|"]
    for x in itens:
        aceite = (
            f"{_dt(x['aceita_em'])} · {x['aceita_por']} ({x['termo']})" if x["aceita_em"] else "—"
        )
        linhas.append(f"| {x['codigo']} — {x['nome']} | {x['situacao']} | {aceite} |")
    return linhas


def _prazo(e: Estado) -> list[str]:
    marcos = e["dados"].get("marcos") or []
    if not marcos:
        return ["Nenhum marco registrado."]
    linhas = ["| Marco | Base | Realizado / previsto | Deslize |", "|---|---|---|---|"]
    for x in marcos:
        atual = x["concluido_em"] or x["previsto"]
        linhas.append(
            f"| {x['codigo']} — {x['nome']}{' (contratual)' if x['contratual'] else ''} | "
            f"{_dt(x['data_base'])} | {_dt(atual) if atual else '—'} | "
            f"{x['deslize_dias']:+d} dias |"
        )
    return linhas


def _residuais(e: Estado) -> list[str]:
    riscos = e["dados"].get("riscos_abertos") or []
    donos = {r["codigo"]: r["dono_operacional"] for r in e["entrada"].get("residuais") or []}
    if not riscos:
        return ["Nenhum risco aberto ao encerrar."]
    return [
        f"- {r['codigo']} — {r['descricao']} · dono na operação: "
        f"{donos.get(r['codigo']) or '**sem dono operacional**'}"
        for r in riscos
    ]


def _beneficio(e: Estado) -> list[str]:
    b = e["entrada"].get("beneficio") or {}
    linhas = [f"- **Business case:** {b.get('business_case') or 'não citado'}"]
    if b.get("resultado"):
        linhas.append(f"- **Resultado obtido:** {b['resultado']}")
    elif b.get("quem_mede"):
        linhas.append(
            f"- **Ainda não medível.** Mede: {b['quem_mede']}, até {_dt(b['quando'])}, pela "
            f"métrica: {b['metrica']}"
        )
    else:
        linhas.append(
            "- **Sem revisão de benefício** — o projeto não encerra sem comparar o resultado com "
            "o business case (G4)."
        )
    return linhas


def _checklist(e: Estado) -> list[str]:
    return [
        f"- [{'x' if c['ok'] else ' '}] {c['item']} — {c['nota']}"
        + (" **(bloqueia)**" if c["bloqueia"] else "")
        for c in e["avaliacao"]["checklist"]
    ]


def _saidas(e: Estado) -> list[str]:
    linhas = ["| Saída | O que acontece | Com a recomendação? |", "|---|---|---|"]
    for a in e["alternativas"]["alternativas"]:
        linhas.append(
            f"| **{a['letra']}** — {a['titulo']} | {a['efeito']} | "
            + ("sim |" if a["alinhada"] else "contrária: pede o risco aceito |")
        )
    return linhas


def relatorio(e: Estado) -> str:
    ent = e["entrada"]
    partes = [
        f"# Relatório final — {e['projeto_nome']}"
        + (" (encerramento de fase)" if ent["alcance"] == "fase" else ""),
        "",
        f"Rito: Encerramento ({SEQUENCIA}). Aberto por {e['aberto_por']} em {_dt(e['data'])}. "
        f"GP: {ent['gp']}. Data do encerramento: {_dt(ent['data'])}.",
        "",
        "## 1. Escopo entregue",
        "",
        *_escopo(e),
        "",
        "## 2. Prazo",
        "",
        *_prazo(e),
        "",
        "## 3. Custo real × linha de base",
        "",
        *_custo(e),
        "",
        f"Reserva não usada: {ent.get('reserva_nao_usada') or 'sem tratamento declarado'}.",
        "",
        "## 4. Riscos residuais",
        "",
        *_residuais(e),
        "",
        "## 5. Revisão de benefício",
        "",
        *_beneficio(e),
        "",
        "## 6. Lições aprendidas",
        "",
        *(
            [f"- {x['licao']} → **{x['acao']}** ({x['dono']})" for x in ent.get("licoes") or []]
            or ["Nenhuma lição registrada."]
        ),
        "",
        "## 7. Contratos, pleitos e acervo",
        "",
        f"- Contratos e pleitos: {ent.get('contratos') or 'estado não informado'}",
        f"- Destino do acervo: {ent.get('transferencia') or 'não informado'}",
        f"- Varredura final: {(e.get('varredura') or {}).get('conclusao') or 'não executada'}",
        "",
        "## 8. Checklist do G4",
        "",
        *_checklist(e),
        "",
        f"## Resultado: {e['avaliacao']['veredito'].upper()}",
        "",
        f"**Natureza:** {e['avaliacao']['natureza']}.",
        "",
        *_saidas(e),
    ]
    return "\n".join(partes) + "\n"


def ata(e: Estado) -> str:
    d = e["decisao"]
    alt = {a["letra"]: a for a in e["alternativas"]["alternativas"]}
    partes = [
        f"# Ata do G4 — {e['projeto_nome']}",
        "",
        f"- **Relatório final:** {e['publicados']['relatorio']} — {e['avaliacao']['veredito']}",
        f"- **Decisão:** {d['escolha']} — {alt[d['escolha']]['titulo']}",
        f"- **Quem decidiu:** {d['quem']} ({d['papel']}), em {_dt(e['data_decisao'])}",
    ]
    if (r := registrada_por(d)) is not None:
        partes.append(f"- **Registrada por:** {r}")
    if d.get("alcada"):
        partes.append(f"- **Alçada:** {d['alcada']}")
    if d.get("prazo"):
        partes.append(f"- **Plano:** até {_dt(d['prazo'])}")
    if e.get("contraria"):
        partes += ["", f"Decisão **contrária** à recomendação. Risco aceito: {d['risco_aceito']}."]
    if d.get("observacao"):
        partes += ["", f"Observação: {d['observacao']}"]
    return "\n".join(partes) + "\n"


def _rodape(e: Estado) -> str:
    return f"Biblioteca: ✓ cabeçalho ✓ catálogo ✓ histórico ✓ derivados   ·   {e['limiares']}"


def resposta(e: Estado) -> str:
    ent, av = e["entrada"], e["avaliacao"]
    bloqueios = [c for c in av["checklist"] if c["bloqueia"]]
    partes = [
        "## Entendi assim",
        "",
        f"- **Pedido:** encerrar {'a fase de' if ent['alcance'] == 'fase' else ''} "
        f"{e['projeto_nome']} no G4.",
        "- **Necessidade:** saber se o projeto pode fechar — e o que segue depois dele.",
        "",
        f"**Agente:** {SEQUENCIA} · **Rito:** Encerramento",
        f"**Artefato:** {e['publicados']['relatorio']}",
        f"**Suficiência:** {'🔴 bloqueio no checklist' if bloqueios else '🟢'}",
        "",
        "## Checklist do G4",
        "",
        *_checklist(e),
        "",
        f"**Resultado: {av['veredito']}.** {av['natureza'][0].upper()}{av['natureza'][1:]}.",
        "",
        "## Decisão que você precisa tomar",
        "",
        f"{ent['alcada']}: escolher a saída. Decisão contrária à recomendação é legítima e fica "
        "registrada com o risco aceito (Art. 2).",
        "",
        *_saidas(e),
        "",
        _rodape(e),
    ]
    return "\n".join(partes)


def resposta_decisao(e: Estado) -> str:
    d = e["decisao"]
    partes = [
        f"prumo-gates · Encerramento, G4 · entrada: {e['publicados']['relatorio']} · "
        "suficiência 🟢",
        "",
        f"Decisão registrada em **{e['ata']}**: {d['escolha']}, por {d['quem']} ({d['papel']})"
        + (f" — registrada por {r}." if (r := registrada_por(d)) else "."),
        "",
        "## Encaminhamentos",
        "",
    ]
    partes += [
        f"- Pendência {x['numero']}: {x['descricao']} — {x['dono']}, até {_dt(x['prazo'])}"
        for x in e.get("encaminhamentos") or []
    ] or ["- Nenhum."]
    partes += ["", _rodape(e)]
    return "\n".join(partes)
