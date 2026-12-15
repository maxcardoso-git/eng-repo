"""Demonstração dos ritos no terminal, com os cenários de exemplo.

    uv run python -m prumo_motor.demo                        # Pedido fora da base, IA real
    uv run python -m prumo_motor.demo --rito abertura        # Abertura → G0
    uv run python -m prumo_motor.demo --rito assuncao        # Assunção → GA
    uv run python -m prumo_motor.demo --rito assuncao --gravado   # sem chave, sem rede, sem custo

A IA real precisa da chave do provedor no ambiente (ANTHROPIC_API_KEY, ou GEMINI_API_KEY com
PRUMO_IA_PROVEDOR=gemini). A biblioteca fica em memória e é exportada em
Markdown no fim, numa pasta temporária. A chave nunca é lida por este código: a SDK da Anthropic a
busca no ambiente.

Cada chamada à IA aparece no stderr enquanto roda (`→ nó … ok · 40 s`); resposta recusada pela
validação aparece com o motivo, antes da segunda tentativa. Se a IA ou a API falhar, o demo mostra o
motivo e oferece repetir só o passo que falhou: o que já foi feito fica no checkpoint e não é pago
de novo.
"""

from __future__ import annotations

import argparse
import sys
import tempfile
from collections.abc import Callable
from datetime import date
from functools import partial
from pathlib import Path
from typing import Any

import anthropic
from google.genai import errors as erros_genai

from prumo_motor.biblioteca.armazem import ArmazemMemoria
from prumo_motor.biblioteca.servico import Biblioteca
from prumo_motor.exemplos import ritos_de_entrada as entrada
from prumo_motor.exemplos import tela_exportacao as ex
from prumo_motor.grafos.entrada import RitoDeEntrada
from prumo_motor.grafos.pedido_fora_da_base import PedidoForaDaBase
from prumo_motor.grafos.rito import PortaDoRito, Situacao
from prumo_motor.ia.adaptador import IA, Evento, FalhaIA, IAIndisponivel, Motor
from prumo_motor.ia.gravado import MotorGravado
from prumo_motor.ia.provedor import ERROS_DA_API, criar_motor

GRAVACOES = {
    "pedido": ex.GRAVACOES,
    "abertura": entrada.GRAVACOES_ABERTURA,
    "assuncao": entrada.GRAVACOES_ASSUNCAO,
}

RITO_ID = "demo"

# O que vale repetir: a IA não entregou, ou a API não respondeu. Erro de programa não entra aqui.
FALHAS_REPETIVEIS: tuple[type[Exception], ...] = (FalhaIA, *ERROS_DA_API)


def _perguntar(texto: str) -> str:
    return input(f"{texto}: ").strip()


def _avisar(texto: str, fim: str = "\n") -> None:
    print(texto, end=fim, file=sys.stderr, flush=True)


def _curto(texto: str, limite: int = 300) -> str:
    texto = " ".join(texto.split())
    return texto if len(texto) <= limite else texto[: limite - 1] + "…"


def progresso(ev: Evento) -> None:
    """Mostra cada tentativa enquanto roda — sem isso, o terminal fica mudo por minutos."""
    if ev.fase == "inicio":
        _avisar(f"  → {ev.no}{f' (tentativa {ev.tentativa})' if ev.tentativa > 1 else ''} … ", "")
    elif ev.fase == "aceita":
        _avisar(f"ok · {ev.segundos:.0f} s")
    elif ev.fase == "recusada":
        _avisar(f"recusada pela validação · {ev.segundos:.0f} s")
        for problema in ev.problemas:
            _avisar(f"      ✗ {_curto(problema)}")
    else:
        _avisar(f"falhou · {ev.segundos:.0f} s ({_curto(' '.join(ev.problemas), 120)})")


def _descrever(erro: Exception) -> str:
    if isinstance(erro, FalhaIA):
        return f"A IA não entregou em {erro.no}: " + "; ".join(erro.problemas)
    if isinstance(erro, anthropic.APIStatusError):
        return f"A API da Anthropic respondeu {erro.status_code}: {erro.message}"
    if isinstance(erro, anthropic.APIConnectionError):
        return f"Sem resposta da API da Anthropic: {erro}"
    if isinstance(erro, erros_genai.APIError):
        return f"A API do Gemini respondeu {erro.code}: {erro.message}"
    return f"{type(erro).__name__}: {erro}"


def _passo(rito: PortaDoRito, fazer: Callable[[], Situacao]) -> Situacao:
    """Roda um passo do rito. Falhou a IA ou a API: mostra o motivo e oferece repetir só o nó que
    falhou."""
    while True:
        try:
            return fazer()
        except FALHAS_REPETIVEIS as erro:
            _avisar(f"\n✗ {_descrever(erro)}")
            if _perguntar("Repetir o passo que falhou? (s/N)").lower() not in {"s", "sim"}:
                _avisar("Parado. A biblioteca do demo fica só em memória: nada foi gravado.")
                raise SystemExit(1) from None
            fazer = partial(rito.repetir_passo, RITO_ID)


def _problemas(s: Situacao) -> None:
    for problema in (s.pergunta or {}).get("problemas", []):
        print(f"  ✗ {problema}")


def _decidir_pedido(s: Situacao) -> dict[str, str]:
    p = s.pergunta or {}
    _problemas(s)
    print(f"\n{p.get('pergunta')} Opções: {', '.join(p.get('opcoes', []))} ", end="")
    print(f"(recomendada: {p.get('recomendada')})")
    decisao = {
        "escolha": _perguntar("Escolha"),
        "quem": _perguntar("Quem decide (nome)"),
        "papel": _perguntar("Papel (ex.: patrocinador, CCB)"),
    }
    if decisao["escolha"].upper() != p.get("recomendada"):
        decisao["risco_aceito"] = _perguntar("Contrária à recomendação: risco aceito e reserva")
    return decisao


def _responder_entrada(s: Situacao) -> dict[str, Any]:
    p = s.pergunta or {}
    _problemas(s)
    if s.aguardando == "rito":
        print(f"\n{p.get('pergunta')} (hipótese: {p.get('hipotese')})")
        return {
            "escolha": _perguntar("Rito (abertura / assuncao)").lower(),
            "quem": _perguntar("Quem responde (nome)"),
            "justificativa": _perguntar("Por quê"),
        }
    print(f"\n{p.get('pergunta')}. Opções: {', '.join(p.get('opcoes', []))} ", end="")
    print(f"(recomendada: {p.get('recomendada')})")
    decisao: dict[str, Any] = {
        "escolha": _perguntar("Escolha").lower(),
        "quem": _perguntar("Quem decide (nome)"),
        "papel": _perguntar("Papel (ex.: patrocinador)"),
    }
    if "marco" in (p.get("pergunta") or ""):
        decisao["data_marco"] = _perguntar("Data do marco de assunção (AAAA-MM-DD)") or None
    if decisao["escolha"] != p.get("recomendada"):
        decisao["risco_aceito"] = _perguntar("Contrária à recomendação: risco aceito")
    return decisao


def _rodar_pedido(bib: Biblioteca, ia: IA) -> tuple[str, Situacao]:
    refs = ex.montar_projeto(bib)
    rito = PedidoForaDaBase(bib, ia)
    print(f"Pedido de {ex.SOLICITANTE}:\n> {ex.PEDIDO}\n")
    s = _passo(
        rito,
        partial(
            rito.iniciar,
            ex.SLUG,
            ex.PEDIDO,
            ex.SOLICITANTE,
            ex.contexto(refs),
            ex.ESTIMATIVA,
            rito_id=RITO_ID,
        ),
    )
    print(s.resposta)
    while s.aguardando == "decisao":
        s = _passo(rito, partial(rito.retomar, RITO_ID, _decidir_pedido(s)))
    return ex.SLUG, s


def _rodar_entrada(bib: Biblioteca, ia: IA, qual: str) -> tuple[str, Situacao]:
    cenario = entrada.ABERTURA if qual == "abertura" else entrada.ASSUNCAO
    cenario = entrada.para_hoje(cenario, bib.hoje())
    rito = RitoDeEntrada(bib, ia)
    print(f"Pedido de {cenario.solicitante}:\n> {cenario.pedido}\n")
    print("Fontes: " + "; ".join(f"{f.nome} ({f.precedencia})" for f in cenario.fontes) + "\n")
    s = _passo(rito, partial(rito.iniciar, cenario, RITO_ID))
    print(s.resposta)
    while s.aguardando in ("rito", "decisao"):
        s = _passo(rito, partial(rito.retomar, RITO_ID, _responder_entrada(s)))
        if s.aguardando:
            print("\n" + (s.resposta or ""))
    return cenario.projeto, s


def executar(motor: Motor, rito: str) -> int:
    """Roda um rito de ponta a ponta no terminal, com o motor dado."""
    print(f"IA: {motor.modelo} · hoje: {date.today()}\n")
    ia = IA(motor, observador=progresso)
    bib = Biblioteca(ArmazemMemoria())
    if rito == "pedido":
        slug, s = _rodar_pedido(bib, ia)
    else:
        slug, s = _rodar_entrada(bib, ia, rito)
    print("\n" + (s.resposta or ""))

    destino = bib.exportar(slug, Path(tempfile.mkdtemp(prefix="prumo-demo-")))
    print(f"\nBiblioteca exportada em: {destino}")
    for c in s.estado["chamadas"]:
        uso = c["uso"]
        print(
            f"  {c['no']:<20} {c['modelo']:<18} tentativas={c['tentativas']} "
            f"entrada={uso['tokens_entrada']} saída={uso['tokens_saida']} "
            f"cache={uso['tokens_cache_lidos']}"
        )
    return 0


def main(argv: list[str] | None = None) -> int:
    args = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    args.add_argument("--rito", choices=sorted(GRAVACOES), default="pedido")
    args.add_argument("--gravado", action="store_true", help="usar respostas gravadas de IA")
    opcoes = args.parse_args(argv)

    motor: Motor
    if opcoes.gravado:
        motor = MotorGravado(GRAVACOES[opcoes.rito])
    else:
        try:
            motor = criar_motor()
        except IAIndisponivel as e:
            _avisar(
                f"{e} (ou use --gravado).\n"
                "Ex.: export ANTHROPIC_API_KEY=...  — a chave não vai para arquivo nem para git."
            )
            return 2
        _avisar("Cada chamada ao modelo leva de segundos a alguns minutos; o progresso sai abaixo.")
    try:
        return executar(motor, opcoes.rito)
    except KeyboardInterrupt:
        _avisar("\nInterrompido. A biblioteca do demo fica só em memória: nada foi gravado.")
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
