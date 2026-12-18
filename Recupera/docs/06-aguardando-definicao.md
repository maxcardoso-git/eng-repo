# 06 | Aguardando definição

Campos e tabelas que não estão no layout recebido em 03/11/2026, com o número da pergunta enviada à Vivo, e os relatórios que dependem deles. Enquanto a resposta não chega: a coluna existe no modelo (vazia), o indicador não é implementado, e a tela mostra o bloco cinza com o número da pergunta.

Quando um item for respondido: (1) atualizar `02-dicionario-campos.md`; (2) criar a migração que popula a coluna; (3) mover o relatório para `04-indicadores.md` com código novo; (4) trocar o bloco cinza pela seção, no mesmo lugar; (5) somar a estimativa adicional ao cronograma (F1 +1 semana, F2 +2, F3 +2).

## As 17 perguntas enviadas à Vivo

| # | Frente | O que não localizamos | Campo ou tabela |
|---|---|---|---|
| 1 | 1 | Registro por mensagem, com canal (SMS, WhatsApp, URA, voz), data e hora | tabela `comunicacao` |
| 2 | 1 | Status de entrega e de leitura da mensagem | `comunicacao.status_entrega`, `status_leitura` |
| 3 | 1 | Retorno do cliente a um contato: respondeu, agendou, recusou | `comunicacao.retorno` |
| 4 | 1 | Telefone validado e uso de contato alternativo | `ordem.telefone_validado`, `contato_alternativo_usado` |
| 5 | 2 | Identificador de cliente, pseudonimizado | `ordem.cliente_id`, tabela `cliente` |
| 6 | 2 | Tipo ou motivo da desconexão, voluntária ou involuntária | `ordem.tipo_desconexao` |
| 7 | 2 | Custo por visita e por parceiro, ou tabela por modalidade | `custo_parceiro` |
| 8 | 2 | Modelo em coluna própria e valor de referência por modelo | `equipamento.modelo`, `valor_referencia` |
| 9 | 2 | Plano, tempo de contrato e segmento do cliente | `ordem.plano`, `tempo_contrato_meses`, `segmento` |
| 10 | 3 | Fase da ordem no fluxo e status, data e motivo de baixa no SAP, por serial | `ativo_contabil` |
| 11 | 3 | Log de eventos para todas as ordens do recorte | `evento` completo (hoje só a amostra) |
| 12 | 3 | Status de endereço alterado e confirmado, com data | `tentativa.resultado = ENDERECO_CONFIRMADO_ALTERADO`, `ordem.data_endereco_confirmado` |
| 13 | 3 | Referência da foto e geolocalização para todos os parceiros | `tentativa.foto_ref`, `lat`, `long` sem zeros |
| 14 | 3 | Destino do equipamento após a devolução | `equipamento.destino` |
| 15 | geral | Chave comum entre a visão BI e o log de eventos | `ordem_mapeamento` |
| 16 | geral | Valor do campo SAFRA e definição de safra | `ordem.safra_mes` oficial |
| 17 | geral | Número exato de visitas quando QTDE_VISITA traz "MAIS DE 5" | `ordem.qtde_tot_visita` confirmado |
| regras | 3 | Regras do motor por status, árvore de decisão da Center | tabela `regra_status` |

## Frente 1

### Campos pendentes

- (1) Registro por mensagem, com canal (SMS, WhatsApp, URA, voz), data e hora
- (2) Status de entrega e de leitura por mensagem
- (3) Retorno do cliente a cada contato: respondeu, agendou, recusou
- (4) Flag de telefone validado e de uso de contato alternativo
- (15) Chave comum entre a visão BI e o log de eventos

### Relatórios que dependem deles (não implementar antes da resposta)

- **Auditoria por canal de comunicação**. Depende de: registro por mensagem (1)
- **Funil enviada, entregue, lida, respondida**. Depende de: status de entrega e leitura (2) e retorno do cliente (3)
- **Efetividade por template ou tipo de mensagem**. Depende de: registro por mensagem (1)
- **Auditoria de contato válido e enriquecimento**. Depende de: flag de telefone validado (4)
- **Cruzamento do log de eventos com a visão BI em toda a base**. Depende de: chave comum (15)

## Frente 2

### Campos pendentes

- (5) Identificador de cliente, pode ser pseudonimizado
- (6) Tipo ou motivo da desconexão: voluntária ou involuntária
- (7) Custo por visita e por parceiro, ou tabela de referência por modalidade
- (8) Modelo do equipamento em coluna própria e valor de referência por modelo
- (9) Plano, tempo de contrato e segmento do cliente na data da desconexão
- (15) Chave comum entre a visão BI e o log de eventos

### Relatórios que dependem deles (não implementar antes da resposta)

- **Reincidência de cliente na logística reversa**. Depende de: identificador de cliente (5)
- **Corte voluntário contra involuntário em todos os indicadores**. Depende de: tipo da desconexão (6)
- **Valor recuperado por real de esforço**. Depende de: custo por visita e parceiro (7)
- **Priorização por valor do equipamento**. Depende de: modelo e valor de referência (8)
- **Perfil de contrato como chave de cluster**. Depende de: plano, tempo de contrato e segmento (9)
- **Perfis de ordem sobre o histórico completo de eventos**. Depende de: chave comum (15)

## Frente 3

### Campos pendentes

- (10) Fase da ordem no fluxo e status, data e motivo de baixa no SAP, por serial
- (11) Log de eventos para todas as ordens do recorte, no formato de RETORNOS_IOP
- (12) Status de endereço alterado e confirmado, com data
- (13) Referência da foto e geolocalização para todos os parceiros
- (14) Destino do equipamento após a devolução: recondicionamento ou sucata
- regras Regras do motor por status, a árvore de decisão da Center
- (7) (8) Custo por fase e valor do equipamento

### Relatórios que dependem deles (não implementar antes da resposta)

- **Percentual real de ordens em funeral contra o teto de 10%**. Depende de: fase e baixa no SAP (10)
- **Falso positivo do critério: baixadas que voltaram**. Depende de: fase e baixa no SAP (10)
- **Checklist de esgotamento contra as regras oficiais**. Depende de: regras do motor por status
- **Curva de retorno completa acima da terceira visita**. Depende de: log de eventos para todas as ordens (11)
- **Regra de endereço confirmado encerra a tentativa**. Depende de: status de endereço alterado (12)
- **Evidência de campo no checklist**. Depende de: foto e geolocalização (13)
- **Triagem para o backlog por valor e valor preservado**. Depende de: custo por fase, valor e destino (7, 8, 14)

## Itens a confirmar (leitura das colunas)

- **F1-A2 Agendamento pelo cliente**: a leitura de `FLAG_AGENDADO_DEMANDA` e `DATA_AGENDADA_DEMANDA` como "horário pedido pelo cliente" precisa de confirmação. Implementar só depois.
- **`TMA`**, **`TIPO_VISITA`**, **`TIPO_LOGIN`**, **`DATA_ENVIO`**: sem descrição. Não usar em indicador até o dicionário oficial.
- **Séries de efetividade** (40% em 2023, 56% em 2024, 64% ou 65% em 2025): vieram de transcrição automática. Não exibir como fato até confirmação; na POC, calcular da base.

## Dúvidas abertas pelo desenvolvimento

(O desenvolvedor registra aqui o que a especificação não cobre. Formato: data, indicador ou tela, dúvida, decisão provisória.)

- **14/12/2026, filtros (todas as telas).** O doc 05 trata a safra como filtro sempre ativo ("Limpar deixa só a safra"),
  e o kit abria com `safra=2025`. Com a base fictícia (corte 30/11/2026) isso esvaziava os pontos 11 e 15.
  *Provisório:* sem safra na URL vale a base inteira; a safra é um filtro como os outros, aparece em chip e sai no "Limpar".
- **14/12/2026, filtros com mais de um valor.** O doc 05 não diz se um segundo clique soma ou troca. *Provisório:* clique
  em barra troca o valor da chave (clicar de novo no mesmo tira só ele); a caixa de filtro permite escolher vários
  valores, que somam. As opções das caixas vêm da base inteira, não do recorte.
- **14/12/2026, T1 Página inicial.** O doc 12 pede, em cada cartão de frente, "ordens na base e taxa de coleta"; os dois
  números seriam iguais nos três cartões. *Provisório:* ordens e taxa de coleta ficam uma vez no topo da página, e cada
  cartão traz dois números da própria frente: F1 sem contato registrado e primeira visita sem contato antes; F2 coleta
  na primeira visita e P6_N_AUSENCIAS ou mais ausências sem coleta; F3 fora da janela regular sem coleta e 25 meses ou
  mais sem coleta. Cada número cita regra e campos (`GET /api/inicio`).
- **14/12/2026, fase de 25 meses ou mais.** O modelo chama a fase de BAIXA. Na interface ela aparece como
  "Encerramento", porque a ferramenta prepara evidências e não decide baixa (doc 12, seção 2, regra 8). O valor
  interno continua BAIXA.
- **14/12/2026, F1-01.** A definição do doc 04 é anterior à Aura. *Provisório (migração V8):* disparo da Aura conta como
  contato; "sem contato" é QTDE_CONTATO_CLIENTE zero, nenhum evento de jornada e nenhum disparo da Aura.
- **14/12/2026, data de corte.** "A maior data encontrada na carga" pode pegar data digitada errada no futuro.
  *Provisório:* datas depois do dia da carga são ignoradas no cálculo do corte.
- **14/12/2026, TIPO_MATERIAL.** A base traz PREMIUM e WIFI 6, não HGU e decodificador. O corte macro HGU x decodificador
  não sai deste campo. *Pergunta:* qual campo separa os dois? *Provisório:* as séries usam o valor como vem.
- **14/12/2026, ponto 7.** O tipo de domicílio vindo do complemento da Aura fica em `raw_aura.complemento_tipo`;
  `ordem.tipo_domicilio` não é preenchido até o ponto 7 ser construído.
- **14/12/2026, ambiente.** O doc 12, seção 12, prevê máquina virtual na GCP. A demonstração com a base fictícia está
  sendo preparada num servidor de homologação da Eng, com login e HTTPS. A base real só entra depois dos itens da
  Fase B, no ambiente que a Eng e a Vivo definirem.

### Onda 2 (pontos 9, 10, 11 e 15; telas T5, T6, T8 a T11 e T13), 14/12/2026

- **Ponto 10, dimensões do perfil.** O doc 12 cita as variáveis sem fechar a lista. *Provisório (migração V9):* cinco
  dimensões da base: situação do cliente (`SITUACAO_CLIENTE`), agendamento (`SITUACAO_AGENDAMENTO`), tipo de domicílio
  (`COMPLEMENTO` e `BLOCO`), capital ou interior (do nome do `CLUSTER`) e resultado da última visita (`STATUS_COLETA_VIS1`
  a `VIS_M3`). O código é legível e estável entre cargas (ex.: `IN-AG-IND-CAP-AUS`).
- **Ponto 10, potencial sem vazamento.** Se o perfil fosse o estado final da ordem, o desfecho entraria na definição
  (quem foi coletado na 1ª visita fica para sempre "sem visita"). *Provisório:* a ordem encerrada conta em cada estado por
  que passou (`ordem_estado`): antes da visita k, com o resultado da visita k - 1. Potencial do perfil = coletadas na
  visita seguinte entre as encerradas que passaram por ele. Encerrada = coletada, ou sem coleta com mais de
  `JANELA_REGULAR_MESES` meses.
- **Ponto 10, perfis pequenos.** *Provisório:* perfil com menos de `AMOSTRA_MINIMA` ordens (30, preliminar) entra em
  DEMAIS, que aparece como uma linha própria. Por isso o cartão diz "78 perfis" e a tabela tem 79 linhas.
- **Ponto 10, faixa de idade.** Com o filtro de faixa 0 a 6 meses, as únicas encerradas da faixa são as coletadas e o
  potencial seria sempre 100%. *Provisório:* a faixa escolhe as ordens da lista; o potencial usa o histórico do perfil em
  todas as idades (os outros filtros valem). A tela diz isso na regra.
- **Capital ou interior.** Não há campo na base. *Provisório:* o cluster ("(UF) CIDADE") é capital quando a cidade do nome
  é a capital da UF ("(SP) SAO PAULO CAPITAL" conta). Editável em `de_para_cluster`.
- **Contato antes da visita.** *Provisório:* "contato antes" é o primeiro contato registrado em dia anterior ao da
  1ª visita (`primeiro_contato_em` < `DATA_VIS1`). Contato no mesmo dia não conta, porque a base não traz a hora da visita.
- **Faixa de contatos (ponto 11).** *Provisório:* vem de `QTDE_CONTATO_CLIENTE` (0, 1, 2, 3 ou mais), não da soma com
  eventos e Aura, para comparar safras antigas com o mesmo critério.
- **T9, recomendação por abordagem.** *Provisório:* ganha a abordagem com maior coleta entre as que têm amostra; empate de
  até 2 pontos percentuais fica com o menor esforço. Abordagem com amostra pequena aparece, marcada, e nunca é recomendada.
- **Ponto 9, período padrão.** O doc 12 fala em mês, 3 e 12 meses sem dizer qual abre. *Provisório:* últimos 3 meses
  (um mês só tem poucas visitas por parceiro e cluster). O período fica na URL (`periodo`) e aparece na tela.
- **Ponto 9, o que é visita.** *Provisório:* ocorrência da cerca que não é entrega no CD (`ENTREGUE_CD` fica fora). O
  parceiro do ponto 9 é o da ocorrência (`Transportadora`), não o parceiro inicial da ordem; o filtro de parceiro, nessa
  tela, filtra por ele.
- **Ponto 9, lista.** Uma ordem pode ter várias ocorrências fora do padrão. *Provisório:* uma linha por ordem, com a
  ocorrência mais recente que a coloca na lista. Com `grupo` (fora do raio, sem coordenadas, insucesso seguido de coleta)
  a lista traz as ordens da medida no recorte; sem `grupo`, as dos destaques.
- **Filtros `grupo` e `periodo`.** Só valem dentro de um ponto. *Provisório:* aparecem em chip como os outros, aceitam um
  valor só (escolher outro troca) e saem da URL ao ir para outra tela.

### Onda 3 (lote, integrações simuladas, parâmetros e de-para; telas T12, T14 e T17), 14/12/2026

- **Lote aberto.** O doc 12 lista o motivo de recusa "ordem já está em lote aberto para o mesmo ponto" sem dizer quando
  o lote fecha. *Provisório:* o lote fica aberto até a próxima carga da base por ordem. A ordem é recusada se já foi
  aceita em lote do mesmo ponto registrado depois da última carga concluída (`carga` tipo BI).
- **Ordem fora do recorte.** *Provisório:* a ordem marcada que não está mais na lista do ponto com os filtros do envio
  (porque o filtro mudou ou a base foi recalculada) é recusada com esse motivo; nada é enviado por ela.
- **Piloto.** *Provisório:* as ordens vão para ordem alfabética e são embaralhadas com uma semente aleatória gravada no
  lote (`acao_lote.semente`), o que permite refazer o sorteio; a primeira metade (arredondada para cima) é o grupo de ação. Só o grupo de ação vai ao sistema simulado; o
  de controle fica em `acao_lote_ordem` com `grupo = CONTROLE`, sem resposta, para a tela Medida comparar.
- **Fotografia do lote.** *Provisório:* cada ordem guarda, no envio, `COLETADO`, `QTDE_TOT_VISITA` e
  `QTDE_CONTATO_CLIENTE` (`coletado_no_lote`, `visitas_no_lote`, `contatos_no_lote`). A medida (onda 6) compara com a
  próxima carga.
- **Resposta do sistema simulado.** É calculada da base no momento do envio, sem sorteio: a mesma entrada dá a mesma
  resposta. Protocolo `SIM-<sistema>-<número>`, numeração única para todos os sistemas.
- **Recálculo.** *Provisório:* mudar o de-para (resultado da visita, status da Aura, ocorrência da cerca, parceiro) só
  muda as telas depois de "Recalcular agora" em Parâmetros, que reaplica o de-para e atualiza as views na mesma fila das
  cargas. Parâmetros lidos a cada consulta valem na hora; só `P9_DIAS_ISC`, que entra numa view, pede recálculo.
- **Fila do parceiro.** O de-para de parceiro não tem texto "sem classificação": todo parceiro tem tipo. *Provisório:* a
  fila mostra os parceiros com tipo lido pelo nome (`tipo_origem = PRELIMINAR`); confirmar o tipo tira o parceiro da fila.
- **Agente no lote.** "Preparar com o agente" fica desligado até a onda 4. O texto do lote nasce de um rascunho montado
  por regra (recomendação, critério, data de corte), que o usuário pode editar; a tela diz qual dos dois foi enviado.
  *Onda 4:* o botão passou a funcionar; o rascunho do agente acrescenta o número do ponto no recorte e os campos de origem.

### Rupturas e agente (T4, T7; pontos 1, 4, 5 e 6), 14/12/2026

- **Jornada antes da 1ª visita (ponto 1).** Cada ordem cai em um grupo só, e os grupos somam o recorte: agendada com ou
  sem contato antes, sem agendamento com ou sem contato antes, sem visita registrada. *Provisório:*
  `SITUACAO_AGENDAMENTO` vazio conta como sem agendamento. Visita sem agendamento é modalidade prevista, não erro; o grupo
  sem agendamento e sem contato é só "candidato a ruptura" até a Vivo definir a jornada prevista por perfil.
- **Contato antes.** *Provisório:* contato no mesmo dia da 1ª visita não conta como antes (a base não traz a hora da
  visita). Contato é o primeiro disparo da Aura ou evento de jornada.
- **Lista do ponto 4.** *Provisório:* por padrão, agendadas visitadas antes do primeiro contato, sem coleta, e só as que
  têm contato registrado depois (sem nenhum contato, a ordem já está no F1-01). Pelo grupo na URL, a lista vale para
  qualquer um dos quatro grupos com visita.
- **Novo disparo (ponto 5).** *Provisório:* disparo da Aura em data posterior à escolha da loja mais `P5_X_DIAS`. A
  leitura de `DATA_RETENCAO_AGENDAMENTO` como data da escolha segue a confirmar (item da seção "Itens a confirmar").
- **Ausências seguidas (ponto 6).** *Provisório:* conta a sequência de ausências no fim do histórico, pela numeração das
  visitas. A base traz só as três primeiras visitas e a última; entre a 3ª e a última, as visitas não vistas não entram
  na conta.
- **Agente sem modelo.** Sem `RECUPERA_AGENTE_PROVEDOR`, o agente roteia a pergunta por palavras para uma consulta das
  telas e monta o texto com o resultado ("Resposta montada por regra"). Pergunta sem consulta pronta recebe a lista do
  que ele sabe responder; pedido de ação (disparar, alterar, dar baixa, decidir) é recusado; pergunta que depende de
  campo não recebido mostra o bloco cinza com o número da pergunta. Com `ollama`, o modelo local só reescreve o texto
  já montado (agregados, datas e identificadores de ordem); se não responder em `RECUPERA_AGENTE_LIMITE_SEGUNDOS`,
  vale a resposta por regra.
- **Ordem citada fora do recorte.** *Provisório:* o agente procura a ordem com os filtros da tela e, se ela não estiver no
  recorte, procura sem filtro e diz isso na resposta.

### Régua, curva e medida (T11, T15; pontos 12 e 14), 14/12/2026

- **Perfil da régua (ponto 12).** *Provisório:* as quatro dimensões fixas do perfil do ponto 10 (situação do cliente,
  agendamento, domicílio e região). A quinta, o resultado da última visita, depende das próprias tentativas: com ela,
  ordens sem visita cairiam sempre num perfil de mediana zero e a comparação ficaria circular.
- **Referência do ponto 12.** *Provisório:* ordens do mesmo perfil, em visita, que já passaram pela janela regular sem
  coleta nela. Conta as visitas com data dentro da janela; como a base traz só as três primeiras visitas e a última, as
  do meio só contam quando a última cai dentro da janela. A mediana é a da base inteira (a mesma ordem tem a mesma
  referência com qualquer filtro), no sentido de `percentile_disc(0.5)`: o menor número de tentativas com metade ou mais
  das ordens até ele. Perfil com menos de `AMOSTRA_MINIMA` ordens de referência usa a mediana geral. O ponto 12 não usa
  `REGUA_N_VISITAS` (saiu dos parâmetros dele na V11).
- **Janela regular.** "Dentro da janela" é idade até `JANELA_REGULAR_MESES` (faixa de 0 a 6 meses com a janela de 6); a
  janela de uma ordem termina quando a idade passa disso. "A até um mês do fim da janela" (lista do ponto 14) é idade
  igual a `JANELA_REGULAR_MESES`; o motivo mostra os dias que faltam.
- **Loja e Correios fora das listas 12 e 14.** *Provisório:* as duas listas e a referência olham só ordens em visita
  (`CANAL_RETENCAO` vazio ou PAP). Quem escolheu loja ou Correios não deveria receber visita; o ponto 5 cuida delas.
- **Transição ao especializado (ponto 14).** Primeira visita de parceiro do tipo ESPECIALIZADO. As tentativas no regular
  antes dela vão de 0 a "3 ou mais", o que é exato com as três primeiras visitas e a última. A coleta depois da transição
  conta ordens ainda na fase especializada. A coleta por visita no regular para na 3ª: da 4ª em diante a base não diz o
  parceiro das visitas do meio, e a conta ficaria só com as ordens que nunca foram ao especializado (grupo escolhido
  pelo desfecho).
- **Tipo do parceiro.** Vem do de-para de parceiros (T17). Na base fictícia, RL e TOTAL EXPRESS são especializados com
  origem "fictício", e a tela da curva mostra a etiqueta. Sem nenhum parceiro especializado classificado, a análise da
  transição vira o bloco cinza; a lista do ponto 14 não depende do tipo e continua.
- **Medida (T15).** *Provisório:* comparação por intenção de tratar, com todo o grupo de ação (inclusive as ordens
  recusadas pelo sistema simulado) contra todo o controle. A coleta conta só as ordens sem coleta no momento do lote;
  visitas e contatos são o que aumentou desde o lote, por ordem. "Carga posterior" é uma carga da base por ordem concluída
  depois do registro do lote, e ela prevalece sobre um desfecho simulado. "Simular a próxima carga" só existe com a base
  fictícia (a API recusa com base real), é determinística pela semente do lote, pode ser desfeita e não entra em nenhuma
  exportação. No desfecho fictício, o efeito da ação vale só para as ordens que o sistema simulado aceitou.

### Resto da onda 5 (T3; pontos 2, 3, 7, 8 e 13), 14/12/2026

- **Contato pela Aura (ponto 2).** Telefone válido e e-mail vêm só das marcas dos disparos (`telefone válido`, e-mail
  preenchido); o telefone e o e-mail em si nunca entram em consulta, tela ou arquivo. *Provisório:* "telefone inválido" é
  nenhum disparo com telefone válido; "sem resposta" é nenhum disparo com status que o de-para marca como resposta. A lista
  é sem coleta, com e-mail disponível e nenhum disparo respondido. Conversão das jornadas: disparos com status de
  agendamento sobre os disparos. A tela não diz que o e-mail "nunca foi usado": diz que não há envio registrado na base.
- **População do ponto 3.** O doc 12 pede inadimplentes por padrão e "todas" como alternativa. Para não haver filtro
  escondido, a análise mostra os dois quadros lado a lado; filtros da URL valem para os dois. Primeiro contato é a data
  de envio da Aura ou o evento de jornada, o que vier antes. A lista vai das ordens desconectadas há menos tempo para as
  mais antigas.
- **Insucessos do ponto 7.** *Provisório:* visitas feitas (`QTDE_TOT_VISITA`) menos a que coletou. Modalidade é
  `CANAL_RETENCAO` (loja, Correios; o resto é visita). Domicílio indefinido aparece no quadro, mas a lista é só de
  apartamento.
- **Realocação (ponto 8).** Só visitas de parceiro não especializado, com data dentro da janela regular, e a 1ª visita
  entre elas. "Depois da 3ª" é a mudança vista só na última visita (a base não traz as do meio). Coleta: alguma dessas
  visitas com sucesso. *Provisório:* a lista fica nas ordens ainda na janela regular, porque realocar depois dela é
  transição (ponto 14). "Parceiro abaixo da mediana": coleta por visita do parceiro no cluster, em todas as suas visitas
  regulares, abaixo da mediana dos parceiros do cluster com `AMOSTRA_MINIMA` visitas ou mais.
- **Erro de despacho (ponto 13).** Vale o último erro da ordem (erro de sistema ou retorno ERR); travada é a ordem sem
  despacho aceito depois dele, a mesma regra da coluna usada no checklist do ponto 15. *Provisório:* com o log parcial, a
  análise usa as ordens que têm despacho no log e diz a cobertura; sem nenhum despacho no log, entra o bloco cinza.
- **Painel da Frente 1 (T3).** "Com alguma jornada de contato" é o complemento do F1-01 (contato na base por ordem, na
  Aura ou no log de eventos). Os indicadores F1-02 a F1-07 do doc 04 continuam no backlog e aparecem como "em construção".

### Indicadores F1-02 a F1-07 (doc 04), 14/12/2026

- **Contato (F1-02 e F1-04).** Contato é evento de jornada (macroetapa Agendamento) no log ou disparo da Aura (doc 08,
  2.2). *Provisório:* no F1-02, os dois registram a mesma jornada no mesmo dia, então conta um contato por dia; contato no
  dia da 1ª visita não conta como antes. No F1-04, o primeiro contato é a primeira `DATA_INPUT` do log ou o primeiro
  disparo da Aura, o que vier antes; contato com data anterior à desconexão aparece em linha à parte.
- **Status da jornada (F1-03).** *Preliminar:* o status é lido pelo texto com os valores que o doc 04 cita ("agendado",
  "não agendado por contato não responsivo", "não agendada", "upload concluído"). O catálogo completo de status do log
  segue pendente; quando vier, entra num de-para editável como os outros textos da Vivo. Conversão: agendadas sobre
  jornadas, cada evento uma jornada.
- **Modalidade (F1-05).** `SITUACAO_AGENDAMENTO` vazio conta como sem agendamento, como no ponto 1. A agendada é separada
  por `AGENDA_CUMPRIDA`. Coleta na 1ª visita pelo de-para do resultado de `STATUS_COLETA_VIS1`.
- **Agendáveis (F1-06).** A lista de abertura passou a exigir `DATA_AGENDADA_DEMANDA` vazia, como o indicador. Na base
  fictícia, `FLAG_AGENDADO_DEMANDA` nunca vem SIM, então todas as agendáveis aparecem sem agendamento.
- **Canal (F1-07).** Devolução por loja ou Correios só conta com `STATUS_RETENCAO` igual a RETIDO. `RETIDO_CORREIOS_LOJA`
  repete o canal da retenção e não é lido.

- **17/12/2026, pacote v4.8, "Escolheram a loja e não devolveram", sem novo disparo (doc 15, seção 11).** O site
  mostrava 212; a recontagem do GP dá 188. *Decisão:* novo disparo conta a partir do décimo dia depois da escolha
  (`disparo_em::date >= escolha + P5_X_DIAS`), o que dá 188 e bate com o gerador da base fictícia. A lista total (307)
  não muda.
- **17/12/2026, filtro de período (doc 15, seção 3.2).** O desenho mostra datas inicial e final por dia; a base agrega
  a desconexão por mês (`safra_mes`). *Provisório:* o período é por mês (`de` e `ate` em AAAA-MM); os atalhos contam
  para trás a partir do mês de "Dados até".
- **17/12/2026, doc 14 (agente).** O doc 15 cita o doc 14 para o agente e para a sugestão de gatilhos, mas ele não veio
  no pacote. *Provisório:* o agente segue o que já existe e os acréscimos da seção 9 do doc 15; a sugestão de gatilhos
  segue a descrição da seção 9.4.
- **17/12/2026, situações que dependem da classificação dos parceiros.** Enquanto a Vivo não informar nenhum parceiro
  especializado, "Indo para o especializado com poucas tentativas no regular" aparece como aguardando definição e fica
  fora do efeito das regras.
- **18/12/2026, doc 17 (item 2.5): arquivo que não vem na semana.** A definir com a Vivo o que acontece quando um dos
  quatro arquivos (base por ordem, eventos, Aura, cerca) não chega numa semana. *Provisório:* a carga fica marcada como
  incompleta em Carregar base, em Cargas da base e no topo, com o que falta; não entra na medição das ações nem no resumo
  da carga; a próxima carga só abre com a anterior completa ou com a confirmação de quem envia. A carga incompleta fica
  guardada e pode ser completada depois com o arquivo que faltou.

## Atualização do kit v2.0 (10/12/2026)

- (5) Identificador de cliente: a chave é o CPF (Vivo, 30/11). A base por ordem recebida não traz a coluna; `ordem.cliente_id`
  fica vazia até a base completa chegar.
- (14) Destino do equipamento: fora do escopo (16/11). Retirar das telas.
- F1-A2: retirado (16/11).
- Regras do motor por status, número de tentativas e prazo com a contabilidade: continuam sem resposta; ficam como
  parâmetros editáveis.
- Novas pendências: lista de lojas; log de eventos de todas as ordens; texto das conversas da Aura e foto da Toolbox
  (não vieram e não há previsão); respostas da Vivo sobre os quinze gatilhos (enviadas em 04/12).
- Decisão interna pendente: hash ou dado em claro para telefone e e-mail da Aura (doc 10, seção 5).

