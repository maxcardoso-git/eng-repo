-- Onda 3 (docs/12, secao 10): lote com integracao simulada (T12, T14) e parametros e de-para editaveis (T17).
-- O modelo do lote e da integracao ja existe desde a V7; aqui entram o registro dos recalculos e os indices.

-- Cada recalculo pedido pela tela Parametros e de-para. A tela compara a ultima alteracao de parametro ou de-para com o
-- ultimo calculo (carga ou recalculo) para avisar que o resultado ainda nao reflete a alteracao.
create table recalculo (
  id           bigserial primary key,
  usuario      text not null,
  motivo       text,
  iniciado_em  timestamptz not null default now(),
  concluido_em timestamptz
);

-- Regra "ordem ja esta em lote aberto para o mesmo ponto" (docs/12, secao 6) e caixa de saida por ponto.
create index ix_acao_lote_ponto on acao_lote (ponto_numero, criada_em);
create index ix_acao_lote_ordem_ordem on acao_lote_ordem (ordem_id);
create index ix_integracao_sistema on integracao_simulada (sistema, criado_em);
