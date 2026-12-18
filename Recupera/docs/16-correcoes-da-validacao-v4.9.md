# Recupera+ | Correções da validação do portal publicado | v4.9 | Dez 2026

Para o desenvolvedor. Resultado da conferência do site publicado contra o doc 15 (pacote v4.8), com a carga
fictícia de 30/11/2026 e filtros em "Tudo".

O doc 15 continua valendo inteiro. Este documento não cria tela nem função nova: lista só o que ficou
diferente do doc 15 e o que falta para fechar o aceite da seção 13.

## 1. O que já confere (não mexer)

- Topo, menu com as cinco telas, Buscar ordem, menu do usuário, barra de filtros, etiqueta de base fictícia e
  rodapé.
- Visão geral: faixa de topo, fases, os sete quadros e "O que pede ação agora", com todos os números de
  conferência.
- Auditoria das comunicações: cinco etapas, quadro de contato antes da visita e os cinco gatilhos.
- Clusterização, aba Comportamento: os sete comportamentos, "O que foi feito depois", composição e potencial.
- Funeral das ordens: fases com as ordens que mudam em 30 dias, checklist, três grupos e o que falta.
- Análise da situação, Lista de ordens, Ordem (com a leitura da IA), Confirmar envio, Destinos (simulado),
  Ações registradas, Regras e parâmetros (efeito antes de salvar conferido: 188 para 207 e 205 para 186),
  Administração e Mapa do portal.
- Correção "sem novo disparo" da loja: a tela mostra 188.

## 2. Correções, por prioridade

### 2.1 Agente não responde pergunta livre (doc 14 e doc 15, seção 9.1)

**Como está:** o painel lateral abre e o quadro "O agente está vendo" mostra tela, filtro e carga. Mas uma
pergunta fora dos atalhos volta com "Não há consulta pronta para essa pergunta", marcada como "Resposta
montada por regra". O modelo só é chamado nos atalhos.

Pergunta usada no teste, na tela Auditoria das comunicações, sem filtro: "Entre as ordens em aberto, quais
são as três regiões com mais ordens e qual a taxa de coleta de cada uma?"

**Como deve ficar:**
- Toda pergunta vai para o modelo, com as ferramentas de consulta do doc 14. O modelo escolhe a consulta,
  a ferramenta calcula e a resposta traz a tabela, com os três botões (Mostrar na tela, Abrir as ordens,
  Exportar) e a origem no fim (base, filtro e quantidade de ordens).
- Quando nenhuma ferramenta responde, o agente diz o que não consegue calcular e por quê. Não devolve a
  lista de atalhos como resposta.
- Com o modelo fora do ar: "Leitura automática indisponível agora", e os atalhos continuam.

**Textos a trocar no agente:**
- Sai "ponto N" de respostas e sugestões. Hoje aparecem "resuma o ponto 6", "por que a ordem X está na lista
  do ponto 6?", "Por que a ordem ... está na lista do ponto 5?" e "Resuma o ponto 1". Usar o nome da situação
  (doc 15, seção 6).
- Sai "o perfil de maior potencial". Usar "comportamento".

### 2.2 Aba Parceiros da Clusterização é a tela antiga (doc 15, seções 5.10 e 5.11)

**Como está:** `/f2/parceiros` mostra a tela anterior, com "Frente 2" e "Ponto 09" no cabeçalho.

**Como deve ficar:**
- Sem "Frente 2" e sem "Ponto 09". Título no padrão das outras abas.
- Mantém o scorecard por parceiro e mês e a análise de realocação.
- Entra o quadro por região com a coleta por visita de cada parceiro (seção 5.11), com a taxa, o número de
  visitas e os alertas de cada parceiro na região.
- Entram os dois textos fixos da seção 5.11: o aviso de comparação sem a classificação dos parceiros e o
  texto "Desempenho observado na base. A alocação considera capacidade, cobertura e contrato, que não estão
  nas bases recebidas. A decisão é de quem opera o motor."
- Coluna "Parceiro com mais coleta na região" na lista do gatilho "Mesmo parceiro sem sucesso e abaixo do
  desempenho típico da região" e a linha correspondente na leitura da ordem.

Conferência (seção 5.11): Fortaleza: Mottu 39,7% (615 visitas); Eu Entrego 36,9% (637); Correios PAP 33,3%
(738); Reintegra 28,1% (780); CSS 28,0% (696). Rio de Janeiro: Correios PAP 39,5% (612); Mottu 38,7% (731);
CSS 35,4% (689); Reintegra 32,7% (697); Eu Entrego 32,2% (730).

### 2.3 Carregar as cinco cargas fictícias (doc 15, seções 7 e 10)

**Como está:** uma carga só (dados até 30/11/2026). Por isso não aparecem o resumo da carga na Visão geral,
a curva de piloto contra controle em Ações registradas nem a tabela de cargas completa.

**O que fazer:**
1. Gerar as cargas: `python scripts/gerar_base_ficticia.py --posicoes 2026-10-31,2026-11-07,2026-11-14,2026-11-21`
2. Seguir o roteiro da seção 10: apagar tudo, carregar 31/10, enviar um ou dois gatilhos da recuperação
   interna, dar baixa em Destinos (simulado) e carregar 07/11, 14/11, 21/11 e 30/11, uma a uma.
3. Conferir Cargas da base com a tabela da seção 7 e o resumo da carga com os números da seção 5.1
   (entre 21/11 e 30/11: 54 ordens novas; 90 coletadas; em aberto de 3.385 para 3.349).

### 2.4 Gatilho "Com 5 a 6 meses e menos tentativas que ordens parecidas": 73 ou 82

O site mostra 73. O doc 15 traz 82, que foi calculado com a definição antiga de "ordens parecidas" (perfil).
Pelo doc 15, seção 6, "ordens parecidas" agora são as do mesmo comportamento.

**O que fazer:** confirmar que o 73 sai da comparação por comportamento, com `REGUA_X_MESES` = 5 e
`AMOSTRA_MINIMA` = 30. Se for isso, o 73 passa a ser o número de conferência. Se não for, descrever a regra
usada.

### 2.5 Sugestões da IA para avaliar (doc 15, seção 9.4)

- **Respeitar a barra de filtros.** Com o período em "Mês" (334 ordens na base), o bloco continua citando
  grupos de 894 e 1.731 ordens. A seção 3.2 vale para tudo o que a tela mostra.
- **Comparar grupos comparáveis.** Há sugestões que comparam uma fase com a base inteira (exemplo no Funeral:
  "Em Recuperação interna, o grupo Eu Entrego tem 552 ordens e 64,3% coletadas, contra 78,3% do mesmo grupo
  na base inteira"). Ordem mais nova tem menos coleta por construção. Tirar a fase dos cruzamentos, ou
  comparar cada grupo com os demais da mesma fase.
- Enquanto a classificação dos parceiros não vier, sugestão que compara parceiros leva o aviso da seção 5.11.

### 2.6 Textos, botões e restos da versão anterior

| Onde | Como está | Como deve ficar |
|---|---|---|
| Lista de ordens, botão de envio | "Preparar ação com esta lista (Aura)" | "Enviar à Aura", "Enviar à Torre" etc., igual ao gatilho (seção 6) |
| Funeral, grupo Histórico completo | "Ver ordens; Exportar lista" | acrescentar "Registrar evidência no SAP (simulado)" (seção 5.4) |
| Funeral, grupo Histórico incompleto | "Ver o que falta, ordem a ordem; Exportar lista" | acrescentar "Enviar à Torre (simulado)" (seção 5.4) |
| Funeral, gatilho da baixa definitiva | "Enviar à SAP" | "Enviar ao SAP" |
| Endereço da análise da situação | `/ponto/5`, `/ponto/11` etc. | sem "ponto N" na URL visível (seção 5.10) |
| Subnavegação das telas de tema | "Painel / Rupturas" (Auditoria) e "Painel / Parceiros" (Clusterização), acima das abas | tirar; ficam só as abas da seção 5 |
| Clusterização, potencial | "Potencial na 4ª visita" | "quarta em diante", com o aviso de que não é comparável às outras duas (seção 5.9) |
| Clusterização, potencial | mostra só o percentual e quantas chegaram | mostrar também as coletadas (801, 291, 239 no exemplo da seção 5.9) |
| Telas de tema | sem o atalho "De onde vem" | todo bloco com número tem "De onde vem" (seção 2) |
| Botão Agente, no topo | texto claro sobre fundo claro, quase ilegível | contraste do padrão (seção 12) |
| Clusterização | sem o bloco "Sugestão de enriquecimento" | incluir (seção 5.3) |

### 2.7 Certificado

O endereço publicado continua com certificado autoassinado. Publicar com certificado válido (seção 11).

## 3. Não testado nesta conferência

Fica para o desenvolvedor conferir antes de devolver, pelo aceite da seção 13 do doc 15:

- Confirmar um envio novo, ver a tarefa em Destinos (simulado), dar baixa e ver a baixa em Ações registradas
  e na tela da ordem.
- Ações registradas depois de uma carga nova: a ação continua, com a medição.
- Apagar só as cargas fictícias e apagar tudo; envio de base real com fictícia carregada.
- Salvar uma mudança de regra: recalcula as telas e fica no histórico.
- Aprovar uma sugestão da IA: entra na tabela de gatilhos com a marca "sugerido pela IA".
- Aba Indicadores de cada tema, com os 40 indicadores.
- Análise de cada um dos outros treze gatilhos, sem "perfil" e sem "ponto N".
- Exportações, com "Integração simulada" ou "base fictícia" no arquivo.
- Com o modelo desligado, todas as telas continuam funcionando.

## 4. Aceite desta rodada

- A pergunta do item 2.1 é respondida com tabela e origem, e nenhum texto do agente traz "ponto N" ou
  "perfil".
- A aba Parceiros mostra os números de Fortaleza e do Rio de Janeiro do item 2.2.
- Cargas da base mostra as cinco cargas, e a Visão geral mostra o resumo da carga.
- O número do item 2.4 está explicado.
- Com o período em "Mês", as sugestões da IA só citam grupos dentro das 334 ordens.
- Nenhuma tela, endereço ou resposta mostra "ponto N", "perfil", "frente N", "score", "probabilidade", valor
  em reais ou texto de ganho.
