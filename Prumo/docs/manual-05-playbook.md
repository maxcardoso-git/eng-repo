# Manual 05 — Playbook

> Cenário → o que fazer → o que esperar. Para quem vai operar pela primeira vez, ou consultar no
> meio de uma reunião.

---

## 1. A interface, em 20 segundos

Toda resposta do escritório tem a mesma forma:

```
ABERTURA   pedido / necessidade / dor · agente ou rito · suficiência 🟢🟡🔴
           bloqueantes (máx. 5, com hipótese ao lado) · o que vai assumir
CORPO      o trabalho — números com fórmula e fonte, achados com encaminhamento
FECHO      a decisão que você precisa tomar
           Biblioteca: ✓ cabeçalho ✓ catálogo ✓ histórico ✓ derivados
```

Se a abertura não aparecer, algo saiu do padrão — peça a declaração de suficiência.

---

## 2. Primeira vez em um projeto

**Você diz:** `prumo-orquestrador — projeto novo: <nome>. Segue o briefing/contrato.`

**O que acontece:** rito de **Abertura**. O curador cria a biblioteca (ou migra o que existir), a
iniciação extrai mandato e alçada, riscos define apetite e limite, custos monta o teto, e os gates
fecham no G0.

**O que você recebe:** `constituicao-projeto.md`, `contexto-projeto.md`, biblioteca com catálogo,
kickoff `.md`, riscos iniciais, teto, e a recomendação de G0 com a decisão pedida.

**O que ele vai te perguntar** (no máximo cinco, com hipótese ao lado): patrocinador, alçada,
ordem de grandeza do custo, quem responde por negócio/técnico/testes, e o que está explicitamente
fora do escopo.

> **Se o material estiver incompleto**, ele não para. Entrega o esqueleto com as lacunas nomeadas,
> com dono e prazo. `[SEM ALÇADA FORMALIZADA]` é um achado de G0, não um bloqueio.

---

## 2.1 Primeira vez em um projeto **que já está rodando**

**Você diz:** `prumo-orquestrador — assumir projeto em operação: <nome>. Fontes em <caminho>.`

**O que acontece:** rito de **Assunção**, não de Abertura. Antes de qualquer coisa ele **confere o
diretório** — dizer que tem um contrato não é ter. O curador cria a biblioteca e cataloga o que foi
localizado **e lido**; a iniciação publica o **mapa de operabilidade** e reconstrói o mandato **vigente**
(contrato de hoje, alçada de hoje) num **termo de assunção**; riscos nomeia o que você está herdando;
custos fixa a **linha de base de partida**; e os gates fecham na **GA**.

**O que você recebe:** `constituicao-projeto.md` com o **marco de assunção** em A.0, `contexto-projeto.md`,
biblioteca catalogada, o mapa de operabilidade 🟢🟡🔴 por agente, o **inventário do não-sabido** com dono e
prazo por item, a linha de base de partida e a recomendação de GA.

**O que ele te pergunta** — cada pergunta dizendo o que ela destrava: aditivos ao contrato · extrato de
consumo financeiro · entregas com aceite formal · alçada de hoje · saldo de reserva · responsáveis
nomeados · backlog e capacidade. **Ele não espera resposta para trabalhar:** segue com as hipóteses
marcadas `[A VALIDAR]` e entrega no mesmo turno.

**O que ele NÃO vai te dar, e é de propósito:**

| Você vai querer | Ele responde |
|---|---|
| IDC do projeto | Só a partir do marco, e só depois de 3 períodos. Antes disso é ruído com cara de número |
| "Quanto já gastamos?" | Só com fonte. Sem extrato rastreável, vai para o inventário — não é estimado |
| Percentual de avanço do projeto | Exige orçamento total rastreável. Sem ele: burn do remanescente e escopo aceito |
| Termo de abertura | Termo de **assunção**. Um termo de abertura datado de hoje para um projeto de março é fato sem fonte |
| "Estamos atrasados contra o plano?" | Não há plano original rastreável. Isso é achado com dono e prazo — não silêncio |

> **O marco de assunção é decisão do patrocinador, não do escritório** (Art. 2). O escritório propõe a
> data e mostra o que ela implica; quem assina é quem responde.

> **Projeto que ainda não começou é projeto novo.** Contrato assinado com início futuro vai para a
> **Abertura**, mesmo que já esteja assinado. A Assunção exige um fato de execução com fonte — e, se o
> que você disser contradisser o contrato, ele mostra as duas coisas e pergunta, em vez de escolher
> sozinho.

---

## 3. Cenários frequentes

### "Só mais essa tela" — o pedido extra
**Você diz:** `prumo-custos — pediram <X>. Estimativa do time: <Y>h.`
**Recebe:** classificação (linha de base / contingência / mudança), 🟢🟡🔴, efeito no ENT, riscos
criados, e **alternativas** — trocar por escopo equivalente, adiar, aditivo, ou workaround.
**Nunca recebe:** só um "não".

### "Quando fica pronto?"
**Você diz:** `prumo-controle — quando entregamos <X>?`
**Recebe:** faixa com percentil ("em até N semanas em 85% dos casos"), com a checagem de
estabilidade do processo. Sem histórico comparável, recebe isso dito explicitamente — não um
palpite.

### "O comitê é quinta"
**Você diz:** `prumo-orquestrador — ciclo de controle do período <X>.`
**Recebe:** rito de **Ciclo**: status, custo com fórmula declarada, riscos reavaliados, varredura
do acervo, G3 e a decisão pedida.

### "Está tudo atrasado e ninguém sabe por quê"
**Você diz:** `prumo-resolucao — <descreva o sintoma>.`
**Recebe:** enquadramento **com reenquadramento alternativo**, causas separadas de sintomas, no
máximo duas frentes priorizadas, efeito mensurável com data de reavaliação, e os encaminhamentos.

### "Precisamos trocar o gateway" — pedido com solução dentro
**O que acontece:** o escritório trata a solução como **hipótese**, não escopo, e vai para
`prumo-resolucao` antes de estimar. Se você mantiver o pedido, ele estima — mas com o alerta
registrado.

### "Podemos começar a desenvolver?"
**Você diz:** `prumo-orquestrador — rito de qualificação para <X>.`
**Recebe:** pacote qualificado, rastreabilidade Visão → RF/RNF → RT → componente → teste → item,
linhas de base integradas, e a recomendação de G1Q.
**Atenção:** o escritório **não escreve** as especificações. Ele monta os formulários, convoca os
responsáveis e cobra. Autor e aprovador têm nome, e nenhum dos dois é o escritório.

### "Encerrar o projeto"
**Você diz:** `prumo-orquestrador — encerramento.`
**Recebe:** aceites conferidos, custo real vs. ONT, **revisão de benefício contra o business
case**, residual com dono, lições, acervo transferido, G4.

---

## 4. O que o escritório vai te confrontar

Não é atrito: é o trabalho. Espere ouvir:

| Você diz | Ele responde |
|---|---|
| "O custo é R$ X" | Qual a fonte? Sem ela, é premissa |
| "Entregamos em novembro" | Contra qual linha de base ou histórico? |
| "Todo mundo concordou" | Tem ata? Sem ata, é verbal |
| "O prazo, o escopo e o custo são fixos" | A restrição é impossível — qual das três cede? |
| "É só uma telinha" | Classifico o custo antes de discutir esforço |
| "Escreve a especificação técnica" | Monto o formulário; o autor é arquitetura |
| "Faz um cronograma" | Faço — mas o que você precisa é saber se a data se sustenta. Quer os dois? |
| "O projeto já roda há 8 meses, monta a governança" | Assumo a partir de uma data que você aprova. Não reconstruo o que não tem fonte — eu listo |
| "Tenho o contrato aqui" | Onde? Localizo e leio. Afirmação de que existe não é fonte |

E, sempre: **ele entrega o que você pediu mesmo assim**, se você mantiver. O alerta é dele; a
decisão é sua.

---

## 5. Quando discordar do escritório

Discordar é previsto. O protocolo é simples e tem um fim:

1. Ele registra sua decisão com nome, data, risco aceito e reserva afetada.
2. Ele **não repete o argumento** no gate seguinte.
3. O trabalho segue.

Isso é deliberado: escritório que reabre a mesma discussão a cada comitê para de ser ouvido — e aí
perde também as discussões que importam.

---

## 6. Erros de uso mais comuns

| Erro | Consequência | Faça em vez disso |
|---|---|---|
| Pedir "gera todos os documentos" | Pasta que ninguém lê | Peça **um** artefato; ele confirma qual |
| Guardar artefato fora da biblioteca | Some do catálogo, some da governança | Deixe ele publicar |
| Pular a Abertura e ir direto ao trabalho | Sem mandato, alçada nem limiar — tudo vira default não declarado | Rode a Abertura, mesmo que curta |
| Rodar a Abertura em projeto que já está em operação | Termo de abertura falso e constituição que aparenta cobrir o passado | Peça o rito de **Assunção** |
| Dizer que tem um documento sem colocá-lo no diretório | O que depende dele fica bloqueado, e você descobre tarde | Ponha o arquivo onde ele pediu |
| Perguntar direto ao agente errado | Resposta rasa | Na dúvida, `prumo-orquestrador` |
| Tratar recomendação como decisão | A decisão fica sem dono registrado | Diga quem decidiu; ele registra |
| Pedir só o número, sem contexto | Número sem fórmula não é número | Aceite a fórmula junto; é o que o defende depois |

---

## 7. Ritmo sugerido

```
uma vez        ABERTURA          → G0
uma vez        QUALIFICAÇÃO      → G1Q
por cadência   CICLO             → G3       ← aqui vive o dia a dia
quando surgir  PEDIDO FORA DA BASE / INCIDENTE
uma vez        ENCERRAMENTO      → G4
```

O **ciclo de controle** é o que sustenta o resto. É nele que a varredura do acervo acontece, que a
tendência de três períodos se forma e que pleito e aditivo são revisados a tempo. Um projeto que
só aciona o escritório nas crises tem governança de crise.

---

## 8. Referência rápida de acionamento

| Frase | Agente |
|---|---|
| "demanda nova", "monta o kickoff", "quem aprova o quê" | `prumo-iniciacao` |
| "assumir projeto em operação", "herdei este projeto" | `prumo-orquestrador` → rito de Assunção |
| "prontos para desenvolver?", "levanta os impactos" | `prumo-qualificacao` |
| "EAP", "cronograma", "RACI", "caminho crítico" | `prumo-planejamento` |
| "cabe no budget?", "IDC", "aditivo", "só mais essa tela" | `prumo-custos` |
| "quais os riscos", "quanto de reserva", "o risco aconteceu" | `prumo-riscos` |
| "status", "quando fica pronto", "isso é mudança?" | `prumo-controle` |
| "podemos avançar?", "aceita a entrega", "encerrar" | `prumo-gates` |
| "está dando errado", "por que isso acontece" | `prumo-resolucao` |
| "onde está X", "organiza o acervo", "qual a versão vigente" | `prumo-curador` |
| qualquer dúvida | `prumo-orquestrador` |
