-- Login (docs/12, tela T0) e registro de acesso, de carga e de limpeza (docs/12, secao 12).

create table usuario (
  id                bigserial primary key,
  login             text not null unique,
  nome              text not null,
  senha_hash        text not null,           -- BCrypt. Nunca senha em claro, nunca em migracao
  ativo             boolean not null default true,
  falhas_seguidas   int not null default 0,
  bloqueado_ate     timestamptz,             -- bloqueio depois de tentativas seguidas
  criado_em         timestamptz not null default now(),
  ultimo_acesso_em  timestamptz
);

-- Quem entrou, quando e de onde. Sem dado pessoal da base.
create table acesso_log (
  id         bigserial primary key,
  login      text,
  evento     text not null check (evento in ('ENTROU','FALHOU','BLOQUEADO','SAIU')),
  origem_ip  text,
  quando     timestamptz not null default now()
);
create index ix_acesso_log_quando on acesso_log (quando desc);

-- Limpeza da base (tela T2). Esta tabela nunca e apagada.
create table limpeza_base (
  id         bigserial primary key,
  usuario    text not null,
  quando     timestamptz not null default now(),
  tipo_base  text not null check (tipo_base in ('FICTICIA','REAL')),
  contagens  jsonb not null
);

-- Preenchimento por coluna de origem, calculado ao fim de cada carga (tela T16, Cobertura dos dados).
create table cobertura_campo (
  carga_id    bigint not null references carga(id) on delete cascade,
  arquivo     text not null,       -- ORDEM, EVENTOS, AURA, CERCA
  campo       text not null,       -- nome da coluna como veio da Vivo
  total       int not null,
  preenchidos int not null,
  primary key (carga_id, campo)
);
