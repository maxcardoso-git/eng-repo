-- Onda 5 e 6 (docs/12, secao 10): regua (ponto 12), curva (ponto 14) e medida com grupo de controle (T15).

-- Campos de origem que as analises dos pontos 12 e 14 passaram a usar (rodape "Campos" e tela Cobertura dos dados).
-- Ponto 12: datas das visitas (tentativas dentro da janela regular), canal (so visita) e as dimensoes do perfil.
-- Ponto 14: resultado e parceiro de cada visita (transicao ao especializado e coleta depois dela).
insert into ponto_campo (ponto_numero, arquivo, campo, posicao) values
  (12, 'ORDEM', 'DATA_COLETA', 4), (12, 'ORDEM', 'DATA_VIS1', 5), (12, 'ORDEM', 'DATA_VIS2', 6), (12, 'ORDEM', 'DATA_VIS3', 7),
  (12, 'ORDEM', 'DATA_VIS_M3', 8), (12, 'ORDEM', 'CANAL_RETENCAO', 9), (12, 'ORDEM', 'SITUACAO_CLIENTE', 10),
  (12, 'ORDEM', 'SITUACAO_AGENDAMENTO', 11), (12, 'ORDEM', 'COMPLEMENTO', 12), (12, 'ORDEM', 'CLUSTER', 13),
  (14, 'ORDEM', 'DATA_VIS_M3', 9), (14, 'ORDEM', 'EMPRESA_VIS_M3', 10), (14, 'ORDEM', 'STATUS_COLETA_VIS1', 11),
  (14, 'ORDEM', 'STATUS_COLETA_VIS2', 12), (14, 'ORDEM', 'STATUS_COLETA_VIS3', 13), (14, 'ORDEM', 'STATUS_COLETA_VIS_M3', 14),
  (14, 'ORDEM', 'QTDE_TOT_VISITA', 15), (14, 'ORDEM', 'DATA_COLETA', 16), (14, 'ORDEM', 'CANAL_RETENCAO', 17)
on conflict do nothing;

insert into ponto_parametro (ponto_numero, chave, posicao) values (12, 'AMOSTRA_MINIMA', 4), (14, 'AMOSTRA_MINIMA', 3)
on conflict do nothing;

-- O ponto 12 nao usa REGUA_N_VISITAS: a referencia de cada ordem e a mediana do perfil (docs/06, "Regua, curva e medida").
delete from ponto_parametro where ponto_numero = 12 and chave = 'REGUA_N_VISITAS';
update parametro set usado_em = 'Pontos 14 e 15' where chave = 'REGUA_N_VISITAS' and usado_em = 'Pontos 12, 14 e 15';

-- Medida (T15): quando o botao "Simular a proxima carga" aplicou o desfecho ficticio (so com base ficticia). O desfecho de
-- cada ordem fica em acao_lote_ordem.desfecho_simulado (V7).
alter table acao_lote add column desfecho_simulado_em timestamptz;
