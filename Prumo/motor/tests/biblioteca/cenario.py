"""Cenário de referência da biblioteca, espelhando os exemplos de `comum/biblioteca-do-projeto.md`.

FON-001 contrato
└── INI-001 termo de abertura (aprovado pelo patrocinador)
    └── PLA-001 EAP
        ├── RIS-001 registro de riscos
        │   └── CUS-001 linha de base de custos   (base compartilhada)
        └── CUS-001 linha de base de custos
            └── CTL-001 status 2026-11-15
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

from prumo_motor.biblioteca.modelo import (
    CategoriaMotivador,
    Classificacao,
    ClassificacaoImpacto,
    Estado,
    Motivador,
    Ponteiro,
    Precedencia,
    RefVersao,
    Tema,
    TipoPendencia,
)
from prumo_motor.biblioteca.operacoes import AvaliacaoDerivado, PedidoPendencia, PedidoPublicacao
from prumo_motor.biblioteca.servico import Biblioteca
from prumo_motor.dominio.ritos import Gate

INICIO = date(2026, 9, 1)
SLUG = "portal-cliente"
GP = "Ana Souza"
PATROCINADOR = "Carlos Lima"


class Relogio:
    def __init__(self, data: date = INICIO) -> None:
        self.data = data

    def __call__(self) -> date:
        return self.data

    def avancar(self, dias: int = 1) -> None:
        self.data += timedelta(days=dias)


def motivador(
    categoria: CategoriaMotivador = CategoriaMotivador.SOLICITACAO,
    descricao: str = "pedido do patrocinador em 2026-09-01",
) -> Motivador:
    return Motivador(categoria, descricao)


def pedido(
    documento: str,
    tema: Tema | None,
    tipo: str | None,
    bases: tuple[RefVersao, ...] = (),
    **kw: Any,
) -> PedidoPublicacao:
    campos: dict[str, Any] = dict(
        documento=documento,
        motivador=motivador(),
        autor=GP,
        conteudo=f"# {documento}\n\nConteúdo de {documento}.\n",
        classificacao=Classificacao.CONFIDENCIAL_CLIENTE,
        bases=bases,
        tema=tema,
        tipo=tipo,
    )
    campos.update(kw)
    return PedidoPublicacao(**campos)


def nova_versao(id_: str, bases: tuple[RefVersao, ...], **kw: Any) -> PedidoPublicacao:
    kw.setdefault("motivador", motivador(CategoriaMotivador.MUDANCA, "M-07 aprovada no CCB"))
    documento = kw.pop("documento", "Documento revisado")
    return pedido(documento, kw.pop("tema", None), kw.pop("tipo", None), bases, id=id_, **kw)


def contrato() -> PedidoPublicacao:
    return pedido(
        "Contrato de prestação de serviços",
        Tema.FONTES,
        "contrato",
        motivador=motivador(CategoriaMotivador.EXIGENCIA_CONTRATUAL, "contrato assinado"),
        precedencia=Precedencia.CONTRATO,
        conteudo="# Contrato\n\nCláusula 8.2 — relatório mensal.\n",
    )


@dataclass(frozen=True)
class Refs:
    fon: RefVersao
    ini: RefVersao
    pla: RefVersao
    ris: RefVersao
    cus: RefVersao
    ctl: RefVersao


def montar(bib: Biblioteca, relogio: Relogio, slug: str = SLUG) -> Refs:
    bib.criar_projeto(slug, "Portal do Cliente", GP)
    fon = bib.publicar(slug, contrato()).ref
    ini = bib.publicar(
        slug,
        pedido(
            "Termo de abertura",
            Tema.INICIACAO,
            "termo-abertura",
            (fon,),
            estado=Estado.APROVADO,
            aprovador=PATROCINADOR,
        ),
    ).ref
    relogio.avancar(9)
    pla = bib.publicar(slug, pedido("EAP", Tema.PLANEJAMENTO, "eap", (ini,))).ref
    ris = bib.publicar(
        slug, pedido("Registro de riscos", Tema.RISCOS, "registro-riscos", (pla,))
    ).ref
    cus = bib.publicar(
        slug, pedido("Linha de base de custos", Tema.CUSTOS, "linha-base-custos", (pla, ris))
    ).ref
    relogio.avancar(5)
    ctl = bib.publicar(
        slug,
        pedido(
            "Status do período",
            Tema.CONTROLE,
            "status-2026-09-15",
            (cus,),
            motivador=motivador(CategoriaMotivador.CADENCIA, "status quinzenal 2026-09-01 a 09-15"),
        ),
    ).ref
    return Refs(fon, ini, pla, ris, cus, ctl)


def montar_completo(bib: Biblioteca, relogio: Relogio) -> None:
    """Exercita tudo o que o Markdown precisa carregar: estados, aprovações, superações,
    pendências abertas e encerradas, fonte com ponteiro, data do evento, caracteres de tabela."""
    refs = montar(bib, relogio)
    bib.aprovar(SLUG, "CUS-001", PATROCINADOR, GP)
    relogio.avancar(10)
    pla2 = bib.publicar(
        SLUG,
        nova_versao(
            "PLA-001",
            (refs.ini,),
            documento="EAP",
            impacto={
                "RIS-001": AvaliacaoDerivado(ClassificacaoImpacto.CONTINUA_VALIDO),
                "CUS-001": AvaliacaoDerivado(
                    ClassificacaoImpacto.PRECISA_REVISAO, "Bruno", date(2026, 10, 10)
                ),
            },
        ),
    ).ref
    relogio.avancar(3)
    cus2 = bib.publicar(
        SLUG,
        nova_versao(
            "CUS-001",
            (pla2, refs.ris),
            documento="Linha de base de custos",
            conteudo="# Linha de base\n\n| Pacote | Valor |\n|---|---|\n| A | 10 |\n",
            impacto={
                "CTL-001": AvaliacaoDerivado(
                    ClassificacaoImpacto.OBSOLETO, GP, date(2026, 10, 20), "Status velho"
                )
            },
        ),
    ).ref
    bib.resolver_pendencia(SLUG, 1, cus2)
    fonte = bib.abrir_pendencia(
        SLUG,
        PedidoPendencia(
            TipoPendencia.FONTE_DECLARADA,
            "Aditivo 2 | citado pelo cliente",
            "Mandato sem fonte",
            "Bloqueia alçada e teto",
            GP,
            date(2026, 10, 30),
            Gate.GA,
            caminho_esperado="99-fontes-externas/aditivo-2.pdf",
        ),
    )
    bib.publicar(
        SLUG,
        pedido(
            "Política de segurança (cliente), versão de setembro",
            Tema.FONTES,
            "politica-seguranca",
            precedencia=Precedencia.DADO_DE_SISTEMA,
            conteudo="",
            data_evento=date(2026, 9, 2),
            ponteiro=Ponteiro(
                "Confluence do cliente | espaço SEC",
                "Marta (TI)",
                date(2026, 9, 3),
                "Exige SSO\nLogs por 5 anos",
            ),
        ),
    )
    gov = bib.publicar(
        SLUG,
        pedido(
            "Ata CCB (2026-10-28) | decisão, final",
            Tema.GOVERNANCA,
            "ata-ccb-2026-10-28",
            (refs.fon,),
            motivador=motivador(CategoriaMotivador.DECISAO, "DEC-04"),
            gate=Gate.G3,
        ),
    ).ref
    bib.aprovar(SLUG, gov.id, PATROCINADOR, GP)
    bib.encerrar_nao_reconstituivel(SLUG, fonte, gov.id)
    bib.arquivar(
        SLUG, "CTL-001", motivador(CategoriaMotivador.DECISAO, "DEC-05 — status único"), GP
    )
    visao = bib.publicar(SLUG, pedido("Visão", Tema.INICIACAO, "visao")).ref
    consolidada = bib.publicar(
        SLUG, pedido("Visão consolidada", Tema.INICIACAO, "visao-consolidada", (refs.ini,))
    ).ref
    bib.superar_por(
        SLUG, visao.id, consolidada.id, motivador(CategoriaMotivador.DECISAO, "DEC-06"), GP
    )
    bib.varrer(SLUG, Gate.G3, GP)
