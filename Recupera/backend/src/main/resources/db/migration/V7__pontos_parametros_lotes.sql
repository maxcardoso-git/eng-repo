-- Os quinze pontos (docs/12, secoes 1 e 5), parametros com origem (5.1), lote e integracao simulada (secao 6).

create table ponto (
  numero        int primary key check (numero between 1 and 15),
  frente        int not null check (frente in (1, 2, 3)),
  nome          text not null,
  pergunta      text not null,             -- texto da Vivo no retorno de 11/12
  recomendacao  text not null,             -- texto fixo
  medida        text not null,
  destino       text not null check (destino in ('TORRE','AURA','MOTOR','SAP','GESTAO_PARCEIROS')),
  destino_rotulo text not null,
  depende_de    text[] not null default '{}',   -- ORDEM, EVENTOS, AURA, CERCA, PARCEIRO_TIPO
  atencao       text,
  faltas        text[] not null default '{}',   -- "Nao esta na base recebida" (docs/13, secao 5)
  piloto        boolean not null default false
);

insert into ponto (numero, frente, nome, pergunta, recomendacao, medida, destino, destino_rotulo, depende_de, atencao, faltas, piloto) values
(1, 1, 'Despachado fora do caminho esperado',
 'Identificar rupturas no processo e avaliar se a ausência de comunicação prévia impacta a efetividade da coleta',
 'Levar à Torre onde a visita sem jornada se concentra, por cluster e parceiro.',
 'Coleta por grupo; ordens sem agendamento e sem contato antes da visita, mês a mês.',
 'TORRE', 'Torre', '{ORDEM,AURA}',
 'A visita sem agendamento é modalidade prevista. O grupo sem agendamento e sem contato é candidato a ruptura, não ruptura confirmada: falta a definição da jornada prevista por perfil.',
 '{"A jornada prevista para cada perfil"}', false),
(2, 1, 'E-mail nunca usado',
 'Identificar qual combinação de canais apresenta maior efetividade, considerando custo e perfil do cliente',
 'Usar o e-mail como canal de contingência quando a Aura não efetiva o contato.',
 'Agendamento e coleta por sequência de canais.',
 'AURA', 'Aura', '{ORDEM,AURA}',
 'A base mostra e-mail disponível e nenhum registro de envio. Não é possível afirmar que o e-mail nunca foi usado.',
 '{"Envios de e-mail","Custo por canal","Regra de contingência"}', false),
(3, 1, 'Nasceu sem agendamento',
 'Compreender quanto tempo levamos para abordar esses clientes e qual o impacto desse intervalo na recuperação',
 'Abordar dentro do prazo em que a coleta ainda se sustenta.',
 'Coleta por faixa de dias até a primeira abordagem.',
 'AURA', 'Aura', '{ORDEM,AURA}',
 'A base não traz o canal da desconexão. Entre os adimplentes não é possível separar URA e App de call center e loja.',
 '{"O canal da desconexão (URA, App, call center, loja)","Prazo e tentativas da régua"}', false),
(4, 1, 'Visita antes do contato',
 'Identificar se a comunicação antecipada aumenta a efetividade e reduz visitas improdutivas',
 'Contatar antes da visita onde a diferença de coleta compensa.',
 'Coleta na primeira visita e visitas por coleta, com e sem contato antes.',
 'TORRE', 'Torre', '{ORDEM,AURA}', null,
 '{"A hora da visita só existe na cerca, para os parceiros que registram"}', false),
(5, 1, 'Prometeu loja e não devolveu',
 'Identificar em qual momento o cliente deixa de concluir a devolução e qual abordagem apresenta maior conversão',
 'Conferir as ordens sem novo disparo e oferecer outro canal.',
 'Devolução antes e depois do marco; percentual com disparo registrado.',
 'AURA', 'Aura', '{ORDEM,AURA}',
 'A data da escolha da loja usa DATA_RETENCAO_AGENDAMENTO, leitura a confirmar.',
 '{"A data da escolha da loja (hipótese: DATA_RETENCAO_AGENDAMENTO, a confirmar)"}', false),
(6, 2, 'Ausência recorrente',
 'Identificar após quantas ausências uma nova visita deixa de ser a alternativa mais eficiente',
 'Sugerir loja ou Correios na nova jornada, em vez de repetir a visita.',
 'Coleta por tentativa; coleta após a troca de modalidade.',
 'AURA', 'Aura', '{ORDEM}',
 'A base por ordem só traz o resultado das três primeiras visitas e da última. Acima disso, só com o log de eventos.',
 '{"O resultado de cada visita acima da terceira (a base traz só a última)"}', true),
(7, 2, 'Loja em prédio com portaria',
 'Entender quais perfis apresentam maior conversão por modalidade de devolução',
 'Priorizar loja ou Correios para o perfil em que eles convertem mais.',
 'Coleta por modalidade e perfil.',
 'AURA', 'Aura', '{ORDEM}',
 'A análise usa apartamento, que é o que o complemento do endereço permite derivar.',
 '{"Lista de lojas e distância até o cliente","Se o prédio tem portaria"}', false),
(8, 2, 'Troca de parceiro mais cedo',
 'Identificar o momento ideal para realocação, considerando efetividade, custo e desempenho regional',
 'Levar ao motor a tentativa a partir da qual realocar rende mais, por região.',
 'Visitas por coleta, com e sem realocação.',
 'MOTOR', 'Motor de alocação', '{ORDEM}', null,
 '{"Custo da visita","Regra vigente de realocação","Tipo do parceiro"}', false),
(9, 2, 'Parceiro fora do padrão',
 'Identificar comportamentos atípicos, possíveis inconsistências e oportunidades de melhoria na governança dos fornecedores',
 'Tratar com o parceiro a dimensão em destaque, com as ocorrências.',
 'A dimensão em destaque no mês seguinte.',
 'GESTAO_PARCEIROS', 'Gestão de parceiros', '{ORDEM,CERCA}', null,
 '{"De-para completo entre parceiro e transportadora","Foto da visita"}', false),
(10, 2, 'Esforço proporcional',
 'Construir recomendações que orientem a priorização das ordens, os canais de comunicação e o esforço logístico',
 'Para cada perfil, a abordagem com mais coleta por esforço: prioridade, canal e modalidade.',
 'Coleta por contato e por visita, por perfil.',
 'TORRE', 'Torre', '{ORDEM}',
 'O objetivo não é reduzir esforço sobre quem devolve menos; é escolher a abordagem por perfil. O potencial ordena listas, nunca exclui ordem.',
 '{"Custo em reais","CPF, plano e tempo de contrato do cliente"}', true),
(11, 3, 'Vai virar backlog no fechamento',
 'Compreender quais características das ordens indicam maior probabilidade de recuperação antes do fechamento',
 'Agir primeiro nas ordens com perfil de fechamento.',
 'Ordens da lista que fecham no mês.',
 'TORRE', 'Torre', '{ORDEM}',
 'É comparação de características. A visão preditiva com modelo treinado não faz parte desta versão.',
 '{"Mais de uma safra completa na amostra recebida"}', false),
(12, 3, 'Régua reversa',
 'Identificar ordens com oportunidades de recuperação não exploradas e avaliar a efetividade das tentativas realizadas',
 'Completar as tentativas enquanto a ordem está na janela regular.',
 'Coleta por tentativa; ordens que saem da lista.',
 'TORRE', 'Torre', '{ORDEM}',
 'Não existe regra única de três tentativas. A referência é o que ordens parecidas receberam.',
 '{"Regras de tentativas por fluxo"}', false),
(13, 3, 'Travada por erro de sistema',
 'Identificar ordens paradas por falhas sistêmicas, medir o tempo de resolução e dimensionar o impacto sobre a recuperação',
 'Redespachar, por tipo de erro.',
 'Tempo entre o erro e o redespacho.',
 'TORRE', 'Torre (sustentação)', '{ORDEM,EVENTOS}', null,
 '{"O log de eventos de todas as ordens","Responsáveis pela tratativa"}', false),
(14, 3, 'Backlog caro sem esgotar o regular',
 'Identificar o melhor momento de transição entre modalidades, considerando probabilidade de recuperação, custo e histórico operacional',
 'Completar o regular antes da transição.',
 'Coleta após a transição, por tentativas anteriores.',
 'TORRE', 'Torre', '{ORDEM,PARCEIRO_TIPO}', null,
 '{"O tipo do parceiro","Critério de elegibilidade","Custo do especializado"}', false),
(15, 3, 'Checklist de esgotamento',
 'Identificar divergências, oportunidades de recuperação ainda existentes e situações que demandam regularização antes do encerramento',
 'Entregar as evidências às áreas responsáveis pela decisão.',
 'Ordens com histórico completo; divergências regularizadas.',
 'SAP', 'SAP (registro de evidência, sem baixa)', '{ORDEM,AURA}',
 'A ferramenta não decide nem sugere baixa. Os critérios são da Vivo, com a Contabilidade.',
 '{"Critérios de baixa com a Contabilidade","Status do ativo no SAP","Log de eventos de todas as ordens"}', false);

-- Campos de origem de cada ponto (docs/13, secao 5): alimentam o rodape "Campos" e a tela Cobertura dos dados.
-- arquivo: ORDEM, EVENTOS, AURA, CERCA. campo: nome da coluna como vem da Vivo.
create table ponto_campo (
  ponto_numero int  not null references ponto(numero),
  arquivo      text not null check (arquivo in ('ORDEM','EVENTOS','AURA','CERCA')),
  campo        text not null,
  posicao      int  not null,
  primary key (ponto_numero, arquivo, campo)
);
insert into ponto_campo (ponto_numero, arquivo, campo, posicao)
select n, arquivo, campo, ordinality::int
from (values
  (1,  'ORDEM:SITUACAO_AGENDAMENTO|ORDEM:DATA_VIS1|ORDEM:COLETADO|AURA:Data de envio|EVENTOS:EVENTO'),
  (2,  'AURA:telefone válido|AURA:email|AURA:status|ORDEM:QTDE_CONTATO_CLIENTE'),
  (3,  'ORDEM:DATA_DESCONEXAO|ORDEM:SITUACAO_CLIENTE|ORDEM:SITUACAO_AGENDAMENTO|AURA:Data de envio'),
  (4,  'ORDEM:DATA_VIS1|ORDEM:STATUS_COLETA_VIS1|ORDEM:QTDE_TOT_VISITA|ORDEM:SITUACAO_AGENDAMENTO|AURA:Data de envio'),
  (5,  'ORDEM:CANAL_RETENCAO|ORDEM:DATA_RETENCAO_AGENDAMENTO|ORDEM:DATA_COLETA|ORDEM:STATUS_RETENCAO|AURA:Data de envio'),
  (6,  'ORDEM:STATUS_COLETA_VIS1|ORDEM:STATUS_COLETA_VIS2|ORDEM:STATUS_COLETA_VIS3|ORDEM:STATUS_COLETA_VIS_M3|ORDEM:CANAL_RETENCAO|ORDEM:COLETADO'),
  (7,  'ORDEM:COMPLEMENTO|ORDEM:BLOCO|ORDEM:CANAL_RETENCAO|ORDEM:PARCEIRO_COLETA|ORDEM:RETIDO_CORREIOS_LOJA'),
  (8,  'ORDEM:EMPRESA_VIS1|ORDEM:EMPRESA_VIS2|ORDEM:EMPRESA_VIS3|ORDEM:EMPRESA_VIS_M3|ORDEM:STATUS_REALOCACAO|ORDEM:CLUSTER|ORDEM:COLETADO'),
  (9,  'CERCA:Status|CERCA:Foi Insucesso|CERCA:Transportadora|CERCA:Data Ocorrência|CERCA:Distância (metros)|ORDEM:DATA_COLETA'),
  (10, 'ORDEM:SITUACAO_CLIENTE|ORDEM:SITUACAO_AGENDAMENTO|ORDEM:COMPLEMENTO|ORDEM:CLUSTER|ORDEM:STATUS_COLETA_VIS1|ORDEM:QTDE_CONTATO_CLIENTE|ORDEM:QTDE_TOT_VISITA|AURA:status'),
  (11, 'ORDEM:DATA_DESCONEXAO|ORDEM:DATA_COLETA|ORDEM:SITUACAO_CLIENTE|ORDEM:SITUACAO_AGENDAMENTO|ORDEM:COMPLEMENTO|ORDEM:CLUSTER'),
  (12, 'ORDEM:QTDE_TOT_VISITA|ORDEM:DATA_DESCONEXAO|ORDEM:COLETADO'),
  (13, 'EVENTOS:EVENTO|EVENTOS:STATUS|EVENTOS:DATA_INPUT|EVENTOS:RETORNO_IOP_COMPLETO'),
  (14, 'ORDEM:DATA_VIS1|ORDEM:EMPRESA_VIS1|ORDEM:DATA_VIS2|ORDEM:EMPRESA_VIS2|ORDEM:DATA_VIS3|ORDEM:EMPRESA_VIS3|ORDEM:DATA_DESCONEXAO|ORDEM:COLETADO'),
  (15, 'ORDEM:DATA_DESCONEXAO|ORDEM:COLETADO|ORDEM:QTDE_TOT_VISITA|ORDEM:QTDE_CONTATO_CLIENTE|AURA:status|EVENTOS:EVENTO')
) as p(n, lista),
lateral unnest(string_to_array(lista, '|')) with ordinality as c(item, ordinality),
lateral (select split_part(item, ':', 1) as arquivo, substr(item, length(split_part(item, ':', 1)) + 2) as campo) x;

-- Parametros: origem a vista (regra de produto 5). Valor numerico ou texto (faixas).
alter table parametro alter column valor drop not null;
alter table parametro add column valor_texto text;
alter table parametro add column descricao text;
alter table parametro add column unidade text;
alter table parametro add column usado_em text;
alter table parametro add column origem text not null default 'PRELIMINAR' check (origem in ('PRELIMINAR','INFORMADO_VIVO'));
alter table parametro add column origem_nota text;

update parametro set descricao = 'Idade a partir da qual a ordem aberta entra na régua', unidade = 'meses', usado_em = 'Ponto 12'
 where chave = 'REGUA_X_MESES';
update parametro set descricao = 'Tentativas de referência. Não é regra da Vivo: o número de tentativas depende do fluxo',
       unidade = 'visitas', usado_em = 'Pontos 12, 14 e 15' where chave = 'REGUA_N_VISITAS';
update parametro set descricao = 'Parceiros distintos esperados no histórico', unidade = 'parceiros', usado_em = 'Ponto 15'
 where chave = 'REGUA_N_PARCEIROS';

insert into parametro (chave, escopo, valor, valor_texto, descricao, unidade, usado_em, origem, origem_nota) values
  ('P5_X_DIAS', 'GLOBAL', 10, null, 'Dias depois da escolha da loja para considerar a devolução em atraso', 'dias', 'Ponto 5',
   'INFORMADO_VIVO', 'Informado pela Vivo em 11/12'),
  ('P3_FAIXAS_DIAS', 'GLOBAL', null, '3,9', 'Limites das faixas de dias até a primeira abordagem: 0 a 3, 4 a 9, 10 ou mais',
   'dias', 'Ponto 3', 'PRELIMINAR', null),
  ('P6_N_AUSENCIAS', 'GLOBAL', 2, null, 'Ausências seguidas a partir das quais a ordem entra na lista', 'ausências', 'Ponto 6',
   'PRELIMINAR', null),
  ('P9_DIAS_ISC', 'GLOBAL', 2, null, 'Dias entre o insucesso e a coleta para contar como insucesso seguido de coleta', 'dias',
   'Ponto 9', 'PRELIMINAR', null),
  ('P9_LIMIAR_PP', 'GLOBAL', 10, null, 'Pontos percentuais acima da mediana do cluster para destacar o parceiro',
   'pontos percentuais', 'Ponto 9', 'PRELIMINAR', null),
  ('JANELA_REGULAR_MESES', 'GLOBAL', 6, null, 'Duração da janela regular de coleta', 'meses', 'Pontos 12 e 14',
   'INFORMADO_VIVO', 'Visão macro enviada pela Vivo em 06/11'),
  ('IDADE_ENCERRAMENTO_MESES', 'GLOBAL', 25, null, 'Idade a partir da qual a ordem entra no histórico para o encerramento',
   'meses', 'Ponto 15', 'INFORMADO_VIVO', 'Visão macro enviada pela Vivo em 06/11'),
  ('AMOSTRA_MINIMA', 'GLOBAL', 30, null, 'Ordens por grupo abaixo das quais a comparação aparece como amostra pequena',
   'ordens', 'Todos os pontos', 'PRELIMINAR', null);

create table parametro_historico (
  id           bigserial primary key,
  chave        text not null,
  escopo       text not null,
  valor_antes  text,
  valor_depois text,
  alterado_por text not null,
  alterado_em  timestamptz not null default now()
);

-- Lote: registro do que foi preparado e disparado (sempre simulado).
alter table acao_lote add column ponto_numero int references ponto(numero);
alter table acao_lote add column simulado boolean not null default true;
alter table acao_lote add column texto text;                 -- relato, rascunho ou texto de chamado, editado pelo usuario
alter table acao_lote add column semente bigint;             -- semente do sorteio do piloto
alter table acao_lote add column piloto boolean not null default false;
alter table acao_lote add column parametros jsonb not null default '{}'::jsonb;
alter table acao_lote add column data_corte date;            -- data de corte da base no momento do lote
alter table acao_lote_ordem add column grupo text check (grupo in ('ACAO','CONTROLE'));
-- situacao da ordem no momento do lote, para a tela Medida comparar com a carga seguinte
alter table acao_lote_ordem add column coletado_no_lote boolean;
alter table acao_lote_ordem add column visitas_no_lote int;
alter table acao_lote_ordem add column contatos_no_lote int;
alter table acao_lote_ordem add column aceita boolean;       -- resposta do sistema simulado
alter table acao_lote_ordem add column motivo_recusa text;
-- desfecho ficticio aplicado pelo botao "Simular a proxima carga" (so com base ficticia)
alter table acao_lote_ordem add column desfecho_simulado jsonb;

-- Integracao simulada: caixa de saida. Nenhum sistema da Vivo e acionado.
create table integracao_simulada (
  id          bigserial primary key,
  acao_lote_id bigint not null unique references acao_lote(id) on delete cascade,
  sistema     text not null check (sistema in ('TORRE','AURA','MOTOR','SAP','GESTAO_PARCEIROS')),
  enviado     jsonb not null,      -- identificadores de ordem, acao e parametros. Nunca dado pessoal
  resposta    jsonb not null,
  situacao    text not null check (situacao in ('ACEITO','ACEITO_PARCIAL','RECUSADO')),
  protocolo   text not null unique,
  criado_em   timestamptz not null default now()
);
create sequence integracao_protocolo_seq;
