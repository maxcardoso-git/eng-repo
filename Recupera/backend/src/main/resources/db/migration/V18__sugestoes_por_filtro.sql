-- docs/16, item 2.5: as sugestoes da IA respeitam a barra de filtros. Cada combinacao de filtros tem o seu calculo, por carga.
alter table hipotese_gatilho add column filtros text not null default '';
create index ix_hipotese_carga_filtros on hipotese_gatilho (carga_base_id, frente, filtros);
