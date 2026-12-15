"""Quem está chamando: pessoa pelo Entra ID (OIDC), ou serviço/pessoa por token da API.

**Entra ID.** Token de acesso v2 emitido para o registro de aplicativo da API: assinatura RS256
pelas chaves publicadas do tenant, emissor `https://login.microsoftonline.com/{tenant}/v2.0`,
público = id do aplicativo (ou `api://{id}`), `tid` do tenant configurado. O manifesto do
aplicativo precisa de `accessTokenAcceptedVersion: 2`. Quem tem token válido lê; operar, auditar e
administrar exigem os papéis de aplicativo `Prumo.Operar`, `Prumo.Auditar` e `Prumo.Administrar`.

**Administrar** é cuidar do método (os grafos dos ritos e as propostas de mudança nos `SKILL.md`):
não inclui operar nem auditar — quem audita lê o rastro, quem administra propõe e aprova.

**Token da API.** `prumo_…`, criado pela linha de comando (`python -m prumo_motor.api.tokens`),
mostrado uma vez; o banco guarda só o SHA-256. Serve ao MCP, ao Slack/Teams e a scripts.
"""

from __future__ import annotations

import hashlib
import secrets
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Literal

import jwt

from prumo_motor.api.registro import Registro, TipoToken, TokenRegistrado

ESCOPOS = ("ler", "operar", "auditar", "administrar")
PAPEIS = {
    "Prumo.Operar": "operar",
    "Prumo.Auditar": "auditar",
    "Prumo.Administrar": "administrar",
}
PREFIXO = "prumo_"


class NaoAutenticado(Exception):
    """Sem credencial, ou credencial que não vale. A API responde 401."""


@dataclass(frozen=True)
class Principal:
    id: str
    nome: str
    tipo: TipoToken
    origem: Literal["entra", "token"]
    escopos: frozenset[str]


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def criar_token(
    registro: Registro,
    nome: str,
    tipo: TipoToken,
    escopos: Iterable[str],
    criado_por: str,
    agora: datetime,
) -> str:
    """Cria o token e devolve-o em claro — a única vez em que ele aparece."""
    escopos = frozenset(escopos)
    if not nome.strip() or not criado_por.strip():
        raise ValueError("token precisa de nome e de quem o criou")
    if tipo not in ("pessoa", "servico"):
        raise ValueError(f"tipo de token desconhecido: {tipo}")
    if not escopos or not escopos <= set(ESCOPOS):
        raise ValueError(f"escopos precisam estar entre {', '.join(ESCOPOS)}")
    token = PREFIXO + secrets.token_urlsafe(32)
    registro.gravar_token(
        TokenRegistrado(
            prefixo=token[:14],
            hash=hash_token(token),
            nome=nome.strip(),
            tipo=tipo,
            escopos=escopos,
            criado_por=criado_por.strip(),
            criado_em=agora,
        )
    )
    return token


ResolverChave = Callable[[str], Any]


def chaves_do_tenant(tenant: str) -> ResolverChave:
    cliente = jwt.PyJWKClient(
        f"https://login.microsoftonline.com/{tenant}/discovery/v2.0/keys",
        cache_keys=True,
        lifespan=3600,
    )
    return lambda token: cliente.get_signing_key_from_jwt(token).key


class VerificadorEntra:
    def __init__(self, tenant: str, cliente: str, chave: ResolverChave | None = None) -> None:
        self.tenant = tenant
        self.emissor = f"https://login.microsoftonline.com/{tenant}/v2.0"
        self.publicos = [cliente, f"api://{cliente}"]
        self._chave = chave or chaves_do_tenant(tenant)

    def verificar(self, token: str) -> Principal:
        try:
            reivindica = jwt.decode(
                token,
                self._chave(token),
                algorithms=["RS256"],
                audience=self.publicos,
                issuer=self.emissor,
                leeway=60,
                options={"require": ["exp", "iat", "iss", "aud", "tid", "oid"]},
            )
        except jwt.PyJWTError as e:
            raise NaoAutenticado(f"token do Entra ID recusado: {e}") from e
        if reivindica["tid"] != self.tenant:
            raise NaoAutenticado("token do Entra ID de outro tenant")
        papeis = set(reivindica.get("roles") or ())
        escopos = {"ler"} | {escopo for papel, escopo in PAPEIS.items() if papel in papeis}
        app = reivindica.get("idtyp") == "app"
        nome = reivindica.get("name") or reivindica.get("preferred_username") or reivindica["oid"]
        return Principal(
            id=f"entra:{reivindica['oid']}",
            nome=nome,
            tipo="servico" if app else "pessoa",
            origem="entra",
            escopos=frozenset(escopos),
        )


class Autenticador:
    def __init__(self, registro: Registro, entra: VerificadorEntra | None = None) -> None:
        self._registro = registro
        self._entra = entra

    def autenticar(self, authorization: str | None) -> Principal:
        tipo, _, token = (authorization or "").partition(" ")
        token = token.strip()
        if tipo.lower() != "bearer" or not token:
            raise NaoAutenticado("falta o cabeçalho Authorization: Bearer <token>")
        if token.startswith(PREFIXO):
            t = self._registro.token(hash_token(token))
            if t is None or t.revogado_em is not None:
                raise NaoAutenticado("token da API desconhecido ou revogado")
            return Principal(f"token:{t.prefixo}", t.nome, t.tipo, "token", t.escopos)
        if self._entra is None:
            raise NaoAutenticado("Entra ID não configurado nesta instalação: use um token prumo_")
        return self._entra.verificar(token)
