create table parametro (
  chave    text not null,           -- REGUA_X_MESES, REGUA_N_VISITAS, REGUA_N_PARCEIROS
  escopo   text not null default 'GLOBAL',   -- GLOBAL ou nome_normalizado do parceiro
  valor    numeric not null,
  alterado_por text, alterado_em timestamptz not null default now(),
  primary key (chave, escopo)
);
insert into parametro (chave, escopo, valor) values
  ('REGUA_X_MESES','GLOBAL',5), ('REGUA_N_VISITAS','GLOBAL',3), ('REGUA_N_PARCEIROS','GLOBAL',2);

-- Acoes em lote: a POC gera listas, nao escreve em sistema da Vivo. Ver CLAUDE.md, regra 2.
create table acao_lote (
  id          bigserial primary key,
  frente      int not null,
  acao        text not null,        -- NOVA_JORNADA, VISITA_AGENDADA, LISTA_COMITE, MOVER_REENTRADA
  filtros     text not null,        -- query string aplicada
  qtd_ordens  int not null,
  usuario     text,
  criada_em   timestamptz not null default now(),
  arquivo     text                  -- caminho do CSV gerado
);
create table acao_lote_ordem (
  acao_lote_id bigint not null references acao_lote(id),
  ordem_id     bigint not null references ordem(id),
  observacao   text,
  primary key (acao_lote_id, ordem_id)
);
