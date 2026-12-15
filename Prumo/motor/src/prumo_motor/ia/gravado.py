"""Motor gravado — respostas fixas por nó, para testes e ensaios sem custo e sem rede.

Cada nó tem uma fila de respostas: a primeira chamada recebe a primeira, a segunda (se a
validação pediu outra tentativa) recebe a segunda, e assim por diante. A última se repete.
Uma resposta pode ser um modelo pydantic, um dicionário (validado contra o esquema da tarefa,
como faria a API) ou uma função que recebe o pedido.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import pydantic
from pydantic import BaseModel

from prumo_motor.ia.adaptador import Resposta, SaidaInvalida

Gravacao = BaseModel | Mapping[str, Any] | Callable[[str], BaseModel | Mapping[str, Any]]


@dataclass(frozen=True)
class Recebido:
    no: str
    contexto: str
    pedido: str


class MotorGravado:
    def __init__(
        self, respostas: Mapping[str, Gravacao | Sequence[Gravacao]], modelo: str = "gravado"
    ) -> None:
        self.modelo = modelo
        self._respostas = {
            no: list(r) if isinstance(r, list | tuple) else [r] for no, r in respostas.items()
        }
        self._usos: dict[str, int] = defaultdict(int)
        self.recebidos: list[Recebido] = []

    def chamar[T: BaseModel](
        self, no: str, contexto: str, pedido: str, esquema: type[T]
    ) -> Resposta[T]:
        self.recebidos.append(Recebido(no, contexto, pedido))
        if no not in self._respostas:
            raise KeyError(f"motor gravado sem resposta para o nó '{no}'")
        fila = self._respostas[no]
        gravacao = fila[min(self._usos[no], len(fila) - 1)]
        self._usos[no] += 1
        bruto = gravacao(pedido) if callable(gravacao) else gravacao
        dados = bruto.model_dump(mode="json") if isinstance(bruto, BaseModel) else dict(bruto)
        try:
            return Resposta(saida=esquema.model_validate(dados), request_id=f"gravado:{no}")
        except pydantic.ValidationError as e:
            raise SaidaInvalida(str(e)) from e

    def chamadas(self, no: str) -> list[Recebido]:
        return [r for r in self.recebidos if r.no == no]
