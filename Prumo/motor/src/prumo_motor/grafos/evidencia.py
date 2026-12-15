"""Datas e valores em texto de cliente, para conferir o que a IA afirma ter lido.

`trecho_ancorado` (em `comum`) confere que o trecho citado existe na fonte. Quando a afirmação é um
número ou uma data, isso não basta: a IA pode citar o trecho certo e errar o valor. Aqui o código
lê o número do próprio trecho e confere — a IA não é fonte de número (Art. 6).

Formatos reconhecidos, os que aparecem em contrato, ata e e-mail no Brasil:

- datas: `2026-03-15`, `15/03/2026`, `15.03.2026`, `15 de março de 2026`, `1º de março de 2026`;
- valores: `R$ 1.200.000,00`, `1.200.000`, `R$ 1,2 milhão`, `R$ 900 mil`, `2,7 mi`, `R$ 3 bi`.

Em texto livre da IA (a leitura do pedido), `numeros_sem_fonte` aponta valor e data que não estão
no que ela recebeu — ela pode repetir número de fonte, nunca produzir um.
"""

from __future__ import annotations

import re
import unicodedata
from datetime import date

MESES = {
    "janeiro": 1,
    "fevereiro": 2,
    "marco": 3,
    "abril": 4,
    "maio": 5,
    "junho": 6,
    "julho": 7,
    "agosto": 8,
    "setembro": 9,
    "outubro": 10,
    "novembro": 11,
    "dezembro": 12,
}

_RE_ISO = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
_RE_NUMERICA = re.compile(r"\b(\d{1,2})[/.](\d{1,2})[/.](\d{4})\b")
_RE_EXTENSO = re.compile(
    r"\b(\d{1,2})(?:º|o)?\s+de\s+(" + "|".join(MESES) + r")\s+de\s+(\d{4})\b", re.IGNORECASE
)

_MULTIPLICADOR = {
    "mil": 1e3,
    "milhao": 1e6,
    "milhoes": 1e6,
    "mi": 1e6,
    "mm": 1e6,
    "bilhao": 1e9,
    "bilhoes": 1e9,
    "bi": 1e9,
}
_RE_VALOR = re.compile(
    r"(?<![\d.,])(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d+))?"
    r"(?:\s*(" + "|".join(sorted(_MULTIPLICADOR, key=len, reverse=True)) + r")\b)?",
    re.IGNORECASE,
)


def _sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))


def _data(ano: int, mes: int, dia: int) -> date | None:
    try:
        return date(ano, mes, dia)
    except ValueError:
        return None


def datas_no_texto(texto: str) -> list[date]:
    """Datas válidas no texto, na ordem em que aparecem (sem repetição)."""
    t = _sem_acento(texto)
    achadas: list[tuple[int, date]] = []
    for m in _RE_ISO.finditer(t):
        d = _data(int(m[1]), int(m[2]), int(m[3]))
        if d:
            achadas.append((m.start(), d))
    for m in _RE_NUMERICA.finditer(t):
        d = _data(int(m[3]), int(m[2]), int(m[1]))
        if d:
            achadas.append((m.start(), d))
    for m in _RE_EXTENSO.finditer(t):
        d = _data(int(m[3]), MESES[m[2].lower()], int(m[1]))
        if d:
            achadas.append((m.start(), d))
    vistas: list[date] = []
    for _, d in sorted(achadas, key=lambda x: x[0]):
        if d not in vistas:
            vistas.append(d)
    return vistas


def data_confere(data: date, texto: str) -> bool:
    return data in datas_no_texto(texto)


def valores_no_texto(texto: str) -> list[float]:
    """Números do texto em unidades (R$ 1,2 milhão → 1.200.000). Datas não entram."""
    t = _sem_acento(texto)
    for padrao in (_RE_ISO, _RE_NUMERICA, _RE_EXTENSO):
        t = padrao.sub(" ", t)
    valores: list[float] = []
    for m in _RE_VALOR.finditer(t):
        inteiro = m[1].replace(".", "")
        numero = float(f"{inteiro}.{m[2]}" if m[2] else inteiro)
        if m[3]:
            numero *= _MULTIPLICADOR[m[3].lower()]
        valores.append(numero)
    return valores


# Lido no texto original (com acento), para a mensagem citar o valor como a IA escreveu.
_MULTIPLICADORES_ESCRITOS = sorted(
    {*_MULTIPLICADOR, "milhão", "milhões", "bilhão", "bilhões"}, key=len, reverse=True
)
_RE_EXIGE_FONTE = re.compile(
    r"(R\$\s*)?(?<![\d.,])(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d+))?"
    r"(?:\s*(" + "|".join(_MULTIPLICADORES_ESCRITOS) + r")\b)?(\s*%)?",
    re.IGNORECASE,
)


def valores_que_exigem_fonte(texto: str) -> list[tuple[str, float]]:
    """Valores que só uma fonte pode dar: em reais, com multiplicador (mil, milhão…), em percentual
    ou com separador de milhar — como aparecem no texto e em unidades. Inteiro solto (cláusula 7,
    6 pessoas, Art. 3, contrato 112/2025) não entra: é rótulo ou contagem, não valor."""
    t = texto
    for padrao in (_RE_ISO, _RE_NUMERICA, _RE_EXTENSO):
        t = padrao.sub(" ", t)
    achados: list[tuple[str, float]] = []
    for m in _RE_EXIGE_FONTE.finditer(t):
        real, inteiro, decimal, multiplicador, percentual = m.groups()
        if not (real or multiplicador or percentual or "." in inteiro):
            continue
        sem_milhar = inteiro.replace(".", "")
        numero = float(f"{sem_milhar}.{decimal}" if decimal else sem_milhar)
        if multiplicador:
            numero *= _MULTIPLICADOR[_sem_acento(multiplicador).lower()]
        achados.append((m[0].strip(), numero))
    return achados


def numeros_sem_fonte(texto: str, recebido: str) -> list[str]:
    """Valores e datas de `texto` que não aparecem em `recebido` (o que a IA leu)."""
    problemas = [
        f"valor {literal!r} não está nas fontes nem no pedido"
        for literal, valor in valores_que_exigem_fonte(texto)
        if not valor_confere(valor, recebido)
    ]
    conhecidas = set(datas_no_texto(recebido))
    problemas += [
        f"data {d:%d/%m/%Y} não está nas fontes nem no pedido"
        for d in datas_no_texto(texto)
        if d not in conhecidas
    ]
    return problemas


def valor_confere(valor: float, texto: str, tolerancia: float = 0.005) -> bool:
    """O valor aparece no texto? Tolera arredondamento de 0,5% (R$ 1,2 mi ≈ R$ 1.199.000)."""
    return any(abs(v - valor) <= tolerancia * max(abs(valor), 1.0) for v in valores_no_texto(texto))
