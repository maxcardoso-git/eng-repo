"""Demo no terminal: roda de ponta a ponta com IA gravada, mostra o progresso e se recupera de falha
da IA repetindo só o passo que falhou."""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from prumo_motor import demo
from prumo_motor.exemplos import ritos_de_entrada as ex
from prumo_motor.ia.adaptador import FalhaIA
from prumo_motor.ia.gravado import MotorGravado

RESPOSTAS = {
    "Rito": "assuncao",
    "Quem responde": "Ana Souza",
    "Por quê": "o contrato já está em execução",
    "Escolha": "prosseguir_com_ressalvas",
    "Quem decide": "Jorge Prado",
    "Papel": "patrocinador",
    "Data do marco": (date.today() + timedelta(days=7)).isoformat(),
    "Contrária": "Assumir sem a planilha de custos; o envelope fica sem número até a fonte chegar.",
}


@pytest.fixture
def terminal(monkeypatch, tmp_path):
    """Responde às perguntas do demo pelo começo do texto e exporta para `tmp_path`."""
    perguntas: list[str] = []
    extra: dict[str, str] = {}

    def responder(texto: str = "") -> str:
        perguntas.append(texto)
        for comeco, resposta in {**RESPOSTAS, **extra}.items():
            if texto.startswith(comeco):
                return resposta
        raise AssertionError(f"pergunta sem resposta no teste: {texto!r}")

    monkeypatch.setattr("builtins.input", responder)
    monkeypatch.setattr(demo.tempfile, "mkdtemp", lambda **_: str(tmp_path))
    return perguntas, extra


class FalhaNaPrimeira:
    """Motor que falha na primeira chamada a um nó e depois delega."""

    def __init__(self, motor: MotorGravado, no: str) -> None:
        self._motor = motor
        self._no = no
        self.modelo = motor.modelo
        self.falhou = False

    def chamar(self, no, contexto, pedido, esquema):
        if no == self._no and not self.falhou:
            self.falhou = True
            raise FalhaIA(no, ["trecho citado não está na fonte"])
        return self._motor.chamar(no, contexto, pedido, esquema)


@pytest.mark.parametrize(
    ("rito", "nos", "escolha"),
    [
        (
            "assuncao",
            ("ler_pedido", "levantar_evidencias", "levantar_mandato", "mapear_riscos"),
            None,
        ),
        (
            "abertura",
            ("ler_pedido", "levantar_evidencias", "levantar_mandato", "mapear_riscos"),
            None,
        ),
        ("pedido", ("ler_pedido", "consultar_base", "mapear_riscos", "alternativas"), "D"),
    ],
)
def test_rito_gravado_de_ponta_a_ponta(terminal, capsys, tmp_path, rito, nos, escolha):
    _, extra = terminal
    if escolha:
        extra["Escolha"] = escolha
    assert demo.executar(MotorGravado(demo.GRAVACOES[rito]), rito) == 0
    saida = capsys.readouterr()
    for no in nos:
        assert f"→ {no} … ok" in saida.err
    assert "Decisão registrada" in saida.out
    assert "Biblioteca exportada em" in saida.out
    assert any(tmp_path.iterdir())


def test_falha_da_ia_repete_so_o_passo(terminal, capsys):
    _, extra = terminal
    extra["Repetir"] = "s"
    gravado = MotorGravado(ex.GRAVACOES_ASSUNCAO)
    motor = FalhaNaPrimeira(gravado, "levantar_mandato")
    assert demo.executar(motor, "assuncao") == 0
    err = capsys.readouterr().err
    assert "→ levantar_mandato … falhou" in err
    assert "A IA não entregou em levantar_mandato: trecho citado não está na fonte" in err
    assert err.count("→ levantar_mandato … ") == 2 and "→ levantar_mandato … ok" in err
    # o que já tinha sido feito não é pago de novo
    assert len(gravado.chamadas("ler_pedido")) == 1
    assert len(gravado.chamadas("levantar_evidencias")) == 1


def test_recusa_da_validacao_aparece_com_o_motivo(terminal, capsys):
    sem_heranca = ex.RISCOS_ASSUNCAO.model_copy(deep=True)
    for r in sem_heranca.riscos:
        r.categoria = "execucao"
    gravacoes = {**ex.GRAVACOES_ASSUNCAO, "mapear_riscos": [sem_heranca, ex.RISCOS_ASSUNCAO]}
    assert demo.executar(MotorGravado(gravacoes), "assuncao") == 0
    err = capsys.readouterr().err
    assert "→ mapear_riscos … recusada pela validação" in err
    assert "✗" in err and "herança" in err
    assert "→ mapear_riscos (tentativa 2) … ok" in err


def test_falha_da_ia_sem_repetir_para_com_codigo_1(terminal, capsys):
    _, extra = terminal
    extra["Repetir"] = "n"
    motor = FalhaNaPrimeira(MotorGravado(ex.GRAVACOES_ASSUNCAO), "mapear_riscos")
    with pytest.raises(SystemExit) as fim:
        demo.executar(motor, "assuncao")
    assert fim.value.code == 1
    assert "nada foi gravado" in capsys.readouterr().err


def test_sem_chave_sai_com_codigo_2(monkeypatch, capsys):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert demo.main(["--rito", "assuncao"]) == 2
    assert "ANTHROPIC_API_KEY" in capsys.readouterr().err
