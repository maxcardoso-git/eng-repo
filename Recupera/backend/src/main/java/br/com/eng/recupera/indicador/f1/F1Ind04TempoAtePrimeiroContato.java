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
 * F1-04 | Tempo ate o primeiro contato (docs/04). Dias de DATA_DESCONEXAO ate o primeiro contato: a primeira DATA_INPUT de
 * evento de jornada (data ja corrigida na carga) ou o primeiro disparo da Aura (docs/08, 2.2), o que vier antes. Mediana
 * e faixas, com a coleta de cada faixa. Contato com data anterior a desconexao aparece a parte, para a Vivo conferir.
 */
@Service
public class F1Ind04TempoAtePrimeiroContato extends F1Base {
    public static final String CODIGO = "F1-04", NOME = "Tempo até o primeiro contato";
    static final List<String> CAMPOS = List.of("DATA_DESCONEXAO", "Eventos: DATA_INPUT", "Eventos: MACROETAPA", "Aura: Data de envio",
            "ORIGEM_DESCONEXAO", "COLETADO");
    static final String FONTE = "ordem, evento, contato_aura";
    static final String REGRA = "Dias de DATA_DESCONEXAO até o primeiro contato: a primeira DATA_INPUT de evento de jornada no log ou o"
            + " primeiro disparo da Aura, o que vier antes. Mediana sobre as ordens com contato; faixas de dias com a coleta de cada uma.";

    public F1Ind04TempoAtePrimeiroContato(NamedParameterJdbcTemplate jdbc, CargaRepository cargas) { super(jdbc, cargas); }

    static final String FROM = """
        from ordem o
        left join lateral (
          select min(x.em)::date primeiro from (
            select coalesce(e.data_input, e.data_evento) em from evento e
            where e.ordem_id = o.id and e.categoria = 'JORNADA' and e.duplicado_de is null
            union all select a.disparo_em from contato_aura a where a.ordem_id = o.id) x) pc on true
        cross join lateral (select pc.primeiro - o.data_desconexao dias) d""";

    record Faixa(String chave, String rotulo, String condicao) {}

    static final List<Faixa> FAIXAS = List.of(
            new Faixa("ate3", "Até 3 dias", "d.dias between 0 and 3"), new Faixa("ate7", "4 a 7 dias", "d.dias between 4 and 7"),
            new Faixa("ate15", "8 a 15 dias", "d.dias between 8 and 15"), new Faixa("ate30", "16 a 30 dias", "d.dias between 16 and 30"),
            new Faixa("mais30", "Mais de 30 dias", "d.dias > 30"), new Faixa("antes", "Contato com data anterior à desconexão", "d.dias < 0"),
            new Faixa("sem", "Sem contato registrado", "d.dias is null"));

    public IndicadorResposta calcular(FiltroParams filtros) {
        var f = filtro(filtros);
        String from = FROM + " where " + f.where();
        var sb = new StringBuilder("select count(*) n, count(*) filter (where d.dias is not null) com,"
                + " percentile_disc(0.5) within group (order by d.dias) filter (where d.dias >= 0) mediana");
        for (var fx : FAIXAS) sb.append(", count(*) filter (where ").append(fx.condicao()).append(") ").append(fx.chave())
                .append(", count(*) filter (where o.coletado and ").append(fx.condicao()).append(") ").append(fx.chave()).append("_col");
        var r = jdbc.queryForMap(sb + " " + from, f.params());
        long total = l(r, "n"), com = l(r, "com");
        var linhas = new ArrayList<Map<String, Object>>();
        for (var fx : FAIXAS) {
            long n = l(r, fx.chave());
            if ("antes".equals(fx.chave()) && n == 0) continue;
            linhas.add(linha("faixa", fx.chave(), "rotulo", fx.rotulo(), "ordens", n, "parte", pctOuNulo(n, total),
                    "coletadas", l(r, fx.chave() + "_col"), "taxa", pctOuNulo(l(r, fx.chave() + "_col"), n)));
        }
        Map<String, Object> valor = new LinkedHashMap<>();
        valor.put("ordens", total);
        valor.put("comContato", com);
        valor.put("medianaDias", r.get("mediana"));
        valor.put("ate3Dias", l(r, "ate3"));
        valor.put("percentualAte3", pctOuNulo(l(r, "ate3"), com));
        var series = series(List.of(CLUSTER, REGIONAL, UF, new Chave("origem_desconexao", "coalesce(o.origem_desconexao, 'NÃO INFORMADA')"), SAFRA),
                from + " and d.dias is not null", f.params(), "count(*)", "count(*) filter (where d.dias between 0 and 3)");
        return resposta(CODIGO, NOME, "pronto", valor, series, linhas, CAMPOS, FONTE, REGRA, filtros);
    }
}
