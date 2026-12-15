"""Tokens da API pela linha de comando (precisa de `PRUMO_BANCO_URL`).

    uv run python -m prumo_motor.api.tokens criar --nome "Integração Slack" --tipo servico \\
        --escopos ler,operar --por "Nome de quem cria"
    uv run python -m prumo_motor.api.tokens listar
    uv run python -m prumo_motor.api.tokens revogar prumo_AbCdEfGh

O token aparece uma vez, na criação. O banco guarda só o SHA-256 e o prefixo (para listar e
revogar).
"""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy import create_engine

from prumo_motor.api.autenticacao import ESCOPOS, criar_token
from prumo_motor.api.registro import Registro, RegistroPostgres
from prumo_motor.biblioteca.postgres import migrar


def executar(registro: Registro, argv: Sequence[str], saida=sys.stdout) -> int:
    p = argparse.ArgumentParser(prog="python -m prumo_motor.api.tokens")
    sub = p.add_subparsers(dest="comando", required=True)
    criar = sub.add_parser("criar", help="cria um token e o mostra uma vez")
    criar.add_argument("--nome", required=True, help="pessoa ou serviço que vai usá-lo")
    criar.add_argument("--tipo", choices=["pessoa", "servico"], required=True)
    criar.add_argument("--escopos", required=True, help=f"entre {','.join(ESCOPOS)}")
    criar.add_argument("--por", required=True, help="quem está criando")
    sub.add_parser("listar", help="lista os tokens (sem o segredo)")
    revogar = sub.add_parser("revogar", help="revoga pelo prefixo")
    revogar.add_argument("prefixo")
    a = p.parse_args(argv)
    agora = datetime.now(UTC)
    if a.comando == "criar":
        escopos = [e.strip() for e in a.escopos.split(",") if e.strip()]
        try:
            token = criar_token(registro, a.nome, a.tipo, escopos, a.por, agora)
        except ValueError as e:
            print(f"recusado: {e}", file=sys.stderr)
            return 2
        print(token, file=saida)
        print("Guarde agora: o token não é mostrado de novo.", file=sys.stderr)
        return 0
    if a.comando == "listar":
        for t in registro.tokens():
            situacao = f"revogado em {t.revogado_em:%Y-%m-%d}" if t.revogado_em else "ativo"
            print(
                f"{t.prefixo}  {t.tipo:<7}  {','.join(sorted(t.escopos)):<18}  {t.nome}  "
                f"(criado por {t.criado_por} em {t.criado_em:%Y-%m-%d}; {situacao})",
                file=saida,
            )
        return 0
    if registro.revogar_token(a.prefixo, agora):
        print(f"{a.prefixo} revogado", file=saida)
        return 0
    print(f"{a.prefixo}: não existe ou já estava revogado", file=sys.stderr)
    return 1


def main() -> None:
    url = os.environ.get("PRUMO_BANCO_URL")
    if not url:
        sys.exit("defina PRUMO_BANCO_URL: sem banco, os tokens sumiriam ao sair")
    engine = create_engine(url)
    migrar(engine)
    try:
        sys.exit(executar(RegistroPostgres(engine), sys.argv[1:]))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
