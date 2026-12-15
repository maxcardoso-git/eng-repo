"""Conformidade: o código do motor não pode divergir do método escrito em Markdown.

Estes testes leem as tabelas normativas do framework e comparam com as constantes do domínio.
Editou o Markdown e esqueceu o motor (ou o contrário)? O teste falha — mesma lógica da checagem 8
do `verificar-independencia.ps1` para a camada do Cursor.
"""

import re
from pathlib import Path

import pytest

from prumo_motor.dominio.limiares import Limiares
from prumo_motor.dominio.portoes import ITENS_G0, ITENS_GA
from prumo_motor.dominio.riscos import IMPACTO_FRACAO_DE_T, PROBABILIDADE_POR_NOTA
from prumo_motor.dominio.ritos import RITOS, Gate

RAIZ = Path(__file__).resolve().parents[2]


def ler(rel: str) -> str:
    return (RAIZ / rel).read_text(encoding="utf-8")


def secao(texto: str, inicio: str, fim: str) -> str:
    i = texto.index(inicio)
    j = texto.index(fim, i + len(inicio))
    return texto[i:j]


def linhas_tabela(trecho: str) -> list[list[str]]:
    linhas = []
    for linha in trecho.splitlines():
        if not linha.startswith("|") or re.match(r"^\|[\s|:-]+\|$", linha):
            continue
        linhas.append([c.strip() for c in linha.strip("|").split("|")])
    return linhas[1:]  # sem o cabeçalho


def numero(texto: str) -> float:
    return float(re.search(r"\d+(?:,\d+)?", texto).group().replace(",", "."))


# --- ritos ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("arquivo", "inicio", "fim"),
    [
        ("AGENTS.md", "## 3. Ritos", "## 4."),
        ("prumo-orquestrador/SKILL.md", "## Ritos", "## Portões humanos"),
    ],
)
def test_ritos_iguais_a_tabela(arquivo, inicio, fim):
    tabela = linhas_tabela(secao(ler(arquivo), inicio, fim))
    lidos = {}
    for nome, _gatilho, sequencia, fecha in tabela:
        nome = nome.strip("*")
        agentes = tuple("prumo-" + a for a in re.findall(r"`([a-z]+)`", sequencia))
        lidos[nome] = (agentes, fecha.strip("*"))

    no_codigo = {
        r.nome: (
            tuple(a.value for a in r.sequencia),
            r.fecha_em.value if isinstance(r.fecha_em, Gate) else r.fecha_em,
        )
        for r in RITOS.values()
    }
    assert lidos == no_codigo


# --- limiares ---------------------------------------------------------------------------


def test_limiares_default_iguais_ao_glossario():
    tabela = dict(
        (r[0], r[1])
        for r in linhas_tabela(
            secao(ler("comum/glossario-e-convencoes.md"), "## 5. Limiares", "## 6.")
        )
    )
    lim = Limiares()
    assert numero(tabela["Limite de custo `T`"]) / 100 == lim.tolerancia_custo.valor
    atencao, bloqueio = tabela["IDC de atenção / bloqueio"].split("/")
    assert (numero(atencao), numero(bloqueio)) == (lim.idc_atencao.valor, lim.idc_bloqueio.valor)
    assert numero(tabela['Períodos para "sustentado"']) == lim.periodos_sustentado.valor
    assert numero(tabela["VA mínimo para IDC valer como bloqueio"]) / 100 == lim.va_minimo_idc.valor
    score, impacto = re.findall(r"\d+", tabela["Score de risco alto"])
    assert (int(score), int(impacto)) == (lim.score_risco_alto.valor, lim.impacto_custo_alto.valor)
    assert (
        numero(tabela["Nível de confiança da reserva"]) / 100 == lim.nivel_confianca_reserva.valor
    )
    assert (
        numero(tabela["Riscos altos sem resposta que bloqueiam"]) == lim.riscos_altos_bloqueio.valor
    )
    assert (
        numero(tabela["Reserva consumida vs. avanço de VA"]) / 100 == lim.reserva_vs_avanco_pp.valor
    )


def test_limiares_de_idp_iguais_ao_g3():
    texto = secao(
        ler("prumo-gates/references/gates-de-validacao.md"), "### Limiares de alerta", "> **Reserva"
    )
    linhas = {r[0]: r for r in linhas_tabela(texto)}
    _, atencao, bloqueio = linhas["IDP (fora do trecho final)"]
    lim = Limiares()
    assert (numero(atencao), numero(bloqueio)) == (lim.idp_atencao.valor, lim.idp_bloqueio.valor)


# --- escalas de risco -------------------------------------------------------------------


def test_conversao_de_probabilidade_igual_a_tabela():
    texto = secao(ler("prumo-riscos/references/mapeamento-de-riscos.md"), "### 5.1", "### 5.2")
    lidos = {int(r[0]): numero(r[3]) / 100 for r in linhas_tabela(texto)}
    assert lidos == PROBABILIDADE_POR_NOTA


def test_impacto_derivado_de_t_igual_a_tabela():
    texto = secao(ler("prumo-riscos/references/mapeamento-de-riscos.md"), "### 5.2", "**Exemplo")
    lidos = {int(r[0]): numero(r[2]) / 100 for r in linhas_tabela(texto)}
    assert lidos == IMPACTO_FRACAO_DE_T


# --- checklists dos portões de entrada --------------------------------------------------


def itens_de_checklist(trecho: str) -> list[str]:
    """Itens `- [ ]` com as linhas de continuação, espaços normalizados."""
    itens: list[str] = []
    for linha in trecho.splitlines():
        if linha.startswith("- [ ] "):
            itens.append(linha[len("- [ ] ") :])
        elif itens and linha.startswith("      ") and linha.strip():
            itens[-1] += " " + linha.strip()
        elif itens and not linha.strip():
            itens.append("")  # fim do bloco de itens
    return [" ".join(i.split()) for i in itens if i]


@pytest.mark.parametrize(
    ("inicio", "fim", "itens"),
    [
        ("## GA — Assunção", "**Veredito:**", ITENS_GA),
        ("## G0 — Iniciação", "## G1 —", ITENS_G0),
    ],
)
def test_checklist_de_portao_igual_ao_metodo(inicio, fim, itens):
    texto = secao(ler("prumo-gates/references/gates-de-validacao.md"), inicio, fim)
    assert itens_de_checklist(texto) == [" ".join(i.texto.split()) for i in itens]
