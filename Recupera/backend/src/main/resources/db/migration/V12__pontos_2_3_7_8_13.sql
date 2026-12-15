-- Onda 5 (docs/12, secao 10): pontos 2, 3, 7, 8 e 13. Campos de origem que as analises passaram a usar (rodape "Campos" e
-- tela Cobertura dos dados) e os parametros que cada ponto mostra.
insert into ponto_campo (ponto_numero, arquivo, campo, posicao) values
  -- ponto 2: coleta e as dimensoes do perfil do ponto 10
  (2, 'ORDEM', 'COLETADO', 5), (2, 'ORDEM', 'SITUACAO_CLIENTE', 6), (2, 'ORDEM', 'SITUACAO_AGENDAMENTO', 7),
  (2, 'ORDEM', 'COMPLEMENTO', 8), (2, 'ORDEM', 'CLUSTER', 9),
  -- ponto 3: primeiro contato pelo log de eventos, resposta da Aura e coleta (na 1a visita e no total)
  (3, 'EVENTOS', 'EVENTO', 5), (3, 'EVENTOS', 'DATA_EVENTO', 6), (3, 'AURA', 'status', 7), (3, 'ORDEM', 'QTDE_CONTATO_CLIENTE', 8),
  (3, 'ORDEM', 'COLETADO', 9), (3, 'ORDEM', 'STATUS_COLETA_VIS1', 10),
  -- ponto 7: insucessos na visita e coleta
  (7, 'ORDEM', 'QTDE_TOT_VISITA', 6), (7, 'ORDEM', 'STATUS_COLETA_VIS1', 7), (7, 'ORDEM', 'COLETADO', 8),
  -- ponto 8: datas e resultado de cada visita (janela regular e visita com sucesso)
  (8, 'ORDEM', 'DATA_VIS1', 8), (8, 'ORDEM', 'DATA_VIS2', 9), (8, 'ORDEM', 'DATA_VIS3', 10), (8, 'ORDEM', 'DATA_VIS_M3', 11),
  (8, 'ORDEM', 'STATUS_COLETA_VIS1', 12), (8, 'ORDEM', 'STATUS_COLETA_VIS2', 13), (8, 'ORDEM', 'STATUS_COLETA_VIS3', 14),
  (8, 'ORDEM', 'STATUS_COLETA_VIS_M3', 15), (8, 'ORDEM', 'QTDE_TOT_VISITA', 16), (8, 'ORDEM', 'DATA_DESCONEXAO', 17),
  -- ponto 13: data do evento, tipo de despacho e coleta
  (13, 'EVENTOS', 'DATA_EVENTO', 5), (13, 'EVENTOS', 'TIPO_DESPACHO', 6), (13, 'ORDEM', 'COLETADO', 7)
on conflict do nothing;

insert into ponto_parametro (ponto_numero, chave, posicao) values
  (2, 'AMOSTRA_MINIMA', 1), (3, 'AMOSTRA_MINIMA', 2), (7, 'AMOSTRA_MINIMA', 1),
  (8, 'JANELA_REGULAR_MESES', 1), (8, 'AMOSTRA_MINIMA', 2), (13, 'AMOSTRA_MINIMA', 1)
on conflict do nothing;

update parametro set usado_em = 'Pontos 8, 10, 12 e 14' where chave = 'JANELA_REGULAR_MESES' and usado_em = 'Pontos 12 e 14';
