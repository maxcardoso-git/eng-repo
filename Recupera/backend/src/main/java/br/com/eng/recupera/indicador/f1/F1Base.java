package br.com.eng.recupera.indicador.f1;

import br.com.eng.recupera.filtro.FiltroParams;
import br.com.eng.recupera.filtro.FiltroSql;
import br.com.eng.recupera.importacao.CargaRepository;
import br.com.eng.recupera.indicador.IndicadorResposta;
import br.com.eng.recupera.indicador.IndicadorResposta.Serie;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;

import java.sql.Timestamp;
import java.time.OffsetDateTime;
import java.time.ZoneId;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Pecas comuns dos indicadores F1-02 a F1-07: consultas sobre a tabela ordem (alias "o") com os filtros da URL, series por
 * chave de pesquisa e a resposta padrao. A chave "parceiro" e o parceiro inicial, como no F1-01.
 */
abstract class F1Base {
    protected final NamedParameterJdbcTemplate jdbc;
    protected final CargaRepository cargas;

    F1Base(NamedParameterJdbcTemplate jdbc, CargaRepository cargas) { this.jdbc = jdbc; this.cargas = cargas; }

    /** Chave da serie na resposta e expressao sobre "o". Os nomes sao os do F1-01 (a interface mapeia para o filtro). */
    record Chave(String nome, String expr) {}

    static final Chave CLUSTER = new Chave("cluster", "o.cluster"), REGIONAL = new Chave("regional", "o.regional"),
            UF = new Chave("uf", "o.uf"), SAFRA = new Chave("safra", "to_char(o.safra_mes, 'YYYY-MM')"),
            TIPO_MATERIAL = new Chave("tipo_material", "o.tipo_material"), SITUACAO = new Chave("situacao_cliente", "o.situacao_cliente"),
            PARCEIRO = new Chave("parceiro", "o.parceiro");

    FiltroSql filtro(FiltroParams f) { return FiltroSql.sobre(f, "o"); }

    /**
     * Uma serie por chave: "from" ja com where e filtros; "total" e "parte" sao agregados (ex.: count(*) e
     * count(*) filter (where ...)). Ordem: maior grupo primeiro, ate 50.
     */
    List<Serie> serie(Chave c, String from, MapSqlParameterSource p, String total, String parte) {
        return jdbc.query("select " + c.expr() + " k, " + total + " o, " + parte + " v " + from + " group by 1 order by 2 desc, 1 limit 50", p,
                (rs, i) -> new Serie(c.nome(), rs.getString("k"), rs.getLong("o"), rs.getLong("v"), pct(rs.getLong("v"), rs.getLong("o"))));
    }

    Map<String, List<Serie>> series(List<Chave> chaves, String from, MapSqlParameterSource p, String total, String parte) {
        Map<String, List<Serie>> r = new LinkedHashMap<>();
        for (Chave c : chaves) r.put(c.nome(), serie(c, from, p, total, parte));
        return r;
    }

    IndicadorResposta resposta(String codigo, String nome, String estado, Map<String, Object> valor, Map<String, List<Serie>> series,
                               List<Map<String, Object>> linhas, List<String> campos, String fonte, String regra, FiltroParams f) {
        var carga = cargas.ultima();
        OffsetDateTime em = carga == null || carga.get("concluida_em") == null ? null
                : ((Timestamp) carga.get("concluida_em")).toInstant().atZone(ZoneId.systemDefault()).toOffsetDateTime();
        return new IndicadorResposta(codigo, nome, estado, valor, series, linhas, campos, fonte, regra, f.comoMapa(), em);
    }

    static double pct(long parte, long total) { return total == 0 ? 0 : Math.round(parte * 1000.0 / total) / 10.0; }

    static Double pctOuNulo(long parte, long total) { return total == 0 ? null : Math.round(parte * 1000.0 / total) / 10.0; }

    static long l(Map<String, Object> m, String k) { Object v = m == null ? null : m.get(k); return v == null ? 0 : ((Number) v).longValue(); }

    static Map<String, Object> linha(Object... pares) {
        Map<String, Object> m = new LinkedHashMap<>();
        for (int i = 0; i + 1 < pares.length; i += 2) m.put((String) pares[i], pares[i + 1]);
        return m;
    }
}
