"""Ambiente Alembic do motor. Roda sempre com a conexão entregue por `postgres.migrar()`."""

from alembic import context

import prumo_motor.api.tabelas  # noqa: F401  (registra as tabelas da API no metadata)
from prumo_motor.biblioteca.postgres import metadata

conexao = context.config.attributes.get("connection")
if conexao is None:
    raise RuntimeError("use prumo_motor.biblioteca.postgres.migrar(engine)")

context.configure(connection=conexao, target_metadata=metadata)
with context.begin_transaction():
    context.run_migrations()
