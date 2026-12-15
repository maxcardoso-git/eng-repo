"""Esquemas dos ritos: o que entra (validado antes do grafo) e o que cada nó de IA devolve.

Entradas são pydantic para a API (F4) receber JSON e devolver 422 com a lista de problemas. Saídas
de IA são pydantic para o adaptador exigir saída estruturada; as regras que o esquema não expressa
ficam nos validadores `validar_*`, que devolvem a lista de problemas para a segunda chance.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator

from prumo_motor.biblioteca.modelo import Classificacao, RefVersao, normalizar
from prumo_motor.biblioteca.operacoes import PENDENTE_A_DESIGNAR, e_escritorio
from prumo_motor.dominio import evm
from prumo_motor.dominio.limiares import Limiares
from prumo_motor.grafos.evidencia import numeros_sem_fonte

# O que não nomeia ninguém: pronome, coletivo vago ou marca de teste. A ata diz quem decidiu e o
# registro diz quem responde (Art. 2) — "eu" ou "o time" não dizem. Comparado já normalizado (sem
# acento, caixa baixa, sem pontuação): "Nós", "n/a" e "-" caem aqui.
NAO_NOMEIA = frozenset(
    {
        "eu",
        "mim",
        "nos",
        "a gente",
        "voce",
        "voces",
        "ele",
        "ela",
        "eles",
        "elas",
        "cliente",
        "o cliente",
        "time",
        "o time",
        "equipe",
        "a equipe",
        "todos",
        "alguem",
        "ninguem",
        "fulano",
        "fulano de tal",
        "teste",
        "test",
        "na",
        "nao sei",
    }
)


def _nome_de_pessoa(valor: str, campo: str) -> str:
    v = valor.strip()
    if not v:
        raise ValueError(f"{campo} precisa de um nome")
    if v == PENDENTE_A_DESIGNAR or e_escritorio(v):
        raise ValueError(
            f"{campo}: o escritório não decide nem estima pelo projeto (Arts. 2, 3, 9)"
        )
    if " ".join(normalizar(v).split()) in NAO_NOMEIA or sum(c.isalpha() for c in v) < 2:
        raise ValueError(
            f"{campo}: “{v}” não nomeia uma pessoa — escreva o nome de quem responde (Art. 2)"
        )
    return v


def _ref(valor: str) -> str:
    return str(RefVersao.ler(valor))


# ---------------------------------------------------------------------------------------------
# Entradas


class Entrada(BaseModel):
    """Entrada de gente: espaços nas pontas não contam como conteúdo."""

    model_config = ConfigDict(str_strip_whitespace=True)


class MedicaoEntrada(Entrada):
    vp: float = Field(ge=0)
    va: float = Field(ge=0)
    cr: float = Field(ge=0)
    ont: float = Field(gt=0)

    def dominio(self) -> evm.Medicao:
        return evm.Medicao(vp=self.vp, va=self.va, cr=self.cr, ont=self.ont)


class Calibracao(Entrada):
    """Limiares calibrados no G1 (Parte B da constituição). Sem calibração, valem os defaults."""

    fonte: str = Field(min_length=1)
    valores: dict[str, float]


class ContextoPedido(Entrada):
    """O que o rito precisa saber do projeto. Cada número aponta o artefato de onde veio (Art. 6).

    `T` não é entrada: é a tolerância de custo × ONT (glossário §5), calibrada ou default.
    """

    gp: str
    alcada: str = Field(min_length=1, description="quem decide: CCB, patrocinador — com a fonte")
    eap: str
    registro_riscos: str
    linha_de_base_custos: str
    fonte_medicao: str = Field(description="status do período de onde vêm medição, VP e série")
    medicao: MedicaoEntrada
    serie_idc: list[float] = Field(min_length=1)
    vp_restante_periodo: float = Field(ge=0)
    comprometido_periodo: float = Field(ge=0)
    plano_de_recuperacao: str | None = None
    contingencia_disponivel_com_dono: float = Field(default=0.0, ge=0)
    limiares: Calibracao | None = None
    classificacao: Classificacao = Classificacao.CONFIDENCIAL_CLIENTE

    @field_validator("gp")
    @classmethod
    def _gp(cls, v: str) -> str:
        return _nome_de_pessoa(v, "gp")

    @field_validator("eap", "registro_riscos", "linha_de_base_custos", "fonte_medicao")
    @classmethod
    def _refs(cls, v: str) -> str:
        return _ref(v)

    @field_validator("limiares")
    @classmethod
    def _limiares(cls, v: Calibracao | None) -> Calibracao | None:
        if v is not None:
            try:
                Limiares().calibrar(v.fonte, **v.valores)
            except KeyError as e:
                raise ValueError(e.args[0]) from e
        return v

    def limiares_dominio(self) -> Limiares:
        if self.limiares is None:
            return Limiares()
        return Limiares().calibrar(self.limiares.fonte, **self.limiares.valores)


class Estimativa(Entrada):
    """Estimativa do incremento, de quem executa. O escritório não estima no lugar (Art. 9)."""

    valor: float = Field(gt=0, description="R$")
    base: str = Field(min_length=1, description="análoga, paramétrica, três pontos, bottom-up")
    quem: str = Field(description="quem estimou — a equipe que executa")

    @field_validator("quem")
    @classmethod
    def _quem(cls, v: str) -> str:
        return _nome_de_pessoa(v, "quem")

    @field_validator("base")
    @classmethod
    def _base(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("estimativa sem base declarada não é número (Art. 6)")
        return v.strip()


class Decisao(Entrada):
    """Decisão nominal no portão do rito (CCB ou patrocinador)."""

    escolha: str = Field(description="letra da alternativa escolhida")
    quem: str
    papel: str = Field(min_length=1)
    observacao: str | None = None
    risco_aceito: str | None = Field(
        default=None,
        description="obrigatório quando a escolha contraria a recomendação: risco e reserva",
    )
    registrado_por: str | None = Field(
        default=None,
        description="quem registrou, quando não foi o próprio decisor (a API usa quem está logado)",
    )
    alcada: str | None = Field(
        default=None,
        description="a API preenche: o papel que dá a alçada, ou [SEM ALÇADA FORMALIZADA]",
    )
    ata_ccb: str | None = Field(
        default=None,
        description="ata da reunião do CCB (GOV aprovada): com quórum 2 ou mais, ou quando quem "
        "pediu a mudança decide",
    )

    @field_validator("quem")
    @classmethod
    def _quem(cls, v: str) -> str:
        return _nome_de_pessoa(v, "quem")

    @field_validator("registrado_por")
    @classmethod
    def _registrado_por(cls, v: str | None) -> str | None:
        return None if v is None else _nome_de_pessoa(v, "registrado_por")

    @field_validator("escolha")
    @classmethod
    def _escolha(cls, v: str) -> str:
        return v.strip().upper()


# ---------------------------------------------------------------------------------------------
# Saídas de IA


class Bloqueante(BaseModel):
    pergunta: str
    hipotese: str


class Leitura(BaseModel):
    """prumo-orquestrador — a abertura do contrato de resposta."""

    titulo_curto: str = Field(description="3 a 6 palavras; vira o nome do artefato")
    pedido: str = Field(description="o que foi literalmente pedido")
    necessidade: str = Field(description="o que resolveria a situação")
    dor: str = Field(description="o que dói, para quem, agora")
    para_quem: str = Field(description="pessoa, área ou papel — 'o projeto' não é resposta")
    solucao_embutida: bool = Field(description="o pedido descreve a solução em vez do problema")
    solucao_proposta: str | None = None
    bloqueantes: list[Bloqueante] = Field(description="no máximo 5, cada um com hipótese")
    premissas: list[str] = Field(description="o que está sendo assumido para seguir")


def texto_da_leitura(r: Leitura) -> str:
    partes = [r.titulo_curto, r.pedido, r.necessidade, r.dor, r.para_quem, r.solucao_proposta or ""]
    partes += [f"{b.pergunta} {b.hipotese}" for b in r.bloqueantes]
    return "\n".join(partes + r.premissas)


def validar_leitura(r: Leitura, recebido: str | None = None) -> list[str]:
    """Regras da abertura. Com `recebido` (o pedido enviado à IA, com as fontes), também confere
    que todo valor e toda data da leitura estão nele: a IA repete número, não produz (Art. 6)."""
    p = []
    if len(r.bloqueantes) > 5:
        p.append(f"{len(r.bloqueantes)} bloqueantes: o máximo é 5, só os que mudam o resultado")
    if not r.titulo_curto.strip() or len(r.titulo_curto.split()) > 8:
        p.append("titulo_curto precisa ter de 1 a 8 palavras")
    if r.solucao_embutida and not (r.solucao_proposta or "").strip():
        p.append("solucao_embutida = true exige solucao_proposta")
    if normalizar(r.para_quem) in {"o projeto", "projeto", ""}:
        p.append("para_quem: 'o projeto' não é resposta — pessoa, área ou papel")
    for b in r.bloqueantes:
        if not b.hipotese.strip():
            p.append(f"bloqueante sem hipótese: {b.pergunta!r}")
    if recebido is not None:
        p += [
            f"{x} — número e data só das fontes (Art. 6): tire, ou use o que a fonte diz"
            for x in numeros_sem_fonte(texto_da_leitura(r), recebido)
        ]
    return p


class Releitura(BaseModel):
    leitura: str
    o_que_muda: str = Field(description="o que essa leitura muda na solução e no custo")


class Enquadramento(BaseModel):
    """prumo-resolucao, passo 1 — enquadrar e reenquadrar (Art. 7)."""

    questao_central: str
    para_quem: str
    evidencia: str = Field(description="o que no material sustenta a dor — ou que não há dado")
    releituras: list[Releitura] = Field(description="pelo menos uma, alternativa à solução pedida")
    adotada: str
    porque: str
    descartada: str = Field(description="o enquadramento descartado — ele volta em três meses")


def validar_enquadramento(r: Enquadramento) -> list[str]:
    p = []
    if not r.releituras:
        p.append("produza pelo menos uma releitura alternativa (prumo-resolucao §1)")
    if not r.descartada.strip():
        p.append("registre o enquadramento descartado")
    if not r.adotada.strip() or not r.porque.strip():
        p.append("diga qual leitura adota e por quê")
    return p


class ConsultaBase(BaseModel):
    """prumo-custos, primeiro passo do fluxo de decisão: está na linha de base?"""

    consta_na_linha_de_base: bool
    item_da_eap: str | None = None
    trecho_da_eap: str | None = Field(default=None, description="copiado literalmente da EAP")
    risco_correspondente: str | None = Field(default=None, description="ID no registro")
    trecho_do_registro: str | None = Field(
        default=None, description="copiado literalmente do registro de riscos"
    )
    justificativa: str


def validar_consulta(r: ConsultaBase) -> list[str]:
    p = []
    if r.consta_na_linha_de_base and not (r.trecho_da_eap or "").strip():
        p.append("consta_na_linha_de_base = true exige o trecho literal da EAP")
    if r.risco_correspondente and not (r.trecho_do_registro or "").strip():
        p.append("risco_correspondente exige o trecho literal do registro de riscos")
    if not r.justificativa.strip():
        p.append("justificativa vazia")
    return p


class RiscoProposto(BaseModel):
    causa: str
    evento: str
    efeito: str
    nota_p: int = Field(ge=1, le=5)
    justificativa_p: str
    nota_i: int = Field(ge=1, le=5)
    justificativa_i: str
    resposta_sugerida: str


class RiscosDoPedido(BaseModel):
    """prumo-riscos — riscos que o incremento cria. O motor converte as notas em P e I."""

    riscos: list[RiscoProposto]
    observacao: str = Field(description="obrigatória se a lista vier vazia: por que não há risco")


def validar_riscos(r: RiscosDoPedido) -> list[str]:
    p = []
    if not r.riscos and not r.observacao.strip():
        p.append("nenhum risco novo: explique por quê em observacao")
    for i, x in enumerate(r.riscos, 1):
        vazios = [c for c in ("causa", "evento", "efeito") if not getattr(x, c).strip()]
        if vazios:
            p.append(f"risco {i}: sem {', '.join(vazios)} — risco sem causa não está gerenciado")
    return p


class Alternativa(BaseModel):
    letra: str
    titulo: str
    efeito_custo: str
    efeito_prazo: str
    observacao: str


class Alternativas(BaseModel):
    """prumo-gates — recomendação e alternativas. O GP nunca entrega só o 'não'."""

    alternativas: list[Alternativa]
    recomendada: str
    continuidade: str | None = Field(default=None, description="plano de continuidade, outra letra")
    justificativa: str


def validar_alternativas(r: Alternativas, minimo: int) -> list[str]:
    p = []
    letras = [a.letra.strip().upper() for a in r.alternativas]
    if len(letras) < minimo:
        p.append(f"{len(letras)} alternativa(s): este caso pede pelo menos {minimo}")
    if any(len(x) != 1 or not x.isalpha() for x in letras):
        p.append("cada alternativa tem uma letra: A, B, C…")
    if len(set(letras)) != len(letras):
        p.append("letras repetidas")
    rec = r.recomendada.strip().upper()
    if rec not in letras:
        p.append(f"recomendada '{r.recomendada}' não está entre as alternativas")
    if r.continuidade:
        cont = r.continuidade.strip().upper()
        if cont not in letras:
            p.append(f"continuidade '{r.continuidade}' não está entre as alternativas")
        elif cont == rec:
            p.append("o plano de continuidade é outra alternativa, não a recomendada")
    if not r.justificativa.strip():
        p.append("recomendação sem justificativa")
    return p
