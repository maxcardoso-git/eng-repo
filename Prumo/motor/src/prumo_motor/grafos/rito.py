"""A porta de todo rito: iniciar, retomar numa interrupção, repetir o passo que falhou, consultar.

Cada rito (Pedido fora da base, Abertura/Assunção, …) é um grafo LangGraph com checkpoint por
`rito_id`. O que muda entre eles é o grafo e a validação da entrada; o resto é igual e mora aqui.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import pydantic
from langgraph.types import Command

from prumo_motor.biblioteca.servico import Biblioteca
from prumo_motor.dominio.numero import Metrica


class EntradaRecusada(ValueError):
    """O rito não começa: a entrada viola regra. Nada foi gravado."""

    def __init__(self, problemas: list[str]) -> None:
        self.problemas = problemas
        super().__init__("; ".join(problemas))


class RitoNaoAguarda(RuntimeError):
    """Retomada pedida para rito que não está parado numa interrupção."""


def achado(origem: str, descricao: str, encaminhamento: str, dono: str, prazo: str) -> dict:
    """Crítica ao dado que chegou. Vai para a resposta e para o artefato, com dono e prazo."""
    return {
        "origem": origem,
        "descricao": descricao,
        "encaminhamento": encaminhamento,
        "dono": dono,
        "prazo": prazo,
    }


def metrica_json(m: Metrica) -> dict[str, Any]:
    return {"valor": m.valor, "formula": m.formula, "notas": list(m.notas)}


def problemas_pydantic(erro: pydantic.ValidationError) -> list[str]:
    return [f"{'.'.join(map(str, x['loc'])) or 'valor'}: {x['msg']}" for x in erro.errors()]


@dataclass(frozen=True)
class Situacao:
    rito_id: str
    aguardando: str | None  # tipo da interrupção ("estimativa", "decisao", …) ou None
    pergunta: dict[str, Any] | None
    estado: dict[str, Any] = field(repr=False)
    pendente_em: tuple[str, ...] = ()  # próximo nó; sem pergunta, o rito parou por falha

    @property
    def concluido(self) -> bool:
        return not self.pendente_em and bool(self.estado.get("ata"))

    @property
    def parado_por_falha(self) -> bool:
        return bool(self.pendente_em) and self.aguardando is None

    @property
    def resposta(self) -> str | None:
        """O que mostrar a quem pediu agora: a pergunta, a análise ou a decisão registrada."""
        if self.pergunta:
            return self.pergunta.get("resposta")
        return self.estado.get("resposta_final") or self.estado.get("resposta")


@dataclass(frozen=True)
class Marco:
    """Um checkpoint do rito: o que estava para rodar a seguir e quando o estado foi gravado."""

    proximos: tuple[str, ...]
    em: str | None  # ISO 8601, do checkpointer
    passo: int | None


class PortaDoRito:
    """Inicia, retoma e consulta um rito — a porta que a API (F4), o MCP (F6) e o chat (F7) usam."""

    def __init__(
        self,
        bib: Biblioteca,
        grafo: Any,
        novo_id: Callable[[], str] = lambda: uuid.uuid4().hex,
    ) -> None:
        self.bib = bib
        self.grafo = grafo
        self._novo_id = novo_id

    @staticmethod
    def _config(rito_id: str) -> dict[str, Any]:
        return {"configurable": {"thread_id": rito_id}}

    def _reservar_id(self, rito_id: str | None, problemas: list[str]) -> str:
        rito_id = rito_id or self._novo_id()
        if self.grafo.get_state(self._config(rito_id)).values:
            problemas.append(f"rito {rito_id} já existe")
        return rito_id

    def comecar(self, rito_id: str, inicial: dict[str, Any]) -> Situacao:
        """Roda o grafo a partir do estado inicial que `preparar` devolveu, até a primeira pausa.
        Separado de `preparar` para a API recusar entrada na hora e rodar a IA em segundo plano."""
        self.grafo.invoke(inicial, self._config(rito_id))
        return self.situacao(rito_id)

    def retomar(self, rito_id: str, valor: dict[str, Any]) -> Situacao:
        if self.situacao(rito_id).aguardando is None:
            raise RitoNaoAguarda(f"rito {rito_id} não está aguardando resposta")
        self.grafo.invoke(Command(resume=valor), self._config(rito_id))
        return self.situacao(rito_id)

    def repetir_passo(self, rito_id: str) -> Situacao:
        """Rito parado por falha (IA, banco): roda de novo o nó que falhou, e só ele."""
        if not self.situacao(rito_id).parado_por_falha:
            raise RitoNaoAguarda(f"rito {rito_id} não está parado por falha")
        self.grafo.invoke(None, self._config(rito_id))
        return self.situacao(rito_id)

    def historico(self, rito_id: str) -> list[Marco]:
        """Os checkpoints do rito, do mais antigo ao mais recente. Entre um marco e o seguinte
        rodaram os `proximos` do primeiro — é daqui que o admin desenha o caminho percorrido."""
        marcos = [
            Marco(tuple(s.next), s.created_at, (s.metadata or {}).get("step"))
            for s in self.grafo.get_state_history(self._config(rito_id))
        ]
        if not marcos:
            raise KeyError(f"rito {rito_id} não existe")
        return marcos[::-1]

    def situacao(self, rito_id: str) -> Situacao:
        snap = self.grafo.get_state(self._config(rito_id))
        if not snap.values:
            raise KeyError(f"rito {rito_id} não existe")
        pergunta = snap.interrupts[0].value if snap.interrupts else None
        return Situacao(
            rito_id=rito_id,
            aguardando=pergunta["tipo"] if pergunta else None,
            pergunta=pergunta,
            estado=dict(snap.values),
            pendente_em=tuple(snap.next),
        )
