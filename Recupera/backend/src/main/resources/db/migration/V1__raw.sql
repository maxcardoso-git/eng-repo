-- Camada raw: uma tabela por arquivo/aba, tudo texto, como veio da Vivo. Nunca alterar o conteudo aqui.
create table carga (
  id            bigserial primary key,
  arquivo       text not null,
  tipo          text not null check (tipo in ('BI','EVENTO','COLETA','OPL','MAPEAMENTO')),
  linhas_lidas  int  not null default 0,
  linhas_rejeitadas int not null default 0,
  duplicados    int  not null default 0,
  datas_corrigidas int not null default 0,
  iniciada_em   timestamptz not null default now(),
  concluida_em  timestamptz,
  data_corte    date,          -- data de referencia para idade das ordens (default: data da carga)
  sintetica     boolean not null default false  -- true quando a carga for de dados ficticios
);

-- Visao BI (97 colunas). Nomes iguais ao layout, entre aspas quando necessario. Tipo texto em tudo.
create table raw_bi (
  carga_id bigint not null references carga(id),
  linha    int not null,
  "ORDEM DESCONEXÃO" text, "DATA_DESCONEXAO" text, "DATA_ENVIO_MOTOR" text, "DATA_ENVIO" text, "DATA_COLETA" text,
  "DATA_DESPACHO" text, "DATA_DEVOLUCAO_CD" text, "ANOMES_DEVOLUCAO" text, "ANOMES_COLETA" text, "CLUSTER" text,
  "SITUACAO_CLIENTE" text, "ORIGEM_DESCONEXAO" text, "TIPO_VISITA" text, "STATUS_RETENCAO" text,
  "DATA_RETENCAO_AGENDAMENTO" text, "TIPO_RETENCAO" text, "CANAL_RETENCAO" text, "STATUS_COLETA" text, "STATUS_VISITA" text,
  "STATUS_ULTIMA_VISITA" text, "PARCEIRO_INICIAL" text, "PARCEIRO_FINAL" text, "PARCEIRO_COLETA" text, "TMA" text,
  "RETIDO_CORREIOS_LOJA" text, "TIPO_MATERIAL" text, "STATUS_ATEMPORAL" text, "STATUS_COLETA_PADRAO" text,
  "DT_ULT_OCORRENCIA" text, "SITUACAO_AGENDAMENTO" text, "STATUS_VISITA_PADRAO" text, "DT_ULT_OCORRENCIA_VIS" text,
  "COLETADO" text, "EMPRESA_AGENDADORA" text, "QTD_MATERIAL" text, "TELEFONE_CELULAR" text, "RUA" text, "NUMERO" text,
  "COMPLEMENTO" text, "BAIRRO" text, "BLOCO" text, "CIDADE" text, "UF" text, "CEP" text, "REGIONAL" text, "ZONA" text,
  "VISITADO" text, "DATA_VISITA" text, "AGENDA_CUMPRIDA" text, "DATA_ULT_DESP" text, "SITUACAO_AGENDAMENTO_ULT_DESP" text,
  "DATA_VIS1" text, "EMPRESA_VIS1" text, "STATUS_COLETA_VIS1" text, "DATA_VIS2" text, "EMPRESA_VIS2" text,
  "STATUS_COLETA_VIS2" text, "DATA_VIS3" text, "EMPRESA_VIS3" text, "STATUS_COLETA_VIS3" text, "DATA_VIS_M3" text,
  "EMPRESA_VIS_M3" text, "STATUS_COLETA_VIS_M3" text, "AGING_DESCONEXAO_ENVIO_MOTOR" text, "AGING_ENVIO_MOTOR_DESPACHO" text,
  "AGING_DESPACHO_VIS1" text, "AGING_VIS1_VIS2" text, "AGING_VIS2_VIS3" text, "AGING_VIS3_ULT_VIS" text,
  "AGING_DESPACHO_COLETA" text, "AGING_DATA_VIS1_COLETA" text, "AGING_COLETA_DEVOLUCAO_CD" text,
  "AGING_DESCONEXAO_DESPACHO" text, "AGING_DESPACHO_VIS2" text, "AGING_DESPACHO_VIS3" text, "DETALHE_RETIDO" text,
  "QTDE_CONTATO_CLIENTE" text, "STATUS_ALOCACAO" text, "STATUS_REALOCACAO" text, "DATA_AGENDADA_DEMANDA" text,
  "TIPO_LOGIN" text, "COBERTURA_PAP_DESPACHADO" text, "QTDE_VISITA" text, "QTDE_TOT_VISITA" text, "ORDEM_AGENDAVEL" text,
  "QTDE_WIFI6" text, "QTDE_IPTV" text, "QTDE_IPTV4" text, "QTDE_HGU" text, "QTDE_NI" text, "QTDE_EQUIP" text,
  "PRAZO_CUMPRIDO" text, "SLA_VISITA" text, "SAFRA" text, "PARCEIRO_ULT_AGENDAMENTO" text, "DATA_ULT_AGENDAMENTO" text,
  "FLAG_AGENDADO_DEMANDA" text,
  primary key (carga_id, linha)
);

-- Log de eventos (aba RETORNOS_IOP)
create table raw_evento (
  carga_id bigint not null references carga(id),
  linha    int not null,
  "ID" text, "MACROETAPA" text, "TIPO_ORDEM" text, "ORDEM" text, "DATA_EVENTO" text, "EVENTO" text, "STATUS" text,
  "AGENTE" text, "ORIGEM" text, "ANOMES" text, "DATA_INPUT" text, "DATA_CADASTRO" text, "RETORNO_IOP_COMPLETO" text,
  "TIPO_DESPACHO" text, "DATA_CADASTRO_COMPUTED_DATE" text, "DATA_CADASTRO_DATE" text,
  primary key (carga_id, linha)
);

-- Coletas (aba TESTE_IOP_Coletas_Toutbox)
create table raw_coleta (
  carga_id bigint not null references carga(id),
  linha    int not null,
  "DATA_IMPUT" text, "ORDEM" text, "CODIGO_RASTREIO" text, "EMPRESA" text, "TRANSPORTADORA_ID" text, "STATUS_ID" text,
  "STATUS" text, "SUB_STATUS" text, "DATA_AGENDADA" text, "TIPO_AGENDAMENTO" text, "EVENTO" text, "DATA" text, "LAT" text,
  "LONG" text, "MOTIVO" text, "QTD_EQUIPAMENTO" text, "DT_CARGA" text, "DT_MANUAL_INSERT" text,
  primary key (carga_id, linha)
);

-- Cabecalho com uma coluna de data por OPL (aba RESULTADO_QUERY). So as colunas de OPL; as demais repetem a BI.
create table raw_ordem_opl (
  carga_id bigint not null references carga(id),
  linha    int not null,
  "ORDEM" text, "LOJA" text, "LOCALTEC" text, "REINTEGRA" text, "CSS" text, "TOTAL EXPRESS" text, "VIVO" text,
  "EU ENTREGO" text, "VIVO_LOJAS" text, "ANTEC" text, "CORREIOS" text, "MOTTU" text, "T&C" text, "CORREIOS ETICKET" text,
  "RL" text, "EALE" text, "SAP" text, "TECNICOS" text, "CORREIOS PAP" text, "TIME TRANSPORTES" text, "MOTOR ALOCACAO" text,
  primary key (carga_id, linha)
);
