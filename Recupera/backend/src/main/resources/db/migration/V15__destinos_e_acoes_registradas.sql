-- Pacote v4.8 (docs/15): Confirmar envio (5.8), Destinos (simulado) (8) e Acoes registradas (5.5).

-- ---------- Situacoes da tarefa no destino (secao 8) ----------
-- Em tabela, para a lista poder crescer sem mexer no codigo. "baixa": a situacao encerra a tarefa no destino.
create table destino_situacao (
  codigo  text primary key,
  nome    text not null,
  posicao int  not null unique,
  baixa   boolean not null default false
);
insert into destino_situacao (codigo, nome, posicao, baixa) values
  ('ENVIADA',   'Enviada',   1, false),
  ('RECEBIDA',  'Recebida',  2, false),
  ('ACEITA',    'Aceita',    3, false),
  ('RECUSADA',  'Recusada',  4, true),
  ('EXECUTADA', 'Executada', 5, true);

-- ---------- Tarefa no destino simulado ----------
-- Cada envio confirmado vira uma tarefa na aba do destino. So o grupo piloto vai ao destino; o controle fica na acao.
-- A baixa registra o que a area respondeu. Nao altera a base: quem diz se a ordem foi coletada e a carga seguinte.
create table destino_tarefa (
  id            bigserial primary key,
  acao_lote_id  bigint not null unique references acao_lote(id) on delete cascade,
  destino       text not null check (destino in ('TORRE','AURA','MOTOR','SAP','GESTAO_PARCEIROS')),
  protocolo     text not null unique,
  situacao      text not null references destino_situacao(codigo),
  criada_em     timestamptz not null default now(),
  recebida_em   timestamptz,
  aceito        boolean,
  executado     boolean,
  complemento   text,
  baixa_por     text,
  baixa_em      timestamptz
);
create index ix_destino_tarefa_destino on destino_tarefa (destino, criada_em desc);

-- Lotes ja registrados pela versao anterior viram tarefas recebidas, com o mesmo protocolo.
insert into destino_tarefa (acao_lote_id, destino, protocolo, situacao, criada_em, recebida_em)
select i.acao_lote_id, i.sistema, i.protocolo, 'RECEBIDA', i.criado_em, i.criado_em from integracao_simulada i;

-- ---------- Acao registrada ----------
alter table acao_lote add column origem text check (origem in ('LISTA','ORDEM','GATILHO'));
alter table acao_lote add column fora_acao_aberta int not null default 0;  -- ordens que ja estavam em acao aberta da mesma situacao
alter table acao_lote add column encerrada_em timestamptz;                -- "Encerrar medicao"
alter table acao_lote add column encerrada_por text;
