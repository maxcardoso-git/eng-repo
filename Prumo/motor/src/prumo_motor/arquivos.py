"""Leitura dos arquivos entregues como fonte: texto, PDF digital e DOCX.

"Dizer que tem não é ter" — e ter sem conseguir ler é **encontrado, ilegível**, com a razão
declarada (prumo-orquestrador). Este módulo não adivinha: extrai o texto que o arquivo tem ou
devolve o motivo de não ter. Não há OCR: PDF digitalizado e imagem voltam ilegíveis, e quem
entregou traz a versão legível.

O que se lê é decidido pelos bytes, não pela extensão do nome.
"""

from __future__ import annotations

import hashlib
import io
import re
import unicodedata
import zipfile
from dataclasses import dataclass
from typing import Literal

LIMITE_BYTES = 20 * 1024 * 1024
LIMITE_PAGINAS = 300
LIMITE_DOCX_DESCOMPRIMIDO = 50 * 1024 * 1024
MINIMO_POR_PAGINA = 20
"""Caracteres visíveis abaixo dos quais a página do PDF conta como sem camada de texto."""
MAXIMO_ILEGIVEIS = 0.10
"""Fração de caracteres que não se decodificam acima da qual o texto extraído não vale."""

Tipo = Literal["texto", "pdf", "docx", "outro"]

_ASSINATURAS: tuple[tuple[bytes, str], ...] = (
    (b"\x89PNG\r\n\x1a\n", "imagem PNG"),
    (b"\xff\xd8\xff", "imagem JPEG"),
    (b"GIF8", "imagem GIF"),
    (b"II*\x00", "imagem TIFF"),
    (b"MM\x00*", "imagem TIFF"),
    (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1", "Office antigo (DOC/XLS) ou Office protegido por senha"),
)


class ArquivoGrandeDemais(ValueError):
    """Acima do limite: nem se tenta ler. A API devolve 413 e não guarda nada."""


@dataclass(frozen=True)
class ArquivoLido:
    nome_arquivo: str
    tipo: Tipo
    sha256: str
    tamanho: int
    conteudo: str | None
    """O texto extraído; None quando ilegível."""
    motivo: str | None
    """Por que não se lê; None quando legível."""
    paginas: int | None = None
    avisos: tuple[str, ...] = ()
    """O que foi lido com ressalva — página sem texto, codificação que não é UTF-8."""

    @property
    def legivel(self) -> bool:
        return self.conteudo is not None


def ler_arquivo(nome_arquivo: str, dados: bytes) -> ArquivoLido:
    """Lê o arquivo entregue. Nunca levanta por causa do conteúdo: o que não se lê volta com
    motivo. Só o tamanho acima do limite levanta (ArquivoGrandeDemais)."""
    if len(dados) > LIMITE_BYTES:
        raise ArquivoGrandeDemais(
            f"{nome_arquivo}: {len(dados)} bytes, acima do limite de {LIMITE_BYTES} bytes"
        )
    base = {
        "nome_arquivo": nome_arquivo,
        "sha256": hashlib.sha256(dados).hexdigest(),
        "tamanho": len(dados),
    }
    tipo, conteudo, motivo, paginas, avisos = _ler(dados)
    if conteudo is not None:
        conteudo = _limpar(conteudo)
        if not conteudo:
            conteudo, motivo = None, "arquivo sem texto (vazio)"
    return ArquivoLido(
        **base,
        tipo=tipo,
        conteudo=conteudo,
        motivo=motivo,
        paginas=paginas,
        avisos=tuple(avisos),
    )


_Leitura = tuple[Tipo, str | None, str | None, int | None, list[str]]


def _ler(dados: bytes) -> _Leitura:
    if not dados.strip():
        return "outro", None, "arquivo vazio", None, []
    if dados.startswith(b"%PDF-"):
        return _ler_pdf(dados)
    if dados.startswith(b"PK"):
        return _ler_zip(dados)
    for assinatura, formato in _ASSINATURAS:
        if dados.startswith(assinatura):
            return "outro", None, _sem_suporte(formato), None, []
    return _ler_texto(dados)


def _sem_suporte(formato: str) -> str:
    if formato.startswith("imagem"):
        return (
            f"{formato}: sem OCR, nada foi extraído — traga a versão em texto, PDF digital ou DOCX"
        )
    return f"{formato}: formato não lido — converta para PDF digital ou DOCX"


def _ler_pdf(dados: bytes) -> _Leitura:
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError

    try:
        leitor = PdfReader(io.BytesIO(dados))
        if leitor.is_encrypted and not leitor.decrypt(""):
            return "pdf", None, "PDF protegido por senha", None, []
        paginas = list(leitor.pages)
    except (PdfReadError, ValueError, KeyError, TypeError, NotImplementedError) as erro:
        return "pdf", None, f"PDF corrompido ou fora do padrão ({_curto(erro)})", None, []
    n = len(paginas)
    if n == 0:
        return "pdf", None, "PDF sem páginas", 0, []
    if n > LIMITE_PAGINAS:
        motivo = f"PDF com {n} páginas, acima do limite de {LIMITE_PAGINAS} — divida o arquivo"
        return "pdf", None, motivo, n, []
    partes: list[str] = []
    sem_texto: list[int] = []
    for i, pagina in enumerate(paginas, start=1):
        try:
            texto = pagina.extract_text() or ""
        except Exception as erro:  # a extração de uma página não derruba a leitura do resto
            sem_texto.append(i)
            partes.append(f"[página {i}: texto não extraído ({_curto(erro)})]")
            continue
        if len(_visiveis(texto)) < MINIMO_POR_PAGINA:
            sem_texto.append(i)
            partes.append(f"[página {i} sem camada de texto — não lida]")
        else:
            partes.append(texto)
    if len(sem_texto) == n:
        motivo = "PDF sem camada de texto (provavelmente digitalizado); sem OCR, nada foi extraído"
        return "pdf", None, motivo, n, []
    conteudo = "\n\n".join(partes)
    if _fracao_ilegivel(conteudo) > MAXIMO_ILEGIVEIS:
        motivo = "texto do PDF não se decodifica (fonte sem mapa de caracteres)"
        return "pdf", None, motivo, n, []
    avisos = [f"páginas sem camada de texto, não lidas: {_lista(sem_texto)}"] if sem_texto else []
    return "pdf", conteudo, None, n, avisos


def _ler_zip(dados: bytes) -> _Leitura:
    try:
        with zipfile.ZipFile(io.BytesIO(dados)) as z:
            nomes = set(z.namelist())
            descomprimido = sum(i.file_size for i in z.infolist())
    except zipfile.BadZipFile:
        return "outro", None, "arquivo compactado corrompido", None, []
    if "word/document.xml" not in nomes:
        formato = (
            "planilha XLSX"
            if "xl/workbook.xml" in nomes
            else "apresentação PPTX"
            if "ppt/presentation.xml" in nomes
            else "arquivo ZIP"
        )
        return "outro", None, _sem_suporte(formato), None, []
    if descomprimido > LIMITE_DOCX_DESCOMPRIMIDO:
        motivo = f"DOCX que descomprime para {descomprimido} bytes, acima do limite"
        return "docx", None, motivo, None, []
    return _ler_docx(dados)


def _ler_docx(dados: bytes) -> _Leitura:
    import docx
    from docx.table import Table

    try:
        documento = docx.Document(io.BytesIO(dados))
    except Exception as erro:  # python-docx não tem exceção própria para arquivo fora do padrão
        return "docx", None, f"DOCX corrompido ou fora do padrão ({_curto(erro)})", None, []
    partes: list[str] = []
    for bloco in documento.iter_inner_content():
        if isinstance(bloco, Table):
            partes.append(_tabela(bloco))
        else:
            partes.append(bloco.text)
    conteudo = "\n".join(partes)
    if not conteudo.strip():
        return "docx", None, "DOCX sem texto (só imagens, ou vazio)", None, []
    return "docx", conteudo, None, None, []


def _tabela(tabela: object) -> str:
    linhas = []
    for linha in tabela.rows:  # type: ignore[attr-defined]
        celulas = [" ".join(c.text.split()) for c in linha.cells]
        linhas.append("| " + " | ".join(celulas) + " |")
    return "\n".join(linhas)


def _ler_texto(dados: bytes) -> _Leitura:
    if b"\x00" in dados[:8192] and not dados.startswith((b"\xff\xfe", b"\xfe\xff")):
        return "outro", None, "formato binário não reconhecido", None, []
    if dados.startswith((b"\xff\xfe", b"\xfe\xff")):
        try:
            return "texto", dados.decode("utf-16"), None, None, []
        except UnicodeDecodeError:
            return "outro", None, "texto UTF-16 inválido", None, []
    try:
        return "texto", dados.decode("utf-8-sig"), None, None, []
    except UnicodeDecodeError:
        pass
    texto = dados.decode("cp1252", errors="replace")
    if _fracao_ilegivel(texto) > MAXIMO_ILEGIVEIS:
        return "outro", None, "formato binário não reconhecido", None, []
    return "texto", texto, None, None, ["codificação não é UTF-8; lido como Windows-1252"]


def _limpar(texto: str) -> str:
    texto = unicodedata.normalize("NFC", texto).replace("\r\n", "\n").replace("\r", "\n")
    texto = "\n".join(linha.rstrip() for linha in texto.split("\n"))
    return re.sub(r"\n{3,}", "\n\n", texto).strip()


def _visiveis(texto: str) -> str:
    return "".join(c for c in texto if not c.isspace())


def _fracao_ilegivel(texto: str) -> float:
    visiveis = _visiveis(texto)
    if not visiveis:
        return 0.0
    ruins = sum(1 for c in visiveis if c == "�" or unicodedata.category(c) in ("Cc", "Co", "Cn"))
    return ruins / len(visiveis)


def _lista(numeros: list[int]) -> str:
    return ", ".join(str(n) for n in numeros)


def _curto(erro: Exception) -> str:
    texto = str(erro).strip() or type(erro).__name__
    return texto if len(texto) <= 120 else texto[:117] + "..."
