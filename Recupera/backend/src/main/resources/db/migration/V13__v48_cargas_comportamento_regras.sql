-- Pacote v4.8 (docs/15): historico de cargas (secao 7), comportamento do cliente (5.3), regras e parametros (3.5) e os
-- nomes das situacoes (secao 6).

-- ---------- Cargas da base (secao 7) ----------
-- Carga: o conjunto dos quatro arquivos, com a data de referencia ("Dados ate"). A tela mostra sempre a ultima; as
-- tabelas da base (ordem, evento, tentativa, Aura, cerca) guardam so a ultima. De cada carga fica a fotografia por ordem
-- (carga_ordem), que monta a evolucao e a medicao das acoes.
create table carga_base (
  id            bigserial primary key,
  dados_ate     date not null,
  tipo          text not null check (tipo in ('FICTICIA','REAL')),
  usuario       text,
  criada_em     timestamptz not null default now(),
  atualizada_em timestamptz not null default now(),
  ordens        int not null default 0,
  em_aberto     int not null default 0,
  coletadas     int not null default 0,
  arquivos      text[] not null default '{}'      -- ORDEM, EVENTOS, AURA, CERCA ja carregados nesta carga
);
create index ix_carga_base_dados_ate on carga_base (dados_ate desc, id desc);

alter table carga add column carga_base_id bigint references carga_base(id) on delete set null;

-- Fotografia por ordem. Sem dado pessoal: so o numero da ordem e o que a ferramenta calculou.
create table carga_ordem (
  carga_base_id bigint not null references carga_base(id) on delete cascade,
  ordem         text not null,
  coletado      boolean not null,
  data_coleta   date,
  fase          text,                 -- 0-6, 7-12, 13-24, 25+
  comportamento text,
  gatilhos      int[] not null default '{}',     -- ponto.numero das situacoes em que a ordem estava
  primary key (carga_base_id, ordem)
);

-- A base que ja estava carregada vira a primeira carga (a fotografia e montada pela aplicacao ao subir).
insert into carga_base (dados_ate, tipo, usuario, criada_em, atualizada_em, arquivos)
select c.data_corte, case when bool_and(x.sintetica) then 'FICTICIA' else 'REAL' end, min(c.usuario), min(c.concluida_em), max(x.concluida_em),
       array_agg(distinct case x.tipo when 'BI' then 'ORDEM' when 'EVENTO' then 'EVENTOS' else x.tipo end)
from carga c join carga x on x.concluida_em is not null and x.tipo in ('BI','EVENTO','AURA','CERCA')
where c.id = (select id from carga where tipo = 'BI' and concluida_em is not null and data_corte is not null
              order by concluida_em desc limit 1)
group by c.data_corte;
update carga set carga_base_id = (select max(id) from carga_base) where concluida_em is not null;

-- ---------- Acoes guardam o numero da ordem (a ordem e recriada a cada carga) ----------
alter table acao_lote_ordem add column ordem text;
update acao_lote_ordem ao set ordem = o.ordem_id_bi from ordem o where o.id = ao.ordem_id;
delete from acao_lote_ordem where ordem is null;
alter table acao_lote_ordem drop constraint acao_lote_ordem_pkey;
alter table acao_lote_ordem drop column ordem_id;
alter table acao_lote_ordem alter column ordem set not null;
alter table acao_lote_ordem add primary key (acao_lote_id, ordem);
drop index if exists ix_acao_lote_ordem_ordem;
create index ix_acao_lote_ordem_ordem on acao_lote_ordem (ordem);

-- ---------- Comportamento do cliente (secao 5.3) ----------
-- Cada ordem entra em um so, pela primeira visita e pela primeira resposta a Aura. Nomes e regras ficam aqui, editaveis em
-- Regras e parametros; a primeira linha (por posicao) que casa com a ordem vale.
create table comportamento (
  codigo        text primary key,
  posicao       int not null unique,
  nome          text not null,
  vis1          text,       -- resultado da primeira visita (de-para): COLETA, AUSENCIA, ENDERECO, RECUSA, OUTRO; SEM_VISITA; nulo = qualquer
  aura1         text check (aura1 in ('AGENDADO','NAO_AGENDADO')),  -- primeira resposta a Aura; nulo = qualquer
  canais        text[],     -- CANAL_RETENCAO aceitos; nulo = qualquer
  com_insucesso boolean not null default false,   -- tem "o que foi feito depois" e potencial observado
  regra         text not null,                    -- a regra em frase, para a tela
  alterado_por  text,
  alterado_em   timestamptz
);
insert into comportamento (codigo, posicao, nome, vis1, aura1, canais, com_insucesso, regra) values
  ('ENTREGOU',      1, 'Entregou na primeira visita',          'COLETA',     null,           null, false,
   'Primeira visita com coleta (STATUS_COLETA_VIS1)'),
  ('NAO_RESPONDEU', 2, 'Não respondeu e não estava em casa',   'AUSENCIA',   'NAO_AGENDADO', null, true,
   'Primeira visita com cliente ausente; a primeira resposta à Aura não foi agendamento, ou não houve registro'),
  ('AGENDOU',       3, 'Agendou e não estava em casa',         'AUSENCIA',   'AGENDADO',     null, true,
   'Primeira visita com cliente ausente; a primeira resposta à Aura foi agendamento (status_cliente = AGENDADO)'),
  ('ENDERECO',      4, 'Endereço não localizado',              'ENDERECO',   null,           null, true,
   'Primeira visita com endereço insuficiente ou incorreto'),
  ('RECUSA',        5, 'Recusou entregar',                     'RECUSA',     null,           null, true,
   'Primeira visita com recusa'),
  ('LOJA_CORREIOS', 6, 'Escolheu loja ou Correios',            'SEM_VISITA', null,  '{LOJA,CORREIOS}', false,
   'Sem visita; CANAL_RETENCAO = LOJA ou CORREIOS'),
  ('SEM_VISITA',    7, 'Ainda sem visita',                     'SEM_VISITA', null,           null, false,
   'Sem visita; CANAL_RETENCAO = PAP'),
  ('OUTRO',         8, 'Outro resultado na primeira visita',   null,         null,           null, true,
   'Primeira visita com resultado fora dos grupos acima (terceiros, descarte, equipamento ativo)');

alter table ordem add column comportamento text;
create index ix_ordem_comportamento on ordem (comportamento);
alter table ordem add column aura1 text;   -- primeira resposta a Aura: status_cliente do ultimo registro do primeiro dia de disparo

-- ---------- Regras e parametros (secao 3.5) ----------
alter table parametro drop constraint parametro_origem_check;
alter table parametro add constraint parametro_origem_check check (origem in ('PRELIMINAR','INFORMADO_VIVO','AGUARDA_VIVO'));
alter table parametro add column tema text;
alter table parametro add column frase text;        -- texto da tela; {valor} marca onde entra o valor
alter table parametro add column posicao int;
alter table parametro add column editavel boolean not null default true;

update parametro set tema = 'AUDITORIA', posicao = 10, frase = 'Loja sem devolução: considerar depois de {valor} dias da escolha',
       usado_em = 'Escolheram a loja e não devolveram em 10 dias' where chave = 'P5_X_DIAS';
update parametro set tema = 'AUDITORIA', posicao = 20, frase = 'Tempo até a primeira abordagem, em faixas de dias: {valor}',
       usado_em = 'Sem agendamento e sem nenhum contato até agora' where chave = 'P3_FAIXAS_DIAS';
update parametro set tema = 'CLUSTERIZACAO', posicao = 30, frase = 'Ausência recorrente: a partir de {valor} ausências seguidas',
       usado_em = 'Cliente ausente duas vezes seguidas ou mais' where chave = 'P6_N_AUSENCIAS';
update parametro set tema = 'CLUSTERIZACAO', posicao = 40, frase = 'Insucesso seguido de coleta: coleta em até {valor} dias depois do insucesso',
       usado_em = 'Parceiros fora do padrão nos últimos 3 meses; aba Parceiros' where chave = 'P9_DIAS_ISC';
update parametro set tema = 'CLUSTERIZACAO', posicao = 50, frase = 'Parceiro fora do padrão: {valor} pontos acima da mediana da região',
       usado_em = 'Parceiros fora do padrão nos últimos 3 meses' where chave = 'P9_LIMIAR_PP';
update parametro set tema = 'FUNERAL', posicao = 90, frase = 'Recuperação interna até {valor} meses',
       usado_em = 'Fases do fluxo de baixa; Com 5 a 6 meses e menos tentativas que ordens parecidas' where chave = 'JANELA_REGULAR_MESES';
update parametro set tema = 'FUNERAL', posicao = 100, frase = 'Baixa definitiva a partir de {valor} meses',
       usado_em = 'Baixa definitiva: histórico completo, incompleto e com divergência' where chave = 'IDADE_ENCERRAMENTO_MESES';
update parametro set tema = 'FUNERAL', posicao = 110, frase = 'Histórico completo exige {valor} visitas ou mais',
       usado_em = 'Baixa definitiva; Com 5 a 6 meses e menos tentativas que ordens parecidas; Indo para o especializado com poucas tentativas no regular'
 where chave = 'REGUA_N_VISITAS';
update parametro set tema = 'FUNERAL', posicao = 120, frase = 'Histórico completo exige {valor} parceiros ou mais',
       usado_em = 'Baixa definitiva: histórico completo, incompleto e com divergência' where chave = 'REGUA_N_PARCEIROS';
update parametro set tema = 'FUNERAL', posicao = 130, frase = 'Menos tentativas que ordens parecidas: olhar a partir de {valor} meses',
       usado_em = 'Com 5 a 6 meses e menos tentativas que ordens parecidas' where chave = 'REGUA_X_MESES';
update parametro set tema = 'GERAL', posicao = 140, frase = 'Só comparar grupos com pelo menos {valor} ordens',
       usado_em = 'Todas as comparações e o potencial observado' where chave = 'AMOSTRA_MINIMA';

insert into parametro (chave, escopo, valor, valor_texto, descricao, unidade, usado_em, origem, origem_nota, tema, frase, posicao, editavel) values
  ('TROCA_N_FALHAS', 'GLOBAL', 2, null, 'Visitas sem sucesso com o mesmo parceiro a partir das quais a troca é sugerida', 'visitas',
   'Mesmo parceiro sem sucesso e abaixo do desempenho típico da região', 'PRELIMINAR', null, 'CLUSTERIZACAO',
   'Troca de parceiro: sugerir depois de {valor} visitas sem sucesso com o mesmo parceiro', 60, true),
  ('TROCA_CRITERIO', 'GLOBAL', null, 'o de mais coleta por visita na região', 'Critério do parceiro sugerido na troca', null,
   'Mesmo parceiro sem sucesso e abaixo do desempenho típico da região; aba Parceiros', 'PRELIMINAR', 'Fixo nesta versão',
   'CLUSTERIZACAO', 'Parceiro sugerido na troca: {valor}', 70, false),
  ('ESPECIALIZADOS_FORA', 'GLOBAL', null, 'depende da classificação', 'Parceiros especializados ficam fora da comparação', null,
   'Parceiros fora do padrão; Mesmo parceiro sem sucesso; aba Parceiros', 'AGUARDA_VIVO', 'Classificação dos parceiros, abaixo',
   'CLUSTERIZACAO', 'Parceiros especializados ficam fora da comparação: {valor}', 80, false),
  ('PILOTO_DIVISAO', 'GLOBAL', 50, null, 'Parte das ordens do envio que recebe a ação; o resto fica como controle', '% na ação',
   'Confirmar envio', 'PRELIMINAR', null, 'GERAL', 'Envio em piloto: {valor}% das ordens recebem a ação e o resto fica como controle',
   150, true);

alter table parametro_historico add column motivo text;
alter table parametro_historico add column regra text;      -- o texto da regra na tela, no momento da mudanca
alter table parametro_historico add column tipo text not null default 'PARAMETRO'
  check (tipo in ('PARAMETRO','COMPORTAMENTO','DE_PARA','PARCEIRO','DESTINO'));

-- Classificacao dos parceiros: a ferramenta nao classifica pelo nome (secao 11). A classificacao ficticia sai.
update parceiro set tipo = 'REGULAR', tipo_origem = 'PRELIMINAR', alterado_por = null, alterado_em = null
 where tipo_origem = 'FICTICIO';

-- ---------- Situacoes (secao 6): nome em frase, acao sugerida, destino, ordem na tela ----------
alter table ponto add column slug text unique;
alter table ponto add column posicao int;
alter table ponto add column ativo boolean not null default true;
alter table ponto add column acao text;

update ponto set slug = 'loja-sem-devolucao', posicao = 1, nome = 'Escolheram a loja e não devolveram em 10 dias',
       acao = 'Conferir as ordens sem novo disparo e oferecer outro canal' where numero = 5;
update ponto set slug = 'email-disponivel', posicao = 2, nome = 'Sem resposta na Aura, mas com e-mail disponível',
       acao = 'Usar o e-mail como canal de contingência' where numero = 2;
update ponto set slug = 'sem-agendamento-sem-contato', posicao = 3, nome = 'Sem agendamento e sem nenhum contato até agora',
       acao = 'Abordar o cliente enquanto a coleta ainda se sustenta' where numero = 3;
update ponto set slug = 'visitadas-sem-contato-antes', posicao = 4, nome = 'Visitadas sem agendamento e sem contato antes da visita',
       acao = 'Levar à Torre onde isso se concentra, por região e parceiro' where numero = 1;
update ponto set slug = 'visitadas-antes-do-contato', posicao = 5, nome = 'Agendadas, mas visitadas antes do primeiro contato',
       acao = 'Contatar antes da visita' where numero = 4;
update ponto set slug = 'ausente-duas-vezes', posicao = 6, nome = 'Cliente ausente duas vezes seguidas ou mais',
       acao = 'Sugerir loja ou Correios na nova jornada, em vez de repetir a visita' where numero = 6;
update ponto set slug = 'apartamento-com-insucesso', posicao = 7, nome = 'Apartamento com insucesso na visita',
       acao = 'Priorizar loja ou Correios onde eles convertem mais' where numero = 7;
update ponto set slug = 'mesmo-parceiro-sem-sucesso', posicao = 8,
       nome = 'Mesmo parceiro sem sucesso e abaixo do desempenho típico da região',
       acao = 'Levar ao motor a tentativa a partir da qual realocar rende mais' where numero = 8;
update ponto set slug = 'parceiros-fora-do-padrao', posicao = 9, nome = 'Parceiros fora do padrão nos últimos 3 meses',
       acao = 'Tratar com o parceiro o ponto em destaque, com as ocorrências' where numero = 9;
update ponto set slug = 'esforco-proporcional', posicao = 10, ativo = false, nome = 'Esforço proporcional',
       acao = 'Virou a tela de Clusterização e o potencial observado' where numero = 10;
update ponto set slug = 'abertas-no-mes', posicao = 11, nome = 'Desconectadas no mês e ainda abertas',
       acao = 'Agir nestas ordens antes do fechamento do mês' where numero = 11;
update ponto set slug = 'erro-de-despacho', posicao = 12, nome = 'Travadas por erro de despacho, sem redespacho',
       acao = 'Redespachar, por tipo de erro', destino_rotulo = 'Torre' where numero = 13;
update ponto set slug = 'menos-tentativas', posicao = 13, nome = 'Com 5 a 6 meses e menos tentativas que ordens parecidas',
       acao = 'Completar as tentativas enquanto a ordem está na recuperação interna' where numero = 12;
update ponto set slug = 'transicao-especializado', posicao = 14, nome = 'Indo para o especializado com poucas tentativas no regular',
       acao = 'Completar o regular antes da transição' where numero = 14;
update ponto set slug = 'baixa-definitiva', posicao = 15, nome = 'Baixa definitiva: histórico completo, incompleto e com divergência',
       acao = 'Entregar as evidências a quem decide a baixa', destino_rotulo = 'SAP' where numero = 15;
alter table ponto alter column slug set not null;
alter table ponto alter column posicao set not null;
alter table ponto alter column acao set not null;

-- Filtro de parceiro: PARCEIRO_FINAL (secao 3.2). A coluna ordem.parceiro passa a ser o parceiro final (AnaliseService);
-- a view da F1-01, que usava o inicial, acompanha.
drop materialized view agg_f1_01_sem_contato;
create materialized view agg_f1_01_sem_contato as
with base as (
  select o.*, coalesce(o.qtde_contato_cliente, 0) = 0 and o.contatos_aura = 0
              and not exists (select 1 from evento e where e.ordem_id = o.id and e.categoria = 'JORNADA' and e.duplicado_de is null) sem_contato
  from ordem o)
select b.safra_mes, b.cluster, b.regional, b.uf, b.cidade, b.tipo_material, b.situacao_cliente,
       coalesce(p.nome_normalizado, 'SEM PARCEIRO') as parceiro,
       count(*) as ordens,
       count(*) filter (where b.sem_contato) as sem_contato,
       count(*) filter (where not b.coletado) as nao_coletadas,
       count(*) filter (where not b.coletado and b.sem_contato) as nao_coletadas_sem_contato
from base b left join parceiro p on p.id = b.parceiro_final_id
group by 1, 2, 3, 4, 5, 6, 7, 8
with no data;
create unique index ux_agg_f1_01 on agg_f1_01_sem_contato
  (safra_mes, cluster, regional, uf, cidade, tipo_material, situacao_cliente, parceiro);
