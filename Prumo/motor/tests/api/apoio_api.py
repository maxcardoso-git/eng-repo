"""Apoio aos testes da API: Entra ID simulado, executor adiado, constantes."""

from __future__ import annotations

import time
from collections.abc import Callable
from concurrent.futures import Executor, Future
from datetime import date
from typing import Any

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa

HOJE = date(2026, 11, 20)
TENANT = "11111111-2222-3333-4444-555555555555"
CLIENTE = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
CHAVE_ENTRA = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OPERADORA = "Mariana Costa"


def token_entra(chave: Any = CHAVE_ENTRA, **muda: Any) -> str:
    """Token de acesso v2 como o Entra ID emite; `muda` troca ou (com None) tira reivindicações."""
    agora = int(time.time())
    reivindica = {
        "iss": f"https://login.microsoftonline.com/{TENANT}/v2.0",
        "aud": CLIENTE,
        "tid": TENANT,
        "oid": "0f0f0f0f-aaaa-bbbb-cccc-000000000001",
        "name": "Jorge Prado",
        "preferred_username": "jorge.prado@exemplo.com.br",
        "iat": agora,
        "nbf": agora,
        "exp": agora + 3600,
        "roles": ["Prumo.Operar"],
        **muda,
    }
    reivindica = {k: v for k, v in reivindica.items() if v is not None}
    return jwt.encode(reivindica, chave, algorithm="RS256", headers={"kid": "chave-1"})


class Adiado(Executor):
    """Guarda o passo para rodar quando o teste mandar — o rito fica "executando" até lá."""

    def __init__(self) -> None:
        self.fila: list[Callable[[], Any]] = []

    def submit(self, fn: Callable[..., Any], /, *args: Any, **kwargs: Any) -> Future:
        self.fila.append(lambda: fn(*args, **kwargs))
        return Future()

    def rodar(self) -> None:
        while self.fila:
            self.fila.pop(0)()
