"""Contexto dos nós de IA — montado a partir do próprio método, no mesmo commit.

O conhecimento em Markdown continua sendo a fonte (ARQUITETURA.md §3): a constituição e o
`SKILL.md` do agente viram o contexto estável da chamada. Mudou o método, mudou o que a IA lê —
sem cópia para manter em dia.

`PRUMO_METODO_DIR` aponta outra raiz (útil no contêiner da F8); sem ele, a raiz do repositório.
"""

from __future__ import annotations

import os
from functools import cache
from pathlib import Path

from prumo_motor.dominio.ritos import Agente


def raiz_do_metodo() -> Path:
    if d := os.environ.get("PRUMO_METODO_DIR"):
        return Path(d)
    return Path(__file__).resolve().parents[4]


PAPEL_DO_NO = """\
Você é um nó de IA dentro do motor do Prumo, o escritório de projetos descrito abaixo. O fluxo do
rito é código: quem decide o próximo passo, calcula números e publica na biblioteca é o motor. O seu
papel é só a tarefa pedida, no formato pedido. Regras que valem para toda resposta:

- Fato só com fonte (Art. 1). Ao afirmar que algo está num documento, cite o trecho literal — o
  motor confere se o trecho existe e descarta o que não existir.
- Não invente número, data, nome nem decisão (Art. 9). Se o dado não está no material, diga isso.
- Você propõe; quem tem alçada decide (Art. 2). Não escreva como se a decisão estivesse tomada.
- Causa operacional, nunca pessoa (Art. 10).
- Escreva em português do Brasil, frases curtas, sem jargão desnecessário.
"""


@cache
def contexto_do_agente(agente: Agente) -> str:
    raiz = raiz_do_metodo()
    constituicao = (raiz / "CONSTITUICAO.md").read_text(encoding="utf-8")
    protocolo = (raiz / agente.value / "SKILL.md").read_text(encoding="utf-8")
    return (
        f"{PAPEL_DO_NO}\n"
        f'<constituicao arquivo="CONSTITUICAO.md">\n{constituicao}\n</constituicao>\n\n'
        f'<protocolo agente="{agente.value}" arquivo="{agente.value}/SKILL.md">\n'
        f"{protocolo}\n</protocolo>\n"
    )
