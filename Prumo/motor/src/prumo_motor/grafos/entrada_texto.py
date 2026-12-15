"""Textos dos ritos de entrada (Abertura e Assunção): pedidos à IA, artefatos e respostas.

Funções puras do estado (dicionários JSON). Os artefatos seguem os templates do método:
`prumo-orquestrador/templates/constituicao-projeto.template.md` e `contexto-projeto.template.md`,
`prumo-iniciacao/templates/termo-abertura-projeto.md`, `termo-assuncao-projeto.md` e
`mapa-de-operabilidade.md`, `prumo-gates/templates/checklist-gate.md`. A declaração de corte da
linha de base de partida é a de `prumo-custos/SKILL.md`, palavra por palavra.
"""

from __future__ import annotations

from typing import Any

from prumo_motor.dominio.numero import reais
from prumo_motor.grafos.comum import (
    celula,
    decimal,
    dor_e_para_quem,
    premissa,
    registrada_por,
    tabela_proveniencia,
)

Estado = dict[str, Any]

RITOS = {"abertura": ("Abertura", "G0"), "assuncao": ("Assunção", "GA")}
SEQUENCIA = "prumo-curador → prumo-iniciacao → prumo-riscos → prumo-custos → prumo-gates"

DECLARACAO_DE_CORTE = (
    "Esta linha de base **não é** a original e **não a substitui**; não afirma nada sobre custo "
    "incorrido, prazo consumido, escopo aceito ou decisões anteriores ao marco. **Não é "
    "rebaseline:** nada foi replanejado e nenhum desvio foi zerado — o desvio anterior não é "
    "reportado porque **não é conhecido**, e essa ausência é achado registrado."
)

SITUACAO = {
    "qualificar": "fase a qualificar",
    "execucao": "execução",
    "entrega_iminente": "entrega iminente",
    "perto_do_fim": "reta final",
}

PROXIMO_PORTAO = {
    "qualificar": "Rito de Qualificação → **G1Q**",
    "execucao": "Próximo Ciclo de controle → **G3**",
    "entrega_iminente": "**G2**",
    "perto_do_fim": "Encerramento → **G4**",
}


def nome_rito(e: Estado) -> str:
    return RITOS[e["rito"]][0] if e.get("rito") else "Abertura ou Assunção (a decidir)"


def gate(e: Estado) -> str:
    return RITOS[e["rito"]][1]


def _gp(e: Estado) -> str:
    return e["entrada"]["gp"]


def _prazo(e: Estado) -> str:
    return e["entrada"]["prazo_lacunas"]


def _validar(e: Estado) -> str:
    return f"[A VALIDAR — {_gp(e)} — {_prazo(e)}]"


def _fontes_refs(e: Estado) -> str:
    return ", ".join(f"`{f['ref']}`" for f in e["fontes"].values()) or "nenhuma"


# ---------------------------------------------------------------------------------------------
# Pedidos à IA


def documentos(e: Estado, conteudos: dict[str, str]) -> str:
    tags = "\n\n".join(
        f'<fonte nome="{nome}" ref="{f["ref"]}" precedencia="{f["precedencia"]}">\n'
        f"{conteudos[nome].strip()}\n</fonte>"
        for nome, f in e["fontes"].items()
    )
    return f'Ao citar, ponha em "fonte" o nome exato da fonte (atributo nome), não o ref.\n\n{tags}'


def situacao_declarada(d: dict[str, Any], condicao: bool = False) -> str:
    """Declarada e não localizada, ou encontrada e ilegível — a mesma regra, a razão de cada uma."""
    if d.get("ilegivel"):
        if condicao:
            return f"encontrado e ilegível ({d['motivo']})"
        return f"encontrado, ilegível: {d['motivo']}"
    if condicao:
        return f"declarado por {d['declarado_por']} e não localizado"
    return f"declarado por {d['declarado_por']}, não localizado"


def declaradas(e: Estado) -> str:
    """O que alguém afirma existir e não foi localizado, ou foi achado e não se lê — já é
    pendência; a IA não repete."""
    itens = e.get("declaradas") or []
    if not itens:
        return ""
    linhas = "\n".join(
        f"- {d['descricao']} — {situacao_declarada(d)}; sustenta: {d['sustenta']} "
        f"(pendência #{d['pendencia']})"
        for d in itens
    )
    return (
        "<declaradas_nao_localizadas>\n"
        "Declaradas e não localizadas, ou encontradas e ilegíveis. Não são fonte e já são "
        "pendência: não as repita em lacunas nem em bloqueantes.\n"
        f"{linhas}\n"
        "</declaradas_nao_localizadas>"
    )


def pedido_leitura(e: Estado, docs: str) -> str:
    return f"""\
Tarefa: triagem de um pedido de entrada no escritório — a abertura do contrato de resposta
(`comum/contrato-de-resposta.md`). O rito (Abertura ou Assunção) será escolhido por evidência
depois; não o escolha aqui.

As fontes abaixo já estão catalogadas e lidas. Leia o pedido contra elas: o que uma fonte responde
não é bloqueante nem premissa, e nenhuma premissa contradiz fonte. O rito não para nos
bloqueantes — segue com a hipótese de cada um —, então bloqueante é só a pergunta que as fontes não
respondem e cuja resposta errada tornaria o resultado errado.

Projeto: {e["projeto_nome"]} · Solicitante: {e["entrada"]["solicitante"]} · Data: {e["data"]}

<pedido>
{e["entrada"]["pedido"]}
</pedido>

{docs}

{declaradas(e)}

Preencha:
- titulo_curto: 3 a 6 palavras que nomeiam o pedido.
- pedido, necessidade e dor separados, como no contrato. O que nem o pedido nem as fontes dizem,
  diga que não diz.
- para_quem: pessoa, área ou papel que sente a dor — fica só aqui, não na dor.
- solucao_embutida: true só se o pedido traz uma solução pronta em vez do problema (Art. 7).
- bloqueantes: no máximo 5, só os que as fontes não respondem, cada um com a sua hipótese.
- premissas: o que você assume para seguir, sem número inventado e sem contradizer fonte. Sem
  marcador: o motor acrescenta [A VALIDAR — responsável — prazo].
- Valor e data que você escrever têm de estar nas fontes ou no pedido: o motor confere, e
  número produzido (soma, saldo, percentual calculado) volta recusado.
"""


def pedido_evidencias(e: Estado, docs: str) -> str:
    return f"""\
Tarefa: levantar a evidência que decide o rito de entrada (AGENTS.md §1). Hoje é {e["data"]}.

A escolha entre Abertura e Assunção é por evidência, nunca por declaração. Fonte é o que está
abaixo — documento localizado e lido. O que alguém afirma existir e não está aqui não é fonte.

<pedido>
{e["entrada"]["pedido"]}
</pedido>

{docs}

Preencha:
- inicio_data: a data de início do projeto (ou dos serviços) que uma FONTE afirma, em AAAA-MM-DD;
  inicio_fonte é o nome da fonte e inicio_trecho o trecho literal em que a data aparece. Se
  nenhuma fonte diz, deixe os três nulos.
- declaracao_inicio: o que o PEDIDO diz — "futuro" (projeto ainda não começou), "passado" (já
  está em curso) ou "nao_diz"; declaracao_trecho é o trecho literal do pedido.
- fatos: só fatos de execução com fonte, de um destes tipos exatos: "entrega em produção",
  "time alocado com custo incorrido", "aceite emitido", "aditivo assinado". Cada um com a fonte e
  o trecho literal. Contrato assinado com início futuro NÃO é fato de execução.
- observacao: o que mais pesa na escolha, em uma ou duas frases.

Copie os trechos exatamente como estão: o motor confere cada um na fonte.
"""


def pedido_mandato(e: Estado, docs: str) -> str:
    assuncao = e["rito"] == "assuncao"
    extra = (
        """\
- mandato_vigente: o contrato, aditivo ou OS EM VIGOR HOJE (não o termo original); se o mais
  recente que você vê pode ter sido alterado depois, diga em lacunas.
- teto: o valor global vigente (ONT) — natureza "teto".
- custo_incorrido: o consumo financeiro até hoje, só se uma fonte traz o número; senão, nulo e
  uma lacuna. Nunca calcule consumo por diferença.
- em_operacao: o que está rodando hoje (em produção desde…, em curso, parado).
- escopo_remanescente: o que falta entregar.
- situacao: "qualificar" (há fase a qualificar e autorizar), "execucao" (em execução com
  cadência), "entrega_iminente" ou "perto_do_fim"."""
        if assuncao
        else """\
- teto: o orçamento-teto (natureza "teto") ou a ordem de grandeza explícita ("ordem_de_grandeza").
  Sem número numa fonte, nulo — "vamos vendo" não é G0.
- mandato_vigente, em_operacao, escopo_remanescente, custo_incorrido e situacao: nulos ou
  vazios (projeto que ainda não começou)."""
    )
    return f"""\
Tarefa: reconstruir o mandato do projeto a partir das fontes — rito de {nome_rito(e)}, portão
{gate(e)}. Hoje é {e["data"]}. Não invente mandato, alçada nem limiar (AGENTS.md §1).

<pedido>
{e["entrada"]["pedido"]}
</pedido>

{docs}

{declaradas(e)}

Para cada item, cite o nome da fonte e o trecho literal. O que nenhuma fonte diz fica nulo (ou
lista vazia): o motor registra a falta dos campos abaixo sozinho. Em lacunas, só o que as fontes
não respondem ALÉM desses campos e das declaradas não localizadas, e que alguém precisa trazer —
com por que importa, a consequência de seguir sem e quem pode ter, se alguma fonte diz.

- objetivo, patrocinador (nome e cargo de quem autoriza), cliente.
- alcada: quem decide o quê, a partir de qual valor.
- restricoes, premissas, partes_interessadas, marcos_contratuais (prazos, vigência, notificação).
- justificativa: business case ou razão do investimento.
{extra}
"""


def pedido_riscos(e: Estado, docs: str) -> str:
    t = e.get("t")
    if t:
        escala = (
            f"T = {reais(t['valor'])} [{t['formula']}] — {'; '.join(t['notas'])}. As notas de "
            "impacto (1 a 5) são frações de T (mapeamento-de-riscos §5.2); o motor converte."
        )
    else:
        escala = (
            "Sem teto nem ONT com fonte, T não existe e as escalas de impacto também não: dê as "
            "notas assim mesmo (ordinais); o motor não converte em R$."
        )
    categorias = (
        '"investir" (riscos de fazer o projeto) e "nao_investir" (riscos de não fazer) — os dois, '
        "como pede o checklist do G0"
        if e["rito"] == "abertura"
        else '"heranca" — prazo contratual de notificação vencido ou correndo, entrega sem aceite '
        "formal, reserva sem saldo rastreável, dependência sem dono — e, se houver, "
        '"execucao"'
    )
    return f"""\
Tarefa: riscos iniciais do projeto (prumo-riscos), rito de {nome_rito(e)}. Hoje é {e["data"]}.

{escala}

Categorias: {categorias}.

<pedido>
{e["entrada"]["pedido"]}
</pedido>

{docs}

Cada risco em causa → evento → efeito, nota_p e nota_i de 1 a 5 com justificativa, e a resposta
que você sugere (é sugestão: dono e resposta aprovada vêm depois). Quando o risco nasce de um
trecho de fonte, cite a fonte e o trecho literal.
"""


# ---------------------------------------------------------------------------------------------
# Pedaços de artefato


def cit(e: Estado, c: dict[str, Any] | None, pendencia: str | None = None) -> str:
    """Item citado: com fonte conferida, a referência; sem, a marca e a pendência."""
    if c is None:
        return f"não consta das fontes{f' → {pendencia}' if pendencia else ''}"
    if c["ok"]:
        return f"{celula(c['texto'])} (`{c['ref']}`)"
    return f"{_validar(e)} {celula(c['texto'])} — trecho não conferido na fonte"


def fonte_de(c: dict[str, Any] | None) -> str:
    return f"`{c['ref']}`" if c and c.get("ok") else "—"


def pendencia(e: Estado, chave: str) -> str | None:
    """A pendência que responde por `chave` — a própria lacuna ou a declarada que a cobre."""
    for p in e.get("pendencias", []):
        if p["chave"] == chave or chave in p.get("cobre", ()):
            return f"pendência #{p['numero']}"
    return None


def _lista(e: Estado, itens: list[dict[str, Any]], chave: str) -> list[str]:
    linhas = [f"- {cit(e, c)}" for c in itens]
    return linhas or [f"- não consta das fontes{_seta(pendencia(e, chave))}"]


def _seta(p: str | None) -> str:
    return f" → {p}" if p else ""


def valor(e: Estado, v: dict[str, Any] | None, chave: str, ref: bool = True) -> str:
    """Valor citado. `ref=False` em tabela que já tem a coluna Fonte."""
    if v is None:
        return f"não consta das fontes{_seta(pendencia(e, chave))}"
    if v["ok"]:
        return f"{reais(v['valor'])} (`{v['ref']}`)" if ref else reais(v["valor"])
    return f"{_validar(e)} {reais(v['valor'])} — o número não confere com o trecho citado"


def marco_proposto(e: Estado) -> str:
    m = e["entrada"].get("marco_proposto")
    if not m:
        return f"proposto: data da decisão do GA — {_validar(e)}"
    fonte = e["fontes"][m["fonte"]]["ref"] if m.get("fonte") else "sem fonte"
    return f"proposto: {m['data']} — {m['evento']} ({fonte})"


def _alcada(e: Estado) -> list[str]:
    m = e["mandato"]
    linhas = ["| Decisão | Quem decide | A partir de | Fonte |", "|---|---|---|---|"]
    for a in m["alcada"]:
        quem = celula(a["quem"]) if a["ok"] else f"{_validar(e)} {celula(a['quem'])}"
        linhas.append(
            f"| {celula(a['decisao'])} | {quem} | {celula(a['a_partir_de'] or '—')} | "
            f"{fonte_de(a)} |"
        )
    if not m["alcada"]:
        linhas.append(f"| — | [SEM ALÇADA FORMALIZADA] | — | {pendencia(e, 'alcada') or '—'} |")
    return linhas


def _inventario(e: Estado) -> list[str]:
    linhas = [
        "| # | O que falta | Dono | Prazo | Consequência de seguir sem |",
        "|---|---|---|---|---|",
    ]
    for p in e.get("pendencias", []):
        linhas.append(
            f"| {p['numero']} | {celula(p['descricao'])} | {celula(p['dono'])} | {p['prazo']} | "
            f"{celula(p['consequencia'])} |"
        )
    if len(linhas) == 2:
        linhas.append("| — | Nenhum item: tudo o que o portão exige tem fonte | — | — | — |")
    return linhas


def _tabela_riscos(e: Estado) -> list[str]:
    quant = e["analise"]["quantificados"]
    linhas = [
        "| ID | Categoria | Causa → evento → efeito | P | I | EMV | Dono | Resposta sugerida |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in e["riscos"]:
        i = reais(r["impacto"]) if quant else f"nota {r['nota_i']}"
        emv = reais(r["emv"]) if quant else "—"
        origem = f" (`{r['ref']}`)" if r.get("ref") else ""
        linhas.append(
            f"| {r['id']} | {r['categoria']} | {celula(r['causa'])} → {celula(r['evento'])} → "
            f"{celula(r['efeito'])}{origem} | {decimal(r['p'], 2)} | {i} | {emv} | {r['dono']} | "
            f"{celula(r['resposta_sugerida'])} |"
        )
    return linhas


def _achados(e: Estado) -> list[str]:
    vistos: set[str] = set()
    linhas = []
    for a in e.get("achados", []):
        if a["descricao"] in vistos:
            continue  # a evidência reavaliada (fonte nova) repete o achado da primeira leitura
        vistos.add(a["descricao"])
        linhas.append(
            f"- {a['descricao']} → **{a['encaminhamento']}** "
            f"[A VALIDAR — {a['dono']} — {a['prazo']}]"
        )
    return linhas


def _proveniencia(e: Estado) -> list[str]:
    return [
        "Saídas de IA são entrada externa (Art. 1): os números são do motor; o que veio das fontes "
        "foi proposto pelos nós abaixo e cada trecho foi conferido na fonte citada.",
        "",
        tabela_proveniencia(e.get("chamadas", [])),
    ]


def _cabecalho(e: Estado, titulo: str, extra: list[tuple[str, str]]) -> list[str]:
    m = e["mandato"]
    return [
        f"# {titulo} — {e['projeto_nome']}",
        "",
        "| Campo | Valor |",
        "|---|---|",
        f"| Projeto | {celula(e['projeto_nome'])} |",
        f"| Patrocinador | {cit(e, m['patrocinador'], pendencia(e, 'patrocinador'))} |",
        f"| Gerente do projeto | {celula(_gp(e))} |",
        *[f"| {k} | {v} |" for k, v in extra],
        f"| Data de emissão | {e['data']} |",
        "| Versão | 1.0 |",
        f"| Rito | {nome_rito(e)} → {gate(e)} |",
    ]


# ---------------------------------------------------------------------------------------------
# Artefatos — prumo-iniciacao


def linha_mapa(e: Estado, r: dict[str, Any]) -> str:
    """Cada linha aponta a fonte verificada ou o item do inventário que falta (checklist do GA)."""
    partes = [f"`{x}`" for x in r["fontes"]]
    partes += [f"falta: {pendencia(e, k) or k}" for k in r["faltam"]]
    if r.get("nota"):
        partes.append(r["nota"])
    return "; ".join(partes) or "—"


def _linha_declarada(d: dict[str, Any]) -> str:
    if d.get("ilegivel"):
        return (
            f"| `{d['ref']}` | {celula(d['descricao'])} ({d['precedencia']}) | **Encontrado, "
            f"ilegível** — {celula(d['motivo'])} | → pendência #{d['pendencia']} |"
        )
    return (
        f"| — | {celula(d['descricao'])} | **Declarado, não encontrado** — procurei em "
        f"{celula(d['procurado_em'])} | → pendência #{d['pendencia']} |"
    )


def artefato_mapa(e: Estado) -> str:
    a = e["analise"]
    linhas = [
        "# Mapa de operabilidade — " + e["projeto_nome"],
        "",
        "| Campo | Valor |",
        "|---|---|",
        f"| Projeto | {celula(e['projeto_nome'])} |",
        f"| Marco de assunção | {marco_proposto(e)}, a decidir no GA |",
        f"| Data deste mapa | {e['data']} |",
        "| Versão | 1.0 |",
        "| Verificação de fonte | Arquivos recebidos e lidos pelo motor; trechos conferidos |",
        "",
        "## 1. Fontes — o que foi conferido",
        "",
        "| ID | Fonte | Estado | Origem |",
        "|---|---|---|---|",
        *[
            f"| `{f['ref']}` | {celula(nome)} ({f['precedencia']}) | Verificado — lido em "
            f"{e['data']} | {celula(f['origem'])} |"
            for nome, f in e["fontes"].items()
        ],
        *[_linha_declarada(d) for d in e.get("declaradas", [])],
        "",
        "## 2. O que dá para operar",
        "",
        "| Agente | Mínimo exigido | Estado | Fonte, ou o que destrava |",
        "|---|---|---|---|",
        *[
            f"| `{r['agente']}` | {r['minimo']} | {r['farol']} | {celula(linha_mapa(e, r))} |"
            for r in a["mapa"]
        ],
        "",
        "## 3. O que só uma decisão destrava",
        "",
        "| O que falta | Quem decide | Sem isso |",
        "|---|---|---|",
        *[f"| {d['o_que']} | {d['quem']} | {d['sem_isso']} |" for d in a["decisoes"]],
        "",
        "## 4. O que este mapa não afirma",
        "",
        "- Não afirma que as fontes conferidas estão **corretas** — afirma que foram localizadas e "
        "lidas.",
        "- Não afirma que o contrato lido é o **vigente**, salvo quando há confirmação registrada.",
        "- Não afirma nada sobre o período `[ANTERIOR AO MARCO DE ASSUNÇÃO]`.",
        "",
        "## 5. Revisão",
        "",
        "| Versão | Data | O que mudou | Fonte que entrou |",
        "|---|---|---|---|",
        f"| 1.0 | {e['data']} | Emissão inicial no rito de Assunção | — |",
    ]
    return "\n".join(linhas)


def artefato_constituicao(e: Estado) -> str:
    m, c = e["mandato"], e["analise"]["custos"]
    assuncao = e["rito"] == "assuncao"
    partes = [
        f"# Constituição do Projeto — {e['projeto_nome']} "
        f"({cit(e, m['cliente'], pendencia(e, 'cliente'))})",
        "",
        "Parte A é mandato: só muda por decisão de quem tem alçada. Parte B é calibração: vale o "
        "default do framework até a ratificação no G1.",
        "",
        "## PARTE A — Mandato (inviolável)",
        "",
    ]
    if assuncao:
        fatos = (
            "; ".join(f"{f['tipo']} (`{f['ref']}`)" for f in e["evidencias"]["fatos"])
            or f"nenhum com fonte → {pendencia(e, 'fato_execucao') or 'pendência'}"
        )
        partes += [
            "### A.0 Marco de assunção",
            "",
            "| Campo | Valor | Fonte |",
            "|---|---|---|",
            f"| Data do marco | {marco_proposto(e)} | fixa o patrocinador na ata do GA |",
            "| Evento que disparou | ver data do marco | — |",
            f"| Fato de execução que justifica a assunção | {fatos} | — |",
            "| Aprovado por | [patrocinador, no GA] | ata GOV do GA |",
            "",
        ]
    partes += [
        "### A.1 Objetivo autorizado",
        "",
        cit(e, m["objetivo"], pendencia(e, "objetivo")),
        "",
        "### A.2 Patrocinador e alçada",
        "",
        f"Patrocinador: {cit(e, m['patrocinador'], pendencia(e, 'patrocinador'))}.",
        "",
        *_alcada(e),
        "",
        "### A.3 Restrições e premissas do contrato",
        "",
        *_lista(e, m["restricoes"], "restricoes"),
        *[f"- Premissa: {cit(e, p)}" for p in m["premissas"]],
        "",
        "### A.4 Envelope financeiro",
        "",
        "| Item | Valor | Fonte |",
        "|---|---|---|",
    ]
    if assuncao:
        partes += [
            f"| ONT (valor global vigente) | {valor(e, m['teto'], 'ont', ref=False)} | "
            f"{fonte_de(m['teto'])} |",
            "| Custo incorrido até o marco | "
            f"{valor(e, m['custo_incorrido'], 'custo_incorrido', ref=False)} "
            f"| {fonte_de(m['custo_incorrido'])} |",
        ]
    else:
        natureza = (m["teto"] or {}).get("natureza", "teto").replace("_", " ")
        partes.append(
            f"| Orçamento-teto ({natureza}) | {valor(e, m['teto'], 'teto', ref=False)} | "
            f"{fonte_de(m['teto'])} |"
        )
    partes += [
        f"| Reserva de contingência | {c['contingencia']} | `RIS` deste rito |",
        f"| Reserva de gerenciamento (fora do ONT) | {c['gerenciamento']} | — |",
        "",
        "### A.5 Marcos contratuais",
        "",
        *_lista(e, m["marcos_contratuais"], "marcos_contratuais"),
        "",
        "## PARTE B — Calibração (default do framework até ratificação no G1)",
        "",
        f"{e['limiares']}. Tabela completa em `comum/glossario-e-convencoes.md` §5; quem ratifica "
        "é o patrocinador, no G1.",
    ]
    return "\n".join(partes)


def artefato_termo_abertura(e: Estado) -> str:
    m = e["mandato"]
    partes = [
        *_cabecalho(e, "Termo de Abertura do Projeto", []),
        "",
        "## 1. Justificativa do Projeto",
        "",
        cit(e, m["justificativa"], pendencia(e, "justificativa")),
        "",
        "## 2. Objetivos do Projeto e Critérios de Sucesso",
        "",
        cit(e, m["objetivo"], pendencia(e, "objetivo")),
        "",
        "## 3. Escopo de Alto Nível",
        "",
        "Restrições que delimitam o escopo:",
        "",
        *_lista(e, m["restricoes"], "restricoes"),
        "",
        "## 5. Marcos de Alto Nível",
        "",
        *_lista(e, m["marcos_contratuais"], "marcos_contratuais"),
        "",
        "## 6. Orçamento Estimado",
        "",
        f"{valor(e, m['teto'], 'teto')} — detalhado em `CUS` deste rito (três caixas de dinheiro).",
        "",
        "## 7. Partes Interessadas Principais",
        "",
        *_lista(e, m["partes_interessadas"], "partes"),
        "",
        "## 8. Riscos de Alto Nível",
        "",
        *[f"- {r['id']} ({r['categoria']}): {celula(r['evento'])}" for r in e["riscos"]],
        "",
        "## 9. Autoridade do Gerente do Projeto",
        "",
        *_alcada(e),
        "",
        "## 10. Aprovação",
        "",
        "| Nome | Papel | Assinatura/Aprovação | Data |",
        "|---|---|---|---|",
        f"| {cit(e, m['patrocinador'], pendencia(e, 'patrocinador'))} | Patrocinador | no G0 | — |",
    ]
    return "\n".join(partes)


def artefato_termo_assuncao(e: Estado) -> str:
    m = e["mandato"]
    marco = marco_proposto(e)
    partes = [
        *_cabecalho(
            e,
            "Termo de Assunção de Projeto",
            [
                ("Marco de assunção", f"{marco} — a data vale como fixada na ata do GA"),
                ("Fonte do marco", "ata GOV do GA (decisão do patrocinador)"),
            ],
        ),
        "",
        "## 1. Mandato vigente",
        "",
        "| O que autoriza | Fonte |",
        "|---|---|",
        f"| {cit(e, m['mandato_vigente'], pendencia(e, 'mandato_vigente'))} | "
        f"{fonte_de(m['mandato_vigente'])} |",
    ]
    if not (m["mandato_vigente"] and m["mandato_vigente"]["ok"]):
        partes += [
            "",
            "`[SEM MANDATO RASTREÁVEL]` — o veredito máximo do GA é *assumir com ressalvas*.",
        ]
    partes += [
        "",
        "## 2. O que está em operação na data do marco",
        "",
        *_lista(e, m["em_operacao"], "em_operacao"),
        "",
        "## 3. Escopo remanescente",
        "",
        *_lista(e, m["escopo_remanescente"], "escopo_remanescente"),
        "",
        "## 4. Alçada vigente",
        "",
        *_alcada(e),
        "",
        "## 5. O que este documento **não** afirma",
        "",
        "> Este termo **não é** um termo de abertura e **não o substitui**. Ele não afirma nada "
        "sobre custo incorrido, prazo consumido, escopo aceito, riscos aceitos ou decisões tomadas "
        "**antes "
        "do marco de assunção** (a data fixada na ata do GA).",
        ">",
        "> O escritório passa a responder pelo projeto **a partir dessa data**. O período anterior "
        "está marcado como `[ANTERIOR AO MARCO DE ASSUNÇÃO]` e o que dele não foi possível "
        "reconstruir está nomeado no inventário do não-sabido, com dono e prazo — **não estimado, "
        "não presumido, não silenciado**.",
        "",
        "## 6. Inventário do não-sabido",
        "",
        "O que não foi possível reconstruir está nas **pendências do acervo** (`CATALOGO.md` §4).",
        "",
        *_inventario(e),
        "",
        "## 7. Riscos de herança",
        "",
        "| Risco | Por que existe | Dono |",
        "|---|---|---|",
        *[
            f"| {r['id']}: {celula(r['evento'])} | {celula(r['causa'])} | {r['dono']} |"
            for r in e["riscos"]
            if r["categoria"] == "heranca"
        ],
        "",
        "## 8. Aprovação do marco",
        "",
        "A data do marco é decisão do patrocinador, não do escritório (Art. 2). O escritório "
        "propõe "
        f"({marco}) e mostra o que ela implica; quem assina é quem responde — na ata do GA.",
    ]
    return "\n".join(partes)


def artefato_contexto(e: Estado) -> str:
    m, lt = e["mandato"], e["leitura"]
    partes = [
        f"# Contexto do projeto — {e['projeto_nome']}",
        "",
        "## Cliente e patrocínio",
        "",
        f"- Cliente: {cit(e, m['cliente'], pendencia(e, 'cliente'))}",
        f"- Patrocinador: {cit(e, m['patrocinador'], pendencia(e, 'patrocinador'))}",
        f"- Gerente do projeto: {_gp(e)}",
        "",
        "## O pedido que abriu o rito",
        "",
        f"- Pedido: {lt['pedido']}",
        f"- Necessidade: {lt['necessidade']}",
        f"- Dor: {dor_e_para_quem(lt)}",
        "",
        "## Partes interessadas (nível inicial)",
        "",
        *_lista(e, m["partes_interessadas"], "partes"),
        "",
        "## Fontes",
        "",
        *[f"- `{f['ref']}` — {nome} ({f['precedencia']})" for nome, f in e["fontes"].items()],
    ]
    if e["rito"] == "assuncao":
        partes += [
            "",
            "## Situação na data do marco",
            "",
            f"{PROXIMO_PORTAO.get(m['situacao'] or '', 'não informada pelas fontes')}.",
        ]
    return "\n".join(partes)


# ---------------------------------------------------------------------------------------------
# Artefatos — prumo-riscos e prumo-custos


def artefato_riscos(e: Estado) -> str:
    a = e["analise"]
    t = e.get("t")
    titulo = "Registro inicial de riscos" if e["rito"] == "abertura" else "Riscos de herança"
    partes = [f"# {titulo} — {e['projeto_nome']}", ""]
    if t:
        partes += [
            f"Limite de custo **T = {reais(t['valor'])}** [{t['formula']}] — "
            f"{'; '.join(t['notas'])}. Apetite ao risco e T são decisão do patrocinador; até a "
            "ratificação no G1, vale o default.",
        ]
    else:
        partes += [
            "**Sem T:** sem teto nem ONT com fonte, as escalas de impacto não existem — os riscos "
            "estão em notas ordinais, sem R$ (mapeamento-de-riscos §5).",
        ]
    partes += [
        "",
        "Conversão: P pela tabela §5.1; I como fração de T pela tabela §5.2; EMV = P × I. Notas "
        "propostas pela IA e conferidas por regra; dono e resposta aprovada vêm do projeto.",
        "",
        *_tabela_riscos(e),
        "",
    ]
    if a["reserva"]:
        r = a["reserva"]
        partes += [
            f"**Exposição:** Σ EMV = {reais(a['soma_emv'])} (é o P50, não a reserva). "
            f"**{reais(r['valor'])}** [{r['formula']}] — {'; '.join(r['notas'])}.",
        ]
    partes += [
        "",
        f"**Altos sem resposta:** {', '.join(a['altos_sem_resposta']) or 'nenhum'} "
        f"(bloqueia com ≥ {a['riscos_altos_bloqueio']}).",
    ]
    return "\n".join(partes)


def _ont(e: Estado) -> str:
    m = e["mandato"]
    return valor(e, m["teto"], "ont", ref=False) if m["teto"] else "[ONT TOTAL NÃO RASTREÁVEL]"


def _remanescente(e: Estado) -> str:
    c = e["analise"]["custos"]
    if c["remanescente"] is not None:
        return f"{reais(c['remanescente'])} [ONT − custo incorrido, as duas com fonte]"
    return (
        "**não se calcula** — sem fonte do saldo, subtrair consumo sem fonte do teto é a "
        f"armadilha{_seta(pendencia(e, 'custo_incorrido'))}"
    )


def artefato_custos(e: Estado) -> str:
    m, c = e["mandato"], e["analise"]["custos"]
    if e["rito"] == "abertura":
        natureza = (m["teto"] or {}).get("natureza", "teto").replace("_", " ")
        partes = [
            f"# Envelope de custos — {e['projeto_nome']}",
            "",
            f"**Orçamento-teto ({natureza}):** {valor(e, m['teto'], 'teto')}.",
            "",
            "## Três caixas de dinheiro",
            "",
            "| Caixa | Valor | Quem decide o uso | Observação |",
            "|---|---|---|---|",
            "| Pacotes de trabalho (linha de base) | [A ESTIMAR — equipe que executa — G1] | GP | "
            "o escritório não estima no lugar da equipe (Art. 9) |",
            f"| Reserva de contingência (dentro do ONT) | {c['contingencia']} | GP, por risco do "
            "registro | recalcula no G1 com o registro completo |",
            f"| Reserva de gerenciamento (fora do ONT) | {c['gerenciamento']} | patrocinador | "
            "para o desconhecido-desconhecido |",
            "",
            "ONT = pacotes + contingência. Teto ≥ ONT + reserva de gerenciamento.",
        ]
        return "\n".join(partes)
    partes = [
        f"# Linha de base de partida — {e['projeto_nome']}",
        "",
        f"Ancorada no marco de assunção ({marco_proposto(e)}; vale a data fixada na ata do GA).",
        "",
        "## Declaração de corte",
        "",
        DECLARACAO_DE_CORTE,
        "",
        "## Envelope",
        "",
        "| Item | Valor | Fonte |",
        "|---|---|---|",
        f"| ONT total | {_ont(e)} | {fonte_de(m['teto'])} |",
        "| Custo incorrido até o marco | "
        f"{valor(e, m['custo_incorrido'], 'custo_incorrido', ref=False)} | "
        f"{fonte_de(m['custo_incorrido'])} |",
        f"| Envelope remanescente | {_remanescente(e)} | — |",
        f"| Reserva de contingência | {c['contingencia']} | `RIS` deste rito |",
        "",
        "## A partir do marco",
        "",
        "- Burn, VP e VA valem com a etiqueta `desde <marco>`.",
        "- **IDC e IDP só depois de 3 períodos pós-marco** e VA ≥ 15–20% do remanescente.",
        "- ENT é `ENT(pós-marco)` e não se soma a custo passado sem fonte.",
    ]
    if not (m["teto"] and m["teto"]["ok"]):
        partes.append("- Sem ONT total rastreável, não se reporta percentual de avanço.")
    return "\n".join(partes)


# ---------------------------------------------------------------------------------------------
# Artefatos — prumo-gates


def artefato_checklist(e: Estado) -> str:
    p = e["portao"]
    partes = [
        f"# Checklist do {p['gate']} — {e['projeto_nome']}",
        "",
        f"Pergunta: **{p['pergunta']}**",
        "",
        "| # | Item (texto do método) | Atendido | Evidência |",
        "|---|---|---|---|",
        *[
            f"| {n} | {celula(i['texto'])} | {i['atendimento']} | {celula(i['evidencia'])} |"
            for n, i in enumerate(p["itens"], 1)
        ],
        "",
        "## Dimensões que bloqueiam (Art. 5)",
        "",
        "| Dimensão | Farol | Evidência |",
        "|---|---|---|",
        *[f"| {d['dimensao']} | {d['farol']} | {celula(d['evidencia'])} |" for d in p["dimensoes"]],
        "",
    ]
    if p["nao_aplicaveis"]:
        partes += [
            "## Gates que ficaram para trás",
            "",
            *[
                f"- **{g}** — não aplicável: {p['razao_nao_aplicavel']}"
                for g in p["nao_aplicaveis"]
            ],
            "",
            "Não existe gate retroativo — assinar um portão sobre período que ninguém observou é "
            "violar o Art. 1 com uma assinatura por cima.",
            "",
        ]
    partes += [
        "## Recomendação",
        "",
        f"**{p['texto']}** — {p['natureza']}.",
        "",
        *([f"- Ressalva (plano datado: {_prazo(e)}): {r}" for r in p["ressalvas"]]),
        *([f"- Condição: {c}" for c in p["condicoes"]]),
        "",
        f"**Próximo portão:** {p['proximo']}",
        "",
        "## Achados",
        "",
        *(_achados(e) or ["Nenhum."]),
        "",
        "## Limiares",
        "",
        f"{p['declaracao_limiares']}.",
        "",
        "## Proveniência",
        "",
        *_proveniencia(e),
    ]
    return "\n".join(partes)


def artefato_ata(e: Estado) -> str:
    d, p = e["decisao"], e["portao"]
    linhas = [
        f"# Ata de decisão — {p['gate']} — {e['projeto_nome']}",
        "",
        "| Campo | Valor |",
        "|---|---|",
        f"| Data | {e['data_decisao']} |",
        f"| Portão | {p['gate']} (rito de {nome_rito(e)}) |",
        f"| Decisor | {celula(d['quem'])} ({celula(d['papel'])}) |",
        *([f"| Registrada por | {celula(r)} |"] if (r := registrada_por(d)) else []),
        *([f"| Alçada | {celula(a)} |"] if (a := d.get("alcada")) else []),
        f"| Recomendação do escritório | {p['texto']} (`{e['publicados']['checklist']}`) |",
        f"| Decisão | **{ESCOLHAS[e['rito']][d['escolha']]}** |",
        f"| Contrária à recomendação | {'sim' if e['contraria'] else 'não'} |",
    ]
    if e["rito"] == "assuncao" and d.get("data_marco"):
        linhas.append(f"| **Data do marco de assunção** | **{d['data_marco']}** |")
    linhas += ["", "## Decisão", "", f"{ESCOLHAS[e['rito']][d['escolha']]}."]
    if d.get("observacao"):
        linhas += ["", f"Observação do decisor: {d['observacao']}"]
    if e["contraria"]:
        linhas += ["", "## Risco aceito", "", d["risco_aceito"]]
    if p["ressalvas"] and d["escolha"] != "segurar":
        linhas += [
            "",
            "## Ressalvas (cada uma com plano datado)",
            "",
            *[f"- {r} — {_gp(e)}, até {_prazo(e)}" for r in p["ressalvas"]],
        ]
    if p["condicoes"]:
        linhas += [
            "",
            "## Condições nomeadas pelo escritório",
            "",
            *[f"- {c}" for c in p["condicoes"]],
        ]
    aprovado = (
        f"`{e['publicados']['termo']}` aprovado por {d['quem']}"
        if d["escolha"] != "segurar"
        else "nenhum artefato aprovado: o portão segurou"
    )
    linhas += [
        "",
        "## O que este registro aprova",
        "",
        f"- {aprovado}.",
        "- Parte B da constituição (calibração) segue default até a ratificação no G1.",
        "",
        f"**Próximo portão:** {p['proximo']}",
    ]
    return "\n".join(linhas)


ESCOLHAS = {
    "abertura": {
        "prosseguir": "Iniciar",
        "prosseguir_com_ressalvas": "Iniciar com ressalvas",
        "segurar": "Não iniciar",
    },
    "assuncao": {
        "prosseguir": "Assumir",
        "prosseguir_com_ressalvas": "Assumir com ressalvas",
        "segurar": "Não assumir",
    },
}


# ---------------------------------------------------------------------------------------------
# Respostas (contrato de resposta)


def _rodape(e: Estado, publicou: bool) -> str:
    if publicou:
        return f"Biblioteca: ✓ cabeçalho ✓ catálogo ✓ histórico ✓ derivados   ·   {e['limiares']}"
    return (
        "Biblioteca: ✓ catálogo (fontes) ✗ demais artefatos — publicados quando o rito for "
        f"escolhido   ·   {e['limiares']}"
    )


def _abertura(e: Estado, artefato: str, suficiencia: str) -> list[str]:
    lt = e["leitura"]
    return [
        "## Entendi assim",
        "",
        f"- **Pedido:** {lt['pedido']}",
        f"- **Necessidade:** {lt['necessidade']}",
        f"- **Dor:** {dor_e_para_quem(lt)}",
        "",
        f"**Agente:** {SEQUENCIA} · **Rito:** {nome_rito(e)}",
        f"**Artefato previsto:** {artefato}",
        f"**Suficiência:** {suficiencia}",
        *[
            f"**Bloqueante:** {b['pergunta']} — *hipótese: {b['hipotese']}*"
            for b in lt["bloqueantes"]
        ],
        *[f"**Assumindo:** {premissa(p)} {_validar(e)}" for p in lt["premissas"]],
    ]


def resposta_confirmacao(e: Estado) -> str:
    """Pergunta de rito com hipótese. 🔴 não é parar: as fontes já estão catalogadas."""
    ev, esc = e["evidencias"], e["escolha"]
    fatos = [f"- {f['tipo']}: {f['descricao']} (`{f['ref']}`)" for f in ev["fatos"]]
    partes = [
        *_abertura(
            e,
            "constituição, termo, riscos, custos e checklist do portão — fontes já em "
            + _fontes_refs(e),
            "🟡 — falta a evidência que decide o rito",
        ),
        "",
        "## O que as fontes mostram",
        "",
        f"- Início: {ev['inicio_texto']}",
        f"- O pedido diz: {ev['declaracao_texto']}",
        *(fatos or ["- Nenhum fato de execução com fonte."]),
    ]
    if ev.get("contradicao"):
        partes += ["", f"**Contradição:** {ev['contradicao']}"]
    hipotese = f" Hipótese: **{esc['hipotese']}**." if esc.get("hipotese") else ""
    partes += [
        "",
        "## Pergunta",
        "",
        f"{esc['motivo']}{hipotese} Responda com a escolha (Abertura ou Assunção) e quem a faz — "
        "ou traga a fonte que decide (entrega em produção, time alocado com custo, aceite, "
        "aditivo).",
        "",
        "Na dúvida entre as duas, Assunção: abrir projeto que já corre produz termo de abertura "
        "datado de hoje para um projeto que começou antes.",
        "",
        _rodape(e, publicou=False),
    ]
    return "\n".join(partes)


def suficiencia_portao(e: Estado) -> str:
    p = e["portao"]
    if any(i["bloqueia"] and i["atendimento"] == "✗" for i in p["itens"]):
        return "🔴 — falta item que bloqueia o portão (abaixo, com dono e prazo)"
    if e.get("pendencias"):
        return "🟡 — com lacunas nomeadas no inventário do não-sabido"
    if e.get("achados"):
        return "🟡 — com achados a validar"
    return "🟢"


def resposta_portao(e: Estado) -> str:
    p, pub = e["portao"], e["publicados"]
    previstos = ", ".join(f"`{pub[k]}`" for k in ORDEM_PUBLICADOS if k in pub)
    partes = [
        *_abertura(e, previstos, suficiencia_portao(e)),
        "",
        f"## {p['gate']} — {p['pergunta']}",
        "",
        "| Item | Atendido | Evidência |",
        "|---|---|---|",
        *[
            f"| {celula(i['rotulo'])} | {i['atendimento']} | {celula(i['evidencia'])} |"
            for i in p["itens"]
        ],
        "",
        *[f"- {d['dimensao']}: {d['farol']} — {d['evidencia']}" for d in p["dimensoes"]],
        "",
        f"**{p['texto']}** — {p['natureza']}.",
        *[f"- Ressalva: {r}" for r in p["ressalvas"]],
    ]
    if e.get("pendencias"):
        partes += [
            "",
            "### Inventário do não-sabido",
            "",
            *[
                f"- #{x['numero']} {x['descricao']} — {x['dono']}, até {x['prazo']}"
                for x in e["pendencias"]
            ],
        ]
    if e.get("achados"):
        partes += ["", "### Achados", "", *_achados(e)]
    marco = " e fixa a **data do marco**" if p["gate"] == "GA" else ""
    partes += [
        "",
        "## Decisão que você precisa tomar",
        "",
        f"O patrocinador decide{marco}: prosseguir, prosseguir com ressalvas ou segurar. Decisão "
        "contrária à recomendação é legítima e fica registrada com o risco aceito (Art. 2).",
        "",
        _rodape(e, publicou=True),
    ]
    return "\n".join(partes)


def resposta_decisao(e: Estado) -> str:
    d, p = e["decisao"], e["portao"]
    partes = [
        f"prumo-gates · rito de {nome_rito(e)}, {p['gate']} · entrada: "
        f"`{e['publicados']['checklist']}` · suficiência 🟢",
        "",
        f"Decisão registrada em **`{e['ata']}`**: {ESCOLHAS[e['rito']][d['escolha']]}, por "
        f"{d['quem']} ({d['papel']})"
        + (f" — registrada por {r}." if (r := registrada_por(d)) else "."),
    ]
    if e["rito"] == "assuncao" and d.get("data_marco"):
        partes.append(f"Marco de assunção: **{d['data_marco']}**.")
    if e["contraria"]:
        partes += [
            "",
            f"Contrária à recomendação ({p['texto_curto']}). Risco aceito: "
            f"{d['risco_aceito'].rstrip('.')}. "
            "Registrado, o assunto se encerra.",
        ]
    partes += ["", "## Próximo passo", ""]
    if d["escolha"] == "segurar":
        partes.append(f"- Resolver as condições nomeadas e voltar ao {p['gate']} — {_gp(e)}.")
    else:
        partes.append(f"- {p['proximo']}.")
        partes += [
            f"- Pendência #{x['numero']}: {x['descricao']} — {x['dono']}, até {x['prazo']}"
            for x in e.get("pendencias", [])
        ]
    partes += ["", _rodape(e, publicou=True)]
    return "\n".join(partes)


ORDEM_PUBLICADOS = (
    "mapa",
    "termo",
    "constituicao",
    "contexto",
    "riscos",
    "custos",
    "checklist",
)
