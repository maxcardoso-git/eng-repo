-- Pacote v4.8 (docs/15, secao 9): leitura da ordem guardada por carga e sugestoes de gatilho para avaliar.

-- 9.2 Leitura da ordem: o texto do modelo por ordem e por carga, para nao chamar o modelo a cada abertura.
create table leitura_ordem (
  ordem         text not null,
  carga_base_id bigint not null references carga_base(id) on delete cascade,
  texto         text not null,
  modelo        text,
  criada_em     timestamptz not null default now(),
  primary key (ordem, carga_base_id)
);

-- 9.4 Sugestao de gatilhos: grupos de dois campos que mais se afastam do conjunto, calculados pela ferramenta.
-- O modelo so descreve. Vira gatilho apenas quando uma pessoa aprova.
create table hipotese_gatilho (
  id             bigserial primary key,
  carga_base_id  bigint not null references carga_base(id) on delete cascade,
  frente         int not null,
  campo_a        text not null,
  valor_a        text not null,
  campo_b        text not null,
  valor_b        text not null,
  ordens         int not null,
  coletadas      int not null,
  pct            numeric(5,1) not null,
  pct_referencia numeric(5,1) not null,
  abertas        int not null,
  frase          text not null,
  acao           text,
  destino        text check (destino in ('TORRE','AURA','MOTOR','SAP','GESTAO_PARCEIROS')),
  origem_texto   text not null,                 -- REGRA ou o modelo que descreveu
  situacao       text not null default 'PENDENTE' check (situacao in ('PENDENTE','APROVADA','DESCARTADA')),
  decidida_por   text,
  decidida_em    timestamptz,
  criada_em      timestamptz not null default now()
);
create index ix_hipotese_carga on hipotese_gatilho (carga_base_id, frente);
