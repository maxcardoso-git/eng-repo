"""Textos do Ciclo de controle: o parecer do G3, a ata e as respostas do escritório.

O parecer tem **o mesmo formato a cada ciclo** (`prumo-controle`, Frente 1: status que muda de
forma esconde tendência) e segue a ordem do relato: custo → risco → prazo → escopo. Todo número
sai com a fórmula e a fonte (Art. 6); o veredito diz se é decisão ou recomendação (Art. 2).
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any

from prumo_motor.dominio.gates import Dimensao, ResultadoGate
from prumo_motor.dominio.numero import reais as _reais
from prumo_motor.grafos.comum import registrada_por

if TYPE_CHECKING:
    from prumo_motor.grafos.ciclo_de_controle import EntradaControle

Estado = dict[str, Any]
SEQUENCIA = "prumo-controle → prumo-custos → prumo-riscos → prumo-curador → prumo-gates"
FAROL = {"verde": "🟢", "amarelo": "🟡", "vermelho": "🔴"}
ORDEM_DO_RELATO = [
    Dimensao.CUSTO.value,
    Dimensao.RISCO.value,
    Dimensao.PRAZO.value,
    Dimensao.ESCOPO.value,
    Dimensao.QUALIDADE.value,
    Dimensao.MUDANCAS.value,
    Dimensao.ASSEGURACAO.value,
]


def reais(v: float | None) -> str:
    return "—" if v is None else _reais(v)


def _dt(iso: str) -> str:
    return date.fromisoformat(iso).strftime("%d/%m/%Y")


def _indice(v: float | None) -> str:
    return "—" if v is None else f"{v:.3f}".replace(".", ",")


def _pct(v: float | None) -> str:
    return "—" if v is None else f"{v:.0%}"


# --- checklist ----------------------------------------------------------------------------------


def checklist(
    ent: EntradaControle, dados: dict[str, Any], varredura: dict[str, Any], r: ResultadoGate
) -> list[dict[str, Any]]:
    """O checklist do G3 (gates-de-validacao.md), item a item, com o que o motor conferiu."""
    m = dados.get("medicao")
    serie = dados.get("serie") or []
    lacunas = [a.dimensao.value for a in r.avaliacoes if "lacuna" in a.evidencia]
    ent_maior = bool(m and (m["indicadores"].get("ent") or 0) > m["ont"])
    itens = [
        (
            "Status no formato combinado (escopo, prazo, custo, qualidade, riscos)",
            m is not None and not lacunas,
            "sem medição" if m is None else (f"lacuna: {', '.join(lacunas)}" if lacunas else "ok"),
        ),
        (
            "IDC e IDP com tendência de pelo menos 3 períodos",
            len(serie) >= 3,
            f"{len(serie)} período(s) medido(s)",
        ),
        (
            "Maturidade do dado declarada (VA < 15% ⇒ IDC indicativo)",
            m is not None,
            (m["indicadores"].get("maturidade") or "—") if m else "sem medição",
        ),
        (
            "Perto do encerramento, prazo por marcos — o IDP degenera para 1,0",
            not ent.trecho_final
            or bool(dados.get("marcos"))
            or bool(m and m["indicadores"].get("idp_t") is not None),
            (
                f"trecho final: {len(dados.get('marcos') or [])} marco(s)"
                + ("; IDP(t) por Earned Schedule" if m and m["indicadores"].get("idp_t") else "")
            )
            if ent.trecho_final
            else "fora do trecho final",
        ),
        (
            "ENT × ONT com a fórmula declarada; se ENT > ONT, há plano",
            m is not None,
            (
                f"{m['indicadores'].get('ent_formula')} — "
                + ("ENT acima do ONT: a decisão escolhe o plano" if ent_maior else "ENT ≤ ONT")
            )
            if m
            else "sem medição",
        ),
        (
            "Log de mudanças atualizado; mudança em execução sem aprovação = achado",
            not dados.get("ont_divergentes"),
            f"{len(dados.get('mudancas') or [])} pedido(s) em aberto; "
            f"{dados.get('ont_divergentes') or 0} ONT divergente(s)",
        ),
        (
            "Riscos reavaliados na cadência; materializados viraram questões",
            bool(ent.riscos),
            f"{len(ent.riscos)} risco(s) reavaliado(s), "
            f"{sum(1 for x in ent.riscos if x.materializado)} materializado(s)",
        ),
        (
            "Uso de reserva comparado ao avanço",
            ent.consumo_contingencia is not None
            and bool((dados.get("base") or {}).get("contingencia")),
            "consumo e saldo com fonte"
            if ent.consumo_contingencia is not None
            else "consumo não informado",
        ),
        (
            "Varredura de saúde da biblioteca executada",
            bool(varredura),
            varredura.get("conclusao") or "não executada",
        ),
    ]
    return [{"item": i, "ok": ok, "nota": nota} for i, ok, nota in itens]


# --- parecer ------------------------------------------------------------------------------------


def _dados_do_periodo(e: Estado) -> list[str]:
    d = e["dados"]
    m, base = d.get("medicao"), d.get("base")
    if m is None:
        return [
            f"**Sem medição registrada para {_dt(e['entrada']['data_corte'])}.** O status do "
            'período é "sem medição" — e essa é a principal informação do período (Art. 9).'
        ]
    fonte_ont = (
        f"linha de base v{base['versao']} ({base['fonte']})"
        if base
        else "status (sem linha de base)"
    )
    linhas = [
        "| Medida | Valor | Fonte |",
        "|---|---|---|",
        f"| VP acumulado | {reais(m['vp'])} | {m['fonte']} |",
        f"| VA acumulado | {reais(m['va'])} | {m['fonte']} |",
        f"| CR acumulado | {reais(m['cr'])} | {m['fonte']} |",
        f"| ONT | {reais(m['ont'])} | {fonte_ont} |",
    ]
    ent = e["entrada"]
    if ent.get("consumo_contingencia") is not None:
        linhas.append(
            f"| Contingência consumida | {reais(ent['consumo_contingencia'])} | "
            f"{ent.get('fonte_contingencia')} |"
        )
    return linhas


def _indicadores(e: Estado) -> list[str]:
    d = e["dados"]
    m = d.get("medicao")
    if m is None:
        return ["Sem medição, sem índice: nada a calcular neste período."]
    i = m["indicadores"]
    serie = d.get("serie") or []
    tendencia = " · ".join(f"{_indice(x.get('idc'))}" for x in serie[-3:]) or "—"
    linhas = [
        "| Métrica | Cálculo | Valor | Leitura |",
        "|---|---|---|---|",
        f"| VA acumulado | VA / ONT | {_pct(i.get('pct_va'))} | IDC {i.get('maturidade')} |",
        f"| IDC | VA / CR | {_indice(i.get('idc'))} | últimos períodos: {tendencia} |",
        f"| IDP | VA / VP | {_indice(i.get('idp'))} | "
        + ("trecho final: converge a 1,0 |" if e["entrada"].get("trecho_final") else "|"),
        *(
            [
                f"| IDP(t) — Earned Schedule | ES / AT | {_indice(i['idp_t'])} | "
                f"ES {i['es_dias']:.0f} de {i['at_dias']:.0f} dias; VPr(t) "
                f"{i['vpr_t_dias']:+.0f} dias |"
            ]
            if i.get("idp_t") is not None
            else []
        ),
        f"| ENT | {i.get('ent_formula') or '—'} | {reais(i.get('ent'))} | "
        f"{m.get('justificativa_ent') or ''} |",
        f"| VNT | ONT − ENT | {reais(i.get('vnt'))} | "
        + (
            f"{abs(i['vnt']) / m['ont']:.0%} do ONT |"
            if i.get("vnt") is not None and i["vnt"] < 0
            else "|"
        ),
        f"| IDPT (ONT) | (ONT − VA) / (ONT − CR) | {_indice(i.get('idpt'))} | "
        + ("acima de 1,10: voltar ao orçado é improvável |" if (i.get("idpt") or 0) > 1.1 else "|"),
    ]
    return linhas


def _marcos(e: Estado) -> list[str]:
    marcos = e["dados"].get("marcos") or []
    if not marcos:
        return ["Nenhum marco registrado: o prazo se lê só pelos índices."]
    linhas = ["| Marco | Base | Previsto / realizado | Deslize | Farol |", "|---|---|---|---|---|"]
    for x in marcos:
        atual = (
            f"realizado {_dt(x['concluido_em'])}"
            if x["concluido_em"]
            else (f"previsto {_dt(x['previsto'])}" if x["previsto"] else "sem posição")
        )
        nome = f"{x['codigo']} — {x['nome']}" + (" (contratual)" if x["contratual"] else "")
        linhas.append(
            f"| {nome} | {_dt(x['data_base'])} | {atual} | {x['deslize_dias']:+d} dias"
            + (" · vencido" if x["vencido"] else "")
            + f" | {FAROL[x['farol']]} |"
        )
    return linhas


def _dimensoes(e: Estado) -> list[str]:
    dims = sorted(
        e["avaliacao"]["dimensoes"],
        key=lambda d: (
            ORDEM_DO_RELATO.index(d["dimensao"]) if d["dimensao"] in ORDEM_DO_RELATO else 99
        ),
    )
    linhas = ["| Dimensão | Farol | Evidência |", "|---|---|---|"]
    for d in dims:
        bloqueia = (
            " (bloqueio)" if d["dimensao"] in (Dimensao.CUSTO.value, Dimensao.RISCO.value) else ""
        )
        linhas.append(f"| {d['dimensao']}{bloqueia} | {FAROL[d['farol']]} | {d['evidencia']} |")
    return linhas


def _checklist(e: Estado) -> list[str]:
    return [
        f"- [{'x' if c['ok'] else ' '}] {c['item']} — {c['nota']}"
        for c in e["avaliacao"]["checklist"]
    ]


def _saidas(e: Estado) -> list[str]:
    alt = e["alternativas"]
    linhas = ["| Saída | O que acontece | Com a recomendação? |", "|---|---|---|"]
    for a in alt["alternativas"]:
        linhas.append(
            f"| **{a['letra']}** — {a['titulo']} | {a['efeito']} | "
            + ("sim |" if a["alinhada"] else "contrária: pede o risco aceito |")
        )
    return linhas


def _achados(e: Estado) -> list[str]:
    return [
        f"- {a['descricao']} → {a['encaminhamento']} — **{a['dono']}**, {a['prazo']}"
        for a in e.get("achados") or []
    ]


def parecer(e: Estado) -> str:
    ent = e["entrada"]
    av = e["avaliacao"]
    corte = _dt(ent["data_corte"])
    v = av["veredito"]
    partes = [
        f"# Parecer do G3 — {e['projeto_nome']} — período {corte}",
        "",
        f"Rito: Ciclo de controle ({SEQUENCIA}). Aberto por {e['aberto_por']} em "
        f"{_dt(e['data'])}. GP: {ent['gp']}.",
        "",
        "## 1. Dados do período",
        "",
        *_dados_do_periodo(e),
        "",
        "## 2. Indicadores (valor agregado)",
        "",
        *_indicadores(e),
        "",
        "### Marcos do cronograma",
        "",
        *_marcos(e),
        "",
        "## 3. Veredito por dimensão",
        "",
        "Ordem do relato: custo → risco → prazo → escopo. Custo e risco 🔴 bloqueiam a "
        "recomendação (Art. 5).",
        "",
        *_dimensoes(e),
        "",
        "## 4. Checklist do G3",
        "",
        *_checklist(e),
        "",
        f"## 5. Resultado: {v.upper()}",
        "",
        f"**Natureza:** {av['natureza']}.",
        f"**Limiares:** {av['declaracao_limiares']}.",
    ]
    if av["pendencias"]:
        partes += ["", *[f"- {p}" for p in av["pendencias"]]]
    partes += ["", "### Saídas para decidir", "", *_saidas(e)]
    if e.get("achados"):
        partes += ["", "## 6. Achados", "", *_achados(e)]
    varredura = e.get("varredura") or {}
    if varredura:
        partes += ["", f"Varredura do acervo (G3): **{varredura['conclusao']}**."]
        for item in varredura.get("itens") or []:
            partes.append(f"- {item['verificacao']}: {', '.join(item['itens'])}")
    return "\n".join(partes) + "\n"


# --- ata ----------------------------------------------------------------------------------------


def ata(e: Estado) -> str:
    d = e["decisao"]
    ent = e["entrada"]
    alt = {a["letra"]: a for a in e["alternativas"]["alternativas"]}
    escolhida = alt[d["escolha"]]
    partes = [
        f"# Ata do G3 — {e['projeto_nome']} — período {_dt(ent['data_corte'])}",
        "",
        f"- **Parecer:** {e['publicados']['parecer']} — {e['avaliacao']['veredito']}",
        f"- **Decisão:** {d['escolha']} — {escolhida['titulo']} ({escolhida['efeito']})",
        f"- **Quem decidiu:** {d['quem']} ({d['papel']}), em {_dt(e['data_decisao'])}",
    ]
    if (r := registrada_por(d)) is not None:
        partes.append(f"- **Registrada por:** {r}")
    if d.get("alcada"):
        partes.append(f"- **Alçada:** {d['alcada']}")
    if d.get("prazo"):
        partes.append(
            f"- **Plano:** até {_dt(d['prazo'])}, conduzido por {d.get('dono') or ent['gp']}"
        )
    if e.get("contraria"):
        partes += [
            "",
            f"Decisão **contrária** à recomendação. Risco aceito: {d['risco_aceito']}. "
            "Registrado, o assunto se encerra — sem repetir o argumento no comitê seguinte.",
        ]
    if d.get("observacao"):
        partes += ["", f"Observação: {d['observacao']}"]
    return "\n".join(partes) + "\n"


# --- respostas ----------------------------------------------------------------------------------


def _rodape(e: Estado) -> str:
    return f"Biblioteca: ✓ cabeçalho ✓ catálogo ✓ histórico ✓ derivados   ·   {e['limiares']}"


def suficiencia(e: Estado) -> str:
    d = e["dados"]
    if d.get("medicao") is None:
        return "🔴 sem medição no período"
    if not e["entrada"].get("riscos") or d.get("base") is None:
        return "🟡 dado parcial (ver achados)"
    return "🟢"


def resposta(e: Estado) -> str:
    ent, av = e["entrada"], e["avaliacao"]
    corte = _dt(ent["data_corte"])
    alt = e["alternativas"]
    alinhadas = ", ".join(alt["alinhadas"])
    partes = [
        "## Entendi assim",
        "",
        f"- **Pedido:** fechar o período de {corte} de {e['projeto_nome']} no G3.",
        "- **Necessidade:** saber se o projeto segue como está, com ressalvas ou se segura.",
        "",
        f"**Agente:** {SEQUENCIA} · **Rito:** Ciclo de controle",
        f"**Artefato:** {e['publicados']['parecer']}",
        f"**Suficiência:** {suficiencia(e)}",
        "",
        "## Leitura do período",
        "",
        *_dimensoes(e),
        "",
        f"**Resultado: {av['veredito']}.** {av['natureza'][0].upper()}{av['natureza'][1:]}.",
    ]
    if e.get("achados"):
        partes += ["", "### Achados", "", *_achados(e)]
    partes += [
        "",
        "## Decisão que você precisa tomar",
        "",
        f"{ent['alcada']}: escolher a saída. Seguem a recomendação: {alinhadas}. Decisão "
        "contrária é legítima e fica registrada como questão + risco aceito (Art. 2).",
        "",
        *_saidas(e),
        "",
        _rodape(e),
    ]
    return "\n".join(partes)


def resposta_decisao(e: Estado) -> str:
    d = e["decisao"]
    partes = [
        f"prumo-gates · Ciclo de controle, G3 · entrada: {e['publicados']['parecer']} · "
        "suficiência 🟢",
        "",
        f"Decisão registrada em **{e['ata']}**: {d['escolha']}, por {d['quem']} ({d['papel']})"
        + (f" — registrada por {r}." if (r := registrada_por(d)) else "."),
    ]
    if e.get("contraria"):
        partes += [
            "",
            f"Contrária à recomendação. Risco aceito: {d['risco_aceito']}. Registrado, o assunto "
            "se encerra.",
        ]
    partes += ["", "## Encaminhamentos", ""]
    partes += [
        f"- Pendência {x['numero']}: {x['descricao']} — {x['dono']}, até {_dt(x['prazo'])}"
        for x in e.get("encaminhamentos") or []
    ] or ["- Nenhum: o próximo ciclo de controle acompanha."]
    partes += ["", _rodape(e)]
    return "\n".join(partes)
