"""Peças que todo rito usa: o nó genérico de agente, a conferência de trecho, a publicação.

**Nó genérico de agente.** Todo passo de IA tem a mesma forma: contexto estável do agente
(constituição + `SKILL.md`), pedido montado pelo código a partir do estado, esquema de saída,
validador de regra. `chamar_agente` faz isso e devolve a saída junto com o registro da chamada, que
entra no estado do rito e na proveniência do artefato. A segunda chance de validação fica no
adaptador (`ia/adaptador.py`), não em arestas do grafo: uma chamada que falha não deixa checkpoint
pela metade, e o nó roda de novo inteiro quando o rito é retomado.

**Trecho ancorado.** Quando a IA afirma que algo está num documento, cita o trecho; o código confere
se o trecho existe no documento (Art. 1). Não confere se o trecho sustenta a afirmação — isso é
julgamento, e fica visível porque o trecho vai para o artefato.

**Publicação idempotente.** Um nó que publica e cai antes do checkpoint roda de novo na retomada.
Cada artefato leva o marcador do rito e a chave do artefato; se já existe artefato vigente com o
marcador, é ele que volta. Fonte externa e pendência não levam marcador: a identidade delas é o
próprio conteúdo.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable
from dataclasses import replace
from typing import Any

from pydantic import BaseModel

from prumo_motor.biblioteca.modelo import Acervo, RefVersao, Tema, normalizar
from prumo_motor.biblioteca.operacoes import PedidoPendencia, PedidoPublicacao
from prumo_motor.biblioteca.servico import Biblioteca
from prumo_motor.dominio.ritos import Agente
from prumo_motor.ia.adaptador import IA, Tarefa
from prumo_motor.ia.contexto import contexto_do_agente

# ---------------------------------------------------------------------------------------------
# Nó genérico de agente


def chamar_agente[T: BaseModel](
    ia: IA,
    agente: Agente,
    no: str,
    esquema: type[T],
    pedido: str,
    validar: Callable[[T], list[str]] | None = None,
    normalizar: Callable[[T], T] | None = None,
) -> tuple[T, dict[str, Any]]:
    tarefa = Tarefa(
        no=no,
        contexto=contexto_do_agente(agente),
        pedido=pedido,
        esquema=esquema,
        validar=validar,
        normalizar=normalizar,
    )
    saida, chamada = ia.estruturar(tarefa)
    return saida, {"agente": agente.value, **chamada.como_dict()}


def _apelido(texto: str) -> str:
    return " ".join(texto.strip().strip("`'\"").split()).casefold()


def canonizar_fontes[T: BaseModel](saida: T, fontes: dict[str, dict[str, Any]]) -> T:
    """Fonte citada pelo ref do catálogo (`FON-003 v1`, `FON-003`) ou com outra caixa e espaço
    vira o nome exato: é a mesma fonte, e a validação e a conferência de trecho usam o nome. Vale
    para todo campo `fonte` ou `*_fonte`, em qualquer nível da resposta. O resto fica como veio."""
    apelidos: dict[str, str] = {}
    for nome, f in fontes.items():
        for a in (nome, f["ref"], f["ref"].split()[0]):
            apelidos[_apelido(a)] = nome
    copia = saida.model_copy(deep=True)

    def visitar(x: Any) -> None:
        if isinstance(x, BaseModel):
            for campo in type(x).model_fields:
                v = getattr(x, campo)
                if (campo == "fonte" or campo.endswith("_fonte")) and isinstance(v, str):
                    setattr(x, campo, apelidos.get(_apelido(v), v))
                else:
                    visitar(v)
        elif isinstance(x, list):
            for item in x:
                visitar(item)

    visitar(copia)
    return copia


def json_do_modelo(m: BaseModel) -> dict[str, Any]:
    return m.model_dump(mode="json")


# ---------------------------------------------------------------------------------------------
# Trecho ancorado

MINIMO_TRECHO = 12
_RUIDO_MARKDOWN = re.compile(r"[*_`|#>\[\]]+")


def _normalizar_trecho(texto: str) -> str:
    t = unicodedata.normalize("NFKC", texto).casefold()
    t = _RUIDO_MARKDOWN.sub(" ", t)
    return " ".join(t.split())


def trecho_ancorado(trecho: str | None, documento: str) -> bool:
    """O trecho citado existe no documento? Ignora caixa, espaços e marcação de tabela/ênfase."""
    if not trecho:
        return False
    t = _normalizar_trecho(trecho)
    return len(t) >= MINIMO_TRECHO and t in _normalizar_trecho(documento)


# ---------------------------------------------------------------------------------------------
# Texto


def decimal(valor: float, casas: int = 3) -> str:
    return f"{valor:.{casas}f}".replace(".", ",")


def percentual(fracao: float) -> str:
    return f"{fracao:.0%}"


def celula(texto: str) -> str:
    return texto.replace("|", "\\|").replace("\n", " ").strip()


def frase(texto: str) -> str:
    """Texto da IA como frase: sem espaço sobrando e com pontuação final."""
    texto = texto.strip()
    return texto if not texto or texto.endswith((".", "!", "?", "…")) else texto + "."


# Marca que a IA põe na premissa por conta própria. Quem marca `[A VALIDAR — resp — prazo]` é o
# motor; `[DECLARADO — NÃO VERIFICADO]` é marca do método e fica.
_MARCA_DA_IA = re.compile(
    r"^\s*\[(?:PREMISSA|A VALIDAR)[^\]]*\]\s*|\s*\[(?:PREMISSA|A VALIDAR)[^\]]*\]\s*$"
)


def premissa(texto: str) -> str:
    """Premissa da IA sem a marca que ela mesma pôs — o motor acrescenta a dele."""
    return _MARCA_DA_IA.sub("", texto).strip()


def registrada_por(decisao: dict[str, Any]) -> str | None:
    """Quem registrou a decisão, se não foi o próprio decisor — a decisão é de quem decide; o
    registro, de quem o fez (Art. 2). None quando ninguém além do decisor registrou."""
    quem_registrou = decisao.get("registrado_por")
    if not quem_registrou:
        return None
    if normalizar(quem_registrou) == normalizar(decisao["quem"]):
        return "o próprio decisor"
    return quem_registrou


def dor_e_para_quem(leitura: dict[str, Any]) -> str:
    """A dor do contrato de resposta — o que dói, para quem, agora — numa linha só."""
    return f"{frase(leitura['dor'])} Para quem: {frase(leitura['para_quem'])}"


def slug_do_titulo(titulo: str, palavras: int = 6, limite: int = 48) -> str:
    partes = normalizar(titulo).split()[:palavras]
    slug = "-".join(partes)
    while len(slug) > limite and "-" in slug:
        slug = slug.rsplit("-", 1)[0]
    return slug or "sem-titulo"


# ---------------------------------------------------------------------------------------------
# Publicação


def marcador(rito_id: str, chave: str) -> str:
    """Identifica o artefato dentro do rito — um rito publica vários do mesmo tema."""
    return f"<!-- prumo:rito {rito_id} {chave} -->"


def ja_publicado(acervo: Acervo, tema: Tema, rito_id: str, chave: str) -> RefVersao | None:
    m = marcador(rito_id, chave)
    for a in acervo.vigentes():
        if a.tema is tema and m in a.ultima.conteudo:
            return a.ultima.ref
    return None


def tipo_livre(acervo: Acervo, base: str) -> str:
    usados = {a.tipo for a in acervo.vigentes()}
    if base not in usados:
        return base
    n = 2
    while f"{base}-{n}" in usados:
        n += 1
    return f"{base}-{n}"


def publicar_uma_vez(
    bib: Biblioteca,
    slug: str,
    rito_id: str,
    chave: str,
    tipo_base: str,
    pedido: PedidoPublicacao,
) -> RefVersao:
    """Publica o artefato do rito, ou devolve o que este rito já publicou com a mesma chave."""
    assert pedido.tema is not None
    acervo = bib.acervo(slug)
    if (ref := ja_publicado(acervo, pedido.tema, rito_id, chave)) is not None:
        return ref
    conteudo = f"{pedido.conteudo.rstrip()}\n\n{marcador(rito_id, chave)}\n"
    final = replace(pedido, tipo=tipo_livre(acervo, tipo_base), conteudo=conteudo)
    return bib.publicar(slug, final).ref


def catalogar_fonte_uma_vez(bib: Biblioteca, slug: str, pedido: PedidoPublicacao) -> RefVersao:
    """Fonte externa não leva marcador (o conteúdo é do cliente): a identidade é nome + conteúdo."""
    assert pedido.tema is Tema.FONTES
    for a in bib.acervo(slug).vigentes():
        u = a.ultima
        if (
            a.tema is Tema.FONTES
            and u.documento == pedido.documento
            and u.conteudo == (pedido.conteudo)
        ):
            return u.ref
    return bib.publicar(slug, pedido).ref


def abrir_pendencia_uma_vez(bib: Biblioteca, slug: str, pedido: PedidoPendencia) -> int:
    """Pendência aberta com o mesmo tipo e descrição já é esta: devolve o número dela."""
    for p in bib.acervo(slug).pendencias:
        if p.aberta and p.tipo is pedido.tipo and p.descricao == pedido.descricao.strip():
            return p.numero
    return bib.abrir_pendencia(slug, pedido)


def tabela_proveniencia(chamadas: list[dict[str, Any]]) -> str:
    """Seção do artefato que diz o que veio da IA (Art. 1: a saída de IA é entrada externa)."""
    if not chamadas:
        return "Nenhum passo deste artefato usou IA.\n"
    linhas = [
        "| Nó | Agente | Modelo | Tentativas | request_id | sha256 do pedido |",
        "|---|---|---|---|---|---|",
    ]
    for c in chamadas:
        linhas.append(
            f"| {c['no']} | {c['agente']} | {c['modelo']} | {c['tentativas']} | "
            f"{c.get('request_id') or '—'} | `{c['pedido_sha256'][:12]}` |"
        )
    recusas = [
        f"- {c['no']}, tentativa {n}: " + "; ".join(problemas)
        for c in chamadas
        for n, problemas in enumerate(c.get("recusas") or [], 1)
    ]
    if recusas:
        linhas += ["", "Tentativas recusadas pela validação (a resposta seguinte as corrigiu):", ""]
        linhas += recusas
    return "\n".join(linhas) + "\n"
