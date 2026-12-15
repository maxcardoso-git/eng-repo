-- F1-01 passa a considerar a Aura (docs/08, secao 2.2): sem contato = QTDE_CONTATO_CLIENTE zero, sem evento JORNADA
-- e sem linha no Mailing Aura (ordem.contatos_aura, calculado a cada carga). Nunca editar a V3: recriar aqui.
drop materialized view agg_f1_01_sem_contato;

create materialized view agg_f1_01_sem_contato as
with base as (
  select o.*,
         (coalesce(o.qtde_contato_cliente, 0) = 0 and o.contatos_aura = 0
          and not exists (select 1 from evento e where e.ordem_id = o.id and e.categoria = 'JORNADA'
                          and e.duplicado_de is null)) as sem_contato
  from ordem o
)
select b.safra_mes, b.cluster, b.regional, b.uf, b.cidade, b.tipo_material, b.situacao_cliente,
       coalesce(p.nome_normalizado, 'SEM PARCEIRO')                as parceiro,
       count(*)                                                     as ordens,
       count(*) filter (where b.sem_contato)                        as sem_contato,
       count(*) filter (where not b.coletado)                       as nao_coletadas,
       count(*) filter (where not b.coletado and b.sem_contato)     as nao_coletadas_sem_contato
from base b
left join parceiro p on p.id = b.parceiro_inicial_id
group by 1,2,3,4,5,6,7,8
with no data;
create unique index ux_agg_f1_01 on agg_f1_01_sem_contato
  (safra_mes, cluster, regional, uf, cidade, tipo_material, situacao_cliente, parceiro);
