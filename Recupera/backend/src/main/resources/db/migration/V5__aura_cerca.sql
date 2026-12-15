-- Bases de 17/11 (docs/08): Mailing Aura e Relatorio Cerca Eletronica. Camada raw, modelo e de-para.
-- Decisao de 11/12 (docs/10, secao 5): telefone e e-mail em claro. Nome e endereco da Aura nao sao carregados.

-- carga: novos tipos, contadores do relatorio de qualidade e estado
alter table carga drop constraint carga_tipo_check;
alter table carga add constraint carga_tipo_check
  check (tipo in ('BI','EVENTO','COLETA','OPL','MAPEAMENTO','AURA','CERCA'));
alter table carga add column linhas_sem_ordem int not null default 0;
alter table carga add column fora_catalogo int not null default 0;
alter table carga add column relatorio jsonb not null default '{}'::jsonb;   -- rejeitadas por motivo, textos fora de catalogo
alter table carga add column usuario text;

-- raw: como veio, menos o dado pessoal que a POC nao carrega (nome, endereco, ponto de referencia)
create table raw_aura (
  carga_id bigint not null references carga(id),
  linha    int not null,
  "telefone recebido" text, "telefone válido" text, "status" text, "Data de envio" text, "status_cliente" text,
  "cidade" text, "estado" text,
  "opcao_1" text, "opcao_2" text, "opcao_3" text, "opcao_4" text, "opcao_5" text, "opcao_6" text,
  "empresa" text, "ordem" text, "veio_silencio" text, "data_selecionada" text,
  "inadimplente" text, "email" text, "email_alterado" text,
  "dest_nome" text, "dest_cidade" text, "codigo_postagem" text, "erro_validacao" text,
  -- derivadas na leitura do CSV, antes de gravar (a raw nunca recebe nome nem endereco)
  complemento_tipo text, endereco_alterado text, tem_ponto_referencia text,
  primary key (carga_id, linha)
);

create table raw_cerca (
  carga_id bigint not null references carga(id),
  linha    int not null,
  "Número Pedido" text, "Código Rastreio" text, "Transportadora" text, "ID Transportadora" text, "Tipo Pedido" text,
  "Pedido Marketplace" text, "Pedido ERP" text, "Última Ocorrência" text, "Data Ocorrência" text, "Hora Ocorrência" text,
  "Latitude Ocorrência" text, "Longitude Ocorrência" text, "Latitude Destino" text, "Longitude Destino" text,
  "Distância (metros)" text, "Raio Configurado (metros)" text, "Status" text, "Foi Insucesso" text,
  "Data Processamento" text, "Hora Processamento" text,
  primary key (carga_id, linha)
);

-- De-para: catalogos de texto da Vivo viram valor normalizado por tabela, nunca por if no codigo.
-- texto_origem e a chave normalizada (maiusculas, sem acento, espacos unicos). origem: PRELIMINAR ou INFORMADO_VIVO.
create table de_para_resultado_visita (
  texto_origem       text primary key,
  motivo_normalizado text not null check (motivo_normalizado in ('COLETA','AUSENCIA','ENDERECO','RECUSA','OUTRO')),
  sucesso            boolean not null default false,
  origem             text not null default 'PRELIMINAR',
  alterado_por text, alterado_em timestamptz not null default now()
);
insert into de_para_resultado_visita (texto_origem, motivo_normalizado, sucesso) values
  ('MATERIAL COLETADO PELO TECNICO', 'COLETA', true),
  ('COLETADO', 'COLETA', true),
  ('ENTREGUE NA LOJA', 'COLETA', true),
  ('CLIENTE AUSENTE', 'AUSENCIA', false),
  ('DADOS DO ENDERECO INSUFICIENTE/ INCORRETOS', 'ENDERECO', false),
  ('CLIENTE RECUSA ENTREGA DE EQUIPAMENTO', 'RECUSA', false),
  ('EQUIPAMENTO RETIRADO POR TERCEIROS', 'OUTRO', false),
  ('EQUIPAMENTO DESCARTADO/ PERDIDO', 'OUTRO', false),
  ('EQUIPAMENTO CONTINUA ATIVO', 'OUTRO', false);

create table de_para_status_aura (
  texto_origem       text primary key,
  status_normalizado text not null check (status_normalizado in ('DISPARO_VALIDADO','AGENDOU','JA_DEVOLVIDO','PRECISA_AJUDA','OUTRO')),
  respondeu          boolean not null default false,   -- o cliente respondeu a jornada
  agendou            boolean not null default false,   -- conta como conversao da jornada
  origem             text not null default 'PRELIMINAR',
  alterado_por text, alterado_em timestamptz not null default now()
);
insert into de_para_status_aura (texto_origem, status_normalizado, respondeu, agendou) values
  ('DADOS DE DISPARO VALIDADOS CORRETAMENTE', 'DISPARO_VALIDADO', false, false),
  ('CLIENTE AGENDOU COLETA', 'AGENDOU', true, true),
  ('CLIENTE JA DEVOLVEU', 'JA_DEVOLVIDO', true, false),
  ('CLIENTE PRECISA DE AJUDA', 'PRECISA_AJUDA', true, false);

create table de_para_ocorrencia (
  texto_origem       text primary key,
  motivo_normalizado text not null check (motivo_normalizado in ('COLETA','AUSENCIA','ENDERECO','RECUSA','ENTREGUE_CD','OUTRO')),
  insucesso          boolean not null default true,
  origem             text not null default 'PRELIMINAR',
  alterado_por text, alterado_em timestamptz not null default now()
);
insert into de_para_ocorrencia (texto_origem, motivo_normalizado, insucesso) values
  ('MATERIAL COLETADO PELO TECNICO', 'COLETA', false),
  ('CLIENTE AUSENTE', 'AUSENCIA', true),
  ('DADOS DO ENDERECO INSUFICIENTE/ INCORRETOS', 'ENDERECO', true),
  ('CLIENTE RECUSA ENTREGA DE EQUIPAMENTO', 'RECUSA', true),
  ('EQUIPAMENTO RETIRADO POR TERCEIROS', 'OUTRO', true),
  ('EQUIPAMENTO DESCARTADO/ PERDIDO', 'OUTRO', true),
  ('EQUIPAMENTO CONTINUA ATIVO', 'OUTRO', true),
  ('ENTREGUE NO CD', 'ENTREGUE_CD', false);

-- Modelo
create table contato_aura (
  id                 bigserial primary key,
  carga_id           bigint not null references carga(id),
  ordem_id           bigint not null references ordem(id),
  disparo_em         timestamptz not null,
  telefone           text,                 -- dado pessoal, em claro (docs/10, secao 5). Nunca em log, teste ou prompt
  telefone_valido    boolean,
  email              text,                 -- dado pessoal, em claro
  tem_email          boolean not null default false,
  status             text,                 -- como veio
  status_chave       text,                 -- maiusculas, sem acento: chave do de-para
  status_normalizado text,
  status_cliente     text,
  parceiro_id        bigint references parceiro(id),
  opcoes             date[],
  data_selecionada   date,
  veio_silencio      boolean,
  endereco_alterado  boolean,
  tem_ponto_referencia boolean,
  inadimplente       boolean,
  email_alterado     boolean,
  cd_destino         text,
  canal_correios     boolean,
  erro_validacao     text
);
create unique index ux_contato_aura on contato_aura (ordem_id, disparo_em, coalesce(telefone, ''), coalesce(status, ''));
create index ix_contato_aura_ordem on contato_aura (ordem_id, disparo_em);
comment on column contato_aura.disparo_em is 'Mailing Aura: Data de envio';
comment on column contato_aura.telefone_valido is 'Mailing Aura: telefone válido igual ao recebido e nao vazio';
comment on column contato_aura.tem_email is 'Mailing Aura: email preenchido';
comment on column contato_aura.status is 'Mailing Aura: status, como veio';
comment on column contato_aura.status_normalizado is 'de_para_status_aura sobre status';

create table ocorrencia_toolbox (
  id               bigserial primary key,
  carga_id         bigint not null references carga(id),
  ordem_id         bigint not null references ordem(id),
  parceiro_id      bigint references parceiro(id),
  transportadora   text,
  id_transportadora text,
  ocorrencia       text,                 -- como veio
  ocorrencia_chave text,                 -- maiusculas, sem acento: chave do de-para
  motivo_normalizado text,
  ocorrido_em      timestamptz not null,
  lat_ocorrencia   numeric(10,7), long_ocorrencia numeric(10,7),
  lat_destino      numeric(10,7), long_destino numeric(10,7),
  distancia_m      numeric(12,2),
  raio_m           int,
  posicao          text not null check (posicao in ('DENTRO','FORA','SEM_COORDENADAS')),
  insucesso        boolean,
  processado_em    timestamptz
);
create unique index ux_ocorrencia_toolbox on ocorrencia_toolbox (ordem_id, ocorrido_em, coalesce(ocorrencia, ''));
create index ix_ocorrencia_parceiro on ocorrencia_toolbox (parceiro_id, ocorrido_em);
comment on column ocorrencia_toolbox.posicao is 'Cerca: Status (Dentro do raio, Fora do raio, Sem coordenadas)';
comment on column ocorrencia_toolbox.insucesso is 'Cerca: Foi Insucesso';
comment on column ocorrencia_toolbox.ocorrido_em is 'Cerca: Data Ocorrência e Hora Ocorrência';

-- Colunas derivadas na ordem, preenchidas pela carga e pelo recalculo
alter table ordem add column contatos_aura int not null default 0;
alter table ordem add column ultima_posicao_toolbox text;
alter table ordem add column devolvido_segundo_aura boolean not null default false;
alter table ordem add column primeiro_contato_em timestamptz;            -- menor entre Aura (Data de envio) e evento JORNADA
alter table ordem add column data_retencao_agendamento date;             -- DATA_RETENCAO_AGENDAMENTO, leitura a confirmar (ponto 5)
-- Voluntario = adimplente, involuntario = inadimplente (Vivo, 16/11)
alter table ordem add column tipo_cancelamento text generated always as (
  case situacao_cliente when 'ADIMPLENTE' then 'VOLUNTARIO' when 'INADIMPLENTE' then 'INVOLUNTARIO' end) stored;

alter table ordem_contato add column email text;                         -- dado pessoal, em claro, vindo da Aura (o mais recente)

alter table tentativa add column motivo text;                            -- de_para_resultado_visita sobre resultado

-- Parceiro: tipo e transportadora da Toolbox sao de-para editavel (tela Parametros)
alter table parceiro add column transportadora_toolbox text;
alter table parceiro add column tipo_origem text not null default 'PRELIMINAR'
  check (tipo_origem in ('PRELIMINAR','FICTICIO','INFORMADO_VIVO'));
alter table parceiro add column alterado_por text;
alter table parceiro add column alterado_em timestamptz;
