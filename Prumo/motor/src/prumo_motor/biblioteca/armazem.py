"""Armazém: onde o acervo vive. Interface única, duas implementações (memória e Postgres).

O contrato é o mesmo nas duas: dentro de `transacao(slug)`, carrega-se o acervo, calcula-se o
`Delta` e aplica-se. Tudo grava ou nada grava. No Postgres, a transação trava o projeto
(`SELECT ... FOR UPDATE`), então duas publicações simultâneas não ganham o mesmo ID.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import AbstractContextManager, contextmanager
from typing import Protocol

from prumo_motor.biblioteca.modelo import Acervo, Projeto
from prumo_motor.biblioteca.operacoes import Delta, aplicar, delta_de_acervo


class ProjetoInexistente(LookupError):
    pass


class ProjetoJaExiste(ValueError):
    pass


class Sessao(Protocol):
    def carregar(self) -> Acervo: ...

    def aplicar(self, delta: Delta) -> None: ...


class Armazem(Protocol):
    def criar(self, acervo: Acervo) -> None:
        """Cria o projeto com o acervo inicial (vazio, ou vindo de uma importação)."""
        ...

    def transacao(self, slug: str) -> AbstractContextManager[Sessao]: ...

    def projetos(self) -> list[Projeto]: ...


class _SessaoMemoria:
    def __init__(self, acervo: Acervo) -> None:
        self.acervo = acervo

    def carregar(self) -> Acervo:
        return self.acervo

    def aplicar(self, delta: Delta) -> None:
        self.acervo = aplicar(self.acervo, delta)


class ArmazemMemoria:
    """Para testes e para rodar o motor sem banco. Mesma semântica do Postgres."""

    def __init__(self) -> None:
        self._acervos: dict[str, Acervo] = {}

    def criar(self, acervo: Acervo) -> None:
        slug = acervo.projeto.slug
        if slug in self._acervos:
            raise ProjetoJaExiste(slug)
        vazio = Acervo(acervo.projeto)
        self._acervos[slug] = aplicar(vazio, delta_de_acervo(acervo))

    @contextmanager
    def transacao(self, slug: str) -> Iterator[Sessao]:
        if slug not in self._acervos:
            raise ProjetoInexistente(slug)
        sessao = _SessaoMemoria(self._acervos[slug])
        yield sessao
        self._acervos[slug] = sessao.acervo  # só chega aqui se nada levantou exceção

    def projetos(self) -> list[Projeto]:
        return sorted((a.projeto for a in self._acervos.values()), key=lambda p: p.slug)
