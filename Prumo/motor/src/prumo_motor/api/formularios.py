"""O que a interface precisa para mostrar um rito sem guardar regra: o formulário da pergunta
aberta e a linha do tempo da conversa.

O formulário descreve campos (nome, rótulo, tipo, opções, ajuda); quem valida é o rito, que
devolve a pergunta com os problemas. A linha do tempo é montada do estado do rito: o pedido, as
respostas do escritório e o que as pessoas responderam — nada guardado à parte.
"""

from __future__ import annotations

from datetime import date
from typing import Any

from prumo_motor.dominio.numero import reais
from prumo_motor.grafos.entrada_texto import ESCOLHAS

Campo = dict[str, Any]


def _campo(
    nome: str,
    rotulo: str,
    tipo: str = "texto",
    obrigatorio: bool = False,
    ajuda: str | None = None,
    opcoes: list[dict[str, str]] | None = None,
) -> Campo:
    return {
        "nome": nome,
        "rotulo": rotulo,
        "tipo": tipo,
        "obrigatorio": obrigatorio,
        "ajuda": ajuda,
        "opcoes": opcoes,
    }


def _opcoes(valores: list[str], rotulos: dict[str, str], recomendada: str | None) -> list[dict]:
    return [
        {
            "valor": v,
            "rotulo": rotulos.get(v, v) + (" — recomendada" if v == recomendada else ""),
        }
        for v in valores
    ]


def _decisor() -> list[Campo]:
    return [
        _campo("quem", "Quem decide", obrigatorio=True, ajuda="nome de quem tem a alçada"),
        _campo("papel", "Papel", obrigatorio=True, ajuda="patrocinador, presidente do CCB…"),
    ]


def _ata_ccb() -> Campo:
    return _campo(
        "ata_ccb",
        "Ata da reunião do CCB",
        ajuda="obrigatória quando o quórum do CCB do projeto é 2 ou mais, ou quando quem pediu "
        "a mudança decide — ex.: GOV-004 v1",
    )


def _fecho() -> list[Campo]:
    return [
        _campo(
            "risco_aceito",
            "Risco aceito",
            "texto_longo",
            ajuda="obrigatório se a escolha contrariar a recomendação (Art. 2): o risco e a "
            "reserva que quem decide aceita",
        ),
        _campo("observacao", "Observação", "texto_longo"),
    ]


def formulario(tipo_rito: str, pergunta: dict[str, Any], estado: dict[str, Any]) -> list[Campo]:
    """Campos da resposta à pergunta aberta. `registrado_por` não entra: é quem está logado."""
    tipo = pergunta.get("tipo")
    if tipo_rito == "entrada" and tipo == "rito":
        hipotese = pergunta.get("hipotese")
        return [
            _campo(
                "escolha",
                "Rito",
                "escolha",
                ajuda="ou traga a fonte que faltava — ela reabre a evidência",
                opcoes=_opcoes(
                    ["abertura", "assuncao"],
                    {
                        "abertura": "Abertura — começa agora, nada em execução",
                        "assuncao": "Assunção — já está em operação",
                    },
                    {"Abertura": "abertura", "Assunção": "assuncao"}.get(hipotese or ""),
                ),
            ),
            _campo("quem", "Quem responde", obrigatorio=True, ajuda="nome de quem sabe"),
            _campo("justificativa", "Justificativa", "texto_longo"),
            _campo("fontes", "Fonte nova", "fontes", ajuda="arquivo legível enviado agora"),
        ]
    if tipo_rito == "entrada" and tipo == "decisao":
        rotulos = ESCOLHAS.get(estado.get("rito") or "", {})
        campos = [
            _campo(
                "escolha",
                "Decisão",
                "escolha",
                obrigatorio=True,
                opcoes=_opcoes(pergunta.get("opcoes") or [], rotulos, pergunta.get("recomendada")),
            ),
            *_decisor(),
        ]
        if estado.get("rito") == "assuncao":
            campos.append(
                _campo(
                    "data_marco",
                    "Data do marco de assunção",
                    "data",
                    ajuda="quem assume fixa a data (hoje ou depois); não vale com 'segurar'",
                )
            )
        return campos + _fecho()
    if tipo_rito in ("controle", "encerramento") and tipo == "decisao":
        alternativas = (estado.get("alternativas") or {}).get("alternativas") or []
        rotulos = {
            a["letra"]: f"{a['letra']} — {a['titulo']}"
            + ("" if a.get("alinhada") else " (contrária à recomendação)")
            for a in alternativas
        }
        return [
            _campo(
                "escolha",
                "Saída do G3" if tipo_rito == "controle" else "Saída do G4",
                "escolha",
                obrigatorio=True,
                opcoes=_opcoes(pergunta.get("opcoes") or [], rotulos, pergunta.get("recomendada")),
            ),
            *_decisor(),
            *([_ata_ccb()] if tipo_rito == "controle" else []),
            _campo(
                "prazo",
                "Prazo do plano",
                "data",
                ajuda="obrigatório com ressalvas, corte, replanejamento ou aporte: plano datado",
            ),
            _campo("dono", "Quem conduz o plano", ajuda="sem nome, o GP"),
            *_fecho(),
        ]
    if tipo_rito == "pedido" and tipo == "estimativa":
        return [
            _campo("valor", "Valor (R$)", "numero", obrigatorio=True),
            _campo(
                "base",
                "Base da estimativa",
                obrigatorio=True,
                ajuda="análoga, paramétrica, três pontos, bottom-up",
            ),
            _campo("quem", "Quem estimou", obrigatorio=True, ajuda="a equipe que executa"),
        ]
    if tipo_rito == "pedido" and tipo == "decisao":
        alternativas = (estado.get("alternativas") or {}).get("alternativas") or []
        rotulos = {a["letra"]: f"{a['letra']} — {a['titulo']}" for a in alternativas}
        return [
            _campo(
                "escolha",
                "Alternativa",
                "escolha",
                obrigatorio=True,
                opcoes=_opcoes(pergunta.get("opcoes") or [], rotulos, pergunta.get("recomendada")),
            ),
            *_decisor(),
            _ata_ccb(),
            *_fecho(),
        ]
    return []


# --- linha do tempo -----------------------------------------------------------------------------


def _data_br(iso: str) -> str:
    return date.fromisoformat(iso).strftime("%d/%m/%Y")


def _item(autor: str, nome: str, tipo: str, texto: str) -> dict[str, str]:
    return {"autor": autor, "nome": nome, "tipo": tipo, "texto": texto}


def _decisao(d: dict[str, Any], rotulos: dict[str, str]) -> str:
    linhas = [
        f"**Decisão:** {rotulos.get(d['escolha'], d['escolha'])} — {d['quem']} ({d['papel']})"
    ]
    if d.get("data_marco"):
        linhas.append(f"**Data do marco:** {d['data_marco']}")
    if d.get("risco_aceito"):
        linhas.append(f"**Risco aceito:** {d['risco_aceito']}")
    if d.get("observacao"):
        linhas.append(f"**Observação:** {d['observacao']}")
    if d.get("alcada"):
        linhas.append(f"**Alçada:** {d['alcada']}")
    if d.get("registrado_por"):
        linhas.append(f"Registrada por {d['registrado_por']}.")
    return "\n\n".join(linhas)


def linha_do_tempo(
    tipo_rito: str, estado: dict[str, Any], pergunta: dict[str, Any] | None
) -> list[dict[str, str]]:
    itens: list[dict[str, str]] = []
    escritorio = "Escritório"
    if tipo_rito == "entrada":
        ent = estado.get("entrada") or {}
        if ent.get("pedido"):
            itens.append(_item("pessoa", ent.get("solicitante", ""), "pedido", ent["pedido"]))
        c = estado.get("confirmacao")
        if c:
            texto = f"**Rito:** {c.get('escolha') or 'pela fonte nova'}"
            if c.get("justificativa"):
                texto += f"\n\n{c['justificativa']}"
            if c.get("fontes"):
                texto += "\n\nFonte nova: " + ", ".join(f["nome"] for f in c["fontes"])
            itens.append(_item("pessoa", c["quem"], "confirmacao", texto))
        rotulos = ESCOLHAS.get(estado.get("rito") or "", {})
    elif tipo_rito in ("controle", "encerramento"):
        ent = estado.get("entrada") or {}
        if tipo_rito == "encerramento" and ent.get("data"):
            itens.append(
                _item(
                    "pessoa",
                    estado.get("aberto_por", ""),
                    "pedido",
                    f"Encerramento {'da fase' if ent.get('alcance') == 'fase' else 'do projeto'} "
                    f"em {_data_br(ent['data'])} — G4 de {estado.get('projeto_nome', '')}.",
                )
            )
        if ent.get("data_corte"):
            itens.append(
                _item(
                    "pessoa",
                    estado.get("aberto_por", ""),
                    "pedido",
                    f"Ciclo de controle do período {_data_br(ent['data_corte'])} — G3 de "
                    f"{estado.get('projeto_nome', '')}.",
                )
            )
        alternativas = (estado.get("alternativas") or {}).get("alternativas") or []
        rotulos = {a["letra"]: f"{a['letra']} — {a['titulo']}" for a in alternativas}
    else:
        if estado.get("pedido_texto"):
            itens.append(
                _item("pessoa", estado.get("solicitante", ""), "pedido", estado["pedido_texto"])
            )
        est = estado.get("estimativa")
        if est:
            texto = f"**Estimativa:** {reais(est['valor'])} — base: {est['base']}"
            itens.append(_item("pessoa", est["quem"], "estimativa", texto))
        alternativas = (estado.get("alternativas") or {}).get("alternativas") or []
        rotulos = {a["letra"]: f"{a['letra']} — {a['titulo']}" for a in alternativas}
    if estado.get("resposta"):
        itens.append(_item("escritorio", escritorio, "resposta", estado["resposta"]))
    if pergunta and pergunta.get("resposta") and pergunta["resposta"] != estado.get("resposta"):
        itens.append(_item("escritorio", escritorio, "resposta", pergunta["resposta"]))
    d = estado.get("decisao")
    if d:
        itens.append(_item("pessoa", d["quem"], "decisao", _decisao(d, rotulos)))
    if estado.get("resposta_final"):
        itens.append(_item("escritorio", escritorio, "resposta", estado["resposta_final"]))
    return itens
