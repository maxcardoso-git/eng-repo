"""Textos do rito Pedido fora da base: pedidos à IA, artefatos e respostas.

Tudo aqui é função pura do estado do rito (dicionários JSON). Os artefatos seguem os exemplos do
método (`comum/exemplos-preenchidos.md` §4 e `prumo-gates/templates/ata-e-registro-decisoes.md`);
as respostas seguem `comum/contrato-de-resposta.md` — abertura, corpo, fecho e rodapé.
"""

from __future__ import annotations

from typing import Any

from prumo_motor.dominio.numero import reais
from prumo_motor.dominio.riscos import IMPACTO_FRACAO_DE_T, PROBABILIDADE_POR_NOTA
from prumo_motor.grafos.comum import (
    celula,
    decimal,
    dor_e_para_quem,
    percentual,
    premissa,
    registrada_por,
    tabela_proveniencia,
)

Estado = dict[str, Any]

RITO = "Pedido fora da base"
SEQUENCIA = "prumo-custos → prumo-riscos → prumo-gates"


def _sequencia(e: Estado) -> str:
    return ("prumo-resolucao → " if e.get("enquadramento") else "") + SEQUENCIA


def _estimativa(e: Estado) -> str:
    est = e["estimativa"]
    return f"{reais(est['valor'])} (base: {est['base']}; por: {est['quem']})"


def _prazo(e: Estado) -> str:
    return f"antes da decisão de {e['contexto']['alcada']}"


# ---------------------------------------------------------------------------------------------
# Pedidos à IA


def pedido_leitura(e: Estado) -> str:
    return f"""\
Tarefa: triagem de um pedido que chegou ao escritório — a abertura do contrato de resposta
(`comum/contrato-de-resposta.md`). Rito previsto: {RITO}.

Projeto: {e["projeto_nome"]} · Solicitante: {e["solicitante"]} · Data: {e["data"]}

<pedido>
{e["pedido_texto"]}
</pedido>

Preencha:
- titulo_curto: 3 a 6 palavras que nomeiam o pedido.
- pedido, necessidade e dor separados, como no contrato. O que o texto não diz, diga que não diz.
- para_quem: pessoa, área ou papel que sente a dor.
- solucao_embutida: true se o pedido traz a solução pronta (uma tela, um relatório, um campo) em
  vez do problema (Art. 7); nesse caso, solucao_proposta é essa solução.
- bloqueantes: no máximo 5, só as perguntas cuja resposta errada tornaria o resultado errado ou
  perigoso, cada uma com a sua hipótese.
- premissas: o que você assume para seguir, sem número inventado. Sem marcador: o motor
  acrescenta [A VALIDAR — responsável — prazo].
- Valor e data que você escrever têm de estar no pedido ou no contexto: o motor confere, e
  número produzido (soma, saldo, percentual calculado) volta recusado.
"""


def pedido_enquadramento(e: Estado) -> str:
    lt = e["leitura"]
    return f"""\
Tarefa: passo 0 do rito {RITO}. O pedido veio com a solução embutida
("{lt["solucao_proposta"]}"). Enquadre o problema antes de qualquer estimativa
(prumo-resolucao, passo 1 — enquadrar e reenquadrar).

<pedido>
{e["pedido_texto"]}
</pedido>

Triagem: necessidade — {lt["necessidade"]}; dor — {lt["dor"]}; para quem — {lt["para_quem"]}.

Preencha questao_central, para_quem, evidencia (o que no material sustenta a dor; se não há dado,
diga), releituras (pelo menos uma alternativa à solução pedida, com o que ela muda na solução e no
custo), adotada e porque, descartada. Não estime custo: a estimativa é de quem executa.
"""


def _documento(ref: str, tipo: str, conteudo: str) -> str:
    return f'<documento ref="{ref}" tipo="{tipo}">\n{conteudo.strip()}\n</documento>'


def pedido_consulta(e: Estado, eap: str, registro: str) -> str:
    lt, ctx = e["leitura"], e["contexto"]
    return f"""\
Tarefa: primeiro passo do fluxo de decisão de custos. O pedido está na linha de base? Se não está,
corresponde a um risco já identificado, cuja materialização a contingência paga?

Pedido: {lt["pedido"]}
Necessidade: {lt["necessidade"]}
Estimativa de quem executa: {_estimativa(e)}

{_documento(ctx["eap"], "eap", eap)}

{_documento(ctx["registro_riscos"], "registro-riscos", registro)}

Regras:
- consta_na_linha_de_base = true só se um item da EAP cobre o que foi pedido. Copie em
  trecho_da_eap o trecho literal do documento e diga o item em item_da_eap.
- risco_correspondente: o ID de um risco do registro cujo evento é o que o pedido materializa;
  copie a linha em trecho_do_registro. Sem correspondência, deixe nulo.
- O motor confere cada trecho no documento. Trecho que não estiver lá é descartado, e o pedido é
  tratado como fora da base.
"""


def pedido_riscos(e: Estado, limite_t: dict[str, Any], registro: str) -> str:
    lt, ctx, cons = e["leitura"], e["contexto"], e["consulta_base"]
    t = limite_t["valor"]
    escala_p = " · ".join(f"{n} = {percentual(p)}" for n, p in PROBABILIDADE_POR_NOTA.items())
    escala_i = " · ".join(f"{n} ≈ {reais(f * t)}" for n, f in IMPACTO_FRACAO_DE_T.items())
    if cons["na_linha_de_base"]:
        caixa = "linha de base"
    elif cons["risco_correspondente"]:
        caixa = f"contingência (risco {cons['risco_correspondente']})"
    else:
        caixa = "mudança de linha de base"
    return f"""\
Tarefa: passo 2 do rito {RITO}. Mapeie os riscos que este incremento cria, se for feito — não os
do projeto inteiro.

Pedido: {lt["pedido"]}
Caixa pela consulta à base: {caixa}
Estimativa de quem executa: {_estimativa(e)}

Limite de custo T = {reais(t)} [{limite_t["formula"]}] — {"; ".join(limite_t["notas"])}.
Escala de probabilidade (mapeamento-de-riscos §5.1): {escala_p}.
Escala de impacto de custo (§5.2), instanciada para T: {escala_i}.

{_documento(ctx["registro_riscos"], "registro-riscos", registro)}

Regras:
- Um risco por causa: causa → evento → efeito. Causa operacional, nunca pessoa (Art. 10).
- Não repita risco que já está no registro; risco existente agravado pelo pedido vai em observacao.
- Dê as notas e a justificativa de cada uma. O motor converte nota em P e I pelas tabelas e
  calcula o EMV.
- Se o incremento não cria risco novo, devolva a lista vazia e explique em observacao.
"""


def pedido_alternativas(e: Estado, minimo: int) -> str:
    lt, ctx, c = e["leitura"], e["contexto"], e["classificacao"]
    enq = e.get("enquadramento")
    bloco_enq = (
        f"Enquadramento adotado (prumo-resolucao): {enq['adotada']} — porque {enq['porque']}. "
        f"Descartado: {enq['descartada']}.\n"
        if enq
        else ""
    )
    riscos = "\n".join(
        f"- {r['id']}: {r['evento']} (P {percentual(r['p'])}, I {reais(r['impacto'])}, "
        f"EMV {reais(r['emv'])})"
        for r in e["riscos_novos"]
    )
    return f"""\
Tarefa: passo 3 do rito {RITO} — recomendação e alternativas para quem decide:
{ctx["alcada"]}.

Pedido: {lt["pedido"]}
Necessidade: {lt["necessidade"]}
Dor: {lt["dor"]} (para quem: {lt["para_quem"]})
{bloco_enq}
Classificação calculada pelo motor — não recalcule nem conteste estes números:
- Caixa: {c["caixa"]}
- Farol: {c["farol"]}
- Recomendação do fluxo de custos: {c["recomendacao"]}
- Custo total do pedido: {reais(c["custo_total"]["valor"])} [{c["custo_total"]["formula"]}]
- Motivos: {"; ".join(c["motivos"])}
- IDC {decimal(c["idc"])} [VA / CR], VA acumulado {percentual(c["va_acumulado"])} —
  {c["maturidade"]}
Riscos novos:
{riscos or "- nenhum"}

Regras:
- Todo "não" vem com alternativas: trocar por escopo equivalente, adiar, aditivo, workaround — as
  que servirem à necessidade, não só ao pedido literal. Pelo menos {minimo}.
- Letras A, B, C…; recomendada é uma delas; continuidade (opcional) é outra.
- Efeito no custo e no prazo só com número que esteja acima; sem número, escreva
  "a estimar por <quem>".
- Você recomenda; quem decide é {ctx["alcada"]} (Art. 2).
"""


# ---------------------------------------------------------------------------------------------
# Artefatos


def _linhas_fluxo(e: Estado) -> list[str]:
    ctx, cons, c = e["contexto"], e["consulta_base"], e["classificacao"]
    if cons["na_linha_de_base"]:
        na_base = f"**Sim.** {cons['item_da_eap'] or ''} — “{cons['trecho_da_eap']}”"
    else:
        na_base = f"**Não.** {cons['justificativa']}"
    if cons["risco_correspondente"]:
        risco = f"**Sim:** {cons['risco_correspondente']} — “{cons['trecho_do_registro']}”"
    else:
        risco = "**Não** — não existe risco identificado correspondente."
    cabe = "**Sim.**" if c["cabe_no_vp"] else "**Não.**"
    sustentado = (
        f"abaixo do limiar de bloqueio por {c['periodos_sustentado']} períodos (sustentado)"
        if c["idc_sustentado"]
        else "não sustentado abaixo do limiar de bloqueio"
    )
    riscos = "; ".join(
        f"{r['id']} ({celula(r['evento'])}), P={r['nota_p']} → {percentual(r['p'])}, "
        f"I={r['nota_i']} → {reais(r['impacto'])}, EMV {reais(r['emv'])}"
        for r in e["riscos_novos"]
    )
    fonte_riscos = e.get("publicados", {}).get("riscos", "—")
    return [
        "| Passo do fluxo de decisão | Resposta | Fonte |",
        "|---|---|---|",
        f"| Está na EAP / backlog da linha de base? | {celula(na_base)} | {ctx['eap']} |",
        f"| Corresponde a risco identificado? | {celula(risco)} | {ctx['registro_riscos']} |",
        f"| Classificação | **{c['caixa'].capitalize()}** | regra das três caixas (Art. 5) |",
        f"| Cabe no VP do período? | {cabe} VP restante {reais(ctx['vp_restante_periodo'])}; "
        f"comprometido {reais(ctx['comprometido_periodo'])}; folga {reais(c['folga'])} "
        f"| {ctx['fonte_medicao']} |",
        f"| IDC maduro e com tendência ≥ 1? | IDC {decimal(c['idc'])} [VA / CR], "
        f"VA acumulado {percentual(c['va_acumulado'])} ({c['maturidade']}); {sustentado} "
        f"| {ctx['fonte_medicao']} |",
        f"| Riscos novos mapeados? | {riscos or 'Nenhum risco novo'} | {fonte_riscos} |",
    ]


def _tabela_alternativas(e: Estado) -> list[str]:
    alt = e["alternativas"]
    linhas = [
        "| # | Alternativa | Efeito no custo | Efeito no prazo | Observação |",
        "|---|---|---|---|---|",
    ]
    for a in alt["alternativas"]:
        linhas.append(
            f"| {a['letra']} | {celula(a['titulo'])} | {celula(a['efeito_custo'])} | "
            f"{celula(a['efeito_prazo'])} | {celula(a['observacao'])} |"
        )
    return linhas


def _recomendacao(e: Estado) -> str:
    alt = e["alternativas"]
    por_letra = {a["letra"]: a["titulo"] for a in alt["alternativas"]}
    rec = alt["recomendada"]
    texto = f"**{rec} · {por_letra[rec]}**"
    if alt.get("continuidade"):
        cont = alt["continuidade"]
        texto += f", com **{cont} · {por_letra[cont]}** como plano de continuidade"
    return f"{texto}. Por quê: {alt['justificativa']}"


def _achados(e: Estado) -> list[str]:
    return [
        f"- {a['descricao']} → **{a['encaminhamento']}** [A VALIDAR — {a['dono']} — {a['prazo']}]"
        for a in e.get("achados", [])
    ]


def artefato_analise(e: Estado) -> str:
    lt, c = e["leitura"], e["classificacao"]
    ct = c["custo_total"]
    notas_ct = "; ".join(ct["notas"])
    partes = [
        f"# Análise do pedido fora da base — {lt['titulo_curto']}",
        "",
        "| Campo | Valor |",
        "|---|---|",
        f"| Pedido | {celula(lt['pedido'])} |",
        f"| Solicitante | {celula(e['solicitante'])} |",
        f"| Data do pedido | {e['data']} |",
        f"| Estimativa de quem executa | {celula(_estimativa(e))} |",
        f"| Rito | {RITO} ({_sequencia(e)}) |",
        "",
        "## 1. Fluxo de decisão de custos",
        "",
        *_linhas_fluxo(e),
        "",
        f"**Classificação: {c['farol']}** — {c['recomendacao']}.",
        "",
        f"**Custo total do pedido:** {reais(ct['valor'])} [{ct['formula']}] — {notas_ct}.",
        "",
        "Motivos:",
        "",
        *[f"- {m}" for m in c["motivos"]],
        "",
        "## 2. Alternativas",
        "",
        *_tabela_alternativas(e),
        "",
        f"**Recomendação do escritório:** {_recomendacao(e)}",
        "",
        f"Quem decide (Art. 2): {e['contexto']['alcada']}.",
        "",
        "## 3. Achados",
        "",
        *(_achados(e) or ["Nenhum."]),
        "",
        "## 4. Limiares",
        "",
        f"{c['limiares']}. T = {reais(c['limite_t']['valor'])} "
        f"[{c['limite_t']['formula']}] — {'; '.join(c['limite_t']['notas'])}.",
        "",
        "## 5. Proveniência",
        "",
        "Saídas de IA são entrada externa (Art. 1): os números acima são do motor; o texto das "
        "alternativas, da leitura e dos riscos foi proposto pelos nós abaixo e conferido por "
        "regra.",
        "",
        tabela_proveniencia(e.get("chamadas", [])),
    ]
    return "\n".join(partes)


def artefato_riscos(e: Estado) -> str:
    c = e["classificacao"]
    linhas = [
        f"# Riscos criados pelo pedido — {e['leitura']['titulo_curto']}",
        "",
        "IDs provisórios: o dono do registro de riscos atribui o ID definitivo, o dono e a "
        "resposta ao incorporar.",
        "",
        "| ID | Causa | Evento | Efeito | P | I | EMV | Resposta sugerida | Dono |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in e["riscos_novos"]:
        linhas.append(
            f"| {r['id']} | {celula(r['causa'])} | {celula(r['evento'])} | {celula(r['efeito'])} "
            f"| {r['nota_p']} → {percentual(r['p'])} [{r['formula_p']}] "
            f"| {r['nota_i']} → {reais(r['impacto'])} [{r['formula_i']}] "
            f"| {reais(r['emv'])} [P × I] | {celula(r['resposta_sugerida'])} | {r['dono']} |"
        )
    linhas += [
        "",
        f"Σ EMV = {reais(c['exposicao'])}. T = {reais(c['limite_t']['valor'])} "
        f"[{c['limite_t']['formula']}].",
        "",
        "## Justificativa das notas",
        "",
        *[
            f"- {r['id']}: P — {r['justificativa_p']}; I — {r['justificativa_i']}"
            for r in e["riscos_novos"]
        ],
        "",
        "## Proveniência",
        "",
        tabela_proveniencia([x for x in e.get("chamadas", []) if x["no"] == "mapear_riscos"]),
    ]
    return "\n".join(linhas)


def artefato_enquadramento(e: Estado) -> str:
    q = e["enquadramento"]
    releituras = [f"- {r['leitura']} — muda: {r['o_que_muda']}" for r in q["releituras"]]
    return "\n".join(
        [
            f"# Enquadramento do pedido — {e['leitura']['titulo_curto']}",
            "",
            f"**Solução embutida no pedido (hipótese, não escopo — Art. 7):** "
            f"{e['leitura']['solucao_proposta']}",
            "",
            f"**Questão central:** {q['questao_central']}",
            "",
            f"**Para quem é problema:** {q['para_quem']}",
            "",
            f"**Evidência:** {q['evidencia']}",
            "",
            "## Releituras",
            "",
            *releituras,
            "",
            f"**Adotada:** {q['adotada']} — {q['porque']}",
            "",
            f"**Descartada (registrada — ela volta):** {q['descartada']}",
            "",
            "## Proveniência",
            "",
            tabela_proveniencia([x for x in e.get("chamadas", []) if x["no"] == "enquadrar"]),
        ]
    )


def artefato_ata(e: Estado) -> str:
    d, alt, ctx = e["decisao"], e["alternativas"], e["contexto"]
    por_letra = {a["letra"]: a for a in alt["alternativas"]}
    escolhida = por_letra[d["escolha"]]
    analise = e["publicados"]["analise"]
    impacto = f"custo: {escolhida['efeito_custo']}; prazo: {escolhida['efeito_prazo']}"
    partes = [
        f"# Ata de decisão — pedido fora da base: {e['leitura']['titulo_curto']}",
        "",
        "| Campo | Valor |",
        "|---|---|",
        f"| Reunião / comitê | Portão do rito {RITO} |",
        f"| Data | {e['data_decisao']} |",
        f"| Classificação | {ctx['classificacao']} |",
        "",
        "## 1. Participantes",
        "",
        "| Nome | Papel | Presente |",
        "|---|---|---|",
        f"| {celula(d['quem'])} | {celula(d['papel'])} | Sim |",
        "",
        "## 2. Pauta",
        "",
        "| # | Tema | Fonte apresentada |",
        "|---|---|---|",
        f"| 1 | {celula(e['leitura']['pedido'])} | {analise} |",
        "",
        "## 3. Decisões",
        "",
        "| ID | Decisão | Quem decidiu | Alçada da decisão | Impacto |",
        "|---|---|---|---|---|",
        f"| DEC-01 | {d['escolha']} — {celula(escolhida['titulo'])} | "
        f"{celula(d['quem'])} ({celula(d['papel'])}) | {celula(ctx['alcada'])} | "
        f"{celula(impacto)} |",
        "",
        *([f"Registrada por: {r}.", ""] if (r := registrada_por(d)) else []),
        *([f"Alçada verificada: {a}.", ""] if (a := d.get("alcada")) else []),
        f"Recomendação do escritório: {_recomendacao(e)}",
        "",
    ]
    if e["contraria"]:
        partes += [
            "**Decisão contrária à recomendação** — legítima (Art. 2). Registrado, o assunto se "
            "encerra.",
            "",
            f"**Risco aceito e reserva afetada:** {d['risco_aceito']}",
            "",
        ]
    if d.get("observacao"):
        partes += [f"**Observação de quem decidiu:** {d['observacao']}", ""]
    partes += [
        "Decisão que mexe em linha de base também entra no log de mudanças: a ata registra, o log "
        "controla.",
    ]
    return "\n".join(partes)


# ---------------------------------------------------------------------------------------------
# Respostas (contrato de resposta)


def _rodape(e: Estado, publicou: bool) -> str:
    lim = e["limiares"]
    if publicou:
        return f"Biblioteca: ✓ cabeçalho ✓ catálogo ✓ histórico ✓ derivados   ·   {lim}"
    return (
        "Biblioteca: ✗ cabeçalho ✗ catálogo ✗ histórico ✗ derivados — nada publicado: a análise "
        f"sai com a estimativa   ·   {lim}"
    )


def _abertura(e: Estado, artefato: str, suficiencia: str, extra: list[str]) -> list[str]:
    lt = e["leitura"]
    return [
        "## Entendi assim",
        "",
        f"- **Pedido:** {lt['pedido']}",
        f"- **Necessidade:** {lt['necessidade']}",
        f"- **Dor:** {dor_e_para_quem(lt)}",
        "",
        f"**Agente:** {_sequencia(e)} · **Rito:** {RITO}",
        f"**Artefato previsto:** {artefato}",
        f"**Suficiência:** {suficiencia}",
        *extra,
        *[
            f"**Bloqueante:** {b['pergunta']} — *hipótese: {b['hipotese']}*"
            for b in lt["bloqueantes"]
        ],
        *[
            f"**Assumindo:** {premissa(p)} [A VALIDAR — {e['solicitante']} — {_prazo(e)}]"
            for p in lt["premissas"]
        ],
    ]


def lacuna_estimativa(e: Estado) -> str:
    return (
        f"[A VALIDAR — {e['contexto']['gp']} — {_prazo(e)}] Estimativa do incremento por quem "
        "executa: valor em R$, base (análoga, paramétrica, três pontos, bottom-up) e quem estimou"
    )


def moldura_sem_estimativa(e: Estado) -> str:
    """🔴 não é parar: a moldura sai, com a lacuna nomeada (contrato de resposta)."""
    problemas = e.get("problemas_estimativa") or []
    partes = [
        *_abertura(
            e,
            "análise do pedido em 04-custos (publicada quando a estimativa chegar)",
            "🔴 insuficiente — falta a estimativa do incremento (mínimo de prumo-custos)",
            [],
        ),
        "",
        "## Análise",
        "",
        "O fluxo de decisão de custos precisa de número: sem a estimativa de quem executa não há "
        "como dizer se cabe no VP do período nem qual é o custo total do pedido. O escritório não "
        "estima no lugar da equipe (Art. 9).",
        "",
        f"- {lacuna_estimativa(e)}",
        *[f"- Resposta anterior recusada: {p}" for p in problemas],
        "",
        "## Próximo passo",
        "",
        f"{e['contexto']['gp']} traz a estimativa da equipe que executa; o rito segue dali, no "
        "mesmo dia.",
        "",
        _rodape(e, publicou=False),
    ]
    return "\n".join(partes)


def suficiencia(e: Estado) -> str:
    lt = e["leitura"]
    if lt["premissas"] or lt["bloqueantes"] or e.get("achados"):
        return "🟡 com premissas"
    return "🟢"


def resposta_analise(e: Estado) -> str:
    c, pub = e["classificacao"], e["publicados"]
    previstos = ", ".join(pub[k] for k in ("enquadramento", "riscos", "analise") if k in pub)
    partes = [
        *_abertura(e, previstos, suficiencia(e), []),
        "",
        "## Análise",
        "",
        *_linhas_fluxo(e),
        "",
        f"**Classificação: {c['farol']}** — {c['recomendacao']}. Custo total do pedido = "
        f"{reais(c['custo_total']['valor'])} [{c['custo_total']['formula']}].",
        "",
        "### Alternativas",
        "",
        *_tabela_alternativas(e),
        "",
        f"**Recomendação:** {_recomendacao(e)}",
    ]
    if e.get("achados"):
        partes += ["", "### Achados", "", *_achados(e)]
    letras = ", ".join(a["letra"] for a in e["alternativas"]["alternativas"])
    partes += [
        "",
        "## Decisão que você precisa tomar",
        "",
        f"{e['contexto']['alcada']}: escolher entre {letras}. A recomendação é "
        f"{e['alternativas']['recomendada']}; decisão contrária é legítima e fica registrada como "
        "questão + risco aceito (Art. 2).",
        "",
        _rodape(e, publicou=True),
    ]
    return "\n".join(partes)


def resposta_decisao(e: Estado) -> str:
    d = e["decisao"]
    partes = [
        f"prumo-gates · rito {RITO}, portão · entrada: {e['publicados']['analise']} · "
        f"suficiência 🟢",
        "",
        f"Decisão registrada em **{e['ata']}**: {d['escolha']}, por {d['quem']} ({d['papel']})"
        + (f" — registrada por {r}." if (r := registrada_por(d)) else "."),
    ]
    if e["contraria"]:
        partes += [
            "",
            f"Contrária à recomendação ({e['alternativas']['recomendada']}). Risco aceito: "
            f"{d['risco_aceito']}. Registrado, o assunto se encerra.",
        ]
    pendentes = [a for a in e.get("achados", []) if a["origem"] == "registrar_decisao"]
    partes += ["", "## Próximo passo", ""]
    partes += [f"- {a['encaminhamento']} — {a['dono']}, {a['prazo']}" for a in pendentes] or [
        "- Executar a alternativa escolhida; o próximo ciclo de controle acompanha."
    ]
    partes += ["", _rodape(e, publicou=True)]
    return "\n".join(partes)
