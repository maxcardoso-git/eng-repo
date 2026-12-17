package br.com.eng.recupera.ponto;

import br.com.eng.recupera.filtro.FiltroParams;
import br.com.eng.recupera.filtro.FiltroSql;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Component;

import java.time.LocalDate;
import java.util.*;

import static br.com.eng.recupera.ponto.Quadro.pct;

/**
 * Ponto 9 | Parceiro fora do padrao: scorecard da cerca eletronica por parceiro e cluster no periodo (F2-B6 e F2-B7).
 * Destaque: mais de P9_LIMIAR_PP pontos acima da mediana do cluster, com pelo menos AMOSTRA_MINIMA na base da medida.
 * Aqui "parceiro" e a transportadora da ocorrencia, nao o parceiro inicial da ordem.
 */
@Component
public class Ponto09 implements AnalisePonto {
    private final NamedParameterJdbcTemplate jdbc;
    private final PontoRepository pontos;

    public Ponto09(NamedParameterJdbcTemplate jdbc, PontoRepository pontos) { this.jdbc = jdbc; this.pontos = pontos; }

    @Override public int numero() { return 9; }

    @Override public String fonte() { return "agg_p9_parceiro (ocorrencia_toolbox, ordem, parceiro)"; }

    public static final List<String> DIMENSOES = List.of("FORA", "SEM_COORDENADAS", "ISC");

    public static String rotuloDimensao(String d) {
        return switch (d) {
            case "FORA" -> "Fora do raio";
            case "SEM_COORDENADAS" -> "Sem coordenadas";
            case "ISC" -> "Insucesso seguido de coleta";
            default -> d;
        };
    }

    /** Periodo: mes (o da data de corte), 3m ou 12m (ate o mes da data de corte). Padrao 3m. */
    public record Periodo(String chave, LocalDate inicio, LocalDate fim, String rotulo) {}

    public Periodo periodo(Contexto c) {
        String p = c.param("periodo");
        if (p == null || !List.of("mes", "3m", "12m").contains(p)) p = "3m";
        LocalDate mes = c.corte() == null ? LocalDate.of(1900, 1, 1) : c.corte().withDayOfMonth(1);
        int meses = switch (p) { case "mes" -> 1; case "12m" -> 12; default -> 3; };
        LocalDate ini = mes.minusMonths(meses - 1);
        String rot = meses == 1 ? Texto.mes(mes) : "de " + Texto.mes(ini) + " a " + Texto.mes(mes);
        return new Periodo(p, ini, mes.plusMonths(1), rot);
    }

    public record Destaque(String parceiro, String cluster, String dimensao, double valor, double mediana, double diferenca, long base) {}

    public record Scorecard(Periodo periodo, List<Map<String, Object>> linhas, List<Destaque> destaques, int limiar, int minimo, int dias) {}

    /** Visao ou tabela, conforme os filtros: a view nao tem perfil nem faixa de idade. */
    private String origem(FiltroParams f) {
        boolean aoVivo = (f.perfil() != null && !f.perfil().isEmpty()) || (f.faixaIdade() != null && !f.faixaIdade().isEmpty());
        if (!aoVivo) return "agg_p9_parceiro a";
        return """
            (select o.safra_mes, o.cluster, o.regional, o.uf, o.cidade, o.tipo_material, o.situacao_cliente, o.perfil, o.faixa_idade,
                    coalesce(p.nome_normalizado, t.transportadora, 'SEM PARCEIRO') parceiro, date_trunc('month', t.ocorrido_em)::date mes,
                    1 visitas, (t.posicao = 'FORA')::int fora, (t.posicao = 'SEM_COORDENADAS')::int sem_coordenadas,
                    coalesce(t.insucesso, false)::int insucessos,
                    (coalesce(t.insucesso, false) and o.data_coleta >= t.ocorrido_em::date
                     and o.data_coleta <= t.ocorrido_em::date + :p_dias)::int isc
             from ocorrencia_toolbox t join ordem o on o.id = t.ordem_id left join parceiro p on p.id = t.parceiro_id
             where coalesce(t.motivo_normalizado, '') <> 'ENTREGUE_CD') a""";
    }

    public Scorecard scorecard(Contexto c) {
        int limiar = pontos.parametro("P9_LIMIAR_PP", 10), minimo = pontos.parametro("AMOSTRA_MINIMA", 30),
                dias = pontos.parametro("P9_DIAS_ISC", 2);
        Periodo per = periodo(c);
        FiltroParams f = c.filtros();
        String from = origem(f);
        var fs = from.startsWith("agg_") ? FiltroSql.sobre(f, "a") : FiltroSql.completo(f, "a");
        fs.condicao("a.mes >= :p_ini and a.mes < :p_fim");
        fs.params().addValue("p_ini", per.inicio()).addValue("p_fim", per.fim()).addValue("p_dias", dias);
        List<Map<String, Object>> celulas = jdbc.queryForList("""
            select a.parceiro, a.cluster, sum(a.visitas) visitas, sum(a.fora) fora, sum(a.sem_coordenadas) sem,
                   sum(a.insucessos) insucessos, sum(a.isc) isc
            from %s where %s group by 1, 2 order by 2, 1""".formatted(from, fs.where()), fs.params());

        // mediana do cluster em cada dimensao, entre os parceiros com amostra
        Map<String, Map<String, Double>> medianas = new HashMap<>();
        Map<String, List<Map<String, Object>>> porCluster = new LinkedHashMap<>();
        for (var m : celulas) porCluster.computeIfAbsent(String.valueOf(m.get("cluster")), k -> new ArrayList<>()).add(m);
        for (var e : porCluster.entrySet()) {
            Map<String, Double> med = new HashMap<>();
            for (String d : DIMENSOES) {
                List<Double> vs = new ArrayList<>();
                for (var m : e.getValue()) { Double v = valor(m, d); if (base(m, d) >= minimo && v != null) vs.add(v); }
                med.put(d, mediana(vs));
            }
            medianas.put(e.getKey(), med);
        }
        List<Destaque> destaques = new ArrayList<>();
        List<Map<String, Object>> linhas = new ArrayList<>();
        for (var m : celulas) {
            String cl = String.valueOf(m.get("cluster"));
            Map<String, Object> l = new LinkedHashMap<>();
            l.put("parceiro", m.get("parceiro"));
            l.put("cluster", m.get("cluster"));
            l.put("visitas", num(m, "visitas"));
            l.put("insucessos", num(m, "insucessos"));
            for (String d : DIMENSOES) {
                Double v = valor(m, d), med = medianas.get(cl).get(d);
                boolean dest = v != null && med != null && base(m, d) >= minimo && v - med > limiar;
                Map<String, Object> cel = new LinkedHashMap<>();
                cel.put("valor", v);
                cel.put("mediana", med);
                cel.put("ocorrencias", switch (d) { case "FORA" -> num(m, "fora"); case "SEM_COORDENADAS" -> num(m, "sem"); default -> num(m, "isc"); });
                cel.put("base", base(m, d));
                cel.put("destaque", dest);
                l.put(d, cel);
                if (dest) destaques.add(new Destaque((String) m.get("parceiro"), cl, d, v, med, Math.round((v - med) * 10) / 10.0, base(m, d)));
            }
            linhas.add(l);
        }
        destaques.sort(Comparator.comparingDouble(Destaque::diferenca).reversed());
        return new Scorecard(per, linhas, destaques, limiar, minimo, dias);
    }

    private static long num(Map<String, Object> m, String k) { Object v = m.get(k); return v == null ? 0 : ((Number) v).longValue(); }

    private static long base(Map<String, Object> m, String d) { return "ISC".equals(d) ? num(m, "insucessos") : num(m, "visitas"); }

    private static Double valor(Map<String, Object> m, String d) {
        return switch (d) {
            case "FORA" -> pct(num(m, "fora"), num(m, "visitas"));
            case "SEM_COORDENADAS" -> pct(num(m, "sem"), num(m, "visitas"));
            default -> pct(num(m, "isc"), num(m, "insucessos"));
        };
    }

    static Double mediana(List<Double> vs) {
        if (vs.isEmpty()) return null;
        var s = new ArrayList<>(vs);
        Collections.sort(s);
        int n = s.size();
        double m = n % 2 == 1 ? s.get(n / 2) : (s.get(n / 2 - 1) + s.get(n / 2)) / 2;
        return Math.round(m * 10) / 10.0;
    }

    @Override
    public String regra(Contexto c) {
        return "Cerca eletrônica, por parceiro e cluster, " + periodo(c).rotulo() + ": visitas fora do raio, sem coordenadas e "
                + "insucesso seguido de coleta em até " + pontos.parametro("P9_DIAS_ISC", 2) + " dias. Destaque: mais de "
                + pontos.parametro("P9_LIMIAR_PP", 10) + " pontos acima da mediana do cluster, com pelo menos "
                + pontos.parametro("AMOSTRA_MINIMA", 30) + " visitas (ou insucessos) na base.";
    }

    @Override
    public boolean contaOrdens() { return false; }

    @Override
    public Cartao cartao(Contexto c, long tamanhoLista) {
        var s = scorecard(c);
        String nota;
        if (s.destaques().isEmpty()) nota = "Nenhum parceiro acima do limiar " + s.periodo().rotulo() + ".";
        else {
            var d = s.destaques().get(0);
            nota = "Maior: " + d.parceiro() + " em " + d.cluster() + ", " + rotuloDimensao(d.dimensao()).toLowerCase() + " "
                    + Texto.pct(d.valor()) + " contra " + Texto.pct(d.mediana()) + " de mediana.";
        }
        int n = s.destaques().size();
        return new Cartao(n, Texto.plural(n, "destaque", "destaques"),
                "de parceiro fora do padrão no cluster, " + s.periodo().rotulo(), nota);
    }

    @Override
    public List<Quadro> quadros(Contexto c) {
        var s = scorecard(c);
        var q = Quadro.de("destaques", "Destaques do período")
                .nota(s.destaques().isEmpty() ? "Nenhum parceiro passa do limiar no recorte e no período."
                        : "Cada linha é um parceiro, num cluster, numa medida. Clique filtra pelo parceiro.")
                .coluna("valor", "Parceiro", "pct").coluna("mediana", "Mediana do cluster", "pct")
                .coluna("diferenca", "Diferença", "pp").coluna("base", "Base", "int")
                .barra("diferenca", "Pontos acima da mediana");
        for (var d : s.destaques())
            q.linha(d.parceiro() + "|" + d.cluster() + "|" + d.dimensao(), d.parceiro() + " · " + d.cluster() + " · " + rotuloDimensao(d.dimensao()),
                    "parceiro", d.parceiro(), true, false,
                    "valor", d.valor(), "mediana", d.mediana(), "diferenca", d.diferenca(), "base", d.base());

        // por parceiro, somando os clusters do recorte
        Map<String, long[]> tot = new TreeMap<>();
        for (var l : s.linhas()) {
            long[] t = tot.computeIfAbsent((String) l.get("parceiro"), k -> new long[5]);
            t[0] += (long) l.get("visitas");
            t[1] += (long) ((Map<?, ?>) l.get("FORA")).get("ocorrencias");
            t[2] += (long) ((Map<?, ?>) l.get("SEM_COORDENADAS")).get("ocorrencias");
            t[3] += (long) l.get("insucessos");
            t[4] += (long) ((Map<?, ?>) l.get("ISC")).get("ocorrencias");
        }
        Set<String> comDestaque = new HashSet<>();
        s.destaques().forEach(d -> comDestaque.add(d.parceiro()));
        var p = Quadro.de("parceiros", "Por parceiro, no recorte")
                .nota("Soma dos clusters do recorte. Base de insucesso seguido de coleta: visitas com insucesso.")
                .coluna("visitas", "Visitas", "int").coluna("fora", "Fora do raio", "pct")
                .coluna("sem", "Sem coordenadas", "pct").coluna("isc", "Insucesso seguido de coleta", "pct")
                .barra("fora", "Fora do raio");
        tot.forEach((par, t) -> p.linha(par, par, "parceiro", par, comDestaque.contains(par), t[0] < s.minimo(),
                "visitas", t[0], "fora", pct(t[1], t[0]), "sem", pct(t[2], t[0]), "isc", pct(t[4], t[3])));
        return List.of(q.criar(), p.criar());
    }

    private static String condicaoDimensao(String d) {
        return switch (d) {
            case "FORA" -> "t.posicao = 'FORA'";
            case "SEM_COORDENADAS" -> "t.posicao = 'SEM_COORDENADAS'";
            default -> "(coalesce(t.insucesso, false) and o.data_coleta >= t.ocorrido_em::date and o.data_coleta <= t.ocorrido_em::date + :p_dias)";
        };
    }

    /**
     * As ocorrencias por tras do numero: com grupo (FORA, SEM_COORDENADAS, ISC), as da medida no recorte; sem grupo, as
     * dos destaques. Uma linha por ordem, com a ocorrencia mais recente que a coloca na lista.
     */
    @Override
    public ListaSql lista(Contexto c) {
        FiltroParams f = c.filtros();
        var fs = FiltroSql.completo(f.semParceiro(), "o");
        MapSqlParameterSource p = fs.params();
        Periodo per = periodo(c);
        p.addValue("p_ini", per.inicio()).addValue("p_fim", per.fim()).addValue("p_dias", pontos.parametro("P9_DIAS_ISC", 2));
        String expParceiro = "coalesce(pc.nome_normalizado, t.transportadora, 'SEM PARCEIRO')";
        String cond;
        String grupo = c.param("grupo");
        if (grupo != null && DIMENSOES.contains(grupo)) cond = condicaoDimensao(grupo);
        else {
            var partes = new ArrayList<String>();
            int i = 0;
            for (var d : scorecard(c).destaques()) {
                partes.add("(" + expParceiro + " = :p_par" + i + " and o.cluster = :p_clu" + i + " and " + condicaoDimensao(d.dimensao()) + ")");
                p.addValue("p_par" + i, d.parceiro()).addValue("p_clu" + i, d.cluster());
                i++;
            }
            cond = partes.isEmpty() ? "false" : String.join(" or ", partes);
        }
        String filtroParceiro = "";
        if (f.parceiro() != null && !f.parceiro().isEmpty()) {
            filtroParceiro = " and " + expParceiro + " in (:p_parceiro)";
            p.addValue("p_parceiro", f.parceiro());
        }
        String joins = """
            join lateral (
              select t.ocorrido_em, t.posicao, t.distancia_m, t.raio_m, t.insucesso, t.motivo_normalizado,
                     %1$s parceiro_oc
              from ocorrencia_toolbox t left join parceiro pc on pc.id = t.parceiro_id
              where t.ordem_id = o.id and t.ocorrido_em >= :p_ini and t.ocorrido_em < :p_fim
                and coalesce(t.motivo_normalizado, '') <> 'ENTREGUE_CD'%2$s and (%3$s)
              order by t.ocorrido_em desc limit 1) oc on true""".formatted(expParceiro, filtroParceiro, cond);
        return new ListaSql(joins, fs.where(), p, "oc.ocorrido_em desc",
                "oc.ocorrido_em, oc.posicao, oc.distancia_m, oc.raio_m, oc.insucesso, oc.motivo_normalizado, oc.parceiro_oc, o.data_coleta");
    }

    @Override
    public String motivo(Map<String, Object> l, Contexto c) {
        var partes = new ArrayList<String>();
        if ("FORA".equals(l.get("posicao"))) {
            Object d = l.get("distancia_m"), r = l.get("raio_m");
            partes.add("visita fora do raio" + (d != null && r != null ? " (" + Texto.inteiro(Math.round(((Number) d).doubleValue()))
                    + " m; raio " + Texto.inteiro(r) + " m)" : ""));
        }
        if ("SEM_COORDENADAS".equals(l.get("posicao"))) partes.add("visita sem coordenadas");
        if (Boolean.TRUE.equals(l.get("insucesso")) && l.get("data_coleta") != null && l.get("ocorrido_em") != null) {
            var ocorrido = ((java.sql.Timestamp) l.get("ocorrido_em")).toInstant().atZone(java.time.ZoneId.of("America/Sao_Paulo")).toLocalDate();
            var coleta = ((java.sql.Date) l.get("data_coleta")).toLocalDate();
            long dias = java.time.temporal.ChronoUnit.DAYS.between(ocorrido, coleta);
            if (dias >= 0 && dias <= pontos.parametro("P9_DIAS_ISC", 2))
                partes.add("insucesso (" + Texto.motivo((String) l.get("motivo_normalizado")) + ") e coleta "
                        + (dias == 0 ? "no mesmo dia" : dias == 1 ? "1 dia depois" : dias + " dias depois"));
        }
        return l.get("parceiro_oc") + ", " + Texto.dia(l.get("ocorrido_em")) + ": "
                + (partes.isEmpty() ? "ocorrência da cerca" : String.join("; ", partes)) + ".";
    }
}
