"""Teste de fumaça com a API real — opcional, fora da suíte padrão.

Roda só com `PRUMO_TESTE_IA_REAL=1` e `ANTHROPIC_API_KEY` no ambiente:

    PRUMO_TESTE_IA_REAL=1 uv run pytest tests/ia/test_fumaca_claude.py -s

Confere o que o código garante, não o texto da IA: com o contexto do exemplo "só mais essa tela", a
caixa, o farol e a recomendação saem do fluxo determinístico; a IA real precisa só entregar saídas
que passem nos validadores (e não conseguir ancorar na EAP um trecho que não existe nela).
"""

from __future__ import annotations

import os

import pytest

from prumo_motor.biblioteca.armazem import ArmazemMemoria
from prumo_motor.biblioteca.servico import Biblioteca
from prumo_motor.exemplos import tela_exportacao as ex
from prumo_motor.grafos.pedido_fora_da_base import PedidoForaDaBase
from prumo_motor.ia.adaptador import IA
from prumo_motor.ia.claude import MotorClaude

pytestmark = pytest.mark.skipif(
    not (os.environ.get("PRUMO_TESTE_IA_REAL") == "1" and os.environ.get("ANTHROPIC_API_KEY")),
    reason="teste com a API real: defina PRUMO_TESTE_IA_REAL=1 e ANTHROPIC_API_KEY",
)


def test_rito_com_claude_de_verdade():
    bib = Biblioteca(ArmazemMemoria())
    refs = ex.montar_projeto(bib)
    rito = PedidoForaDaBase(bib, IA(MotorClaude()))
    s = rito.iniciar(ex.SLUG, ex.PEDIDO, ex.SOLICITANTE, ex.contexto(refs), ex.ESTIMATIVA)

    print(s.resposta)
    for c in s.estado["chamadas"]:
        print(c["no"], c["modelo"], c["tentativas"], c["request_id"], c["uso"])

    assert s.aguardando == "decisao"
    c = s.estado["classificacao"]
    assert c["caixa"] == "mudança de linha de base"
    assert c["farol"] == "🔴" and c["recomendacao_nome"] == "SEGURAR"
    assert c["custo_total"]["valor"] >= 42_000
    assert len(s.estado["alternativas"]["alternativas"]) >= 2

    recomendada = s.estado["alternativas"]["recomendada"]
    s = rito.retomar(
        s.rito_id, {"escolha": recomendada, "quem": ex.PATROCINADOR, "papel": "patrocinador"}
    )
    assert s.concluido


@pytest.mark.parametrize("qual", ["abertura", "assuncao"])
def test_rito_de_entrada_com_claude_de_verdade(qual):
    """O rito sai da evidência que o código conferiu; a IA real só precisa citar direito."""
    from prumo_motor.exemplos import ritos_de_entrada as entrada
    from prumo_motor.grafos.entrada import RitoDeEntrada

    bib = Biblioteca(ArmazemMemoria())
    cenario = entrada.ABERTURA if qual == "abertura" else entrada.ASSUNCAO
    cenario = entrada.para_hoje(cenario, bib.hoje())
    rito = RitoDeEntrada(bib, IA(MotorClaude()))
    s = rito.iniciar(cenario)

    print(s.resposta)
    for c in s.estado["chamadas"]:
        print(c["no"], c["modelo"], c["tentativas"], c["request_id"], c["uso"])

    assert s.estado["rito"] == qual and s.aguardando == "decisao"
    assert s.estado["portao"]["gate"] == ("G0" if qual == "abertura" else "GA")
    if qual == "assuncao":  # planilha declarada e não localizada: o GA segura, com qualquer IA
        assert s.estado["portao"]["veredito_nome"] == "SEGURAR"
