# Recupera+ | Contexto de mudanças para o desenvolvimento (v1.0, 09/12/2026)

Para a Sarah colocar no repositório (sugestão: `docs/10-contexto-mudancas-2026-12.md`) e apontar ao Claude Code.
Reúne o que mudou no desenho entre 30/11 e 09/12, depois da explicação do fluxo pela Vivo (30/11) e da revisão do
material. Referência visual: "Recupera+ POC - Da análise à ação - gatilhos, agentes e pilotos - v2.21", anexo
"clique a clique" (slides 19 a 34).

Regra geral: o que está aqui prevalece sobre versões anteriores do material de gatilhos. Onde este documento não
fala nada, vale o que já está no kit (`docs/` 01 a 09).

## 0. Decisão pendente (Rafael), não implementar antes da resposta

O adendo de 17/11 (`docs/08-bases-aura-toolbox.md`, seção 3) manda gravar telefone e e-mail só como hash
(`Normalizador.pseudonimo`) e não carregar nome nem endereço. Depois disso ficou definido que a POC trabalha com os
dados da Vivo, dentro do contrato, e que a chave de cliente é o CPF. Falta decidir:

- **Manter o hash** como está: G1.2 e os lotes do agente saem só com o identificador da ordem; quem executa na Vivo
  busca o contato no sistema dela.
- **Carregar em claro** telefone, e-mail e CPF: os lotes saem com o contato; exige rever V6, o importador da Aura e a
  seção 3 do adendo.

Até a resposta, não alterar a pseudonimização.

## 1. O que mudou de regra

| Item | Antes | Agora |
|---|---|---|
| Chave de cliente | "identificador a definir", pseudonimizado | CPF. Chave entre bases continua sendo a ordem; a Aura liga pela ordem e pelo telefone |
| Total de indicadores | 39 | 40: 24 principais (8 por frente) e 16 adicionais (A1, A3, A4, A5; B1 a B7; C1 a C5). A2 continua fora |
| Texto produzido pelo agente | "mensagem" | Sempre "rascunho". O agente não produz texto final de envio; a Aura usa templates da Vivo |
| Nome da base principal na interface | "BI" | "Base por ordem" |
| Disparo | simulado | Continua simulado: registra lote, responsável, data e ordens. Nenhuma escrita em sistema da Vivo |

## 2. Gatilhos: os seis que mudaram

A Vivo explicou em 30/11 que: (a) o PAP só é despachado com agendamento; (b) sem resposta, a ordem segue para visita
surpresa, como último recurso; (c) depois de um insucesso não finalizador, a Aura abre nova jornada e o cliente pode
escolher outro canal; (d) toda ordem elegível entra em jornada de agendamento. Por isso seis gatilhos deixaram de ser
"ação nova" e viraram auditoria ou sugestão dentro da jornada que já existe.

| Código | Nome novo | Condição nova | Destino | O que saiu |
|---|---|---|---|---|
| G1.1 | Despachado fora do fluxo | Ordem enviada ao parceiro sem agendamento e sem as jornadas previstas | Torre; Aura | "Despachado sem resposta", "segurar o despacho", botão "Preparar reacionamento" (agora "Preparar relato") |
| G1.2 | E-mail nunca usado | Telefone inválido na Aura e e-mail no despacho nunca usado | Aura; e-mail | "Telefone adicional" (não confirmado na base), Atento como destino |
| G1.3 | Sem agendamento: jornada no prazo | Ordem de URA, App ou involuntário sem jornada de agendamento em N dias | Aura (workflow) | Tratamento como regra nova; agora é auditoria da regra da Aura |
| G1.4 | Visita antes do contato | Primeira visita antes da primeira jornada, como exceção à sequência do fluxo | Torre (Center); Aura | "Corrigir a sequência no motor" |
| G2.1 | Ausência recorrente | Ordem com ausências seguidas em visita PAP | Aura (nova jornada) | Perfil "ausência recorrente em capital", "próxima visita surpresa prevista", "só com agendamento confirmado", destino Torre e Toutbox |
| G2.2 | Loja em prédio com portaria | Primeira visita sem sucesso em prédio com portaria, com loja próxima | Aura (nova jornada); Lojas | "Oferecer loja antes da segunda visita"; agora é destacar a loja como primeira opção. Depende da lista de lojas, que ainda não recebemos |

Medidas novas desses seis:

- G1.1: ordens despachadas fora do fluxo, mês a mês.
- G1.2: resposta por e-mail nas ordens com telefone inválido.
- G1.3: percentual de ordens sem agendamento com jornada no prazo.
- G1.4: ordens com visita antes do contato, mês a mês.
- G2.1: coleta após a mudança de modalidade, contra repetir o PAP (piloto P2).
- G2.2: participação da loja na devolução dessas ordens.

## 3. Gatilhos que não mudaram

G1.5 Prometeu loja e não devolveu; G2.3 Troca de parceiro mais cedo; G2.4 Parceiro fora do padrão; G2.5 Esforço
proporcional; G3.1 Vai virar backlog no fechamento; G3.2 Régua reversa; G3.3 Travada por erro de sistema; G3.4
Backlog caro sem esgotar o regular; G3.5 Checklist de esgotamento.

Ajustes pequenos:

- G2.4: tirar "foto repetida", "hash da foto" e "fora do expediente", se existirem. O relatório da Toolbox não tem
  coluna de foto. Ficam: insucesso seguido de coleta, fora do raio, sem coordenadas.
- G2.5: passa a ser o piloto P1 (era G1.1).
- G1.5: o agente monta o lote e um rascunho, não a mensagem.

## 4. Pilotos

| Piloto | Gatilho | Desenho |
|---|---|---|
| P1 | G2.5 | Ordens sem agendamento e sem resposta: metade tratada pela fila ordenada por chance, metade na ordem atual |
| P2 | G2.1 | Ordens com ausências seguidas no PAP: metade com sugestão de outra modalidade, metade no fluxo atual |
| P3 | G3.1 e G3.2 | Lista semanal do que vira backlog e do que está parado na janela regular |

Datas saíram: nenhuma janela tem mês fixo.

## 5. Camada de IA: de doze itens para seis

Se o código ou a interface tiver referência aos itens removidos, retirar.

| Código novo | O que é | Técnica |
|---|---|---|
| IA1 | Score de recuperação por ordem | Regras com pesos editáveis; modelo só com a base completa |
| IA2 | Agente por frente (era IA3) | LLM sobre os dados da tela; explica, monta dossiê, prepara lote e rascunho |
| IA3 | Vigilância de parceiro (era IA5) | Regras por parceiro e mês |
| IA4 | Qualidade da carga (era IA6) | Regras; LLM só para propor de-para |
| IA5 | Fechamento do mês (era IA8) | Curva por safra |
| IA6 | Dossiê para o Comitê de Baixas (era IA9) | Regras da régua; LLM redige. Depende do log de eventos de todas as ordens e das regras de tentativas e prazo |

Removidos: próxima melhor ação (canal, modalidade, parceiro, momento); classificação de texto livre da Aura e do
parceiro; mensagem da Aura por perfil; reagendamento conduzido pelo agente dentro da Aura; evidência de campo por
imagem. "Disparo real" não é item de IA: é a integração depois da POC.

## 6. O que não existe na base e não deve ser simulado como se existisse

- Texto das conversas da Aura.
- Foto da visita.
- Lista de lojas.
- Log de eventos de todas as ordens (temos o de uma).
- Custo por visita, por parceiro e por fase.
- Número de tentativas esperado e prazo com a contabilidade: continuam como parâmetros editáveis (N, X, D).

Onde a tela depender de um desses, mostrar "dado não recebido" em vez de valor fictício fora do ambiente de amostra.

## 7. Texto de interface

- Não usar "não oneroso", "90 dias" nem data final da POC.
- Não usar travessão longo.
- "Disparar (simulado)" em todo botão de disparo.

## 8. Comando sugerido para o Claude Code

```
Leia docs/10-contexto-mudancas-2026-12.md. Antes de alterar qualquer arquivo:
1. Liste onde o código, as migrations, os textos de interface e os testes divergem das seções 1 a 7.
2. Para cada divergência, diga o arquivo, a linha e a mudança proposta.
3. Não toque na pseudonimização (seção 0) e não crie funcionalidade que o documento não pede.
4. Espere minha aprovação da lista antes de aplicar.
Depois de aplicar, rode os testes e atualize docs/06-aguardando-definicao.md com o que continua pendente.
```
