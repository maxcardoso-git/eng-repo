"""Admin do método: o grafo é o do LangGraph, o caminho vem dos checkpoints, o método só se lê do
que é método, e toda edição é proposta — com motivo, revisão independente e publicação em ramo."""

from __future__ import annotations

import hashlib
import shutil
import subprocess
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from prumo_motor.api.admin import RESUMO_DO_PASSO, RITOS, estrutura
from prumo_motor.api.autenticacao import criar_token
from prumo_motor.api.config import Config
from prumo_motor.api.publicacao import DestinoGit
from prumo_motor.api.registro import PropostaMetodo
from prumo_motor.exemplos import tela_exportacao as tela
from prumo_motor.ia.contexto import raiz_do_metodo

ARQUIVO = "prumo-riscos/SKILL.md"


def _sha(texto: str) -> str:
    return hashlib.sha256(texto.encode()).hexdigest()


@pytest.fixture
def metodo(tmp_path: Path) -> Path:
    """Cópia do método para propor e mudar sem tocar no repositório."""
    raiz = tmp_path / "metodo"
    origem = raiz_do_metodo()
    (raiz / "comum").mkdir(parents=True)
    shutil.copy(origem / "CONSTITUICAO.md", raiz / "CONSTITUICAO.md")
    for skill in origem.glob("prumo-*/SKILL.md"):
        (raiz / skill.parent.name).mkdir()
        shutil.copy(skill, raiz / skill.parent.name / "SKILL.md")
    shutil.copy(origem / "comum/glossario-e-convencoes.md", raiz / "comum")
    return raiz


def _com_admins(api, metodo: Path):
    """Duas pessoas que administram o método — uma propõe, a outra revisa."""
    api.c.metodo = metodo
    api.ana = criar_token(api.c.registro, "Ana Lima", "pessoa", ["administrar"], "t", api.c.agora())
    api.bruno = criar_token(
        api.c.registro, "Bruno Reis", "pessoa", ["administrar"], "t", api.c.agora()
    )
    return api


@pytest.fixture
def admin(montar_api, metodo):
    return _com_admins(montar_api(), metodo)


def _propor(api, texto: str, motivo: str = "Explicita o EMV no mapeamento de riscos novos"):
    atual = api.get(f"/admin/metodo/{ARQUIVO}", api.ana).json()
    return api.post(
        "/admin/propostas",
        api.ana,
        json={"arquivo": ARQUIVO, "base_sha256": atual["sha256"], "texto": texto, "motivo": motivo},
    )


# --- acesso -------------------------------------------------------------------------------------


def test_admin_pede_o_escopo_administrar(admin):
    assert admin.get("/admin/grafos").status_code == 403  # operadora: ler e operar
    assert admin.get("/admin/grafos", admin.auditor).status_code == 403
    assert admin.get("/admin/grafos", admin.ana).status_code == 200


# --- grafos -------------------------------------------------------------------------------------


@pytest.mark.parametrize("tipo", list(RITOS))
def test_grafo_e_o_do_langgraph_e_todo_passo_tem_resumo(tipo):
    g = estrutura(tipo)
    _, construir = RITOS[tipo]
    nos_do_langgraph = set(construir(None, None).get_graph().nodes)
    assert {n["id"] for n in g["nos"]} == nos_do_langgraph
    for n in g["nos"]:
        if n["tipo"] not in ("inicio", "fim"):
            assert RESUMO_DO_PASSO.get(n["id"]), f"passo sem resumo: {n['id']}"
    assert {"origem": "decidir", "destino": "decidir", "condicional": True} in g["arestas"]


def test_cada_passo_se_classifica_pelo_proprio_codigo(admin):
    pedido = {n["id"]: n for n in admin.get("/admin/grafos/pedido", admin.ana).json()["nos"]}
    assert pedido["ler_pedido"]["tipo"] == "ia"
    assert pedido["ler_pedido"]["agentes"] == ["prumo-orquestrador"]
    assert pedido["enquadrar"]["agentes"] == ["prumo-resolucao"]
    assert pedido["alternativas"]["agentes"] == ["prumo-gates"]
    assert pedido["exigir_estimativa"]["tipo"] == "pausa"
    assert pedido["decidir"]["tipo"] == "pausa"
    assert pedido["classificar"]["tipo"] == "codigo"
    # publicar não chama a IA: os agentes aparecem como autores do que é publicado
    assert pedido["publicar_analise"]["tipo"] == "codigo"
    assert "prumo-custos" in pedido["publicar_analise"]["autores"]
    entrada = {n["id"]: n for n in admin.get("/admin/grafos/entrada", admin.ana).json()["nos"]}
    assert entrada["confirmar_rito"]["tipo"] == "pausa"
    assert entrada["levantar_mandato"]["agentes"] == ["prumo-iniciacao"]
    assert admin.get("/admin/grafos/qualificacao", admin.ana).status_code == 404


def test_caminho_do_rito_vem_dos_checkpoints(montar_api, metodo):
    # o rito roda com a IA gravada do exemplo "só mais essa tela"
    admin = _com_admins(montar_api(gravacoes=tela.GRAVACOES), metodo)
    refs = tela.montar_projeto(admin.c.bib)
    s = admin.post(
        "/ritos/pedido",
        json={
            "projeto": tela.SLUG,
            "pedido": tela.PEDIDO,
            "solicitante": tela.SOLICITANTE,
            "contexto": tela.contexto(refs).model_dump(mode="json"),
            "estimativa": tela.ESTIMATIVA.model_dump(mode="json"),
        },
    ).json()
    c = admin.get(f"/admin/ritos/{s['id']}/caminho", admin.ana).json()
    assert c["estado"] == "aguardando" and c["atual"] == ["decidir"]
    visitados = [v["no"] for v in c["visitas"]]
    assert visitados[0] == "ler_pedido" and "alternativas" in visitados
    assert all(v["segundos"] is not None and v["segundos"] >= 0 for v in c["visitas"])
    assert c["chamadas"]["ler_pedido"]["agente"] == "prumo-orquestrador"
    assert c["chamadas"]["alternativas"]["tentativas"] >= 1


# --- o texto do método --------------------------------------------------------------------------


def test_metodo_lista_e_le_so_o_que_e_metodo(admin):
    m = admin.get("/admin/metodo", admin.ana).json()
    arquivos = {a["arquivo"] for a in m["arquivos"]}
    assert "CONSTITUICAO.md" in arquivos and ARQUIVO in arquivos
    assert sum(a["grupo"] == "agente" for a in m["arquivos"]) == 10
    assert m["fonte_dos_limiares"] in arquivos and m["publicacao"] == "patch"
    assert {x["nome"] for x in m["limiares"]} >= {"tolerancia_custo", "idc_bloqueio"}
    lido = admin.get(f"/admin/metodo/{ARQUIVO}", admin.ana).json()
    assert lido["sha256"] == _sha(lido["conteudo"])
    for fora in ("../../pyproject.toml", "prumo-riscos/references/x.md", "README.md"):
        assert admin.get(f"/admin/metodo/{fora}", admin.ana).status_code == 404


# --- propostas ----------------------------------------------------------------------------------


def test_proposta_pede_motivo_de_verdade_e_texto_novo(admin, metodo):
    atual = (metodo / ARQUIVO).read_text()
    r = _propor(admin, atual)
    assert r.status_code == 422 and "igual ao arquivo atual" in str(r.json())
    r = _propor(admin, atual + "\nNova regra.\n", motivo="atualização")
    assert r.status_code == 422 and "não é motivo" in str(r.json())
    r = admin.post(
        "/admin/propostas",
        admin.ana,
        json={"arquivo": ARQUIVO, "base_sha256": "0" * 64, "texto": "x", "motivo": "m" * 12},
    )
    assert r.status_code == 409  # o arquivo que a pessoa leu não é mais o atual
    r = admin.post(
        "/admin/propostas",
        admin.ana,
        json={"arquivo": "../segredo", "base_sha256": "0" * 64, "texto": "x", "motivo": "m" * 12},
    )
    assert r.status_code == 422


def test_quem_propoe_nao_aprova_e_recusa_pede_motivo(admin, metodo):
    atual = (metodo / ARQUIVO).read_text()
    p = _propor(admin, atual + "\nNova regra de EMV.\n").json()
    assert p["estado"] == "aberta" and p["autor"] == "Ana Lima"
    assert "+Nova regra de EMV." in p["diff"] and p["diff"].startswith("diff --git a/")
    r = admin.post(f"/admin/propostas/{p['id']}/aprovar", admin.ana, json={})
    assert r.status_code == 422 and "revisão independente" in str(r.json())
    r = admin.post(f"/admin/propostas/{p['id']}/recusar", admin.bruno, json={"motivo": " "})
    assert r.status_code == 422
    r = admin.post(f"/admin/propostas/{p['id']}/aprovar", admin.bruno, json={"motivo": "Ok"})
    assert r.json()["estado"] == "aprovada" and r.json()["decidido_por"] == "Bruno Reis"
    r = admin.post(f"/admin/propostas/{p['id']}/recusar", admin.bruno, json={"motivo": "não"})
    assert r.status_code == 409  # decidida não se redecide
    patch = admin.get(f"/admin/propostas/{p['id']}/patch", admin.ana)
    assert patch.headers["content-type"].startswith("text/x-diff")
    r = admin.post(f"/admin/propostas/{p['id']}/publicar", admin.ana)
    assert r.status_code == 409 and "patch" in r.json()["detail"]


def test_proposta_desatualizada_nao_se_aprova(admin, metodo):
    atual = (metodo / ARQUIVO).read_text()
    p = _propor(admin, atual + "\nRegra A.\n").json()
    (metodo / ARQUIVO).write_text(atual + "\nOutra mudança que chegou antes.\n")
    assert admin.get(f"/admin/propostas/{p['id']}", admin.ana).json()["desatualizada"]
    r = admin.post(f"/admin/propostas/{p['id']}/aprovar", admin.bruno, json={})
    assert r.status_code == 409 and "mudou depois da proposta" in r.json()["detail"]


def test_aprovada_vira_ramo_no_git_sem_tocar_no_motor(admin, metodo, tmp_path):
    trabalho, central = tmp_path / "trabalho", tmp_path / "central.git"
    shutil.copytree(metodo, trabalho)

    def git(*args, cwd=trabalho):
        return subprocess.run(
            ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
        ).stdout.strip()

    git("init", "--quiet", "--initial-branch=motor")
    git("add", ".")
    git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "--quiet", "-m", "método")
    git("clone", "--quiet", "--bare", str(trabalho), str(central), cwd=tmp_path)
    admin.c.git = DestinoGit(remoto=str(central))

    novo = (metodo / ARQUIVO).read_text() + "\nRegra publicada.\n"
    p = _propor(admin, novo).json()
    admin.post(f"/admin/propostas/{p['id']}/aprovar", admin.bruno, json={"motivo": "Revisado"})
    r = admin.post(f"/admin/propostas/{p['id']}/publicar", admin.ana).json()
    assert r["estado"] == "publicada" and r["ramo"] == "metodo/proposta-0001"
    assert git("show", f"metodo/proposta-0001:{ARQUIVO}", cwd=central) == novo.rstrip("\n")
    mensagem = git("log", "-1", "--format=%B", "metodo/proposta-0001", cwd=central)
    assert "Proposta por: Ana Lima" in mensagem and "Aprovada por: Bruno Reis" in mensagem
    assert git("show", f"motor:{ARQUIVO}", cwd=central) != novo.rstrip("\n")  # motor intacto
    r = admin.post(f"/admin/propostas/{p['id']}/publicar", admin.ana)
    assert r.status_code == 409  # publicada não se publica de novo


# --- banco --------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "sql",
    [
        "UPDATE proposta_metodo SET texto = 'outro'",
        "UPDATE proposta_metodo SET motivo = 'outro motivo qualquer'",
        "UPDATE proposta_metodo SET estado = 'publicada', commit = 'x', publicado_em = now()",
        "DELETE FROM proposta_metodo",
    ],
)
def test_proposta_nao_se_reescreve_nem_pelo_banco(montar_api, url_postgres, postgres_limpo, sql):
    api = montar_api(config=Config(url_banco=url_postgres))
    api.c.registro.gravar_proposta(
        PropostaMetodo(
            arquivo=ARQUIVO,
            base_sha256="a" * 64,
            base="antes",
            texto="depois",
            motivo="Explicita o EMV",
            autor="Ana Lima",
            autor_id="token:prumo_x",
            criado_em=api.c.agora(),
        )
    )
    with pytest.raises(DBAPIError, match="prumo:"), api.c.registro._engine.begin() as c:
        c.execute(text(sql))
