"""Markdown da biblioteca: conformidade com o texto do método e ida e volta sem perda.

Os testes de conformidade leem `comum/biblioteca-do-projeto.md` e os templates do curador. Se o
método mudar um campo, um prefixo ou uma verificação, o teste quebra antes do motor divergir.
"""

from __future__ import annotations

import re
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest
from cenario import GP, SLUG, Relogio, montar, montar_completo, pedido

from prumo_motor.biblioteca import markdown
from prumo_motor.biblioteca.armazem import ArmazemMemoria
from prumo_motor.biblioteca.markdown import (
    CAMPOS_PROVENIENCIA,
    VersaoAlterada,
    catalogo,
    exportar,
    historico,
    importar,
)
from prumo_motor.biblioteca.modelo import (
    Acervo,
    CategoriaMotivador,
    RefVersao,
    Tema,
    TipoEvento,
    Verificacao,
)
from prumo_motor.biblioteca.servico import Biblioteca
from prumo_motor.dominio.ritos import Gate

RAIZ = Path(__file__).resolve().parents[3]
BIBLIOTECA_MD = (RAIZ / "comum" / "biblioteca-do-projeto.md").read_text(encoding="utf-8")
TEMPLATE_CATALOGO = (RAIZ / "prumo-curador" / "templates" / "biblioteca-catalogo.md").read_text(
    encoding="utf-8"
)
TEMPLATE_HISTORICO = (RAIZ / "prumo-curador" / "templates" / "biblioteca-historico.md").read_text(
    encoding="utf-8"
)


def _secao(texto: str, titulo: str) -> list[str]:
    linhas = texto.splitlines()
    i = next(i for i, li in enumerate(linhas) if li.startswith(titulo))
    fim = next((j for j in range(i + 1, len(linhas)) if linhas[j].startswith("## ")), len(linhas))
    return linhas[i:fim]


def _colunas(linhas: list[str], primeira: str) -> list[str]:
    cab = next(li for li in linhas if li.startswith(f"| {primeira} |"))
    return [c.strip() for c in cab.strip("|").split("|")]


def _primeira_coluna(linhas: list[str], cabecalho: str) -> list[str]:
    i = next(i for i, li in enumerate(linhas) if li.startswith(f"| {cabecalho} |"))
    out = []
    for li in linhas[i + 2 :]:
        if not li.startswith("|"):
            break
        out.append(li.strip("|").split("|")[0].strip())
    return out


def _subsequencia(curta: list[str], longa: list[str]) -> bool:
    it = iter(longa)
    return all(c in it for c in curta)


# --- conformidade ------------------------------------------------------------------------


def test_cabecalho_traz_os_campos_do_metodo_na_ordem_do_metodo() -> None:
    exemplo = BIBLIOTECA_MD.split("<!-- BIBLIOTECA -->")[1].split("<!-- /BIBLIOTECA -->")[0]
    do_metodo = re.findall(r"^\| \*\*(.+?)\*\* \|", exemplo, flags=re.M)
    assert list(CAMPOS_PROVENIENCIA) == do_metodo
    relogio = Relogio()
    bib = Biblioteca(ArmazemMemoria(), relogio)
    montar(bib, relogio)
    acervo = bib.acervo(SLUG)
    cus = acervo.artefatos["CUS-001"]
    gerado = re.findall(
        r"^\| \*\*(.+?)\*\* \|", markdown.cabecalho(acervo, cus, cus.ultima), flags=re.M
    )
    assert gerado == do_metodo


def test_nome_de_arquivo_aceita_os_exemplos_do_metodo() -> None:
    exemplos = re.findall(r"`(\d{4}-\d{2}-\d{2}_[a-z0-9-]+_v\d+\.md)`", BIBLIOTECA_MD)
    assert len(exemplos) >= 3
    assert all(markdown._RE_NOME.match(e) for e in exemplos)


def test_prefixos_iguais_a_tabela_do_metodo() -> None:
    pares = re.findall(r"(\d\d-[a-z-]+) \| `([A-Z]{3})`", BIBLIOTECA_MD)
    assert {t: p for t, p in pares} == {t.value: t.prefixo for t in Tema}


def test_taxonomia_de_motivador_igual_a_do_metodo() -> None:
    linhas = _secao(BIBLIOTECA_MD, "## 5.")
    categorias = [c.strip("`") for c in _primeira_coluna(linhas, "Motivador")]
    assert categorias == [c.value for c in CategoriaMotivador]


def test_nove_verificacoes_iguais_as_do_metodo() -> None:
    linhas = _secao(BIBLIOTECA_MD, "## 9.")
    assert _primeira_coluna(linhas, "Verificação") == [v.texto for v in Verificacao]


def test_eventos_iguais_aos_do_template_do_historico() -> None:
    eventos = [e.strip("`") for e in _primeira_coluna(TEMPLATE_HISTORICO.splitlines(), "Evento")]
    assert eventos == [t.value for t in TipoEvento]


def test_catalogo_gerado_tem_as_secoes_e_colunas_do_template(tmp_path: Path) -> None:
    acervo = _acervo_completo()
    gerado = catalogo(acervo)
    titulos = [
        li
        for li in TEMPLATE_CATALOGO.splitlines()
        if li.startswith(("## ", "### ")) and "Tailoring" not in li
    ]
    for t in titulos:
        assert t in gerado, t
    for secao, primeira in (("## 1.", "ID"), ("## 2.", "ID"), ("## 4.", "#"), ("## 6.", "Tema")):
        do_template = _colunas(_secao(TEMPLATE_CATALOGO, secao), primeira)
        do_motor = _colunas(_secao(gerado, secao), primeira)
        assert _subsequencia(do_template, do_motor), (secao, do_template, do_motor)
    hist_template = _colunas(TEMPLATE_HISTORICO.splitlines(), "Data")
    assert _colunas(historico(acervo).splitlines(), "Data") == hist_template


# --- conteúdo gerado ---------------------------------------------------------------------


def test_cabecalho_da_linha_de_base_de_custos() -> None:
    relogio = Relogio()
    bib = Biblioteca(ArmazemMemoria(), relogio)
    montar(bib, relogio)
    acervo = bib.acervo(SLUG)
    cus = acervo.artefatos["CUS-001"]
    texto = markdown.cabecalho(acervo, cus, cus.ultima)
    assert "| **Documentos-base** | PLA-001 v1 (EAP), RIS-001 v1 (Registro de riscos) |" in texto
    assert "| **Substitui** | — |" in texto
    assert f"| **Autor / Aprovador** | {GP} / — |" in texto
    fon = acervo.artefatos["FON-001"]
    assert "| **Documentos-base** | — (fonte externa) |" in markdown.cabecalho(
        acervo, fon, fon.ultima
    )


def test_arvore_marca_base_compartilhada() -> None:
    relogio = Relogio()
    bib = Biblioteca(ArmazemMemoria(), relogio)
    montar(bib, relogio)
    texto = catalogo(bib.acervo(SLUG))
    arvore = texto.split("```text\n")[1].split("```")[0]
    assert arvore.splitlines()[0] == "FON-001 Contrato de prestação de serviços v1"
    assert "CUS-001 Linha de base de custos v1   (base compartilhada)" in arvore


# --- ida e volta -------------------------------------------------------------------------


def _acervo_completo() -> Acervo:
    relogio = Relogio()
    bib = Biblioteca(ArmazemMemoria(), relogio)
    montar_completo(bib, relogio)
    return bib.acervo(SLUG)


def test_ida_e_volta_nao_perde_nada(tmp_path: Path) -> None:
    acervo = _acervo_completo()
    raiz = exportar(acervo, tmp_path / "a")
    assert raiz.name == "biblioteca-portal-cliente"
    imp = importar(raiz)
    assert imp.achados == () and imp.soltos == ()
    volta = imp.acervo
    assert volta.projeto == acervo.projeto
    assert dict(volta.artefatos) == dict(acervo.artefatos)
    assert volta.historico == acervo.historico
    assert volta.avaliacoes == acervo.avaliacoes
    assert volta.pendencias == acervo.pendencias
    # varreduras não viajam; o resto gera os mesmos bytes
    outra = exportar(replace(volta, varreduras=acervo.varreduras), tmp_path / "b")
    for arq in sorted(raiz.rglob("*.md")):
        assert (outra / arq.relative_to(raiz)).read_bytes() == arq.read_bytes(), arq


def test_pasta_de_tema_so_nasce_com_o_primeiro_documento(tmp_path: Path) -> None:
    relogio = Relogio()
    bib = Biblioteca(ArmazemMemoria(), relogio)
    montar(bib, relogio)
    raiz = exportar(bib.acervo(SLUG), tmp_path)
    pastas = sorted(p.name for p in raiz.iterdir() if p.is_dir())
    assert pastas == [
        "01-iniciacao",
        "03-planejamento",
        "04-custos",
        "05-riscos",
        "07-controle-e-status",
        "99-fontes-externas",
    ]


def test_importacao_aponta_orfao_link_quebrado_e_solto(tmp_path: Path) -> None:
    relogio = Relogio()
    bib = Biblioteca(ArmazemMemoria(), relogio)
    montar(bib, relogio)
    raiz = exportar(bib.acervo(SLUG), tmp_path)
    (raiz / "03-planejamento" / "2026-09-10_eap_v1.md").unlink()
    (raiz / "04-custos" / "planilha-velha.md").write_text("# sem cabeçalho\n", encoding="utf-8")
    copia = (raiz / "05-riscos" / "2026-09-10_registro-riscos_v1.md").read_text(encoding="utf-8")
    (raiz / "05-riscos" / "2026-09-11_registro-riscos_v2.md").write_text(
        copia.replace("| **Versão** | v1 |", "| **Versão** | v2 |").replace(
            "| **Data de inclusão** | 2026-09-10 |", "| **Data de inclusão** | 2026-09-11 |"
        ),
        encoding="utf-8",
    )
    imp = importar(raiz)
    assert imp.soltos == ("04-custos/planilha-velha.md",)
    achados = "\n".join(imp.achados)
    assert f"{Verificacao.LINK_QUEBRADO.texto}: 03-planejamento/2026-09-10_eap_v1.md" in achados
    assert f"{Verificacao.ORFAO.texto}: 05-riscos/2026-09-11_registro-riscos_v2.md" in achados
    assert "RIS-001: catálogo aponta v1, a última no disco é v2" in achados


def test_exportar_nao_sobrescreve_versao_editada_a_mao(tmp_path: Path) -> None:
    relogio = Relogio()
    bib = Biblioteca(ArmazemMemoria(), relogio)
    montar(bib, relogio)
    raiz = exportar(bib.acervo(SLUG), tmp_path)
    alvo = raiz / "03-planejamento" / "2026-09-10_eap_v1.md"
    alvo.write_text(alvo.read_text(encoding="utf-8") + "\nlinha enfiada depois\n", encoding="utf-8")
    with pytest.raises(VersaoAlterada, match=re.escape("03-planejamento/2026-09-10_eap_v1.md")):
        exportar(bib.acervo(SLUG), tmp_path)


def test_importacao_carrega_no_armazem_e_continua_publicando(tmp_path: Path) -> None:
    relogio = Relogio()
    origem = Biblioteca(ArmazemMemoria(), relogio)
    refs = montar(origem, relogio)
    raiz = origem.exportar(SLUG, tmp_path)
    destino = Biblioteca(ArmazemMemoria(), relogio)
    destino.importar(raiz)
    assert destino.acervo(SLUG).artefatos == origem.acervo(SLUG).artefatos
    recibo = destino.publicar(
        SLUG, pedido("Cronograma", Tema.PLANEJAMENTO, "cronograma", (refs.pla,))
    )
    assert recibo.ref == RefVersao("PLA-002", 1)


# --- migração da era do plugin -----------------------------------------------------------


def _cabecalho_manual(id_: str, v: int, data: str, motivador_: str, substitui: str) -> str:
    return f"""<!-- BIBLIOTECA -->
| Campo | Valor |
|---|---|
| **ID** | {id_} |
| **Documento** | Termo de abertura |
| **Tema** | 01-iniciacao |
| **Versão** | v{v} |
| **Data de inclusão** | {data} |
| **Motivador** | {motivador_} |
| **Documentos-base** | FON-001 v1 (contrato) |
| **Substitui** | {substitui} |
| **Gate** | G0 |
| **Autor / Aprovador** | Ana Souza / Carlos Lima |
| **Classificação** | Confidencial — cliente |
<!-- /BIBLIOTECA -->

# Termo de abertura

Objetivo, patrocinador e restrições.
"""


def test_importa_biblioteca_escrita_pelo_plugin_a_partir_dos_templates(tmp_path: Path) -> None:
    """A biblioteca que o plugin produzia segue os templates à risca, placeholders incluídos.

    A importação não pode quebrar nem inventar: o que não dá para ler vira achado.
    """
    raiz = tmp_path / "biblioteca-portal"
    (raiz / "01-iniciacao").mkdir(parents=True)
    (raiz / "03-planejamento").mkdir()
    catalogo_plugin = (
        TEMPLATE_CATALOGO.replace("[Projeto]", "Portal")
        .replace("| Projeto | [Nome] |", "| Projeto | Portal |")
        .replace("| Curador (GP) | [Nome] |", "| Curador (GP) | Ana Souza |")
        .replace("| Criada em | [AAAA-MM-DD] |", "| Criada em | 2026-08-20 |")
        .replace("./biblioteca-<slug>/", "./biblioteca-portal/")
    )
    (raiz / "CATALOGO.md").write_text(catalogo_plugin, encoding="utf-8")
    (raiz / "HISTORICO.md").write_text(
        TEMPLATE_HISTORICO.replace("[Projeto]", "Portal"), encoding="utf-8"
    )
    (raiz / "01-iniciacao" / "2026-08-20_termo-abertura_v1.md").write_text(
        _cabecalho_manual(
            "INI-001", 1, "2026-08-20", "Solicitação — abertura do projeto pelo patrocinador", "—"
        ),
        encoding="utf-8",
    )
    (raiz / "01-iniciacao" / "2026-09-12_termo-abertura_v2.md").write_text(
        _cabecalho_manual(
            "INI-001",
            2,
            "2026-09-12",
            "Decisão DEC-03 (ajuste de escopo contratual)",
            "INI-001 v1 (2026-08-20)",
        ),
        encoding="utf-8",
    )
    (raiz / "03-planejamento" / "anotacoes.md").write_text("# rascunho solto\n", "utf-8")

    imp = importar(raiz)

    assert imp.acervo.projeto.slug == "portal"
    assert imp.soltos == ("03-planejamento/anotacoes.md",)
    ini = imp.acervo.artefatos["INI-001"]
    assert [v.numero for v in ini.versoes] == [1, 2]
    assert ini.estado.value == "Aprovado" and ini.aprovacoes == {1: "Carlos Lima", 2: "Carlos Lima"}
    assert str(ini.ultima.motivador) == "Decisão — DEC-03 (ajuste de escopo contratual)"
    achados = "\n".join(imp.achados)
    assert achados.count("sem dono ou prazo — não importada") == 3
    assert "evento SUBSTITUÍDO lido como REVISADO" in achados
    assert [e.tipo for e in imp.acervo.historico] == [
        TipoEvento.CRIADO,
        TipoEvento.REVISADO,
        TipoEvento.SUPERADO,
    ]
    # carregada no armazém, a varredura aponta o contrato que nunca entrou na biblioteca
    relogio = Relogio(date(2026, 9, 20))
    bib = Biblioteca(ArmazemMemoria(), relogio)
    bib.importar(raiz)
    r = bib.varrer("portal", Gate.G0, "Ana Souza")
    assert r.item(Verificacao.FON_AUSENTE).itens == (
        "INI-001 v1 cita FON-001",
        "INI-001 v2 cita FON-001",
    )
    assert r.conclusao.value == "não confiável"
