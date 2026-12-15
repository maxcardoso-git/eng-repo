"""Exportação e importação da biblioteca em Markdown — o formato dos templates do curador.

Exportar gera a pasta `biblioteca-<slug>/` com `CATALOGO.md`, `HISTORICO.md` e um arquivo por
versão, cada um com o cabeçalho de proveniência (biblioteca §4). É a mesma biblioteca que o plugin
produzia, agora gerada a partir do armazém.

Importar faz o caminho inverso. A verdade de cada versão é o **cabeçalho** do próprio arquivo — é
o que a biblioteca §4 promete ("se o catálogo se perder, ele pode ser reconstruído a partir destes
cabeçalhos"). Do `CATALOGO.md` vêm só o que o cabeçalho não carrega: estado, superação por outro
ID, arquivamento e pendências. Divergências entre os dois viram achados da importação, não
correções silenciosas. Arquivo sem cabeçalho é artefato solto: vai para a migração (§8).

Varreduras não fazem a viagem de volta: depois de importar, rode uma varredura nova.
"""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from prumo_motor.biblioteca.modelo import (
    SEPARADOR,
    Acervo,
    Artefato,
    AvaliacaoImpacto,
    Classificacao,
    ClassificacaoImpacto,
    Estado,
    EstadoPendencia,
    Evento,
    Motivador,
    Pendencia,
    Ponteiro,
    Precedencia,
    Projeto,
    RefVersao,
    Tema,
    TipoEvento,
    TipoPendencia,
    Verificacao,
    Versao,
)
from prumo_motor.dominio.ritos import Gate

INICIO = "<!-- BIBLIOTECA -->"
FIM = "<!-- /BIBLIOTECA -->"
NADA = "—"
RAIZ_DA_ARVORE = "— (raiz da árvore)"
FONTE_EXTERNA = "— (fonte externa)"
BASE_NAO_RASTREADA = "[BASE NÃO RASTREADA]"
ARQUIVADO = "— (arquivado)"

CAMPOS_PROVENIENCIA = (
    "ID",
    "Documento",
    "Tema",
    "Versão",
    "Data de inclusão",
    "Motivador",
    "Documentos-base",
    "Substitui",
    "Gate",
    "Autor / Aprovador",
    "Classificação",
)

_RE_NOME = re.compile(r"^(\d{4}-\d{2}-\d{2})_([a-z0-9]+(?:-[a-z0-9]+)*)_v(\d+)\.md$")


# ---------------------------------------------------------------------------------------------
# Tabelas Markdown


def _cel(valor: object) -> str:
    texto = "" if valor is None else str(valor)
    return texto.replace("\\", "\\\\").replace("|", "\\|").replace("\n", "<br>")


def _descel(texto: str) -> str:
    saida, i = [], 0
    while i < len(texto):
        if texto[i] == "\\" and i + 1 < len(texto) and texto[i + 1] in "\\|":
            saida.append(texto[i + 1])
            i += 2
        else:
            saida.append(texto[i])
            i += 1
    return "".join(saida).replace("<br>", "\n")


def _tabela(cabecalho: Sequence[str], linhas: Iterable[Sequence[object]]) -> str:
    out = ["| " + " | ".join(cabecalho) + " |", "|" + "---|" * len(cabecalho)]
    out += ["| " + " | ".join(_cel(c) for c in linha) + " |" for linha in linhas]
    return "\n".join(out)


def _celulas(linha: str) -> list[str]:
    corpo = linha.strip()
    if corpo.startswith("|"):
        corpo = corpo[1:]
    if corpo.endswith("|") and not corpo.endswith("\\|"):
        corpo = corpo[:-1]
    partes, atual, i = [], [], 0
    while i < len(corpo):
        if corpo[i] == "\\" and i + 1 < len(corpo):
            atual.append(corpo[i : i + 2])
            i += 2
            continue
        if corpo[i] == "|":
            partes.append("".join(atual))
            atual = []
        else:
            atual.append(corpo[i])
        i += 1
    partes.append("".join(atual))
    return [_descel(p.strip()) for p in partes]


def _ler_tabela(linhas: Sequence[str], inicio: int) -> list[dict[str, str]]:
    """Lê a primeira tabela a partir de `inicio`; devolve uma linha por dicionário."""
    i = inicio
    while i < len(linhas) and not linhas[i].lstrip().startswith("|"):
        if linhas[i].startswith("#") and i > inicio:
            return []
        i += 1
    if i >= len(linhas):
        return []
    cab = _celulas(linhas[i])
    i += 2  # cabeçalho + separador
    out = []
    while i < len(linhas) and linhas[i].lstrip().startswith("|"):
        cel = _celulas(linhas[i])
        if any(c for c in cel):
            out.append(dict(zip(cab, cel, strict=False)))
        i += 1
    return out


def _secao(linhas: Sequence[str], titulo: str) -> int | None:
    return next((i for i, li in enumerate(linhas) if li.strip().startswith(titulo)), None)


def _gate(texto: str) -> Gate | None:
    return None if texto in ("", NADA) else Gate(texto)


def _data(texto: str) -> date | None:
    return None if texto in ("", NADA) else date.fromisoformat(texto)


def _versao(texto: str) -> int | None:
    return None if texto in ("", NADA) else int(texto.removeprefix("v"))


# ---------------------------------------------------------------------------------------------
# Exportar


def _rotulo(acervo: Acervo, ref: RefVersao) -> str:
    v = acervo.versao(ref)
    if v is None:
        return str(ref)
    rotulo = v.documento.replace("(", "[").replace(")", "]").replace(",", ";")
    return f"{ref} ({rotulo})"


def _bases_texto(acervo: Acervo, v: Versao, rotulos: bool) -> str:
    partes = [_rotulo(acervo, b) if rotulos else str(b) for b in v.bases]
    if v.base_nao_rastreada:
        partes.append(BASE_NAO_RASTREADA)
    if partes:
        return ", ".join(partes)
    return FONTE_EXTERNA if v.tema is Tema.FONTES else RAIZ_DA_ARVORE


def cabecalho(acervo: Acervo, artefato: Artefato, v: Versao) -> str:
    anterior = next((x for x in reversed(artefato.versoes) if x.numero < v.numero), None)
    campos: list[tuple[str, str]] = [
        ("ID", v.id),
        ("Documento", v.documento),
        ("Tema", str(v.tema)),
        ("Versão", f"v{v.numero}"),
        ("Data de inclusão", v.data_inclusao.isoformat()),
    ]
    if v.data_evento:
        campos.append(("Data do evento", v.data_evento.isoformat()))
    elif v.data_inferida:
        campos.append(("Data do evento", v.data_inferida))
    campos += [
        ("Motivador", str(v.motivador)),
        ("Documentos-base", _bases_texto(acervo, v, rotulos=True)),
        (
            "Substitui",
            f"{anterior.ref} ({anterior.data_inclusao.isoformat()})" if anterior else NADA,
        ),
        ("Gate", v.gate.value if v.gate else NADA),
        ("Autor / Aprovador", f"{v.autor} / {artefato.aprovacoes.get(v.numero) or NADA}"),
        ("Classificação", str(v.classificacao)),
    ]
    if v.precedencia:
        campos.append(("Precedência", v.precedencia.rotulo))
    if v.ponteiro:
        campos += [
            ("Onde está", v.ponteiro.onde_esta),
            ("Quem dá acesso", v.ponteiro.quem_da_acesso),
            ("Data de consulta", v.ponteiro.data_consulta.isoformat()),
            ("Resumo", v.ponteiro.resumo),
        ]
    linhas = [INICIO, "| Campo | Valor |", "|---|---|"]
    linhas += [f"| **{nome}** | {_cel(valor)} |" for nome, valor in campos]
    linhas.append(FIM)
    return "\n".join(linhas) + "\n"


def arquivo_da_versao(acervo: Acervo, artefato: Artefato, v: Versao) -> str:
    return cabecalho(acervo, artefato, v) + "\n" + v.conteudo


def _ultima_atualizacao(acervo: Acervo) -> date:
    return max((e.data for e in acervo.historico), default=acervo.projeto.criado_em)


def _arvore(acervo: Acervo) -> str:
    vigentes = acervo.vigentes()
    filhos: dict[str, list[str]] = defaultdict(list)
    tem_pai: set[str] = set()
    for a in vigentes:
        for b in a.ultima.bases:
            alvo = acervo.artefato(b.id)
            if alvo and alvo.vigente:
                filhos[b.id].append(a.id)
                tem_pai.add(a.id)
    raizes = [a.id for a in vigentes if a.id not in tem_pai]
    vistos: set[str] = set()
    linhas: list[str] = []

    def rotulo(id_: str) -> str:
        a = acervo.artefatos[id_]
        return f"{id_} {a.documento} v{a.ultima.numero}"

    def desce(id_: str, prefixo: str, ultimo: bool, nivel: int) -> None:
        ramo = "" if nivel == 0 else ("└── " if ultimo else "├── ")
        if id_ in vistos:
            linhas.append(f"{prefixo}{ramo}{rotulo(id_)}   (base compartilhada)")
            return
        vistos.add(id_)
        linhas.append(f"{prefixo}{ramo}{rotulo(id_)}")
        proximo = "" if nivel == 0 else prefixo + ("    " if ultimo else "│   ")
        kids = sorted(set(filhos.get(id_, [])))
        for i, k in enumerate(kids):
            desce(k, proximo, i == len(kids) - 1, nivel + 1)

    for r in raizes:
        desce(r, "", True, 0)
    for a in vigentes:  # ciclos de linhagem importada: ninguém fica fora do mapa
        if a.id not in vistos:
            desce(a.id, "", True, 0)
    return "\n".join(linhas) if linhas else "(acervo vazio)"


def _referencia_pendencia(p: Pendencia) -> str:
    partes = []
    if p.referencia:
        partes.append(str(p.referencia))
    if p.caminho_esperado:
        partes.append(f"`{p.caminho_esperado}`")
    return " · ".join(partes) or NADA


_CAB_PENDENCIA = (
    "#",
    "Tipo",
    "O que falta ou precisa de revisão",
    "Por que importa",
    "Consequência de seguir sem",
    "Gate afetado",
    "Dono",
    "Prazo",
    "Aberta em",
    "Referência",
)


def _linha_pendencia(p: Pendencia) -> list[object]:
    return [
        p.numero,
        p.tipo,
        p.descricao,
        p.por_que_importa,
        p.consequencia,
        p.gate.value if p.gate else NADA,
        p.dono,
        p.prazo.isoformat(),
        p.aberta_em.isoformat() if p.aberta_em else NADA,
        _referencia_pendencia(p),
    ]


def catalogo(acervo: Acervo) -> str:
    p = acervo.projeto
    vigentes = acervo.vigentes()
    ultima = acervo.ultima_varredura
    partes: list[str] = [
        f"# Catálogo da Biblioteca — {p.nome}",
        "",
        "> Índice mestre do acervo do projeto. **Atualizado no mesmo ato em que um artefato é "
        'gerado** —\n> nunca "depois". Artefato sem linha aqui não existe para efeito de '
        "governança.\n> Gerado pelo motor do Prumo a partir do armazém: não edite à mão — "
        "publique pelo motor.",
        "",
        _tabela(
            ("Campo", "Valor"),
            [
                ("Projeto", p.nome),
                ("Raiz da biblioteca", f"`./{p.raiz}/`"),
                ("Curador (GP)", p.curador),
                ("Criada em", p.criado_em.isoformat()),
                ("Última atualização", _ultima_atualizacao(acervo).isoformat()),
                ("Total de artefatos vigentes", len(vigentes)),
                (
                    "Última varredura de saúde",
                    f"{ultima.data.isoformat()} — gate {ultima.gate.value}" if ultima else NADA,
                ),
            ],
        ),
        "",
        "---",
        "",
        "## 1. Registro geral (artefatos vigentes)",
        "",
        _tabela(
            (
                "ID",
                "Documento",
                "Tema",
                "v",
                "Data de inclusão",
                "Motivador",
                "Caminho",
                "Documentos-base (ID v)",
                "Gate",
                "Estado",
                "Class.",
            ),
            [
                (
                    a.id,
                    a.documento,
                    a.tema,
                    f"v{a.ultima.numero}",
                    a.ultima.data_inclusao.isoformat(),
                    a.ultima.motivador,
                    f"`{a.ultima.caminho}`",
                    _bases_texto(acervo, a.ultima, rotulos=False),
                    a.ultima.gate.value if a.ultima.gate else NADA,
                    a.estado,
                    a.ultima.classificacao,
                )
                for a in vigentes
            ],
        ),
        "",
        "**Estados:** `Rascunho` · `Em revisão` · `Aprovado` · `Superado` (ver §2) · `Arquivado`",
        "**Classificação:** `Interno` · `Confidencial — cliente` · `Restrito`",
        "",
        "---",
        "",
        "## 2. Versões superadas (nada é apagado)",
        "",
        _tabela(
            (
                "ID",
                "v",
                "Data de inclusão",
                "Superada em",
                "Substituída por",
                "Motivo da substituição",
                "Caminho",
            ),
            _linhas_superadas(acervo),
        ),
        "",
        "> O arquivo superado **permanece onde está**. Quem diz qual é a versão vigente é a §1, "
        "não a pasta.",
        "",
        "---",
        "",
        "## 3. Mapa de linhagem",
        "",
        "### 3.1 Árvore (o que se apoia em quê)",
        "",
        "```text",
        _arvore(acervo),
        "```",
        "",
        "### 3.2 Dependências para a frente — *o que quebra se este mudar*",
        "",
        _tabela(
            ("ID", "Deu origem a", "Última verificação de impacto"),
            _linhas_dependencias(acervo),
        ),
        "",
        "---",
        "",
        "## 4. Pendências do acervo (a lacuna também é informação)",
        "",
    ]
    abertas = [x for x in acervo.pendencias if x.aberta]
    encerradas = [x for x in acervo.pendencias if not x.aberta]
    partes.append(
        _tabela(_CAB_PENDENCIA, [_linha_pendencia(x) for x in abertas])
        if abertas
        else "Nenhuma pendência aberta."
    )
    partes += ["", "### 4.1 Encerradas", ""]
    partes.append(
        _tabela(
            (*_CAB_PENDENCIA, "Encerrada em", "Como", "Resolução"),
            [
                [*_linha_pendencia(x), x.encerrada_em.isoformat(), x.estado, x.resolucao]
                for x in encerradas
                if x.encerrada_em
            ],
        )
        if encerradas
        else "Nenhuma pendência encerrada."
    )
    partes += [
        "",
        "> Item só sai da §4 por reconstrução com fonte ou por `[NÃO RECONSTITUÍVEL — decisão "
        "<GOV-xxx>]`.",
        "",
        "---",
        "",
        "## 5. Saúde da biblioteca",
        "",
    ]
    if ultima:
        partes += [
            f"Varredura de {ultima.data.isoformat()}, gate {ultima.gate.value} — "
            "`comum/biblioteca-do-projeto.md` §9.",
            "",
            _tabela(
                ("Verificação", "Resultado", "Itens"),
                [
                    (
                        i.verificacao.texto,
                        "OK" if i.ok else f"{len(i.itens)} item(ns)",
                        "; ".join(i.itens) or NADA,
                    )
                    for i in ultima.verificacoes
                ],
            ),
            "",
            f"**Conclusão da varredura:** {ultima.conclusao}",
        ]
    else:
        partes.append("Nenhuma varredura executada.")
    partes += [
        "",
        "---",
        "",
        "## 6. Índice por tema",
        "",
        _tabela(
            ("Tema", "IDs vigentes", "Qtd."),
            [
                (
                    t,
                    ", ".join(a.id for a in vigentes if a.tema is t) or NADA,
                    sum(1 for a in vigentes if a.tema is t),
                )
                for t in Tema
            ],
        ),
        "",
    ]
    return "\n".join(partes)


def _linhas_superadas(acervo: Acervo) -> list[tuple[object, ...]]:
    out: list[tuple[object, ...]] = []
    for a in acervo.todos():
        for atual, seguinte in zip(a.versoes, a.versoes[1:], strict=False):
            out.append(
                (
                    a.id,
                    f"v{atual.numero}",
                    atual.data_inclusao.isoformat(),
                    seguinte.data_inclusao.isoformat(),
                    seguinte.ref,
                    seguinte.motivador,
                    f"`{atual.caminho}`",
                )
            )
        if a.estado in (Estado.SUPERADO, Estado.ARQUIVADO):
            u = a.ultima
            out.append(
                (
                    a.id,
                    f"v{u.numero}",
                    u.data_inclusao.isoformat(),
                    a.saida_em.isoformat() if a.saida_em else NADA,
                    a.superado_por if a.estado is Estado.SUPERADO else ARQUIVADO,
                    a.motivo_saida or NADA,
                    f"`{u.caminho}`",
                )
            )
    return out


def _linhas_dependencias(acervo: Acervo) -> list[tuple[object, ...]]:
    out: list[tuple[object, ...]] = []
    for a in acervo.vigentes():
        derivados = acervo.derivados(a.id)
        if not derivados:
            continue
        datas = [av.data for av in acervo.avaliacoes if av.base_nova.id == a.id]
        out.append(
            (
                a.ultima.ref,
                ", ".join(str(d.ultima.ref) for d in derivados),
                max(datas).isoformat() if datas else NADA,
            )
        )
    return out


def historico(acervo: Acervo) -> str:
    p = acervo.projeto
    eventos = acervo.historico
    partes = [
        f"# Histórico da Biblioteca — {p.nome}",
        "",
        "> Log cronológico do acervo, **somente acréscimo**. Nunca edite nem apague uma linha: "
        "correção\n> se faz com um evento `CORRIGIDO` novo. Gerado pelo motor do Prumo.",
        "",
        _tabela(
            ("Campo", "Valor"),
            [
                ("Projeto", p.nome),
                ("Início do log", eventos[0].data.isoformat() if eventos else NADA),
                ("Última entrada", eventos[-1].data.isoformat() if eventos else NADA),
            ],
        ),
        "",
        "---",
        "",
        "## Registro cronológico",
        "",
        _tabela(
            ("Data", "ID", "v", "Evento", "Motivador", "Documentos-base", "Solicitado por", "Gate"),
            [
                (
                    e.data.isoformat(),
                    e.id or NADA,
                    f"v{e.versao}" if e.versao else NADA,
                    e.tipo,
                    e.motivador,
                    e.bases,
                    e.solicitado_por,
                    e.gate.value if e.gate else NADA,
                )
                for e in eventos
            ],
        ),
        "",
        "---",
        "",
        "## Marcos do acervo",
        "",
        _tabela(
            ("Data", "Gate", "Artefatos vigentes", "Lacunas abertas", "Saúde", "Observação"),
            [
                (
                    r.data.isoformat(),
                    r.gate.value,
                    r.vigentes,
                    r.pendencias_abertas,
                    r.conclusao,
                    NADA,
                )
                for r in acervo.varreduras
            ],
        ),
        "",
    ]
    return "\n".join(partes)


class VersaoAlterada(Exception):
    """Arquivo de versão no disco difere do armazém: versões são imutáveis, alguém editou."""


def exportar(acervo: Acervo, destino: Path) -> Path:
    """Escreve `destino/biblioteca-<slug>/`. Nunca sobrescreve versão com conteúdo diferente."""
    raiz = destino / acervo.projeto.raiz
    arquivos: dict[Path, str] = {}
    for a in acervo.todos():
        for v in a.versoes:
            arquivos[raiz / v.caminho] = arquivo_da_versao(acervo, a, v)
    divergentes = [
        str(c.relative_to(raiz))
        for c, texto in arquivos.items()
        if c.exists() and c.read_text(encoding="utf-8") != texto
    ]
    if divergentes:
        raise VersaoAlterada(
            "versões no disco diferem do armazém (alguém editou um arquivo imutável): "
            + ", ".join(sorted(divergentes))
        )
    raiz.mkdir(parents=True, exist_ok=True)
    for caminho, texto in arquivos.items():
        caminho.parent.mkdir(exist_ok=True)  # pasta do tema nasce com o primeiro documento
        caminho.write_text(texto, encoding="utf-8", newline="\n")
    (raiz / "CATALOGO.md").write_text(catalogo(acervo), encoding="utf-8", newline="\n")
    (raiz / "HISTORICO.md").write_text(historico(acervo), encoding="utf-8", newline="\n")
    return raiz


# ---------------------------------------------------------------------------------------------
# Importar


@dataclass(frozen=True)
class Importacao:
    acervo: Acervo
    achados: tuple[str, ...]
    soltos: tuple[str, ...]
    arquivos: tuple[str, ...] = field(default=())


def ler_cabecalho(texto: str) -> tuple[dict[str, str], str] | None:
    """Separa o cabeçalho de proveniência do conteúdo. `None` se não há cabeçalho no topo."""
    if not texto.startswith(INICIO):
        return None
    fim = texto.find(FIM)
    if fim < 0:
        return None
    bloco = texto[len(INICIO) : fim].strip().splitlines()
    campos = {}
    for linha in bloco[2:]:
        cel = _celulas(linha)
        if len(cel) >= 2:
            campos[cel[0].strip("*").strip()] = cel[1]
    resto = texto[fim + len(FIM) :]
    resto = resto.removeprefix("\n").removeprefix("\n")
    return campos, resto


def _ler_bases(texto: str) -> tuple[tuple[RefVersao, ...], bool]:
    if texto in (NADA, RAIZ_DA_ARVORE, FONTE_EXTERNA, ""):
        return (), False
    itens, atual, nivel = [], [], 0
    for ch in texto:
        if ch == "(":
            nivel += 1
        elif ch == ")":
            nivel -= 1
        if ch == "," and nivel == 0:
            itens.append("".join(atual).strip())
            atual = []
        else:
            atual.append(ch)
    itens.append("".join(atual).strip())
    refs, nao_rastreada = [], False
    for item in itens:
        if item == BASE_NAO_RASTREADA:
            nao_rastreada = True
            continue
        refs.append(RefVersao.ler(re.sub(r"\s*\(.*\)$", "", item)))
    return tuple(refs), nao_rastreada


def _versao_do_cabecalho(campos: dict[str, str], conteudo: str, nome: str) -> Versao:
    m = _RE_NOME.match(nome)
    if not m:
        raise ValueError(f"nome fora do padrão AAAA-MM-DD_<tipo>_v<N>.md: {nome}")
    data_nome, tipo, n_nome = m.group(1), m.group(2), int(m.group(3))
    faltam = [c for c in CAMPOS_PROVENIENCIA if c not in campos]
    if faltam:
        raise ValueError(f"cabeçalho sem {', '.join(faltam)}")
    numero = _versao(campos["Versão"])
    inclusao = date.fromisoformat(campos["Data de inclusão"])
    if numero != n_nome or inclusao.isoformat() != data_nome:
        raise ValueError("data ou versão do nome do arquivo diverge do cabeçalho")
    bases, nao_rastreada = _ler_bases(campos["Documentos-base"])
    autor, _, _aprovador = campos["Autor / Aprovador"].partition(" / ")
    evento = campos.get("Data do evento")
    data_evento = data_inferida = None
    if evento and evento.startswith("[DATA INFERIDA"):
        data_inferida = evento
    elif evento:
        data_evento = date.fromisoformat(evento)
    ponteiro = None
    if "Onde está" in campos:
        ponteiro = Ponteiro(
            campos["Onde está"],
            campos["Quem dá acesso"],
            date.fromisoformat(campos["Data de consulta"]),
            campos["Resumo"],
        )
    precedencia = Precedencia.do_rotulo(campos["Precedência"]) if "Precedência" in campos else None
    assert numero is not None
    return Versao(
        id=campos["ID"],
        numero=numero,
        documento=campos["Documento"],
        tipo=tipo,
        data_inclusao=inclusao,
        motivador=Motivador.ler(campos["Motivador"]),
        bases=bases,
        autor=autor.strip(),
        classificacao=Classificacao(campos["Classificação"]),
        conteudo=conteudo,
        gate=_gate(campos["Gate"]),
        data_evento=data_evento,
        data_inferida=data_inferida,
        base_nao_rastreada=nao_rastreada,
        precedencia=precedencia,
        ponteiro=ponteiro,
    )


def _data_ou_nada(texto: str) -> date | None:
    """Data ISO, ou `None` para "—", vazio e placeholder de template (`[AAAA-MM-DD]`)."""
    try:
        return _data(texto.strip())
    except ValueError:
        return None


def _ler_pendencia(linha: dict[str, str], achados: list[str]) -> Pendencia | None:
    """Lê uma linha da §4. Tolera o template de 7 colunas da era do plugin; não inventa dado."""
    n_txt = linha.get("#", "").strip()
    descricao = linha.get("O que falta ou precisa de revisão", "").strip()
    rotulo = f"pendência #{n_txt or '?'} ({descricao or 'sem descrição'})"
    try:
        numero = int(n_txt)
    except ValueError:
        achados.append(f"{rotulo}: sem número — não importada")
        return None
    referencia = caminho = None
    for parte in linha.get("Referência", NADA).split(" · "):
        parte = parte.strip()
        if parte.startswith("`"):
            caminho = parte.strip("`")
        elif parte and parte != NADA:
            try:
                referencia = RefVersao.ler(parte)
            except ValueError:
                achados.append(f"{rotulo}: referência ilegível '{parte}' — ignorada")
    tipo = TipoPendencia.LACUNA
    if "Tipo" not in linha:
        achados.append(f"{rotulo}: tipo não declarado — importada como lacuna")
    else:
        try:
            tipo = TipoPendencia(linha["Tipo"])
        except ValueError:
            achados.append(f"{rotulo}: tipo '{linha['Tipo']}' desconhecido — importada como lacuna")
    prazo = _data_ou_nada(linha.get("Prazo", ""))
    dono = linha.get("Dono", "").strip()
    if prazo is None or not dono:
        achados.append(
            f"{rotulo}: sem dono ou prazo — não importada; reabra com dono e prazo (Art. 9)"
        )
        return None
    try:
        estado = EstadoPendencia(linha["Como"]) if "Como" in linha else EstadoPendencia.ABERTA
        return Pendencia(
            numero=numero,
            tipo=tipo,
            descricao=descricao,
            por_que_importa=linha.get("Por que importa", ""),
            consequencia=linha.get("Consequência de seguir sem", ""),
            dono=dono,
            prazo=prazo,
            aberta_em=_data_ou_nada(linha.get("Aberta em", "")),
            gate=_gate(linha.get("Gate afetado", "")),
            referencia=referencia,
            caminho_esperado=caminho,
            estado=estado,
            resolucao=linha.get("Resolução"),
            encerrada_em=_data_ou_nada(linha.get("Encerrada em", "")),
        )
    except ValueError as e:
        achados.append(f"{rotulo}: {e} — não importada")
        return None


# O exemplo do template do histórico usa SUBSTITUÍDO, que não está na lista de eventos
# (ARQUITETURA.md §6, achado 9): a versão nova é REVISADO.
_EVENTOS_DO_EXEMPLO = {"SUBSTITUÍDO": TipoEvento.REVISADO, "SUBSTITUIDO": TipoEvento.REVISADO}


def _ler_eventos(texto: str, achados: list[str]) -> tuple[list[Evento], list[AvaliacaoImpacto]]:
    linhas = texto.splitlines()
    inicio = _secao(linhas, "## Registro cronológico")
    eventos: list[Evento] = []
    avaliacoes: list[AvaliacaoImpacto] = []
    if inicio is None:
        achados.append("HISTORICO.md sem 'Registro cronológico' — histórico começa vazio")
        return eventos, avaliacoes
    for n, r in enumerate(_ler_tabela(linhas, inicio), start=1):
        bruto = r.get("Evento", "").strip("`").strip()
        try:
            if bruto in _EVENTOS_DO_EXEMPLO:
                tipo = _EVENTOS_DO_EXEMPLO[bruto]
                achados.append(f"histórico, linha {n}: evento {bruto} lido como {tipo}")
            else:
                tipo = TipoEvento(bruto)
            id_ = r.get("ID", NADA)
            e = Evento(
                data=date.fromisoformat(r["Data"]),
                tipo=tipo,
                id=None if id_ in ("", NADA) else id_,
                versao=_versao(r.get("v", NADA)),
                motivador=r.get("Motivador", ""),
                bases=r.get("Documentos-base", NADA),
                solicitado_por=r.get("Solicitado por", NADA),
                gate=_gate(r.get("Gate", NADA)),
            )
        except (ValueError, KeyError) as erro:
            achados.append(f"histórico, linha {n}: ilegível ({erro}) — não importada")
            continue
        eventos.append(e)
        if e.tipo is TipoEvento.IMPACTO_AVALIADO and e.id and e.versao:
            classe, _, base = e.motivador.partition(f"{SEPARADOR}base ")
            try:
                avaliacoes.append(
                    AvaliacaoImpacto(
                        e.data,
                        RefVersao(e.id, e.versao),
                        RefVersao.ler(base),
                        ClassificacaoImpacto(classe),
                        e.solicitado_por,
                    )
                )
            except ValueError:
                achados.append(
                    f"histórico, linha {n}: impacto avaliado sem classificação legível — "
                    "o evento fica, a avaliação não conta para a varredura"
                )
    return eventos, avaliacoes


def _projeto_do_catalogo(linhas: Sequence[str], pasta: Path) -> Projeto | None:
    cab = {r["Campo"]: r["Valor"] for r in _ler_tabela(linhas, 0) if "Campo" in r}
    raiz = cab.get("Raiz da biblioteca", "").strip("`").strip("./")
    slug = (raiz or pasta.name).removeprefix("biblioteca-")
    try:
        criada = date.fromisoformat(cab.get("Criada em", ""))
        return Projeto(slug, cab.get("Projeto", ""), cab.get("Curador (GP)", ""), criada)
    except ValueError:
        return None


def importar(pasta: Path, projeto: Projeto | None = None) -> Importacao:
    """Reconstrói o acervo a partir de uma pasta `biblioteca-<slug>/`."""
    achados: list[str] = []
    soltos: list[str] = []
    arquivos: list[str] = []
    cat_path = pasta / "CATALOGO.md"
    cat = cat_path.read_text(encoding="utf-8").splitlines() if cat_path.exists() else []
    if not cat:
        achados.append("CATALOGO.md ausente — estado dos artefatos assumido Rascunho")
    projeto = projeto or _projeto_do_catalogo(cat, pasta)
    if projeto is None:
        raise ValueError(
            "cabeçalho do CATALOGO.md sem projeto, curador ou data de criação legíveis: "
            "informe o projeto para importar"
        )

    por_id: dict[str, list[Versao]] = defaultdict(list)
    aprovacoes: dict[str, dict[int, str]] = defaultdict(dict)
    for tema in Tema:
        pasta_tema = pasta / tema.value
        if not pasta_tema.is_dir():
            continue
        for arq in sorted(pasta_tema.glob("*.md")):
            rel = f"{tema.value}/{arq.name}"
            arquivos.append(rel)
            lido = ler_cabecalho(arq.read_text(encoding="utf-8"))
            if lido is None:
                soltos.append(rel)
                continue
            campos, conteudo = lido
            try:
                v = _versao_do_cabecalho(campos, conteudo, arq.name)
            except (ValueError, KeyError) as e:
                achados.append(f"{rel}: cabeçalho ilegível ({e}) — tratado como solto")
                soltos.append(rel)
                continue
            if v.tema is not tema:
                achados.append(f"{rel}: {v.id} é de {v.tema}, está em {tema}")
            por_id[v.id].append(v)
            _, _, aprovador = campos["Autor / Aprovador"].partition(" / ")
            if aprovador.strip() and aprovador.strip() != NADA:
                aprovacoes[v.id][v.numero] = aprovador.strip()
    soltos += [
        p.name for p in sorted(pasta.glob("*.md")) if p.name not in ("CATALOGO.md", "HISTORICO.md")
    ]

    registro = {r["ID"]: r for r in _tabela_da_secao(cat, "## 1.") if r.get("ID")}
    superadas = [r for r in _tabela_da_secao(cat, "## 2.") if r.get("ID")]
    caminhos_no_catalogo = {
        r.get("Caminho", "").strip("`") for r in [*registro.values(), *superadas]
    } - {""}
    for rel in arquivos:
        if rel not in soltos and rel not in caminhos_no_catalogo and cat:
            achados.append(f"{Verificacao.ORFAO.texto}: {rel}")
    for c in sorted(caminhos_no_catalogo - set(arquivos)):
        achados.append(f"{Verificacao.LINK_QUEBRADO.texto}: {c}")

    saidas = {
        r["ID"]: r
        for r in superadas
        if r.get("Substituída por") == ARQUIVADO
        or not r.get("Substituída por", "").startswith(r["ID"] + " ")
    }
    artefatos: dict[str, Artefato] = {}
    for id_, versoes in sorted(por_id.items()):
        versoes.sort(key=lambda x: x.numero)
        numeros = [x.numero for x in versoes]
        if numeros != list(range(numeros[0], numeros[0] + len(numeros))) or numeros[0] != 1:
            achados.append(f"{id_}: versões presentes {numeros} — há versão sem arquivo")
        if len({x.tipo for x in versoes}) > 1:
            achados.append(f"{id_}: tipo muda entre versões")
        estado, superado_por, saida_em, motivo = Estado.RASCUNHO, None, None, None
        if id_ in saidas:
            s = saidas[id_]
            arquivado = s["Substituída por"] == ARQUIVADO
            estado = Estado.ARQUIVADO if arquivado else Estado.SUPERADO
            if not arquivado:
                try:
                    superado_por = RefVersao.ler(s["Substituída por"])
                except ValueError:
                    achados.append(f"{id_}: 'Substituída por' ilegível — {s['Substituída por']}")
            saida_em = _data_ou_nada(s.get("Superada em", ""))
            motivo = s.get("Motivo da substituição", NADA)
            motivo = None if motivo in ("", NADA) else motivo
        elif id_ in registro:
            try:
                estado = Estado(registro[id_].get("Estado", ""))
            except ValueError:
                achados.append(
                    f"{id_}: estado '{registro[id_].get('Estado', '')}' fora da lista — "
                    "assumido Rascunho"
                )
            if registro[id_].get("v") != f"v{versoes[-1].numero}":
                achados.append(
                    f"{id_}: catálogo aponta {registro[id_]['v']}, a última no disco é "
                    f"v{versoes[-1].numero}"
                )
        elif cat:
            achados.append(f"{id_}: sem linha no catálogo — estado assumido Rascunho")
        artefatos[id_] = Artefato(
            id_,
            versoes[-1].tipo,
            tuple(versoes),
            estado,
            dict(aprovacoes[id_]),
            superado_por,
            saida_em,
            motivo,
        )

    linhas_pendencia = [*_tabela_da_secao(cat, "## 4."), *_tabela_da_secao(cat, "### 4.1")]
    por_numero: dict[int, Pendencia] = {}
    for linha in linhas_pendencia:
        p = _ler_pendencia(linha, achados)
        if p is None:
            continue
        if p.numero in por_numero:
            achados.append(f"pendência #{p.numero} repetida no catálogo — mantida a primeira")
            continue
        por_numero[p.numero] = p
    pendencias = list(por_numero.values())

    hist_path = pasta / "HISTORICO.md"
    eventos, avaliacoes = (
        _ler_eventos(hist_path.read_text(encoding="utf-8"), achados)
        if hist_path.exists()
        else ([], [])
    )
    if not hist_path.exists():
        achados.append("HISTORICO.md ausente — histórico do acervo começa vazio")

    acervo = Acervo(
        projeto=projeto,
        artefatos=artefatos,
        historico=tuple(eventos),
        avaliacoes=tuple(avaliacoes),
        pendencias=tuple(sorted(pendencias, key=lambda p: p.numero)),
    )
    return Importacao(acervo, tuple(achados), tuple(soltos), tuple(arquivos))


def _tabela_da_secao(linhas: Sequence[str], titulo: str) -> list[dict[str, str]]:
    i = _secao(linhas, titulo)
    return [] if i is None else _ler_tabela(linhas, i + 1)
