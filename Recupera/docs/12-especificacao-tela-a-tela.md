# 12 | Especificação tela a tela (kit v3.1, 11/12/2026)

Este é o documento de trabalho de quem desenvolve. Diz, tela por tela, o que precisa existir e funcionar para a
ferramenta ser demonstrada à Vivo com a base fictícia e, depois, usada pela Vivo com a base dela.

**Precedência.** Onde este documento divergir dos docs 04, 05, 07 e 11, vale este. O doc 11 descrevia "gatilhos"
(G1.1 a G3.5) como regra que acende uma lista. Depois do retorno da Vivo em 11/12, cada um virou um **ponto** (1 a 15)
que começa por uma **análise** (o que os dados mostram), e só então lista, recomenda e registra. Os docs 02, 03, 08 e
10 continuam valendo. O doc 13 descreve a base fictícia e o que a base recebida cobre.

**Como ler.** Seção 2 traz as regras de produto. Seção 3, o que vale em todas as telas. Seção 4, as telas, uma a uma,
com critério de aceite. Seção 5, os quinze pontos (cálculo, lista, recomendação). Seções 6 a 9, integração simulada,
agente, API e modelo. Seção 10, a ordem de construção.

## 1. De gatilho para ponto

| Antes (doc 11) | Agora | Nome |
|---|---|---|
| G1.1 | Ponto 1 | Despachado fora do caminho esperado |
| G1.2 | Ponto 2 | E-mail nunca usado |
| G1.3 | Ponto 3 | Nasceu sem agendamento |
| G1.4 | Ponto 4 | Visita antes do contato |
| G1.5 | Ponto 5 | Prometeu loja e não devolveu |
| G2.1 | Ponto 6 | Ausência recorrente |
| G2.2 | Ponto 7 | Loja em prédio com portaria |
| G2.3 | Ponto 8 | Troca de parceiro mais cedo |
| G2.4 | Ponto 9 | Parceiro fora do padrão |
| G2.5 | Ponto 10 | Esforço proporcional |
| G3.1 | Ponto 11 | Vai virar backlog no fechamento |
| G3.2 | Ponto 12 | Régua reversa |
| G3.3 | Ponto 13 | Travada por erro de sistema |
| G3.4 | Ponto 14 | Backlog caro sem esgotar o regular |
| G3.5 | Ponto 15 | Checklist de esgotamento |

No código, a tabela `gatilho` do doc 11 passa a se chamar `ponto`, com `numero int primary key` (1 a 15).

## 2. Regras de produto

1. **A POC não escreve em sistema da Vivo.** Todo envio é simulado dentro da própria aplicação (seção 6) e aparece
   na tela com o rótulo "Integração simulada".
2. **Nenhum campo novo na base da Vivo.** A aplicação lê os arquivos como vêm. O que ela calcula fica nas tabelas
   dela e aparece na tela com a regra e os campos de origem.
3. **Não inventar dado.** Onde a base não traz o campo, a tela mostra o bloco "Não está na base recebida", com o
   campo que resolveria. Nunca um número estimado.
4. **Base fictícia sempre identificada.** Enquanto houver carga fictícia, o topo de todas as telas mostra a
   etiqueta "Base fictícia", e toda exportação leva essa palavra no nome do arquivo.
5. **Parâmetro à vista.** Todo número que muda o resultado (dias, tentativas, limiar) fica na tabela `parametro`,
   aparece na tela com o valor e a origem ("informado pela Vivo" ou "preliminar") e pode ser editado.
6. **Dado pessoal** (nome, telefone, e-mail, endereço): regra 1 do `CLAUDE.md`. Nunca em log, teste, commit ou prompt.
   Telefone e e-mail são gravados em claro, sem hash (doc 10, seção 5).
7. **Texto de interface:** sem travessão longo, sem prazo da POC, sem valores em reais, sem afirmar que uma regra é
   da Vivo quando ela é preliminar. A base principal se chama "Base por ordem".
8. **A decisão é sempre da operação.** A ferramenta analisa, lista, recomenda e prepara. Quem executa é a Vivo, pelo
   canal de hoje. No ponto 15 a ferramenta prepara evidências; não decide baixa.

## 3. O que vale em todas as telas

- **Topo** escuro: logo Eng, nome da frente, navegação, etiqueta "Base fictícia" quando for o caso, usuário e "Sair".
- **Linha de contexto:** data de corte da base (a maior data encontrada na carga), data e hora da última carga.
- **Filtros** na URL (doc 05, "Comportamento dos filtros"): safra, cluster, regional, UF, cidade, tipo de material,
  parceiro, situação do cliente. Vale o que já está no doc 05.
- **Toda análise mostra de onde veio:** um rodapé "Campos" com os nomes das colunas da Vivo usadas, e "Regra" com
  a fórmula em uma linha. É o que permite conferir o resultado quando a base real entrar.
- **Toda lista** usa `TabelaLista`: seleção, ordenação, exportação CSV, "Abrir" para a ordem.
- **Estados obrigatórios** em toda tela: carregando; vazio ("Nenhuma ordem neste recorte"); sem base ("Nenhuma base
  carregada", com botão para a tela Dados); erro (mensagem sem dado pessoal).
- **Data de corte:** idade da ordem, "mês corrente" e prazos são calculados contra a data de corte da base, nunca
  contra o relógio do servidor. Com a base fictícia, a data de corte é 30/11/2026.

## 4. Telas

Quinze telas de referência existem em `docs/telas/` (HTML e PNG, cinco por frente). Elas valem para layout e
comportamento; onde o conteúdo divergir do que está aqui, vale este documento. As telas T0, T1, T2 e T13 a T17 não
têm referência visual: seguem os mesmos componentes e o `eng.css`.

### T0 | Entrar (`/entrar`)

- Usuário e senha. Spring Security, usuários em tabela, senha com BCrypt. Sem perfis de acesso.
- Um usuário inicial criado por variável de ambiente na primeira subida. Nada de senha no repositório.
- **Aceite:** sem sessão, qualquer rota leva a `/entrar`; sessão expira; "Sair" encerra.

### T1 | Página inicial (`/`)

- Três cartões, um por frente, com o nome, uma frase e dois números do recorte (ordens na base e taxa de coleta).
- Bloco "Estado da base": data de corte, última carga por arquivo (base por ordem, eventos, Aura, cerca), linhas
  lidas e rejeitadas, e o botão "Dados".
- Atalhos: "Cobertura dos dados" (T16), "Integrações simuladas" (T14), "Medida" (T15), "Parâmetros" (T17).
- Sem base carregada: a página mostra só o estado vazio e o botão "Dados".
- **Aceite:** com a base fictícia carregada, os três cartões abrem os painéis e os números batem com as consultas.

### T2 | Dados: carregar e apagar a base (`/dados`)

É a tela que permite à Vivo trocar a base fictícia pela dela. Três blocos.

**Bloco 1, Base atual.** Tipo da base (fictícia ou real), data de corte, e uma linha por arquivo carregado: nome,
data, linhas lidas, rejeitadas, duplicadas, datas corrigidas, ordens sem correspondência. "Ver relatório" abre o
relatório de qualidade daquela carga.

**Bloco 2, Carregar arquivos.**
- Quatro áreas de envio, nesta ordem obrigatória: Base por ordem, Eventos, Aura, Cerca eletrônica. Eventos, Aura e
  cerca só habilitam depois que existe base por ordem.
- Formatos aceitos: CSV (ponto e vírgula, UTF-8) e XLSX. Arquivo XLSB: converter antes com
  `scripts/converter_xlsb.py`; a tela diz isso.
- Antes de gravar, a aplicação confere o cabeçalho contra o layout (docs 02 e 08). Coluna faltando ou sobrando:
  a carga não começa e a tela lista as colunas divergentes. Esta mensagem é a primeira ferramenta de diagnóstico
  quando a base real chegar.
- Carga em fluxo (arquivos grandes), com barra de progresso. Ao fim: relatório de qualidade (linhas lidas,
  rejeitadas com motivo, duplicadas, datas corrigidas, textos fora de catálogo, ordens sem correspondência) e
  atualização das agregações.
- Cada envio pergunta "Esta base é fictícia?". A resposta grava `carga.sintetica`.
- **Não misturar:** se a base atual é fictícia e o envio é real (ou o contrário), a carga é recusada com a
  mensagem "Apague a base atual antes de carregar uma base de outro tipo".
- Botão "Carregar a base fictícia": importa os quatro arquivos de `scripts/base_ficticia/` empacotados na
  aplicação. Só aparece quando não há base.

**Bloco 3, Apagar toda a base.**
- Botão "Apagar toda a base". Abre confirmação que mostra o que será apagado, com as contagens, e pede que o
  usuário digite APAGAR.
- Apaga: tabelas `raw_*`, `ordem`, `ordem_contato`, `evento`, `evento_despacho`, `tentativa`, `ordem_opl`,
  `contato_aura`, `ocorrencia_toolbox`, `carga`, `acao_lote`, `acao_lote_ordem`, `integracao_simulada` e os
  resultados calculados (perfis, potencial, agregações).
- Preserva: `usuario`, `parametro`, as tabelas de de-para e `ponto`.
- Antes de apagar, oferece "Exportar os lotes registrados" (CSV), porque eles somem junto.
- Grava uma linha em `limpeza_base`: quem, quando, tipo da base apagada e contagens. Essa tabela não é apagada.
- Tudo em uma transação. Falhou, nada é apagado.
- **Aceite:** carregar a base fictícia, apagar, conferir que as telas mostram "Nenhuma base carregada", carregar de
  novo e obter os mesmos números. Enviar um CSV com uma coluna a menos e ver a recusa com o nome da coluna.

### T3 | Frente 1, Painel (`/f1`) [referência `f1/Painel`]

- Quatro números do recorte: ordens, ordens com alguma jornada de contato, ordens agendadas, taxa de coleta.
- Bloco "Pontos da frente": cinco cartões (pontos 1 a 5). Cada cartão traz o nome, o número principal da análise
  (seção 5), quantas ordens estão na lista e os botões "Ver análise" (T13) e "Ver lista" (T5).
- Os indicadores principais da Frente 1 (doc 04) ficam abaixo, como estão especificados.
- **Aceite:** clicar em uma barra filtra a tela inteira e a URL; os cartões dos pontos respeitam o filtro.

### T4 | Frente 1, Rupturas (`/f1/rupturas`) [referência `f1/Rupturas`]

- É a análise dos pontos 1 e 4 lado a lado: ordens por tipo de jornada percorrida e coleta de cada tipo; coleta na
  primeira visita com e sem contato antes.
- A visita sem agendamento (surpresa) aparece como grupo próprio, com o texto "modalidade prevista". Não é
  tratada como erro.
- Corte por cluster e por parceiro. Clique em uma linha abre a lista correspondente.
- **Aceite:** os totais dos grupos somam o total de ordens do recorte.

### T5 | Lista de ordens de um ponto (`/ponto/:n/lista`) [referência `f1/Lista`, `f2/Lista`, `f3/Lista`]

Uma tela só, usada pelos quinze pontos.

- Cabeçalho: nome do ponto, a recomendação (texto fixo da seção 5), os parâmetros usados com valor e origem.
- Colunas fixas: ordem, cluster, situação do cliente, idade em meses, visitas, contatos, parceiro atual, potencial
  (ponto 10). Mais a coluna "Por que está aqui", com o motivo calculado para aquela ordem.
- Ações: "Exportar", "Perguntar ao agente" (abre T7 com a lista como contexto), "Preparar lote" (abre T12).
- **Aceite:** a contagem da lista é igual à do cartão do painel com os mesmos filtros; o CSV tem as mesmas linhas.

### T6 | Ordem (`/ordem/:id`) [referência `f1/Ordem`, `f3/Ordem`]

- Compartilhada pelas três frentes. Linha do tempo da ordem: desconexão, jornadas de contato, despachos, visitas com
  resultado e parceiro, erros de despacho, coleta, devolução ao CD. Fontes: base por ordem, eventos, Aura e cerca,
  cada item com a etiqueta da fonte.
- Lateral: perfil e potencial da ordem com as variáveis que pesaram; em quais pontos a ordem aparece e por quê.
- Com `?visao=historico`: o histórico para o encerramento (ponto 15), com os itens do checklist e as divergências.
- "Anterior" e "Próxima" percorrem a lista de origem.
- Dado pessoal: telefone e endereço não aparecem nesta tela. Só o tipo de domicílio e a cidade.
- **Aceite:** a linha do tempo de uma ordem da base fictícia confere com as linhas dela nos quatro arquivos.

### T7 | Agente (`/f1/agente`, `/f2/agente`, `/f3/agente`) [referência `f1/Agente`, `f2/Agente`]

- Caixa de pergunta, respostas com os campos de origem citados, e atalhos de pergunta por frente.
- Ver a seção 7 para o que o agente pode e não pode fazer e para o modo sem modelo.
- **Aceite:** as cinco perguntas de aceite da seção 7 respondem certo com a base fictícia.

### T8 | Frente 2, Painel (`/f2`) [referência `f2/Painel`]

- Quatro números: ordens, taxa de coleta, visitas por coleta, contatos por coleta.
- Tabela de perfis (ponto 10): perfil, ordens, potencial (taxa de coleta nas ordens encerradas), visitas por coleta.
  "Abrir" leva a T9.
- Cartões dos pontos 6 a 10, como em T3.
- **Aceite:** a soma das ordens dos perfis é o total do recorte.

### T9 | Frente 2, Perfil (`/f2/perfil/:codigo`) [referência `f2/Perfil`]

- Quem está no perfil (as dimensões que o definem), potencial, e a tabela "O que funcionou": para cada abordagem
  observada no perfil (canal, contato antes da visita, faixa de contatos), ordens, coleta, visitas por coleta e
  contatos por coleta.
- Recomendação do perfil: a abordagem com mais coleta por esforço, com o aviso "comparação observada na base, não
  é prova de causa".
- "Ver ordens" abre T5 com as ordens abertas do perfil, ordenadas pelo potencial.
- **Aceite:** abordagem com menos de 30 ordens no perfil aparece como "amostra pequena" e não entra na recomendação.

### T10 | Frente 2, Parceiros (`/f2/parceiros`) [referência `f2/Parceiro`]

- Scorecard por parceiro e mês (ponto 9): visitas, coleta, insucesso seguido de coleta, fora do raio, sem
  coordenadas. Destaque para o que passa do limiar contra a mediana do cluster.
- Clique no número abre as ocorrências por trás (T5).
- Segunda aba, "Realocação" (ponto 8): coleta e visitas até a coleta pela tentativa em que o parceiro mudou, por
  cluster.
- **Aceite:** com a base fictícia, o parceiro e o cluster da seção 4 do doc 13 aparecem em destaque.

### T11 | Frente 3, Painel, Régua e Curva (`/f3`, `/f3/regua`, `/f3/curva`) [referências `f3/Painel`, `f3/Regua`, `f3/Curva`]

- **Painel:** ordens abertas por faixa de idade (0 a 6, 7 a 12, 13 a 24, 25 meses ou mais), e os cartões dos pontos
  11 a 15. A faixa de 25 meses ou mais abre a lista do ponto 15.
- **Bloco "Fechamento do mês" (ponto 11):** das ordens desconectadas no mês da data de corte, quantas já
  fecharam, quantas estão abertas; ao lado, a comparação das safras anteriores entre as que fecharam no mês e as que
  viraram backlog.
- **Régua (ponto 12):** tentativas por ordem contra a mediana do perfil, e coleta por número da tentativa.
- **Curva (ponto 14):** coleta por número da tentativa no regular e coleta depois da transição ao especializado,
  pelo número de tentativas anteriores.
- **Aceite:** as faixas de idade usam a data de corte; mudar `REGUA_X_MESES` em T17 muda a lista do ponto 12.

### T12 | Preparar e registrar o lote (janela sobre T5)

Passos na mesma janela:

1. **Seleção:** ordens marcadas na lista (ou todas do filtro).
2. **Piloto (opcional):** "Dividir em grupo de ação e grupo de controle". Metade cada, por sorteio com a semente
   gravada.
3. **Preparar com o agente (opcional):** relato, rascunho de mensagem ou texto de chamado, conforme o ponto. O
   usuário edita o texto.
4. **Revisar:** destino (sistema e área), quantidade, texto, parâmetros usados.
5. **"Disparar (simulado)":** grava `acao_lote` e `acao_lote_ordem` e chama a integração simulada do destino
   (seção 6). A janela mostra a resposta do sistema simulado.
- Rótulo fixo na janela: "Integração simulada. Nenhum sistema da Vivo foi acionado."
- **Aceite:** depois do disparo, o lote aparece em T14 com a resposta, e o CSV do lote tem a marca do grupo.

### T13 | Análise de um ponto (`/ponto/:n`)

Uma tela só, usada pelos quinze pontos. É a novidade em relação ao doc 11 e o centro do que a Vivo pediu.

- **Pergunta:** o insight esperado, com o texto da seção 5.
- **O que os dados mostram:** o quadro comparativo do ponto (grupos, ordens, coleta, e a medida de esforço), com
  gráfico de barras e a tabela. Clique em um grupo filtra.
- **O que isso sugere:** a ação recomendada (texto fixo) e o botão "Ver lista".
- **Como medimos:** a medida do ponto, e os lotes já registrados para ele.
- **O que falta:** os itens da coluna "Não está na base recebida" do doc 13, seção 5, e os parâmetros preliminares.
- Aviso fixo quando a comparação não é de piloto: "Comparação observada na base. Indica onde olhar; não prova causa."
- **Aceite:** para cada ponto, os números do quadro conferem com uma consulta SQL de conferência escrita no teste.

### T14 | Integrações simuladas (`/integracoes`)

- Caixa de saída: uma linha por envio simulado. Data, ponto, sistema de destino, quantidade de ordens, situação,
  protocolo simulado. "Abrir" mostra o que foi enviado e a resposta.
- Filtro por sistema e por ponto.
- Cabeçalho fixo explicando que os sistemas são simulados dentro da aplicação.
- **Aceite:** todo lote de T12 gera exatamente um registro aqui.

### T15 | Medida (`/medida`)

- Uma linha por lote com piloto: ponto, data, ordens em ação e em controle.
- Depois de uma nova carga da base por ordem, a tela compara o desfecho dos dois grupos: coletadas, visitas e
  contatos desde o lote.
- Sem carga posterior ao lote: "Aguardando a próxima carga".
- Com a base fictícia, o botão "Simular a próxima carga" aplica um desfecho fictício às ordens do lote, só para
  mostrar a tela funcionando. O resultado leva o rótulo "Desfecho simulado" e não é exportável como resultado.
- **Aceite:** o botão de simulação não existe quando a base é real.

### T16 | Cobertura dos dados (`/cobertura`)

- Uma linha por ponto: campos de origem necessários, percentual de preenchimento de cada um na base carregada, e a
  situação: "Completo", "Parcial" ou "Não está na base recebida".
- Clique no campo abre os valores distintos encontrados e os textos fora do de-para.
- É a tela usada quando a base real se comporta diferente da fictícia: mostra qual campo de origem explica.
- **Aceite:** com a base fictícia, os pontos aparecem como "Completo", menos os itens marcados no doc 13.

### T17 | Parâmetros e de-para (`/parametros`)

- Tabela de parâmetros (seção 5.1): valor, origem, quem alterou e quando. Editar pede confirmação.
- De-para editáveis: resultado da visita para motivo normalizado; status da Aura; ocorrência da cerca; parceiro
  para tipo (REGULAR, ESPECIALIZADO, LOJA, CORREIOS) e para transportadora da Toolbox.
- Texto fora do de-para aparece em uma fila "a classificar".
- **Aceite:** mudar o de-para de um resultado de visita muda a contagem de coletas depois de recalcular.

## 5. Os quinze pontos

Cada ponto tem: a pergunta (texto da Vivo no retorno de 11/12), a análise, a condição da lista, a recomendação, a
medida e o destino da integração simulada. Os nomes entre crases são colunas da Vivo ou do modelo (doc 03).

Definições usadas em vários pontos, todas calculadas pela aplicação:

- **Coletada:** `COLETADO` = SIM.
- **Primeiro contato:** a menor data entre `contato_aura.disparo_em` (Aura, "Data de envio") e o primeiro evento de
  categoria JORNADA.
- **Tentativa:** uma visita, da tabela `tentativa` (derivada de `DATA_VISn`, `EMPRESA_VISn`, `STATUS_COLETA_VISn` e,
  com o log completo, dos eventos de visita). `sucesso` vem do de-para de resultado, nunca de texto fixo no código.
- **Tipo de domicílio:** APARTAMENTO, CASA ou INDEFINIDO, de `COMPLEMENTO` e `BLOCO` (doc 03).
- **Idade:** meses entre `DATA_DESCONEXAO` e a data de corte.
- **Encerrada para análise:** coletada, ou com idade de 7 meses ou mais (saiu da janela regular).

### 5.1 Parâmetros

| Chave | Usado em | Valor inicial | Origem |
|---|---|---|---|
| `P5_X_DIAS` | Ponto 5 | 10 | Informado pela Vivo (11/12) |
| `P3_FAIXAS_DIAS` | Ponto 3 | 0 a 3, 4 a 9, 10 ou mais, sem abordagem | Preliminar |
| `P6_N_AUSENCIAS` | Ponto 6 | 2 | Preliminar |
| `P9_DIAS_ISC` | Ponto 9 | 2 (dias entre o insucesso e a coleta) | Preliminar |
| `P9_LIMIAR_PP` | Ponto 9 | 10 (pontos percentuais acima da mediana do cluster) | Preliminar |
| `REGUA_X_MESES` | Ponto 12 | 5 | Preliminar (já existe na V4) |
| `REGUA_N_VISITAS` | Pontos 12 e 14 | 3 | Preliminar (já existe na V4). Não é regra da Vivo: o número de tentativas depende do fluxo |
| `REGUA_N_PARCEIROS` | Ponto 15 | 2 | Preliminar (já existe na V4) |
| `JANELA_REGULAR_MESES` | Pontos 12 e 14 | 6 | Visão macro enviada pela Vivo em 06/11 |
| `IDADE_ENCERRAMENTO_MESES` | Ponto 15 | 25 | Visão macro enviada pela Vivo em 06/11 |
| `AMOSTRA_MINIMA` | Todos | 30 ordens por grupo | Preliminar |

Os valores preliminares existem para a tela funcionar. No retorno de 11/12 a gestora perguntou internamente se a
operação fornecerá os parâmetros dos pontos 2, 3, 8, 12, 13 e 14; não há confirmação. Quando chegarem, entram aqui e
a origem muda para "informado pela Vivo".

### Ponto 1 | Despachado fora do caminho esperado (Frente 1)

- **Pergunta:** "Identificar rupturas no processo e avaliar se a ausência de comunicação prévia impacta a
  efetividade da coleta".
- **Análise:** classificar cada ordem com pelo menos uma visita em: (a) agendada (`SITUACAO_AGENDAMENTO` = AGENDADO)
  com contato antes da primeira visita; (b) agendada sem contato registrado; (c) sem agendamento (SURPRESA) com
  contato antes da primeira visita; (d) sem agendamento e sem contato antes da primeira visita. Mostrar ordens e
  taxa de coleta por grupo, com corte por cluster e parceiro.
- **Lista:** grupo (d), ordens não coletadas.
- **Recomendação:** "Levar à Torre onde a visita sem jornada se concentra, por cluster e parceiro."
- **Medida:** coleta por grupo; ordens do grupo (d) mês a mês.
- **Destino simulado:** Torre.
- **Atenção:** a visita sem agendamento é modalidade prevista. O grupo (d) é candidato a ruptura, não ruptura
  confirmada: falta a Vivo definir a jornada prevista por perfil.

### Ponto 2 | E-mail nunca usado (Frente 1)

- **Pergunta:** "Identificar qual combinação de canais apresenta maior efetividade, considerando custo e perfil do
  cliente".
- **Análise:** por perfil (ponto 10): percentual de ordens com telefone válido na Aura (`telefone_valido`), com
  e-mail disponível (`tem_email`), e conversão das jornadas (disparos com `status` de agendamento sobre o total de
  disparos). Com o log completo, separar jornada Aura e jornada Atento.
- **Lista:** ordens não coletadas, com telefone inválido ou sem resposta em nenhuma jornada, e com e-mail disponível.
- **Recomendação:** "Usar o e-mail como canal de contingência quando a Aura não efetiva o contato."
- **Medida:** agendamento e coleta por sequência de canais.
- **Destino simulado:** Aura.
- **Não está na base recebida:** envios de e-mail e custo por canal. A tela não afirma que o e-mail "nunca foi
  usado"; mostra que há e-mail disponível e não há registro de envio na base.

### Ponto 3 | Nasceu sem agendamento (Frente 1)

- **Pergunta:** "Compreender quanto tempo levamos para abordar esses clientes e qual o impacto desse intervalo na
  recuperação".
- **Análise:** dias entre `DATA_DESCONEXAO` e o primeiro contato, nas faixas de `P3_FAIXAS_DIAS`; ordens e taxa de
  coleta por faixa. População padrão: `SITUACAO_CLIENTE` = INADIMPLENTE (a desconexão involuntária nunca nasce
  agendada). Alternativa na tela: todas as ordens.
- **Lista:** ordens sem agendamento, sem nenhum contato registrado e não coletadas, com os dias desde a desconexão.
- **Recomendação:** "Abordar dentro do prazo em que a coleta ainda se sustenta."
- **Medida:** coleta por faixa de dias até a primeira abordagem.
- **Destino simulado:** Aura.
- **Não está na base recebida:** o canal da desconexão. Não dá para separar URA e App de call center e loja entre
  os adimplentes; a tela diz isso.

### Ponto 4 | Visita antes do contato (Frente 1)

- **Pergunta:** "Identificar se a comunicação antecipada aumenta a efetividade e reduz visitas improdutivas".
- **Análise:** nas ordens com visita, comparar "com contato antes da primeira visita" e "sem contato antes": taxa de
  coleta na primeira visita e visitas por coleta. Mostrar separado para AGENDADO e SURPRESA, por perfil e cluster.
- **Lista:** ordens agendadas, com primeira visita anterior ao primeiro contato, não coletadas.
- **Recomendação:** "Contatar antes da visita onde a diferença de coleta compensa."
- **Medida:** coleta na primeira visita e visitas por coleta, com e sem contato antes.
- **Destino simulado:** Torre.

### Ponto 5 | Prometeu loja e não devolveu (Frente 1)

- **Pergunta:** "Identificar em qual momento o cliente deixa de concluir a devolução e qual abordagem apresenta
  maior conversão".
- **Análise:** ordens com `CANAL_RETENCAO` = LOJA. Curva de devolução acumulada por dia desde a escolha da loja, com
  o marco de `P5_X_DIAS`. Depois do marco: quantas têm novo disparo da Aura registrado, quantas não têm, e a
  devolução de cada grupo.
- **Lista:** loja escolhida, não devolvida, mais de `P5_X_DIAS` dias; coluna "Novo disparo da Aura: sim ou não".
- **Recomendação:** "Conferir as ordens sem novo disparo e oferecer outro canal."
- **Medida:** devolução antes e depois do marco; percentual com disparo registrado.
- **Destino simulado:** Aura.
- **Atenção:** a data da escolha da loja usa `DATA_RETENCAO_AGENDAMENTO`, leitura a confirmar com a Vivo. Se o campo
  vier vazio na base real, a tela mostra "Não está na base recebida".

### Ponto 6 | Ausência recorrente (Frente 2)

- **Pergunta:** "Identificar após quantas ausências uma nova visita deixa de ser a alternativa mais eficiente".
- **Análise:** taxa de coleta na tentativa seguinte, depois de 0, 1, 2 e 3 ausências seguidas. Ao lado: ordens que,
  depois de ausência, passaram para loja ou Correios (`CANAL_RETENCAO` diferente de PAP com escolha posterior à
  primeira visita) e a coleta delas.
- **Lista:** ordens não coletadas, canal PAP, com `P6_N_AUSENCIAS` ou mais ausências seguidas.
- **Recomendação:** "Sugerir loja ou Correios na nova jornada, em vez de repetir a visita."
- **Medida:** coleta por tentativa; coleta após a troca de modalidade. Candidato a piloto.
- **Destino simulado:** Aura.
- **Limite:** a base por ordem só traz o resultado das três primeiras visitas e da última. Acima disso, só com o log.

### Ponto 7 | Loja em prédio com portaria (Frente 2)

- **Pergunta:** "Entender quais perfis apresentam maior conversão por modalidade de devolução".
- **Análise:** taxa de coleta por tipo de domicílio e modalidade (PAP, loja, Correios), e por histórico (sem
  insucesso, com um, com dois ou mais).
- **Lista:** apartamento, canal PAP, pelo menos um insucesso, não coletada.
- **Recomendação:** "Priorizar loja ou Correios para o perfil em que eles convertem mais."
- **Medida:** coleta por modalidade e perfil.
- **Destino simulado:** Aura.
- **Não está na base recebida:** lista de lojas, distância e se o prédio tem portaria. O nome do ponto vem do e-mail
  de 04/12; a tela fala em "apartamento", que é o que o complemento permite derivar.

### Ponto 8 | Troca de parceiro mais cedo (Frente 2)

- **Pergunta:** "Identificar o momento ideal para realocação, considerando efetividade, custo e desempenho regional".
- **Análise:** nas ordens com duas ou mais visitas na janela regular: grupos "parceiro mudou na 2ª tentativa", "na
  3ª", "depois", "não mudou". Taxa de coleta e visitas por coleta de cada grupo, por cluster. A mudança é lida em
  `EMPRESA_VISn`. Mudança para parceiro do tipo ESPECIALIZADO não conta como realocação (é transição, ponto 14).
- **Lista:** não coletadas, duas ou mais visitas sem sucesso com o mesmo parceiro, parceiro abaixo da mediana de
  coleta do cluster.
- **Recomendação:** "Levar ao motor a tentativa a partir da qual realocar rende mais, por região."
- **Medida:** visitas por coleta, com e sem realocação.
- **Destino simulado:** Motor de alocação.
- **Não está na base recebida:** custo e a regra vigente de realocação.

### Ponto 9 | Parceiro fora do padrão (Frente 2)

- **Pergunta:** "Identificar comportamentos atípicos, possíveis inconsistências e oportunidades de melhoria na
  governança dos fornecedores".
- **Análise:** por parceiro e mês, da cerca eletrônica: visitas, percentual fora do raio, percentual sem
  coordenadas, e insucesso seguido de coleta (visita com `Foi Insucesso` = Sim e coleta da mesma ordem em até
  `P9_DIAS_ISC` dias). Destaque quando passa de `P9_LIMIAR_PP` acima da mediana do cluster.
- **Lista:** as ocorrências por trás do número em destaque.
- **Recomendação:** "Tratar com o parceiro a dimensão em destaque, com as ocorrências."
- **Medida:** a dimensão em destaque no mês seguinte.
- **Destino simulado:** Gestão de parceiros.
- **Atenção:** são os indicadores F2-B6 e F2-B7, já pedidos pela Vivo em 16/11. Não criar cálculo paralelo:
  reaproveitar as consultas do doc 09.

### Ponto 10 | Esforço proporcional (Frente 2)

- **Pergunta:** "Construir recomendações que orientem a priorização das ordens, os canais de comunicação e o
  esforço logístico".
- **Perfil da ordem:** combinação de cinco dimensões, todas da base: situação do cliente (adimplente ou
  inadimplente), situação do agendamento, tipo de domicílio, capital ou interior (pelo cluster), e último resultado
  de visita (sem visita, ausência, endereço, recusa). Perfis com menos de `AMOSTRA_MINIMA` ordens são agrupados em
  "Demais".
- **Potencial do perfil:** taxa de coleta nas ordens encerradas para análise.
- **Potencial da ordem:** taxa de coleta observada no perfil para a próxima tentativa (tentativa atual mais um).
  É frequência observada na própria base, com a conta à vista. Não é modelo treinado e não se chama "probabilidade".
- **Abordagem por perfil:** no perfil, comparar as abordagens observadas (canal; contato antes da visita; faixa de
  contatos) por coleta, visitas por coleta e contatos por coleta.
- **Lista:** ordens abertas do perfil, ordenadas pelo potencial.
- **Recomendação:** "Para cada perfil, a abordagem com mais coleta por esforço: prioridade, canal e modalidade."
- **Medida:** coleta por contato e por visita, por perfil. Candidato a piloto.
- **Destino simulado:** Torre.
- **Atenção:** o objetivo não é reduzir esforço sobre quem devolve menos; é escolher a abordagem por perfil. O
  potencial ordena listas, nunca exclui ordem.
- **Não está na base recebida:** custo em reais; CPF, plano e tempo de contrato.

### Ponto 11 | Vai virar backlog no fechamento (Frente 3)

- **Pergunta:** "Compreender quais características das ordens indicam maior probabilidade de recuperação antes do
  fechamento".
- **Análise:** para as safras já encerradas, dois grupos: "fechou no mês" (`DATA_COLETA` no mesmo mês de
  `DATA_DESCONEXAO`) e "virou backlog". Comparar a composição por situação do cliente, agendamento, tipo de
  domicílio, cluster, parceiro, faixa de contatos e dia da desconexão dentro do mês.
- **Lista:** ordens desconectadas no mês da data de corte, não coletadas, ordenadas pelo potencial (ponto 10).
- **Recomendação:** "Agir primeiro nas ordens com perfil de fechamento."
- **Medida:** ordens da lista que fecham no mês.
- **Destino simulado:** Torre.
- **Limite:** é comparação de características. A visão preditiva com modelo treinado fica para depois da POC.

### Ponto 12 | Régua reversa (Frente 3)

- **Pergunta:** "Identificar ordens com oportunidades de recuperação não exploradas e avaliar a efetividade das
  tentativas realizadas".
- **Análise:** distribuição de tentativas por ordem na janela regular, por perfil, e taxa de coleta por número da
  tentativa. Para cada ordem aberta: tentativas feitas contra a mediana do seu perfil.
- **Lista:** abertas, idade de `REGUA_X_MESES` ou mais e dentro da janela regular, com menos tentativas que a
  mediana do perfil.
- **Recomendação:** "Completar as tentativas enquanto a ordem está na janela regular."
- **Medida:** coleta por tentativa; ordens que saem da lista.
- **Destino simulado:** Torre.
- **Atenção:** não existe regra única de três tentativas. A referência é o que ordens parecidas receberam.

### Ponto 13 | Travada por erro de sistema (Frente 3)

- **Pergunta:** "Identificar ordens paradas por falhas sistêmicas, medir o tempo de resolução e dimensionar o
  impacto sobre a recuperação".
- **Análise:** ordens com evento de despacho com erro (`evento_despacho.resultado` = ERR ou `evento.erro_sistema`).
  Tempo até o despacho seguinte aceito; quantas seguem sem redespacho; taxa de coleta contra as ordens sem erro.
  Corte pelo texto do erro.
- **Lista:** não coletadas, com erro e sem redespacho posterior, com os dias parados.
- **Recomendação:** "Redespachar, por tipo de erro."
- **Medida:** tempo entre o erro e o redespacho.
- **Destino simulado:** Torre (sustentação).
- **Não está na base recebida:** o log de eventos de todas as ordens. Sem ele, a tela mostra o bloco de ausência.

### Ponto 14 | Backlog caro sem esgotar o regular (Frente 3)

- **Pergunta:** "Identificar o melhor momento de transição entre modalidades, considerando probabilidade de
  recuperação, custo e histórico operacional".
- **Análise:** ordens com visita de parceiro do tipo ESPECIALIZADO. Quantas tentativas tiveram no regular antes, e a
  taxa de coleta depois da transição por esse número.
- **Lista:** abertas, a até um mês do fim da janela regular, com menos de `REGUA_N_VISITAS` tentativas.
- **Recomendação:** "Completar o regular antes da transição."
- **Medida:** coleta após a transição, por tentativas anteriores.
- **Destino simulado:** Torre.
- **Não está na base recebida:** o tipo do parceiro (vem do de-para em T17, vazio até a Vivo informar), o critério de
  elegibilidade e o custo. Sem o de-para preenchido, a análise mostra o bloco de ausência.

### Ponto 15 | Checklist de esgotamento (Frente 3)

- **Pergunta:** "Identificar divergências, oportunidades de recuperação ainda existentes e situações que demandam
  regularização antes do encerramento".
- **Análise:** ordens não coletadas com idade de `IDADE_ENCERRAMENTO_MESES` ou mais. Para cada uma, o checklist: teve
  contato; teve `REGUA_N_VISITAS` ou mais visitas; passou por `REGUA_N_PARCEIROS` ou mais parceiros; não tem erro de
  despacho pendente. Grupos: histórico completo, incompleto, com divergência. Divergência: `status` da Aura "Cliente
  já devolveu" em ordem não coletada.
- **Lista:** as ordens da faixa, com o grupo e os itens em aberto. Exportável.
- **Recomendação:** "Entregar as evidências às áreas responsáveis pela decisão."
- **Medida:** ordens com histórico completo; divergências regularizadas.
- **Destino simulado:** SAP (registro de evidência, sem baixa).
- **Atenção:** a ferramenta não decide nem sugere baixa. Os critérios são da Vivo, com a Contabilidade.

## 6. Integrações simuladas

Objetivo: mostrar o fluxo fechando (a POC envia, o sistema responde) sem tocar em nenhum sistema da Vivo.

- Cinco destinos simulados: `TORRE`, `AURA`, `MOTOR`, `SAP`, `GESTAO_PARCEIROS`. Cada um é uma classe dentro da
  aplicação que implementa a interface `SistemaSimulado { Resposta receber(Lote lote); }`. Não há chamada de rede
  para fora da aplicação. Em produção de verdade, a mesma interface receberia o conector real.
- O envio grava em `integracao_simulada`: lote, sistema, o que foi enviado (identificadores de ordem, ação,
  parâmetros; nunca dado pessoal), a resposta, a situação e o protocolo.
- A resposta é determinística, calculada da base: ordens aceitas; ordens recusadas com motivo ("ordem já coletada",
  "ordem já está em lote aberto para o mesmo ponto", "ordem fora do recorte"). Protocolo no formato
  `SIM-<sistema>-<número>`. Nada de resultado aleatório.
- Em toda tela e todo arquivo: "Integração simulada".
- O que não fazer: simular que o cliente respondeu, que a visita aconteceu ou que o equipamento voltou. O único
  lugar que aplica desfecho fictício é o botão de T15, e só com base fictícia.

## 7. Agente

- **O que faz:** responde perguntas sobre o recorte, explica por que uma ordem está em uma lista, resume a análise de
  um ponto, e prepara texto para o lote (relato, rascunho, chamado). Sempre cita os campos de origem.
- **Como:** ferramentas que chamam as mesmas consultas das telas (uma por análise, uma por lista, uma para a linha do
  tempo da ordem). O modelo nunca escreve SQL e nunca recebe cadastro: só agregados e identificadores de ordem.
- **Provedor:** modelo local, hospedado junto com a POC (Spring AI com Ollama, como no kit). Decisão do Rafael em
  11/12: o SDK Violeta não será usado nesta versão. Nenhum dado sai do ambiente da POC.
- **Modo sem modelo (obrigatório):** se não houver provedor configurado, o agente responde por modelos de texto
  preenchidos com o resultado das ferramentas, para os atalhos de pergunta de cada frente. A tela mostra "Resposta
  montada por regra". Assim a demonstração não depende de um modelo estar no ar.
- **O que não faz:** não dispara, não altera ordem, não decide, não produz mensagem final ao cliente (produz
  "rascunho"; a Aura usa os modelos de mensagem da Vivo).
- **Cinco perguntas de aceite**, com a base fictícia:
  1. "Quantas ordens escolheram loja e não devolveram em 10 dias?" (bate com a lista do ponto 5)
  2. "Por que a ordem X está na lista do ponto 6?" (cita as ausências e as datas)
  3. "Qual perfil tem o maior potencial e qual abordagem funcionou melhor nele?" (bate com T9)
  4. "Quais parceiros estão fora do padrão neste mês?" (bate com T10)
  5. "O que falta no histórico da ordem Y para o encerramento?" (bate com o checklist do ponto 15)

## 8. API

Convenção do kit: todo retorno traz `campos`, `fonte`, `filtros` e `cargaEm`.

| Método e rota | Para quê |
|---|---|
| `GET /api/base` | Tipo da base, data de corte, cargas por arquivo |
| `POST /api/base/carga/{tipo}` | Envio de arquivo (`ordem`, `eventos`, `aura`, `cerca`), com `sintetica` |
| `POST /api/base/ficticia` | Carrega a base fictícia empacotada |
| `DELETE /api/base` | Apaga toda a base; exige `confirmacao=APAGAR` |
| `GET /api/cargas/{id}` | Relatório de qualidade da carga |
| `GET /api/pontos?frente=n` | Os pontos da frente com número principal e tamanho da lista |
| `GET /api/pontos/{n}/analise` | O quadro comparativo do ponto |
| `GET /api/pontos/{n}/lista` e `/csv` | A lista e a exportação |
| `POST /api/pontos/{n}/lote` | Registra o lote e chama o sistema simulado |
| `GET /api/integracoes` e `/{id}` | Caixa de saída das integrações simuladas |
| `GET /api/medida` | Lotes com piloto e comparação dos grupos |
| `POST /api/medida/{lote}/simular` | Desfecho fictício (só com base fictícia) |
| `GET /api/cobertura` | Preenchimento dos campos por ponto |
| `GET /api/perfis`, `/api/perfis/{codigo}` | Perfis, potencial e abordagens |
| `GET /api/parceiros/scorecard` | Scorecard por parceiro e mês |
| `GET /api/ordens/{id}` | Linha do tempo e histórico da ordem |
| `GET` e `PUT /api/parametros`, `/api/depara/{tipo}` | Parâmetros e de-para |
| `POST /api/agente/{frente}` | Pergunta ao agente |

Os endpoints de indicador do doc 04 continuam como estão.

## 9. Modelo de dados: o que acrescentar

Migrações novas, a partir da próxima livre (as V5 e V6 do doc 09, da Aura e da cerca, vêm antes).

- `usuario` (login).
- `carga.sintetica boolean` e `limpeza_base` (quem, quando, tipo, contagens).
- `ponto` (15 linhas: número, frente, nome, pergunta, recomendação, medida, destino simulado, `depende_de`).
- `parametro`: acrescentar `origem text` (INFORMADO_VIVO ou PRELIMINAR) e as chaves da seção 5.1.
- `acao_lote`: acrescentar `ponto_numero int`, `simulado boolean default true`, `texto text`, `semente bigint`.
  `acao_lote_ordem`: acrescentar `grupo text` (ACAO, CONTROLE ou nulo).
- `integracao_simulada` (lote, sistema, enviado jsonb, resposta jsonb, situação, protocolo, criado em).
- De-para: `de_para_resultado_visita`, `de_para_status_aura`, `de_para_ocorrencia` (doc 08), `parceiro.tipo` e
  `parceiro.transportadora_toolbox` editáveis.
- Calculados, refeitos a cada carga: `ordem_perfil` (ordem, código do perfil, potencial, tentativa atual),
  `perfil` (código, dimensões, ordens, potencial), `perfil_abordagem`, e uma view materializada por análise de ponto.
- `ordem.primeiro_contato_em` (calculado) e `ordem.data_corte` não: a data de corte fica em `carga`.

## 10. Ordem de construção

Cada onda termina com algo que roda e pode ser mostrado.

| Onda | Entrega | Telas |
|---|---|---|
| 0 | Kit compila, sobe e importa a base fictícia por linha de comando (Fases 0 a 3 do `COMECE-AQUI.md`) | nenhuma |
| 1 | Entrar, página inicial, Dados com carga, base fictícia e apagar a base, Cobertura | T0, T1, T2, T16 |
| 2 | Perfis e potencial (ponto 10), análise e lista dos pontos 10, 11, 15 e 9, tela da ordem | T5, T6, T8, T9, T10, T11, T13 |
| 3 | Lote, integrações simuladas, parâmetros e de-para | T12, T14, T17 |
| 4 | Agente, com o modo sem modelo primeiro | T7 |
| 5 | Os outros onze pontos | T3, T4, T13 |
| 6 | Medida com grupo de controle | T15 |

Se o tempo apertar, a demonstração mínima é a soma das ondas 1 a 4.

## 11. O que não fazer

- Criar coluna, aba ou arquivo novo "da Vivo" para uma análise fechar.
- Exibir número estimado onde o campo não veio.
- Chamar o potencial de "probabilidade" ou "score preditivo". Chamar comparação observada de "ganho".
- Tratar visita sem agendamento como erro.
- Sugerir ou decidir baixa de ativo.
- Chamar sistema externo, da Vivo ou não, a partir da aplicação. A exceção é o provedor do agente, que só recebe
  agregados e identificadores de ordem.
- Deixar a etiqueta "Base fictícia" de fora de qualquer tela, exportação ou captura de tela.
- Pôr dado real da Vivo no repositório, em teste, em log ou em prompt.

## 12. Ambiente: máquina virtual na GCP, em rede pública

Decisão do Rafael em 11/12: a POC sobe em uma máquina virtual na GCP, acessível pela internet. O modelo do agente roda
na mesma máquina. Duas fases, com exigências diferentes.

### Fase A: demonstração com a base fictícia

Pode subir assim que a onda 1 estiver pronta. Mínimo obrigatório, mesmo sem dado real:

- HTTPS com certificado válido. Nada em HTTP.
- Só as portas 443 e a de administração (SSH) abertas; SSH restrito por IP ou pelo acesso da própria GCP. Banco e
  Ollama nunca expostos para fora da máquina.
- Login obrigatório em todas as rotas (T0). Usuário inicial por variável de ambiente; senha forte; bloqueio depois de
  tentativas seguidas.
- Segredos (senha do banco, usuário inicial) fora do repositório.
- Etiqueta "Base fictícia" visível, como já exige a regra 4.

### Fase B: antes de a Vivo carregar a base real

A base real traz dado pessoal (nome, telefone, e-mail, endereço), gravado em claro por decisão de 11/12. O contrato
tem um acordo de proteção de dados (Anexo III). O que ele diz e que afeta o ambiente, para conferir com o jurídico
da Eng antes da carga real (este documento não é parecer jurídico):

- **Suboperador.** A subcontratação é autorizada de forma geral, desde que a Eng avise a Vivo com antecedência sobre
  a inclusão de suboperadores e dê 10 dias para oposição. O contrato não nomeia provedor de nuvem. Hospedar dado real
  na GCP coloca o Google como suboperador: avisar a Vivo antes.
- **Local dos dados.** No Anexo 3 do acordo, o local de acesso está marcado como Brasil; o local de armazenamento
  ficou em branco. Tratamento fora do território pede autorização prévia por escrito. Usar região da GCP no Brasil
  (São Paulo) para a máquina, o disco e os backups.
- **Criptografia.** As medidas de segurança do acordo pedem criptografia do dado pessoal no armazenamento e no
  trânsito. Disco e backup cifrados; HTTPS; conexão com o banco só local.
- **Acesso.** O acordo pede acesso remoto restrito e por canal seguro. Limitar o acesso à aplicação por lista de IPs
  da Vivo e da Eng, ou por VPN, em vez de deixá-la aberta à internet.
- **Incidente.** Notificação à Vivo em até 24 horas. Manter log de acesso (quem entrou, quando, de onde) e de carga
  e limpeza de base, sem dado pessoal no log.
- **Fim da POC.** Eliminar ou devolver os dados, a critério da Vivo. A função "Apagar toda a base" (T2) cobre a
  aplicação; apagar também discos e backups.

### Modelo local

- O agente usa Ollama na mesma máquina. Sem GPU, um modelo pequeno responde, mas devagar; dimensionar a máquina com o
  responsável pelo deploy depois de medir com as cinco perguntas de aceite (seção 7).
- O modo sem modelo é o que garante a demonstração se a máquina não comportar o modelo.
