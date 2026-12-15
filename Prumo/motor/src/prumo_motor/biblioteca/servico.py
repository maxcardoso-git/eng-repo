"""Serviço da biblioteca — a porta que os grafos (F3), a API (F4) e o MCP (F6) vão usar.

Cada chamada é uma transação: carrega o acervo travado, roda a operação pura, grava o delta.
Se a operação recusa, nada é gravado e a `Recusa` sobe com todas as violações.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import replace
from datetime import date
from pathlib import Path
from typing import TypeVar

from prumo_motor.biblioteca import markdown, operacoes, saude
from prumo_motor.biblioteca.armazem import Armazem
from prumo_motor.biblioteca.modelo import Acervo, Motivador, Projeto, RefVersao, ResultadoVarredura
from prumo_motor.biblioteca.operacoes import (
    AvaliacaoDerivado,
    Delta,
    PedidoPendencia,
    PedidoPublicacao,
    Recibo,
)
from prumo_motor.dominio.ritos import Gate

T = TypeVar("T")


class Biblioteca:
    def __init__(self, armazem: Armazem, hoje: Callable[[], date] = date.today) -> None:
        self._armazem = armazem
        self._hoje = hoje

    def _executar(self, slug: str, op: Callable[[Acervo], tuple[Delta, T]]) -> T:
        with self._armazem.transacao(slug) as sessao:
            delta, resultado = op(sessao.carregar())
            sessao.aplicar(delta)
            return resultado

    # -- leitura ----------------------------------------------------------------------------

    def hoje(self) -> date:
        """O relógio da biblioteca — os ritos datam pedido e decisão por ele."""
        return self._hoje()

    def projetos(self) -> list[Projeto]:
        """Os projetos do escritório, por slug."""
        return self._armazem.projetos()

    def acervo(self, slug: str) -> Acervo:
        with self._armazem.transacao(slug) as sessao:
            return sessao.carregar()

    def derivados(self, slug: str, id_: str) -> tuple[RefVersao, ...]:
        """O que precisa ser classificado antes de publicar nova versão de `id_`."""
        return tuple(a.ultima.ref for a in self.acervo(slug).derivados(id_))

    # -- escrita ----------------------------------------------------------------------------

    def criar_projeto(self, slug: str, nome: str, curador: str) -> Projeto:
        acervo = operacoes.criar_projeto(slug, nome, curador, self._hoje())
        self._armazem.criar(acervo)
        return acervo.projeto

    def publicar(self, slug: str, pedido: PedidoPublicacao) -> Recibo:
        def op(acervo: Acervo) -> tuple[Delta, Recibo]:
            delta, recibo = operacoes.publicar(acervo, pedido, self._hoje())
            ultima = acervo.ultima_varredura
            return delta, replace(recibo, ultima_varredura=ultima.conclusao if ultima else None)

        return self._executar(slug, op)

    def aprovar(self, slug: str, id_: str, aprovador: str, solicitado_por: str) -> None:
        self._executar(
            slug,
            lambda a: (operacoes.aprovar(a, id_, aprovador, self._hoje(), solicitado_por), None),
        )

    def enviar_para_revisao(self, slug: str, id_: str) -> None:
        self._executar(slug, lambda a: (operacoes.enviar_para_revisao(a, id_), None))

    def arquivar(
        self,
        slug: str,
        id_: str,
        motivador: Motivador,
        solicitado_por: str,
        impacto: Mapping[str, AvaliacaoDerivado] | None = None,
    ) -> tuple[RefVersao, ...]:
        return self._executar(
            slug,
            lambda a: operacoes.arquivar(a, id_, motivador, self._hoje(), solicitado_por, impacto),
        )

    def superar_por(
        self,
        slug: str,
        id_: str,
        por: str,
        motivador: Motivador,
        solicitado_por: str,
        impacto: Mapping[str, AvaliacaoDerivado] | None = None,
    ) -> tuple[RefVersao, ...]:
        return self._executar(
            slug,
            lambda a: operacoes.superar_por(
                a, id_, por, motivador, self._hoje(), solicitado_por, impacto
            ),
        )

    def abrir_pendencia(self, slug: str, pedido: PedidoPendencia) -> int:
        return self._executar(slug, lambda a: operacoes.abrir_pendencia(a, pedido, self._hoje()))

    def resolver_pendencia(self, slug: str, numero: int, por: RefVersao) -> None:
        self._executar(
            slug, lambda a: (operacoes.resolver_pendencia(a, numero, por, self._hoje()), None)
        )

    def encerrar_nao_reconstituivel(self, slug: str, numero: int, decisao: str) -> None:
        self._executar(
            slug,
            lambda a: (
                operacoes.encerrar_nao_reconstituivel(a, numero, decisao, self._hoje()),
                None,
            ),
        )

    def corrigir(
        self, slug: str, data_ref: date, id_ref: str, descricao: str, solicitado_por: str
    ) -> None:
        self._executar(
            slug,
            lambda a: (
                operacoes.corrigir(a, data_ref, id_ref, descricao, self._hoje(), solicitado_por),
                None,
            ),
        )

    def varrer(self, slug: str, gate: Gate, solicitado_por: str) -> ResultadoVarredura:
        """Roda as nove verificações e registra o resultado (catálogo §5 e histórico)."""

        def op(acervo: Acervo) -> tuple[Delta, ResultadoVarredura]:
            resultado = saude.varrer(acervo, gate, self._hoje())
            return operacoes.registrar_varredura(resultado, solicitado_por), resultado

        return self._executar(slug, op)

    # -- Markdown ---------------------------------------------------------------------------

    def exportar(self, slug: str, destino: Path) -> Path:
        return markdown.exportar(self.acervo(slug), destino)

    def importar(self, pasta: Path, projeto: Projeto | None = None) -> markdown.Importacao:
        """Carrega no armazém uma biblioteca em Markdown. Os achados voltam para o curador."""
        importacao = markdown.importar(pasta, projeto)
        self._armazem.criar(importacao.acervo)
        return importacao
