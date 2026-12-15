"""Papéis do projeto e alçada verificada: quem decide é quem tem o papel (Art. 2).

O método nomeia os papéis da governança — patrocinador, CCB, gerente do projeto (GP), PMO /
revisor independente, aceitante do cliente, partes interessadas — e diz que a autoridade precisa
estar registrada (`prumo-iniciacao`: sem fonte, `[SEM ALÇADA FORMALIZADA]` e todo veredito vira
recomendação). Aqui:

- o papel se atribui (ou se retira) com a fonte: o termo de abertura, o plano (RACI, comunicação)
  ou uma ata — aprovados —, e a pessoa tem de **aparecer no documento** ou ser quem o aprovou:
  dizer que tem papel não é ter;
- na decisão de um rito, a API confere a alçada: com papéis registrados, quem não tem o papel
  exigido é recusado; sem papéis, a decisão passa e a ata registra `[SEM ALÇADA FORMALIZADA]`;
- aceite de entrega, com papéis registrados, só do aceitante ou do patrocinador;
- **quórum do CCB** (decidido em 12/12/2026, achado 33): cada projeto registra quantos membros a ata
  da reunião precisa nomear, com a fonte; sem registro, vale 1 e a ata diz que não está
  formalizado. Com quórum 2 ou mais, a decisão do CCB cita a ata (GOV aprovada) e o motor confere
  os nomes. Vale no pedido fora da base e no G3;
- **quem pediu a mudança não a aprova sozinho**: no pedido, o solicitante; no G3, o GP do ciclo.
  Pode decidir se a ata da reunião nomeia outra pessoa com alçada.
"""

# Sem `from __future__ import annotations`, como em app.py: o FastAPI lê as anotações das rotas.
import unicodedata
from datetime import date
from typing import TYPE_CHECKING, Annotated, Any, Literal

from fastapi import Body, FastAPI
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from prumo_motor.api.registro import PapelRegistrado, QuorumRegistrado, Registro
from prumo_motor.biblioteca.modelo import RefVersao, Tema
from prumo_motor.grafos.esquemas import _nome_de_pessoa
from prumo_motor.grafos.rito import EntradaRecusada, problemas_pydantic

if TYPE_CHECKING:
    from prumo_motor.api.app import Componentes
    from prumo_motor.biblioteca.servico import Biblioteca

Papel = Literal["patrocinador", "ccb", "gp", "pmo", "aceitante", "parte_interessada"]
NOMES: dict[str, str] = {
    "patrocinador": "Patrocinador",
    "ccb": "CCB (comitê de mudanças)",
    "gp": "Gerente do projeto",
    "pmo": "PMO / revisor independente",
    "aceitante": "Aceitante do cliente",
    "parte_interessada": "Parte interessada",
}
# Quem decide em cada rito (AGENTS.md §3, prumo-gates): G0/GA e G4 o patrocinador; o pedido fora
# da base, o CCB (ou o patrocinador, acima dele); o G3, a alçada do projeto.
ALCADA: dict[str, tuple[str, ...]] = {
    "entrada": ("patrocinador",),
    "pedido": ("ccb", "patrocinador"),
    "controle": ("patrocinador", "ccb"),
    "encerramento": ("patrocinador",),
}
SEM_ALCADA = "[SEM ALÇADA FORMALIZADA]"
# Decisões de mudança (pedido fora da base, G3): o CCB decide com o quórum do projeto, e quem pediu
# a mudança não a aprova sozinho.
MUDANCA = ("pedido", "controle")


def _dobrar(texto: str) -> str:
    sem = unicodedata.normalize("NFD", texto)
    return " ".join("".join(c for c in sem if not unicodedata.combining(c)).casefold().split())


class NovoPapel(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    papel: Papel
    pessoa: str
    ativo: bool = True
    desde: date
    fonte: str = Field(min_length=1, description="termo de abertura, RACI, plano ou ata")
    motivo: str | None = None

    @field_validator("pessoa")
    @classmethod
    def _pessoa(cls, v: str) -> str:
        return _nome_de_pessoa(v, "pessoa")


class NovoQuorum(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    quorum: int = Field(ge=1, le=9, description="membros do CCB que a ata precisa nomear")
    vigente_desde: date
    fonte: str = Field(min_length=1, description="termo de abertura, plano de mudanças ou ata")
    motivo: str = Field(min_length=10)


def quorum_vigente(registro: Registro, projeto: str) -> QuorumRegistrado | None:
    qs = registro.quoruns(projeto)
    return qs[-1] if qs else None


def quorum_json(q: QuorumRegistrado | None) -> dict[str, Any] | None:
    if q is None:
        return None
    return {
        "versao": q.versao,
        "quorum": q.quorum,
        "vigente_desde": q.vigente_desde.isoformat(),
        "fonte": q.fonte,
        "motivo": q.motivo,
        "registrado_por": q.registrado_por,
    }


def vigentes(papeis: list[PapelRegistrado], dia: date | None = None) -> list[PapelRegistrado]:
    """Quem tem cada papel: o último registro de cada (papel, pessoa), se ativo."""
    ultimo: dict[tuple[str, str], PapelRegistrado] = {}
    for x in sorted(papeis, key=lambda x: (x.desde, x.id or 0)):
        if dia is not None and x.desde > dia:
            continue
        ultimo[(x.papel, _dobrar(x.pessoa))] = x
    ordem = list(NOMES)  # da governança para fora: patrocinador, CCB, GP, PMO, aceitante…
    return sorted(
        (x for x in ultimo.values() if x.ativo), key=lambda x: (ordem.index(x.papel), x.pessoa)
    )


def papel_json(x: PapelRegistrado) -> dict[str, Any]:
    return {
        "papel": x.papel,
        "nome_do_papel": NOMES[x.papel],
        "pessoa": x.pessoa,
        "ativo": x.ativo,
        "desde": x.desde.isoformat(),
        "fonte": x.fonte,
        "motivo": x.motivo,
        "registrado_por": x.registrado_por,
    }


def quem_decide(registro: Registro, projeto: str, tipo_rito: str) -> list[dict[str, str]]:
    """As pessoas com alçada para decidir no rito, pelos papéis registrados."""
    exigidos = ALCADA.get(tipo_rito, ())
    return [
        {"pessoa": x.pessoa, "papel": x.papel, "nome_do_papel": NOMES[x.papel], "fonte": x.fonte}
        for x in vigentes(registro.papeis(projeto))
        if x.papel in exigidos
    ]


def conferir_alcada(
    registro: Registro, projeto: str, tipo_rito: str, quem: str
) -> tuple[bool, str]:
    """(passa?, o que vai para a ata). Sem papéis registrados no projeto, passa — e a ata diz."""
    if not vigentes(registro.papeis(projeto)):
        return True, f"{SEM_ALCADA} — o projeto não tem papéis registrados"
    alcada = quem_decide(registro, projeto, tipo_rito)
    alvo = _dobrar(quem or "")
    for x in alcada:
        if _dobrar(x["pessoa"]) == alvo:
            return True, f"{x['nome_do_papel']} registrado ({x['fonte']})"
    nomes = ", ".join(f"{x['pessoa']} ({x['nome_do_papel'].lower()})" for x in alcada)
    exigidos = " ou ".join(NOMES[p].lower() for p in ALCADA.get(tipo_rito, ()))
    return False, (
        f"quem: {quem} não tem a alçada desta decisão ({exigidos}) — "
        + (f"alçada registrada: {nomes}" if nomes else "nenhum papel com essa alçada registrado")
        + " (Art. 2)"
    )


def quem_pediu(tipo_rito: str, estado: dict[str, Any]) -> str | None:
    """Quem pediu a mudança: no pedido, o solicitante; no G3, o GP que conduz o ciclo."""
    if tipo_rito == "pedido":
        return estado.get("solicitante")
    if tipo_rito == "controle":
        return (estado.get("entrada") or {}).get("gp")
    return None


def _nome_base(texto: str) -> str:
    """'Paula Reis (coordenação de operações)' → 'paula reis'."""
    return _dobrar(texto.split(" (")[0])


def _ata_da_reuniao(bib: "Biblioteca", projeto: str, texto: str) -> tuple[str, str]:
    """(ref, conteúdo) da ata da reunião do CCB; EntradaRecusada se não for ata aprovada."""
    ref, a, versao, problemas = _fonte(bib, projeto, texto, "ata_ccb", (Tema.GOVERNANCA,), "ata")
    if problemas or a is None or versao is None:
        raise EntradaRecusada(problemas)
    return str(ref), versao.conteudo


def conferir_decisao(
    bib: "Biblioteca",
    registro: Registro,
    projeto: str,
    tipo_rito: str,
    quem: str,
    ata_ccb: str | None = None,
    quem_pediu: str | None = None,
) -> tuple[bool, str]:
    """A alçada, o quórum do CCB e o conflito de quem pediu: (passa?, o que vai para a ata)."""
    mudanca = tipo_rito in MUDANCA
    pediu = mudanca and bool(quem_pediu) and _nome_base(quem_pediu or "") == _dobrar(quem)
    atuais = vigentes(registro.papeis(projeto))
    if not atuais:
        if pediu:
            return False, (
                f"quem: {quem} pediu esta mudança e não a aprova sozinho — outra pessoa com "
                "alçada decide (Art. 2)"
            )
        return True, f"{SEM_ALCADA} — o projeto não tem papéis registrados"
    ok, nota = conferir_alcada(registro, projeto, tipo_rito, quem)
    if not ok or not mudanca:
        return ok, nota
    ref_ata, conteudo = _ata_da_reuniao(bib, projeto, ata_ccb) if ata_ccb else (None, None)

    def na_ata(papeis: tuple[str, ...]) -> set[str]:
        if conteudo is None:
            return set()
        texto = _dobrar(conteudo)
        return {x.pessoa for x in atuais if x.papel in papeis and _dobrar(x.pessoa) in texto}

    eu = _dobrar(quem)
    como_ccb = not any(x.papel == "patrocinador" and _dobrar(x.pessoa) == eu for x in atuais)
    q = quorum_vigente(registro, projeto)
    exigido = q.quorum if q else 1
    membros = na_ata(("ccb",))
    partes = [nota]
    if como_ccb and q is not None and exigido >= 2:
        if conteudo is None:
            return False, (
                f"ata_ccb: o quórum do CCB é {exigido} ({q.fonte}) — cite a ata da reunião (GOV "
                "aprovada) que nomeia os membros presentes"
            )
        if eu not in {_dobrar(m) for m in membros}:
            return False, (
                f"quem: {quem} não está na {ref_ata} — a decisão do CCB é registrada por membro "
                "presente na reunião"
            )
        if len(membros) < exigido:
            nomes = ", ".join(sorted(membros)) or "nenhum"
            return False, (
                f"ata_ccb: {ref_ata} nomeia {len(membros)} membro(s) do CCB ({nomes}); o quórum "
                f"é {exigido} ({q.fonte})"
            )
        partes.append(f"quórum {exigido} ({q.fonte}): {', '.join(sorted(membros))} na {ref_ata}")
    elif como_ccb:
        partes.append(
            "quórum do CCB não formalizado (vale 1)" if q is None else f"quórum 1 ({q.fonte})"
        )
    if pediu:
        outros = sorted(x for x in na_ata(ALCADA[tipo_rito]) if _dobrar(x) != eu)
        if not outros:
            return False, (
                f"quem: {quem} pediu esta mudança e não a aprova sozinho — outro membro do CCB ou "
                "o patrocinador decide, ou cite em ata_ccb a ata da reunião com os demais (Art. 2)"
            )
        partes.append(f"pedida por {quem}; aprovada também por {', '.join(outros)} na {ref_ata}")
    return True, " · ".join(partes)


def pode_aceitar(registro: Registro, projeto: str, quem: str) -> bool:
    """Aceite de entrega: com papéis registrados, só aceitante ou patrocinador."""
    atuais = vigentes(registro.papeis(projeto))
    if not atuais:
        return True
    alvo = _dobrar(quem)
    return any(
        x.papel in ("aceitante", "patrocinador") and _dobrar(x.pessoa) == alvo for x in atuais
    )


def conferir_revisor(registro: Registro, projeto: str, corpo: dict[str, Any]) -> list[str]:
    """O revisor independente não é GP registrado do projeto (independência)."""
    revisor = corpo.get("revisor_independente")
    if not isinstance(revisor, str) or not revisor.strip():
        return []
    gps = {_dobrar(x.pessoa) for x in vigentes(registro.papeis(projeto)) if x.papel == "gp"}
    if _dobrar(revisor) in gps:
        return [
            f"revisor_independente: {revisor.strip()} é gerente do projeto registrado — quem "
            "gerencia não assegura o próprio projeto (independência)"
        ]
    return []


DE_GOVERNANCA = (Tema.INICIACAO, Tema.PLANEJAMENTO, Tema.GOVERNANCA)


def _fonte(
    bib: "Biblioteca",
    slug: str,
    texto: str,
    campo: str,
    temas: tuple[Tema, ...] = DE_GOVERNANCA,
    o_que: str = "termo de abertura, plano (RACI, mudanças) nem ata",
) -> tuple[RefVersao | None, Any, Any, list[str]]:
    """(ref, artefato, versão, problemas): a fonte está no catálogo, é do tema e está aprovada."""
    try:
        ref = RefVersao.ler(texto)
    except ValueError:
        return None, None, None, [f"{campo}: escreva a referência, como {temas[-1].prefixo}-001 v1"]
    acervo = bib.acervo(slug)
    a, versao = acervo.artefato(ref.id), acervo.versao(ref)
    if a is None or versao is None:
        return ref, None, None, [f"{campo}: {ref} não está no catálogo do projeto (Art. 4)"]
    if a.tema not in temas:
        return ref, a, versao, [f"{campo}: {ref} não é {o_que}"]
    if ref.versao not in a.aprovacoes:
        return ref, a, versao, [f"{campo}: {ref} não está aprovado"]
    return ref, a, versao, []


def validar(c: "Componentes", slug: str, n: NovoPapel) -> list[str]:
    problemas: list[str] = []
    if n.desde > c.bib.hoje():
        problemas.append("desde: no futuro — registre o papel já atribuído")
    atuais = {(x.papel, _dobrar(x.pessoa)) for x in vigentes(c.registro.papeis(slug))}
    chave = (n.papel, _dobrar(n.pessoa))
    if n.ativo and chave in atuais:
        problemas.append(f"{n.pessoa} já é {NOMES[n.papel].lower()} do projeto")
    if not n.ativo and chave not in atuais:
        problemas.append(f"{n.pessoa} não é {NOMES[n.papel].lower()} do projeto — nada a retirar")
    ref, a, versao, erros = _fonte(c.bib, slug, n.fonte, "fonte")
    if erros:
        if "não é termo" in erros[0]:
            erros = [erros[0] + " — o papel sai do documento que o atribui"]
        return [*problemas, *erros]
    if n.ativo:
        aprovador = a.aprovacoes.get(ref.versao) or ""
        if _dobrar(n.pessoa) not in _dobrar(versao.conteudo) and _dobrar(n.pessoa) != _dobrar(
            aprovador
        ):
            problemas.append(
                f"pessoa: {n.pessoa} não aparece em {ref} nem o aprovou — o papel sai do "
                "documento que nomeia a pessoa (dizer que tem não é ter)"
            )
    return problemas


def validar_quorum(c: "Componentes", slug: str, n: NovoQuorum) -> tuple[int, list[str]]:
    qs = c.registro.quoruns(slug)
    problemas: list[str] = []
    if n.vigente_desde > c.bib.hoje():
        problemas.append("vigente_desde: no futuro — registre o quórum já aprovado")
    if qs and n.vigente_desde < qs[-1].vigente_desde:
        problemas.append(f"vigente_desde: antes da versão {qs[-1].versao}")
    if qs and qs[-1].quorum == n.quorum:
        problemas.append(f"quorum: {n.quorum} já é o quórum vigente")
    membros = [x for x in vigentes(c.registro.papeis(slug)) if x.papel == "ccb"]
    if n.quorum > max(1, len(membros)):
        problemas.append(
            f"quorum: {n.quorum} é mais que os {len(membros)} membro(s) do CCB registrados — "
            "registre os membros antes, ou o CCB nunca decide"
        )
    problemas += _fonte(c.bib, slug, n.fonte, "fonte")[3]
    return len(qs) + 1, problemas


CorpoPapel = Annotated[dict[str, Any], Body()]


def rotas_papeis(app: FastAPI, c: "Componentes", ler: Any, operar: Any) -> None:
    @app.get("/projetos/{slug}/papeis")
    def listar(slug: str, _: ler) -> dict[str, Any]:
        c.bib.acervo(slug)
        todos = c.registro.papeis(slug)
        return {
            "atuais": [papel_json(x) for x in vigentes(todos)],
            "historico": [papel_json(x) for x in todos],
            "papeis": NOMES,
            "alcada": {k: [NOMES[p] for p in v] for k, v in ALCADA.items()},
            "quorum_ccb": quorum_json(quorum_vigente(c.registro, slug)),
            "quoruns": [quorum_json(q) for q in c.registro.quoruns(slug)],
        }

    @app.post("/projetos/{slug}/papeis/quorum-ccb", status_code=201)
    def registrar_quorum(slug: str, corpo: CorpoPapel, quem: operar) -> dict[str, Any]:
        try:
            n = NovoQuorum.model_validate(corpo)
        except ValidationError as e:
            raise EntradaRecusada(problemas_pydantic(e)) from e
        versao, problemas = validar_quorum(c, slug, n)
        if problemas:
            raise EntradaRecusada(problemas)
        q = c.registro.gravar_quorum(
            QuorumRegistrado(
                projeto=slug,
                versao=versao,
                registrado_por=quem.nome,
                registrado_em=c.agora(),
                **n.model_dump(),
            )
        )
        return quorum_json(q) or {}

    @app.post("/projetos/{slug}/papeis", status_code=201)
    def registrar(slug: str, corpo: CorpoPapel, quem: operar) -> dict[str, Any]:
        try:
            n = NovoPapel.model_validate(corpo)
        except ValidationError as e:
            raise EntradaRecusada(problemas_pydantic(e)) from e
        problemas = validar(c, slug, n)
        if problemas:
            raise EntradaRecusada(problemas)
        x = c.registro.gravar_papel(
            PapelRegistrado(
                projeto=slug,
                registrado_por=quem.nome,
                registrado_em=c.agora(),
                **n.model_dump(),
            )
        )
        return papel_json(x)
