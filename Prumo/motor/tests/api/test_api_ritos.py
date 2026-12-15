"""Critério de pronto da F4: rito iniciado, pausado no portão e decidido pela API — com quem
decidiu e quem registrou na ata, e cada operação na auditoria."""

from __future__ import annotations

import hashlib
import io
import json

import pytest
from apoio_api import OPERADORA, Adiado
from pypdf import PdfWriter

from prumo_motor.exemplos import ritos_de_entrada as ex
from prumo_motor.exemplos import tela_exportacao as tela
from prumo_motor.ia.adaptador import FalhaIA
from prumo_motor.ia.gravado import MotorGravado

SLUG = "portal-fornecedores"


def _assuncao() -> dict:
    return ex.ASSUNCAO.model_dump(mode="json")


def _conteudo(api, slug: str, ref: str) -> str:
    artefato_id, _, versao = ref.partition(" v")
    r = api.get(f"/projetos/{slug}/artefatos/{artefato_id}", params={"versao": versao})
    assert r.status_code == 200, r.text
    return r.json()["conteudo"]


def test_rito_de_entrada_iniciado_pausado_no_portao_e_decidido_pela_api(montar_api):
    api = montar_api()
    r = api.post("/ritos/entrada", json=_assuncao())
    assert r.status_code == 202, r.text
    s = r.json()
    rito_id = s["id"]
    assert r.headers["location"] == f"/ritos/{rito_id}"
    assert s["estado"] == "aguardando" and s["aguardando"] == "decisao"
    assert s["criado_por"] == OPERADORA and s["projeto"] == SLUG
    assert "Planilha do financeiro" in s["resposta"]
    assert [e["fase"] for e in s["eventos"]].count("aceita") == 4

    # Pausado: a pergunta está de pé até alguém decidir.
    assert api.get(f"/ritos/{rito_id}").json()["estado"] == "aguardando"

    # Decide: o patrocinador decidiu, a operadora registrou. O cliente não escolhe quem registrou.
    decisao = json.dumps({**ex.DECISAO_GA, "registrado_por": "Alguém Inventado"}).encode()
    json_ = {"content-type": "application/json"}
    r = api.post(f"/ritos/{rito_id}/respostas", content=decisao, headers=json_)
    assert r.status_code == 202, r.text
    s = r.json()
    assert s["estado"] == "concluido" and s["ata"]
    ata = _conteudo(api, SLUG, s["ata"])
    assert "Jorge Prado" in ata and f"| Registrada por | {OPERADORA} |" in ata
    assert "Alguém Inventado" not in ata
    assert f"— registrada por {OPERADORA}." in s["resposta"]

    # Projeto e catálogo pela API.
    p = api.get(f"/projetos/{SLUG}").json()
    assert {a["id"] for a in p["artefatos"]} >= {"INI-001", s["ata"].split()[0]}
    assert p["pendencias"][0]["tipo"] == "fonte declarada não localizada"

    # Auditoria: as duas operações, com quem, o rito e o SHA-256 do corpo enviado.
    itens = api.get("/auditoria", api.auditor, params={"rito_id": rito_id}).json()
    assert [(i["metodo"], i["caminho"], i["status"]) for i in itens] == [
        ("POST", "/ritos/entrada", 202),
        ("POST", f"/ritos/{rito_id}/respostas", 202),
    ]
    assert all(i["nome"] == OPERADORA and i["origem"] == "token" for i in itens)
    assert itens[1]["corpo_sha256"] == hashlib.sha256(decisao).hexdigest()
    assert api.get("/ritos", params={"projeto": SLUG}).json()[0]["id"] == rito_id


def test_corpo_da_auditoria_e_o_hash_exato_do_que_chegou(montar_api):
    api = montar_api()
    corpo = json.dumps({"projeto": "x"}).encode()
    r = api.post("/ritos/entrada", content=corpo, headers={"content-type": "application/json"})
    assert r.status_code == 422
    [item] = api.get("/auditoria", api.auditor).json()
    assert item["corpo_sha256"] == hashlib.sha256(corpo).hexdigest()
    assert item["rito_id"] is None and item["status"] == 422


def test_entrada_recusada_volta_422_com_os_problemas_e_nada_e_criado(montar_api):
    api = montar_api()
    r = api.post("/ritos/entrada", json={**_assuncao(), "fontes": []})
    assert r.status_code == 422
    assert r.json()["detail"] == "entrada recusada"
    assert any("não é uma fonte" in p for p in r.json()["problemas"])
    assert api.get("/ritos").json() == []
    assert api.get(f"/projetos/{SLUG}").status_code == 404


def test_responder_ou_repetir_fora_de_hora_e_conflito(montar_api):
    api = montar_api()
    rito_id = api.post("/ritos/entrada", json=_assuncao()).json()["id"]
    r = api.post(f"/ritos/{rito_id}/repetir")
    assert r.status_code == 409 and "não está parado por falha" in r.json()["detail"]
    api.post(f"/ritos/{rito_id}/respostas", json=ex.DECISAO_GA)
    r = api.post(f"/ritos/{rito_id}/respostas", json=ex.DECISAO_GA)
    assert r.status_code == 409 and "não está aguardando" in r.json()["detail"]
    assert api.get("/ritos/nao-existe").status_code == 404
    assert api.post("/ritos/nao-existe/respostas", json={}).status_code == 404


def test_enquanto_executa_o_rito_nao_aceita_resposta(montar_api):
    adiado = Adiado()
    api = montar_api(executor=adiado)
    r = api.post("/ritos/entrada", json=_assuncao())
    assert r.status_code == 202 and r.json()["estado"] == "executando"
    rito_id = r.json()["id"]
    r = api.post(f"/ritos/{rito_id}/respostas", json=ex.DECISAO_GA)
    assert r.status_code == 409 and "executando" in r.json()["detail"]
    adiado.rodar()
    assert api.get(f"/ritos/{rito_id}").json()["estado"] == "aguardando"


def test_decisao_invalida_volta_para_a_pergunta(montar_api):
    api = montar_api()
    rito_id = api.post("/ritos/entrada", json=_assuncao()).json()["id"]
    s = api.post(f"/ritos/{rito_id}/respostas", json={**ex.DECISAO_GA, "data_marco": None}).json()
    assert s["estado"] == "aguardando" and "data do marco" in " ".join(s["pergunta"]["problemas"])


class FalhaNaPrimeira:
    def __init__(self, motor: MotorGravado, no: str) -> None:
        self._motor, self._no, self.modelo, self.falhou = motor, no, motor.modelo, False

    def chamar(self, no, contexto, pedido, esquema):
        if no == self._no and not self.falhou:
            self.falhou = True
            raise FalhaIA(no, ["trecho citado não está na fonte"])
        return self._motor.chamar(no, contexto, pedido, esquema)


def test_falha_da_ia_para_o_rito_e_repetir_roda_so_o_passo(montar_api):
    motor = FalhaNaPrimeira(MotorGravado(ex.GRAVACOES_ASSUNCAO), "mapear_riscos")
    api = montar_api(motor=motor)
    s = api.post("/ritos/entrada", json=_assuncao()).json()
    assert s["estado"] == "parado_por_falha" and s["pendente_em"] == ["mapear_riscos"]
    assert s["erro"].startswith("FalhaIA") and s["eventos"][-1]["fase"] == "erro"
    s = api.post(f"/ritos/{s['id']}/repetir").json()
    assert s["estado"] == "aguardando" and s["erro"] is None


def test_sem_chave_da_ia_o_rito_para_e_diz_por_que(montar_api, monkeypatch):
    from prumo_motor.api.config import MotorPreguicoso

    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    api = montar_api(motor=MotorPreguicoso())
    s = api.post("/ritos/entrada", json=_assuncao()).json()
    assert s["estado"] == "parado_por_falha" and "ANTHROPIC_API_KEY" in s["erro"]


# --- arquivos -----------------------------------------------------------------------------------


def _pdf_digitalizado() -> bytes:
    w = PdfWriter()
    w.add_blank_page(612, 792)
    saida = io.BytesIO()
    w.write(saida)
    return saida.getvalue()


def test_fonte_por_arquivo_legivel_entra_e_ilegivel_segura_o_portao(montar_api):
    api = montar_api()
    corpo = _assuncao()
    rel = next(f for f in corpo["fontes"] if f["nome"] == "Relatório de situação de outubro")
    texto = api.post(
        "/fontes", files={"arquivo": ("c:\\docs\\relatorio.txt", rel["conteudo"].encode())}
    )
    assert texto.status_code == 201, texto.text
    assert texto.json()["legivel"] and texto.json()["nome_arquivo"] == "relatorio.txt"
    scan = api.post("/fontes", files={"arquivo": ("kickoff.pdf", _pdf_digitalizado())}).json()
    assert not scan["legivel"] and "sem camada de texto" in scan["motivo"]
    assert api.get(f"/fontes/{scan['id']}").json()["conteudo"] is None

    sem_texto = {k: v for k, v in rel.items() if k != "conteudo"}
    corpo["fontes"] = [f for f in corpo["fontes"] if f is not rel] + [
        {**sem_texto, "arquivo_id": texto.json()["id"]},
        {
            "arquivo_id": scan["id"],
            "nome": "Ata de kickoff (digitalizada)",
            "precedencia": "Ata assinada",
            "origem": "Jorge Prado",
        },
    ]
    r = api.post("/ritos/entrada", json=corpo)
    assert r.status_code == 422
    assert "diga o que ele sustenta" in r.json()["problemas"][0]

    corpo["fontes"][-1]["sustenta"] = "escopo remanescente acordado no kickoff"
    s = api.post("/ritos/entrada", json=corpo).json()
    assert s["estado"] == "aguardando"
    mapa = _conteudo(api, SLUG, s["publicados"]["mapa"])
    assert "**Encontrado, ilegível** — PDF sem camada de texto" in mapa
    assert "| → pendência #2 |" in mapa  # a planilha declarada é a #1
    assert "Ata de kickoff (digitalizada) — encontrado e ilegível" in s["resposta"]

    auditoria = api.get("/auditoria", api.auditor).json()
    envio = next(i for i in auditoria if i["caminho"] == "/fontes")
    assert envio["detalhe"]["arquivo_id"] == texto.json()["id"] and envio["detalhe"]["legivel"]


def test_arquivo_desconhecido_e_problema_da_entrada(montar_api):
    api = montar_api()
    corpo = _assuncao()
    corpo["fontes"].append({"arquivo_id": "nao-existe", "precedencia": "E-mail", "origem": "x"})
    r = api.post("/ritos/entrada", json=corpo)
    assert r.status_code == 422 and "não foi enviado" in r.json()["problemas"][0]


def test_arquivo_grande_demais_e_413(montar_api, monkeypatch):
    from prumo_motor import arquivos

    monkeypatch.setattr(arquivos, "LIMITE_BYTES", 10)
    api = montar_api()
    r = api.post("/fontes", files={"arquivo": ("grande.txt", b"x" * 64)})
    assert r.status_code == 413


# --- Pedido fora da base --------------------------------------------------------------------


def test_pedido_fora_da_base_pela_api(montar_api):
    api = montar_api(gravacoes=tela.GRAVACOES)
    refs = tela.montar_projeto(api.c.bib)
    corpo = {
        "projeto": tela.SLUG,
        "pedido": tela.PEDIDO,
        "solicitante": tela.SOLICITANTE,
        "contexto": tela.contexto(refs).model_dump(mode="json"),
        "estimativa": tela.ESTIMATIVA.model_dump(mode="json"),
    }
    s = api.post("/ritos/pedido", json=corpo).json()
    assert s["estado"] == "aguardando" and s["aguardando"] == "decisao"
    decisao = {"escolha": "D", "quem": tela.PATROCINADOR, "papel": "patrocinador"}
    s = api.post(f"/ritos/{s['id']}/respostas", json=decisao).json()
    assert s["estado"] == "concluido"
    ata = _conteudo(api, tela.SLUG, s["ata"])
    assert f"Registrada por: {OPERADORA}." in ata

    r = api.post("/ritos/pedido", json={**corpo, "projeto": "nao-existe"})
    assert r.status_code == 422


@pytest.mark.parametrize("caminho", ["/projetos/nao-existe", "/projetos/portal/artefatos/X-1"])
def test_projeto_ou_artefato_inexistente_e_404(montar_api, caminho):
    assert montar_api().get(caminho).status_code == 404
