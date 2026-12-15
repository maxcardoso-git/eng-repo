-- Modelo da POC. Ver docs/03-modelo-de-dados.md. Colunas "VAZIAS" existem desde ja, aguardando definicao.

create table parceiro (
  id               bigserial primary key,
  codigo_opl       text unique,            -- id do OPL no JSON de despacho (98, 81, 3...), quando conhecido
  nome             text not null,
  nome_normalizado text not null unique,   -- CSS, CORREIOS PAP, EU ENTREGO, RL, TOTAL EXPRESS, MOTTU, LOJAS...
  tipo             text not null default 'REGULAR' check (tipo in ('REGULAR','ESPECIALIZADO','LOJA','CORREIOS','INTERNO','OUTRO')),
  custo_visita     numeric(12,2)           -- VAZIA: pergunta 7
);

create table cliente (                      -- VAZIA: pergunta 5 (identificador pseudonimizado)
  id         bigserial primary key,
  hash       text unique not null
);

create table equipamento (                  -- parcial: serial e modelo so do JSON (pergunta 8)
  id               bigserial primary key,
  numero_serie     text unique,
  modelo           text,
  tipo_produto     text,
  valor_referencia numeric(12,2),           -- VAZIA: pergunta 8
  destino          text                     -- VAZIA: pergunta 14 (RECONDICIONAMENTO, SUCATA)
);

create table ordem (
  id                    bigserial primary key,
  carga_id              bigint not null references carga(id),
  ordem_id_bi           text unique,
  ordem_id_evento       text,
  data_desconexao       date not null,
  data_envio_motor      date,
  data_envio            date,
  data_despacho         date,
  data_coleta           date,
  data_devolucao_cd     date,
  safra_mes             date not null,      -- dia 1 do mes de data_desconexao ate SAFRA ser definida (pergunta 16)
  cluster               text,
  regional              text,
  uf                    text,
  cidade                text,
  situacao_cliente      text,
  origem_desconexao     text,
  tipo_material         text,
  qtde_hgu              int default 0, qtde_iptv int default 0, qtde_iptv4 int default 0,
  qtde_wifi6            int default 0, qtde_ni int default 0, qtde_equip int default 0,
  tipo_domicilio        text check (tipo_domicilio in ('APARTAMENTO','CASA','INDEFINIDO')),
  coletado              boolean not null default false,
  status_retencao       text, tipo_retencao text, canal_retencao text, detalhe_retido text,
  parceiro_inicial_id   bigint references parceiro(id),
  parceiro_final_id     bigint references parceiro(id),
  parceiro_coleta_id    bigint references parceiro(id),
  parceiro_ult_agendamento_id bigint references parceiro(id),
  situacao_agendamento  text,
  agenda_cumprida       boolean,
  ordem_agendavel       boolean,
  flag_agendado_demanda boolean,            -- leitura a confirmar (F1-A2)
  data_agendada_demanda date,
  data_ult_agendamento  date,
  empresa_agendadora    text,
  qtde_contato_cliente  int default 0,
  qtde_tot_visita       int default 0,
  qtde_visita_original  text,
  status_ultima_visita  text,
  motivo_insucesso      text,
  sla_visita            text, prazo_cumprido text, cobertura_pap_despachado text,
  status_alocacao       text, status_realocacao text,
  dt_ult_ocorrencia     date, dt_ult_ocorrencia_vis date, data_ult_desp date,
  aging_desconexao_envio_motor int, aging_envio_motor_despacho int, aging_despacho_vis1 int, aging_vis1_vis2 int,
  aging_vis2_vis3 int, aging_vis3_ult_vis int, aging_despacho_coleta int, aging_data_vis1_coleta int,
  aging_coleta_devolucao_cd int, aging_desconexao_despacho int, aging_despacho_vis2 int, aging_despacho_vis3 int,
  tma                   int,                -- sem definicao
  fase_derivada         text,               -- REGULAR, BACKLOG, BLOQUEIO, BAIXA (por data). Recalculada no refresh
  fase_sap              text,               -- VAZIA: pergunta 10
  data_baixa_sap        date,               -- VAZIA: pergunta 10
  motivo_baixa_sap      text,               -- VAZIA: pergunta 10
  tipo_desconexao       text,               -- VAZIA: pergunta 6
  plano                 text, tempo_contrato_meses int, segmento text,  -- VAZIAS: pergunta 9
  telefone_validado     boolean,            -- VAZIA: pergunta 4
  contato_alternativo_usado boolean,        -- VAZIA: pergunta 4
  data_endereco_confirmado date,            -- VAZIA: pergunta 12
  cliente_id            bigint references cliente(id),      -- VAZIA: pergunta 5
  equipamento_id        bigint references equipamento(id),
  perfil                text                -- F2-08, gravado na carga
);
create index ix_ordem_evento on ordem(ordem_id_evento);
create index ix_ordem_safra on ordem(safra_mes);
create index ix_ordem_cluster on ordem(cluster);
create index ix_ordem_fase on ordem(fase_derivada);

-- Dado pessoal, separado. Sem acesso pela API de indicadores. Ver CLAUDE.md, regra 1.
create table ordem_contato (
  ordem_id   bigint primary key references ordem(id),
  telefone   text, rua text, numero text, complemento text, bairro text, bloco text, cep text
);

create table ordem_mapeamento (               -- VAZIA: pergunta 15
  ordem_id_bi     text not null,
  ordem_id_evento text not null,
  primary key (ordem_id_bi, ordem_id_evento)
);

create table evento (
  id                     bigint primary key,   -- ID da Vivo
  carga_id               bigint not null references carga(id),
  ordem_id               bigint references ordem(id),
  ordem_id_evento        text not null,
  macroetapa             text,
  tipo_ordem             text,
  data_evento            timestamptz,
  data_evento_corrigida  boolean not null default false,
  data_input             timestamptz,
  evento                 text,
  status                 text,
  origem                 text,
  categoria              text check (categoria in ('JORNADA','DESPACHO','VISITA','REAGENDAMENTO','OUTRO')),
  erro_sistema           boolean not null default false,
  duplicado_de           bigint references evento(id)
);
create index ix_evento_ordem on evento(ordem_id);
create index ix_evento_ordem_evento on evento(ordem_id_evento);
create index ix_evento_categoria on evento(categoria);

create table evento_despacho (                -- campos extraidos do JSON. Nunca telefone, e-mail, nome, endereco.
  evento_id        bigint primary key references evento(id),
  parceiro_id      bigint references parceiro(id),
  codigo_opl       text,
  nome_opl         text,
  numero_serie     text,
  modelo           text,
  tipo_produto     text,
  prazo_dias_uteis int,
  motivo_devolucao text,
  portabilidade    boolean,
  adimplente       boolean,
  segmento_cliente text,
  centro_distribuicao text,
  resultado        text,                      -- OK ou ERR
  erro             text
);

create table tentativa (
  id             bigserial primary key,
  ordem_id       bigint not null references ordem(id),
  numero         int not null,                -- 1..n; na BI, 4 representa "ultima acima da 3a"
  data           date,
  parceiro_id    bigint references parceiro(id),
  resultado      text,                        -- normalizado, maiusculas sem acento
  sucesso        boolean not null default false,
  agendada       boolean,
  data_agendada  date,
  lat            numeric(10,7), long numeric(10,7),
  evidencia_geo  boolean not null default false,
  foto_ref       text,                        -- VAZIA: pergunta 13
  fonte          text not null check (fonte in ('BI','LOG')),
  unique (ordem_id, numero, fonte)
);

create table ordem_opl (                      -- sequencia de parceiros, da aba RESULTADO_QUERY
  ordem_id    bigint not null references ordem(id),
  parceiro_id bigint not null references parceiro(id),
  data        date not null,
  primary key (ordem_id, parceiro_id, data)
);

create table comunicacao (                    -- VAZIA: perguntas 1 a 3
  id            bigserial primary key,
  ordem_id      bigint references ordem(id),
  canal         text, enviada_em timestamptz, template text,
  status_entrega text, status_leitura text, retorno text
);

create table ativo_contabil (                 -- VAZIA: pergunta 10
  numero_serie text not null, fase text not null, data date not null, motivo text,
  primary key (numero_serie, fase, data)
);

create table regra_status (                   -- VAZIA: regras do motor por status (arvore da Center)
  status text not null, fase text not null, acao text not null, encerra_tentativa boolean not null default false,
  max_tentativas int, observacao text,
  primary key (status, fase)
);

create table custo_parceiro (                 -- VAZIA: pergunta 7
  parceiro_id bigint not null references parceiro(id), modalidade text not null, custo numeric(12,2) not null,
  primary key (parceiro_id, modalidade)
);
