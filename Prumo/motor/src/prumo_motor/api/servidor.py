"""O servidor que o time acessa: a API em `/api` e o web app (build estático) em `/`.

O web app é uma SPA: toda rota que não é arquivo do build devolve o `index.html`, e o roteador do
navegador decide a tela. Cabeçalhos de segurança valem para o web app; a API responde JSON.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from prumo_motor.api.app import Componentes, criar_app

ENTRA = "https://login.microsoftonline.com"
CSP = "; ".join(
    [
        "default-src 'self'",
        "script-src 'self'",
        "style-src 'self' 'unsafe-inline'",
        "img-src 'self' data:",
        "font-src 'self'",
        f"connect-src 'self' {ENTRA}",
        f"frame-src {ENTRA}",
        "frame-ancestors 'none'",
        "base-uri 'self'",
        "form-action 'self'",
    ]
)
CABECALHOS = {
    "content-security-policy": CSP,
    "x-content-type-options": "nosniff",
    "referrer-policy": "no-referrer",
    "x-frame-options": "DENY",
    "permissions-policy": "camera=(), microphone=(), geolocation=()",
}


def pasta_do_web(configurada: str | None) -> Path | None:
    """A pasta do build: a configurada, ou `motor/web/dist` ao lado do código. Sem build, None."""
    candidata = Path(configurada) if configurada else Path(__file__).parents[3] / "web" / "dist"
    return candidata if (candidata / "index.html").is_file() else None


class MiddlewareCabecalhos:
    def __init__(self, app: Any) -> None:
        self.app = app

    async def __call__(self, scope: dict, receive: Any, send: Any) -> None:
        if scope["type"] != "http" or scope["path"].startswith("/api"):
            await self.app(scope, receive, send)
            return

        async def enviar(msg: dict) -> None:
            if msg["type"] == "http.response.start":
                msg["headers"] = [
                    *msg.get("headers", []),
                    *((k.encode(), v.encode()) for k, v in CABECALHOS.items()),
                ]
            await send(msg)

        await self.app(scope, receive, enviar)


def criar_servidor(c: Componentes, web: Path | None) -> FastAPI:
    @asynccontextmanager
    async def ciclo(_: FastAPI) -> AsyncIterator[None]:
        yield
        c.fechar()  # o ciclo da API montada não roda: quem fecha é o servidor

    raiz = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=ciclo)
    raiz.add_middleware(MiddlewareCabecalhos)
    raiz.mount("/api", criar_app(c))
    if web is None:
        return raiz
    raiz.mount("/assets", StaticFiles(directory=web / "assets", check_dir=False), name="assets")
    indice = web / "index.html"

    @raiz.get("/{caminho:path}", include_in_schema=False)
    def spa(caminho: str) -> FileResponse:
        arquivo = (web / caminho).resolve()
        if caminho and arquivo.is_file() and arquivo.is_relative_to(web.resolve()):
            return FileResponse(arquivo)
        if caminho.startswith("api/"):
            raise HTTPException(404)
        return FileResponse(indice, headers={"cache-control": "no-cache"})

    return raiz
