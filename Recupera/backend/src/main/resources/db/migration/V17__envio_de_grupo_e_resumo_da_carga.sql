-- docs/15: envio em piloto a partir de um comportamento (5.3) e de um gatilho sugerido pela IA ja aprovado (9.4).
-- Os dois ancoram na antiga situacao 10 (hoje a tela de Clusterizacao); o nome mostrado vem de rotulo.
alter table acao_lote add column rotulo text;
alter table acao_lote add column comportamento text;
alter table acao_lote add column hipotese_id bigint references hipotese_gatilho(id) on delete set null;

-- Resumo da carga (9.3): texto escrito pelo modelo sobre as diferencas calculadas, guardado por carga.
create table resumo_carga (
  carga_base_id bigint primary key references carga_base(id) on delete cascade,
  linhas        jsonb not null,
  modelo        text not null,
  criado_em     timestamptz not null default now()
);
