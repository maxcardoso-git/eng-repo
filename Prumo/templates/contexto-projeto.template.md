# Template — `contexto-projeto.md`

> Copiar para a raiz do projeto como `contexto-projeto.md`. Gerado no **rito de Abertura**.
> Não versionar no repositório do framework: contém dado de cliente.
>
> **Diferença para a constituição do projeto:** a constituição diz **o que vale** (mandato e
> limiares); o contexto diz **onde as coisas estão e com quem se fala**. Um agente sem contexto
> acerta o método e erra o interlocutor.

```markdown
# Contexto do Projeto — [PROJETO] ([CLIENTE])

> Atualizado em [AAAA-MM-DD]. Classificação: [Interno / Confidencial — cliente / Restrito]

## 1. O projeto em cinco linhas
[Problema, para quem, o que muda quando estiver pronto, prazo-alvo, quem paga.]

## 2. Biblioteca
| Item | Valor |
|---|---|
| Raiz da biblioteca | `./biblioteca-<slug>/` |
| Catálogo | `biblioteca-<slug>/CATALOGO.md` |
| Curador | |
| Repositório de destino no encerramento | |

## 3. Quem é quem
| Nome | Papel | Organização | Decide / contribui em | Canal | Cadência |
|---|---|---|---|---|---|

> Detalhe de poder, interesse e engajamento fica no registro de partes interessadas —
> **não aqui**, porque este arquivo circula.

## 4. Times e fornecedores
| Time / fornecedor | Responsável | O que entrega | Lead time típico | Como aciona |
|---|---|---|---|---|
| Arquitetura | | | | |
| Aplicações impactadas | | | | |
| Plataforma / APIs | | | | |
| Dados | | | | |
| Segurança | | | | |
| Operação / suporte | | | | |
| Fábrica de testes | | | | |
| Fornecedores externos | | | | |

> **Lead time é campo de risco, não de curiosidade.** Time crítico sem lead time conhecido é
> dependência não gerenciada.

## 5. Sistemas e ambientes
| Sistema / componente | Dono técnico | Legado? | Ambientes disponíveis | Observação |
|---|---|---|---|---|

## 6. Onde ficam as fontes da verdade
| Fonte | Onde está | Quem dá acesso | Catalogada como |
|---|---|---|---|
| Contrato e aditivos | | | `FON-xxx` |
| Atas de comitê | | | |
| Backlog / board | | | |
| Dados de custo (horas, notas) | | | |
| Dados de fluxo (lead time, throughput) | | | |
| Repositório de código | | | |

> Fonte que o escritório não consegue localizar **não sustenta fato** (Art. 1). Fonte de acesso
> perecível — sistema do cliente, repositório restrito — precisa de resumo transcrito antes do G4.

## 7. Calendário e janelas
| Item | Valor |
|---|---|
| Dias úteis / feriados relevantes | |
| Janelas de indisponibilidade | |
| Congelamento de produção | |
| Comitês fixos | |

## 8. Glossário do domínio
| Termo do cliente | O que significa aqui | Cuidado |
|---|---|---|
| [ex.: "concluído"] | | [ex.: para o cliente é "em produção e validado"; para o squad é "codado"] |

> **A seção que mais evita retrabalho.** Ambiguidade conceitual é causa-raiz frequente de drift:
> os dois lados usam a mesma palavra com significados diferentes e só descobrem na homologação.

## 9. Restrições operacionais do dia a dia
[Fuso, idioma dos artefatos, ferramenta de gestão obrigatória do cliente, formato de status
exigido, exigências de compliance para circulação de documento.]
```

---

### Nota de preenchimento

**Projeto pequeno:** seções 1, 2, 3, 6 e 8 bastam.
**Nunca dispense a 6 (fontes) nem a 8 (glossário)** — a primeira é o que torna o Art. 1 exequível;
a segunda é o que evita a discussão de escopo que ninguém sabe que está tendo.

Este arquivo é **vivo**: time que muda, fonte que muda de lugar e termo que ganha definição nova
entram aqui no mesmo dia. Contexto desatualizado faz o escritório acionar a pessoa errada com
total convicção.
