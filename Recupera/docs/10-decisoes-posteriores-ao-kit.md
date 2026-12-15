# 10 | Decisões posteriores ao kit (06/11 a 10/12/2026)

O kit base é de 05/11/2026. Este documento reúne o que foi decidido depois e muda o desenvolvimento. Onde ele
contradiz os docs 01 a 07, vale o que está aqui. O doc 08 (bases Aura e Toolbox) continua valendo, com a ressalva da
seção 5.

## 1. Sessão com a Vivo em 16/11

| Decisão | Efeito no código |
|---|---|
| F1-A2 (agendamento pelo cliente) não existe: o cliente não agenda por iniciativa própria | Retirar F1-A2 do backlog e do doc 04. Não criar endpoint nem tela |
| Destino do equipamento é de outra equipe | Fora do escopo. Retirar a pergunta 14 do doc 06 |
| Tipo de material no corte macro (HGU contra IPTV), não no micro (WiFi 6 etc.) | Filtro e chave de pesquisa "tipo de material" com dois valores |
| Chave entre bases é a ordem de desconexão | Sem mudança no modelo |
| Voluntário = adimplente, involuntário = inadimplente | Coluna derivada `ordem.tipo_cancelamento` a partir de `SITUACAO_CLIENTE` |
| Portal único: página inicial com as três frentes e janela de upload com qualidade do dado | Novo item de backlog (seção 6) |
| Acesso com usuário e senha mínimos antes de liberar o ambiente; perfis ficam para depois | Novo item de backlog (seção 6) |
| Lista de ordens com 25 meses ou mais, exportável, para o time de baixa de ativo | Lista de abertura na Frente 3, com CSV |
| Indicadores novos pedidos pelo Rodrigo: insucesso seguido de coleta (por parceiro) e visita dentro ou fora do raio | F2-B6 e F2-B7, especificados no doc 09, sessão 5 |
| Clusterização "de fato" pedida pela Izabela: perfis a partir dos motivos de insucesso | F2-08 usa os motivos de insucesso como variável de perfil |
| Alerta de ordem parada N dias sem tentativa na janela regular | É a régua reversa (F3-05), endossada |
| Custo por visita e por parceiro | Sem resposta. Continua em "aguardando definição" |

## 2. Bases de 17/11

Relatório Cerca Eletrônica (Toolbox) e Mailing Aura. Layout e regras no doc 08; prompts no doc 09.

## 3. Processo explicado pela Vivo em 30/11

Fatos que mudam regra de cálculo ou de gatilho:

- A reversa é sempre de HGU (o que vier junto é recolhido, mas a métrica é o HGU). Troca de equipamento por técnico é
  outra jornada e fica fora.
- Call center e loja: agendamento da coleta é obrigatório. URA e App não podem condicionar o cancelamento ao
  agendamento: são as ordens que nascem sem agendamento.
- Involuntário (régua de cobrança): cancelado em lote, cerca de uma vez por mês, nunca tem agendamento.
- O PAP só é despachado com agendamento. Sem resposta do cliente, a ordem vira "sem agendamento" e a logística tenta
  visita surpresa, como último recurso.
- Depois de um insucesso que não é finalizador, a Aura abre nova jornada e o cliente pode escolher outro canal
  (mesmo parceiro, loja, Correios).
- Regra de loja: se o cliente escolheu loja e não devolveu em X dias, dispara jornada Aura de reagendamento.
- Backlog: ordem não recuperada dentro do mês da desconexão vira backlog no dia 1 do mês seguinte.
- A Vivo não cobra o equipamento não devolvido.
- A Vivo pediu que a POC vá além do indicador: gatilhos e ações, com disparo simulado. Ver doc 11.

## 4. Revisão de 04/12 a 09/12

- Chave de cliente é o CPF. A base por ordem recebida em 03/11 não traz coluna de CPF: a coluna `ordem.cliente_id`
  fica vazia até a base completa chegar; a reincidência (Frente 2) e o score de cliente dependem dela.
- São 40 indicadores: 24 principais (8 por frente) e 16 adicionais (A1, A3, A4, A5; B1 a B7; C1 a C5).
- Na interface, a base principal se chama "Base por ordem", não "BI".
- O agente não produz mensagem final de envio: produz "rascunho". A Aura usa templates da Vivo.
- A camada de IA tem seis itens (doc 11, seção 6). Não implementar: próxima melhor ação, classificação de texto livre,
  mensagem da Aura por perfil, reagendamento pelo agente dentro da Aura, evidência por imagem.
- Texto de interface: sem "não oneroso", sem prazo da POC, sem data final, sem travessão longo.

## 5. Telefone e e-mail da Aura (decidido em 11/12/2026)

**Decisão do Rafael:** telefone e e-mail são carregados em claro, sem hash. A base fictícia traz valores inventados com
formato de telefone e de e-mail. Onde os docs 08 (seção 3) e 09 mandarem gravar só o HMAC, vale esta decisão: as colunas
passam a ser `telefone` e `email`, em `ordem_contato` e `contato_aura`. A regra 1 do `CLAUDE.md` continua: dado pessoal
nunca em log, teste, commit ou prompt. O texto abaixo fica como histórico.

### Texto anterior

O doc 08, seção 3, e o doc 09, sessões 0 a 3, mandam gravar telefone e e-mail só como HMAC e não carregar nome nem
endereço da base Aura. Depois disso ficou definido que a POC trabalha com os dados da Vivo dentro do contrato. Falta
o Rafael decidir se o hash fica ou se telefone e e-mail passam a ser carregados em claro. Até a resposta, seguir o
doc 08 como está. A decisão só precisa existir antes da Fase 3 do `COMECE-AQUI.md`.

## 6. Itens novos de backlog

- Página inicial do portal: três cartões (uma frente cada), estado da última carga, atalho para o upload.
- Upload pela interface: CSV da base por ordem, dos eventos, da Aura e da Cerca; ao fim, o relatório de qualidade da
  carga (linhas lidas, rejeitadas, duplicadas, datas corrigidas, textos fora de catálogo, ordens sem correspondência).
- Login com usuário e senha (Spring Security, usuários em tabela, senha com BCrypt). Sem perfis.
- Lista de 25 meses ou mais, exportável.
- Gatilhos, disparo simulado, score e agentes: doc 11.

## 7. O que não existe na base (não simular como se existisse)

Texto das conversas da Aura; foto da visita; lista de lojas; log de eventos de todas as ordens (veio o de uma);
custo por visita, por parceiro e por fase; número de tentativas esperado e prazo com a contabilidade (parâmetros
editáveis); CPF na base por ordem. Onde uma tela depender disso, usar o bloco "Aguardando definição".
