# Novidades 1.2.0 — assumir projeto que já está em operação

> **Em uma frase:** o Prumo passa a entrar em projeto que já roda **sem inventar o passado** — e diz,
> logo na primeira resposta, exatamente o que dá e o que não dá para gerenciar com o que existe.

**Se você só gerencia projetos que nascem do zero, nada muda para você.** Pule para
[O que não mudou](#o-que-nao-mudou) e confira: é literalmente nada.

---

## 1. Quando isso te serve

Você assumiu um projeto que já corre há meses. Não há termo de abertura, não há linha de base, ninguém
sabe dizer o que já foi gasto, e o histórico de decisões está espalhado em conversas que não foram
registradas. O que existe é pouco: **um contrato assinado, um plano de ação, alguns e-mails**.

Até a 1.1.0, pedir governança nesse cenário produzia um resultado ruim de um jeito específico: o Prumo
tratava "não existe constituição de projeto neste diretório" como "o projeto ainda não começou", rodava o
rito de **Abertura** e emitia um **termo de abertura datado de hoje para um projeto que começou em março**.

Isso é fato sem fonte — o Art. 1 proíbe, e o framework estava sendo enganado pelo próprio gatilho.

## 2. O que mudou

Existe agora o rito de **Assunção**, que fecha no gate **GA**. Ele não substitui a Abertura: é uma entrada
paralela, e **o escritório escolhe qual usar olhando a evidência no diretório, não o que você disse**.

```
   projeto novo ─────────► ABERTURA ──► G0        (idêntico ao que sempre foi)

   projeto em curso ─────► ASSUNÇÃO ──► GA ──► entra no ciclo onde ele está:
                                               G1Q · G2 · G3 · G4
```

## 3. Como usar

```
prumo-orquestrador — assumir projeto em operação: Portabilidade B2B.
Fontes em ./fontes/
```

Não precisa decorar a frase. Se você simplesmente disser que precisa gerenciar um projeto que já roda, o
orquestrador reconhece e roteia.

### O que acontece no primeiro turno

**Primeiro ele confere o diretório.** Dizer que tem não é ter:

```
Conferi o diretório antes de responder:
  ✓ contrato-portabilidade-b2b-assinado.pdf   12 páginas · 2026-03-14 · li
  ✓ plano-de-acao-v3.xlsx                     lido · 41 linhas de ação
  ✗ e-mails de alinhamento                    NÃO ENCONTRADOS no diretório
```

**Depois ele te diz o que dá para operar** — o *mapa de operabilidade*, um artefato datado e catalogado:

```
MAPA DE OPERABILIDADE — Portabilidade B2B · marco proposto: 2026-09-11

  🟢 curador, iniciação, custos (para frente), gates (GA)
  🟡 riscos       — T deriva do teto contratual; o apetite é DECISÃO sua, não dado
     planejamento — escopo vem do plano de ação; capacidade, não
     qualificação — depende dos responsáveis que os e-mails nomearem
  🔴 controle     — sem período fechado pós-marco, o status É "sem medição"
```

**E o que não dá** — o *inventário do não-sabido*, cada linha com dono, prazo e a consequência de seguir
sem ela:

```
INVENTÁRIO DO NÃO-SABIDO                     dono          prazo   consequência
  Consumo financeiro até o marco             <financeiro>  <data>  sem isso, nada de IDC
  Aceite formal das entregas em produção     <cliente>     <data>  retrabalho não coberto
  Saldo de reserva                           <financeiro>  <data>  exposição sem cobertura conhecida
```

**Tudo isso no mesmo turno.** Ele não espera você responder nada para começar a trabalhar.

## 4. O que você recebe

| Artefato | Para que serve |
|---|---|
| **Mapa de operabilidade** | Diz, agente a agente, o que já é gerenciável e o que está travado — e o que destrava cada 🔴 |
| **Inventário do não-sabido** | A lista do que não foi possível reconstruir, com dono e prazo. É cobrada a cada ciclo enquanto estiver aberta |
| **Termo de assunção** | O mandato **vigente** — contrato de hoje, alçada de hoje. Não é um termo de abertura retroativo |
| **Linha de base de partida** | A referência para medir **daqui para frente**, ancorada em uma data que o patrocinador aprova |
| **Biblioteca catalogada** | Contrato, plano e e-mails viram fontes com ID, data e linhagem |
| **Recomendação de GA** | Assumir · assumir com ressalvas · não assumir sem \<condição nomeada\> |

## 5. O que ele **não** te dá — e por que isso é a parte boa

| Você vai querer | Ele responde |
|---|---|
| "Qual o IDC do projeto?" | Só a partir do marco, e só depois de 3 períodos fechados. Antes disso é ruído com cara de número |
| "Quanto já gastamos?" | Só com fonte. Sem extrato rastreável, vai para o inventário — **não é estimado** |
| "Qual o percentual de avanço?" | Exige orçamento total rastreável. Sem ele: burn do remanescente e escopo aceito |
| "Monta o termo de abertura" | Termo de **assunção**. Um termo de abertura datado de hoje para um projeto de março é fato sem fonte |
| "Estamos atrasados contra o plano?" | Não existe plano original rastreável. Isso é um **achado com dono e prazo**, não um silêncio |
| "Reconstrói o business case para eu ter contra o que medir" | Não. Reconstruir business case retroativo é inventar a régua depois da corrida (Art. 9) |

Nenhuma dessas recusas é preguiça. Cada uma vira uma linha do inventário com dono e prazo — e o que
destrava está escrito ao lado.

## 6. As regras que passam a valer

**Dizer que tem não é ter.** O escritório localiza e **lê** o arquivo antes de citá-lo como fonte. Existir
não basta: citar "o contrato" sem extrair dele valor, vigência e partes é apresentar capa como conteúdo. E
ser o vigente não se presume — sem aditivo localizado, a frase é *"é o vigente, não localizei aditivo no
diretório"*, marcada `[A VALIDAR]`.

**O rito se escolhe por evidência, nunca por declaração.** O critério é objetivo: existe **fato de
execução** no diretório — entrega em produção, time alocado com custo incorrido, aceite emitido ou aditivo
assinado? Contrato assinado com início futuro é **projeto novo**, e segue a Abertura normalmente.
Se o que você disse contradiz a fonte, ele **expõe a contradição e pergunta** — não escolhe em silêncio.

**Fonte que você declarou e não está lá bloqueia o ramo que depende dela.** É diferente de lacuna: lacuna
é dado que nunca existiu, e o trabalho segue. Fonte declarada e não localizada é dado que existe e não
está aqui — trabalhar sobre ela produziria artefato que será refeito, ou que contradiz o documento real.
Ele avisa onde procurou, o que ficou travado, onde colocar o arquivo — e segue com o resto.

**Lacuna nunca para o trabalho.** Continua valendo a regra de sempre: *🔴 nunca significa parar de
trabalhar*. Falta de dado adia precisão, não adia trabalho.

**O interrogatório é assertivo, e cada pergunta diz o que destrava.** Não é questionário no lugar de
trabalho — vem junto com a entrega, e é formulado como lista de preços: quem responde vê o que ganha,
quem não responde vê o que perde.

## 7. O que só você decide

Três coisas não têm resposta em documento nenhum, e o escritório não as assume por você:

| Decisão | Por quê |
|---|---|
| **A data do marco de assunção** | É decisão do patrocinador e vai para ata. O escritório propõe e mostra o que ela implica |
| **O apetite ao risco** | É postura, não dado. Sem ela as escalas de impacto não existem, e inventá-la é inventar o critério de bloqueio |
| **O veredito do GA** | O escritório recomenda; quem tem alçada decide |

<a id="o-que-nao-mudou"></a>

## 8. O que **não** mudou

- **Projeto novo segue idêntico.** Mesma Abertura, mesmo G0, mesma sequência, mesmos artefatos. Nenhuma
  regra existente foi reescrita — tudo o que entrou é arquivo novo ou cláusula que só dispara havendo
  marco de assunção.
- **A constituição não mudou.** Os dez artigos estão intactos, palavra por palavra.
- **Nenhum limiar novo.** Os defaults continuam os mesmos; nada de "limiar de projeto assumido".
- **Nenhum agente novo.** Continuam sendo dez.
- **O G0 não foi tocado** — e o gate GA existe exatamente por isso. Se o projeto assumido passasse pelo G0,
  seis dos oito itens seriam marcados como não rastreáveis e o G0 passaria a aprovar com ressalvas sempre,
  perdendo o valor para os projetos que nascem certos.

## 9. Vocabulário novo

| Termo | O que é |
|---|---|
| **Marco de assunção** | A data a partir da qual o escritório responde pelo projeto. Decisão do patrocinador, registrada em ata |
| **Linha de base de partida** | A referência de escopo e custo criada nesse marco. **Não é rebaseline:** não afirma nada sobre o período anterior, e nada foi replanejado |
| **Inventário do não-sabido** | O que não foi possível reconstruir, com dono, prazo e a consequência de seguir sem |
| **Mapa de operabilidade** | O que cada agente consegue fazer com as fontes que existem hoje |
| **Gate GA** | O portão da assunção. Responde *"podemos assumir a gestão a partir de hoje — e com o quê, exatamente?"* |
| `[ANTERIOR AO MARCO DE ASSUNÇÃO]` | Período que o escritório não cobre e sobre o qual não afirma nada |
| `[NÃO RECONSTITUÍVEL — decisão <GOV-xxx>]` | Pendência encerrada por decisão registrada, não por desistência silenciosa |
| `[DECLARADO — NÃO VERIFICADO]` | Afirmado por uma pessoa, sem arquivo conferido |

## 10. Onde se aprofundar

| Quer saber | Vá em |
|---|---|
| O rito etapa a etapa, e onde a GA desemboca | `docs/manual-04-ritos-e-gates.md` |
| O cenário completo, com o diálogo inteiro | `docs/manual-05-playbook.md` |
| O checklist do gate GA, item a item | `prumo-gates/references/gates-de-validacao.md` |
| O que pode e não pode ser calculado sem histórico | `prumo-custos/references/controle-custos-e-desenvolvimento.md` |
| A lista seca do que mudou nesta versão | `CHANGELOG.md` |
