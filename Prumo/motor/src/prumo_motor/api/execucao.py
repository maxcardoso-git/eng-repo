"""Roda os ritos em segundo plano: a API responde na hora e o grafo segue até a próxima pausa.

A entrada é conferida antes de responder (`preparar`): recusa volta no próprio pedido, com os
problemas. Depois, o grafo roda num executor; cada chamada à IA vira evento de andamento. Um rito
roda uma coisa por vez — começar, retomar ou repetir enquanto ele roda é conflito.

O andamento (executando, eventos, último erro) vive neste processo. O estado do rito vive no
checkpointer: se o processo cair no meio de um passo, o rito aparece parado por falha e o passo
se repete. Com mais de uma réplica, a trava "um por vez" precisa ir para o banco — achado da F4.
"""

from __future__ import annotations

import logging
import threading
import uuid
from collections import deque
from collections.abc import Callable
from concurrent.futures import Executor, Future
from dataclasses import dataclass, field
from datetime import UTC, datetime
from itertools import pairwise
from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver

from prumo_motor.api.autenticacao import Principal
from prumo_motor.api.formularios import formulario, linha_do_tempo
from prumo_motor.api.papeis import (
    conferir_decisao,
    quem_decide,
    quem_pediu,
    quorum_json,
    quorum_vigente,
)
from prumo_motor.api.registro import Registro, RitoRegistrado, TipoRito
from prumo_motor.biblioteca.servico import Biblioteca
from prumo_motor.grafos.ciclo_de_controle import CicloDeControle
from prumo_motor.grafos.encerramento import Encerramento
from prumo_motor.grafos.entrada import RitoDeEntrada
from prumo_motor.grafos.esquemas import _nome_de_pessoa
from prumo_motor.grafos.pedido_fora_da_base import PedidoForaDaBase
from prumo_motor.grafos.rito import EntradaRecusada, PortaDoRito, RitoNaoAguarda, Situacao
from prumo_motor.grafos.triagem import Arquivo, triar
from prumo_motor.ia.adaptador import IA, Evento, Motor

log = logging.getLogger(__name__)

MAXIMO_EVENTOS = 200


PORTAS: dict[str, Any] = {
    "entrada": RitoDeEntrada,
    "pedido": PedidoForaDaBase,
    "controle": CicloDeControle,
    "encerramento": Encerramento,
}


class RitoOcupado(RuntimeError):
    """O rito está rodando um passo; a API responde 409."""


class RitoDesconhecido(KeyError):
    """Nenhum rito com esse id foi aberto pela API; ela responde 404."""


class Sincrono(Executor):
    """Executor que roda na hora, na mesma thread — para testes e linha de comando."""

    def submit(self, fn: Callable[..., Any], /, *args: Any, **kwargs: Any) -> Future:
        futuro: Future = Future()
        try:
            futuro.set_result(fn(*args, **kwargs))
        except BaseException as e:
            futuro.set_exception(e)
        return futuro


@dataclass
class Andamento:
    executando: bool = False
    erro: str | None = None
    eventos: deque[dict[str, Any]] = field(default_factory=lambda: deque(maxlen=MAXIMO_EVENTOS))


def _agora() -> datetime:
    return datetime.now(UTC)


class Execucao:
    def __init__(
        self,
        bib: Biblioteca,
        motor: Motor,
        checkpointer: BaseCheckpointSaver,
        registro: Registro,
        executor: Executor,
        agora: Callable[[], datetime] = _agora,
        novo_id: Callable[[], str] = lambda: uuid.uuid4().hex,
    ) -> None:
        self.bib = bib
        self.registro = registro
        self._motor = motor
        self._checkpointer = checkpointer
        self._executor = executor
        self._agora = agora
        self._novo_id = novo_id
        self._trava = threading.Lock()
        self._andamento: dict[str, Andamento] = {}
        self._consulta: dict[TipoRito, PortaDoRito] = {}

    # -- portas -------------------------------------------------------------------------------

    def _porta(self, tipo: TipoRito, rito_id: str) -> PortaDoRito:
        ia = IA(self._motor, observador=lambda ev: self._anotar(rito_id, ev))
        return PORTAS[tipo](self.bib, ia, checkpointer=self._checkpointer)

    def _porta_de_consulta(self, tipo: TipoRito) -> PortaDoRito:
        """Só lê o checkpointer: uma por tipo, sem observador (compilar o grafo custa ~15 ms)."""
        if tipo not in self._consulta:
            self._consulta[tipo] = PORTAS[tipo](
                self.bib, IA(self._motor), checkpointer=self._checkpointer
            )
        return self._consulta[tipo]

    def situacao_do_grafo(self, rito_id: str) -> Situacao | None:
        """O estado gravado do rito (entrada, contexto, decisão…), para quem resume o projeto.
        None se o grafo ainda não gravou o primeiro passo."""
        reg = self.registrado(rito_id)
        try:
            return self._porta_de_consulta(reg.tipo).situacao(rito_id)
        except KeyError:
            return None

    def caminho(self, rito_id: str) -> dict[str, Any]:
        """Por onde o rito passou: cada passo com início, fim e duração (dos checkpoints), o que
        está para rodar agora e, por passo de IA, agente, modelo e tentativas."""
        reg = self.registrado(rito_id)
        porta = self._porta_de_consulta(reg.tipo)
        marcos = porta.historico(rito_id)
        visitas = []
        for atual, seguinte in pairwise(marcos):
            for no in atual.proximos:
                if no.startswith("__"):
                    continue
                segundos = None
                if atual.em and seguinte.em:
                    segundos = (
                        datetime.fromisoformat(seguinte.em) - datetime.fromisoformat(atual.em)
                    ).total_seconds()
                visitas.append(
                    {"no": no, "inicio": atual.em, "fim": seguinte.em, "segundos": segundos}
                )
        chamadas: dict[str, dict[str, Any]] = {}
        for ch in porta.situacao(rito_id).estado.get("chamadas") or []:
            ja = chamadas.get(ch["no"])
            chamadas[ch["no"]] = {
                "agente": ch.get("agente"),
                "modelo": ch.get("modelo"),
                "tentativas": (ja["tentativas"] if ja else 0) + int(ch.get("tentativas") or 0),
                "recusas": (ja["recusas"] if ja else 0) + len(ch.get("recusas") or []),
            }
        situacao = self.situacao(rito_id)
        return {
            "rito": rito_id,
            "tipo": reg.tipo,
            "projeto": reg.projeto,
            "estado": situacao["estado"],
            "visitas": visitas,
            "atual": [n for n in marcos[-1].proximos if not n.startswith("__")],
            "chamadas": chamadas,
        }

    def _anotar(self, rito_id: str, ev: Evento) -> None:
        with self._trava:
            self._andamento.setdefault(rito_id, Andamento()).eventos.append(
                {
                    "em": self._agora().isoformat(),
                    "no": ev.no,
                    "tentativa": ev.tentativa,
                    "fase": ev.fase,
                    "segundos": round(ev.segundos, 1),
                    "problemas": list(ev.problemas),
                }
            )

    def registrado(self, rito_id: str) -> RitoRegistrado:
        r = self.registro.rito(rito_id)
        if r is None:
            raise RitoDesconhecido(rito_id)
        return r

    # -- operações ----------------------------------------------------------------------------

    def triar(
        self, texto: str, arquivos: list[Arquivo], projeto: str | None, principal: Principal
    ) -> dict[str, Any]:
        """Triagem do pedido em texto livre: uma chamada à IA, na hora; nada começa."""
        return triar(self.bib, IA(self._motor), texto, arquivos, projeto, principal.nome)

    def ia_avulsa(self) -> IA:
        """IA para uma leitura na hora, fora de rito (ex.: importar o registro de riscos)."""
        return IA(self._motor)

    def iniciar_entrada(self, entrada: dict[str, Any], principal: Principal) -> str:
        rito_id = self._novo_id()
        porta = self._porta("entrada", rito_id)
        _, inicial = porta.preparar(entrada, rito_id=rito_id)  # type: ignore[attr-defined]
        return self._abrir(rito_id, "entrada", inicial, porta, principal)

    def iniciar_pedido(self, pedido: dict[str, Any], principal: Principal) -> str:
        rito_id = self._novo_id()
        porta = self._porta("pedido", rito_id)
        _, inicial = porta.preparar(**pedido, rito_id=rito_id)  # type: ignore[attr-defined]
        return self._abrir(rito_id, "pedido", inicial, porta, principal)

    def iniciar_controle(
        self, entrada: dict[str, Any], dados: dict[str, Any], principal: Principal
    ) -> str:
        """Ciclo de controle: `dados` é o retrato do período, tirado do registro por quem chama."""
        rito_id = self._novo_id()
        porta = self._porta("controle", rito_id)
        _, inicial = porta.preparar(  # type: ignore[attr-defined]
            entrada, dados, principal.nome, rito_id=rito_id
        )
        return self._abrir(rito_id, "controle", inicial, porta, principal)

    def iniciar_encerramento(
        self, entrada: dict[str, Any], dados: dict[str, Any], principal: Principal
    ) -> str:
        """Encerramento: `dados` é o retrato final, tirado do registro por quem chama."""
        rito_id = self._novo_id()
        porta = self._porta("encerramento", rito_id)
        _, inicial = porta.preparar(  # type: ignore[attr-defined]
            entrada, dados, principal.nome, rito_id=rito_id
        )
        return self._abrir(rito_id, "encerramento", inicial, porta, principal)

    def _abrir(
        self,
        rito_id: str,
        tipo: TipoRito,
        inicial: dict[str, Any],
        porta: PortaDoRito,
        principal: Principal,
    ) -> str:
        self.registro.gravar_rito(
            RitoRegistrado(rito_id, tipo, inicial["projeto"], principal.nome, self._agora())
        )
        self._disparar(rito_id, lambda: porta.comecar(rito_id, inicial))
        return rito_id

    def responder(self, rito_id: str, valor: dict[str, Any], principal: Principal) -> None:
        """Retoma o rito parado numa pergunta. Na decisão, quem registrou é quem está logado —
        o que o cliente mandar em `registrado_por` não vale (Art. 2: o registro tem dono)."""
        reg = self.registrado(rito_id)
        porta = self._porta(reg.tipo, rito_id)

        def conferir(s: Situacao) -> dict[str, Any]:
            if s.aguardando is None:
                raise RitoNaoAguarda(f"rito {rito_id} não está aguardando resposta")
            if s.aguardando == "decisao":
                return {**valor, **self._alcada(reg, valor, s), "registrado_por": principal.nome}
            return valor

        self._disparar(rito_id, lambda v: porta.retomar(rito_id, v), porta, conferir)

    def _alcada(self, reg: RitoRegistrado, valor: dict[str, Any], s: Situacao) -> dict[str, Any]:
        """Quem decide tem o papel (Art. 2)? Com papéis registrados no projeto, quem não tem é
        recusado; sem papéis, a decisão passa e a ata diz `[SEM ALÇADA FORMALIZADA]`. Na mudança
        (pedido, G3), o CCB decide com o quórum do projeto, e quem pediu não aprova sozinho. Nome
        que não nomeia pessoa fica para a validação do rito, que diz o porquê."""
        quem = valor.get("quem")
        if not isinstance(quem, str):
            return {}
        try:
            _nome_de_pessoa(quem, "quem")
        except ValueError:
            return {}
        ata = valor.get("ata_ccb")
        ok, nota = conferir_decisao(
            self.bib,
            self.registro,
            reg.projeto,
            reg.tipo,
            quem.strip(),
            ata.strip() if isinstance(ata, str) and ata.strip() else None,
            quem_pediu(reg.tipo, s.estado),
        )
        if not ok:
            raise EntradaRecusada([nota])
        return {"alcada": nota}

    def repetir(self, rito_id: str) -> None:
        porta = self._porta(self.registrado(rito_id).tipo, rito_id)

        def conferir(s: Situacao) -> None:
            if not s.parado_por_falha:
                raise RitoNaoAguarda(f"rito {rito_id} não está parado por falha")

        self._disparar(rito_id, lambda _: porta.repetir_passo(rito_id), porta, conferir)

    def _disparar(
        self,
        rito_id: str,
        fazer: Callable[..., Any],
        porta: PortaDoRito | None = None,
        conferir: Callable[[Situacao], Any] | None = None,
    ) -> None:
        """Marca o rito como executando e entrega o passo ao executor. A conferência do estado
        acontece sob a mesma trava, para dois pedidos simultâneos não retomarem o mesmo ponto."""
        with self._trava:
            a = self._andamento.setdefault(rito_id, Andamento())
            if a.executando:
                raise RitoOcupado(f"rito {rito_id} está executando um passo")
            arg = conferir(porta.situacao(rito_id)) if porta and conferir else None
            a.executando, a.erro = True, None

        def rodar() -> None:
            erro = None
            try:
                fazer(arg) if conferir else fazer()
            except Exception as e:
                log.exception("rito %s parou por falha", rito_id)
                erro = f"{type(e).__name__}: {e}"
            finally:
                with self._trava:
                    a.executando, a.erro = False, erro

        self._executor.submit(rodar)

    # -- consulta -----------------------------------------------------------------------------

    def situacao(self, rito_id: str, completo: bool = False) -> dict[str, Any]:
        reg = self.registrado(rito_id)
        with self._trava:
            a = self._andamento.get(rito_id) or Andamento()
            executando, erro, eventos = a.executando, a.erro, list(a.eventos)
        try:
            s: Situacao | None = self._porta_de_consulta(reg.tipo).situacao(rito_id)
        except KeyError:
            s = None  # preparado; o grafo ainda não gravou o primeiro passo
        if executando:
            estado = "executando"
        elif s is None:
            estado = "parado_por_falha" if erro else "executando"
        elif s.aguardando:
            estado = "aguardando"
        elif s.concluido:
            estado = "concluido"
        elif s.parado_por_falha:
            estado = "parado_por_falha"
        else:
            estado = "encerrado"
        valores = s.estado if s else {}
        pergunta = s.pergunta if s and not executando else None
        corpo: dict[str, Any] = {
            "id": reg.id,
            "tipo": reg.tipo,
            "projeto": reg.projeto,
            "criado_por": reg.criado_por,
            "criado_em": reg.criado_em.isoformat(),
            "estado": estado,
            "aguardando": s.aguardando if s and not executando else None,
            "pergunta": s.pergunta if s and not executando else None,
            "resposta": s.resposta if s and not executando else None,
            "pendente_em": list(s.pendente_em) if s else [],
            "publicados": valores.get("publicados") or {},
            "ata": valores.get("ata"),
            "eventos": eventos,
            "erro": erro,
            "formulario": formulario(reg.tipo, pergunta, valores) if pergunta else [],
            **(
                {
                    "quem_decide": quem_decide(self.registro, reg.projeto, reg.tipo),
                    "quorum_ccb": quorum_json(quorum_vigente(self.registro, reg.projeto)),
                    "quem_pediu": quem_pediu(reg.tipo, valores),
                }
                if s and s.aguardando == "decisao" and not executando
                else {"quem_decide": []}
            ),
            "linha_do_tempo": linha_do_tempo(reg.tipo, valores, pergunta),
        }
        if completo:
            corpo["estado_do_grafo"] = valores
        return corpo
