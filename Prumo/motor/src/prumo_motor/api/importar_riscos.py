"""Importar o registro de riscos de um documento do catálogo (`RIS`): a leitura vira rascunho.

O registro de riscos já é dado (reavaliações com fonte); o documento continua Markdown. Importar
evita digitar de novo cada risco — e não grava nada sozinho:

1. **Tabela** no formato do registro (`prumo-riscos/templates/registro-riscos.md`, ou parecido: ID,
   causa → evento → efeito, P, I, dono, estratégia, status): leitura direta, sem IA. O número sai
   da célula, e a linha da tabela é o trecho.
2. **Sem tabela reconhecível:** a IA localiza cada risco e cita o trecho literal; o motor confere
   que o trecho está no documento e que P e I estão no trecho (Art. 6), e converte ele mesmo.
3. **Conversão pelo método** (`mapeamento-de-riscos.md` §5): probabilidade em % vira nota pela
   faixa (§5.1); impacto em R$ vira nota pela fração de `T` = tolerância × ONT da linha de base
   (§5.2); I por custo, prazo e escopo vira o maior (matriz P×I). Cada conversão vai escrita.
4. **O que não se lê fica em branco**, com o problema (P ilegível, I em R$ sem linha de base, dono
   que não nomeia pessoa): quem revisa preenche ou deixa de fora — o motor não estima (Art. 9).
5. **Confirmar grava tudo ou nada**: cada posição passa pela validação de uma reavaliação.
"""

# Sem `from __future__ import annotations`, como em app.py: o FastAPI lê as anotações das rotas.
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date
from typing import TYPE_CHECKING, Annotated, Any

from fastapi import Body, FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from prumo_motor.api.calibracao import do_projeto as limiares_do_projeto
from prumo_motor.api.linha_de_base import vigente_em
from prumo_motor.api.registro import RiscoRegistrado
from prumo_motor.api.riscos import PosicaoRisco, registrar_posicao, validar_risco
from prumo_motor.api.riscos import vigentes as riscos_vigentes
from prumo_motor.biblioteca.modelo import RefVersao, Tema
from prumo_motor.dominio.numero import milhar
from prumo_motor.dominio.ritos import Agente
from prumo_motor.grafos.comum import trecho_ancorado
from prumo_motor.grafos.esquemas import _nome_de_pessoa
from prumo_motor.grafos.evidencia import valores_no_texto
from prumo_motor.grafos.rito import EntradaRecusada, problemas_pydantic
from prumo_motor.ia.adaptador import FalhaIA, IAIndisponivel, Tarefa
from prumo_motor.ia.contexto import contexto_do_agente
from prumo_motor.ia.provedor import ERROS_DA_API

if TYPE_CHECKING:
    from prumo_motor.api.app import Componentes

FAIXA_P = {1: "≤ 10%", 2: "10–30%", 3: "30–50%", 4: "50–80%", 5: "> 80%"}
FAIXA_I = {1: "< 10% de T", 2: "10–25% de T", 3: "25–50% de T", 4: "50–100% de T", 5: "> T"}
ESTRATEGIAS = {
    "evitar": "evitar",
    "mitigar": "mitigar",
    "mitigacao": "mitigar",
    "transferir": "transferir",
    "transferencia": "transferir",
    "aceitar": "aceitar",
    "aceite": "aceitar",
    "aceitacao": "aceitar",
    "explorar": "explorar",
    "melhorar": "melhorar",
    "compartilhar": "compartilhar",
}
SITUACOES = {
    "aberto": "aberto",
    "ativo": "aberto",
    "em aberto": "aberto",
    "monitorando": "aberto",
    "materializado": "materializado",
    "ocorrido": "materializado",
    "ocorreu": "materializado",
    "questao": "materializado",
    "encerrado": "encerrado",
    "fechado": "encerrado",
    "extinto": "encerrado",
}
_RE_CODIGO = re.compile(r"^\s*R\s*-?\s*(\d{1,3})\s*$", re.IGNORECASE)
_RE_PROVISORIO = re.compile(r"^\s*(R-[A-Za-z][\w-]*)\s*$")
_RE_NOTA_COM_CONVERSAO = re.compile(r"^\s*([1-5])\s*(?:→|->)")
_RE_SEPARADOR = re.compile(r"^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?$")


def _dobrar(texto: str) -> str:
    sem = unicodedata.normalize("NFD", texto.replace("*", ""))
    return " ".join("".join(ch for ch in sem if not unicodedata.combining(ch)).casefold().split())


# --- números pelo método (§5) ---------------------------------------------------------------


def nota_da_probabilidade(p: float) -> int:
    """§5.1: a faixa da nota. Limite de faixa fica na nota de baixo (10% é 1; 30%, 2…)."""
    return 1 if p <= 0.10 else 2 if p <= 0.30 else 3 if p <= 0.50 else 4 if p <= 0.80 else 5


def nota_do_impacto(fracao_de_t: float) -> int:
    """§5.2: fração de T. 100% de T ainda é 4; só o que estoura T sozinho é 5."""
    f = fracao_de_t
    return 1 if f < 0.10 else 2 if f < 0.25 else 3 if f < 0.50 else 4 if f <= 1.0 else 5


def _pct(p: float) -> str:
    return f"{p * 100:.0f}%" if abs(p * 100 - round(p * 100)) < 1e-9 else f"{p * 100:.1f}%"


def ler_probabilidade(celula: str) -> tuple[int | None, str | None, str | None]:
    """(nota, conversão, problema). Nota 1–5 passa direto; % ou decimal vira nota (§5.1)."""
    s = celula.strip()
    t = s.replace(" ", "")
    if not t:
        return None, None, "P: em branco no documento"
    if re.fullmatch(r"[1-5]", t):
        return int(t), None, None
    if m := _RE_NOTA_COM_CONVERSAO.match(s):  # "4 → 65% [tabela §5.1]": a nota já convertida
        return int(m[1]), None, None
    if m := re.fullmatch(r"(\d{1,3}(?:[.,]\d+)?)%", t):
        p = float(m[1].replace(",", ".")) / 100
    elif re.fullmatch(r"0?[.,]\d+|1(?:[.,]0+)?", t):
        p = float(t.replace(",", "."))
    else:
        return None, None, f"P: “{s}” não é nota de 1 a 5 nem probabilidade — preencha a nota"
    if not 0 <= p <= 1:
        return None, None, f"P: “{s}” fora de 0–100%"
    nota = nota_da_probabilidade(p)
    return nota, f"P {_pct(p)} → nota {nota} (faixa {FAIXA_P[nota]}, §5.1)", None


@dataclass(frozen=True)
class Tolerancia:
    valor: float
    origem: str


def tolerancia(c: "Componentes", slug: str, dia: date) -> Tolerancia | None:
    """T = tolerância de custo do projeto (calibrada no G1, ou default) × ONT da linha de base."""
    base = vigente_em(c.registro.linhas_de_base(slug), dia)
    if base is None:
        return None
    lim, cal = limiares_do_projeto(c, slug, dia)
    fracao = lim.tolerancia_custo.valor
    de_onde = "calibrada no G1" if cal and "tolerancia_custo" in cal["valores"] else "default"
    return Tolerancia(
        fracao * base.ont,
        f"{fracao:.0%} do ONT R$ {milhar(base.ont)} — tolerância {de_onde}, linha de base "
        f"v{base.versao} ({base.fonte})",
    )


def ler_impactos(
    celulas: dict[str, str], t: Tolerancia | None
) -> tuple[int | None, float | None, list[str], list[str]]:
    """(nota, impacto em R$, conversões, problemas) a partir das colunas de impacto lidas."""
    notas: dict[str, int] = {}
    reais: float | None = None
    problemas: list[str] = []
    for coluna, texto in celulas.items():
        s = texto.strip()
        if not s:
            continue
        if re.fullmatch(r"[1-5]", s.replace(" ", "")):
            notas[coluna] = int(s)
            continue
        if m := _RE_NOTA_COM_CONVERSAO.match(s):  # "3 → R$ 76.000 [...]": nota e valor
            notas[coluna] = int(m[1])
            depois = re.sub(r"\[[^\]]*\]", " ", s[m.end() :])
            if (valores := valores_no_texto(depois)) and valores[0] > 5:
                reais = valores[0]
            continue
        valores = valores_no_texto(s)
        if valores and valores[0] > 5:
            reais = valores[0]
        else:
            problemas.append(f"I: “{s}” não é nota de 1 a 5 nem valor em R$ — preencha a nota")
    conversoes: list[str] = []
    nota: int | None = None
    if notas:
        nota = max(notas.values())
        if len(notas) > 1:
            partes = ", ".join(f"{k.removeprefix('i_')} {v}" for k, v in notas.items())
            conversoes.append(f"I = o maior entre {partes} (matriz P×I)")
    elif reais is not None:
        if t is None:
            problemas.append(
                "I: em R$, e o projeto não tem linha de base (ONT) para dar o T — registre a "
                "linha de base ou preencha a nota"
            )
        else:
            nota = nota_do_impacto(reais / t.valor)
            conversoes.append(
                f"I R$ {milhar(reais)} = {_pct(reais / t.valor)} de T (R$ {milhar(t.valor)}) → "
                f"nota {nota} ({FAIXA_I[nota]}, §5.2)"
            )
    elif not problemas:
        problemas.append("I: em branco no documento")
    return nota, reais, conversoes, problemas


# --- o risco lido ---------------------------------------------------------------------------


@dataclass
class Lido:
    codigo: str
    trecho: str
    descricao: str | None = None
    nota_p: int | None = None
    nota_i: int | None = None
    impacto: float | None = None
    dono: str | None = None
    estrategia: str | None = None
    resposta: str | None = None
    situacao: str = "aberto"
    conversoes: list[str] = field(default_factory=list)
    problemas: list[str] = field(default_factory=list)


def codigo_canonico(texto: str) -> str | None:
    m = _RE_CODIGO.match(texto or "")
    return f"R-{int(m[1]):02d}" if m else None


def ler_risco(codigo: str, trecho: str, campos: dict[str, str], t: Tolerancia | None) -> Lido:
    """Um risco a partir das células (ou do que a IA localizou): converte e diz o que faltou."""
    r = Lido(codigo=codigo, trecho=trecho)
    descricao = (campos.get("descricao") or "").strip()
    if len(descricao) >= 5:
        r.descricao = descricao
    else:
        r.problemas.append("descrição: em branco — causa → evento → efeito")
    r.nota_p, conv, prob = ler_probabilidade(campos.get("p") or "")
    r.conversoes += [conv] if conv else []
    r.problemas += [prob] if prob else []
    impactos = {k: v for k, v in campos.items() if k == "i" or k.startswith("i_")}
    r.nota_i, r.impacto, convs, probs = ler_impactos(impactos, t)
    r.conversoes += convs
    r.problemas += probs
    if dono := (campos.get("dono") or "").strip():
        try:
            r.dono = _nome_de_pessoa(dono, "dono")
        except ValueError:
            r.problemas.append(f"dono: “{dono}” não nomeia uma pessoa — preencha quem responde")
    else:
        r.problemas.append("dono: em branco — risco sem dono não está gerenciado")
    for coluna in ("estrategia", "resposta"):
        texto = (campos.get(coluna) or "").strip()
        if not texto:
            continue
        primeira = _dobrar(re.split(r"[\s,;:+/(—–-]+", texto)[0])
        if primeira in ESTRATEGIAS and not r.estrategia:
            r.estrategia = ESTRATEGIAS[primeira]
            resto = texto[len(texto.split()[0]) :].strip(" ,;:+—–-")
            if resto and coluna == "resposta":
                r.resposta = resto
        elif coluna == "resposta" or not r.resposta:
            r.resposta = texto
    if situacao := (campos.get("situacao") or "").strip():
        lida = SITUACOES.get(_dobrar(situacao))
        if lida:
            r.situacao = lida
        else:
            r.conversoes.append(f"status “{situacao}” lido como aberto")
    return r


# --- leitura da tabela ------------------------------------------------------------------------


def _celulas(linha: str) -> list[str]:
    s = linha.strip()
    s = s[1:] if s.startswith("|") else s
    s = s[:-1] if s.endswith("|") else s
    return [c.strip() for c in s.split("|")]


def tabelas(texto: str) -> list[tuple[list[str], list[tuple[list[str], str]]]]:
    """As tabelas Markdown do texto: (cabeçalho, [(células, linha como está no documento)])."""
    linhas = texto.splitlines()
    saida = []
    i = 0
    while i < len(linhas) - 1:
        atual = linhas[i].strip()
        if atual.startswith("|") and _RE_SEPARADOR.match(linhas[i + 1].strip()):
            corpo = []
            j = i + 2
            while j < len(linhas) and linhas[j].strip().startswith("|"):
                corpo.append((_celulas(linhas[j]), linhas[j].strip()))
                j += 1
            saida.append((_celulas(atual), corpo))
            i = j
        else:
            i += 1
    return saida


def papel_da_coluna(cabecalho: str) -> str | None:
    n = _dobrar(cabecalho)
    if n in ("id", "cod", "cod.", "codigo", "#", "id do risco"):
        return "codigo"
    if any(x in n for x in ("causa", "evento", "efeito", "descricao")) or n in ("risco", "riscos"):
        return "descricao"
    if n == "p" or n.startswith(("p ", "p(", "prob")) or "probabilidade" in n:
        return "p"
    if n == "i" or n.startswith(("i ", "i(")) or "impacto" in n:
        for chave, papel in (("custo", "i_custo"), ("prazo", "i_prazo"), ("escopo", "i_escopo")):
            if chave in n:
                return papel
        if "qualidade" in n:
            return "i_escopo"
        return "i_reais" if "r$" in n else "i"
    if "dono" in n or "responsavel" in n or "owner" in n:
        return "dono"
    if "estrategia" in n:
        return "estrategia"
    if "acao" in n or n.startswith("resposta"):
        return "resposta"
    if "status" in n or "situacao" in n:
        return "situacao"
    return None


def ler_tabelas(texto: str, t: Tolerancia | None) -> list[Lido]:
    """Os riscos das tabelas que têm código, P e algum I. Linha de modelo vazia não entra."""
    lidos: list[Lido] = []
    for cabecalho, corpo in tabelas(texto):
        papeis = [papel_da_coluna(h) for h in cabecalho]
        if "codigo" not in papeis:
            # sem cabeçalho de ID: a coluna em que as células são códigos de risco
            for k in range(len(cabecalho)):
                codigos = [codigo_canonico(cs[k]) for cs, _ in corpo if k < len(cs)]
                if codigos and sum(1 for x in codigos if x) >= max(1, len(codigos) // 2):
                    papeis[k] = "codigo"
                    break
        tem_i = any(p and (p == "i" or p.startswith("i_")) for p in papeis)
        if "codigo" not in papeis or "p" not in papeis or not tem_i:
            continue
        for celulas, linha in corpo:
            campos: dict[str, str] = {}
            partes_da_descricao: list[str] = []
            for papel, valor in zip(papeis, celulas, strict=False):
                if papel == "descricao" and valor.strip():
                    partes_da_descricao.append(valor.strip())
                elif papel and papel not in campos:
                    campos[papel] = valor
            campos["descricao"] = " → ".join(partes_da_descricao)
            bruto = campos.get("codigo", "")
            codigo = codigo_canonico(bruto)
            provisorio = None if codigo else _RE_PROVISORIO.match(bruto)
            if codigo is None and provisorio is None:
                continue
            outros = ("descricao", "p", "i", "i_custo", "i_prazo", "i_escopo", "i_reais")
            if not any((campos.get(k) or "").strip() for k in outros):
                continue  # a linha de exemplo do template
            lido = ler_risco(codigo or provisorio[1], linha, campos, t)  # type: ignore[index]
            if provisorio:
                lido.problemas.insert(
                    0, f"código: {provisorio[1]} é provisório — dê o código definitivo (R-nn)"
                )
            lidos.append(lido)
    return lidos


# --- leitura pela IA, quando não há tabela ---------------------------------------------------


class RiscoNoTexto(BaseModel):
    codigo: str = Field(description="o ID como está no documento (ex.: R-07)")
    descricao: str = Field(description="causa → evento → efeito, como o documento descreve")
    probabilidade: str | None = Field(
        default=None,
        description="como escrita no documento (4, 65%, 0,65); sem converter",
    )
    impacto: str | None = Field(
        default=None, description="exatamente como escrito (4, R$ 150 mil); sem converter"
    )
    dono: str | None = None
    estrategia: str | None = None
    resposta: str | None = None
    situacao: str | None = None
    trecho: str = Field(description="o trecho literal do documento que descreve este risco")


class RiscosNoTexto(BaseModel):
    riscos: list[RiscoNoTexto]


def _no_trecho(valor: str, trecho: str) -> bool:
    return _dobrar(valor) in _dobrar(trecho)


def conferir_leitura(documento: str, saida: RiscosNoTexto) -> list[str]:
    """O trecho existe no documento; P e I, como escritos, estão no trecho (Art. 6)."""
    problemas = []
    if not saida.riscos:
        problemas.append("nenhum risco listado — se o documento não tem riscos, diga isso")
    for r in saida.riscos:
        if not trecho_ancorado(r.trecho, documento):
            problemas.append(f"{r.codigo}: o trecho citado não está no documento")
            continue
        for nome, valor in (("probabilidade", r.probabilidade), ("impacto", r.impacto)):
            if valor and not _no_trecho(valor, r.trecho):
                problemas.append(f"{r.codigo}: {nome} “{valor}” não está no trecho citado")
    return problemas


def ler_com_ia(c: "Componentes", documento: str, t: Tolerancia | None) -> list[Lido]:
    tarefa = Tarefa(
        no="importar_riscos",
        contexto=contexto_do_agente(Agente.RISCOS),
        pedido=(
            "Liste os riscos do registro de riscos abaixo, um por item, na ordem do documento.\n"
            "- Copie o trecho literal que descreve cada risco: o motor confere que ele existe.\n"
            "- Probabilidade e impacto exatamente como escritos (nota, %, R$). Não converta, "
            "não estime: se o documento não traz, deixe nulo.\n"
            "- Questão (o que já aconteceu) entra com situação 'materializado'.\n\n"
            f"<documento>\n{documento}\n</documento>"
        ),
        esquema=RiscosNoTexto,
        validar=lambda s: conferir_leitura(documento, s),
    )
    saida, _ = c.execucao.ia_avulsa().estruturar(tarefa)
    lidos = []
    for r in saida.riscos:
        codigo = codigo_canonico(r.codigo)
        campos = {
            "descricao": r.descricao,
            "p": r.probabilidade or "",
            "i": r.impacto or "",
            "dono": r.dono or "",
            "estrategia": r.estrategia or "",
            "resposta": r.resposta or "",
            "situacao": r.situacao or "",
        }
        lido = ler_risco(codigo or r.codigo, r.trecho, campos, t)
        if codigo is None or not _no_trecho(r.codigo, r.trecho):
            lido.problemas.insert(
                0, f"código: “{r.codigo}” não está no trecho como R-nn — confira antes de importar"
            )
        lidos.append(lido)
    return lidos


# --- rascunho e confirmação --------------------------------------------------------------------


def _igual(lido: Lido, r: RiscoRegistrado) -> bool:
    campos = ("descricao", "nota_p", "nota_i", "dono", "estrategia", "situacao")
    return all(getattr(lido, k) == getattr(r, k) for k in campos)


def rascunho(c: "Componentes", slug: str, fonte: str) -> dict[str, Any]:
    try:
        ref = RefVersao.ler(fonte)
    except ValueError:
        raise EntradaRecusada(["fonte: escreva a referência, como RIS-001 v1"]) from None
    acervo = c.bib.acervo(slug)
    artefato, versao = acervo.artefato(ref.id), acervo.versao(ref)
    if artefato is None or versao is None:
        raise EntradaRecusada([f"fonte: {ref} não está no catálogo do projeto (Art. 4)"])
    if artefato.tema is not Tema.RISCOS:
        raise EntradaRecusada([f"fonte: {ref} não é registro de riscos (RIS)"])
    dia = min(versao.data_evento or versao.data_inclusao, c.bib.hoje())
    t = tolerancia(c, slug, dia)
    lidos = ler_tabelas(versao.conteudo, t)
    metodo = "tabela"
    if not lidos:
        lidos = ler_com_ia(c, versao.conteudo, t)
        metodo = "ia"
    atuais = {r.codigo: r for r in riscos_vigentes(c.registro.riscos(slug))}
    vistos: set[str] = set()
    itens = []
    for lido in lidos:
        if lido.codigo in vistos:
            lido.problemas.append(f"código: {lido.codigo} aparece mais de uma vez no documento")
        vistos.add(lido.codigo)
        anterior = atuais.get(lido.codigo)
        itens.append(
            {
                "codigo": lido.codigo,
                "descricao": lido.descricao,
                "nota_p": lido.nota_p,
                "nota_i": lido.nota_i,
                "impacto": lido.impacto,
                "dono": lido.dono,
                "estrategia": lido.estrategia,
                "resposta": lido.resposta,
                "situacao": lido.situacao,
                "trecho": lido.trecho,
                "conversoes": lido.conversoes,
                "problemas": lido.problemas,
                "codigo_definitivo": codigo_canonico(lido.codigo) == lido.codigo,
                "ja_registrado": anterior is not None,
                "igual_ao_registrado": anterior is not None and _igual(lido, anterior),
            }
        )
    return {
        "fonte": str(ref),
        "documento": versao.documento,
        "metodo": metodo,
        "data_sugerida": dia.isoformat(),
        "tolerancia": {"valor": t.valor, "origem": t.origem} if t else None,
        "itens": itens,
    }


class ItemImportado(BaseModel):
    model_config = ConfigDict(extra="ignore")

    codigo: str
    descricao: str
    nota_p: int
    nota_i: int
    impacto: float | None = None
    dono: str | None = None
    estrategia: str | None = None
    resposta: str | None = None
    com_resposta: bool = False
    situacao: str = "aberto"


class Confirmacao(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fonte: str
    data: date
    itens: list[dict[str, Any]] = Field(min_length=1)


def confirmar(c: "Componentes", slug: str, corpo: dict[str, Any], quem: str) -> list[str]:
    """Valida tudo antes de gravar qualquer coisa: um problema e nada entra."""
    try:
        conf = Confirmacao.model_validate(corpo)
    except ValidationError as e:
        raise EntradaRecusada(problemas_pydantic(e)) from e
    posicoes: list[PosicaoRisco] = []
    problemas: list[str] = []
    vistos: set[str] = set()
    for k, bruto in enumerate(conf.itens, 1):
        rotulo = str(bruto.get("codigo") or f"item {k}")
        try:
            item = ItemImportado.model_validate(bruto)
            n = PosicaoRisco.model_validate(
                {**item.model_dump(), "data": conf.data, "fonte": conf.fonte}
            )
        except ValidationError as e:
            problemas += [f"{rotulo}: {p}" for p in problemas_pydantic(e)]
            continue
        if n.codigo in vistos:
            problemas.append(f"{rotulo}: repetido na importação")
        vistos.add(n.codigo)
        problemas += [f"{rotulo}: {p}" for p in validar_risco(c, slug, n)]
        posicoes.append(n)
    if problemas:
        raise EntradaRecusada(problemas)
    return [registrar_posicao(c, slug, n, quem).codigo for n in posicoes]


CorpoImportacao = Annotated[dict[str, Any], Body()]


def rotas_importar_riscos(app: FastAPI, c: "Componentes", operar: Any) -> None:
    @app.post("/projetos/{slug}/riscos/importacao")
    def ler(slug: str, corpo: CorpoImportacao, _: operar) -> Any:
        try:
            return rascunho(c, slug, str(corpo.get("fonte") or ""))
        except FalhaIA as e:
            return JSONResponse(
                {
                    "detail": "a leitura do documento não saiu — registre os riscos à mão",
                    "problemas": e.problemas,
                },
                502,
            )
        except IAIndisponivel as e:
            return JSONResponse(
                {
                    "detail": "o documento não tem tabela de riscos e a IA não está configurada "
                    "neste servidor — registre os riscos à mão",
                    "problemas": [str(e)],
                },
                503,
            )
        except ERROS_DA_API as e:
            return JSONResponse(
                {
                    "detail": "a IA não respondeu — tente de novo ou registre os riscos à mão",
                    "problemas": [f"{type(e).__name__}: {e}"],
                },
                502,
            )

    @app.post("/projetos/{slug}/riscos/importacao/confirmar", status_code=201)
    def gravar(slug: str, corpo: CorpoImportacao, quem: operar) -> dict[str, Any]:
        c.bib.acervo(slug)
        return {"registrados": confirmar(c, slug, corpo, quem.nome)}
