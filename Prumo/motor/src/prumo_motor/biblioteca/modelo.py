"""Biblioteca do projeto — o modelo.

Fonte: `comum/biblioteca-do-projeto.md` (estrutura, IDs, nome datado, proveniência, catálogo,
linhagem, fontes externas, saúde), `prumo-curador/SKILL.md` e os templates
`prumo-curador/templates/biblioteca-catalogo.md` e `biblioteca-historico.md`.

Tudo aqui é imutável. Quem muda o acervo é `operacoes.py`, que devolve um `Delta`; quem grava é o
armazém. Versão, aprovação, histórico, avaliação de impacto e varredura só recebem acréscimo.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date
from enum import Enum, StrEnum

from prumo_motor.dominio.ritos import Gate


class Tema(StrEnum):
    INICIACAO = "01-iniciacao"
    QUALIFICACAO = "02-qualificacao"
    PLANEJAMENTO = "03-planejamento"
    CUSTOS = "04-custos"
    RISCOS = "05-riscos"
    EXECUCAO = "06-execucao-e-aceites"
    CONTROLE = "07-controle-e-status"
    GOVERNANCA = "08-governanca-e-decisoes"
    AQUISICOES = "09-aquisicoes"
    ENCERRAMENTO = "10-encerramento"
    DIAGNOSTICOS = "11-diagnosticos"
    FONTES = "99-fontes-externas"

    @property
    def prefixo(self) -> str:
        return _PREFIXO[self]

    @classmethod
    def do_prefixo(cls, prefixo: str) -> Tema:
        for tema, p in _PREFIXO.items():
            if p == prefixo:
                return tema
        raise ValueError(f"prefixo desconhecido: {prefixo}")


_PREFIXO = {
    Tema.INICIACAO: "INI",
    Tema.QUALIFICACAO: "QLF",
    Tema.PLANEJAMENTO: "PLA",
    Tema.CUSTOS: "CUS",
    Tema.RISCOS: "RIS",
    Tema.EXECUCAO: "EXE",
    Tema.CONTROLE: "CTL",
    Tema.GOVERNANCA: "GOV",
    Tema.AQUISICOES: "AQU",
    Tema.ENCERRAMENTO: "ENC",
    Tema.DIAGNOSTICOS: "DIA",
    Tema.FONTES: "FON",
}

_RE_ID = re.compile(r"^([A-Z]{3})-(\d{3,})$")
_RE_REF = re.compile(r"^([A-Z]{3}-\d{3,})\s+v(\d+)$")
RE_TIPO = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
RE_SLUG = RE_TIPO

# Só a raiz da árvore dispensa documentos-base (§4): termo de abertura e visão. Fonte externa é
# recebida, não construída sobre outra coisa.
TIPOS_RAIZ = frozenset({"termo-abertura", "visao"})


def validar_id(id_: str) -> str:
    m = _RE_ID.match(id_)
    if not m:
        raise ValueError(f"ID fora do padrão <PREFIXO>-<NNN>: {id_!r}")
    Tema.do_prefixo(m.group(1))
    return id_


def tema_do_id(id_: str) -> Tema:
    return Tema.do_prefixo(validar_id(id_)[:3])


def numero_do_id(id_: str) -> int:
    return int(validar_id(id_)[4:])


def formatar_id(tema: Tema, numero: int) -> str:
    return f"{tema.prefixo}-{numero:03d}"


@dataclass(frozen=True, order=True)
class RefVersao:
    """ID + versão. "A EAP" não serve, porque a EAP mudou três vezes (§4)."""

    id: str
    versao: int

    def __post_init__(self) -> None:
        validar_id(self.id)
        if self.versao < 1:
            raise ValueError(f"{self.id}: versão começa em v1")

    def __str__(self) -> str:
        return f"{self.id} v{self.versao}"

    @classmethod
    def ler(cls, texto: str) -> RefVersao:
        m = _RE_REF.match(texto.strip())
        if not m:
            raise ValueError(f"referência fora do padrão '<ID> v<N>': {texto!r}")
        return cls(m.group(1), int(m.group(2)))


class Estado(StrEnum):
    RASCUNHO = "Rascunho"
    EM_REVISAO = "Em revisão"
    APROVADO = "Aprovado"
    SUPERADO = "Superado"
    ARQUIVADO = "Arquivado"


ESTADOS_VIGENTES = frozenset({Estado.RASCUNHO, Estado.EM_REVISAO, Estado.APROVADO})


class Classificacao(StrEnum):
    INTERNO = "Interno"
    CONFIDENCIAL_CLIENTE = "Confidencial — cliente"
    RESTRITO = "Restrito"


class CategoriaMotivador(StrEnum):
    GATE = "Gate"
    CADENCIA = "Cadência"
    MUDANCA = "Mudança"
    RISCO = "Risco"
    QUESTAO = "Questão"
    DECISAO = "Decisão"
    SOLICITACAO = "Solicitação"
    EXIGENCIA_CONTRATUAL = "Exigência contratual"
    ACHADO_AUDITORIA = "Achado de auditoria"


def normalizar(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9 ]", "", sem_acento.lower()).strip()


# "Motivador: atualização" não é motivador (§5). Palavras que descrevem o documento, não o mundo.
_MOTIVADORES_VAGOS = frozenset(
    {
        "atualizacao",
        "atualizar",
        "update",
        "revisao",
        "ajuste",
        "ajustes",
        "nova versao",
        "melhoria",
        "melhorias",
        "correcao",
        "rotina",
        "manutencao",
    }
)

SEPARADOR = " — "


@dataclass(frozen=True)
class Motivador:
    """Categoria da taxonomia + o que aconteceu no mundo, com o identificador (§5)."""

    categoria: CategoriaMotivador
    descricao: str

    def __post_init__(self) -> None:
        if not self.descricao.strip():
            raise ValueError("motivador sem descrição: diga o que aconteceu no mundo (§5)")
        if normalizar(self.descricao) in _MOTIVADORES_VAGOS:
            raise ValueError(
                f"'{self.descricao}' não é motivador: diga o que aconteceu no mundo que obrigou "
                "o documento a existir ou a mudar (biblioteca §5)"
            )

    def __str__(self) -> str:
        return f"{self.categoria}{SEPARADOR}{self.descricao}"

    @classmethod
    def ler(cls, texto: str) -> Motivador:
        texto = texto.strip()
        for categoria in sorted(CategoriaMotivador, key=lambda c: -len(c.value)):
            if texto.startswith(categoria.value):
                resto = texto[len(categoria.value) :].lstrip(" —-:").strip()
                return cls(categoria, resto)
        raise ValueError(f"motivador fora da taxonomia da biblioteca §5: {texto!r}")


class Precedencia(Enum):
    """Precedência da fonte (Art. 1): contrato > ata > plano > e-mail > sistema > verbal."""

    CONTRATO = (1, "Contrato")
    ATA_ASSINADA = (2, "Ata assinada")
    PLANO = (3, "Plano")
    EMAIL = (4, "E-mail")
    DADO_DE_SISTEMA = (5, "Dado de sistema")
    VERBAL = (6, "Verbal")

    @property
    def ordem(self) -> int:
        return self.value[0]

    @property
    def rotulo(self) -> str:
        return self.value[1]

    @classmethod
    def do_rotulo(cls, rotulo: str) -> Precedencia:
        for p in cls:
            if p.rotulo == rotulo.strip():
                return p
        raise ValueError(f"precedência desconhecida: {rotulo!r}")


@dataclass(frozen=True)
class Ponteiro:
    """Fonte que não se guarda: onde está, quem dá acesso, quando foi lida, o que diz (§7)."""

    onde_esta: str
    quem_da_acesso: str
    data_consulta: date
    resumo: str

    def __post_init__(self) -> None:
        if not (self.onde_esta.strip() and self.quem_da_acesso.strip() and self.resumo.strip()):
            raise ValueError("ponteiro precisa de onde está, quem dá acesso e resumo (§7)")


@dataclass(frozen=True)
class Versao:
    """Uma versão de um artefato. Imutável: a v2 não sobrescreve a v1, nasce ao lado (§3)."""

    id: str
    numero: int
    documento: str
    tipo: str
    data_inclusao: date
    motivador: Motivador
    bases: tuple[RefVersao, ...]
    autor: str
    classificacao: Classificacao
    conteudo: str
    gate: Gate | None = None
    data_evento: date | None = None
    data_inferida: str | None = None
    base_nao_rastreada: bool = False
    precedencia: Precedencia | None = None
    ponteiro: Ponteiro | None = None

    def __post_init__(self) -> None:
        validar_id(self.id)
        if not RE_TIPO.match(self.tipo):
            raise ValueError(f"tipo fora do padrão kebab-case: {self.tipo!r}")

    @property
    def ref(self) -> RefVersao:
        return RefVersao(self.id, self.numero)

    @property
    def tema(self) -> Tema:
        return tema_do_id(self.id)

    @property
    def nome_arquivo(self) -> str:
        """`AAAA-MM-DD_<tipo>_v<N>.md` — a data é a de inclusão desta versão (§3)."""
        return f"{self.data_inclusao.isoformat()}_{self.tipo}_v{self.numero}.md"

    @property
    def caminho(self) -> str:
        return f"{self.tema}/{self.nome_arquivo}"


@dataclass(frozen=True)
class Artefato:
    """Uma linha do catálogo: o ID e todas as suas versões; a última é a que o catálogo aponta."""

    id: str
    tipo: str
    versoes: tuple[Versao, ...]
    estado: Estado
    aprovacoes: Mapping[int, str] = field(default_factory=dict)
    superado_por: RefVersao | None = None
    saida_em: date | None = None
    motivo_saida: str | None = None

    @property
    def ultima(self) -> Versao:
        return self.versoes[-1]

    @property
    def tema(self) -> Tema:
        return tema_do_id(self.id)

    @property
    def documento(self) -> str:
        return self.ultima.documento

    @property
    def vigente(self) -> bool:
        return self.estado in ESTADOS_VIGENTES

    @property
    def aprovador(self) -> str | None:
        return self.aprovacoes.get(self.ultima.numero)

    def versao(self, numero: int) -> Versao | None:
        return next((v for v in self.versoes if v.numero == numero), None)


class TipoEvento(StrEnum):
    CRIADO = "CRIADO"
    REVISADO = "REVISADO"
    SUPERADO = "SUPERADO"
    APROVADO = "APROVADO"
    IMPORTADO = "IMPORTADO"
    MIGRADO = "MIGRADO"
    ARQUIVADO = "ARQUIVADO"
    CORRIGIDO = "CORRIGIDO"
    IMPACTO_AVALIADO = "IMPACTO AVALIADO"
    VARREDURA = "VARREDURA"


@dataclass(frozen=True)
class Evento:
    """Uma linha do `HISTORICO.md`: somente acréscimo; correção é evento `CORRIGIDO` novo."""

    data: date
    tipo: TipoEvento
    id: str | None
    versao: int | None
    motivador: str
    bases: str
    solicitado_por: str
    gate: Gate | None = None


class ClassificacaoImpacto(StrEnum):
    CONTINUA_VALIDO = "continua válido"
    PRECISA_REVISAO = "precisa de revisão"
    OBSOLETO = "obsoleto"


@dataclass(frozen=True)
class AvaliacaoImpacto:
    """Resultado da varredura de derivados para um documento (§6; curador, passo 4)."""

    data: date
    derivado: RefVersao
    base_nova: RefVersao
    classificacao: ClassificacaoImpacto
    avaliado_por: str


class TipoPendencia(StrEnum):
    LACUNA = "lacuna"
    REVISAO = "revisão de derivado"
    FONTE_DECLARADA = "fonte declarada não localizada"


class EstadoPendencia(StrEnum):
    ABERTA = "aberta"
    RESOLVIDA = "resolvida"
    NAO_RECONSTITUIVEL = "não reconstituível"


@dataclass(frozen=True)
class Pendencia:
    """Item de "Pendências do acervo" (catálogo §4). A lacuna também é informação.

    Só sai da lista por reconstrução com fonte (`RESOLVIDA`, apontando o artefato) ou por
    `[NÃO RECONSTITUÍVEL — decisão GOV-xxx]` — nunca por desistência silenciosa.
    """

    numero: int
    tipo: TipoPendencia
    descricao: str
    por_que_importa: str
    consequencia: str
    dono: str
    prazo: date
    aberta_em: date | None  # None só em pendência importada sem data: não se inventa (Art. 9)
    gate: Gate | None = None
    referencia: RefVersao | None = None
    caminho_esperado: str | None = None
    estado: EstadoPendencia = EstadoPendencia.ABERTA
    resolucao: str | None = None
    encerrada_em: date | None = None

    def __post_init__(self) -> None:
        faltando = [
            nome
            for nome, valor in (
                ("o que falta", self.descricao),
                ("por que importa", self.por_que_importa),
                ("consequência de seguir sem", self.consequencia),
                ("dono", self.dono),
            )
            if not valor.strip()
        ]
        if faltando:
            raise ValueError(f"pendência #{self.numero} sem {', '.join(faltando)} (Art. 9)")
        if self.tipo is TipoPendencia.FONTE_DECLARADA and not self.caminho_esperado:
            raise ValueError(
                "fonte declarada e não localizada entra com o caminho onde deve ser colocada"
            )

    @property
    def aberta(self) -> bool:
        return self.estado is EstadoPendencia.ABERTA


class Verificacao(Enum):
    """As nove verificações de saúde (biblioteca §9), na ordem do método."""

    ORFAO = (1, "Artefato na pasta sem linha no catálogo")
    LINK_QUEBRADO = (2, "Linha no catálogo sem arquivo no caminho")
    VERSAO_INEXISTENTE = (3, "Documentos-base citando versão que não existe")
    BASE_SUPERADA = (4, "Artefato vigente cuja base foi superada")
    DUPLICIDADE = (5, "Dois artefatos vigentes do mesmo tipo")
    TEMA_VAZIO = (6, "Tema obrigatório vazio perto do gate")
    FON_AUSENTE = (7, "`FON` citado como fonte e ausente")
    FONTE_NUNCA_LOCALIZADA = (8, "Fonte declarada por alguém e nunca localizada")
    SEM_DECISAO_GOV = (9, "`[NÃO RECONSTITUÍVEL]` sem decisão `GOV` registrada")

    @property
    def ordem(self) -> int:
        return self.value[0]

    @property
    def texto(self) -> str:
        return self.value[1]


class Conclusao(StrEnum):
    CONFIAVEL = "acervo confiável"
    COM_RESSALVAS = "com ressalvas"
    NAO_CONFIAVEL = "não confiável"


@dataclass(frozen=True)
class ItemSaude:
    verificacao: Verificacao
    itens: tuple[str, ...]

    @property
    def ok(self) -> bool:
        return not self.itens


@dataclass(frozen=True)
class ResultadoVarredura:
    data: date
    gate: Gate
    verificacoes: tuple[ItemSaude, ...]
    conclusao: Conclusao
    vigentes: int
    pendencias_abertas: int

    def item(self, verificacao: Verificacao) -> ItemSaude:
        return next(i for i in self.verificacoes if i.verificacao is verificacao)


@dataclass(frozen=True)
class Projeto:
    slug: str
    nome: str
    curador: str
    criado_em: date

    def __post_init__(self) -> None:
        if not RE_SLUG.match(self.slug):
            raise ValueError(f"slug fora do padrão kebab-case: {self.slug!r}")
        if not (self.nome.strip() and self.curador.strip()):
            raise ValueError("projeto precisa de nome e de curador (GP)")

    @property
    def raiz(self) -> str:
        return f"biblioteca-{self.slug}"


@dataclass(frozen=True)
class Acervo:
    """Fotografia completa da biblioteca de um projeto. Regras operam sobre ela; nada a altera."""

    projeto: Projeto
    artefatos: Mapping[str, Artefato] = field(default_factory=dict)
    historico: tuple[Evento, ...] = ()
    avaliacoes: tuple[AvaliacaoImpacto, ...] = ()
    pendencias: tuple[Pendencia, ...] = ()
    varreduras: tuple[ResultadoVarredura, ...] = ()

    def artefato(self, id_: str) -> Artefato | None:
        return self.artefatos.get(id_)

    def versao(self, ref: RefVersao) -> Versao | None:
        a = self.artefatos.get(ref.id)
        return a.versao(ref.versao) if a else None

    def vigentes(self) -> list[Artefato]:
        return sorted(
            (a for a in self.artefatos.values() if a.vigente), key=lambda a: (a.tema, a.id)
        )

    def todos(self) -> list[Artefato]:
        return sorted(self.artefatos.values(), key=lambda a: (a.tema, a.id))

    def derivados(self, id_: str) -> list[Artefato]:
        """Vigentes cuja versão atual se apoia em alguma versão de `id_` — "deu origem a" (§6)."""
        return [
            a for a in self.vigentes() if a.id != id_ and any(b.id == id_ for b in a.ultima.bases)
        ]

    def proximo_id(self, tema: Tema) -> str:
        usados = [numero_do_id(i) for i in self.artefatos if tema_do_id(i) is tema]
        return formatar_id(tema, max(usados, default=0) + 1)

    def pendencia(self, numero: int) -> Pendencia | None:
        return next((p for p in self.pendencias if p.numero == numero), None)

    def proximo_numero_pendencia(self) -> int:
        return max((p.numero for p in self.pendencias), default=0) + 1

    @property
    def ultima_varredura(self) -> ResultadoVarredura | None:
        return self.varreduras[-1] if self.varreduras else None
