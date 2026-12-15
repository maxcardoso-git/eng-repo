package br.com.eng.recupera.indicador.f1;

import br.com.eng.recupera.filtro.FiltroParams;
import br.com.eng.recupera.importacao.CargaRepository;
import br.com.eng.recupera.indicador.IndicadorResposta;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;

import java.util.*;

/**
 * F1-05 | Visita agendada contra visita surpresa (docs/04). Nas ordens com 1a visita: modalidade (SITUACAO_AGENDAMENTO;
 * vazio conta como sem agendamento, como no ponto 1) e, na agendada, se a agenda foi cumprida. Efetividade: coleta na 1a
 * visita (STATUS_COLETA_VIS1), coleta e visitas por coleta. Visita sem agendamento e modalidade prevista, nao erro.
 */
@Service
public class F1Ind05AgendadaContraSurpresa extends F1Base {
    public static final String CODIGO = "F1-05", NOME = "Visita agendada contra visita surpresa";
    static final List<String> CAMPOS = List.of("SITUACAO_AGENDAMENTO", "AGENDA_CUMPRIDA", "COLETADO", "STATUS_COLETA_VIS1", "EMPRESA_VIS1",
            "QTDE_TOT_VISITA");
    static final String FONTE = "ordem, tentativa (de_para_resultado_visita)";
    static final String REGRA = "Ordens com 1ª visita. Agendada: SITUACAO_AGENDAMENTO igual a AGENDADO, separada por AGENDA_CUMPRIDA; o"
            + " resto é visita sem agendamento (surpresa). Coleta na 1ª visita: STATUS_COLETA_VIS1 com sucesso no de-para. Visitas por"
            + " coleta: QTDE_TOT_VISITA sobre as coletadas.";

    public F1Ind05AgendadaContraSurpresa(NamedParameterJdbcTemplate jdbc, CargaRepository cargas) { super(jdbc, cargas); }

    static final String MODALIDADE = """
        case when o.situacao_agendamento = 'AGENDADO' then case when o.agenda_cumprida then 'AGENDADA_CUMPRIDA' else 'AGENDADA_NAO_CUMPRIDA' end
             else 'SURPRESA' end""";

    static final String FROM = """
        from ordem o join tentativa t1 on t1.ordem_id = o.id and t1.numero = 1 and t1.fonte = 'BI'
        left join parceiro p1 on p1.id = t1.parceiro_id""";

    public static final List<String> MODALIDADES = List.of("AGENDADA_CUMPRIDA", "AGENDADA_NAO_CUMPRIDA", "SURPRESA");

    public static String rotulo(String m) {
        return switch (m) {
            case "AGENDADA_CUMPRIDA" -> "Agendada, agenda cumprida";
            case "AGENDADA_NAO_CUMPRIDA" -> "Agendada, agenda não cumprida";
            default -> "Sem agendamento (surpresa)";
        };
    }

    public IndicadorResposta calcular(FiltroParams filtros) {
        var f = filtro(filtros);
        String from = FROM + " where " + f.where();
        var r = jdbc.queryForList("select " + MODALIDADE + " m, count(*) n, count(*) filter (where t1.sucesso) col1,"
                + " count(*) filter (where o.coletado) col, coalesce(sum(o.qtde_tot_visita) filter (where o.coletado), 0) vis " + from
                + " group by 1", f.params());
        long total = r.stream().mapToLong(m -> l(m, "n")).sum();
        var linhas = new ArrayList<Map<String, Object>>();
        long ag = 0, agCol1 = 0;
        for (String mod : MODALIDADES) {
            var m = r.stream().filter(x -> mod.equals(x.get("m"))).findFirst().orElse(null);
            long n = l(m, "n");
            if (!"SURPRESA".equals(mod)) { ag += n; agCol1 += l(m, "col1"); }
            linhas.add(linha("modalidade", mod, "rotulo", rotulo(mod), "ordens", n, "parte", pctOuNulo(n, total),
                    "coletadasNa1", l(m, "col1"), "taxa1", pctOuNulo(l(m, "col1"), n), "coletadas", l(m, "col"),
                    "taxa", pctOuNulo(l(m, "col"), n),
                    "visitasPorColeta", l(m, "col") == 0 ? null : Math.round(l(m, "vis") * 100.0 / l(m, "col")) / 100.0));
        }
        var su = r.stream().filter(x -> "SURPRESA".equals(x.get("m"))).findFirst().orElse(null);
        Double tAg = pctOuNulo(agCol1, ag), tSu = pctOuNulo(l(su, "col1"), l(su, "n"));

        // por parceiro da 1a visita: coleta na 1a visita, agendada e surpresa
        var pp = jdbc.queryForList("select coalesce(p1.nome_normalizado, 'SEM PARCEIRO') parceiro,"
                + " count(*) filter (where o.situacao_agendamento = 'AGENDADO') ag,"
                + " count(*) filter (where o.situacao_agendamento = 'AGENDADO' and t1.sucesso) ag1,"
                + " count(*) filter (where coalesce(o.situacao_agendamento, '') <> 'AGENDADO') su,"
                + " count(*) filter (where coalesce(o.situacao_agendamento, '') <> 'AGENDADO' and t1.sucesso) su1 " + from
                + " group by 1 order by count(*) desc, 1", f.params());
        var porParceiro = new ArrayList<Map<String, Object>>();
        for (var m : pp) {
            Double a = pctOuNulo(l(m, "ag1"), l(m, "ag")), s = pctOuNulo(l(m, "su1"), l(m, "su"));
            porParceiro.add(linha("parceiro", m.get("parceiro"), "agendadas", l(m, "ag"), "taxa1Agendada", a, "surpresa", l(m, "su"),
                    "taxa1Surpresa", s, "diferenca", a == null || s == null ? null : Math.round((a - s) * 10) / 10.0));
        }
        Map<String, Object> valor = new LinkedHashMap<>();
        valor.put("visitadas", total);
        valor.put("agendadas", ag);
        valor.put("surpresa", l(su, "n"));
        valor.put("taxa1Agendada", tAg);
        valor.put("taxa1Surpresa", tSu);
        valor.put("diferenca", tAg == null || tSu == null ? null : Math.round((tAg - tSu) * 10) / 10.0);
        valor.put("porParceiro", porParceiro);
        var series = series(List.of(CLUSTER, REGIONAL, UF, TIPO_MATERIAL), from, f.params(), "count(*)", "count(*) filter (where t1.sucesso)");
        return resposta(CODIGO, NOME, "pronto", valor, series, linhas, CAMPOS, FONTE, REGRA, filtros);
    }
}
