package br.com.eng.recupera.importacao;

import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.jdbc.support.GeneratedKeyHolder;
import org.springframework.stereotype.Repository;

import java.time.LocalDate;
import java.util.List;
import java.util.Map;

@Repository
public class CargaRepository {
    private final NamedParameterJdbcTemplate jdbc;

    public CargaRepository(NamedParameterJdbcTemplate jdbc) { this.jdbc = jdbc; }

    public long abrir(String arquivo, String tipo, boolean sintetica, LocalDate dataCorte) {
        return abrir(arquivo, tipo, sintetica, dataCorte, null);
    }

    /** data_corte pode ficar nula aqui: a carga da base por ordem calcula a maior data encontrada ao terminar. */
    public long abrir(String arquivo, String tipo, boolean sintetica, LocalDate dataCorte, String usuario) {
        var kh = new GeneratedKeyHolder();
        jdbc.update("insert into carga (arquivo, tipo, sintetica, data_corte, usuario) values (:a, :t, :s, :d, :u)",
                new MapSqlParameterSource().addValue("a", arquivo).addValue("t", tipo).addValue("s", sintetica)
                        .addValue("d", dataCorte).addValue("u", usuario),
                kh, new String[]{"id"});
        return kh.getKey().longValue();
    }

    public void fechar(long id, int lidas, int rejeitadas, int duplicados, int datasCorrigidas) {
        fechar(id, lidas, rejeitadas, duplicados, datasCorrigidas, 0, new RelatorioCarga());
    }

    public void fechar(long id, int lidas, int rejeitadas, int duplicados, int datasCorrigidas, int semOrdem, RelatorioCarga relatorio) {
        jdbc.update("update carga set linhas_lidas = :l, linhas_rejeitadas = :r, duplicados = :d, datas_corrigidas = :c, "
                        + "linhas_sem_ordem = :s, fora_catalogo = :f, relatorio = cast(:j as jsonb), concluida_em = clock_timestamp() where id = :id",
                new MapSqlParameterSource().addValue("l", lidas).addValue("r", rejeitadas).addValue("d", duplicados)
                        .addValue("c", datasCorrigidas).addValue("s", semOrdem).addValue("f", relatorio.textosForaDeCatalogo())
                        .addValue("j", relatorio.json()).addValue("id", id));
    }

    public void definirCargaBase(long id, long cargaBaseId) {
        jdbc.update("update carga set carga_base_id = :b where id = :id", new MapSqlParameterSource().addValue("b", cargaBaseId).addValue("id", id));
    }

    public void definirDataCorte(long id, LocalDate dataCorte) {
        jdbc.update("update carga set data_corte = :d where id = :id", new MapSqlParameterSource().addValue("d", dataCorte).addValue("id", id));
    }

    private static final String COLUNAS = "id, arquivo, tipo, linhas_lidas, linhas_rejeitadas, duplicados, datas_corrigidas, "
            + "linhas_sem_ordem, fora_catalogo, relatorio::text as relatorio, iniciada_em, concluida_em, data_corte, sintetica, usuario, carga_base_id";

    public Map<String, Object> consultar(long id) {
        return jdbc.queryForMap("select " + COLUNAS + " from carga where id = :id", Map.of("id", id));
    }

    public Map<String, Object> ultima() {
        var l = jdbc.queryForList("select " + COLUNAS + " from carga where concluida_em is not null order by concluida_em desc limit 1", Map.of());
        return l.isEmpty() ? Map.of() : l.get(0);
    }

    /** A carga mais recente de cada tipo de arquivo: e a "base atual" da tela Dados. */
    public List<Map<String, Object>> ultimasPorTipo() {
        return jdbc.queryForList("select distinct on (tipo) " + COLUNAS + " from carga where concluida_em is not null "
                + "and tipo in ('BI','EVENTO','AURA','CERCA') and carga_base_id = (select id from carga_base order by dados_ate desc, id desc limit 1) "
                + "order by tipo, concluida_em desc", Map.of());
    }
}
