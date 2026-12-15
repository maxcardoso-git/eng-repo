"""`uv run python -m prumo_motor.api.semente [--fontes PASTA]` — dados fictícios para homologar.

Enquanto a decisão de LGPD não estiver registrada, a homologação roda só com dados fictícios
(ARQUITETURA.md, F5). Este comando prepara o que o time precisa para operar pela web:

- cria no banco (`PRUMO_BANCO_URL`) o projeto fictício `portal-cliente` — termo, EAP, riscos,
  linha de base e status do mês 4 —, onde o Pedido fora da base roda de ponta a ponta;
- para o painel: os status dos meses 1 a 3 do `portal-cliente` e uma medição por mês, cada uma
  citando o seu status (Art. 6); e dois projetos fictícios a mais, com saúde diferente (`crm-vendas`
  em dia; `migracao-erp` atrasado), para o portfólio ter o que comparar;
- com `--fontes PASTA`, grava os documentos fictícios de dois projetos que ainda não estão no
  escritório (Agenda Online, para Abertura; Portal de Fornecedores, para Assunção) e o texto de
  cada pedido, para anexar no "Novo pedido".

Rodar de novo não duplica: projeto que já existe fica como está.
"""

from __future__ import annotations

import argparse
import os
import sys
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from sqlalchemy import create_engine

from prumo_motor.api.registro import (
    CalibracaoRegistrada,
    EventoEntrega,
    LinhaDeBaseRegistrada,
    MarcoRegistrado,
    MedicaoRegistrada,
    PapelRegistrado,
    Registro,
    RegistroPostgres,
    RiscoRegistrado,
)
from prumo_motor.biblioteca.modelo import (
    CategoriaMotivador,
    Classificacao,
    Estado,
    Motivador,
    Precedencia,
    RefVersao,
    Tema,
    TipoPendencia,
)
from prumo_motor.biblioteca.operacoes import PedidoPendencia, PedidoPublicacao
from prumo_motor.biblioteca.postgres import ArmazemPostgres, migrar
from prumo_motor.biblioteca.servico import Biblioteca
from prumo_motor.exemplos import ritos_de_entrada as entrada
from prumo_motor.exemplos import tela_exportacao as tela
from prumo_motor.grafos.comum import abrir_pendencia_uma_vez

CENARIOS = {
    "abertura-agenda-online": (entrada.ABERTURA, None),
    "assuncao-portal-de-fornecedores": (entrada.ASSUNCAO, entrada.PLANILHA_DECLARADA),
}


def semear_projeto(bib: Biblioteca) -> str:
    if tela.SLUG in {p.slug for p in bib.projetos()}:
        return f"{tela.SLUG}: já existe — nada mudou"
    tela.montar_projeto(bib)
    return f"{tela.SLUG}: criado (Portal do Cliente, fictício) — pedido de exemplo: {tela.PEDIDO}"


# --- indicadores (fictícios) ------------------------------------------------------------------


@dataclass(frozen=True)
class Mes:
    """Medição acumulada de um mês fictício: data de corte e VP, VA, CR."""

    numero: int
    corte: date
    vp: float
    va: float
    cr: float


@dataclass(frozen=True)
class ProjetoFicticio:
    slug: str
    nome: str
    gp: str
    ont: float
    meses: tuple[Mes, ...]
    justificativa_ent: str
    marcos: tuple[MarcoFicticio, ...] = ()


@dataclass(frozen=True)
class MarcoFicticio:
    """Marco do cronograma fictício: a data-base e, na última posição, previsto ou realizado."""

    codigo: str
    nome: str
    contratual: bool
    data_base: date
    previsto: date | None = None
    concluido_em: date | None = None


# O mês 4 do portal-cliente é o do status que a tela de exportação já cita (CTL-001 v1).
INDICADORES = (
    ProjetoFicticio(
        tela.SLUG,
        "Portal do Cliente",
        tela.GP,
        2_000_000,
        (
            Mes(1, date(2026, 8, 31), 200_000, 190_000, 200_000),
            Mes(2, date(2026, 9, 30), 400_000, 352_000, 400_000),
            Mes(3, date(2026, 10, 31), 600_000, 522_000, 600_000),
            Mes(4, date(2026, 11, 30), 800_000, 680_000, 790_000),
        ),
        "o desvio de custo se repete há três meses e não há plano de recuperação aprovado",
        (
            MarcoFicticio(
                "M-01", "Kickoff técnico", False, date(2026, 8, 15), None, date(2026, 8, 14)
            ),
            MarcoFicticio(
                "M-02", "Onda 1 em homologação", False, date(2026, 10, 15), None, date(2026, 10, 29)
            ),
            MarcoFicticio(
                "M-03", "Onda 2 em produção", True, date(2026, 12, 15), date(2027, 1, 12)
            ),
            MarcoFicticio(
                "M-04", "Encerramento e aceite final", True, date(2027, 6, 30), date(2027, 7, 20)
            ),
        ),
    ),
    ProjetoFicticio(
        "crm-vendas",
        "CRM de Vendas",
        "Rafael Moura",
        900_000,
        (
            Mes(1, date(2026, 8, 31), 120_000, 126_000, 118_000),
            Mes(2, date(2026, 9, 30), 260_000, 265_000, 255_000),
            Mes(3, date(2026, 10, 31), 400_000, 398_000, 390_000),
            Mes(4, date(2026, 11, 30), 540_000, 532_000, 520_000),
        ),
        "o desempenho de custo está estável desde o mês 1 e deve se manter",
        (
            MarcoFicticio(
                "M-01", "Pipeline no ar", False, date(2026, 9, 15), None, date(2026, 9, 12)
            ),
            MarcoFicticio(
                "M-02", "Integração com o ERP", False, date(2026, 11, 15), None, date(2026, 11, 14)
            ),
            MarcoFicticio("M-03", "Go-live comercial", True, date(2027, 2, 15), date(2027, 2, 15)),
        ),
    ),
    ProjetoFicticio(
        "migracao-erp",
        "Migração do ERP",
        "Júlia Teixeira",
        1_500_000,
        (
            Mes(2, date(2026, 9, 30), 300_000, 270_000, 280_000),
            Mes(3, date(2026, 10, 31), 520_000, 450_000, 470_000),
            Mes(4, date(2026, 11, 30), 760_000, 610_000, 640_000),
        ),
        "o atraso afeta custo e prazo juntos: a equipe paga horas enquanto espera o fornecedor",
        (
            MarcoFicticio(
                "M-01", "Carga inicial validada", False, date(2026, 10, 15), None, date(2026, 11, 5)
            ),
            MarcoFicticio(
                "M-02", "Corte do ERP antigo", True, date(2026, 11, 30), date(2027, 1, 31)
            ),
            MarcoFicticio("M-03", "Estabilização", False, date(2027, 3, 31), date(2027, 5, 31)),
        ),
    ),
)


def _status(p: ProjetoFicticio, m: Mes) -> str:
    def reais(v: float) -> str:
        return f"R$ {v:,.0f}".replace(",", ".")

    return (
        f"# Status do período — mês {m.numero}\n\n"
        "> Documento fictício, para homologação.\n\n"
        "| Medida | Valor |\n|---|---|\n"
        f"| Data de corte | {m.corte:%d/%m/%Y} |\n"
        f"| VP acumulado | {reais(m.vp)} |\n"
        f"| VA acumulado | {reais(m.va)} |\n"
        f"| CR acumulado | {reais(m.cr)} |\n"
        f"| ONT | {reais(p.ont)} |\n"
    )


def _publicar(
    bib: Biblioteca,
    slug: str,
    gp: str,
    documento: str,
    tema: Tema,
    tipo: str,
    conteudo: str,
    bases: tuple[RefVersao, ...] = (),
    **kw: object,
) -> RefVersao:
    pedido = PedidoPublicacao(
        documento=documento,
        motivador=kw.pop("motivador", Motivador(CategoriaMotivador.CADENCIA, "status mensal")),  # type: ignore[arg-type]
        autor=gp,
        conteudo=conteudo,
        classificacao=Classificacao.CONFIDENCIAL_CLIENTE,
        bases=bases,
        tema=tema,
        tipo=tipo,
        **kw,  # type: ignore[arg-type]
    )
    return bib.publicar(slug, pedido).ref


INICIO_DA_BASE = date(2026, 8, 1)  # antes do primeiro corte fictício


def _semear_linha_de_base(
    bib: Biblioteca, registro: Registro, agora: Callable[[], datetime], p: ProjetoFicticio
) -> list[str]:
    """Versão 1 da linha de base, do documento de custos aprovado do projeto — se ainda não há."""
    if registro.linhas_de_base(p.slug):
        return []
    cus = next(
        (
            a
            for a in bib.acervo(p.slug).todos()
            if a.tema is Tema.CUSTOS and a.ultima and a.ultima.numero in a.aprovacoes
        ),
        None,
    )
    if cus is None:
        return [f"{p.slug}: sem documento de custos aprovado — linha de base não registrada"]
    registro.gravar_linha_de_base(
        LinhaDeBaseRegistrada(
            projeto=p.slug,
            versao=1,
            ont=p.ont,
            vigente_desde=INICIO_DA_BASE,
            fonte=str(cus.ultima.ref),
            motivo="linha de base aprovada (fictícia, para homologação)",
            registrado_por=p.gp,
            registrado_em=agora(),
        )
    )
    return [f"{p.slug}: linha de base v1 registrada ({cus.ultima.ref}, ONT {_reais(p.ont)})"]


def _semear_marcos(
    bib: Biblioteca, registro: Registro, agora: Callable[[], datetime], p: ProjetoFicticio
) -> list[str]:
    """Linha de base de cronograma aprovada e os marcos: a data-base (pelo PLA) e a posição no
    último status (pelo CTL). O que já existe fica como está."""
    if not p.marcos or registro.marcos(p.slug):
        return []
    acervo = bib.acervo(p.slug)
    cronograma = next(
        (a for a in acervo.vigentes() if a.tipo.startswith("linha-base-cronograma")), None
    )
    if cronograma is None:
        base = next(
            (a.ultima.ref for a in acervo.vigentes() if a.tema is Tema.CUSTOS and a.aprovacoes),
            None,
        )
        linhas = "\n".join(
            f"| {m.codigo} | {m.nome} | {m.data_base:%Y-%m-%d} | "
            f"{'Contratual' if m.contratual else 'Interno'} |"
            for m in p.marcos
        )
        ref_pla = _publicar(
            bib,
            p.slug,
            p.gp,
            "Linha de base de cronograma",
            Tema.PLANEJAMENTO,
            "linha-base-cronograma",
            "# Linha de base de cronograma\n\n> Documento fictício, para homologação.\n\n"
            "| ID | Marco | Data-base | Tipo |\n|---|---|---|---|\n" + linhas + "\n",
            (base,) if base else (),
            motivador=Motivador(CategoriaMotivador.GATE, "G1 aprovado"),
            estado=Estado.APROVADO,
            aprovador="Carlos Lima",
        )
    else:
        ref_pla = cronograma.ultima.ref
    ultimo = max(p.meses, key=lambda m: m.corte)
    status = next(
        (
            a.ultima.ref
            for a in bib.acervo(p.slug).vigentes()
            if a.documento == f"Status do período — mês {ultimo.numero}"
        ),
        None,
    )
    for m in p.marcos:
        comum = dict(
            projeto=p.slug,
            codigo=m.codigo,
            nome=m.nome,
            contratual=m.contratual,
            data_base=m.data_base,
            registrado_por=p.gp,
            registrado_em=agora(),
        )
        registro.gravar_marco(
            MarcoRegistrado(**comum, data_corte=INICIO_DA_BASE, fonte=str(ref_pla))  # type: ignore[arg-type]
        )
        if status is not None and (m.previsto or m.concluido_em):
            registro.gravar_marco(
                MarcoRegistrado(
                    **comum,  # type: ignore[arg-type]
                    data_corte=ultimo.corte,
                    fonte=str(status),
                    previsto=m.previsto,
                    concluido_em=m.concluido_em,
                )
            )
    return [f"{p.slug}: {len(p.marcos)} marcos registrados ({ref_pla})"]


def _semear_entregas(
    bib: Biblioteca, registro: Registro, agora: Callable[[], datetime], p: ProjetoFicticio
) -> list[str]:
    """Entregas fictícias do CRM: uma aceita (verificada antes, 8.3 → 5.5) e uma verificada
    aguardando aceite. Cobrem parte do ONT: o VA das medições segue o do status."""
    if p.slug != "crm-vendas" or registro.eventos_entrega(p.slug):
        return []
    acervo = bib.acervo(p.slug)
    cus = next(
        (a.ultima.ref for a in acervo.vigentes() if a.tema is Tema.CUSTOS and a.aprovacoes), None
    )
    if cus is None:
        return []
    exe = {
        nome: _publicar(
            bib,
            p.slug,
            p.gp,
            nome,
            Tema.EXECUCAO,
            tipo,
            f"# {nome}\n\n> Documento fictício, para homologação.\n",
            (cus,),
        )
        for nome, tipo in (
            ("Relatório de testes — pipeline", "relatorio-testes-pipeline"),
            ("Termo de aceite — pipeline", "termo-aceite-pipeline"),
            ("Relatório de testes — integração com o ERP", "relatorio-testes-integracao"),
        )
    }
    plano_1 = {"nome": "Pipeline", "valor": 300_000, "regra": "0/100"}
    plano_2 = {"nome": "Integração com o ERP", "valor": 250_000, "regra": "50/50"}
    eventos = [
        ("E-01", "planejada", date(2026, 8, 1), cus, plano_1),
        ("E-02", "planejada", date(2026, 8, 1), cus, plano_2),
        ("E-01", "verificada", date(2026, 9, 10), exe["Relatório de testes — pipeline"], {}),
        ("E-01", "aceita", date(2026, 9, 14), exe["Termo de aceite — pipeline"], {"quem": p.gp}),
        ("E-02", "iniciada", date(2026, 9, 15), cus, {}),
        (
            "E-02",
            "verificada",
            date(2026, 11, 10),
            exe["Relatório de testes — integração com o ERP"],
            {},
        ),
    ]
    for codigo, evento, dia, fonte, extra in eventos:
        registro.gravar_evento_entrega(
            EventoEntrega(
                projeto=p.slug,
                codigo=codigo,
                evento=evento,
                data=dia,
                fonte=str(fonte),
                registrado_por=p.gp,
                registrado_em=agora(),
                **extra,  # type: ignore[arg-type]
            )
        )
    return [f"{p.slug}: 2 entregas (uma aceita, uma verificada aguardando aceite)"]


RISCOS_FICTICIOS: dict[str, tuple[tuple[str, str, int, int, str, str, bool, str], ...]] = {
    # código, causa → evento → efeito, nota P, nota I, dono, estratégia, com resposta, situação
    tela.SLUG: (
        (
            "R-07",
            "Rate limit do gateway não definido → reprovação no teste de carga → reciclo da "
            "integração",
            4,
            4,
            "Gerente da plataforma",
            "mitigar",
            False,
            "aberto",
        ),
        (
            "R-12",
            "Massa de homologação incompleta → defeitos só em produção → retrabalho",
            3,
            3,
            "Arquitetura",
            "mitigar",
            True,
            "aberto",
        ),
        (
            "R-18",
            "Fornecedor do ERP muda o contrato de interface → integração refeita",
            2,
            4,
            "Fornecedor Z",
            "transferir",
            False,
            "aberto",
        ),
    ),
    "migracao-erp": (
        (
            "R-01",
            "Fornecedor atrasa a homologação do corte → corte do ERP antigo adiado",
            4,
            5,
            "Júlia Teixeira",
            "mitigar",
            False,
            "materializado",
        ),
        (
            "R-02",
            "Dados legados com qualidade baixa → carga refeita",
            3,
            3,
            "Júlia Teixeira",
            "mitigar",
            True,
            "aberto",
        ),
    ),
}


def _semear_riscos(
    bib: Biblioteca, registro: Registro, agora: Callable[[], datetime], p: ProjetoFicticio
) -> list[str]:
    """Riscos fictícios reavaliados no último status, pelo registro de riscos (RIS) do projeto.
    Materializado abre a pendência de questão, como na API."""
    riscos = RISCOS_FICTICIOS.get(p.slug)
    if not riscos or registro.riscos(p.slug):
        return []
    acervo = bib.acervo(p.slug)
    ris = next((a.ultima.ref for a in acervo.vigentes() if a.tema is Tema.RISCOS), None)
    if ris is None:
        base = next(
            (a.ultima.ref for a in acervo.vigentes() if a.tema is Tema.CUSTOS and a.aprovacoes),
            None,
        )
        linhas = "\n".join(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} |" for r in riscos)
        ris = _publicar(
            bib,
            p.slug,
            p.gp,
            "Registro de riscos",
            Tema.RISCOS,
            "registro-riscos",
            "# Registro de riscos\n\n> Documento fictício, para homologação.\n\n"
            "| ID | Causa → evento → efeito | P | I | Dono |\n|---|---|---|---|---|\n"
            + linhas
            + "\n",
            (base,) if base else (),
        )
    dia = max(m.corte for m in p.meses)
    for codigo, descricao, nota_p, nota_i, dono, estrategia, com_resposta, situacao in riscos:
        registro.gravar_risco(
            RiscoRegistrado(
                projeto=p.slug,
                codigo=codigo,
                descricao=descricao,
                nota_p=nota_p,
                nota_i=nota_i,
                com_resposta=com_resposta,
                situacao=situacao,
                data=dia,
                fonte=str(ris),
                registrado_por=p.gp,
                registrado_em=agora(),
                dono=dono,
                estrategia=estrategia,
                resposta="resposta em execução" if com_resposta else None,
            )
        )
        if situacao == "materializado":
            abrir_pendencia_uma_vez(
                bib,
                p.slug,
                PedidoPendencia(
                    tipo=TipoPendencia.LACUNA,
                    descricao=f"Risco {codigo} materializado: tratar como questão "
                    "(registro de questões)",
                    por_que_importa="O que aconteceu é questão, não incerteza (prumo-riscos)",
                    consequencia="o risco segue contado como incerteza e a reserva, como intacta",
                    dono=dono,
                    prazo=bib.hoje() + timedelta(days=14),
                    referencia=ris,
                ),
            )
    return [f"{p.slug}: {len(riscos)} riscos reavaliados ({ris})"]


def _semear_calibracao(
    bib: Biblioteca, registro: Registro, agora: Callable[[], datetime], p: ProjetoFicticio
) -> list[str]:
    """Calibração fictícia do G1 na migração do ERP: margem curta, gatilho mais cedo."""
    if p.slug != "migracao-erp" or registro.calibracoes(p.slug):
        return []
    cus = next(
        (
            a.ultima.ref
            for a in bib.acervo(p.slug).vigentes()
            if a.tema is Tema.CUSTOS and a.aprovacoes
        ),
        None,
    )
    if cus is None:
        return []
    registro.gravar_calibracao(
        CalibracaoRegistrada(
            projeto=p.slug,
            versao=1,
            valores={"idc_atencao": 0.97, "idc_bloqueio": 0.93, "periodos_sustentado": 2},
            vigente_desde=INICIO_DA_BASE,
            fonte=str(cus),
            motivo="calibrado com o patrocinador no G1 (fictício): margem curta no contrato",
            registrado_por=p.gp,
            registrado_em=agora(),
        )
    )
    return [f"{p.slug}: calibração do G1 registrada ({cus})"]


def _reais(v: float) -> str:
    return f"R$ {v:,.0f}".replace(",", ".")


# Papéis fictícios da migração do ERP — os nomes saem do termo de abertura semeado abaixo.
PAPEIS_ERP: tuple[tuple[str, str], ...] = (
    ("patrocinador", "Carlos Lima"),
    ("gp", "Júlia Teixeira"),
    ("ccb", "Renata Campos"),
    ("aceitante", "Paulo Nogueira"),
    ("pmo", "Beatriz Rocha"),
)


def _semear_papeis(
    bib: Biblioteca, registro: Registro, agora: Callable[[], datetime], p: ProjetoFicticio
) -> list[str]:
    """Papéis fictícios na migração do ERP, do termo de abertura aprovado. Os outros projetos
    ficam sem papéis, para a homologação mostrar os dois casos (com e sem alçada formalizada)."""
    if p.slug != "migracao-erp" or registro.papeis(p.slug):
        return []
    acervo = bib.acervo(p.slug)
    ini = next(
        (a.ultima.ref for a in acervo.vigentes() if a.tema is Tema.INICIACAO and a.aprovacoes),
        None,
    )
    if ini is None:
        contrato = next(
            (a.ultima.ref for a in acervo.vigentes() if a.tema is Tema.FONTES and a.ultima), None
        )
        nomes = {
            "patrocinador": "Patrocinador",
            "gp": "Gerente do projeto",
            "ccb": "CCB",
            "aceitante": "Aceitante do cliente",
            "pmo": "PMO / revisor independente",
        }
        tabela = "\n".join(f"| {nomes[papel]} | {pessoa} |" for papel, pessoa in PAPEIS_ERP)
        ini = _publicar(
            bib,
            p.slug,
            p.gp,
            "Termo de abertura",
            Tema.INICIACAO,
            "termo-abertura",
            "# Termo de abertura — Migração do ERP\n\n> Documento fictício, para homologação.\n\n"
            "## Papéis e alçada\n\n| Papel | Pessoa |\n|---|---|\n" + tabela + "\n",
            (contrato,) if contrato else (),
            motivador=Motivador(CategoriaMotivador.GATE, "G0 aprovado"),
            estado=Estado.APROVADO,
            aprovador="Carlos Lima",
        )
    for papel, pessoa in PAPEIS_ERP:
        registro.gravar_papel(
            PapelRegistrado(
                projeto=p.slug,
                papel=papel,
                pessoa=pessoa,
                ativo=True,
                desde=INICIO_DA_BASE,
                fonte=str(ini),
                registrado_por=p.gp,
                registrado_em=agora(),
            )
        )
    return [f"{p.slug}: {len(PAPEIS_ERP)} papéis registrados ({ini})"]


def semear_indicadores(
    bib: Biblioteca, registro: Registro, agora: Callable[[], datetime] = lambda: datetime.now(UTC)
) -> list[str]:
    """Status mensais e medições fictícias para o painel. O que já existe fica como está."""
    feito = []
    existentes = {p.slug for p in bib.projetos()}
    for p in INDICADORES:
        if p.slug not in existentes:
            bib.criar_projeto(p.slug, p.nome, p.gp)
            contrato = _publicar(
                bib,
                p.slug,
                p.gp,
                "Contrato de prestação de serviços",
                Tema.FONTES,
                "contrato",
                "# Contrato\n\n> Documento fictício, para homologação.\n",
                motivador=Motivador(CategoriaMotivador.EXIGENCIA_CONTRATUAL, "contrato assinado"),
                precedencia=Precedencia.CONTRATO,
            )
            _publicar(
                bib,
                p.slug,
                p.gp,
                "Linha de base de custos",
                Tema.CUSTOS,
                "linha-base-custos",
                "# Linha de base de custos\n\n> Documento fictício.\n\n"
                + f"ONT: R$ {p.ont:,.0f}.\n".replace(",", "."),
                (contrato,),
                motivador=Motivador(CategoriaMotivador.GATE, "G1 aprovado"),
                estado=Estado.APROVADO,
                aprovador="Carlos Lima",
            )
            feito.append(f"{p.slug}: criado ({p.nome}, fictício)")
        feito += _semear_linha_de_base(bib, registro, agora, p)
        feito += _semear_calibracao(bib, registro, agora, p)
        feito += _semear_papeis(bib, registro, agora, p)
        if registro.medicoes(p.slug):
            feito.append(f"{p.slug}: medições já registradas — nada mudou")
            feito += _semear_marcos(bib, registro, agora, p)
            feito += _semear_entregas(bib, registro, agora, p)
            feito += _semear_riscos(bib, registro, agora, p)
            continue
        acervo = bib.acervo(p.slug)
        base = next(
            (a.ultima.ref for a in acervo.todos() if a.tema is Tema.CUSTOS and a.ultima), None
        )
        for m in p.meses:
            documento = f"Status do período — mês {m.numero}"
            existente = next((a for a in acervo.todos() if a.documento == documento), None)
            ref = (
                existente.ultima.ref
                if existente and existente.ultima
                else _publicar(
                    bib,
                    p.slug,
                    p.gp,
                    documento,
                    Tema.CONTROLE,
                    f"status-mes-{m.numero}",
                    _status(p, m),
                    (base,) if base else (),
                    motivador=Motivador(
                        CategoriaMotivador.CADENCIA, f"status mensal do mês {m.numero}"
                    ),
                )
            )
            registro.gravar_medicao(
                MedicaoRegistrada(
                    projeto=p.slug,
                    data_corte=m.corte,
                    vp=m.vp,
                    va=m.va,
                    cr=m.cr,
                    ont=p.ont,
                    fonte=str(ref),
                    formula_ent="DESEMPENHO_ATUAL",
                    justificativa_ent=p.justificativa_ent,
                    registrado_por=p.gp,
                    registrado_em=agora(),
                    observacao="medição fictícia, para homologação",
                )
            )
        feito.append(f"{p.slug}: {len(p.meses)} medições registradas, cada uma com o seu status")
        feito += _semear_marcos(bib, registro, agora, p)
        feito += _semear_entregas(bib, registro, agora, p)
        feito += _semear_riscos(bib, registro, agora, p)
    return feito


def gravar_fontes(pasta: Path) -> list[Path]:
    """Um diretório por cenário: os documentos em .txt e o pedido como chegou."""
    gravados = []
    for nome, (cenario, declarada) in CENARIOS.items():
        destino = pasta / nome
        destino.mkdir(parents=True, exist_ok=True)
        for i, f in enumerate(cenario.fontes, 1):
            arquivo = destino / f"{i}-{_arquivo(f.nome)}.txt"
            arquivo.write_text(f.conteudo, encoding="utf-8")
            gravados.append(arquivo)
        pedido = f"{cenario.pedido}\n\nSolicitante: {cenario.solicitante}. Gerente: {cenario.gp}.\n"
        if declarada:
            pedido += (
                f"\n{declarada.declarado_por} diz que existe: {declarada.descricao} — "
                "não está entre os anexos.\n"
            )
        arquivo = destino / "pedido.txt"
        arquivo.write_text(pedido, encoding="utf-8")
        gravados.append(arquivo)
    return gravados


def _arquivo(nome: str) -> str:
    """Nome de arquivo sem acento nem espaço: "Relatório de situação" → "relatorio-de-situacao"."""
    ascii_ = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode().lower()
    return "-".join("".join(c if c.isalnum() else " " for c in ascii_).split())


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="prumo_motor.api.semente", description=__doc__.split("\n")[0])
    p.add_argument("--fontes", type=Path, help="pasta onde gravar os documentos fictícios")
    a = p.parse_args(argv)
    url = os.environ.get("PRUMO_BANCO_URL")
    if not url:
        print("defina PRUMO_BANCO_URL: a semente vai para o banco da homologação", file=sys.stderr)
        return 2
    engine = create_engine(url)
    try:
        migrar(engine)
        bib = Biblioteca(ArmazemPostgres(engine))
        print(semear_projeto(bib))
        for linha in semear_indicadores(bib, RegistroPostgres(engine)):
            print(linha)
    finally:
        engine.dispose()
    if a.fontes:
        for arquivo in gravar_fontes(a.fontes):
            print(f"fonte fictícia: {arquivo}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
