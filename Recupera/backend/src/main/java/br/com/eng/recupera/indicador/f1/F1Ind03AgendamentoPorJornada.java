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
 * F1-03 | Taxa de agendamento por jornada (docs/04). Eventos de jornada do log (JORNADA AURA, Jornada Atento) pelo STATUS:
 * agendado, nao agendado por contato nao responsivo, nao agendado, upload concluido (sem desfecho ainda). Conversao: jornadas
 * que viraram agendamento sobre as jornadas. Preliminar: o status e lido pelo texto, com os valores que o doc 04 cita; o
 * catalogo completo de status segue pendente com a Vivo.
 */
@Service
public class F1Ind03AgendamentoPorJornada extends F1Base {
    public static final String CODIGO = "F1-03", NOME = "Taxa de agendamento por jornada";
    static final List<String> CAMPOS = List.of("Eventos: MACROETAPA", "Eventos: EVENTO", "Eventos: STATUS");
    static final String FONTE = "evento (categoria JORNADA), ordem";
    static final String REGRA = "Cada evento de jornada (macroetapa Agendamento) conta uma jornada, pelo seu STATUS: com \"AGENDADO\" e"
            + " sem \"NAO\", agendada; \"NAO RESPONSIVO\", contato não responsivo; \"NAO AGENDADO\", não agendada; \"UPLOAD\", upload sem"
            + " desfecho. Conversão: agendadas sobre jornadas.";

    public F1Ind03AgendamentoPorJornada(NamedParameterJdbcTemplate jdbc, CargaRepository cargas) { super(jdbc, cargas); }

    /** Etapa do status, pelo texto sem acento e em maiusculas. */
    static final String ETAPA = """
        case when s.n like '%UPLOAD%' then 'UPLOAD'
             when s.n like '%NAO RESPONSIV%' then 'NAO_RESPONSIVO'
             when s.n like '%NAO AGENDAD%' then 'NAO_AGENDADO'
             when s.n like '%AGENDAD%' then 'AGENDADO' else 'OUTRO' end""";

    static final String FROM = """
        from evento e join ordem o on o.id = e.ordem_id
        cross join lateral (select coalesce(normalizar_texto(e.status), '') n) s
        where e.categoria = 'JORNADA' and e.duplicado_de is null""";

    public static final List<String> ETAPAS = List.of("AGENDADO", "NAO_RESPONSIVO", "NAO_AGENDADO", "UPLOAD", "OUTRO");

    public static String rotulo(String etapa) {
        return switch (etapa) {
            case "AGENDADO" -> "Agendada";
            case "NAO_RESPONSIVO" -> "Não agendada: contato não responsivo";
            case "NAO_AGENDADO" -> "Não agendada";
            case "UPLOAD" -> "Upload concluído, sem desfecho";
            default -> "Outro status";
        };
    }

    public IndicadorResposta calcular(FiltroParams filtros) {
        var f = filtro(filtros);
        if (filtros.jornada() != null && !filtros.jornada().isEmpty()) {
            f.condicao("e.evento in (:jornada)");
            f.params().addValue("jornada", filtros.jornada());
        }
        String from = FROM + " and " + f.where();
        var r = jdbc.queryForList("select coalesce(e.evento, 'SEM NOME') jornada, " + ETAPA + " etapa, count(*) n, count(distinct o.id) ordens "
                + from + " group by 1, 2", f.params());

        Map<String, long[]> porEtapa = new LinkedHashMap<>();
        ETAPAS.forEach(x -> porEtapa.put(x, new long[1]));
        Map<String, Map<String, Long>> porJornada = new LinkedHashMap<>();
        for (var m : r) {
            String e = (String) m.get("etapa");
            porEtapa.get(e)[0] += l(m, "n");
            porJornada.computeIfAbsent((String) m.get("jornada"), k -> new LinkedHashMap<>()).merge(e, l(m, "n"), Long::sum);
        }
        long jornadas = porEtapa.values().stream().mapToLong(a -> a[0]).sum();
        long agendadas = porEtapa.get("AGENDADO")[0], aberto = porEtapa.get("UPLOAD")[0];
        Long ordens = jdbc.queryForObject("select count(distinct o.id) " + from, f.params(), Long.class);

        Map<String, Object> valor = new LinkedHashMap<>();
        valor.put("jornadas", jornadas);
        valor.put("ordens", ordens == null ? 0 : ordens);
        valor.put("comDesfecho", jornadas - aberto);
        valor.put("agendadas", agendadas);
        valor.put("conversao", pct(agendadas, jornadas));
        valor.put("conversaoComDesfecho", pctOuNulo(agendadas, jornadas - aberto));
        var etapas = new ArrayList<Map<String, Object>>();
        for (var e : porEtapa.entrySet())
            etapas.add(linha("etapa", e.getKey(), "rotulo", rotulo(e.getKey()), "jornadas", e.getValue()[0], "parte", pctOuNulo(e.getValue()[0], jornadas)));
        valor.put("etapas", etapas);

        var linhas = new ArrayList<Map<String, Object>>();
        porJornada.forEach((j, m) -> {
            long n = m.values().stream().mapToLong(Long::longValue).sum();
            long ag = m.getOrDefault("AGENDADO", 0L), up = m.getOrDefault("UPLOAD", 0L);
            linhas.add(linha("jornada", j, "jornadas", n, "agendadas", ag, "naoResponsivo", m.getOrDefault("NAO_RESPONSIVO", 0L),
                    "naoAgendadas", m.getOrDefault("NAO_AGENDADO", 0L), "semDesfecho", up, "outros", m.getOrDefault("OUTRO", 0L),
                    "conversao", pctOuNulo(ag, n)));
        });
        linhas.sort((a, b) -> Long.compare((Long) b.get("jornadas"), (Long) a.get("jornadas")));
        var series = series(List.of(CLUSTER, REGIONAL, UF, SAFRA, SITUACAO), from, f.params(), "count(*)",
                "count(*) filter (where " + ETAPA.replace('\n', ' ') + " = 'AGENDADO')");
        return resposta(CODIGO, NOME, "preliminar", valor, series, linhas, CAMPOS, FONTE, REGRA, filtros);
    }
}
