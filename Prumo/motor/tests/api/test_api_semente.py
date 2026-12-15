"""Semente da homologação: projeto fictício no banco e documentos fictícios para anexar."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy.engine import Engine

from prumo_motor.api import semente
from prumo_motor.api.registro import RegistroPostgres
from prumo_motor.arquivos import ler_arquivo
from prumo_motor.biblioteca.armazem import ArmazemMemoria
from prumo_motor.biblioteca.postgres import ArmazemPostgres
from prumo_motor.biblioteca.servico import Biblioteca
from prumo_motor.exemplos import ritos_de_entrada as entrada
from prumo_motor.exemplos import tela_exportacao as tela


def test_projeto_ficticio_entra_uma_vez():
    bib = Biblioteca(ArmazemMemoria())
    assert semente.semear_projeto(bib).startswith(f"{tela.SLUG}: criado")
    assert semente.semear_projeto(bib) == f"{tela.SLUG}: já existe — nada mudou"
    assert [p.slug for p in bib.projetos()] == [tela.SLUG]


def test_documentos_ficticios_se_deixam_ler_como_na_web(tmp_path: Path):
    gravados = semente.gravar_fontes(tmp_path)
    assuncao = tmp_path / "assuncao-portal-de-fornecedores"
    assert sorted(p.name for p in assuncao.iterdir()) == [
        "1-contrato-112-2025.txt",
        "2-aditivo-1-ao-contrato-112-2025.txt",
        "3-relatorio-de-situacao-de-outubro.txt",
        "pedido.txt",
    ]
    assert len(gravados) == len(entrada.ABERTURA.fontes) + len(entrada.ASSUNCAO.fontes) + 2
    for arquivo in gravados:
        lido = ler_arquivo(arquivo.name, arquivo.read_bytes())
        assert lido.legivel, arquivo
    pedido = (assuncao / "pedido.txt").read_text(encoding="utf-8")
    assert entrada.ASSUNCAO.pedido in pedido and "Planilha do financeiro" in pedido


def test_sem_banco_a_semente_nao_roda(monkeypatch, capsys):
    monkeypatch.delenv("PRUMO_BANCO_URL", raising=False)
    assert semente.main([]) == 2
    assert "PRUMO_BANCO_URL" in capsys.readouterr().err


def test_semente_no_postgres(postgres_limpo: Engine, monkeypatch, tmp_path: Path, capsys):
    monkeypatch.setenv("PRUMO_BANCO_URL", postgres_limpo.url.render_as_string(hide_password=False))
    assert semente.main(["--fontes", str(tmp_path)]) == 0
    assert semente.main([]) == 0
    saida = capsys.readouterr().out
    assert "criado" in saida and "já existe" in saida and "fonte fictícia:" in saida
    bib = Biblioteca(ArmazemPostgres(postgres_limpo))
    # termo, EAP, riscos, linha de base, contrato, status do mês 4 + status dos meses 1 a 3
    assert len(bib.acervo(tela.SLUG).vigentes()) == 10  # + a linha de base de cronograma
    assert "medições já registradas — nada mudou" in saida  # a segunda rodada não duplica
    medicoes = RegistroPostgres(postgres_limpo).medicoes()
    assert len(medicoes) == sum(len(p.meses) for p in semente.INDICADORES)
    assert {p.slug for p in bib.projetos()} == {p.slug for p in semente.INDICADORES}
    registro = RegistroPostgres(postgres_limpo)
    for p in semente.INDICADORES:
        assert {m.codigo for m in registro.marcos(p.slug)} == {m.codigo for m in p.marcos}
        assert [x.versao for x in registro.linhas_de_base(p.slug)] == [1]
