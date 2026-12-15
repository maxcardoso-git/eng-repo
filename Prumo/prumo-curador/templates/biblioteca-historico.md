# Histórico da Biblioteca — [Projeto]

> Log cronológico do acervo, **somente acréscimo**. Nunca edite nem apague uma linha existente:
> correção se faz com uma linha nova de evento `CORRIGIDO`, apontando a anterior.
>
> Diferença para o `CATALOGO.md`: o catálogo responde **"o que existe hoje"**; o histórico responde
> **"o que aconteceu, quando e por quê"**. É esta a peça que uma auditoria pede quando pergunta
> "mostre a decisão que autorizou isto".

| Campo | Valor |
|---|---|
| Projeto | [Nome] |
| Início do log | [AAAA-MM-DD] |
| Última entrada | [AAAA-MM-DD] |

---

## Registro cronológico

<!-- Mais recente ao final. Uma linha por evento — não agrupe eventos do mesmo dia. -->

| Data | ID | v | Evento | Motivador | Documentos-base | Solicitado por | Gate |
|---|---|---|---|---|---|---|---|
| 2026-08-20 | INI-001 | v1 | CRIADO | Solicitação — abertura do projeto pelo patrocinador | FON-001 v1 | [nome] | G0 |
| 2026-09-12 | INI-001 | v2 | SUBSTITUÍDO | Decisão DEC-03 — escopo contratual alterado | FON-001 v1, AQU-002 v1 | [nome] | G0 |
| 2026-09-12 | INI-001 | v1 | SUPERADO | Substituído por INI-001 v2 | — | — | — |
| | | | | | | | |

**Eventos possíveis:**

| Evento | Quando usar |
|---|---|
| `CRIADO` | Primeira versão de um artefato entra na biblioteca |
| `REVISADO` | Nova versão do mesmo artefato (a anterior recebe `SUPERADO`) |
| `SUPERADO` | Versão deixou de ser a vigente |
| `APROVADO` | Mudança de estado para aprovado, com quem aprovou |
| `IMPORTADO` | Fonte externa catalogada em `99-fontes-externas/` |
| `MIGRADO` | Artefato pré-existente incorporado ao acervo (ver migração, §8 da reference) |
| `ARQUIVADO` | Sai de circulação sem substituto (escopo cancelado, fase encerrada) |
| `CORRIGIDO` | Correção de uma entrada anterior deste log — cite a data e o ID corrigidos |
| `IMPACTO AVALIADO` | Varredura de derivados após nova versão (ver catálogo §3.2) |
| `VARREDURA` | Checagem de saúde da biblioteca, com o resultado |

---

## Marcos do acervo

<!-- Fotografia em cada gate: quantos artefatos, quais lacunas. Serve para mostrar evolução da
governança ao PMO do cliente sem ele precisar ler o log inteiro. -->

| Data | Gate | Artefatos vigentes | Lacunas abertas | Saúde | Observação |
|---|---|---|---|---|---|
| | G0 | | | | |
| | G1 | | | | |
| | G1Q | | | | |
| | G3 | | | | |
| | G4 | | | | |

---

## Encerramento do acervo (G4)

- [ ] Todo artefato vigente está aprovado ou explicitamente arquivado.
- [ ] Nenhuma pendência do catálogo (§4) ficou sem encaminhamento.
- [ ] Fontes externas com ponteiro para sistema do cliente foram checadas — o acesso sobrevive ao
      fim do projeto? Se não, o conteúdo essencial foi transcrito.
- [ ] Biblioteca transferida ao destino combinado (repositório do cliente, PMO, EGP), com o
      catálogo como porta de entrada.
- [ ] Lições sobre o próprio acervo registradas (o que faltou catalogar e custou caro).

---

### Nota de Tailoring

Projeto curto: o histórico pode ser só a tabela cronológica — dispense "Marcos do acervo". Projeto
com auditoria externa, contrato regulado ou vários times alimentando o acervo: mantenha as três
seções, porque é aqui que se responde "quem incluiu isso, quando e sob qual autorização". Em time
pequeno, uma linha por evento leva segundos; reconstruir o histórico depois leva dias.
