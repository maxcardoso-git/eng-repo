"""O assistente: responde sobre os projetos com dados, gráficos e links — e nada além deles.

Pergunta em linguagem natural; o modelo consulta ferramentas **só de leitura**, que trazem do
registro e da biblioteca o que o painel, os riscos, os avisos e a busca já calculam, com os números
formatados em pt-BR e o link de onde vieram. O modelo não é fonte de número (Art. 6):

- os gráficos são montados aqui, com os dados registrados — o modelo só escolhe qual mostrar;
- no fim, todo valor da resposta que exige fonte (R$, %, milhar) é conferido contra o que as
  ferramentas trouxeram (e o que a pessoa escreveu); o que não confere vai para a tela marcado
  `[A VALIDAR]`;
- a resposta lista as fontes consultadas, com link.

A resposta sai em streaming (SSE): `texto` aos pedaços, `consulta` quando uma ferramenta roda,
`grafico` com a especificação do gráfico, `fim` com as fontes e a conferência. Nada fica gravado
além da auditoria do pedido (quem, quando, hash do corpo).
"""

# Sem `from __future__ import annotations`, como em app.py: o FastAPI lê as anotações das rotas.
import json
import logging
import unicodedata
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import date
from typing import TYPE_CHECKING, Any, Literal

from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field, model_validator

from prumo_motor.api.avisos import avisos_e_conformidade
from prumo_motor.api.busca import Criterios, buscar
from prumo_motor.api.painel import projeto_json
from prumo_motor.biblioteca.modelo import RefVersao
from prumo_motor.dominio.limiares import Limiares
from prumo_motor.grafos.evidencia import valor_confere, valores_que_exigem_fonte
from prumo_motor.ia.adaptador import IAIndisponivel
from prumo_motor.ia.conversa import ModeloDeConversa, Turno
from prumo_motor.ia.provedor import ERROS_DA_API

if TYPE_CHECKING:
    from prumo_motor.api.app import Componentes

log = logging.getLogger(__name__)

MAX_VOLTAS = 8
MAX_DOCUMENTO = 12_000

# --- números em pt-BR, como a tela mostra --------------------------------------------------------


def _reais(v: float | None) -> str | None:
    if v is None:
        return None
    sinal = "−" if v < 0 else ""
    a = abs(v)
    if a >= 1e6:
        return f"{sinal}R$ {a / 1e6:.1f} mi".replace(".", ",")
    if a >= 1e3:
        return f"{sinal}R$ {round(a / 1e3)} mil"
    return f"{sinal}R$ {round(a)}"


def _reais_cheio(v: float | None) -> str | None:
    if v is None:
        return None
    return ("−" if v < 0 else "") + "R$ " + f"{abs(v):,.0f}".replace(",", ".")


def _indice(v: float | None) -> str | None:
    return None if v is None else f"{v:.2f}".replace(".", ",")


def _pct(v: float | None) -> str | None:
    return None if v is None else f"{v * 100:.0f}%"


def _data(iso: str | None) -> str | None:
    return None if not iso else date.fromisoformat(iso[:10]).strftime("%d/%m/%Y")


def _artefato(slug: str, ref: str | None) -> dict[str, str] | None:
    if not ref:
        return None
    try:
        r = RefVersao.ler(ref)
    except ValueError:
        return None
    return {"ref": str(r), "link": f"/projetos/{slug}/artefatos/{r.id}"}


def _dobrar(texto: str) -> str:
    sem = unicodedata.normalize("NFD", texto)
    return " ".join("".join(ch for ch in sem if not unicodedata.combining(ch)).casefold().split())


# --- o que cada ferramenta devolve ---------------------------------------------------------------


@dataclass
class Resultado:
    dados: dict[str, Any]
    fontes: list[tuple[str, str]] = field(default_factory=list)  # (rótulo, link)
    grafico: dict[str, Any] | None = None
    erro: bool = False

    def conteudo(self) -> str:
        return json.dumps(self.dados, ensure_ascii=False, separators=(",", ":"))


class ProjetoDesconhecido(LookupError):
    pass


def _slug(c: "Componentes", texto: str | None) -> str:
    """Aceita o slug ou o nome (sem acento, sem caixa, parte do nome)."""
    alvo = _dobrar(texto or "")
    projetos = c.bib.projetos()
    for p in projetos:
        if alvo in (p.slug, _dobrar(p.nome)):
            return p.slug
    parecidos = [p.slug for p in projetos if alvo and alvo in _dobrar(p.nome)]
    if len(parecidos) == 1:
        return parecidos[0]
    nomes = ", ".join(f"{p.slug} ({p.nome})" for p in projetos)
    raise ProjetoDesconhecido(f"projeto “{texto}” não encontrado — os projetos são: {nomes}")


def _ultima(pj: dict[str, Any]) -> dict[str, Any] | None:
    return pj["medicoes"][-1] if pj["medicoes"] else None


def _resumo_medicao(slug: str, m: dict[str, Any] | None) -> dict[str, Any] | None:
    if m is None:
        return None
    i = m["indicadores"]
    return {
        "data_corte": _data(m["data_corte"]),
        "fonte": _artefato(slug, m["fonte"]),
        "vp": _reais(m["vp"]),
        "va": _reais(m["va"]),
        "cr": _reais(m["cr"]),
        "ont": _reais_cheio(m["ont"]),
        "idc": _indice(i.get("idc")),
        "idp": _indice(i.get("idp")),
        "idp_t": _indice(i.get("idp_t")),
        "atraso_dias": None if i.get("vpr_t_dias") is None else round(-i["vpr_t_dias"]),
        "concluido": _pct(i.get("pct_va")),
        "planejado_ate_aqui": _pct(i.get("pct_vp")),
        "ent": _reais(i.get("ent")),
        "ent_formula": i.get("ent_formula"),
        "vnt": _reais(i.get("vnt")),
        "idpt": _indice(i.get("idpt")),
        "maturidade_do_idc": i.get("maturidade"),
    }


def portfolio(c: "Componentes") -> Resultado:
    lim = Limiares()
    itens: list[dict[str, Any]] = []
    fontes: list[tuple[str, str]] = [("Painel de indicadores", "/painel")]
    soma = {"vp": 0.0, "va": 0.0, "cr": 0.0, "vnt": 0.0}
    for p in c.bib.projetos():
        pj = projeto_json(c, p.slug, lim)
        m = _ultima(pj)
        if m:
            for k in ("vp", "va", "cr"):
                soma[k] += m[k]
            soma["vnt"] += m["indicadores"].get("vnt") or 0
        r = pj["riscos"]
        itens.append(
            {
                "projeto": p.slug,
                "nome": pj["nome"],
                "link": f"/painel?foco={p.slug}",
                "gerente": pj["gerente"],
                "farol": pj["farol"],
                "portao": pj["portao"]["gate"] if pj["portao"] else "sem portão",
                "decisao_pendente": pj["decisao_pendente"],
                "ultima_medicao": _resumo_medicao(p.slug, m),
                "pendencias": pj["pendencias"],
                "riscos_altos_sem_resposta": r["altos_sem_resposta"],
                "riscos_materializados": r["materializados"],
                "limiares": pj["declaracao_limiares"],
            }
        )
    totais = {
        "projetos": len(itens),
        "vnt_somada": _reais(soma["vnt"]),
        "idc_do_portfolio": _indice(soma["va"] / soma["cr"]) if soma["cr"] else None,
        "idp_do_portfolio": _indice(soma["va"] / soma["vp"]) if soma["vp"] else None,
        "como": "ΣVA/ΣCR e ΣVA/ΣVP das últimas medições (não a média dos índices)",
    }
    return Resultado(
        {"hoje": _data(c.bib.hoje().isoformat()), "totais": totais, "projetos": itens}, fontes
    )


def projeto(c: "Componentes", slug: str) -> Resultado:
    pj = projeto_json(c, slug, Limiares())
    m = _ultima(pj)
    anterior = pj["medicoes"][-2] if len(pj["medicoes"]) > 1 else None
    r = pj["riscos"]
    abertos = [x for x in r["itens"] if x["situacao"] == "aberto"]
    reserva = r["reserva"]
    base = pj["linha_de_base"]
    acervo = c.bib.acervo(slug)
    hoje = c.bib.hoje()
    pendencias = [
        {
            "descricao": x.descricao,
            "dono": x.dono,
            "prazo": x.prazo.strftime("%d/%m/%Y"),
            "vencida": x.prazo < hoje,
        }
        for x in acervo.pendencias
        if x.aberta
    ]
    dados = {
        "projeto": slug,
        "nome": pj["nome"],
        "links": {
            "painel": f"/painel?foco={slug}",
            "pagina_do_projeto": f"/projetos/{slug}",
        },
        "gerente": pj["gerente"],
        "farol": pj["farol"],
        "periodos_seguidos_com_idc_abaixo_do_bloqueio": pj["idc_abaixo_do_bloqueio"],
        "limiares": pj["declaracao_limiares"],
        "portao": pj["portao"],
        "decisao_pendente": pj["decisao_pendente"],
        "pedidos_fora_da_base": pj["pedidos_fora_da_base"],
        "ultima_medicao": _resumo_medicao(slug, m),
        "idc_na_medicao_anterior": _indice(anterior["indicadores"].get("idc"))
        if anterior
        else None,
        "idp_na_medicao_anterior": _indice(anterior["indicadores"].get("idp"))
        if anterior
        else None,
        "linha_de_base": None
        if base is None
        else {
            "versao": base["versao"],
            "ont": _reais_cheio(base["ont"]),
            "contingencia": _reais_cheio(base["contingencia"]),
            "desde": _data(base["vigente_desde"]),
            "fonte": _artefato(slug, base["fonte"]),
        },
        "marcos": [
            {
                "codigo": x["codigo"],
                "nome": x["nome"],
                "contratual": x["contratual"],
                "data_base": _data(x["data_base"]),
                "previsto": _data(x["previsto"]),
                "concluido_em": _data(x["concluido_em"]),
                "deslize_dias": x["deslize_dias"],
                "vencido": x["vencido"],
                "farol": x["farol"],
            }
            for x in pj["marcos"]
        ],
        "riscos": {
            "abertos": len(abertos),
            "altos_sem_resposta": r["altos_sem_resposta"],
            "sem_dono": r["sem_dono"],
            "materializados": r["materializados"],
            "maiores": [
                {
                    "codigo": x["codigo"],
                    "descricao": x["descricao"],
                    "p_x_i": f"{x['nota_p']}×{x['nota_i']}",
                }
                for x in sorted(abertos, key=lambda x: -x["score"])[:3]
            ],
        },
        "reserva": {
            "contingencia": _reais_cheio(reserva["contingencia"]),
            "consumida": _reais_cheio(reserva["consumida"]),
            "consumo": _pct(reserva["consumo"]),
            "avanco_do_va": _pct(reserva["avanco"]),
            "esgotada": reserva["esgotada"],
        },
        "entregas": {
            "aceitas": pj["entregas"]["aceitas"],
            "total": len(pj["entregas"]["itens"]),
            "verificadas_sem_aceite": pj["entregas"]["verificadas_sem_aceite"],
        },
        "papeis": [f"{x['nome_do_papel']}: {x['pessoa']} ({x['fonte']})" for x in pj["papeis"]],
        "quorum_ccb": pj["quorum_ccb"]["quorum"]
        if pj["quorum_ccb"]
        else "não formalizado (vale 1)",
        "pendencias_abertas": pendencias,
    }
    fontes = [(f"Painel — {pj['nome']}", f"/painel?foco={slug}")]
    if m and (a := _artefato(slug, m["fonte"])):
        fontes.append((a["ref"], a["link"]))
    return Resultado(dados, fontes)


def medicoes(c: "Componentes", slug: str) -> Resultado:
    pj = projeto_json(c, slug, Limiares())
    linhas = [_resumo_medicao(slug, m) for m in pj["medicoes"]]
    fontes = [(a["ref"], a["link"]) for m in pj["medicoes"] if (a := _artefato(slug, m["fonte"]))]
    return Resultado({"projeto": slug, "nome": pj["nome"], "medicoes": linhas}, fontes)


def riscos(c: "Componentes", slug: str) -> Resultado:
    pj = projeto_json(c, slug, Limiares())
    r = pj["riscos"]
    itens = [
        {
            "codigo": x["codigo"],
            "descricao": x["descricao"],
            "p": x["nota_p"],
            "i": x["nota_i"],
            "score": x["score"],
            "alto": x["alto"],
            "dono": x["dono"],
            "estrategia": x["estrategia"],
            "resposta_implementada": x["com_resposta"],
            "situacao": x["situacao"],
            "reavaliado_em": _data(x["data"]),
            "fonte": _artefato(slug, x["fonte"]),
        }
        for x in r["itens"]
    ]
    fontes = [(f"Riscos — {pj['nome']}", f"/painel?foco={slug}")]
    fontes += sorted({(a["ref"], a["link"]) for x in itens if (a := x["fonte"])})
    return Resultado(
        {
            "projeto": slug,
            "nome": pj["nome"],
            "regra_de_alto": "score P×I ≥ 12 ou impacto ≥ 4 (limiares do projeto)",
            "riscos": itens,
            "altos_sem_resposta": r["altos_sem_resposta"],
            "materializados": r["materializados"],
        },
        fontes,
    )


def avisos(c: "Componentes", slug: str | None) -> Resultado:
    lim = Limiares()
    slugs = [slug] if slug else [p.slug for p in c.bib.projetos()]
    todos: list[dict[str, str]] = []
    fora: list[dict[str, Any]] = []
    for s in slugs:
        a, conf = avisos_e_conformidade(c, s, lim)
        todos += a
        nao = {k: v["nota"] for k, v in conf["criterios"].items() if not v["ok"]}
        if nao:
            fora.append({"projeto": conf["nome"], "criterios_nao_atendidos": nao})
    ordem = {"vermelho": 0, "amarelo": 1}
    itens = [
        {
            "gravidade": x["gravidade"],
            "projeto": x["projeto_nome"],
            "titulo": x["titulo"],
            "detalhe": x["detalhe"],
            "link": x["link"],
        }
        for x in sorted(todos, key=lambda x: (ordem.get(x["gravidade"], 2), x["projeto_nome"]))
    ]
    return Resultado(
        {"avisos": itens, "conformidade_fora": fora}, [("Avisos e conformidade", "/avisos")]
    )


def busca(c: "Componentes", texto: str | None, pessoa: str | None) -> Resultado:
    r = buscar(c, Criterios(q=texto or "", pessoa=pessoa or ""), Limiares())
    achados = []
    fontes: list[tuple[str, str]] = []
    for a in r["achados"][:8]:
        trechos = []
        for t in a["trechos"]:
            link = f"/projetos/{a['slug']}/artefatos/{t['ref']}" if t.get("ref") else None
            trechos.append(
                {"onde": t["rotulo"], "trecho": "".join(p["t"] for p in t["partes"]), "link": link}
            )
            if link:
                fontes.append((t["rotulo"].split(" · ")[0], link))
        achados.append(
            {
                "projeto": a["slug"],
                "nome": a["nome"],
                "link": f"/projetos/{a['slug']}",
                "farol": a["farol"]["geral"],
                "trechos": trechos,
                "pessoas": a["pessoas"],
            }
        )
    return Resultado({"total_de_projetos": r["total"], "achados": achados}, fontes)


def documento(c: "Componentes", slug: str, ref: str) -> Resultado:
    acervo = c.bib.acervo(slug)
    texto = ref.strip()
    try:
        alvo = RefVersao.ler(texto)
        a = acervo.artefato(alvo.id)
        versao = acervo.versao(alvo)
    except ValueError:
        a = acervo.artefato(texto.upper())
        versao = a.ultima if a else None
    if a is None or versao is None:
        ids = ", ".join(f"{x.id} ({x.documento})" for x in acervo.vigentes())
        return Resultado({"erro": f"{texto} não está no catálogo — vigentes: {ids}"}, erro=True)
    conteudo = versao.conteudo
    cortado = len(conteudo) > MAX_DOCUMENTO
    link = f"/projetos/{slug}/artefatos/{a.id}"
    return Resultado(
        {
            "ref": f"{a.id} v{versao.numero}",
            "documento": versao.documento,
            "link": link,
            "estado": a.estado.value,
            "aprovado_por": a.aprovacoes.get(versao.numero),
            "incluido_em": versao.data_inclusao.strftime("%d/%m/%Y"),
            "motivador": f"{versao.motivador.categoria.value}: {versao.motivador.descricao}",
            "conteudo": conteudo[:MAX_DOCUMENTO],
            "aviso": f"documento com {len(conteudo)} caracteres; vieram os primeiros "
            f"{MAX_DOCUMENTO} — diga isso se a resposta depender do resto"
            if cortado
            else None,
        },
        [(f"{a.id} v{versao.numero}", link)],
    )


# --- gráficos: montados aqui, com o que está registrado ----------------------------------------


def _fontes_de(slug: str, registros: list[dict[str, Any]]) -> list[list[str]]:
    """[rótulo, link] de cada documento citado pelos registros, sem repetir, na ordem."""
    vistos: dict[str, str] = {}
    for x in registros:
        if a := _artefato(slug, x.get("fonte")):
            vistos.setdefault(a["link"], a["ref"])
    return [[ref, link] for link, ref in vistos.items()]


TIPOS_DE_GRAFICO = (
    "curva_s",
    "indices",
    "vnt_portfolio",
    "quadrante_portfolio",
    "marcos",
    "riscos",
    "reserva",
)
POR_PROJETO = {"curva_s", "indices", "marcos", "riscos", "reserva"}


def grafico(c: "Componentes", tipo: str, slug: str | None, numero: int) -> Resultado:
    lim = Limiares()
    gid = f"g{numero}"
    if tipo in ("vnt_portfolio", "quadrante_portfolio"):
        pontos = []
        for p in c.bib.projetos():
            pj = projeto_json(c, p.slug, lim)
            m = _ultima(pj)
            if not m:
                continue
            i = m["indicadores"]
            pontos.append(
                {
                    "projeto": p.slug,
                    "nome": pj["nome"],
                    "vnt": i.get("vnt"),
                    "idc": i.get("idc"),
                    "idp": i.get("idp"),
                    "farol": pj["farol"]["geral"],
                }
            )
        if not pontos:
            return Resultado({"erro": "nenhum projeto tem medição registrada"}, erro=True)
        if tipo == "vnt_portfolio":
            spec = {
                "titulo": "VNT por projeto",
                "subtitulo": "variação no término na última medição — negativo estoura o ONT",
                "dados": {"itens": [{k: x[k] for k in ("projeto", "nome", "vnt")} for x in pontos]},
            }
            resumo = {x["nome"]: _reais(x["vnt"]) for x in pontos}
        else:
            spec = {
                "titulo": "Custo × prazo do portfólio",
                "subtitulo": "IDC × IDP na última medição de cada projeto",
                "dados": {
                    "pontos": [x for x in pontos if x["idc"] is not None and x["idp"] is not None]
                },
            }
            resumo = {
                x["nome"]: f"IDC {_indice(x['idc'])}, IDP {_indice(x['idp'])}" for x in pontos
            }
        spec |= {"id": gid, "tipo": tipo, "projeto": None, "fontes": [["Painel", "/painel"]]}
        return Resultado(
            {"grafico": gid, "mostrado": spec["titulo"], "valores": resumo},
            [("Painel", "/painel")],
            spec,
        )

    pj = projeto_json(c, slug or "", lim)
    nome = pj["nome"]
    fontes_med = _fontes_de(pj["slug"], pj["medicoes"])
    if tipo in ("curva_s", "indices") and not pj["medicoes"]:
        return Resultado({"erro": f"{nome} não tem medição registrada"}, erro=True)
    if tipo == "curva_s":
        dados = {
            "pontos": [
                {"data": m["data_corte"], "vp": m["vp"], "va": m["va"], "cr": m["cr"]}
                for m in pj["medicoes"]
            ],
            "ont": pj["medicoes"][-1]["ont"],
        }
        spec = {
            "titulo": f"Curva S — {nome}",
            "subtitulo": "VP, VA e CR acumulados até cada data de corte",
        }
        u = dados["pontos"][-1]
        resumo = {
            "medicoes": len(dados["pontos"]),
            "de": _data(dados["pontos"][0]["data"]),
            "ate": _data(u["data"]),
            "na_ultima": {"vp": _reais(u["vp"]), "va": _reais(u["va"]), "cr": _reais(u["cr"])},
            "ont": _reais_cheio(dados["ont"]),
        }
    elif tipo == "indices":
        dados = {
            "pontos": [
                {
                    "data": m["data_corte"],
                    "idc": m["indicadores"].get("idc"),
                    "idp": m["indicadores"].get("idp"),
                }
                for m in pj["medicoes"]
            ],
            "limiares": pj["limiares"],
        }
        spec = {"titulo": f"IDC e IDP — {nome}", "subtitulo": pj["declaracao_limiares"]}
        resumo = {
            _data(x["data"]): f"IDC {_indice(x['idc'])}, IDP {_indice(x['idp'])}"
            for x in dados["pontos"]
        }
    elif tipo == "marcos":
        if not pj["marcos"]:
            return Resultado({"erro": f"{nome} não tem marcos registrados"}, erro=True)
        campos = (
            "codigo",
            "nome",
            "contratual",
            "data_base",
            "previsto",
            "concluido_em",
            "deslize_dias",
            "vencido",
            "farol",
        )
        dados = {
            "marcos": [{k: x[k] for k in campos} for x in pj["marcos"]],
            "hoje": c.bib.hoje().isoformat(),
        }
        spec = {
            "titulo": f"Marcos — {nome}",
            "subtitulo": "data-base (traço) contra onde cada marco está",
        }
        resumo = {
            x["codigo"]: f"{x['deslize_dias']} dia(s) de deslize, {x['farol']}"
            for x in pj["marcos"]
        }
        fontes_med = _fontes_de(pj["slug"], pj["marcos"])
    elif tipo == "riscos":
        abertos = [x for x in pj["riscos"]["itens"] if x["situacao"] == "aberto"]
        if not abertos:
            return Resultado({"erro": f"{nome} não tem riscos abertos registrados"}, erro=True)
        dados = {
            "matriz": pj["riscos"]["matriz"],
            "itens": [
                {"codigo": x["codigo"], "p": x["nota_p"], "i": x["nota_i"], "alto": x["alto"]}
                for x in abertos
            ],
        }
        spec = {
            "titulo": f"Matriz P×I — {nome}",
            "subtitulo": "riscos abertos; zona alta: score ≥ 12 ou impacto ≥ 4",
        }
        resumo = {x["codigo"]: f"{x['nota_p']}×{x['nota_i']}" for x in abertos}
        fontes_med = [[f"Riscos — {nome}", f"/painel?foco={pj['slug']}"]]
    elif tipo == "reserva":
        serie = [x for x in pj["reserva_serie"] if x["consumo"] is not None]
        if not serie:
            return Resultado(
                {"erro": f"{nome} não tem contingência registrada na linha de base"}, erro=True
            )
        dados = {
            "pontos": [
                {"data": x["data_corte"], "consumo": x["consumo"], "avanco": x["avanco"]}
                for x in serie
            ]
        }
        spec = {
            "titulo": f"Reserva × avanço — {nome}",
            "subtitulo": "contingência consumida contra o avanço do VA (% do ONT)",
        }
        resumo = {
            _data(x["data_corte"]): f"consumo {_pct(x['consumo'])}, avanço {_pct(x['avanco'])}"
            for x in serie
        }
    else:
        return Resultado({"erro": f"tipo de gráfico desconhecido: {tipo}"}, erro=True)
    spec |= {"id": gid, "tipo": tipo, "projeto": pj["slug"], "dados": dados, "fontes": fontes_med}
    return Resultado(
        {"grafico": gid, "mostrado": spec["titulo"], "valores": resumo},
        [tuple(x) for x in fontes_med],
        spec,
    )


# --- as ferramentas, como o modelo as vê ---------------------------------------------------------

_PROJETO = {"type": "string", "description": "slug ou nome do projeto (ex.: migracao-erp)"}
FERRAMENTAS: list[dict[str, Any]] = [
    {
        "name": "portfolio",
        "description": "Todos os projetos: farol (custo, prazo, governança), última medição "
        "(IDC, IDP, VNT, ENT, % concluído) com a fonte, portão, decisão pendente, pendências, "
        "riscos altos sem resposta; e os totais do portfólio. Comece por aqui no que é geral.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "projeto",
        "description": "Um projeto em detalhe: última medição e a anterior, linha de base, marcos, "
        "riscos, reserva, entregas, papéis e alçada, pendências abertas, limiares, links.",
        "input_schema": {
            "type": "object",
            "properties": {"projeto": _PROJETO},
            "required": ["projeto"],
        },
    },
    {
        "name": "medicoes",
        "description": "A série de medições de um projeto (VP, VA, CR, IDC, IDP, ENT, VNT por data "
        "de corte), cada uma com o status de onde veio. Para evolução e tendência.",
        "input_schema": {
            "type": "object",
            "properties": {"projeto": _PROJETO},
            "required": ["projeto"],
        },
    },
    {
        "name": "riscos",
        "description": "O registro de riscos de um projeto: cada risco com P, I, score, dono, "
        "estratégia, se a resposta está implementada, situação e fonte.",
        "input_schema": {
            "type": "object",
            "properties": {"projeto": _PROJETO},
            "required": ["projeto"],
        },
    },
    {
        "name": "avisos",
        "description": "O que pede ação agora (status atrasado, gatilho do G3, marco vencido, "
        "riscos altos sem resposta, reserva à frente do avanço, pendência vencida) e quem está "
        "fora da conformidade com o método. Sem projeto: o portfólio todo.",
        "input_schema": {"type": "object", "properties": {"projeto": _PROJETO}},
    },
    {
        "name": "buscar",
        "description": "Busca nos documentos, pendências, pedidos e pessoas dos projetos: o texto "
        "(todos os termos precisam aparecer) e/ou o nome de uma pessoa. Devolve trechos com link.",
        "input_schema": {
            "type": "object",
            "properties": {
                "texto": {"type": "string", "description": "termos ou frase entre aspas"},
                "pessoa": {"type": "string", "description": "nome ou parte do nome"},
            },
        },
    },
    {
        "name": "documento",
        "description": "O conteúdo de um documento do catálogo de um projeto (ata, status, plano, "
        "registro de riscos…), pelo ID (CTL-003, ou CTL-003 v1).",
        "input_schema": {
            "type": "object",
            "properties": {
                "projeto": _PROJETO,
                "ref": {"type": "string", "description": "ex.: GOV-002 v1"},
            },
            "required": ["projeto", "ref"],
        },
    },
    {
        "name": "grafico",
        "description": "Mostra um gráfico na resposta, montado com os dados registrados (você não "
        "passa números). curva_s: VP/VA/CR no tempo; indices: IDC e IDP no tempo com os limiares; "
        "marcos: deslize de cada marco; riscos: matriz P×I; reserva: contingência × avanço — estes "
        "pedem o projeto. vnt_portfolio: VNT de cada projeto; quadrante_portfolio: IDC × IDP do "
        "portfólio. Devolve os valores do gráfico para você comentar.",
        "input_schema": {
            "type": "object",
            "properties": {
                "tipo": {"type": "string", "enum": list(TIPOS_DE_GRAFICO)},
                "projeto": _PROJETO,
            },
            "required": ["tipo"],
        },
    },
]

ROTULO = {
    "portfolio": "Lendo o painel do portfólio",
    "projeto": "Abrindo o projeto",
    "medicoes": "Lendo as medições",
    "riscos": "Lendo o registro de riscos",
    "avisos": "Conferindo os avisos",
    "buscar": "Buscando nos documentos",
    "documento": "Lendo o documento",
    "grafico": "Montando o gráfico",
}

SISTEMA = """\
Você é o assistente do Prumo, o escritório de projetos. Responde perguntas sobre os projetos do \
escritório — portfólio, indicadores de valor agregado, prazos e marcos, riscos e reserva, \
entregas, pendências, papéis e documentos — usando só o que as ferramentas trazem do registro e da \
biblioteca.

Regras do escritório (a Constituição):
- Número só com fonte (Art. 6): todo número da resposta vem de uma ferramenta, escrito como ela \
trouxe (já em pt-BR). Não faça contas novas nem estime. Se a pergunta pede um número que as \
ferramentas não trazem, diga que ele não está registrado e o que faltaria registrar (Art. 9).
- Cite de onde veio, com os links Markdown que as ferramentas dão — por exemplo \
[CTL-003 v1](/projetos/migracao-erp/artefatos/CTL-003) ou \
[Migração do ERP](/painel?foco=migracao-erp). Use só links que vieram das ferramentas.
- Você informa e recomenda; quem decide é quem tem a alçada (Art. 2). Nunca escreva como se a \
decisão estivesse tomada.
- Causa operacional, nunca pessoa (Art. 10).
- Quando o farol depende dos limiares, diga se são calibrados ou defaults.

Como responder:
- Consulte antes de escrever: chame as ferramentas primeiro (várias na mesma volta, quando puder) \
e só então escreva — nada de "vou consultar".
- Comece pela resposta, em uma ou duas frases. Depois, só os detalhes que importam. Quem \
pergunta é gerente ou patrocinador, com pouco tempo.
- Use `grafico` quando ele mostrar melhor que o texto: evolução no tempo, comparação entre \
projetos, matriz de riscos, marcos. Comente o que o gráfico mostra; não repita todos os valores.
- Tabela Markdown curta para comparar três ou mais itens, com as colunas de número alinhadas à \
direita (`---:`). Negrito com moderação.
- Português do Brasil, termos do PMI em pt-BR: VP, VA, CR, IDC, IDP, ENT, VNT, IDPT, ONT.
- Pergunta fora dos projetos do escritório: diga em uma frase o que você pode responder.
"""


# --- a conversa --------------------------------------------------------------------------------


class MensagemConversa(BaseModel):
    model_config = ConfigDict(extra="forbid")

    papel: Literal["usuario", "assistente"]
    texto: str = Field(min_length=1, max_length=8000)


class Pergunta(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mensagens: list[MensagemConversa] = Field(min_length=1, max_length=40)
    projeto: str | None = Field(default=None, description="o projeto da tela, quando houver")

    @model_validator(mode="after")
    def _ultima_e_pergunta(self) -> "Pergunta":
        if self.mensagens[-1].papel != "usuario":
            raise ValueError("a última mensagem é a pergunta de quem usa")
        return self


def executar(
    c: "Componentes", nome: str, entrada: dict[str, Any], numero_grafico: int
) -> Resultado:
    try:
        if nome == "portfolio":
            return portfolio(c)
        if nome == "avisos":
            return avisos(c, _slug(c, entrada["projeto"]) if entrada.get("projeto") else None)
        if nome == "buscar":
            if not (entrada.get("texto") or entrada.get("pessoa")):
                return Resultado({"erro": "diga o texto ou a pessoa"}, erro=True)
            return busca(c, entrada.get("texto"), entrada.get("pessoa"))
        if nome == "grafico":
            tipo = str(entrada.get("tipo") or "")
            if tipo in POR_PROJETO and not entrada.get("projeto"):
                return Resultado({"erro": f"o gráfico {tipo} pede o projeto"}, erro=True)
            slug = _slug(c, entrada["projeto"]) if entrada.get("projeto") else None
            return grafico(c, tipo, slug, numero_grafico)
        slug = _slug(c, entrada.get("projeto"))
        if nome == "projeto":
            return projeto(c, slug)
        if nome == "medicoes":
            return medicoes(c, slug)
        if nome == "riscos":
            return riscos(c, slug)
        if nome == "documento":
            return documento(c, slug, str(entrada.get("ref") or ""))
        return Resultado({"erro": f"ferramenta desconhecida: {nome}"}, erro=True)
    except ProjetoDesconhecido as e:
        return Resultado({"erro": str(e)}, erro=True)


def _contexto(c: "Componentes", quem: str, slug: str | None) -> str:
    projetos = "; ".join(f"{p.slug} ({p.nome})" for p in c.bib.projetos()) or "nenhum ainda"
    linhas = [
        f"Hoje: {c.bib.hoje():%d/%m/%Y}. Quem pergunta: {quem}.",
        f"Projetos do escritório: {projetos}.",
    ]
    if slug:
        linhas.append(f"A pessoa está na tela do projeto {slug} — “este projeto” é ele.")
    return "\n".join(linhas)


def conversar(
    c: "Componentes", modelo: ModeloDeConversa, pergunta: Pergunta, quem: str
) -> Iterator[dict[str, Any]]:
    """Os eventos da resposta, na ordem em que acontecem."""
    slug = None
    if pergunta.projeto:
        try:
            slug = _slug(c, pergunta.projeto)
        except ProjetoDesconhecido:
            slug = None
    sistema = [
        {"type": "text", "text": SISTEMA, "cache_control": {"type": "ephemeral"}},
        {"type": "text", "text": _contexto(c, quem, slug)},
    ]
    mensagens: list[dict[str, Any]] = [
        {"role": "user" if m.papel == "usuario" else "assistant", "content": m.texto}
        for m in pergunta.mensagens
    ]
    consultado: list[str] = [m.texto for m in pergunta.mensagens if m.papel == "usuario"]
    fontes: dict[str, str] = {}
    escrito: list[str] = []
    uso = {"entrada": 0, "saida": 0, "cache_lido": 0}
    graficos = 0
    yield {"tipo": "inicio", "modelo": modelo.modelo}
    for _ in range(MAX_VOLTAS):
        gerador = modelo.turno(sistema, mensagens, FERRAMENTAS)
        while True:
            try:
                pedaco = next(gerador)
            except StopIteration as fim:
                turno: Turno = fim.value
                break
            escrito.append(pedaco)
            yield {"tipo": "texto", "texto": pedaco}
        for k in uso:
            uso[k] += turno.uso.get(k) or 0
        if turno.parada == "refusal":
            yield {"tipo": "erro", "mensagem": "o modelo não respondeu a esta pergunta"}
            return
        if turno.parada != "tool_use":
            break
        mensagens.append({"role": "assistant", "content": turno.blocos})
        resultados = []
        for chamada in turno.chamadas():
            nome, entrada = chamada["name"], chamada.get("input") or {}
            yield {"tipo": "consulta", "ferramenta": nome, "rotulo": ROTULO.get(nome, nome)}
            if nome == "grafico":
                graficos += 1
            r = executar(c, nome, entrada, graficos)
            if r.grafico:
                yield {"tipo": "grafico", "grafico": r.grafico}
            for rotulo, link in r.fontes:
                fontes.setdefault(link, rotulo)
            consultado.append(r.conteudo())
            resultados.append(
                {
                    "type": "tool_result",
                    "tool_use_id": chamada["id"],
                    "content": r.conteudo(),
                    **({"is_error": True} if r.erro else {}),
                }
            )
        mensagens.append({"role": "user", "content": resultados})
    else:
        yield {
            "tipo": "texto",
            "texto": "\n\n_A consulta parou no limite de etapas; refine a pergunta._",
        }
    resposta = "".join(escrito)
    recebido = "\n".join(consultado)
    sem_fonte = [
        lit for lit, v in valores_que_exigem_fonte(resposta) if not valor_confere(v, recebido)
    ]
    yield {
        "tipo": "fim",
        "fontes": [{"rotulo": r, "link": link} for link, r in fontes.items()],
        "sem_fonte": list(dict.fromkeys(sem_fonte)),
        "uso": uso,
    }


def _sse(eventos: Iterator[dict[str, Any]]) -> Iterator[str]:
    try:
        for e in eventos:
            yield f"data: {json.dumps(e, ensure_ascii=False)}\n\n"
    except IAIndisponivel:
        yield _erro("a IA não está configurada neste servidor — fale com quem administra o Prumo")
    except ERROS_DA_API as e:
        log.warning("assistente: a IA não respondeu (%s)", type(e).__name__)
        yield _erro("a IA não respondeu agora — tente de novo em instantes")
    except Exception:
        log.exception("assistente: falha ao responder")
        yield _erro("a resposta falhou no meio — tente de novo")


def _erro(mensagem: str) -> str:
    return f"data: {json.dumps({'tipo': 'erro', 'mensagem': mensagem}, ensure_ascii=False)}\n\n"


def rotas_assistente(app: FastAPI, c: "Componentes", ler: Any) -> None:
    @app.post("/assistente")
    def perguntar(pergunta: Pergunta, quem: ler) -> StreamingResponse:
        return StreamingResponse(
            _sse(conversar(c, c.conversa, pergunta, quem.nome)),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
        )
