"""`uv run python -m prumo_motor.api` — sobe a API (em `/api`) e o web app (em `/`).

Sem `PRUMO_BANCO_URL`, tudo fica em memória: a API imprime um token de desenvolvimento (todos os
escopos), que vale até o processo parar. Com banco, crie tokens com
`python -m prumo_motor.api.tokens`.
"""

from __future__ import annotations

import os
import sys

import uvicorn

from prumo_motor.api.autenticacao import ESCOPOS, criar_token
from prumo_motor.api.config import Config, montar
from prumo_motor.api.servidor import criar_servidor, pasta_do_web


def main() -> None:
    config = Config.do_ambiente()
    c = montar(config)
    if c.registro.tipo == "memoria":
        token = criar_token(
            c.registro, "desenvolvimento local", "pessoa", ESCOPOS, "arranque", c.agora()
        )
        print(
            "prumo: sem PRUMO_BANCO_URL — tudo em memória, some ao parar.\n"
            f"prumo: token de desenvolvimento (vale até parar): {token}",
            file=sys.stderr,
        )
    if not (config.entra_tenant and config.entra_cliente):
        print("prumo: Entra ID não configurado — só tokens prumo_.", file=sys.stderr)
    web = pasta_do_web(config.web)
    if web is None:
        print("prumo: sem build do web app (web/dist) — só a API, em /api.", file=sys.stderr)
    uvicorn.run(
        criar_servidor(c, web),
        host=os.environ.get("PRUMO_HOST", "127.0.0.1"),
        port=int(os.environ.get("PRUMO_PORTA", "8000")),
        proxy_headers=True,
        forwarded_allow_ips=os.environ.get("PRUMO_PROXIES", "127.0.0.1"),
    )


if __name__ == "__main__":
    main()
