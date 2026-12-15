"""Acessos: quem entra no Prumo por token e o que pode fazer — criar, listar e revogar pela tela.

O mesmo que a linha de comando (`python -m prumo_motor.api.tokens`) faz, para quem tem o escopo
`administrar`:

- o token aparece **uma vez**, na resposta da criação (que não fica em cache); o banco guarda só o
  SHA-256 e o prefixo;
- quem cria é quem está logado — o cliente não diz em nome de quem (Art. 2);
- token de pessoa leva nome de pessoa: é o nome que vai para "registrado por" nas atas;
- ninguém revoga o próprio token na tela — perderia o acesso no meio do caminho;
- criar e revogar ficam na auditoria com o prefixo, nunca com o token.

Contas da organização (Entra ID) recebem os escopos pelos papéis de aplicativo no Azure; não se
gerenciam aqui.
"""

# Sem `from __future__ import annotations`, como em app.py: o FastAPI lê as anotações das rotas.
from typing import Annotated, Any, Literal

from fastapi import Body, FastAPI, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from prumo_motor.api.autenticacao import ESCOPOS, criar_token
from prumo_motor.api.registro import Registro, TokenRegistrado
from prumo_motor.grafos.esquemas import _nome_de_pessoa
from prumo_motor.grafos.rito import EntradaRecusada, problemas_pydantic

DESCRICAO: dict[str, str] = {
    "ler": "ver projetos, painel, busca, avisos e ritos",
    "operar": "abrir ritos, responder, decidir e registrar medições, riscos, papéis",
    "auditar": "ler a auditoria: quem chamou o quê, com que resultado",
    "administrar": "admin do método (grafos, propostas) e acessos",
}
Escopo = Literal["ler", "operar", "auditar", "administrar"]


class NovoAcesso(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    nome: str = Field(min_length=2, description="a pessoa, ou o serviço que vai usar o token")
    tipo: Literal["pessoa", "servico"]
    escopos: list[Escopo] = Field(min_length=1)

    @model_validator(mode="after")
    def _nome(self) -> "NovoAcesso":
        if self.tipo == "pessoa":
            _nome_de_pessoa(self.nome, "nome")
        return self


def acesso_json(t: TokenRegistrado, quem: str | None = None) -> dict[str, Any]:
    return {
        "prefixo": t.prefixo,
        "nome": t.nome,
        "tipo": t.tipo,
        "escopos": [e for e in ESCOPOS if e in t.escopos],
        "criado_por": t.criado_por,
        "criado_em": t.criado_em.isoformat(),
        "revogado_em": t.revogado_em.isoformat() if t.revogado_em else None,
        "ativo": t.revogado_em is None,
        "voce": quem == f"token:{t.prefixo}",
    }


def _do_prefixo(registro: Registro, prefixo: str) -> TokenRegistrado:
    t = next((x for x in registro.tokens() if x.prefixo == prefixo), None)
    if t is None:
        raise HTTPException(404, f"nenhum acesso com o prefixo {prefixo}")
    return t


CorpoAcesso = Annotated[dict[str, Any], Body()]


def rotas_acessos(app: FastAPI, c: Any, administrar: Any, anotar: Any) -> None:
    @app.get("/admin/acessos")
    def listar(p: administrar) -> dict[str, Any]:
        tokens = c.registro.tokens()
        ordem = sorted(tokens, key=lambda t: (t.revogado_em is not None, t.nome.casefold()))
        return {
            "acessos": [acesso_json(t, p.id) for t in ordem],
            "escopos": DESCRICAO,
        }

    @app.post("/admin/acessos", status_code=201)
    def criar(
        request: Request, response: Response, corpo: CorpoAcesso, p: administrar
    ) -> dict[str, Any]:
        try:
            n = NovoAcesso.model_validate(corpo)
        except ValidationError as e:
            raise EntradaRecusada(problemas_pydantic(e)) from e
        try:
            token = criar_token(c.registro, n.nome, n.tipo, n.escopos, p.nome, c.agora())
        except ValueError as e:
            raise EntradaRecusada([str(e)]) from e
        criado = _do_prefixo(c.registro, token[:14])
        anotar(request, acesso=criado.prefixo, escopos=sorted(criado.escopos))
        response.headers["Cache-Control"] = "no-store"
        return {**acesso_json(criado, p.id), "token": token}

    @app.post("/admin/acessos/{prefixo}/revogar")
    def revogar(request: Request, prefixo: str, p: administrar) -> dict[str, Any]:
        t = _do_prefixo(c.registro, prefixo)
        anotar(request, acesso=prefixo)
        if p.id == f"token:{prefixo}":  # quem revoga o próprio acesso fica trancado do lado de fora
            raise EntradaRecusada(
                ["é o token desta sessão — entre com outro para revogá-lo, ou ficaria sem acesso"]
            )
        if t.revogado_em is not None:
            raise HTTPException(409, f"{prefixo} já estava revogado")
        c.registro.revogar_token(prefixo, c.agora())
        return acesso_json(_do_prefixo(c.registro, prefixo), p.id)
