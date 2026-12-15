package br.com.eng.recupera.indicador.f1;

import br.com.eng.recupera.filtro.FiltroParams;
import br.com.eng.recupera.filtro.FiltroSql;
import br.com.eng.recupera.importacao.CargaRepository;
import br.com.eng.recupera.indicador.IndicadorResposta;
import br.com.eng.recupera.indicador.IndicadorResposta.Serie;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;

import java.sql.Timestamp;
import java.time.OffsetDateTime;
import java.time.ZoneId;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * F1-01 | Ordens sem contato registrado (docs/04-indicadores.md).
 * QTDE_CONTATO_CLIENTE igual a zero, ou nenhum evento de macroetapa Agendamento em RETORNOS_IOP.
 * Percentual sobre o recorte, e sobre as nao coletadas. Le a view agg_f1_01_sem_contato.
 * E a fatia vertical de referencia: replicar este padrao para os demais indicadores.
 */
@Service
public class F1Ind01OrdensSemContato {
    public static final String CODIGO = "F1-01";
    public static final String NOME = "Ordens sem contato registrado";
    public static final List<String> CAMPOS = List.of("QTDE_CONTATO_CLIENTE", "RETORNOS_IOP.MACROETAPA", "RETORNOS_IOP.EVENTO", "Aura: ordem", "COLETADO");
    private static final String FONTE = "agg_f1_01_sem_contato (ordem, evento, contato_aura)";
    static final String REGRA = "Sem contato: QTDE_CONTATO_CLIENTE igual a zero, nenhum evento de jornada no log e nenhum disparo da Aura.";

    private final NamedParameterJdbcTemplate jdbc;
    private final CargaRepository cargas;

    public F1Ind01OrdensSemContato(NamedParameterJdbcTemplate jdbc, CargaRepository cargas) { this.jdbc = jdbc; this.cargas = cargas; }

    public IndicadorResposta calcular(FiltroParams filtros) {
        var f = FiltroSql.sobre(filtros, "a");
        String base = "from agg_f1_01_sem_contato a where " + f.where();

        Map<String, Object> cab = jdbc.queryForMap(
                "select coalesce(sum(ordens),0) ordens, coalesce(sum(sem_contato),0) sem_contato, "
                        + "coalesce(sum(nao_coletadas),0) nao_coletadas, coalesce(sum(nao_coletadas_sem_contato),0) nao_coletadas_sem_contato "
                        + base, f.params());
        long ordens = ((Number) cab.get("ordens")).longValue();
        long semContato = ((Number) cab.get("sem_contato")).longValue();
        long naoColetadas = ((Number) cab.get("nao_coletadas")).longValue();
        long naoColSem = ((Number) cab.get("nao_coletadas_sem_contato")).longValue();

        Map<String, Object> valor = new LinkedHashMap<>();
        valor.put("ordens", ordens);
        valor.put("semContato", semContato);
        valor.put("percentual", pct(semContato, ordens));
        valor.put("naoColetadas", naoColetadas);
        valor.put("percentualSobreNaoColetadas", pct(naoColSem, naoColetadas));

        Map<String, List<Serie>> series = new LinkedHashMap<>();
        for (String chave : List.of("cluster", "regional", "uf", "tipo_material", "situacao_cliente", "parceiro")) {
            series.put(chave, serie(chave, base, f));
        }
        series.put("safra", serie("to_char(safra_mes, 'YYYY-MM')", base, f, "safra"));

        var carga = cargas.ultima();
        OffsetDateTime cargaEm = carga.get("concluida_em") == null ? null
                : ((Timestamp) carga.get("concluida_em")).toInstant().atZone(ZoneId.systemDefault()).toOffsetDateTime();
        return new IndicadorResposta(CODIGO, NOME, "pronto", valor, series, List.of(), CAMPOS, FONTE, REGRA, filtros.comoMapa(), cargaEm);
    }

    private List<Serie> serie(String expr, String base, FiltroSql f) { return serie(expr, base, f, expr); }

    private List<Serie> serie(String expr, String base, FiltroSql f, String nome) {
        return jdbc.query("select " + expr + " k, sum(ordens) o, sum(sem_contato) v " + base
                        + " group by 1 order by v desc nulls last limit 50", f.params(),
                (rs, i) -> new Serie(nome, rs.getString("k"), rs.getLong("o"), rs.getLong("v"), pct(rs.getLong("v"), rs.getLong("o"))));
    }

    private static double pct(long parte, long total) { return total == 0 ? 0 : Math.round(parte * 1000.0 / total) / 10.0; }
}
