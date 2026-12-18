-- docs/17, item 2.3: a data informada no envio da base por ordem e conferida com a maior data encontrada no arquivo.
-- Quando nao batem, o aviso fica guardado na carga e aparece em Carregar base e em Cargas da base.
alter table carga_base add column aviso_data text;
