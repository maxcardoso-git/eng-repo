"""Leitura dos arquivos entregues: o texto que existe, ou o motivo de não haver (sem OCR)."""

from __future__ import annotations

import hashlib
import io
import zipfile

import docx
import pytest
from pypdf import PdfWriter

from prumo_motor import arquivos
from prumo_motor.arquivos import ArquivoGrandeDemais, ler_arquivo

CONTRATO = "Contrato 112/2025\nValor global: R$ 2.700.000,00\nVigência até 30/06/2027"


def pdf(*paginas: str) -> bytes:
    """PDF digital mínimo, uma página por texto (página vazia = sem camada de texto)."""
    objetos = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [%s] /Count %d >>"
        % (" ".join(f"{4 + 2 * i} 0 R" for i in range(len(paginas))).encode(), len(paginas)),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
    ]
    for i, texto in enumerate(paginas):
        objetos.append(
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 3 0 R >> >> /Contents %d 0 R >>" % (5 + 2 * i)
        )
        ops = ["BT", "/F1 12 Tf", "14 TL", "72 720 Td"]
        for linha in texto.splitlines():
            linha = linha.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            ops.append(f"({linha}) Tj T*")
        stream = "\n".join([*ops, "ET"]).encode("cp1252") if texto else b""
        objetos.append(b"<< /Length %d >>\nstream\n%s\nendstream" % (len(stream), stream))
    saida = bytearray(b"%PDF-1.4\n")
    posicoes = []
    for k, obj in enumerate(objetos, start=1):
        posicoes.append(len(saida))
        saida += b"%d 0 obj\n%s\nendobj\n" % (k, obj)
    xref = len(saida)
    saida += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objetos) + 1)
    saida += b"".join(b"%010d 00000 n \n" % p for p in posicoes)
    saida += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (
        len(objetos) + 1,
        xref,
    )
    return bytes(saida)


def cifrado(dados: bytes, senha: str) -> bytes:
    w = PdfWriter(clone_from=io.BytesIO(dados))
    w.encrypt(user_password=senha, owner_password="dono-do-arquivo")
    saida = io.BytesIO()
    w.write(saida)
    return saida.getvalue()


def documento_word(*paragrafos: str, tabela: list[list[str]] | None = None) -> bytes:
    d = docx.Document()
    for p in paragrafos:
        d.add_paragraph(p)
    if tabela:
        t = d.add_table(rows=len(tabela), cols=len(tabela[0]))
        for i, linha in enumerate(tabela):
            for j, valor in enumerate(linha):
                t.cell(i, j).text = valor
    saida = io.BytesIO()
    d.save(saida)
    return saida.getvalue()


def zip_com(*nomes: str) -> bytes:
    saida = io.BytesIO()
    with zipfile.ZipFile(saida, "w") as z:
        for n in nomes:
            z.writestr(n, "<x/>")
    return saida.getvalue()


# --- PDF ----------------------------------------------------------------------------------------


def test_pdf_digital_sai_com_o_texto_e_a_identidade_do_arquivo():
    dados = pdf(CONTRATO, "Cláusula 4 — reajuste anual pelo IPCA, aplicado na data-base.")
    a = ler_arquivo("contrato.pdf", dados)
    assert a.legivel and a.tipo == "pdf" and a.paginas == 2 and a.motivo is None
    assert "R$ 2.700.000,00" in a.conteudo and "Cláusula 4 — reajuste" in a.conteudo
    assert a.sha256 == hashlib.sha256(dados).hexdigest() and a.tamanho == len(dados)
    assert not a.avisos


def test_pdf_digitalizado_e_encontrado_ilegivel_com_a_razao():
    a = ler_arquivo("ata.pdf", pdf("", ""))
    assert not a.legivel and a.conteudo is None and a.paginas == 2
    assert "sem camada de texto" in a.motivo and "sem OCR" in a.motivo


def test_pdf_com_uma_pagina_digitalizada_marca_a_pagina_e_avisa():
    a = ler_arquivo("misto.pdf", pdf(CONTRATO, "", CONTRATO))
    assert a.legivel and "[página 2 sem camada de texto — não lida]" in a.conteudo
    assert a.avisos == ("páginas sem camada de texto, não lidas: 2",)


def test_pdf_protegido_por_senha_e_ilegivel():
    a = ler_arquivo("protegido.pdf", cifrado(pdf(CONTRATO), "segredo"))
    assert not a.legivel and a.motivo == "PDF protegido por senha"


def test_pdf_com_senha_so_de_dono_abre_e_se_le():
    a = ler_arquivo("restrito.pdf", cifrado(pdf(CONTRATO), ""))
    assert a.legivel and "Vigência até 30/06/2027" in a.conteudo


def test_pdf_corrompido_e_ilegivel_com_o_erro():
    a = ler_arquivo("quebrado.pdf", b"%PDF-1.4\nnada aqui")
    assert not a.legivel and a.tipo == "pdf"
    assert a.motivo.startswith(("PDF corrompido", "PDF sem páginas"))


def test_pdf_acima_do_limite_de_paginas_pede_para_dividir(monkeypatch):
    monkeypatch.setattr(arquivos, "LIMITE_PAGINAS", 2)
    a = ler_arquivo("longo.pdf", pdf(CONTRATO, CONTRATO, CONTRATO))
    assert not a.legivel and "3 páginas" in a.motivo and "divida" in a.motivo


# --- DOCX ---------------------------------------------------------------------------------------


def test_docx_sai_com_paragrafos_e_tabelas_na_ordem():
    dados = documento_word(
        "Relatório de situação de outubro",
        "O módulo de cadastro está em produção.",
        tabela=[["Item", "Valor"], ["Realizado", "R$ 1.150.000,00"]],
    )
    a = ler_arquivo("relatorio.docx", dados)
    assert a.legivel and a.tipo == "docx" and a.paginas is None
    assert a.conteudo.index("Relatório") < a.conteudo.index("| Item | Valor |")
    assert "| Realizado | R$ 1.150.000,00 |" in a.conteudo


def test_docx_sem_texto_e_ilegivel():
    a = ler_arquivo("vazio.docx", documento_word())
    assert not a.legivel and "DOCX sem texto" in a.motivo


def test_docx_que_descomprime_demais_e_recusado(monkeypatch):
    monkeypatch.setattr(arquivos, "LIMITE_DOCX_DESCOMPRIMIDO", 100)
    a = ler_arquivo("bomba.docx", documento_word("texto"))
    assert not a.legivel and "acima do limite" in a.motivo


# --- texto e o que não se lê --------------------------------------------------------------------


def test_texto_utf8_com_bom_e_normalizado():
    dados = "﻿Ata da reunião\r\nDecisão: seguir\r\n\r\n\r\n\r\nFim".encode()
    a = ler_arquivo("ata.txt", dados)
    assert a.tipo == "texto" and a.conteudo == "Ata da reunião\nDecisão: seguir\n\nFim"


def test_texto_que_nao_e_utf8_e_lido_como_windows_1252_com_aviso():
    a = ler_arquivo("email.txt", "Aprovação do orçamento".encode("cp1252"))
    assert a.conteudo == "Aprovação do orçamento"
    assert a.avisos == ("codificação não é UTF-8; lido como Windows-1252",)


@pytest.mark.parametrize(
    ("nome", "dados", "motivo"),
    [
        ("foto.png", b"\x89PNG\r\n\x1a\n" + b"\x00" * 64, "imagem PNG: sem OCR"),
        ("scan.jpg", b"\xff\xd8\xff\xe0" + b"\x00" * 64, "imagem JPEG: sem OCR"),
        ("antigo.doc", b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 64, "Office antigo"),
        ("planilha.xlsx", zip_com("xl/workbook.xml"), "planilha XLSX"),
        ("pacote.zip", zip_com("leia.txt"), "arquivo ZIP"),
        ("binario.bin", b"\x01\x02\x00\x03" * 32, "formato binário"),
        ("vazio.txt", b"", "arquivo vazio"),
        ("branco.txt", b" \n\t\n", "arquivo vazio"),
    ],
)
def test_o_que_nao_se_le_volta_com_o_motivo(nome, dados, motivo):
    a = ler_arquivo(nome, dados)
    assert not a.legivel and a.conteudo is None and motivo in a.motivo


def test_tipo_vem_dos_bytes_nao_do_nome():
    assert ler_arquivo("contrato.txt", pdf(CONTRATO)).tipo == "pdf"
    assert ler_arquivo("foto.pdf", b"\x89PNG\r\n\x1a\n" + b"\x00" * 8).tipo == "outro"


def test_acima_do_limite_de_tamanho_nem_se_le(monkeypatch):
    monkeypatch.setattr(arquivos, "LIMITE_BYTES", 10)
    with pytest.raises(ArquivoGrandeDemais, match="acima do limite"):
        ler_arquivo("grande.txt", b"x" * 11)
