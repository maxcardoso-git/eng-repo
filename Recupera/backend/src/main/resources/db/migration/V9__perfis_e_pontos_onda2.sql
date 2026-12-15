-- Onda 2 (docs/12, secao 10): perfis e potencial (ponto 10), colunas de analise da ordem, e as views dos pontos
-- 9, 10, 11 e 15. Tudo o que esta migracao acrescenta e calculado pela aplicacao a partir da base, a cada carga
-- (RecalculoService.analise). Nenhum campo novo na base da Vivo (docs/13, secao 2).

-- Data de corte da base: a da ultima carga da base por ordem (mesma regra de BaseService.dataCorte).
create or replace function data_corte_base() returns date language sql stable as $$
  select data_corte from carga where tipo = 'BI' and concluida_em is not null and data_corte is not null
  order by concluida_em desc limit 1
$$;

-- Valor numerico de um parametro global (tabela parametro, docs/12 secao 5.1).
create or replace function param_num(p_chave text) returns numeric language sql stable as $$
  select valor from parametro where chave = p_chave and escopo = 'GLOBAL'
$$;

-- Maiusculas sem acento, para comparar textos da Vivo.
create or replace function normalizar_texto(t text) returns text language sql immutable as $$
  select upper(translate(t, 'áàâãäéèêëíìîïóòôõöúùûüçÁÀÂÃÄÉÈÊËÍÌÎÏÓÒÔÕÖÚÙÛÜÇ', 'aaaaaeeeeiiiiooooouuuucAAAAAEEEEIIIIOOOOOUUUUC'))
$$;

-- Capital ou interior (dimensao do perfil, ponto 10): sai do nome do cluster, "(UF) CIDADE". O cluster e capital quando
-- a cidade do nome e a capital da UF ("(SP) SAO PAULO CAPITAL" conta). Regra preliminar, editavel em de_para_cluster.
create table capital_uf (uf text primary key, capital text not null);
insert into capital_uf (uf, capital) values
  ('AC','RIO BRANCO'), ('AL','MACEIO'), ('AP','MACAPA'), ('AM','MANAUS'), ('BA','SALVADOR'), ('CE','FORTALEZA'),
  ('DF','BRASILIA'), ('ES','VITORIA'), ('GO','GOIANIA'), ('MA','SAO LUIS'), ('MT','CUIABA'), ('MS','CAMPO GRANDE'),
  ('MG','BELO HORIZONTE'), ('PA','BELEM'), ('PB','JOAO PESSOA'), ('PR','CURITIBA'), ('PE','RECIFE'), ('PI','TERESINA'),
  ('RJ','RIO DE JANEIRO'), ('RN','NATAL'), ('RS','PORTO ALEGRE'), ('RO','PORTO VELHO'), ('RR','BOA VISTA'),
  ('SC','FLORIANOPOLIS'), ('SP','SAO PAULO'), ('SE','ARACAJU'), ('TO','PALMAS');

create table de_para_cluster (
  cluster     text primary key,
  regiao      text not null check (regiao in ('CAPITAL','INTERIOR')),
  origem      text not null default 'PRELIMINAR' check (origem in ('PRELIMINAR','INFORMADO_VIVO')),
  alterado_por text,
  alterado_em timestamptz not null default now()
);

-- Colunas de analise da ordem, refeitas a cada carga contra a data de corte (nunca contra o relogio).
alter table ordem add column parceiro text;                 -- parceiro inicial (nome normalizado): chave do filtro "parceiro"
alter table ordem add column idade_meses int;               -- meses entre DATA_DESCONEXAO e a data de corte
alter table ordem add column faixa_idade text;              -- 0-6, 7-12, 13-24, 25+
alter table ordem add column encerrada_analise boolean not null default false;  -- coletada, ou fora da janela regular
alter table ordem add column coletada_na int;               -- numero da visita que coletou; nulo se coletou fora de visita ou nao coletou
alter table ordem add column ultimo_insucesso text;         -- NENHUM (sem visita), AUSENCIA, ENDERECO, RECUSA, OUTRO: o estado atual
alter table ordem add column regiao text;                   -- CAPITAL ou INTERIOR (de_para_cluster)
alter table ordem add column contato_antes_visita text;     -- SIM, NAO, SEM_VISITA
alter table ordem add column faixa_contatos text;           -- QTDE_CONTATO_CLIENTE: 0, 1, 2, 3+
alter table ordem add column fechou_no_mes boolean not null default false;      -- DATA_COLETA no mes de DATA_DESCONEXAO
alter table ordem add column parceiros_distintos int not null default 0;
alter table ordem add column erro_despacho_pendente boolean not null default false;
alter table ordem add column p15_grupo text;                -- COMPLETO, INCOMPLETO, DIVERGENCIA (so na faixa de encerramento)
alter table ordem add column p15_itens text[] not null default '{}';            -- CONTATO, VISITAS, PARCEIROS, ERRO_DESPACHO
alter table ordem add column potencial numeric(5,1);        -- taxa de coleta observada no perfil para a proxima visita
alter table ordem add column potencial_tentativa int;
alter table ordem add column potencial_base int;
alter table ordem add column potencial_coletadas int;
alter table ordem add column potencial_fonte text;          -- TENTATIVA, ou PERFIL quando a tentativa tem amostra pequena
create index ix_ordem_perfil on ordem(perfil);
create index ix_ordem_faixa on ordem(faixa_idade);
create index ix_ordem_p15 on ordem(p15_grupo) where p15_grupo is not null;

-- Perfil da ordem (ponto 10): cinco dimensoes da base. Codigo legivel e estavel entre cargas.
create or replace function perfil_codigo(sit text, ag text, dom text, reg text, ins text) returns text language sql immutable as $$
  select concat_ws('-',
    case when sit is null then 'ND' when sit = 'ADIMPLENTE' then 'AD' when sit = 'INADIMPLENTE' then 'IN'
         else left(regexp_replace(sit, '[^A-Z]', '', 'g'), 3) end,
    case when ag is null then 'ND' when ag = 'AGENDADO' then 'AG' when ag = 'SURPRESA' then 'SU'
         else left(regexp_replace(ag, '[^A-Z]', '', 'g'), 3) end,
    case dom when 'APARTAMENTO' then 'APT' when 'CASA' then 'CAS' else 'IND' end,
    case reg when 'CAPITAL' then 'CAP' when 'INTERIOR' then 'INT' else 'ND' end,
    case ins when 'NENHUM' then 'SEM' when 'AUSENCIA' then 'AUS' when 'ENDERECO' then 'END' when 'RECUSA' then 'REC' else 'OUT' end)
$$;

create or replace function perfil_nome(sit text, ag text, dom text, reg text, ins text) returns text language sql immutable as $$
  select concat_ws(', ',
    case when sit = 'ADIMPLENTE' then 'Adimplente' when sit = 'INADIMPLENTE' then 'Inadimplente'
         when sit is null then 'Situação não informada' else initcap(lower(sit)) end,
    case when ag = 'AGENDADO' then 'agendado' when ag = 'SURPRESA' then 'surpresa'
         when ag is null then 'agendamento não informado' else lower(ag) end,
    case dom when 'APARTAMENTO' then 'apartamento' when 'CASA' then 'casa' else 'domicílio indefinido' end,
    case reg when 'CAPITAL' then 'capital' when 'INTERIOR' then 'interior' else 'região não informada' end,
    case ins when 'NENHUM' then 'sem visita' when 'AUSENCIA' then 'após ausência' when 'ENDERECO' then 'após endereço'
             when 'RECUSA' then 'após recusa' else 'após outro insucesso' end)
$$;

create table perfil (
  codigo               text primary key,
  nome                 text not null,
  situacao_cliente     text,
  situacao_agendamento text,
  tipo_domicilio       text,
  regiao               text,
  ultimo_insucesso     text,
  ordens               int not null,
  abertas              int not null,
  encerradas           int not null,
  coletadas_encerradas int not null,
  visitas_encerradas   int not null,
  contatos_encerradas  int not null,
  passaram             int not null,     -- ordens encerradas que passaram por este perfil
  passaram_coletadas   int not null,
  potencial            numeric(5,1)      -- passaram_coletadas / passaram
);

-- Estados por que cada ordem encerrada passou: o estado antes da visita k e o perfil com o resultado da visita k - 1
-- (k = 1: sem visita). A coleta encerra a sequencia; sem coleta, o ultimo estado e o depois da ultima visita.
-- Assim o desfecho nunca entra na definicao do perfil, e uma ordem conta em todos os perfis por que passou.
create table ordem_estado (
  ordem_id           bigint not null references ordem(id) on delete cascade,
  tentativa          int    not null,
  perfil             text   not null,
  teve_visita        boolean not null,   -- houve a visita k
  coletou            boolean not null,   -- a visita k coletou
  primeiro_no_perfil boolean not null default false,
  primary key (ordem_id, tentativa)
);
create index ix_ordem_estado_perfil on ordem_estado(perfil);

-- Coleta por numero da visita, dentro do perfil (base: ordens encerradas que estavam no perfil antes da visita k e a tiveram).
create table perfil_tentativa (
  perfil     text not null,
  tentativa  int  not null,              -- 1 a 6; 6 = sexta visita ou depois
  base       int  not null,
  coletadas  int  not null,
  primary key (perfil, tentativa)
);

-- Parametros de cada ponto: o que a tela mostra com valor e origem (regra de produto 5).
create table ponto_parametro (
  ponto_numero int  not null references ponto(numero),
  chave        text not null,
  posicao      int  not null,
  primary key (ponto_numero, chave)
);
insert into ponto_parametro (ponto_numero, chave, posicao) values
  (3, 'P3_FAIXAS_DIAS', 1), (5, 'P5_X_DIAS', 1), (6, 'P6_N_AUSENCIAS', 1),
  (9, 'P9_DIAS_ISC', 1), (9, 'P9_LIMIAR_PP', 2), (9, 'AMOSTRA_MINIMA', 3),
  (10, 'AMOSTRA_MINIMA', 1), (10, 'JANELA_REGULAR_MESES', 2),
  (11, 'AMOSTRA_MINIMA', 1),
  (12, 'REGUA_X_MESES', 1), (12, 'REGUA_N_VISITAS', 2), (12, 'JANELA_REGULAR_MESES', 3),
  (14, 'REGUA_N_VISITAS', 1), (14, 'JANELA_REGULAR_MESES', 2),
  (15, 'IDADE_ENCERRAMENTO_MESES', 1), (15, 'REGUA_N_VISITAS', 2), (15, 'REGUA_N_PARCEIROS', 3);

-- Cubo da ordem: chaves de filtro, perfil e faixa de idade. Serve os paineis F2 e F3 e os cartoes dos pontos 10, 11 e 15.
create materialized view agg_ordem as
with c as (select date_trunc('month', data_corte_base())::date mes_corte)
select o.safra_mes, o.cluster, o.regional, o.uf, o.cidade, o.tipo_material, o.situacao_cliente, o.parceiro, o.perfil, o.faixa_idade,
       count(*)                                                                 as ordens,
       count(*) filter (where o.coletado)                                       as coletadas,
       count(*) filter (where o.encerrada_analise)                              as encerradas,
       count(*) filter (where o.encerrada_analise and o.coletado)               as coletadas_encerradas,
       coalesce(sum(o.qtde_tot_visita) filter (where o.encerrada_analise), 0)   as visitas_encerradas,
       coalesce(sum(o.qtde_contato_cliente) filter (where o.encerrada_analise), 0) as contatos_encerradas,
       count(*) filter (where o.safra_mes = c.mes_corte)                        as mes_corte,
       count(*) filter (where o.safra_mes = c.mes_corte and o.coletado)         as mes_corte_coletadas,
       count(*) filter (where o.p15_grupo = 'COMPLETO')                         as p15_completo,
       count(*) filter (where o.p15_grupo = 'INCOMPLETO')                       as p15_incompleto,
       count(*) filter (where o.p15_grupo = 'DIVERGENCIA')                      as p15_divergencia,
       count(*) filter (where 'CONTATO' = any(o.p15_itens))                     as p15_sem_contato,
       count(*) filter (where 'VISITAS' = any(o.p15_itens))                     as p15_poucas_visitas,
       count(*) filter (where 'PARCEIROS' = any(o.p15_itens))                   as p15_poucos_parceiros,
       count(*) filter (where 'ERRO_DESPACHO' = any(o.p15_itens))               as p15_erro_despacho
from ordem o cross join c
group by 1,2,3,4,5,6,7,8,9,10
with no data;
create unique index ux_agg_ordem on agg_ordem
  (safra_mes, cluster, regional, uf, cidade, tipo_material, situacao_cliente, parceiro, perfil, faixa_idade);

-- Potencial do perfil no recorte: ordens encerradas que passaram pelo perfil, e quantas foram coletadas.
create materialized view agg_perfil_estado as
select o.safra_mes, o.cluster, o.regional, o.uf, o.cidade, o.tipo_material, o.situacao_cliente, o.parceiro, o.faixa_idade,
       s.perfil,
       count(*)                              as passaram,
       count(*) filter (where o.coletado)    as coletadas
from ordem_estado s join ordem o on o.id = s.ordem_id
where s.primeiro_no_perfil
group by 1,2,3,4,5,6,7,8,9,10
with no data;
create unique index ux_agg_perfil_estado on agg_perfil_estado
  (safra_mes, cluster, regional, uf, cidade, tipo_material, situacao_cliente, parceiro, faixa_idade, perfil);

-- Ponto 9: cerca eletronica por parceiro e mes. Visita = ocorrencia que nao e entrega no CD. Insucesso seguido de coleta:
-- visita com "Foi Insucesso" = Sim e DATA_COLETA da mesma ordem de 0 a P9_DIAS_ISC dias depois. Aqui "parceiro" e o da
-- ocorrencia (Transportadora), nao o parceiro inicial da ordem.
create materialized view agg_p9_parceiro as
with par as (select coalesce(param_num('P9_DIAS_ISC'), 2)::int dias)
select o.safra_mes, o.cluster, o.regional, o.uf, o.cidade, o.tipo_material, o.situacao_cliente,
       coalesce(p.nome_normalizado, t.transportadora, 'SEM PARCEIRO')    as parceiro,
       date_trunc('month', t.ocorrido_em)::date                         as mes,
       count(*)                                                          as visitas,
       count(*) filter (where t.posicao = 'FORA')                        as fora,
       count(*) filter (where t.posicao = 'SEM_COORDENADAS')             as sem_coordenadas,
       count(*) filter (where t.insucesso)                               as insucessos,
       count(*) filter (where t.insucesso and o.data_coleta >= t.ocorrido_em::date
                              and o.data_coleta <= t.ocorrido_em::date + par.dias) as isc
from ocorrencia_toolbox t
join ordem o on o.id = t.ordem_id
left join parceiro p on p.id = t.parceiro_id
cross join par
where coalesce(t.motivo_normalizado, '') <> 'ENTREGUE_CD'
group by 1,2,3,4,5,6,7,8,9
with no data;
create unique index ux_agg_p9 on agg_p9_parceiro
  (safra_mes, cluster, regional, uf, cidade, tipo_material, situacao_cliente, parceiro, mes);

-- Ponto 11: nas safras ja encerradas (mes anterior ao da data de corte), fechou no mes ou virou backlog, por caracteristica.
create materialized view agg_p11_fechamento as
with c as (select date_trunc('month', data_corte_base())::date mes_corte),
b as (select o.* from ordem o cross join c where o.safra_mes < c.mes_corte)
select b.safra_mes, b.cluster, b.regional, b.uf, b.cidade, b.tipo_material, b.situacao_cliente, b.parceiro,
       x.caracteristica, x.valor,
       count(*)                               as ordens,
       count(*) filter (where b.fechou_no_mes) as fecharam
from b cross join lateral (values
  ('situacao_cliente',     coalesce(b.situacao_cliente, 'NÃO INFORMADO')),
  ('situacao_agendamento', coalesce(b.situacao_agendamento, 'NÃO INFORMADO')),
  ('tipo_domicilio',       coalesce(b.tipo_domicilio, 'INDEFINIDO')),
  ('cluster',              coalesce(b.cluster, 'NÃO INFORMADO')),
  ('parceiro',             coalesce(b.parceiro, 'SEM PARCEIRO')),
  ('faixa_contatos',       coalesce(b.faixa_contatos, '0')),
  ('dia_desconexao',       case when extract(day from b.data_desconexao) <= 10 then '1 a 10'
                                when extract(day from b.data_desconexao) <= 20 then '11 a 20' else '21 ou mais' end)
) as x(caracteristica, valor)
group by 1,2,3,4,5,6,7,8,9,10
with no data;
create unique index ux_agg_p11 on agg_p11_fechamento
  (safra_mes, cluster, regional, uf, cidade, tipo_material, situacao_cliente, parceiro, caracteristica, valor);

insert into agregacao (nome, ordem, descricao) values
  ('agg_ordem', 20, 'Cubo da ordem: paineis F2 e F3, pontos 10, 11 e 15'),
  ('agg_perfil_estado', 25, 'Ponto 10: potencial do perfil, pelas ordens que passaram por ele'),
  ('agg_p9_parceiro', 30, 'Ponto 9: cerca eletrônica por parceiro e mês'),
  ('agg_p11_fechamento', 40, 'Ponto 11: fechou no mês ou virou backlog, por característica');
