-- Agregacoes: uma view materializada por indicador ou familia, na granularidade das chaves de pesquisa.
-- Refresh concorrente exige indice unico. Atualizadas por AgregacaoService.refresh() ao fim de cada carga.

-- F1-01 Ordens sem contato registrado (fatia vertical do kit)
create materialized view agg_f1_01_sem_contato as
select o.safra_mes, o.cluster, o.regional, o.uf, o.cidade, o.tipo_material, o.situacao_cliente,
       coalesce(p.nome_normalizado, 'SEM PARCEIRO') as parceiro,
       count(*)                                                                as ordens,
       count(*) filter (where o.qtde_contato_cliente = 0
                          and not exists (select 1 from evento e where e.ordem_id = o.id and e.categoria = 'JORNADA'
                                          and e.duplicado_de is null))          as sem_contato,
       count(*) filter (where not o.coletado)                                  as nao_coletadas,
       count(*) filter (where not o.coletado and o.qtde_contato_cliente = 0
                          and not exists (select 1 from evento e where e.ordem_id = o.id and e.categoria = 'JORNADA'
                                          and e.duplicado_de is null))          as nao_coletadas_sem_contato
from ordem o
left join parceiro p on p.id = o.parceiro_inicial_id
group by 1,2,3,4,5,6,7,8
with no data;
create unique index ux_agg_f1_01 on agg_f1_01_sem_contato
  (safra_mes, cluster, regional, uf, cidade, tipo_material, situacao_cliente, parceiro);

-- Registro das views para o refresh em ordem
create table agregacao (
  nome   text primary key,
  ordem  int not null,
  descricao text
);
insert into agregacao values ('agg_f1_01_sem_contato', 10, 'F1-01 Ordens sem contato registrado');
