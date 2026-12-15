"""As nove verificações de saúde (biblioteca §9).

Acervo íntegro não fabrica problema; acervo quebrado — como chega de uma importação — tem cada
problema apontado na verificação certa. Os acervos quebrados são montados aplicando deltas
diretamente, sem passar por `publicar`, que recusaria cada um deles.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest
from cenario import GP, INICIO, Relogio, montar, nova_versao

from prumo_motor.biblioteca.armazem import ArmazemMemoria
from prumo_motor.biblioteca.modelo import (
    Acervo,
    ClassificacaoImpacto,
    Conclusao,
    EstadoPendencia,
    Pendencia,
    RefVersao,
    Tema,
    TipoPendencia,
    Verificacao,
    Versao,
)
from prumo_motor.biblioteca.operacoes import (
    AvaliacaoDerivado,
    EncerramentoPendencia,
    NovaPendencia,
    NovaVersao,
    NovoArtefato,
    aplicar,
)
from prumo_motor.biblioteca.saude import TEMAS_POR_GATE, varrer
from prumo_motor.biblioteca.servico import Biblioteca
from prumo_motor.dominio.ritos import Gate

SLUG = "portal-cliente"


def _acervo() -> tuple[Acervo, Biblioteca, Relogio]:
    relogio = Relogio()
    bib = Biblioteca(ArmazemMemoria(), relogio)
    montar(bib, relogio)
    return bib.acervo(SLUG), bib, relogio


def _itens(acervo: Acervo, gate: Gate = Gate.G3, **kw: object) -> dict[Verificacao, tuple]:
    r = varrer(acervo, gate, INICIO, **kw)  # type: ignore[arg-type]
    return {i.verificacao: i.itens for i in r.verificacoes if not i.ok}


def _versao_solta(acervo: Acervo, id_: str, tipo: str, bases: tuple[RefVersao, ...]) -> Acervo:
    modelo = next(iter(acervo.artefatos.values())).ultima
    v = replace(modelo, id=id_, numero=1, tipo=tipo, bases=bases, precedencia=None)
    return aplicar(acervo, (NovoArtefato(id_, tipo), NovaVersao(v)))


def test_acervo_integro_e_confiavel_e_as_nove_rodam() -> None:
    acervo, _, _ = _acervo()
    r = varrer(acervo, Gate.G3, INICIO)
    assert [i.verificacao.ordem for i in r.verificacoes] == list(range(1, 10))
    assert all(i.ok for i in r.verificacoes)
    assert r.conclusao is Conclusao.CONFIAVEL
    assert r.vigentes == 6


def test_orfao_e_link_quebrado_comparam_catalogo_com_o_disco() -> None:
    acervo, _, _ = _acervo()
    caminhos = {v.caminho for a in acervo.artefatos.values() for v in a.versoes}
    some = "03-planejamento/2026-09-10_eap_v1.md"
    disco = (caminhos - {some}) | {"04-custos/planilha-solta.md"}
    itens = _itens(acervo, arquivos=disco)
    assert itens[Verificacao.ORFAO] == ("04-custos/planilha-solta.md",)
    assert itens[Verificacao.LINK_QUEBRADO] == (f"PLA-001 v1 → {some}",)
    assert varrer(acervo, Gate.G3, INICIO, arquivos=disco).conclusao is Conclusao.NAO_CONFIAVEL


def test_linhagem_fabricada_e_fon_ausente() -> None:
    acervo, _, _ = _acervo()
    acervo = _versao_solta(
        acervo,
        "CUS-002",
        "plano-custos",
        (RefVersao("PLA-001", 4), RefVersao("RIS-009", 1), RefVersao("FON-007", 1)),
    )
    itens = _itens(acervo)
    assert itens[Verificacao.VERSAO_INEXISTENTE] == (
        "CUS-002 v1 cita PLA-001 v4 — a última é PLA-001 v1",
        "CUS-002 v1 cita RIS-009 v1 — RIS-009 não está no catálogo",
    )
    assert itens[Verificacao.FON_AUSENTE] == ("CUS-002 v1 cita FON-007",)


def test_base_superada_some_quando_o_derivado_foi_avaliado_valido() -> None:
    _, bib, _ = _acervo()
    refs_ris, refs_cus = RefVersao("RIS-001", 1), RefVersao("CUS-001", 1)
    bib.publicar(
        SLUG,
        nova_versao(
            "PLA-001",
            (RefVersao("INI-001", 1),),
            impacto={
                "RIS-001": AvaliacaoDerivado(ClassificacaoImpacto.CONTINUA_VALIDO),
                "CUS-001": AvaliacaoDerivado(
                    ClassificacaoImpacto.PRECISA_REVISAO, GP, date(2026, 10, 1)
                ),
            },
        ),
    )
    itens = _itens(bib.acervo(SLUG))
    assert itens[Verificacao.BASE_SUPERADA] == (
        f"{refs_cus} apoia-se em PLA-001 v1 (vigente: PLA-001 v2)",
    )
    assert str(refs_ris) not in str(itens)


def test_duplicidade_e_tema_vazio() -> None:
    acervo, _, _ = _acervo()
    acervo = _versao_solta(acervo, "CUS-002", "linha-base-custos", (RefVersao("PLA-001", 1),))
    itens = _itens(acervo, Gate.G1Q)
    assert itens[Verificacao.DUPLICIDADE] == ("'linha-base-custos': CUS-001, CUS-002",)
    assert itens[Verificacao.TEMA_VAZIO] == ("02-qualificacao vazio — G1Q exige",)
    assert varrer(acervo, Gate.G1Q, INICIO).conclusao is Conclusao.COM_RESSALVAS


def test_g1_sem_nada_em_custos_e_o_exemplo_do_metodo() -> None:
    assert Tema.CUSTOS in TEMAS_POR_GATE[Gate.G1]


def _pendencia(numero: int, tipo: TipoPendencia) -> Pendencia:
    return Pendencia(
        numero=numero,
        tipo=tipo,
        descricao="Aditivo 2 citado e não localizado",
        por_que_importa="Mandato sem fonte",
        consequencia="Bloqueia alçada",
        dono=GP,
        prazo=date(2026, 9, 20),
        aberta_em=INICIO,
        caminho_esperado="99-fontes-externas/aditivo-2.pdf",
    )


def test_fonte_declarada_aberta_e_ressalva() -> None:
    acervo, _, _ = _acervo()
    acervo = aplicar(acervo, (NovaPendencia(_pendencia(1, TipoPendencia.FONTE_DECLARADA)),))
    r = varrer(acervo, Gate.G3, INICIO)
    [item] = r.item(Verificacao.FONTE_NUNCA_LOCALIZADA).itens
    assert "#1 Aditivo 2" in item and "99-fontes-externas/aditivo-2.pdf" in item
    assert r.conclusao is Conclusao.COM_RESSALVAS


def test_nao_reconstituivel_sem_gov_torna_o_acervo_nao_confiavel() -> None:
    acervo, _, _ = _acervo()
    acervo = aplicar(
        acervo,
        (
            NovaPendencia(_pendencia(1, TipoPendencia.LACUNA)),
            EncerramentoPendencia(1, EstadoPendencia.NAO_RECONSTITUIVEL, "GOV-099", INICIO),
        ),
    )
    r = varrer(acervo, Gate.G3, INICIO)
    assert r.item(Verificacao.SEM_DECISAO_GOV).itens
    assert r.conclusao is Conclusao.NAO_CONFIAVEL


def test_varredura_fica_registrada_no_historico() -> None:
    _, bib, _ = _acervo()
    r = bib.varrer(SLUG, Gate.G3, GP)
    acervo = bib.acervo(SLUG)
    assert acervo.ultima_varredura == r
    assert acervo.historico[-1].motivador == "acervo confiável — 0 de 9 verificações com itens"


def test_aplicar_nao_reescreve_versao_existente() -> None:
    acervo, _, _ = _acervo()
    v: Versao = acervo.artefatos["PLA-001"].ultima
    with pytest.raises(ValueError, match="sequenciais e imutáveis"):
        aplicar(acervo, (NovaVersao(v),))
