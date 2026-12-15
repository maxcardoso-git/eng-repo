package br.com.eng.recupera.indicador.f1;

import br.com.eng.recupera.filtro.FiltroParams;
import br.com.eng.recupera.importacao.CargaRepository;
import br.com.eng.recupera.indicador.IndicadorResposta;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * F1-02 | Contatos antes da primeira visita (docs/04). Nas ordens com 1a visita, quantos contatos houve antes dela: 0, 1,
 * 2, 3 ou mais, cruzado com a coleta. Contato e evento de jornada (macroetapa Agendamento) no log ou disparo da Aura
 * (docs/08, 2.2). Os dois registram a mesma jornada no mesmo dia, entao conta um contato por dia. Contato no dia da
 * visita nao conta como antes (a base nao traz a hora da visita), como no ponto 4.
 */
@Service
public class F1Ind02ContatosAntesDaVisita extends F1Base {
    public static final String CODIGO = "F1-02", NOME = "Contatos antes da primeira visita";
    static final List<String> CAMPOS = List.of("DATA_VIS1", "COLETADO", "STATUS_COLETA_VIS1", "Eventos: MACROETAPA", "Eventos: DATA_INPUT",
            "Aura: Data de envio", "EMPRESA_AGENDADORA");
    static final String FONTE = "ordem, tentativa, evento, contato_aura";
    static final String REGRA = "Ordens com 1ª visita (DATA_VIS1). Contatos antes dela: dias distintos com evento de jornada no log"
            + " (DATA_INPUT) ou disparo da Aura antes da data da visita. Coleta: COLETADO; na 1ª visita: STATUS_COLETA_VIS1 com sucesso.";

    public F1Ind02ContatosAntesDaVisita(NamedParameterJdbcTemplate jdbc, CargaRepository cargas) { super(jdbc, cargas); }

    static final String FROM = """
        from ordem o
        join tentativa t1 on t1.ordem_id = o.id and t1.numero = 1 and t1.fonte = 'BI' and t1.data is not null
        left join lateral (
          select count(distinct x.d) n from (
            select coalesce(e.data_input, e.data_evento)::date d from evento e
            where e.ordem_id = o.id and e.categoria = 'JORNADA' and e.duplicado_de is null
            union select a.disparo_em::date from contato_aura a where a.ordem_id = o.id) x
          where x.d < t1.data) c on true""";

    public IndicadorResposta calcular(FiltroParams filtros) {
        var f = filtro(filtros);
        String from = FROM + " where " + f.where();
        var r = jdbc.queryForList("select least(c.n, 3) k, count(*) n, count(*) filter (where o.coletado) col,"
                + " count(*) filter (where t1.sucesso) col1 " + from + " group by 1 order by 1", f.params());
        long total = r.stream().mapToLong(m -> l(m, "n")).sum();
        var linhas = new ArrayList<Map<String, Object>>();
        long com = 0, comCol1 = 0, semCol1 = 0, sem = 0;
        for (int k = 0; k <= 3; k++) {
            final int kk = k;
            var m = r.stream().filter(x -> l(x, "k") == kk).findFirst().orElse(null);
            long n = l(m, "n");
            if (k == 0) { sem = n; semCol1 = l(m, "col1"); } else { com += n; comCol1 += l(m, "col1"); }
            linhas.add(linha("contatos", k, "rotulo", k == 0 ? "Nenhum contato antes" : k == 3 ? "3 ou mais" : k + (k == 1 ? " contato" : " contatos"),
                    "ordens", n, "parte", pctOuNulo(n, total), "coletadas", l(m, "col"), "taxa", pctOuNulo(l(m, "col"), n),
                    "coletadasNa1", l(m, "col1"), "taxa1", pctOuNulo(l(m, "col1"), n)));
        }
        Map<String, Object> valor = new LinkedHashMap<>();
        valor.put("visitadas", total);
        valor.put("comContato", com);
        valor.put("percentual", pct(com, total));
        valor.put("taxa1ComContato", pctOuNulo(comCol1, com));
        valor.put("taxa1SemContato", pctOuNulo(semCol1, sem));
        var series = series(List.of(new Chave("empresa_agendadora", "coalesce(o.empresa_agendadora, 'NI')"), CLUSTER, REGIONAL, UF, SAFRA),
                from, f.params(), "count(*)", "count(*) filter (where c.n > 0)");
        return resposta(CODIGO, NOME, "pronto", valor, series, linhas, CAMPOS, FONTE, REGRA, filtros);
    }
}
