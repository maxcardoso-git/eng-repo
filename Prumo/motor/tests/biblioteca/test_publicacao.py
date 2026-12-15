"""Regras de publicação da biblioteca — rodam nos dois armazéns (memória e Postgres).

Cada teste cita a regra do método que protege: `comum/biblioteca-do-projeto.md` (§n),
`prumo-curador/SKILL.md` ("O que bloqueia") e a `CONSTITUICAO.md` (Art. n).
"""

from __future__ import annotations

from datetime import date

import pytest
from cenario import (
    GP,
    PATROCINADOR,
    SLUG,
    Relogio,
    contrato,
    montar,
    motivador,
    nova_versao,
    pedido,
)

from prumo_motor.biblioteca.modelo import (
    CategoriaMotivador,
    ClassificacaoImpacto,
    Estado,
    EstadoPendencia,
    Motivador,
    Ponteiro,
    Precedencia,
    RefVersao,
    Tema,
    TipoEvento,
    TipoPendencia,
)
from prumo_motor.biblioteca.operacoes import (
    PENDENTE_A_DESIGNAR,
    AvaliacaoDerivado,
    PedidoPendencia,
    Recusa,
)
from prumo_motor.biblioteca.servico import Biblioteca

VALIDO = AvaliacaoDerivado(ClassificacaoImpacto.CONTINUA_VALIDO)


def revisar(dono: str = "Bruno (custos)") -> AvaliacaoDerivado:
    return AvaliacaoDerivado(ClassificacaoImpacto.PRECISA_REVISAO, dono, date(2026, 10, 1))


def _violacoes(exc: pytest.ExceptionInfo[Recusa]) -> str:
    return " | ".join(exc.value.violacoes)


# --- §2 e §3: ID, nome datado, versões que convivem ---------------------------------------


def test_id_sequencial_por_tema_e_nome_com_data_de_inclusao(
    biblioteca: Biblioteca, relogio: Relogio
) -> None:
    refs = montar(biblioteca, relogio)
    assert [str(r) for r in (refs.fon, refs.ini, refs.pla, refs.cus)] == [
        "FON-001 v1",
        "INI-001 v1",
        "PLA-001 v1",
        "CUS-001 v1",
    ]
    acervo = biblioteca.acervo(SLUG)
    cus = acervo.artefato("CUS-001")
    assert cus is not None
    assert cus.ultima.caminho == "04-custos/2026-09-10_linha-base-custos_v1.md"
    segundo = biblioteca.publicar(
        SLUG, pedido("Plano de custos", Tema.CUSTOS, "plano-custos", (refs.pla,))
    )
    assert str(segundo.ref) == "CUS-002 v1"


def test_versao_nova_nasce_ao_lado_e_o_historico_registra_os_dois_eventos(
    biblioteca: Biblioteca, relogio: Relogio
) -> None:
    refs = montar(biblioteca, relogio)
    relogio.avancar(30)
    recibo = biblioteca.publicar(SLUG, nova_versao("CTL-001", (refs.cus,)))
    acervo = biblioteca.acervo(SLUG)
    ctl = acervo.artefato("CTL-001")
    assert ctl is not None
    assert [v.numero for v in ctl.versoes] == [1, 2]
    assert ctl.versoes[0].caminho == "07-controle-e-status/2026-09-15_status-2026-09-15_v1.md"
    assert recibo.caminho == "07-controle-e-status/2026-10-15_status-2026-09-15_v2.md"
    ultimos = [(e.tipo, e.id, e.versao) for e in acervo.historico[-2:]]
    assert ultimos == [
        (TipoEvento.REVISADO, "CTL-001", 2),
        (TipoEvento.SUPERADO, "CTL-001", 1),
    ]


def test_tema_e_tipo_nao_mudam_entre_versoes(biblioteca: Biblioteca, relogio: Relogio) -> None:
    refs = montar(biblioteca, relogio)
    with pytest.raises(Recusa, match="tema e tipo não mudam"):
        biblioteca.publicar(SLUG, nova_versao("CTL-001", (refs.cus,), tipo="outro-tipo"))


# --- §4 e §5: proveniência ---------------------------------------------------------------


@pytest.mark.parametrize("vago", ["atualização", "Atualizacao", "  revisão ", "ajustes"])
def test_motivador_atualizacao_nao_e_motivador(vago: str) -> None:
    with pytest.raises(ValueError, match="não é motivador"):
        Motivador(CategoriaMotivador.SOLICITACAO, vago)


def test_documentos_base_vazio_so_na_raiz_da_arvore(
    biblioteca: Biblioteca, relogio: Relogio
) -> None:
    montar(biblioteca, relogio)
    with pytest.raises(Recusa, match="documentos-base vazio fora da raiz"):
        biblioteca.publicar(SLUG, pedido("Cronograma", Tema.PLANEJAMENTO, "cronograma"))
    # termo de abertura, visão e fonte externa são raiz: publicam sem base
    visao = biblioteca.publicar(SLUG, pedido("Visão do produto", Tema.INICIACAO, "visao"))
    assert str(visao.ref) == "INI-002 v1"


def test_base_citada_precisa_existir_na_versao_citada(
    biblioteca: Biblioteca, relogio: Relogio
) -> None:
    montar(biblioteca, relogio)
    bases = (RefVersao("PLA-001", 7), RefVersao("CUS-009", 1), RefVersao("FON-004", 1))
    with pytest.raises(Recusa) as exc:
        biblioteca.publicar(SLUG, pedido("Cronograma", Tema.PLANEJAMENTO, "cronograma", bases))
    texto = _violacoes(exc)
    assert "PLA-001 v7 não existe" in texto and "linhagem fabricada" in texto
    assert "CUS-009 não está no catálogo" in texto
    assert "FON-004 citado como fonte e ausente" in texto


def test_documento_novo_nao_nasce_de_versao_superada(
    biblioteca: Biblioteca, relogio: Relogio
) -> None:
    refs = montar(biblioteca, relogio)
    biblioteca.publicar(SLUG, nova_versao("CTL-001", (refs.cus,)))
    with pytest.raises(Recusa, match="CTL-001 v1 está superada"):
        biblioteca.publicar(SLUG, pedido("Ata", Tema.GOVERNANCA, "ata-ccb-1", (refs.ctl,)))


def test_mesmo_artefato_duas_vezes_e_recusado(biblioteca: Biblioteca, relogio: Relogio) -> None:
    refs = montar(biblioteca, relogio)
    with pytest.raises(Recusa, match="já existe CUS-001 vigente do tipo 'linha-base-custos'"):
        biblioteca.publicar(
            SLUG, pedido("Outra linha de base", Tema.CUSTOS, "linha-base-custos", (refs.pla,))
        )


def test_recusa_traz_todas_as_violacoes_e_nao_grava_nada(
    biblioteca: Biblioteca, relogio: Relogio
) -> None:
    montar(biblioteca, relogio)
    antes = biblioteca.acervo(SLUG)
    with pytest.raises(Recusa) as exc:
        biblioteca.publicar(
            SLUG,
            pedido(
                "",
                Tema.QUALIFICACAO,
                "Especificação Funcional",
                (RefVersao("PLA-001", 9),),
                autor="prumo-qualificacao",
                conteudo="",
            ),
        )
    assert len(exc.value.violacoes) >= 5
    assert biblioteca.acervo(SLUG) == antes


# --- Curador, passo 4: varredura de derivados --------------------------------------------


def test_versao_nova_exige_classificar_cada_derivado(
    biblioteca: Biblioteca, relogio: Relogio
) -> None:
    refs = montar(biblioteca, relogio)
    assert biblioteca.derivados(SLUG, "PLA-001") == (refs.cus, refs.ris)
    with pytest.raises(Recusa, match="classifique CUS-001 v1, RIS-001 v1"):
        biblioteca.publicar(SLUG, nova_versao("PLA-001", (refs.ini,)))
    with pytest.raises(Recusa, match="exige dono e prazo"):
        biblioteca.publicar(
            SLUG,
            nova_versao(
                "PLA-001",
                (refs.ini,),
                impacto={
                    "RIS-001": VALIDO,
                    "CUS-001": AvaliacaoDerivado(ClassificacaoImpacto.PRECISA_REVISAO),
                },
            ),
        )
    recibo = biblioteca.publicar(
        SLUG,
        nova_versao("PLA-001", (refs.ini,), impacto={"RIS-001": VALIDO, "CUS-001": revisar()}),
    )
    assert recibo.derivados_a_revisar == (refs.cus,)
    acervo = biblioteca.acervo(SLUG)
    [p] = [p for p in acervo.pendencias if p.aberta]
    assert p.tipo is TipoPendencia.REVISAO and p.referencia == refs.cus
    assert p.dono == "Bruno (custos)" and p.prazo == date(2026, 10, 1)
    assert "CUS-001 v1 derivado de PLA-001 v1 (superada por PLA-001 v2)" in p.descricao
    avaliacoes = {(a.derivado, a.classificacao) for a in acervo.avaliacoes}
    assert avaliacoes == {
        (refs.ris, ClassificacaoImpacto.CONTINUA_VALIDO),
        (refs.cus, ClassificacaoImpacto.PRECISA_REVISAO),
    }
    impactos = [e for e in acervo.historico if e.tipo is TipoEvento.IMPACTO_AVALIADO]
    assert len(impactos) == 2


def test_avaliacao_sem_objeto_e_recusada(biblioteca: Biblioteca, relogio: Relogio) -> None:
    refs = montar(biblioteca, relogio)
    with pytest.raises(Recusa, match="CTL-001 não se apoia"):
        biblioteca.publicar(
            SLUG,
            nova_versao(
                "PLA-001",
                (refs.ini,),
                impacto={"RIS-001": VALIDO, "CUS-001": VALIDO, "CTL-001": VALIDO},
            ),
        )


# --- Art. 3: autoria e aprovação ---------------------------------------------------------


def test_quem_produz_nao_aprova(biblioteca: Biblioteca, relogio: Relogio) -> None:
    refs = montar(biblioteca, relogio)
    with pytest.raises(Recusa, match="quem produz não aprova"):
        biblioteca.aprovar(SLUG, "CUS-001", GP, solicitado_por=GP)
    biblioteca.aprovar(SLUG, "CUS-001", PATROCINADOR, solicitado_por=GP)
    acervo = biblioteca.acervo(SLUG)
    cus = acervo.artefato("CUS-001")
    assert cus is not None and cus.estado is Estado.APROVADO and cus.aprovador == PATROCINADOR
    # versão nova volta a rascunho: a aprovação era da v1, não do ID
    biblioteca.publicar(
        SLUG, nova_versao("CUS-001", (refs.pla, refs.ris), impacto={"CTL-001": VALIDO})
    )
    cus = biblioteca.acervo(SLUG).artefato("CUS-001")
    assert cus is not None and cus.estado is Estado.RASCUNHO and cus.aprovador is None
    assert cus.aprovacoes == {1: PATROCINADOR}


def test_escritorio_nao_e_autor_nem_aprovador_de_especificacao(
    biblioteca: Biblioteca, relogio: Relogio
) -> None:
    refs = montar(biblioteca, relogio)
    with pytest.raises(Recusa, match="o escritório não é autor"):
        biblioteca.publicar(
            SLUG,
            pedido(
                "Especificação funcional",
                Tema.QUALIFICACAO,
                "especificacao-funcional",
                (refs.pla,),
                autor="prumo-qualificacao",
            ),
        )
    moldura = biblioteca.publicar(
        SLUG,
        pedido(
            "Especificação funcional",
            Tema.QUALIFICACAO,
            "especificacao-funcional",
            (refs.pla,),
            autor=PENDENTE_A_DESIGNAR,
        ),
    )
    with pytest.raises(Recusa, match="não pode ser aprovado"):
        biblioteca.aprovar(SLUG, moldura.ref.id, PATROCINADOR, solicitado_por=GP)
    autorada = biblioteca.publicar(
        SLUG, nova_versao(moldura.ref.id, (refs.pla,), autor="Joana (negócio)")
    )
    with pytest.raises(Recusa, match="o escritório não aprova"):
        biblioteca.aprovar(SLUG, autorada.ref.id, "prumo-gates", solicitado_por=GP)
    biblioteca.aprovar(SLUG, autorada.ref.id, PATROCINADOR, solicitado_por=GP)


def test_aprovado_na_publicacao_exige_aprovador(biblioteca: Biblioteca, relogio: Relogio) -> None:
    refs = montar(biblioteca, relogio)
    with pytest.raises(Recusa, match="aprovado sem aprovador"):
        biblioteca.publicar(
            SLUG,
            pedido(
                "Plano de comunicações",
                Tema.PLANEJAMENTO,
                "plano-comunicacoes",
                (refs.pla,),
                estado=Estado.APROVADO,
            ),
        )


# --- §7: fontes externas -----------------------------------------------------------------


def test_fonte_externa_precisa_de_precedencia_e_de_conteudo_ou_ponteiro(
    biblioteca: Biblioteca, relogio: Relogio
) -> None:
    montar(biblioteca, relogio)
    with pytest.raises(Recusa) as exc:
        biblioteca.publicar(
            SLUG,
            pedido("E-mail do cliente", Tema.FONTES, "email-escopo", precedencia=None, conteudo=""),
        )
    assert "sem precedência" in _violacoes(exc) and "sem conteúdo e sem ponteiro" in _violacoes(exc)
    recibo = biblioteca.publicar(
        SLUG,
        pedido(
            "Política de segurança do cliente",
            Tema.FONTES,
            "politica-seguranca",
            precedencia=Precedencia.DADO_DE_SISTEMA,
            conteudo="",
            ponteiro=Ponteiro(
                "Confluence do cliente, espaço SEC",
                "Marta (TI do cliente)",
                date(2026, 9, 1),
                "Exige SSO e logs por 5 anos",
            ),
        ),
    )
    assert str(recibo.ref) == "FON-002 v1"
    assert biblioteca.acervo(SLUG).historico[-1].tipo is TipoEvento.IMPORTADO


def test_precedencia_so_em_fonte_externa(biblioteca: Biblioteca, relogio: Relogio) -> None:
    refs = montar(biblioteca, relogio)
    with pytest.raises(Recusa, match="campos de fonte externa"):
        biblioteca.publicar(
            SLUG,
            pedido(
                "Cronograma",
                Tema.PLANEJAMENTO,
                "cronograma",
                (refs.pla,),
                precedencia=Precedencia.PLANO,
            ),
        )


# --- Catálogo §4: pendências -------------------------------------------------------------


def _pendencia_fonte() -> PedidoPendencia:
    return PedidoPendencia(
        tipo=TipoPendencia.FONTE_DECLARADA,
        descricao="Aditivo 2 citado pelo cliente, não localizado",
        por_que_importa="Mandato sem fonte",
        consequencia="Bloqueia alçada e teto",
        dono=GP,
        prazo=date(2026, 9, 20),
        caminho_esperado="99-fontes-externas/aditivo-2.pdf",
    )


def test_fonte_declarada_so_sai_com_a_fonte_catalogada(
    biblioteca: Biblioteca, relogio: Relogio
) -> None:
    refs = montar(biblioteca, relogio)
    n = biblioteca.abrir_pendencia(SLUG, _pendencia_fonte())
    with pytest.raises(Recusa, match="se resolve com a fonte catalogada"):
        biblioteca.resolver_pendencia(SLUG, n, refs.pla)
    aditivo = biblioteca.publicar(
        SLUG,
        pedido(
            "Aditivo 2",
            Tema.FONTES,
            "aditivo-2",
            precedencia=Precedencia.CONTRATO,
            motivador=motivador(CategoriaMotivador.EXIGENCIA_CONTRATUAL, "aditivo localizado"),
        ),
    )
    biblioteca.resolver_pendencia(SLUG, n, aditivo.ref)
    p = biblioteca.acervo(SLUG).pendencia(n)
    assert p is not None and p.estado is EstadoPendencia.RESOLVIDA and p.resolucao == "FON-002 v1"
    with pytest.raises(Recusa, match="não está aberta"):
        biblioteca.resolver_pendencia(SLUG, n, aditivo.ref)


def test_nao_reconstituivel_so_com_decisao_gov_aprovada(
    biblioteca: Biblioteca, relogio: Relogio
) -> None:
    refs = montar(biblioteca, relogio)
    n = biblioteca.abrir_pendencia(SLUG, _pendencia_fonte())
    with pytest.raises(Recusa, match="exige decisão GOV catalogada"):
        biblioteca.encerrar_nao_reconstituivel(SLUG, n, "GOV-001")
    gov = biblioteca.publicar(
        SLUG,
        pedido(
            "Decisão: seguir sem o aditivo 2",
            Tema.GOVERNANCA,
            "decisao-aditivo-2",
            (refs.fon,),
            motivador=motivador(CategoriaMotivador.DECISAO, "DEC-04 do comitê"),
        ),
    )
    with pytest.raises(Recusa, match="decisão sem aprovação"):
        biblioteca.encerrar_nao_reconstituivel(SLUG, n, gov.ref.id)
    biblioteca.aprovar(SLUG, gov.ref.id, PATROCINADOR, solicitado_por=GP)
    biblioteca.encerrar_nao_reconstituivel(SLUG, n, gov.ref.id)
    p = biblioteca.acervo(SLUG).pendencia(n)
    assert p is not None and p.estado is EstadoPendencia.NAO_RECONSTITUIVEL


def test_pendencia_sem_dono_e_recusada(biblioteca: Biblioteca, relogio: Relogio) -> None:
    montar(biblioteca, relogio)
    sem_dono = PedidoPendencia(
        TipoPendencia.LACUNA,
        "04-custos vazio",
        "G1 não passa",
        "Nada é controlável",
        "  ",
        date(2026, 9, 30),
    )
    with pytest.raises(Recusa, match="sem dono"):
        biblioteca.abrir_pendencia(SLUG, sem_dono)


# --- Arquivar, superar, corrigir ---------------------------------------------------------


def test_arquivado_sai_de_circulacao_e_nao_recebe_versao(
    biblioteca: Biblioteca, relogio: Relogio
) -> None:
    refs = montar(biblioteca, relogio)
    with pytest.raises(Recusa, match="classifique CTL-001 v1"):
        biblioteca.arquivar(SLUG, "CUS-001", motivador(CategoriaMotivador.DECISAO, "DEC-09"), GP)
    biblioteca.arquivar(
        SLUG,
        "CUS-001",
        motivador(CategoriaMotivador.DECISAO, "DEC-09"),
        GP,
        impacto={"CTL-001": VALIDO},
    )
    with pytest.raises(Recusa, match="Arquivado: não recebe versão nova"):
        biblioteca.publicar(SLUG, nova_versao("CUS-001", (refs.pla, refs.ris)))


def test_superar_por_outro_resolve_duplicidade(biblioteca: Biblioteca, relogio: Relogio) -> None:
    refs = montar(biblioteca, relogio)
    nova = biblioteca.publicar(
        SLUG,
        pedido(
            "Linha de base consolidada", Tema.CUSTOS, "linha-base-consolidada", (refs.pla, refs.ris)
        ),
    )
    biblioteca.superar_por(
        SLUG,
        "CUS-001",
        nova.ref.id,
        motivador(CategoriaMotivador.DECISAO, "DEC-10"),
        GP,
        impacto={"CTL-001": revisar()},
    )
    cus = biblioteca.acervo(SLUG).artefato("CUS-001")
    assert cus is not None and cus.estado is Estado.SUPERADO and cus.superado_por == nova.ref


def test_historico_nao_se_edita_corrige_se(biblioteca: Biblioteca, relogio: Relogio) -> None:
    montar(biblioteca, relogio)
    with pytest.raises(Recusa, match="não há entrada"):
        biblioteca.corrigir(SLUG, date(2026, 1, 1), "PLA-001", "data errada", GP)
    antes = biblioteca.acervo(SLUG).historico
    biblioteca.corrigir(SLUG, date(2026, 9, 10), "PLA-001", "solicitante era o PMO", GP)
    depois = biblioteca.acervo(SLUG).historico
    assert depois[: len(antes)] == antes
    assert depois[-1].tipo is TipoEvento.CORRIGIDO


def test_recibo_traz_ultima_varredura(biblioteca: Biblioteca, relogio: Relogio) -> None:
    from prumo_motor.dominio.ritos import Gate

    refs = montar(biblioteca, relogio)
    biblioteca.varrer(SLUG, Gate.G1, GP)
    recibo = biblioteca.publicar(
        SLUG, pedido("Cronograma", Tema.PLANEJAMENTO, "cronograma", (refs.pla,))
    )
    assert recibo.ultima_varredura is not None


def test_fonte_contrato_e_raiz(biblioteca: Biblioteca) -> None:
    biblioteca.criar_projeto("outro", "Outro", GP)
    assert str(biblioteca.publicar("outro", contrato()).ref) == "FON-001 v1"
