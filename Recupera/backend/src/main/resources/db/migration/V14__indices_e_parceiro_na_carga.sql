-- Indices nas chaves estrangeiras que as limpezas percorrem (apagar a base, nova carga da base por ordem).
-- Sem eles, apagar 54 mil eventos conferia evento.duplicado_de linha a linha (minutos); com eles, segundos.
create index if not exists ix_evento_duplicado_de on evento (duplicado_de) where duplicado_de is not null;
create index if not exists ix_evento_carga on evento (carga_id);
create index if not exists ix_contato_aura_carga on contato_aura (carga_id);
create index if not exists ix_ocorrencia_toolbox_carga on ocorrencia_toolbox (carga_id);
create index if not exists ix_ordem_carga on ordem (carga_id);
create index if not exists ix_carga_carga_base on carga (carga_base_id);
create index if not exists ix_comunicacao_ordem on comunicacao (ordem_id);

-- Parceiro final de cada ordem na fotografia da carga: o resumo da carga compara as ordens em aberto por parceiro
-- entre duas cargas (docs/15, secao 9.3). Fotografias anteriores ficam sem o parceiro.
alter table carga_ordem add column parceiro text;
