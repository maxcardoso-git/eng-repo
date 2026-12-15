# Fluxo Vargas — PMBOK 6 como mapa operacional

**Convenção de citação:** `[P6] 7.4` = processo do PMBOK 6 (este arquivo). `[P7] §2.3` = seção do PMBOK 7. O número sozinho é ambíguo — `4.6` existe nos dois.

O PMBOK® 7 é baseado em **princípios e domínios**. O cliente/PMO ainda pergunta pelos **49 processos** da 6ª edição. O fluxo de Ricardo Viana Vargas (PMBOK Guide 6ª ed., PT) é o mapa visual: grupos de processo × áreas de conhecimento, com entradas, ferramentas/técnicas e saídas.

Use este arquivo para **localizar o processo certo** e o artefato/gate. Não copie o PDF inteiro na resposta; cite o código do processo (ex. 7.4 Controlar os Custos).

## Cinco grupos de processo

```
INICIAÇÃO → PLANEJAMENTO → EXECUÇÃO
                 ↑              ↓
         MONITORAMENTO E CONTROLE
                 ↓
            ENCERRAMENTO
```

Monitoramento e controle **atravessa** planejamento e execução — não é fase tardia.

| Grupo | Integração (âncora) | Papel do Gerente de Projeto |
|---|---|---|
| Iniciação | 4.1 Desenvolver o Termo de Abertura | Autorizar; registrar premissas |
| Planejamento | 4.2 Desenvolver o Plano de Gerenciamento | Integrar linhas de base; **custo e riscos no mesmo plano** |
| Execução | 4.3 Orientar e Gerenciar o Trabalho; 4.4 Conhecimento | Entregas + dados de desempenho; questões |
| Monitorar e controlar | 4.5 Monitorar e Controlar o Trabalho; 4.6 Controle integrado de mudanças | Desvio vs. linha de base; CCB |
| Encerramento | 4.7 Encerrar o Projeto ou Fase | Transição, relatório final, APO |

## Áreas de conhecimento mais usadas nesta skill

Prioridade desta skill: **Custos (7.x)** e **Riscos (11.x)**, depois Escopo, Cronograma, Integração.

| Área | Processos-chave (Vargas) | Artefato desta skill |
|---|---|---|
| Integração | 4.1–4.7 | Termo, PGP, log de mudanças, relatório final |
| Escopo | 5.1–5.6 (incl. 5.5 Validar o Escopo, 5.6 Controlar o Escopo) | EAP, aceite de entrega |
| Cronograma | 6.1–6.6 | `prumo-planejamento/templates/linha-base-cronograma.md`; marcos e caminho crítico (IDP degenera no fim) |
| **Custos** | **7.1 Planejar; 7.2 Estimar; 7.3 Determinar o Orçamento; 7.4 Controlar os Custos** | Linha de base + EVM |
| Qualidade | 8.1–8.3 (**8.3 verifica a entrega**; 8.2 é garantia de processo) | Critério de aceite / DoD |
| Recursos | 9.x | Capacidade vs. custo de acelerar |
| Comunicações | 10.1–10.3 | Plano de comunicações, status |
| **Riscos** | **11.1–11.7** | Plano, registro, matriz P×I, relatório de riscos |
| Aquisições | 12.1–12.3 | `prumo-custos/templates/aquisicoes-e-fazer-ou-comprar.md` (TCO, aditivo, pleito) |
| Partes interessadas | 13.1–13.3 | Registro + engajamento |

## Tradução rápida: ritual ágil → processo Vargas

| O squad já faz | Processo equivalente | Gate |
|---|---|---|
| Kickoff / inception | 4.1, 13.1, 11.2 | G0 |
| Planning de release | 4.2, 5.4 EAP, 7.2–7.3, 11.1–11.5 | G1 |
| Sprint / build | 4.3; 8.2 Gerenciar a Qualidade (garantia de processo) | G2 |
| Review / aceite da US | **8.3 Controlar a Qualidade → 5.5 Validar o Escopo** | G2 |
| Daily + métricas | 4.5, 6.6, **7.4**, **11.7** | G3 |
| Change no backlog que mexe linha de base | 4.6 Controle integrado de mudanças | G3 |
| Retro | 4.4 Conhecimento; lições | G2/G4 |
| Handover / go-live | 4.7 | G4 |
| Encerramento de contrato/fornecedor | 12.3 Controlar as Aquisições | G4 |

## Como usar entradas / ferramentas / saídas

Ao gerar um artefato, o esqueleto PMI é:

1. **Entradas** — o que precisa existir (não inventar). Ex.: Controlar os Custos exige plano, documentos, dados de desempenho, APO.
2. **Ferramentas** — opinião especializada, análise de dados (EVM), reuniões, SIGP.
3. **Saídas** — informações de desempenho, previsões, solicitações de mudança, atualizações do plano.

Se uma entrada crítica falta (ex. não há linha de base de custo), o gate é **segurar** e criar a entrada — não “controlar” no vazio.

## Ligação com PMBOK 7

| Vargas (processo) | Domínio PMBOK 7 | Princípio |
|---|---|---|
| 7.2–7.4 | Planejamento + Medição + Trabalho | Administração diligente; enfoque no valor |
| 11.1–11.7 | Incerteza | Otimizar respostas aos riscos |
| 5.5 Validar escopo | Entrega | Qualidade embutida |
| 4.6 Mudanças | Trabalho + Planejamento | Aceitar a mudança para o estado futuro |
| 4.2 Tailoring do PGP | Abordagem de desenvolvimento | Adaptação ao contexto |
