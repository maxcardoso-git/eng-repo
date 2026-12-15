"""Publica uma proposta aprovada no repositório central, como ramo `metodo/proposta-NNNN`.

O ramo não entra sozinho no `motor`: quem mantém o repositório junta, depois de sincronizar o
Cursor (`sincronizar-cursor.ps1`), verificar a independência e rodar os testes — os de
conformidade falham se o Markdown e o código divergirem. Assim o método continua com uma fonte só,
o git, lida pelo plugin e pelo motor.

Configuração: `PRUMO_GIT_REMOTO` (ex.: `git@servidor:/srv/git/prumo.git`), `PRUMO_GIT_CHAVE`
(caminho de uma chave SSH só para isso) e `PRUMO_GIT_RAMO` (o ramo de partida, padrão `motor`).
Sem remoto, a proposta aprovada fica disponível como patch para aplicar à mão.
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import tempfile
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from prumo_motor.api.registro import PropostaMetodo


class PublicacaoRecusada(RuntimeError):
    """O git recusou ou o arquivo no ramo de partida não é mais o que a proposta leu."""


@dataclass(frozen=True)
class DestinoGit:
    remoto: str
    ramo_base: str = "motor"
    chave: str | None = None

    @classmethod
    def do_ambiente(cls, env: Mapping[str, str] = os.environ) -> DestinoGit | None:
        remoto = env.get("PRUMO_GIT_REMOTO") or None
        if remoto is None:
            return None
        return cls(remoto, env.get("PRUMO_GIT_RAMO") or "motor", env.get("PRUMO_GIT_CHAVE") or None)


def ramo_da_proposta(id_: int) -> str:
    return f"metodo/proposta-{id_:04d}"


def mensagem_do_commit(p: PropostaMetodo) -> str:
    decisao = f"Aprovada por: {p.decidido_por}"
    if p.decidido_em:
        decisao += f" em {p.decidido_em:%Y-%m-%d}"
    linhas = [
        f"método: {p.arquivo} — {p.motivo}",
        "",
        f"Proposta {p.id} do admin do Prumo.",
        f"Proposta por: {p.autor}",
        decisao,
    ]
    if p.motivo_decisao:
        linhas.append(f"Na aprovação: {p.motivo_decisao}")
    linhas += [
        "",
        "Antes de juntar ao motor: sincronizar o Cursor (sincronizar-cursor.ps1), verificar a",
        "independência (verificar-independencia.ps1) e rodar os testes do motor.",
    ]
    return "\n".join(linhas) + "\n"


def publicar(destino: DestinoGit, p: PropostaMetodo) -> tuple[str, str]:
    """Clona o ramo de partida, confere que o arquivo ainda é a base da proposta, grava o texto
    novo num ramo próprio e o envia. Devolve (ramo, commit)."""
    if p.id is None or p.estado != "aprovada":
        raise PublicacaoRecusada("só se publica proposta aprovada")
    ramo = ramo_da_proposta(p.id)
    with tempfile.TemporaryDirectory(prefix="prumo-publicacao-") as tmp:
        env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
        if destino.chave:
            env["GIT_SSH_COMMAND"] = (
                f"ssh -i {destino.chave} -o IdentitiesOnly=yes -o BatchMode=yes "
                f"-o StrictHostKeyChecking=accept-new -o UserKnownHostsFile={tmp}/known_hosts"
            )
        repo = Path(tmp) / "repo"

        def git(*args: str) -> str:
            r = subprocess.run(
                ["git", *args],
                cwd=repo if repo.exists() else tmp,
                env=env,
                capture_output=True,
                text=True,
                timeout=120,
            )
            if r.returncode != 0:
                raise PublicacaoRecusada(f"git {args[0]}: {(r.stderr or r.stdout).strip()}")
            return r.stdout.strip()

        git(
            "clone",
            "--quiet",
            "--depth",
            "1",
            "--branch",
            destino.ramo_base,
            destino.remoto,
            str(repo),
        )
        alvo = repo / p.arquivo
        if not alvo.is_file():
            raise PublicacaoRecusada(f"{p.arquivo} não existe no ramo {destino.ramo_base}")
        atual = hashlib.sha256(alvo.read_bytes()).hexdigest()
        if atual != p.base_sha256:
            raise PublicacaoRecusada(
                f"{p.arquivo} mudou no ramo {destino.ramo_base} depois da proposta — "
                "proponha de novo sobre a versão atual"
            )
        alvo.write_text(p.texto, encoding="utf-8")
        git("checkout", "--quiet", "-b", ramo)
        git("add", "--", p.arquivo)
        git(
            "-c",
            "user.name=Prumo (admin do método)",
            "-c",
            "user.email=prumo-admin@localhost",
            "commit",
            "--quiet",
            "--author",
            f"{p.autor} <prumo-admin@localhost>",
            "-m",
            mensagem_do_commit(p),
        )
        commit = git("rev-parse", "HEAD")
        git("push", "--quiet", "origin", f"{ramo}:refs/heads/{ramo}")
    return ramo, commit
