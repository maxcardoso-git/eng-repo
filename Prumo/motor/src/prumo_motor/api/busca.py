"""Busca de projetos: localizar um projeto pelo que ele tem — texto, pessoas, fase, farol,
pendências, tipo de documento, motivador, datas e orçamento.

Nada aqui é guardado à parte. A ficha de cada projeto sai do acervo da biblioteca (artefatos e o
conteúdo da última versão, motivadores, pendências, histórico), dos ritos (GP, solicitante, quem
decidiu, portão, o texto do pedido) e das medições (farol, ONT) — a mesma leitura do painel, para
busca e painel nunca discordarem.

O texto se compara sem acento e sem caixa; cada termo precisa aparecer em algum lugar do projeto,
e frase entre aspas vale inteira. A resposta diz onde cada termo apareceu, com o trecho em partes
marcadas — o navegador destaca sem montar HTML. A busca roda em Python sobre o acervo: no volume
da homologação basta; com centenas de projetos, o texto vai para um índice no Postgres (tsvector
'portuguese' com unaccent) sem mudar o contrato da rota.
"""

# Sem `from __future__ import annotations`, como em app.py: o FastAPI lê as anotações das rotas.
import re
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from typing import TYPE_CHECKING, Annotated, Any, Literal

from fastapi import FastAPI, Query

from prumo_motor.api.painel import ORDEM_DO_FAROL, LeituraDosRitos, ler_ritos, projeto_json
from prumo_motor.api.papeis import vigentes as papeis_vigentes
from prumo_motor.api.registro import PapelRegistrado
from prumo_motor.biblioteca.modelo import Acervo, CategoriaMotivador, Tema
from prumo_motor.dominio.limiares import Limiares
from prumo_motor.grafos.rito import EntradaRecusada

if TYPE_CHECKING:
    from prumo_motor.api.app import Componentes

PAPEIS = {
    "gerente": "Gerente do projeto",
    "solicitante": "Solicitante",
    "decisor": "Decidiu ou aprovou",
    "curador": "Curador do acervo",
    "autor": "Autor de artefato",
    "dono": "Dono de pendência",
    "patrocinador": "Patrocinador",
    "ccb": "CCB (comitê de mudanças)",
    "pmo": "PMO / revisor independente",
    "aceitante": "Aceitante do cliente",
    "parte_interessada": "Parte interessada",
}
NOME_DO_TEMA = {
    Tema.INICIACAO: "Iniciação",
    Tema.QUALIFICACAO: "Qualificação",
    Tema.PLANEJAMENTO: "Planejamento",
    Tema.CUSTOS: "Custos",
    Tema.RISCOS: "Riscos",
    Tema.EXECUCAO: "Execução e aceites",
    Tema.CONTROLE: "Controle e status",
    Tema.GOVERNANCA: "Governança e decisões",
    Tema.AQUISICOES: "Aquisições",
    Tema.ENCERRAMENTO: "Encerramento",
    Tema.DIAGNOSTICOS: "Diagnósticos",
    Tema.FONTES: "Fontes externas",
}
# Onde o termo apareceu pesa na ordem por relevância: o nome do projeto diz mais que um parágrafo.
PESO = {
    "nome": 8,
    "artefato": 5,
    "pessoa": 4,
    "pedido": 2,
    "pendencia": 2,
    "motivador": 2,
    "conteudo": 1,
}
MAX_TERMOS = 8
MAX_TRECHOS = 4
LARGURA_DO_TRECHO = 170

Fase = Literal["pendente", "G0", "GA", "G4", "sem"]
Farol = Literal["vermelho", "amarelo", "verde", "indicativo", "sem_dado"]
Papel = Literal[
    "gerente",
    "solicitante",
    "decisor",
    "curador",
    "autor",
    "dono",
    "patrocinador",
    "ccb",
    "pmo",
    "aceitante",
    "parte_interessada",
]
Ordem = Literal["relevancia", "atividade", "nome", "farol", "ont"]


# --- texto ---------------------------------------------------------------------------------


def _dobrar_letra(ch: str) -> str:
    return "".join(
        x for x in unicodedata.normalize("NFD", ch) if not unicodedata.combining(x)
    ).casefold()


def dobrar(texto: str) -> str:
    """Sem acento e sem caixa: "Migração" e "migracao" se encontram."""
    return "".join(_dobrar_letra(ch) for ch in texto)


def _limpar(texto: str) -> str:
    """Tira as marcas do Markdown (títulos, ênfase, tabela) para o trecho se ler como frase."""
    t = re.sub(r"-{3,}|[#*_`>|]+", " ", texto)
    return re.sub(r"\s+", " ", t).strip()


@dataclass(frozen=True)
class Texto:
    original: str
    dobrado: str
    mapa: tuple[int, ...]  # posição no dobrado → posição no original

    @classmethod
    def de(cls, texto: str) -> "Texto":
        limpo = _limpar(texto)
        dobrado: list[str] = []
        mapa: list[int] = []
        for i, ch in enumerate(limpo):
            for x in _dobrar_letra(ch):
                dobrado.append(x)
                mapa.append(i)
        return cls(limpo, "".join(dobrado), tuple(mapa))

    def ocorrencias(self, termo: str) -> list[tuple[int, int]]:
        """Cada lugar do termo, em posições do texto original."""
        achados = []
        i = self.dobrado.find(termo)
        while i >= 0:
            achados.append((self.mapa[i], self.mapa[i + len(termo) - 1] + 1))
            i = self.dobrado.find(termo, i + len(termo))
        return achados


def termos_da_busca(q: str) -> list[str]:
    """Palavras soltas e "frases entre aspas", dobradas, sem repetir."""
    termos: list[str] = []
    for frase, palavra in re.findall(r'"([^"]+)"|(\S+)', q):
        t = dobrar(re.sub(r"\s+", " ", frase or palavra)).strip(" .,;:!?()[]{}'\"")
        if t and t not in termos:
            termos.append(t)
    return termos[:MAX_TERMOS]


def trecho(texto: Texto, termos: list[str]) -> list[dict[str, Any]]:
    """O pedaço do texto em volta do primeiro achado, em partes marcadas e não marcadas."""
    marcas = sorted((m for t in termos for m in texto.ocorrencias(t)), key=lambda m: (m[0], -m[1]))
    orig = texto.original
    if not marcas:
        corte = orig[:LARGURA_DO_TRECHO]
        return [{"t": corte + ("…" if len(orig) > LARGURA_DO_TRECHO else ""), "m": False}]
    ini = max(0, marcas[0][0] - LARGURA_DO_TRECHO // 3)
    if ini > 0:
        espaco = orig.find(" ", ini, marcas[0][0])
        ini = espaco + 1 if espaco >= 0 else ini
    fim = min(len(orig), ini + LARGURA_DO_TRECHO)
    if fim < len(orig):
        espaco = orig.rfind(" ", marcas[0][1], fim)
        fim = espaco if espaco > 0 else fim
    partes: list[dict[str, Any]] = [{"t": "…", "m": False}] if ini > 0 else []
    pos = ini
    for a, b in marcas:
        if a < pos or b > fim:
            continue
        if a > pos:
            partes.append({"t": orig[pos:a], "m": False})
        partes.append({"t": orig[a:b], "m": True})
        pos = b
    if pos < fim:
        partes.append({"t": orig[pos:fim], "m": False})
    if fim < len(orig):
        partes.append({"t": "…", "m": False})
    return partes


# --- a ficha do projeto ---------------------------------------------------------------------


@dataclass(frozen=True)
class Campo:
    onde: str  # chave de PESO
    rotulo: str  # o que a pessoa lê: "CTL-001 v1 · Status do período — mês 4"
    ref: str | None  # ID do artefato, para o link
    texto: Texto
    grupo: str  # o que vira uma linha só na resposta: o artefato, a pendência, o pedido


def campos(
    acervo: Acervo, lido: LeituraDosRitos, pessoas: list[tuple[str, str, str]]
) -> list[Campo]:
    p = acervo.projeto
    saida = [Campo("nome", "Nome do projeto", None, Texto.de(f"{p.nome} ({p.slug})"), "nome")]
    for a in acervo.artefatos.values():
        v = a.ultima
        rotulo = f"{a.id} v{v.numero} · {v.documento}"
        saida += [
            Campo("artefato", rotulo, a.id, Texto.de(a.id), a.id),
            Campo("artefato", rotulo, a.id, Texto.de(v.documento), a.id),
            Campo("conteudo", rotulo, a.id, Texto.de(v.conteudo), a.id),
            Campo("motivador", rotulo, a.id, Texto.de(v.motivador.descricao), a.id),
        ]
    for pend in acervo.pendencias:
        saida.append(
            Campo(
                "pendencia",
                f"Pendência {pend.numero} · {pend.estado.value}",
                None,
                Texto.de(f"{pend.descricao} — {pend.por_que_importa}"),
                f"pendencia-{pend.numero}",
            )
        )
    for k, (rotulo, texto) in enumerate(lido.pedidos):
        if texto:
            saida.append(Campo("pedido", rotulo, None, Texto.de(texto), f"pedido-{k}"))
    for nome in sorted({n for n, _, _ in pessoas}):
        papeis = sorted({PAPEIS[pp] for n, pp, _ in pessoas if n == nome})
        saida.append(Campo("pessoa", " · ".join(papeis), None, Texto.de(nome), f"pessoa-{nome}"))
    return saida


# No empate, o trecho que mostra mais: o texto do documento diz mais que o título, que já está
# no rótulo da linha.
PREFERENCIA = {"conteudo": 3, "motivador": 2, "pendencia": 2, "pedido": 2}


def onde_aparece(campos_: list[Campo], termos: list[str]) -> list[dict[str, Any]]:
    """Uma linha por artefato, pendência, pedido ou pessoa onde algum termo aparece, a que reúne
    mais termos primeiro; o trecho sai do campo do grupo que reúne mais termos."""
    grupos: dict[str, list[tuple[Campo, set[str]]]] = {}
    for cp in campos_:
        achados = {t for t in termos if cp.texto.ocorrencias(t)}
        if achados:
            grupos.setdefault(cp.grupo, []).append((cp, achados))
    linhas = []
    for lista in grupos.values():
        reunidos = set().union(*(a for _, a in lista))
        cp, _ = max(lista, key=lambda x: (len(x[1]), PREFERENCIA.get(x[0].onde, 1)))
        peso = max(PESO[c.onde] for c, _ in lista)
        linhas.append((len(reunidos), peso, cp))
    linhas.sort(key=lambda x: (-x[0], -x[1], x[2].rotulo))
    return [
        {"onde": cp.onde, "rotulo": cp.rotulo, "ref": cp.ref, "partes": trecho(cp.texto, termos)}
        for _, _, cp in linhas
    ]


def pessoas_do_projeto(
    acervo: Acervo,
    lido: LeituraDosRitos,
    gerente: str | None = None,
    registrados: Sequence[PapelRegistrado] = (),
) -> list[tuple[str, str, str]]:
    """Quem aparece no projeto e em que papel: (nome, papel, onde). O gerente que o painel mostra
    (o GP do último rito, ou o curador quando não há rito) conta como gerente; os papéis
    registrados (patrocinador, CCB…) entram com a fonte que os atribuiu."""
    saida = list(lido.pessoas)
    for x in registrados:
        saida.append((x.pessoa, "gerente" if x.papel == "gp" else x.papel, f"papel ({x.fonte})"))
    if gerente and not any(n == gerente and p == "gerente" for n, p, _ in saida):
        saida.append((gerente, "gerente", "gerente do projeto"))
    saida.append((acervo.projeto.curador, "curador", "acervo do projeto"))
    for a in acervo.artefatos.values():
        for v in a.versoes:
            saida.append((v.autor, "autor", f"{a.id} v{v.numero}"))
        for numero, aprovador in a.aprovacoes.items():
            saida.append((aprovador, "decisor", f"aprovou {a.id} v{numero}"))
    for pend in acervo.pendencias:
        saida.append((pend.dono, "dono", f"pendência {pend.numero}"))
    vistos: set[tuple[str, str, str]] = set()
    unicos = []
    for n, papel, onde in saida:
        chave = (n.strip(), papel, onde)
        if chave[0] and chave not in vistos:
            vistos.add(chave)
            unicos.append(chave)
    return unicos


def fases(ficha: dict[str, Any]) -> list[str]:
    """Como o painel lê a fase: decisão pendente, o último portão, ou sem portão."""
    saida = ["pendente"] if ficha["decisao_pendente"] else []
    portao = ficha["portao"]
    if portao and portao.get("gate") in ("G0", "GA", "G4"):
        saida.append(portao["gate"])
    if not portao:
        saida.append("sem")
    return saida


# --- a busca --------------------------------------------------------------------------------


@dataclass(frozen=True)
class Criterios:
    q: str = ""
    pessoa: str = ""
    papel: Papel | None = None
    fase: tuple[Fase, ...] = ()
    farol: tuple[Farol, ...] = ()
    pendencias: Literal["abertas", "vencidas", "nenhuma"] | None = None
    tema: str | None = None  # prefixo: CTL, GOV…
    motivador: str | None = None
    data: Literal["atividade", "criacao"] = "atividade"
    de: date | None = None
    ate: date | None = None
    ont_min: float | None = None
    ont_max: float | None = None
    ordem: Ordem | None = None

    def problemas(self) -> list[str]:
        prefixos = {t.prefixo for t in Tema}
        motivadores = {m.value for m in CategoriaMotivador}
        problemas = []
        if self.tema and self.tema not in prefixos:
            problemas.append(f"tema: {self.tema!r} não é um prefixo do catálogo")
        if self.motivador and self.motivador not in motivadores:
            problemas.append(f"motivador: {self.motivador!r} não é uma categoria do método")
        if self.de and self.ate and self.de > self.ate:
            problemas.append("período: 'de' depois de 'até'")
        if self.ont_min is not None and self.ont_max is not None and self.ont_min > self.ont_max:
            problemas.append("ONT: mínimo acima do máximo")
        if self.papel and not self.pessoa.strip():
            problemas.append("papel: diga também o nome da pessoa")
        return problemas


def _no_periodo(datas: list[date], de: date | None, ate: date | None) -> bool:
    return any((de is None or d >= de) and (ate is None or d <= ate) for d in datas)


def avaliar(
    c: "Componentes", slug: str, k: Criterios, termos: list[str], lim: Limiares
) -> dict[str, Any] | None:
    """A ficha do projeto se ele passa em todos os critérios; senão, None."""
    acervo = c.bib.acervo(slug)
    lido = ler_ritos(c, slug)
    ficha = projeto_json(c, slug, lim, acervo, lido)
    ultima = ficha["medicoes"][-1] if ficha["medicoes"] else None
    fs = fases(ficha)

    if k.fase and not set(fs) & set(k.fase):
        return None
    if k.farol and ficha["farol"]["geral"] not in k.farol:
        return None
    pend = ficha["pendencias"]
    if k.pendencias == "abertas" and not pend["abertas"]:
        return None
    if k.pendencias == "vencidas" and not pend["vencidas"]:
        return None
    if k.pendencias == "nenhuma" and pend["abertas"]:
        return None
    if k.tema and not any(
        a.vigente and a.tema.prefixo == k.tema for a in acervo.artefatos.values()
    ):
        return None
    if k.motivador and not any(
        v.motivador.categoria.value == k.motivador
        for a in acervo.artefatos.values()
        for v in a.versoes
    ):
        return None
    ont = ultima["ont"] if ultima else None
    if (k.ont_min is not None or k.ont_max is not None) and (
        ont is None
        or (k.ont_min is not None and ont < k.ont_min)
        or (k.ont_max is not None and ont > k.ont_max)
    ):
        return None
    atividade = [
        *lido.datas,
        *(e.data for e in acervo.historico),
        *(date.fromisoformat(m["data_corte"]) for m in ficha["medicoes"]),
    ]
    if k.de or k.ate:
        datas = [acervo.projeto.criado_em] if k.data == "criacao" else atividade
        if not _no_periodo(datas, k.de, k.ate):
            return None

    pessoas = pessoas_do_projeto(
        acervo, lido, ficha["gerente"], papeis_vigentes(c.registro.papeis(slug))
    )
    achadas: list[dict[str, str]] = []
    if k.pessoa.strip():
        alvo = dobrar(k.pessoa.strip())
        achadas = [
            {"nome": n, "papel": p, "onde": o}
            for n, p, o in pessoas
            if alvo in dobrar(n) and (k.papel is None or p == k.papel)
        ]
        if not achadas:
            return None

    relevancia = 0.0
    trechos: list[dict[str, Any]] = []
    lugares = 0
    if termos:
        todos = campos(acervo, lido, pessoas)
        por_campo = [(cp, {t: len(cp.texto.ocorrencias(t)) for t in termos}) for cp in todos]
        for t in termos:
            onde = [(cp, n[t]) for cp, n in por_campo if n[t]]
            if not onde:
                return None  # todo termo precisa aparecer em algum lugar do projeto
            relevancia += max(PESO[cp.onde] for cp, _ in onde)
            relevancia += min(sum(n for _, n in onde), 10) * 0.1
        linhas = onde_aparece(todos, termos)
        lugares = len(linhas)
        trechos = linhas[:MAX_TRECHOS]

    indic = ultima["indicadores"] if ultima else {}
    return {
        "slug": slug,
        "nome": ficha["nome"],
        "gerente": ficha["gerente"],
        "solicitantes": ficha["solicitantes"],
        "curador": acervo.projeto.curador,
        "criado_em": acervo.projeto.criado_em.isoformat(),
        "ultima_atividade": max(atividade, default=acervo.projeto.criado_em).isoformat(),
        "fases": fs,
        "portao": ficha["portao"],
        "decisao_pendente": ficha["decisao_pendente"],
        "farol": ficha["farol"],
        "pendencias": pend,
        "artefatos": sum(1 for a in acervo.artefatos.values() if a.vigente),
        "ont": ont,
        "idc": indic.get("idc"),
        "idp": indic.get("idp"),
        "vnt": indic.get("vnt"),
        "data_corte": ultima["data_corte"] if ultima else None,
        "relevancia": round(relevancia, 2),
        "trechos": trechos,
        "outros_lugares": max(0, lugares - len(trechos)),
        "pessoas": achadas[:6],
    }


def ordenar(achados: list[dict[str, Any]], ordem: Ordem) -> list[dict[str, Any]]:
    if ordem == "relevancia":
        return sorted(achados, key=lambda a: (-a["relevancia"], dobrar(a["nome"])))
    if ordem == "nome":
        return sorted(achados, key=lambda a: dobrar(a["nome"]))
    if ordem == "farol":
        return sorted(
            achados, key=lambda a: (ORDEM_DO_FAROL[a["farol"]["geral"]], dobrar(a["nome"]))
        )
    if ordem == "ont":
        return sorted(achados, key=lambda a: (a["ont"] is None, -(a["ont"] or 0)))
    return sorted(achados, key=lambda a: a["ultima_atividade"], reverse=True)


def buscar(c: "Componentes", k: Criterios, lim: Limiares) -> dict[str, Any]:
    problemas = k.problemas()
    if problemas:
        raise EntradaRecusada(problemas)
    termos = termos_da_busca(k.q)
    projetos = c.bib.projetos()
    achados = [f for p in projetos if (f := avaliar(c, p.slug, k, termos, lim)) is not None]
    ordem = k.ordem or ("relevancia" if termos else "atividade")
    return {
        "total": len(projetos),
        "termos": termos,
        "ordem": ordem,
        "achados": ordenar(achados, ordem),
    }


def opcoes(c: "Componentes") -> dict[str, Any]:
    """O que preenche os campos da tela: pessoas conhecidas, temas, motivadores, papéis."""
    nomes: set[str] = set()
    for p in c.bib.projetos():
        registrados = papeis_vigentes(c.registro.papeis(p.slug))
        lido = ler_ritos(c, p.slug)
        nomes |= {
            n for n, _, _ in pessoas_do_projeto(c.bib.acervo(p.slug), lido, None, registrados)
        }
    return {
        "pessoas": sorted(nomes, key=dobrar),
        "papeis": [{"valor": k, "rotulo": v} for k, v in PAPEIS.items()],
        "temas": [{"valor": t.prefixo, "rotulo": NOME_DO_TEMA[t]} for t in Tema],
        "motivadores": [m.value for m in CategoriaMotivador],
    }


def rotas_busca(app: FastAPI, c: "Componentes", ler: Any) -> None:
    lim = Limiares()  # os mesmos do painel: o farol da busca é o farol do painel

    @app.get("/busca")
    def busca(
        _: ler,
        q: str = "",
        pessoa: str = "",
        papel: Papel | None = None,
        fase: Annotated[list[Fase] | None, Query()] = None,
        farol: Annotated[list[Farol] | None, Query()] = None,
        pendencias: Literal["abertas", "vencidas", "nenhuma"] | None = None,
        tema: str | None = None,
        motivador: str | None = None,
        data: Literal["atividade", "criacao"] = "atividade",
        de: date | None = None,
        ate: date | None = None,
        ont_min: Annotated[float | None, Query(ge=0)] = None,
        ont_max: Annotated[float | None, Query(ge=0)] = None,
        ordem: Ordem | None = None,
    ) -> dict[str, Any]:
        k = Criterios(
            q=q[:300],
            pessoa=pessoa[:120],
            papel=papel,
            fase=tuple(fase or ()),
            farol=tuple(farol or ()),
            pendencias=pendencias,
            tema=tema or None,
            motivador=motivador or None,
            data=data,
            de=de,
            ate=ate,
            ont_min=ont_min,
            ont_max=ont_max,
            ordem=ordem,
        )
        return buscar(c, k, lim)

    @app.get("/busca/opcoes")
    def opcoes_da_busca(_: ler) -> dict[str, Any]:
        return opcoes(c)
