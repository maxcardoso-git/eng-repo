"""Rito Pedido fora da base, ponta a ponta, com a IA gravada.

Critério de pronto da F3 (ARQUITETURA.md §5): o exemplo "só mais essa tela"
(`comum/exemplos-preenchidos.md` §4) sai com a mesma classificação, alternativas e veredito.
"""

from __future__ import annotations

from typing import Any

import pytest

from prumo_motor.biblioteca.modelo import Estado, RefVersao, Tema
from prumo_motor.biblioteca.servico import Biblioteca
from prumo_motor.exemplos import tela_exportacao as ex
from prumo_motor.grafos.comum import marcador
from prumo_motor.grafos.esquemas import ConsultaBase
from prumo_motor.grafos.pedido_fora_da_base import (
    EntradaRecusada,
    PedidoForaDaBase,
    RitoNaoAguarda,
    Situacao,
)
from prumo_motor.ia.adaptador import IA, FalhaIA
from prumo_motor.ia.gravado import MotorGravado

MUDANCA = "mudança de linha de base"
DECISAO_D = {"escolha": "D", "quem": ex.PATROCINADOR, "papel": "patrocinador, presidente do CCB"}


def _iniciar(rito: PedidoForaDaBase, refs: dict[str, str], **kw: Any) -> Situacao:
    kw.setdefault("estimativa", ex.ESTIMATIVA)
    kw.setdefault("contexto", ex.contexto(refs))
    return rito.iniciar(ex.SLUG, ex.PEDIDO, ex.SOLICITANTE, **kw)


def _artefato(bib: Biblioteca, ref: str):
    a = bib.acervo(ex.SLUG).artefato(RefVersao.ler(ref).id)
    assert a is not None
    return a


# --- o exemplo de referência -----------------------------------------------------------------


def test_so_mais_essa_tela_sai_como_no_exemplo(bib, refs, montar_rito):
    rito, motor = montar_rito(bib)
    s = _iniciar(rito, refs)

    # Para no portão, com a análise publicada e a resposta no contrato.
    assert s.aguardando == "decisao"
    c = s.estado["classificacao"]
    assert c["caixa"] == "mudança de linha de base"  # não é contingência: sem risco correspondente
    assert c["farol"] == "🔴"
    assert c["recomendacao_nome"] == "SEGURAR"
    assert c["custo_total"]["valor"] == pytest.approx(56_400)  # 42.000 + EMV 14.400
    assert c["idc"] == pytest.approx(0.861, abs=5e-4)
    assert c["idc_sustentado"] and not c["cabe_no_vp"]
    [r21] = s.estado["riscos_novos"]
    assert (r21["p"], r21["impacto"], r21["emv"]) == pytest.approx((0.40, 36_000, 14_400))

    alt = s.estado["alternativas"]
    assert [a["letra"] for a in alt["alternativas"]] == ["A", "B", "C", "D"]
    assert (alt["recomendada"], alt["continuidade"]) == ("D", "B")
    assert s.pergunta["opcoes"] == ["A", "B", "C", "D"]

    # A IA leu os documentos da biblioteca, não um resumo.
    [consulta] = motor.chamadas("consultar_base")
    assert "1.3.2 | Relatório de atendimentos" in consulta.pedido
    assert "prumo-custos" in consulta.contexto and "CONSTITUICAO.md" in consulta.contexto
    assert [c["no"] for c in s.estado["chamadas"]] == [
        "ler_pedido",
        "consultar_base",
        "mapear_riscos",
        "alternativas",
    ]

    # Publicado: análise (CUS) sobre as bases citadas e os riscos novos (RIS), em revisão.
    pub = s.estado["publicados"]
    analise, riscos_ = _artefato(bib, pub["analise"]), _artefato(bib, pub["riscos"])
    assert (analise.tema, riscos_.tema) == (Tema.CUSTOS, Tema.RISCOS)
    assert analise.estado is Estado.EM_REVISAO and analise.ultima.autor == "prumo-custos"
    bases = {str(b) for b in analise.ultima.bases}
    citadas = {refs["eap"], refs["registro_riscos"], refs["linha_de_base"], refs["status"]}
    assert bases == citadas | {pub["riscos"]}
    assert (
        "R$ 56.400" in analise.ultima.conteudo
        and marcador("rito-1", "analise") in analise.ultima.conteudo
    )
    assert "| ler_pedido | prumo-orquestrador | gravado |" in analise.ultima.conteudo

    resposta = s.resposta
    assert resposta.startswith("## Entendi assim")
    assert "**Classificação: 🔴**" in resposta
    assert "## Decisão que você precisa tomar" in resposta
    assert (
        resposta.rstrip()
        .splitlines()[-1]
        .startswith("Biblioteca: ✓ cabeçalho ✓ catálogo ✓ histórico ✓ derivados")
    )

    # Decide quem tem alçada; a ata nominal fecha o rito.
    s = rito.retomar("rito-1", DECISAO_D)
    assert s.concluido and s.aguardando is None
    ata = _artefato(bib, s.estado["ata"])
    assert ata.tema is Tema.GOVERNANCA and ata.estado is Estado.APROVADO
    assert ata.aprovador == ex.PATROCINADOR and ata.ultima.autor == "prumo-gates"
    assert {str(b) for b in ata.ultima.bases} == {pub["analise"], pub["riscos"]}
    assert "| DEC-01 | D — Workaround operacional" in ata.ultima.conteudo
    assert "contrária" not in ata.ultima.conteudo
    assert s.estado["contraria"] is False
    assert f"Decisão registrada em **{s.estado['ata']}**" in s.resposta


def test_rito_publicado_passa_na_exportacao_e_na_varredura(bib_memoria, montar_rito, tmp_path):
    from prumo_motor.biblioteca.modelo import Conclusao
    from prumo_motor.dominio.ritos import Gate

    refs = ex.montar_projeto(bib_memoria)
    rito, _ = montar_rito(bib_memoria)
    _iniciar(rito, refs)
    rito.retomar("rito-1", DECISAO_D)
    destino = bib_memoria.exportar(ex.SLUG, tmp_path)
    nomes = {p.name for p in destino.rglob("*.md")}
    assert any("analise-pedido-tela-de-exportacao-em-csv_v1" in n for n in nomes)
    assert any("ata-decisao-pedido-tela-de-exportacao-em-csv_v1" in n for n in nomes)
    resultado = bib_memoria.varrer(ex.SLUG, Gate.G3, ex.GP)
    assert resultado.conclusao is not Conclusao.NAO_CONFIAVEL, resultado


# --- estimativa: de quem executa, nunca do escritório ----------------------------------------


def test_sem_estimativa_entrega_moldura_e_espera(bib, refs, montar_rito):
    rito, _ = montar_rito(bib)
    antes = {a.id for a in bib.acervo(ex.SLUG).todos()}
    s = _iniciar(rito, refs, estimativa=None)

    assert s.aguardando == "estimativa"
    assert "🔴 insuficiente" in s.resposta and "Ana Souza" in s.pergunta["lacuna"]
    assert "✗ cabeçalho" in s.resposta  # o rodapé não mente
    assert {a.id for a in bib.acervo(ex.SLUG).todos()} == antes  # nada publicado

    s = rito.retomar("rito-1", {"valor": 0, "base": " ", "quem": "prumo-custos"})
    assert s.aguardando == "estimativa"
    problemas = " ".join(s.pergunta["problemas"])
    assert "valor" in problemas and "base" in problemas and "escritório" in problemas
    assert "Resposta anterior recusada" in s.resposta

    s = rito.retomar("rito-1", ex.ESTIMATIVA.model_dump())
    assert s.aguardando == "decisao"
    assert s.estado["classificacao"]["custo_total"]["valor"] == pytest.approx(56_400)


# --- Art. 7: solução embutida passa pela resolução --------------------------------------------


def test_solucao_embutida_passa_pela_resolucao(bib, refs, montar_rito):
    rito, motor = montar_rito(bib, ler_pedido=ex.LEITURA_COM_SOLUCAO)
    s = _iniciar(rito, refs)

    assert len(motor.chamadas("enquadrar")) == 1
    assert "prumo-resolucao" in motor.chamadas("enquadrar")[0].contexto
    pub = s.estado["publicados"]
    dia = _artefato(bib, pub["enquadramento"])
    assert dia.tema is Tema.DIAGNOSTICOS
    assert "Descartada (registrada — ela volta)" in dia.ultima.conteudo
    assert pub["enquadramento"] in {str(b) for b in _artefato(bib, pub["analise"]).ultima.bases}
    assert "prumo-resolucao → prumo-custos" in s.resposta
    assert "Enquadramento adotado" in motor.chamadas("alternativas")[0].pedido


# --- Art. 1: o que a IA diz que está no documento, o código confere ---------------------------


def test_trecho_inventado_da_eap_e_descartado(bib, refs, montar_rito):
    inventada = ConsultaBase(
        consta_na_linha_de_base=True,
        item_da_eap="1.7",
        trecho_da_eap="| 1.7 | Exportação de dados em CSV | RF-19 |",
        justificativa="há pacote de exportação",
    )
    rito, _ = montar_rito(bib, consultar_base=inventada)
    s = _iniciar(rito, refs)

    assert s.estado["consulta_base"]["na_linha_de_base"] is False
    assert s.estado["classificacao"]["caixa"] == "mudança de linha de base"
    [achado] = [a for a in s.estado["achados"] if a["origem"] == "consultar_base"]
    assert "não está em PLA-001 v1" in achado["descricao"]
    assert achado["dono"] == ex.GP
    assert "### Achados" in s.resposta


def test_trecho_real_da_eap_classifica_na_linha_de_base(bib, refs, montar_rito):
    real = ConsultaBase(
        consta_na_linha_de_base=True,
        item_da_eap="1.3.2",
        # Espaçamento e caixa diferentes do documento: a conferência ignora a forma.
        trecho_da_eap="1.3.2 |  relatório de atendimentos (tela de consulta com filtros)",
        justificativa="a tela de consulta cobre a extração",
    )
    rito, _ = montar_rito(bib, consultar_base=real)
    s = _iniciar(rito, refs)

    c = s.estado["classificacao"]
    assert c["caixa"] == "linha de base"
    assert c["farol"] == "🔴"  # não cabe no VP e o IDC bloqueia: segurar mesmo assim
    assert not [a for a in s.estado["achados"] if a["origem"] == "consultar_base"]


@pytest.mark.parametrize(
    ("risco", "trecho", "caixa"),
    [
        ("R-12", "| R-12 | Massa de dados de homologação incompleta", "contingência"),
        ("R-12", "| R-07 | Política de rate limit do gateway não definida", MUDANCA),
        ("R-99", "| R-99 | Exportação sem regra de LGPD", MUDANCA),
    ],
)
def test_risco_correspondente_so_vale_com_a_linha_do_registro(
    bib_memoria, montar_rito, risco, trecho, caixa
):
    refs = ex.montar_projeto(bib_memoria)
    consulta = ConsultaBase(
        consta_na_linha_de_base=False,
        risco_correspondente=risco,
        trecho_do_registro=trecho,
        justificativa="materializa risco do registro",
    )
    rito, _ = montar_rito(bib_memoria, consultar_base=consulta)
    s = _iniciar(rito, refs)
    assert s.estado["classificacao"]["caixa"] == caixa


# --- limiares: default vale, e o veredito diz que é default ------------------------------------


def test_sem_calibracao_t_e_default_e_o_rodape_diz(bib_memoria, montar_rito):
    refs = ex.montar_projeto(bib_memoria)
    rito, motor = montar_rito(bib_memoria)
    s = _iniciar(rito, refs, contexto=ex.contexto(refs, calibrado=False))

    t = s.estado["classificacao"]["limite_t"]
    assert t["valor"] == pytest.approx(200_000)
    assert "default do framework" in t["notas"][0]
    assert "Limiares: defaults do framework" in s.resposta
    assert "2 ≈ R$ 36.000" in motor.chamadas("mapear_riscos")[0].pedido


def test_base_nao_aprovada_vira_achado(bib_memoria, montar_rito):
    refs = ex.montar_projeto(bib_memoria, aprovar=False)
    rito, _ = montar_rito(bib_memoria)
    s = _iniciar(rito, refs)
    origem = [a["descricao"] for a in s.estado["achados"] if a["origem"] == "iniciar"]
    assert len(origem) == 2  # EAP e linha de base de custos
    assert all("Rascunho" in d for d in origem)


# --- IA: validação com segunda chance; falha para o rito sem inventar --------------------------


def _alternativas(**troca: Any) -> dict[str, Any]:
    return {**ex.ALTERNATIVAS.model_dump(), **troca}


def test_ia_reprovada_tem_segunda_chance(bib_memoria, montar_rito):
    refs = ex.montar_projeto(bib_memoria)
    rito, motor = montar_rito(
        bib_memoria, alternativas=[_alternativas(recomendada="E"), ex.ALTERNATIVAS]
    )
    s = _iniciar(rito, refs)

    primeira, segunda = motor.chamadas("alternativas")
    assert "recusada pela validação" not in primeira.pedido
    assert "recomendada 'E' não está entre as alternativas" in segunda.pedido
    [chamada] = [c for c in s.estado["chamadas"] if c["no"] == "alternativas"]
    assert chamada["tentativas"] == 2


def test_so_o_nao_nao_passa(bib_memoria, montar_rito):
    refs = ex.montar_projeto(bib_memoria)
    so_o_nao = _alternativas(alternativas=[ex.ALTERNATIVAS.alternativas[1]], continuidade=None)
    so_o_nao["recomendada"] = "B"
    rito, _ = montar_rito(bib_memoria, alternativas=so_o_nao)
    with pytest.raises(FalhaIA, match="pede pelo menos 2"):
        _iniciar(rito, refs)
    tipos = {a.tipo for a in bib_memoria.acervo(ex.SLUG).todos()}
    assert not any(t.startswith("analise-pedido") for t in tipos)  # nada publicado


def test_rito_que_falhou_na_ia_e_retomado_do_ultimo_passo(bib_memoria):
    """A falha de IA não perde o que já foi feito: o rito volta do nó que falhou."""
    refs = ex.montar_projeto(bib_memoria)
    respostas = {**ex.GRAVACOES, "alternativas": _alternativas(recomendada="Z")}
    motor = MotorGravado(respostas)
    rito = PedidoForaDaBase(bib_memoria, IA(motor), novo_id=lambda: "rito-x")
    with pytest.raises(FalhaIA):
        _iniciar(rito, refs)
    parado = rito.situacao("rito-x")
    assert parado.parado_por_falha and parado.pendente_em == ("alternativas",)
    assert not parado.concluido
    motor._respostas["alternativas"] = [ex.ALTERNATIVAS]  # o modelo "acerta" na nova tentativa
    s = rito.repetir_passo("rito-x")
    assert s.aguardando == "decisao" and not s.parado_por_falha
    assert len(motor.chamadas("ler_pedido")) == 1  # passos anteriores não se repetiram


# --- decisão: nominal, de quem tem alçada; contrária vira questão + risco aceito ---------------


@pytest.mark.parametrize(
    ("decisao", "problema"),
    [
        ({**DECISAO_D, "quem": "prumo-gates"}, "escritório"),
        ({**DECISAO_D, "quem": "  "}, "quem"),
        ({**DECISAO_D, "papel": "   "}, "papel"),
        ({**DECISAO_D, "escolha": "E"}, "não está entre as alternativas"),
        ({**DECISAO_D, "escolha": "C"}, "risco aceito"),
    ],
)
def test_decisao_invalida_volta_para_quem_decide(bib_memoria, montar_rito, decisao, problema):
    refs = ex.montar_projeto(bib_memoria)
    rito, _ = montar_rito(bib_memoria)
    _iniciar(rito, refs)
    s = rito.retomar("rito-1", decisao)
    assert s.aguardando == "decisao"
    assert problema in " ".join(s.pergunta["problemas"])
    assert not any(a.tema is Tema.GOVERNANCA for a in bib_memoria.acervo(ex.SLUG).todos())


def test_decisao_contraria_e_legitima_e_fica_registrada(bib, refs, montar_rito):
    rito, _ = montar_rito(bib)
    _iniciar(rito, refs)
    s = rito.retomar(
        "rito-1",
        {
            "escolha": "c",
            "quem": ex.PATROCINADOR,
            "papel": "patrocinador",
            "risco_aceito": "ENT + R$ 56.400 sobre VNT já negativo; reserva de gestão consumida",
        },
    )
    assert s.concluido and s.estado["contraria"] is True
    ata = _artefato(bib, s.estado["ata"]).ultima.conteudo
    assert "**Decisão contrária à recomendação**" in ata
    assert "reserva de gestão consumida" in ata
    [achado] = [a for a in s.estado["achados"] if a["origem"] == "registrar_decisao"]
    assert "registro de questões" in achado["encaminhamento"]
    assert "Contrária à recomendação (D)" in s.resposta


def test_rito_retomado_por_outra_instancia(bib_memoria, montar_rito):
    """O estado vive no checkpointer: outro processo (outra réplica da API) retoma o rito."""
    refs = ex.montar_projeto(bib_memoria)
    rito, motor = montar_rito(bib_memoria)
    _iniciar(rito, refs)
    outro = PedidoForaDaBase(bib_memoria, IA(motor), checkpointer=rito.grafo.checkpointer)
    s = outro.retomar("rito-1", DECISAO_D)
    assert s.concluido


def test_rito_concluido_nao_aceita_retomada(bib_memoria, montar_rito):
    refs = ex.montar_projeto(bib_memoria)
    rito, _ = montar_rito(bib_memoria)
    _iniciar(rito, refs)
    rito.retomar("rito-1", DECISAO_D)
    with pytest.raises(RitoNaoAguarda):
        rito.retomar("rito-1", DECISAO_D)
    with pytest.raises(RitoNaoAguarda):
        rito.repetir_passo("rito-1")
    with pytest.raises(KeyError):
        rito.situacao("rito-inexistente")


# --- entrada -----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("troca", "problema"),
    [
        ({"eap": "CUS-001 v1"}, "esperado 03-planejamento"),
        ({"registro_riscos": "RIS-009 v1"}, "não está no catálogo"),
        ({"fonte_medicao": "CTL-001 v2"}, "não é a versão vigente"),
        ({"gp": "prumo-orquestrador"}, "escritório"),
        ({"limiares": {"fonte": "ata", "valores": {"tolerancia_inexistente": 1}}}, "limiar"),
    ],
)
def test_entrada_invalida_nao_comeca_o_rito(bib_memoria, montar_rito, troca, problema):
    refs = ex.montar_projeto(bib_memoria)
    rito, motor = montar_rito(bib_memoria)
    ctx = {**ex.contexto(refs).model_dump(mode="json"), **troca}
    with pytest.raises(EntradaRecusada, match=problema):
        _iniciar(rito, refs, contexto=ctx)
    assert motor.recebidos == []


def test_projeto_inexistente_e_rito_repetido(bib_memoria, montar_rito):
    refs = ex.montar_projeto(bib_memoria)
    rito, _ = montar_rito(bib_memoria)
    with pytest.raises(EntradaRecusada, match="não existe"):
        rito.iniciar("outro-projeto", ex.PEDIDO, ex.SOLICITANTE, ex.contexto(refs))
    _iniciar(rito, refs, rito_id="fixo")
    with pytest.raises(EntradaRecusada, match="já existe"):
        _iniciar(rito, refs, rito_id="fixo")


def test_preparar_valida_sem_rodar_o_grafo(bib_memoria, montar_rito):
    refs = ex.montar_projeto(bib_memoria)
    rito, motor = montar_rito(bib_memoria)
    with pytest.raises(EntradaRecusada):
        rito.preparar("nao-existe", ex.PEDIDO, ex.SOLICITANTE, ex.contexto(refs), ex.ESTIMATIVA)
    rito_id, inicial = rito.preparar(
        ex.SLUG, ex.PEDIDO, ex.SOLICITANTE, ex.contexto(refs), ex.ESTIMATIVA
    )
    assert motor.recebidos == []
    s = rito.comecar(rito_id, inicial)
    assert s.aguardando == "decisao" and motor.recebidos


def test_ata_mostra_quem_registrou_em_nome_do_decisor(bib_memoria, montar_rito):
    refs = ex.montar_projeto(bib_memoria)
    rito, _ = montar_rito(bib_memoria)
    _iniciar(rito, refs)
    s = rito.retomar("rito-1", {**DECISAO_D, "registrado_por": ex.GP})
    ata = _artefato(bib_memoria, s.estado["ata"])
    assert ata.aprovador == ex.PATROCINADOR  # quem decide continua sendo quem aprova
    assert f"Registrada por: {ex.GP}." in ata.ultima.conteudo
    assert f"— registrada por {ex.GP}." in s.resposta
