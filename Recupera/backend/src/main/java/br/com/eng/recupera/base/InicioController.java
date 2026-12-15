package br.com.eng.recupera.base;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Pagina inicial (docs/12, T1): a base inteira na regua de idade e dois numeros por frente. Sem filtros: e o retrato da
 * base. Idade sempre contra a data de corte, nunca contra o relogio. Cada numero traz campos e regra.
 * GET /api/inicio
 */
@RestController
public class InicioController {
    private final JdbcTemplate jdbc;
    private final BaseService base;

    public InicioController(JdbcTemplate jdbc, BaseService base) { this.jdbc = jdbc; this.base = base; }

    @GetMapping("/api/inicio")
    public Map<String, Object> inicio() {
        Map<String, Object> r = new LinkedHashMap<>();
        LocalDate corte = base.dataCorte();
        r.put("dataCorte", corte);
        r.put("tipo", base.tipoBase());
        if (corte == null || !base.temOrdens()) { r.put("vazia", true); return r; }
        r.put("vazia", false);

        Map<String, Object> tot = jdbc.queryForMap("select count(*) ordens, count(*) filter (where coletado) coletadas from ordem");
        long ordens = n(tot.get("ordens")), coletadas = n(tot.get("coletadas"));
        r.put("ordens", ordens);
        r.put("coletadas", coletadas);
        r.put("abertas", ordens - coletadas);
        r.put("taxaColeta", pct(coletadas, ordens));
        r.put("campos", List.of("ORDEM DESCONEXÃO", "COLETADO", "DATA_DESCONEXAO"));

        // Regua: meses completos entre DATA_DESCONEXAO e a data de corte; 25 ou mais numa faixa so.
        List<Map<String, Object>> idade = new ArrayList<>();
        jdbc.query("""
            with i as (
              select least(25, (extract(year from age(?::date, data_desconexao)) * 12
                               + extract(month from age(?::date, data_desconexao)))::int) meses, coletado
              from ordem where data_desconexao <= ?::date)
            select g.m, count(i.meses) ordens, count(i.meses) filter (where i.coletado) coletadas
            from generate_series(0, 25) g(m) left join i on i.meses = g.m
            group by g.m order by g.m""", rs -> {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("meses", rs.getInt(1));
            m.put("ordens", rs.getLong(2));
            m.put("coletadas", rs.getLong(3));
            m.put("abertas", rs.getLong(2) - rs.getLong(3));
            idade.add(m);
        }, corte, corte, corte);
        r.put("idade", idade);
        r.put("idadeRegra", "Meses completos entre DATA_DESCONEXAO e a data de corte. 25 ou mais numa faixa só.");

        int janela = parametro("JANELA_REGULAR_MESES", 6), encerramento = parametro("IDADE_ENCERRAMENTO_MESES", 25),
                ausencias = parametro("P6_N_AUSENCIAS", 2);

        // Frente 1
        Map<String, Object> f1 = jdbc.queryForMap("""
            select coalesce(sum(sem_contato), 0) sem_contato, coalesce(sum(ordens), 0) ordens from agg_f1_01_sem_contato""");
        Map<String, Object> v1 = jdbc.queryForMap("""
            select count(*) visitadas,
                   count(*) filter (where o.primeiro_contato_em is null or o.primeiro_contato_em::date >= t.data) sem_contato_antes
            from ordem o join tentativa t on t.ordem_id = o.id and t.numero = 1 and t.fonte = 'BI' and t.data is not null""");
        r.put("frente1", List.of(
                numero("Sem contato registrado", n(f1.get("sem_contato")), n(f1.get("ordens")),
                        List.of("QTDE_CONTATO_CLIENTE", "RETORNOS_IOP.EVENTO", "Aura: ordem"),
                        "Contato zero na base por ordem, sem evento de jornada e sem disparo da Aura."),
                numero("Primeira visita sem contato antes", n(v1.get("sem_contato_antes")), n(v1.get("visitadas")),
                        List.of("DATA_VIS1", "Aura: Data de envio", "RETORNOS_IOP.DATA_EVENTO"),
                        "Primeiro contato (Aura ou jornada) ausente ou no mesmo dia ou depois de DATA_VIS1.")));

        // Frente 2
        Map<String, Object> v2 = jdbc.queryForMap("""
            select count(*) filter (where t.numero = 1) primeiras, count(*) filter (where t.numero = 1 and t.sucesso) coletas_primeira
            from tentativa t where t.fonte = 'BI' and t.data is not null""");
        Map<String, Object> a2 = jdbc.queryForMap("""
            select count(*) abertas, count(*) filter (where a.n >= ?) com_ausencias
            from ordem o left join (select ordem_id, count(*) n from tentativa where motivo = 'AUSENCIA' group by 1) a on a.ordem_id = o.id
            where not o.coletado""", ausencias);
        r.put("frente2", List.of(
                numero("Coleta na primeira visita", n(v2.get("coletas_primeira")), n(v2.get("primeiras")),
                        List.of("DATA_VIS1", "STATUS_COLETA_VIS1"), "Resultado da primeira visita que o de-para classifica como coleta."),
                numero(ausencias + " ausências ou mais, sem coleta", n(a2.get("com_ausencias")), n(a2.get("abertas")),
                        List.of("STATUS_COLETA_VIS1 a VIS3", "STATUS_COLETA_VIS_M3", "COLETADO"),
                        "Ordens sem coleta com " + ausencias + " ou mais visitas de cliente ausente (parâmetro P6_N_AUSENCIAS, preliminar).")));

        // Frente 3
        Map<String, Object> v3 = jdbc.queryForMap("""
            with i as (select (extract(year from age(?::date, data_desconexao)) * 12 + extract(month from age(?::date, data_desconexao)))::int meses
                       from ordem where not coletado)
            select count(*) abertas, count(*) filter (where meses > ?) fora_janela, count(*) filter (where meses >= ?) encerramento from i""",
                corte, corte, janela, encerramento);
        r.put("frente3", List.of(
                numero("Fora da janela regular, sem coleta", n(v3.get("fora_janela")), n(v3.get("abertas")),
                        List.of("DATA_DESCONEXAO", "COLETADO"), "Mais de " + janela + " meses desde a desconexão (JANELA_REGULAR_MESES)."),
                numero(encerramento + " meses ou mais, sem coleta", n(v3.get("encerramento")), n(v3.get("abertas")),
                        List.of("DATA_DESCONEXAO", "COLETADO"), "Idade a partir da qual a ordem entra no histórico para o encerramento (IDADE_ENCERRAMENTO_MESES).")));
        r.put("fonte", "ordem, tentativa, agg_f1_01_sem_contato, parametro");
        return r;
    }

    private Map<String, Object> numero(String rotulo, long valor, long total, List<String> campos, String regra) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("rotulo", rotulo);
        m.put("valor", valor);
        m.put("total", total);
        m.put("percentual", pct(valor, total));
        m.put("campos", campos);
        m.put("regra", regra);
        return m;
    }

    private int parametro(String chave, int padrao) {
        List<BigDecimal> v = jdbc.queryForList("select valor from parametro where chave = ? and escopo = 'GLOBAL'", BigDecimal.class, chave);
        return v.isEmpty() || v.get(0) == null ? padrao : v.get(0).intValue();
    }

    private static long n(Object o) { return o == null ? 0 : ((Number) o).longValue(); }

    private static double pct(long parte, long total) { return total == 0 ? 0 : Math.round(parte * 1000.0 / total) / 10.0; }
}
