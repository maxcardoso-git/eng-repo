"""Saúde da biblioteca — as nove verificações (biblioteca §9; curador, protocolo §4).

Marcar varredura como OK sem ter percorrido as nove é anti-padrão do curador: aqui as nove rodam
sempre, e o resultado diz quais itens cada uma encontrou.

Duas decisões que o método não fixa e o motor precisou fixar (ver `ARQUITETURA.md` §6):

- `TEMAS_POR_GATE`: o método só dá o exemplo "G1 sem nada em `04-custos`". A tabela abaixo é o
  mínimo derivado dos checklists de `prumo-gates/references/gates-de-validacao.md`.
- A conclusão (confiável / com ressalvas / não confiável): o método não diz quais verificações
  tornam o acervo não confiável. O motor usa as que indicam registro falso ou ausente — catálogo
  que mente, linhagem fabricada, fonte inexistente, pendência encerrada sem decisão.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping
from datetime import date

from prumo_motor.biblioteca.modelo import (
    Acervo,
    ClassificacaoImpacto,
    Conclusao,
    Estado,
    EstadoPendencia,
    ItemSaude,
    RefVersao,
    ResultadoVarredura,
    Tema,
    TipoPendencia,
    Verificacao,
    tema_do_id,
)
from prumo_motor.dominio.ritos import Gate

TEMAS_POR_GATE: Mapping[Gate, frozenset[Tema]] = {
    Gate.GA: frozenset({Tema.FONTES, Tema.CUSTOS}),
    Gate.G0: frozenset({Tema.INICIACAO}),
    Gate.G1: frozenset({Tema.INICIACAO, Tema.PLANEJAMENTO, Tema.CUSTOS, Tema.RISCOS}),
    Gate.G1Q: frozenset({Tema.QUALIFICACAO, Tema.CUSTOS, Tema.RISCOS}),
    Gate.G2: frozenset({Tema.EXECUCAO}),
    Gate.G3: frozenset({Tema.CONTROLE, Tema.CUSTOS, Tema.RISCOS}),
    Gate.G4: frozenset({Tema.ENCERRAMENTO, Tema.EXECUCAO}),
}

TORNAM_NAO_CONFIAVEL = frozenset(
    {
        Verificacao.ORFAO,
        Verificacao.LINK_QUEBRADO,
        Verificacao.VERSAO_INEXISTENTE,
        Verificacao.FON_AUSENTE,
        Verificacao.SEM_DECISAO_GOV,
    }
)


def concluir(itens: Iterable[ItemSaude]) -> Conclusao:
    com_achado = {i.verificacao for i in itens if not i.ok}
    if com_achado & TORNAM_NAO_CONFIAVEL:
        return Conclusao.NAO_CONFIAVEL
    if com_achado:
        return Conclusao.COM_RESSALVAS
    return Conclusao.CONFIAVEL


def varrer(
    acervo: Acervo,
    gate: Gate,
    hoje: date,
    arquivos: Iterable[str] | None = None,
    temas_por_gate: Mapping[Gate, frozenset[Tema]] = TEMAS_POR_GATE,
) -> ResultadoVarredura:
    """Roda as nove verificações.

    `arquivos` são os caminhos que existem de fato (relativos à raiz da biblioteca). Sem eles, a
    varredura olha o armazém do motor, onde arquivo e linha do catálogo são gravados na mesma
    transação — e as verificações 1 e 2 conferem exatamente isso.
    """
    no_catalogo = {v.caminho: v.ref for a in acervo.artefatos.values() for v in a.versoes}
    presentes = set(no_catalogo) if arquivos is None else set(arquivos)

    achados: dict[Verificacao, list[str]] = defaultdict(list)
    achados[Verificacao.ORFAO] = sorted(presentes - set(no_catalogo))
    achados[Verificacao.LINK_QUEBRADO] = [
        f"{no_catalogo[c]} → {c}" for c in sorted(set(no_catalogo) - presentes)
    ]

    for a in acervo.todos():
        for v in a.versoes:
            for b in v.bases:
                alvo = acervo.artefato(b.id)
                if alvo is None and tema_do_id(b.id) is Tema.FONTES:
                    achados[Verificacao.FON_AUSENTE].append(f"{v.ref} cita {b.id}")
                elif alvo is None:
                    achados[Verificacao.VERSAO_INEXISTENTE].append(
                        f"{v.ref} cita {b} — {b.id} não está no catálogo"
                    )
                elif alvo.versao(b.versao) is None:
                    achados[Verificacao.VERSAO_INEXISTENTE].append(
                        f"{v.ref} cita {b} — a última é {alvo.ultima.ref}"
                    )

    for a in acervo.vigentes():
        for b in a.ultima.bases:
            substituto = _substituto(acervo, b)
            if substituto and not _avaliado_valido(acervo, a.ultima.ref, substituto):
                achados[Verificacao.BASE_SUPERADA].append(
                    f"{a.ultima.ref} apoia-se em {b} (vigente: {substituto})"
                )

    por_tipo: dict[str, list[str]] = defaultdict(list)
    for a in acervo.vigentes():
        por_tipo[a.tipo].append(a.id)
    achados[Verificacao.DUPLICIDADE] = [
        f"'{tipo}': {', '.join(ids)}" for tipo, ids in sorted(por_tipo.items()) if len(ids) > 1
    ]

    temas_com_vigente = {a.tema for a in acervo.vigentes()}
    achados[Verificacao.TEMA_VAZIO] = [
        f"{t} vazio — {gate.value} exige"
        for t in sorted(temas_por_gate.get(gate, frozenset()))
        if t not in temas_com_vigente
    ]

    for p in acervo.pendencias:
        if p.aberta and p.tipo is TipoPendencia.FONTE_DECLARADA:
            achados[Verificacao.FONTE_NUNCA_LOCALIZADA].append(
                f"#{p.numero} {p.descricao} — colocar em `{p.caminho_esperado}`; "
                f"dono {p.dono}, prazo {p.prazo.isoformat()}"
            )
        if p.estado is EstadoPendencia.NAO_RECONSTITUIVEL:
            gov = acervo.artefato(p.resolucao or "")
            if gov is None or gov.tema is not Tema.GOVERNANCA:
                achados[Verificacao.SEM_DECISAO_GOV].append(
                    f"#{p.numero} {p.descricao} — decisão citada: {p.resolucao or 'nenhuma'}"
                )

    itens = tuple(ItemSaude(c, tuple(achados[c])) for c in Verificacao)
    return ResultadoVarredura(
        data=hoje,
        gate=gate,
        verificacoes=itens,
        conclusao=concluir(itens),
        vigentes=len(acervo.vigentes()),
        pendencias_abertas=sum(1 for p in acervo.pendencias if p.aberta),
    )


def _substituto(acervo: Acervo, base: RefVersao) -> RefVersao | None:
    """A versão que tomou o lugar de `base`, se `base` foi superada."""
    alvo = acervo.artefato(base.id)
    if alvo is None or alvo.versao(base.versao) is None:
        return None
    if alvo.estado is Estado.SUPERADO:
        return alvo.superado_por
    if base.versao < alvo.ultima.numero:
        return alvo.ultima.ref
    return None


def _avaliado_valido(acervo: Acervo, derivado: RefVersao, base_nova: RefVersao) -> bool:
    """Derivado avaliado como "continua válido" diante da base nova não é achado (§6)."""
    return any(
        av.derivado == derivado
        and av.base_nova == base_nova
        and av.classificacao is ClassificacaoImpacto.CONTINUA_VALIDO
        for av in acervo.avaliacoes
    )
