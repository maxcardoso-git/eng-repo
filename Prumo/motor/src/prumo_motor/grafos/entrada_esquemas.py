"""Esquemas dos ritos de entrada (Abertura e Assunção): entrada, respostas de gente e saídas de IA.

Toda afirmação que a IA tira de uma fonte vem com o nome da fonte e o trecho literal. O motor
confere o trecho na fonte (`trecho_ancorado`), e o número ou a data dentro do trecho
(`grafos/evidencia.py`). O que não confere não entra como fato: vira `[A VALIDAR]` e achado.
"""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from prumo_motor.biblioteca.modelo import RE_SLUG, Classificacao, Precedencia
from prumo_motor.dominio.roteamento import TipoFatoExecucao
from prumo_motor.grafos.esquemas import Calibracao, Entrada, RiscoProposto, _nome_de_pessoa

ROTULOS_PRECEDENCIA = tuple(p.rotulo for p in Precedencia)
TIPOS_FATO = tuple(t.value for t in TipoFatoExecucao)
RotuloPrecedencia = Literal[
    "Contrato", "Ata assinada", "Plano", "E-mail", "Dado de sistema", "Verbal"
]
TipoFato = Literal[
    "entrega em produção",
    "time alocado com custo incorrido",
    "aceite emitido",
    "aditivo assinado",
]
EscolhaRito = Literal["abertura", "assuncao"]
EscolhaPortao = Literal["prosseguir", "prosseguir_com_ressalvas", "segurar"]
SituacaoProjeto = Literal["qualificar", "execucao", "entrega_iminente", "perto_do_fim"]
CategoriaRisco = Literal["investir", "nao_investir", "heranca", "execucao"]


# ---------------------------------------------------------------------------------------------
# Entrada


class FonteEntrada(Entrada):
    """Documento localizado e lido. Só isto é fonte (AGENTS.md §1: dizer que tem não é ter)."""

    nome: str = Field(min_length=1, description="como a fonte é chamada: 'Contrato 045/2026'")
    conteudo: str = Field(min_length=1, description="o texto do documento, como recebido")
    precedencia: RotuloPrecedencia
    origem: str = Field(min_length=1, description="onde estava, quem entregou")
    data_documento: date | None = Field(default=None, description="assinatura, envio, emissão")


class FonteDeclarada(Entrada):
    """Documento que alguém afirma existir e que não foi localizado. Bloqueia o que depende dele."""

    descricao: str = Field(min_length=1)
    declarado_por: str = Field(min_length=1)
    caminho_esperado: str = Field(min_length=1, description="onde colocar quando aparecer")
    procurado_em: str = Field(min_length=1)
    sustenta: str = Field(min_length=1, description="o que depende dele")


class FonteIlegivel(Entrada):
    """Arquivo localizado que não se deixa ler: imagem sem texto, protegido, vazio. Mesma regra da
    declarada e não localizada — bloqueia o que depende dele, com a razão declarada (AGENTS.md §1).
    Recebe ID no catálogo (o arquivo existe), mas nada dele entra em passo nenhum do rito."""

    nome: str = Field(min_length=1)
    precedencia: RotuloPrecedencia
    origem: str = Field(min_length=1, description="onde estava, quem entregou")
    motivo: str = Field(min_length=1, description="por que não se lê")
    sustenta: str = Field(min_length=1, description="o que depende dele")
    dono: str | None = Field(default=None, description="quem traz a versão legível; sem ele, o GP")
    data_documento: date | None = None

    @field_validator("dono")
    @classmethod
    def _dono(cls, v: str | None) -> str | None:
        return None if v is None else _nome_de_pessoa(v, "dono")


class MarcoProposto(Entrada):
    """Assunção: data e evento propostos. Quem fixa o marco é o patrocinador, no GA."""

    data: date
    evento: str = Field(min_length=1)
    fonte: str | None = Field(default=None, description="nome de uma das fontes, se houver")


class PedidoEntrada(Entrada):
    projeto: str = Field(description="slug do projeto: minúsculas, números e hífen")
    nome_projeto: str = Field(min_length=1)
    gp: str
    pedido: str = Field(min_length=1, description="o pedido, como chegou")
    solicitante: str = Field(min_length=1)
    fontes: list[FonteEntrada] = Field(default_factory=list)
    fontes_declaradas: list[FonteDeclarada] = Field(default_factory=list)
    fontes_ilegiveis: list[FonteIlegivel] = Field(default_factory=list)
    marco_proposto: MarcoProposto | None = None
    revisor_independente: str | None = Field(
        default=None, description="quem revisa o portão sem ter produzido os artefatos"
    )
    prazo_lacunas: date = Field(description="prazo das pendências do inventário")
    limiares: Calibracao | None = None
    classificacao: Classificacao = Classificacao.CONFIDENCIAL_CLIENTE

    @field_validator("projeto")
    @classmethod
    def _slug(cls, v: str) -> str:
        if not RE_SLUG.match(v):
            raise ValueError("slug inválido: minúsculas, números e hífen")
        return v

    @field_validator("gp")
    @classmethod
    def _gp(cls, v: str) -> str:
        return _nome_de_pessoa(v, "gp")

    @model_validator(mode="after")
    def _fontes(self) -> PedidoEntrada:
        nomes = [f.nome for f in self.fontes]
        todos = nomes + [f.nome for f in self.fontes_ilegiveis]
        repetidos = sorted({n for n in todos if todos.count(n) > 1})
        if repetidos:
            raise ValueError(f"fontes com o mesmo nome: {repetidos}")
        if self.marco_proposto and self.marco_proposto.fonte not in (None, *nomes):
            raise ValueError(f"marco_proposto.fonte '{self.marco_proposto.fonte}' não é uma fonte")
        return self


class ConfirmacaoRito(Entrada):
    """Resposta à pergunta de rito: a escolha de quem sabe, ou a fonte que faltava."""

    escolha: EscolhaRito | None = None
    quem: str
    justificativa: str | None = None
    fontes: list[FonteEntrada] = Field(default_factory=list)

    @field_validator("quem")
    @classmethod
    def _quem(cls, v: str) -> str:
        return _nome_de_pessoa(v, "quem")

    @model_validator(mode="after")
    def _algo(self) -> ConfirmacaoRito:
        if self.escolha is None and not self.fontes:
            raise ValueError("responda com a escolha do rito ou traga a fonte que falta")
        return self


class DecisaoPortao(Entrada):
    """Decisão do patrocinador no G0 ou no GA (Art. 2). No GA, ele fixa a data do marco."""

    escolha: EscolhaPortao
    quem: str
    papel: str = Field(min_length=1)
    data_marco: date | None = None
    observacao: str | None = None
    risco_aceito: str | None = Field(
        default=None, description="obrigatório quando a escolha contraria a recomendação"
    )
    registrado_por: str | None = Field(
        default=None,
        description="quem registrou, quando não foi o próprio decisor (a API usa quem está logado)",
    )
    alcada: str | None = Field(
        default=None,
        description="a API preenche: o papel que dá a alçada, ou [SEM ALÇADA FORMALIZADA]",
    )

    @field_validator("quem")
    @classmethod
    def _quem(cls, v: str) -> str:
        return _nome_de_pessoa(v, "quem")

    @field_validator("registrado_por")
    @classmethod
    def _registrado_por(cls, v: str | None) -> str | None:
        return None if v is None else _nome_de_pessoa(v, "registrado_por")


# ---------------------------------------------------------------------------------------------
# Saídas de IA


def _fonte_conhecida(campo: str, fonte: str | None, trecho: str | None, nomes: set[str]) -> list:
    p = []
    if fonte is not None and fonte not in nomes:
        p.append(f"{campo}: fonte '{fonte}' não está entre as fontes {sorted(nomes)}")
    if fonte and not (trecho or "").strip():
        p.append(f"{campo}: cite o trecho literal da fonte")
    return p


class FatoCitado(BaseModel):
    tipo: TipoFato
    descricao: str
    fonte: str = Field(description="nome da fonte, exatamente como listado")
    trecho: str = Field(description="copiado literalmente da fonte")


class Evidencias(BaseModel):
    """prumo-orquestrador — o que decide entre Abertura e Assunção (AGENTS.md §1)."""

    inicio_data: str | None = Field(default=None, description="AAAA-MM-DD, da fonte")
    inicio_fonte: str | None = None
    inicio_trecho: str | None = Field(default=None, description="trecho literal com a data")
    declaracao_inicio: Literal["futuro", "passado", "nao_diz"] = Field(
        description="o que o PEDIDO diz sobre o projeto já ter começado"
    )
    declaracao_trecho: str | None = Field(default=None, description="trecho literal do pedido")
    fatos: list[FatoCitado] = Field(description="fatos de execução com fonte; vazio se não houver")
    observacao: str


def validar_evidencias(r: Evidencias, nomes: set[str]) -> list[str]:
    p = []
    if r.inicio_data is not None:
        try:
            date.fromisoformat(r.inicio_data)
        except ValueError:
            p.append(f"inicio_data '{r.inicio_data}' não é AAAA-MM-DD")
        if not r.inicio_fonte:
            p.append("inicio_data exige inicio_fonte e inicio_trecho")
    p += _fonte_conhecida("inicio", r.inicio_fonte, r.inicio_trecho, nomes)
    if r.declaracao_inicio != "nao_diz" and not (r.declaracao_trecho or "").strip():
        p.append("declaracao_inicio exige o trecho do pedido que a sustenta")
    for i, f in enumerate(r.fatos, 1):
        p += _fonte_conhecida(f"fato {i}", f.fonte, f.trecho, nomes)
    return p


class Citado(BaseModel):
    texto: str = Field(description="o que a fonte diz, em uma frase")
    fonte: str | None = Field(default=None, description="nome da fonte; null se não há")
    trecho: str | None = Field(default=None, description="copiado literalmente da fonte")


class LinhaAlcada(BaseModel):
    decisao: str = Field(description="o que se decide: escopo, custo, prazo, aceite")
    quem: str = Field(description="papel e nome")
    a_partir_de: str | None = Field(default=None, description="valor ou critério")
    fonte: str | None = None
    trecho: str | None = None


class ValorCitado(BaseModel):
    valor: float = Field(description="R$, em unidades")
    natureza: Literal["teto", "ordem_de_grandeza"]
    fonte: str
    trecho: str = Field(description="trecho literal em que o número aparece")


class LacunaProposta(BaseModel):
    descricao: str = Field(description="o que falta")
    por_que_importa: str
    consequencia: str = Field(description="a consequência de seguir sem")
    quem_tem: str | None = Field(default=None, description="quem pode ter, se a fonte diz")


class Mandato(BaseModel):
    """prumo-iniciacao — mandato, alçada e (na Assunção) o que está rodando, contra as fontes."""

    objetivo: Citado | None
    patrocinador: Citado | None = Field(description="nome e cargo de quem autoriza")
    cliente: Citado | None
    alcada: list[LinhaAlcada]
    restricoes: list[Citado]
    premissas: list[Citado]
    partes_interessadas: list[Citado]
    justificativa: Citado | None = Field(description="business case ou razão do investimento")
    teto: ValorCitado | None = Field(
        description="Abertura: teto ou ordem de grandeza; Assunção: valor global vigente (ONT)"
    )
    marcos_contratuais: list[Citado]
    mandato_vigente: Citado | None = Field(
        description="Assunção: contrato/aditivo/OS em vigor hoje"
    )
    em_operacao: list[Citado] = Field(description="Assunção: o que está rodando")
    escopo_remanescente: list[Citado]
    custo_incorrido: ValorCitado | None = Field(description="Assunção: consumo até hoje, com fonte")
    situacao: SituacaoProjeto | None = Field(description="Assunção: onde o projeto está")
    lacunas: list[LacunaProposta] = Field(description="o que as fontes não respondem")


def validar_mandato(r: Mandato, nomes: set[str], rito: EscolhaRito) -> list[str]:
    p = []
    citados = {
        "objetivo": r.objetivo,
        "patrocinador": r.patrocinador,
        "cliente": r.cliente,
        "justificativa": r.justificativa,
        "mandato_vigente": r.mandato_vigente,
    }
    for nome, c in citados.items():
        if c is not None:
            p += _fonte_conhecida(nome, c.fonte, c.trecho, nomes)
    for nome in ("restricoes", "premissas", "partes_interessadas", "marcos_contratuais"):
        for i, c in enumerate(getattr(r, nome), 1):
            p += _fonte_conhecida(f"{nome}[{i}]", c.fonte, c.trecho, nomes)
    for nome in ("em_operacao", "escopo_remanescente"):
        for i, c in enumerate(getattr(r, nome), 1):
            p += _fonte_conhecida(f"{nome}[{i}]", c.fonte, c.trecho, nomes)
    for i, a in enumerate(r.alcada, 1):
        p += _fonte_conhecida(f"alcada[{i}]", a.fonte, a.trecho, nomes)
    for nome, v in (("teto", r.teto), ("custo_incorrido", r.custo_incorrido)):
        if v is not None:
            p += _fonte_conhecida(nome, v.fonte, v.trecho, nomes)
            if v.valor <= 0:
                p.append(f"{nome}: valor precisa ser positivo")
    if rito == "assuncao" and r.situacao is None:
        p.append("Assunção: diga a situação do projeto (qualificar, execucao, …) — ou a lacuna")
    for i, lac in enumerate(r.lacunas, 1):
        if not (lac.descricao.strip() and lac.consequencia.strip()):
            p.append(f"lacuna {i}: sem descrição ou sem consequência de seguir sem (Art. 9)")
    return p


class RiscoInicial(RiscoProposto):
    categoria: CategoriaRisco = Field(
        description="investir / nao_investir (Abertura); heranca (Assunção); execucao"
    )
    fonte: str | None = None
    trecho: str | None = None


class RiscosIniciais(BaseModel):
    """prumo-riscos — riscos iniciais (G0) ou de herança (GA). O motor converte as notas."""

    riscos: list[RiscoInicial]
    observacao: str


def validar_riscos_iniciais(r: RiscosIniciais, nomes: set[str], rito: EscolhaRito) -> list[str]:
    p = []
    categorias = {x.categoria for x in r.riscos}
    if rito == "abertura" and not {"investir", "nao_investir"} <= categorias:
        p.append("Abertura: nomeie riscos de investir E de não investir (checklist do G0)")
    if rito == "assuncao" and "heranca" not in categorias:
        p.append("Assunção: nomeie os riscos de herança (checklist do GA)")
    for i, x in enumerate(r.riscos, 1):
        vazios = [c for c in ("causa", "evento", "efeito") if not getattr(x, c).strip()]
        if vazios:
            p.append(f"risco {i}: sem {', '.join(vazios)} — risco sem causa não está gerenciado")
        p += _fonte_conhecida(f"risco {i}", x.fonte, x.trecho, nomes)
    return p
