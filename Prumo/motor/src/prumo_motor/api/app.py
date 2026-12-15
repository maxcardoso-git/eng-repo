"""O aplicativo FastAPI: rotas, autenticação por escopo, auditoria e o mapa de erros para HTTP.

Rotas (todas exigem `Authorization: Bearer`, menos `/saude`):

| Rota | Escopo | O quê |
|---|---|---|
| `GET /saude` | — | o processo responde |
| `GET /config` | — | o que o web app precisa antes do login (Entra ID, listas do método) |
| `GET /eu` | qualquer | quem o token diz que você é, e o que pode |
| `POST /fontes` | operar | envia um arquivo (texto, PDF, DOCX); devolve o id e se foi lido |
| `GET /fontes/{id}` | ler | o que se extraiu do arquivo, ou o motivo de não se ler |
| `POST /ritos/entrada` | operar | abre Abertura/Assunção; fonte pode vir por `arquivo_id` |
| `POST /ritos/pedido` | operar | abre Pedido fora da base |
| `POST /triagem` | operar | pedido em texto livre → proposta de rito e de entrada, para revisar |
| `GET /rascunhos/entrada` | operar | formulário do rito de entrada, sem triagem |
| `GET /projetos/{slug}/rascunho-pedido` | operar | formulário do Pedido fora da base, sem triagem |
| `GET /ritos` | ler | ritos abertos pela API (`?projeto=`) |
| `GET /ritos/{id}` | ler | estado, pergunta, resposta, eventos de andamento, erro |
| `POST /ritos/{id}/respostas` | operar | responde; na decisão, registra quem está logado |
| `POST /ritos/{id}/repetir` | operar | repete o passo que falhou |
| `GET /projetos` | ler | os projetos do escritório |
| `GET /projetos/{slug}` | ler | catálogo, pendências e a última varredura |
| `GET /projetos/{slug}/artefatos/{id}` | ler | conteúdo de uma versão (`?versao=`) |
| `GET /auditoria` | auditar | o registro de operações e acessos negados |
| `POST /assistente` | ler | pergunta sobre os projetos; SSE com texto, gráficos e fontes |
| `POST /projetos/{slug}/riscos/importacao` | operar | lê um `RIS`: o rascunho dos riscos |
| `POST /projetos/{slug}/riscos/importacao/confirmar` | operar | grava o rascunho (tudo ou nada) |
| `GET /admin/acessos` | administrar | os tokens, sem o segredo, e o que cada escopo permite |
| `POST /admin/acessos` | administrar | cria um token e o devolve uma vez |
| `POST /admin/acessos/{prefixo}/revogar` | administrar | revoga (o da própria sessão, não) |
"""

# Sem `from __future__ import annotations`: o FastAPI lê as anotações das rotas para achar as
# dependências (`Ler`, `Operar`…), e elas são definidas dentro de `criar_app`.

import hashlib
import logging
import uuid
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import Annotated, Any

import anyio
from fastapi import Body, Depends, FastAPI, HTTPException, Query, Request, Response, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from prumo_motor.api.acessos import rotas_acessos
from prumo_motor.api.admin import rotas_admin
from prumo_motor.api.assistente import rotas_assistente
from prumo_motor.api.autenticacao import Autenticador, NaoAutenticado, Principal
from prumo_motor.api.avisos import rotas_avisos
from prumo_motor.api.busca import rotas_busca
from prumo_motor.api.calibracao import rotas_calibracao
from prumo_motor.api.controle import rotas_controle
from prumo_motor.api.entregas import rotas_entregas
from prumo_motor.api.execucao import Execucao, RitoDesconhecido, RitoOcupado
from prumo_motor.api.importar_riscos import rotas_importar_riscos
from prumo_motor.api.linha_de_base import rotas_linha_de_base
from prumo_motor.api.marcos import rotas_marcos
from prumo_motor.api.painel import rotas_painel
from prumo_motor.api.papeis import rotas_papeis
from prumo_motor.api.publicacao import DestinoGit
from prumo_motor.api.registro import (
    ArquivoGuardado,
    ItemAuditoria,
    Registro,
    VersaoJaRegistrada,
)
from prumo_motor.api.riscos import rotas_riscos
from prumo_motor.arquivos import LIMITE_BYTES, ArquivoGrandeDemais, ler_arquivo
from prumo_motor.biblioteca.armazem import ProjetoInexistente
from prumo_motor.biblioteca.modelo import Acervo, Artefato, Classificacao, Precedencia
from prumo_motor.biblioteca.servico import Biblioteca
from prumo_motor.grafos.rito import EntradaRecusada, RitoNaoAguarda
from prumo_motor.grafos.triagem import Arquivo, rascunho_entrada, rascunho_pedido
from prumo_motor.ia.adaptador import FalhaIA, IAIndisponivel
from prumo_motor.ia.contexto import raiz_do_metodo
from prumo_motor.ia.conversa import ConversaPreguicosa, ModeloDeConversa
from prumo_motor.ia.provedor import ERROS_DA_API

log = logging.getLogger(__name__)

LEITURAS = ("GET", "HEAD", "OPTIONS")


def _agora() -> datetime:
    return datetime.now(UTC)


@dataclass
class Componentes:
    bib: Biblioteca
    registro: Registro
    execucao: Execucao
    autenticador: Autenticador
    agora: Callable[[], datetime] = _agora
    novo_id: Callable[[], str] = field(default=lambda: uuid.uuid4().hex)
    fechar: Callable[[], None] = field(default=lambda: None)
    entra: dict[str, str] | None = None
    """Para o web app entrar pelo Entra ID: tenant, cliente e escopo. None: só token."""
    metodo: Path = field(default_factory=raiz_do_metodo)
    """Onde está o texto do método que os nós de IA leem (o admin lê e propõe mudar)."""
    git: DestinoGit | None = None
    """Para onde vão as propostas aprovadas no admin. None: só patch para baixar."""
    conversa: ModeloDeConversa = field(default_factory=ConversaPreguicosa)
    """O modelo do assistente: Claude (criado na primeira pergunta); gravado nos testes."""


# --- auditoria ---------------------------------------------------------------------------------


class MiddlewareAuditoria:
    """Grava cada operação (o que não é leitura) e cada 401/403, com quem, o quê, o status e o
    SHA-256 do corpo — nunca o corpo. As rotas anotam em `scope["prumo"]` o rito e o arquivo.

    A gravação acontece depois da resposta: falha dela vai para o log e não desfaz a operação.
    """

    def __init__(self, app: Any, registro: Registro, agora: Callable[[], datetime]) -> None:
        self.app = app
        self.registro = registro
        self.agora = agora

    async def __call__(self, scope: dict, receive: Callable, send: Callable) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        info: dict[str, Any] = {}
        scope["prumo"] = info
        resumo, lidos, status = hashlib.sha256(), 0, 500

        async def receber() -> dict:
            nonlocal lidos
            msg = await receive()
            if msg["type"] == "http.request":
                corpo = msg.get("body", b"")
                resumo.update(corpo)
                lidos += len(corpo)
            return msg

        async def enviar(msg: dict) -> None:
            nonlocal status
            if msg["type"] == "http.response.start":
                status = msg["status"]
            await send(msg)

        try:
            await self.app(scope, receber, enviar)
        finally:
            if scope["method"] not in LEITURAS or status in (401, 403):
                p: Principal | None = info.pop("principal", None)
                item = ItemAuditoria(
                    em=self.agora(),
                    metodo=scope["method"],
                    caminho=scope["path"],
                    status=status,
                    principal=p.id if p else None,
                    nome=p.nome if p else None,
                    origem=p.origem if p else None,
                    corpo_sha256=resumo.hexdigest() if lidos else None,
                    rito_id=info.pop("rito_id", None),
                    detalhe=info or None,
                )
                try:
                    await anyio.to_thread.run_sync(self.registro.auditar, item)
                except Exception:
                    log.exception("auditoria não gravada: %s %s", item.metodo, item.caminho)


def _anotar(request: Request, **valores: Any) -> None:
    request.scope.setdefault("prumo", {}).update(valores)


# --- corpo dos pedidos -------------------------------------------------------------------------


class TriagemAPI(BaseModel):
    texto: str = Field(min_length=1)
    arquivos: list[str] = Field(default_factory=list)
    projeto: str | None = None


class PedidoForaDaBaseAPI(BaseModel):
    projeto: str
    pedido: str
    solicitante: str
    contexto: dict[str, Any]
    estimativa: dict[str, Any] | None = None


def arquivos_da_triagem(ids: list[str], registro: Registro) -> list[Arquivo]:
    arquivos, problemas = [], []
    for i in ids:
        g = registro.arquivo(i)
        if g is None:
            problemas.append(f"arquivo {i} não foi enviado (POST /fontes)")
        else:
            arquivos.append(Arquivo(g.id, g.lido.nome_arquivo, g.lido.conteudo, g.lido.motivo))
    if problemas:
        raise EntradaRecusada(problemas)
    return arquivos


def resolver_fontes_novas(corpo: dict[str, Any], registro: Registro) -> dict[str, Any]:
    """Fonte nova na resposta à pergunta de rito: o arquivo enviado vira o texto dele. Ilegível
    não serve — a fonte nova é o que reabre a evidência."""
    fontes, problemas = [], []
    for i, f in enumerate(corpo.get("fontes") or []):
        if not isinstance(f, dict) or "arquivo_id" not in f:
            fontes.append(f)
            continue
        f = dict(f)
        g = registro.arquivo(str(f.pop("arquivo_id")))
        if g is None:
            problemas.append(f"fontes.{i}: arquivo não foi enviado (POST /fontes)")
        elif not g.lido.legivel:
            problemas.append(
                f"fontes.{i}: {g.lido.nome_arquivo} é ilegível ({g.lido.motivo}) — traga a "
                "versão legível"
            )
        else:
            nome = f.pop("nome", None) or g.lido.nome_arquivo
            fontes.append({**f, "nome": nome, "conteudo": g.lido.conteudo})
    if problemas:
        raise EntradaRecusada(problemas)
    return {**corpo, "fontes": fontes} if "fontes" in corpo else corpo


def resolver_arquivos(corpo: dict[str, Any], registro: Registro) -> dict[str, Any]:
    """Troca `arquivo_id` pelo que se extraiu do arquivo. Legível vira fonte com o texto;
    ilegível vira "encontrada, ilegível" — e precisa dizer o que sustenta, senão não se sabe o que
    fica bloqueado."""
    fontes: list[Any] = []
    ilegiveis: list[Any] = []
    problemas: list[str] = []
    for i, f in enumerate(corpo.get("fontes_ilegiveis") or []):
        # o rascunho da triagem devolve a ilegível com `arquivo_id`: o motivo vem do arquivo
        if not isinstance(f, dict) or "arquivo_id" not in f:
            ilegiveis.append(f)
            continue
        f = dict(f)
        guardado = registro.arquivo(str(f.pop("arquivo_id")))
        if guardado is None:
            problemas.append(f"fontes_ilegiveis.{i}: arquivo não foi enviado (POST /fontes)")
        elif guardado.lido.legivel:
            problemas.append(
                f"fontes_ilegiveis.{i}: {guardado.lido.nome_arquivo} se deixa ler — vai em fontes"
            )
        else:
            nome = f.pop("nome", None) or guardado.lido.nome_arquivo
            ilegiveis.append({**f, "nome": nome, "motivo": guardado.lido.motivo})
    for i, f in enumerate(corpo.get("fontes") or []):
        if not isinstance(f, dict) or "arquivo_id" not in f:
            fontes.append(f)
            continue
        f = dict(f)
        arquivo_id = str(f.pop("arquivo_id"))
        guardado = registro.arquivo(arquivo_id)
        if guardado is None:
            problemas.append(f"fontes.{i}: arquivo {arquivo_id} não foi enviado (POST /fontes)")
            continue
        lido = guardado.lido
        nome = f.pop("nome", None) or lido.nome_arquivo
        sustenta, dono = f.pop("sustenta", None), f.pop("dono", None)
        if lido.legivel:
            fontes.append({**f, "nome": nome, "conteudo": lido.conteudo})
        elif not sustenta:
            problemas.append(
                f"fontes.{i}: {nome} é ilegível ({lido.motivo}) — diga o que ele sustenta "
                "(campo sustenta): sem isso não se sabe o que fica bloqueado"
            )
        else:
            ilegiveis.append(
                {
                    **f,
                    "nome": nome,
                    "motivo": lido.motivo,
                    "sustenta": sustenta,
                    **({"dono": dono} if dono else {}),
                }
            )
    if problemas:
        raise EntradaRecusada(problemas)
    return {**corpo, "fontes": fontes, "fontes_ilegiveis": ilegiveis}


# --- respostas ---------------------------------------------------------------------------------


def _arquivo_json(g: ArquivoGuardado, conteudo: bool = False) -> dict[str, Any]:
    lido = g.lido
    corpo = {
        "id": g.id,
        "nome_arquivo": lido.nome_arquivo,
        "tipo": lido.tipo,
        "sha256": lido.sha256,
        "tamanho": lido.tamanho,
        "paginas": lido.paginas,
        "legivel": lido.legivel,
        "motivo": lido.motivo,
        "avisos": list(lido.avisos),
        "enviado_por": g.enviado_por,
        "enviado_em": g.enviado_em.isoformat(),
    }
    if conteudo:
        corpo["conteudo"] = lido.conteudo
    return corpo


def _artefato_json(a: Artefato) -> dict[str, Any]:
    v = a.ultima
    return {
        "id": a.id,
        "documento": a.documento,
        "tipo": a.tipo,
        "tema": a.tema.value,
        "estado": a.estado.value,
        "versao": v.numero,
        "ref": str(v.ref),
        "autor": v.autor,
        "data_inclusao": v.data_inclusao.isoformat(),
        "aprovador": a.aprovador,
    }


def _projeto_json(acervo: Acervo) -> dict[str, Any]:
    p = acervo.projeto
    v = acervo.varreduras[-1] if acervo.varreduras else None
    return {
        "ultima_varredura": (
            {
                "data": v.data.isoformat(),
                "gate": v.gate.value,
                "conclusao": v.conclusao.value,
                "verificacoes": [
                    {
                        "ordem": x.verificacao.ordem,
                        "texto": x.verificacao.texto,
                        "ok": x.ok,
                        "itens": list(x.itens),
                    }
                    for x in v.verificacoes
                ],
            }
            if v
            else None
        ),
        "slug": p.slug,
        "nome": p.nome,
        "curador": p.curador,
        "criado_em": p.criado_em.isoformat(),
        "artefatos": [_artefato_json(a) for a in acervo.todos()],
        "pendencias": [
            {
                "numero": x.numero,
                "tipo": x.tipo.value,
                "descricao": x.descricao,
                "dono": x.dono,
                "prazo": x.prazo.isoformat(),
                "estado": x.estado.value,
                "gate": x.gate.value if x.gate else None,
                "referencia": str(x.referencia) if x.referencia else None,
                "caminho_esperado": x.caminho_esperado,
            }
            for x in acervo.pendencias
        ],
    }


# --- aplicativo --------------------------------------------------------------------------------


def criar_app(c: Componentes) -> FastAPI:
    @asynccontextmanager
    async def ciclo(_: FastAPI) -> AsyncIterator[None]:
        yield
        c.fechar()

    app = FastAPI(
        title="Prumo — motor",
        version="0.1.0",
        summary="Ritos do escritório de projetos por HTTP: iniciar, pausar no portão, decidir.",
        lifespan=ciclo,
    )
    app.add_middleware(MiddlewareAuditoria, registro=c.registro, agora=c.agora)

    def principal(request: Request) -> Principal:
        try:
            p = c.autenticador.autenticar(request.headers.get("authorization"))
        except NaoAutenticado as e:
            _anotar(request, motivo=str(e))
            raise HTTPException(401, str(e), headers={"WWW-Authenticate": "Bearer"}) from e
        _anotar(request, principal=p)
        return p

    def exige(escopo: str) -> Callable[..., Principal]:
        def conferir(request: Request, p: Annotated[Principal, Depends(principal)]) -> Principal:
            if escopo not in p.escopos:
                _anotar(request, motivo=f"falta o escopo {escopo}")
                raise HTTPException(403, f"falta o escopo '{escopo}'")
            return p

        return conferir

    Quem = Annotated[Principal, Depends(principal)]
    Ler = Annotated[Principal, Depends(exige("ler"))]
    Operar = Annotated[Principal, Depends(exige("operar"))]
    Auditar = Annotated[Principal, Depends(exige("auditar"))]
    Administrar = Annotated[Principal, Depends(exige("administrar"))]

    # -- erros --------------------------------------------------------------------------------

    @app.exception_handler(EntradaRecusada)
    def _recusada(_: Request, e: EntradaRecusada) -> JSONResponse:
        return JSONResponse({"detail": "entrada recusada", "problemas": e.problemas}, 422)

    @app.exception_handler(RitoNaoAguarda)
    @app.exception_handler(RitoOcupado)
    @app.exception_handler(VersaoJaRegistrada)
    def _conflito(_: Request, e: Exception) -> JSONResponse:
        return JSONResponse({"detail": str(e)}, 409)

    @app.exception_handler(RitoDesconhecido)
    def _rito_desconhecido(_: Request, e: RitoDesconhecido) -> JSONResponse:
        return JSONResponse({"detail": f"rito {e.args[0]} não existe"}, 404)

    @app.exception_handler(ProjetoInexistente)
    def _projeto_inexistente(_: Request, e: ProjetoInexistente) -> JSONResponse:
        return JSONResponse({"detail": f"projeto não existe: {e}"}, 404)

    @app.exception_handler(ArquivoGrandeDemais)
    def _grande(_: Request, e: ArquivoGrandeDemais) -> JSONResponse:
        return JSONResponse({"detail": str(e)}, 413)

    # -- rotas --------------------------------------------------------------------------------

    @app.get("/saude")
    def saude() -> dict[str, Any]:
        return {"ok": True}

    @app.get("/config")
    def config_web() -> dict[str, Any]:
        return {
            "entra": c.entra,
            "precedencias": [x.rotulo for x in Precedencia],
            "classificacoes": [x.value for x in Classificacao],
        }

    @app.get("/eu")
    def eu(p: Quem) -> dict[str, Any]:
        return {
            "id": p.id,
            "nome": p.nome,
            "tipo": p.tipo,
            "origem": p.origem,
            "escopos": sorted(p.escopos),
        }

    @app.post("/fontes", status_code=201)
    def enviar_fonte(request: Request, arquivo: UploadFile, p: Operar) -> dict[str, Any]:
        dados = arquivo.file.read(LIMITE_BYTES + 1)
        nome = PurePosixPath((arquivo.filename or "").replace("\\", "/")).name
        lido = ler_arquivo(nome or "arquivo-sem-nome", dados)
        guardado = ArquivoGuardado(c.novo_id(), lido, p.nome, c.agora())
        c.registro.gravar_arquivo(guardado)
        _anotar(request, arquivo_id=guardado.id, sha256=lido.sha256, legivel=lido.legivel)
        return _arquivo_json(guardado)

    @app.get("/fontes/{arquivo_id}")
    def ver_fonte(arquivo_id: str, _: Ler) -> dict[str, Any]:
        g = c.registro.arquivo(arquivo_id)
        if g is None:
            raise HTTPException(404, f"arquivo {arquivo_id} não existe")
        return _arquivo_json(g, conteudo=True)

    @app.post("/ritos/entrada", status_code=202)
    def iniciar_entrada(
        request: Request,
        response: Response,
        corpo: Annotated[dict[str, Any], Body()],
        p: Operar,
    ) -> dict[str, Any]:
        rito_id = c.execucao.iniciar_entrada(resolver_arquivos(corpo, c.registro), p)
        _anotar(request, rito_id=rito_id)
        response.headers["Location"] = f"/ritos/{rito_id}"
        return c.execucao.situacao(rito_id)

    @app.post("/ritos/pedido", status_code=202)
    def iniciar_pedido(
        request: Request, response: Response, corpo: PedidoForaDaBaseAPI, p: Operar
    ) -> dict[str, Any]:
        rito_id = c.execucao.iniciar_pedido(corpo.model_dump(), p)
        _anotar(request, rito_id=rito_id)
        response.headers["Location"] = f"/ritos/{rito_id}"
        return c.execucao.situacao(rito_id)

    @app.post("/triagem")
    def triar_pedido(request: Request, corpo: TriagemAPI, p: Operar) -> Any:
        arquivos = arquivos_da_triagem(corpo.arquivos, c.registro)
        try:
            proposta = c.execucao.triar(corpo.texto, arquivos, corpo.projeto or None, p)
        except ValueError as e:
            raise EntradaRecusada([str(e)]) from e
        except FalhaIA as e:
            _anotar(request, motivo="triagem não saiu")
            return JSONResponse(
                {
                    "detail": "a triagem não saiu — abra o formulário sem triagem",
                    "problemas": e.problemas,
                },
                502,
            )
        except IAIndisponivel as e:
            _anotar(request, motivo="IA não configurada")
            return JSONResponse(
                {
                    "detail": "a IA não está configurada neste servidor — abra o formulário sem "
                    "triagem",
                    "problemas": [str(e)],
                },
                503,
            )
        except ERROS_DA_API as e:
            _anotar(request, motivo="IA não respondeu")
            return JSONResponse(
                {
                    "detail": "a IA não respondeu — tente de novo ou abra o formulário sem triagem",
                    "problemas": [f"{type(e).__name__}: {e}"],
                },
                502,
            )
        _anotar(request, gatilho=proposta["gatilho"], rito=proposta["rito"])
        return proposta

    @app.get("/rascunhos/entrada")
    def rascunho_do_rito_de_entrada(p: Operar) -> dict[str, Any]:
        return rascunho_entrada(c.bib, p.nome)

    @app.get("/projetos/{slug}/rascunho-pedido")
    def rascunho_do_pedido(slug: str, _: Operar) -> dict[str, Any]:
        return rascunho_pedido(c.bib, slug)

    @app.get("/projetos")
    def listar_projetos(_: Ler) -> list[dict[str, Any]]:
        return [
            {
                "slug": x.slug,
                "nome": x.nome,
                "curador": x.curador,
                "criado_em": x.criado_em.isoformat(),
            }
            for x in c.bib.projetos()
        ]

    @app.get("/ritos")
    def listar_ritos(_: Ler, projeto: str | None = None) -> list[dict[str, Any]]:
        return [
            {
                "id": r.id,
                "tipo": r.tipo,
                "projeto": r.projeto,
                "criado_por": r.criado_por,
                "criado_em": r.criado_em.isoformat(),
            }
            for r in c.registro.ritos(projeto)
        ]

    @app.get("/ritos/{rito_id}")
    def ver_rito(rito_id: str, _: Ler, completo: bool = False) -> dict[str, Any]:
        return c.execucao.situacao(rito_id, completo=completo)

    @app.post("/ritos/{rito_id}/respostas", status_code=202)
    def responder(
        request: Request,
        rito_id: str,
        corpo: Annotated[dict[str, Any], Body()],
        p: Operar,
    ) -> dict[str, Any]:
        _anotar(request, rito_id=rito_id)
        c.execucao.responder(rito_id, resolver_fontes_novas(corpo, c.registro), p)
        return c.execucao.situacao(rito_id)

    @app.post("/ritos/{rito_id}/repetir", status_code=202)
    def repetir(request: Request, rito_id: str, p: Operar) -> dict[str, Any]:
        _anotar(request, rito_id=rito_id)
        c.execucao.repetir(rito_id)
        return c.execucao.situacao(rito_id)

    @app.get("/projetos/{slug}")
    def ver_projeto(slug: str, _: Ler) -> dict[str, Any]:
        return _projeto_json(c.bib.acervo(slug))

    @app.get("/projetos/{slug}/artefatos/{artefato_id}")
    def ver_artefato(
        slug: str, artefato_id: str, _: Ler, versao: int | None = None
    ) -> dict[str, Any]:
        a = c.bib.acervo(slug).artefato(artefato_id)
        v = (a.versao(versao) if versao else a.ultima) if a else None
        if a is None or v is None:
            raise HTTPException(404, f"{artefato_id} v{versao or 'atual'} não existe em {slug}")
        return {
            **_artefato_json(a),
            "versao": v.numero,
            "ref": str(v.ref),
            "autor": v.autor,
            "data_inclusao": v.data_inclusao.isoformat(),
            "bases": [str(b) for b in v.bases],
            "conteudo": v.conteudo,
        }

    @app.get("/auditoria")
    def ver_auditoria(
        _: Auditar,
        rito_id: str | None = None,
        depois_de: int = 0,
        limite: Annotated[int, Query(ge=1, le=500)] = 100,
    ) -> list[dict[str, Any]]:
        return [
            {**vars(i), "em": i.em.isoformat()}
            for i in c.registro.auditoria(rito_id=rito_id, depois_de=depois_de, limite=limite)
        ]

    rotas_painel(app, c, Ler, Operar)
    rotas_busca(app, c, Ler)
    rotas_avisos(app, c, Ler)
    rotas_assistente(app, c, Ler)
    rotas_linha_de_base(app, c, Ler, Operar)
    rotas_calibracao(app, c, Ler, Operar)
    rotas_papeis(app, c, Ler, Operar)
    rotas_marcos(app, c, Ler, Operar)
    rotas_entregas(app, c, Ler, Operar)
    rotas_riscos(app, c, Ler, Operar)
    rotas_importar_riscos(app, c, Operar)
    rotas_controle(app, c, Operar, _anotar)
    rotas_admin(app, c, Administrar)
    rotas_acessos(app, c, Administrar, _anotar)
    return app
