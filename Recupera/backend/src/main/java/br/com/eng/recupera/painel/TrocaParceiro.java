package br.com.eng.recupera.painel;

import br.com.eng.recupera.ponto.PontoRepository;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.*;

/**
 * Sugestao de parceiro na troca (docs/15, secao 5.11). Por regiao (CLUSTER) e parceiro, visitas com coleta divididas pelo
 * total de visitas na janela regular (onde a troca acontece; o especializado entra depois dela), pelo relatorio da cerca eletronica. Entram so parceiros com a amostra minima na regiao; o parceiro atual
 * da ordem nao e sugerido. A sugestao leva sempre a taxa e as visitas do sugerido e do atual e os alertas do sugerido na
 * regiao. O portal nao troca parceiro: o destino e o motor de alocacao.
 */
@RestController
public class TrocaParceiro {
    public static final String TEXTO = "Desempenho observado na base. A alocação considera capacidade, cobertura e contrato, que não "
            + "estão nas bases recebidas. A decisão é de quem opera o motor.";
    public static final String SEM_CLASSIFICACAO = "Comparação sem a classificação dos parceiros; pode misturar regulares e especializados.";

    private final NamedParameterJdbcTemplate jdbc;
    private final PontoRepository repo;

    public TrocaParceiro(NamedParameterJdbcTemplate jdbc, PontoRepository repo) { this.jdbc = jdbc; this.repo = repo; }

    /** Taxa de cada parceiro por regiao, da maior para a menor. Regiao nula: todas. */
    public List<Map<String, Object>> taxas(String regiao) {
        int dias = repo.parametro("P9_DIAS_ISC", 2);
        return jdbc.queryForList("""
            select o.cluster regiao, coalesce(p.nome_normalizado, t.transportadora, 'SEM PARCEIRO') parceiro, count(*) visitas,
                   count(*) filter (where not coalesce(t.insucesso, false)) coletas,
                   round(100.0 * count(*) filter (where not coalesce(t.insucesso, false)) / count(*), 1) taxa,
                   count(*) filter (where t.posicao = 'FORA') fora, count(*) filter (where t.posicao = 'SEM_COORDENADAS') sem_coordenadas,
                   count(*) filter (where coalesce(t.insucesso, false) and o.data_coleta >= t.ocorrido_em::date
                                    and o.data_coleta <= t.ocorrido_em::date + :dias) isc
            from ocorrencia_toolbox t join ordem o on o.id = t.ordem_id left join parceiro p on p.id = t.parceiro_id
            where coalesce(t.motivo_normalizado, '') <> 'ENTREGUE_CD' and o.cluster is not null and t.ocorrido_em < o.data_desconexao + make_interval(months => (select cast(param_num('JANELA_REGULAR_MESES') as int)) + 1)
              and (cast(:regiao as text) is null or o.cluster = :regiao)
            group by 1, 2 order by 1, 5 desc, 3 desc""", new MapSqlParameterSource("dias", dias).addValue("regiao", regiao));
    }

    public int minimo() { return repo.parametro("AMOSTRA_MINIMA", 30); }

    /** Quadro por regiao para a aba Parceiros. GET /api/parceiros/troca */
    @GetMapping("/api/parceiros/troca")
    public Map<String, Object> quadro() {
        int min = minimo();
        Map<String, List<Map<String, Object>>> porRegiao = new LinkedHashMap<>();
        for (var r : taxas(null)) porRegiao.computeIfAbsent((String) r.get("regiao"), k -> new ArrayList<>()).add(linha(r, min));
        var regioes = new ArrayList<Map<String, Object>>();
        porRegiao.forEach((k, v) -> regioes.add(Map.of("regiao", Rotulos.nome(k), "parceiros", v)));
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("regioes", regioes);
        m.put("minimo", min);
        m.put("texto", TEXTO);
        m.put("aviso", SEM_CLASSIFICACAO);
        m.put("regra", "Visitas com coleta divididas pelo total de visitas na janela regular, por região e parceiro, pelo relatório da cerca eletrônica. "
                + "Só é sugerido parceiro com pelo menos " + min + " visitas na região.");
        m.put("campos", List.of("CLUSTER", "Foi Insucesso", "Status", "Transportadora"));
        m.put("fonte", "ocorrencia_toolbox, ordem");
        return m;
    }

    private static Map<String, Object> linha(Map<String, Object> r, int min) {
        Map<String, Object> x = new LinkedHashMap<>();
        x.put("parceiro", Rotulos.nome((String) r.get("parceiro")));
        x.put("chave", r.get("parceiro"));
        x.put("visitas", r.get("visitas"));
        x.put("taxa", r.get("taxa"));
        x.put("fora", r.get("fora"));
        x.put("semCoordenadas", r.get("sem_coordenadas"));
        x.put("isc", r.get("isc"));
        x.put("comAmostra", ((Number) r.get("visitas")).longValue() >= min);
        return x;
    }

    /** Todas as sugestoes de uma vez, por (regiao, parceiro atual). Chave "REGIAO|PARCEIRO". */
    public Map<String, Map<String, Object>> sugestoes() {
        int min = minimo();
        Map<String, List<Map<String, Object>>> porRegiao = new HashMap<>();
        for (var r : taxas(null)) porRegiao.computeIfAbsent((String) r.get("regiao"), k -> new ArrayList<>()).add(linha(r, min));
        return new SugestoesPorRegiao(porRegiao);
    }

    /** Sugestao para uma ordem: regiao e parceiro atual (nome normalizado). Nulo quando nao ha parceiro com amostra. */
    public Map<String, Object> sugestao(String regiao, String atual) {
        if (regiao == null) return null;
        int min = minimo();
        var linhas = taxas(regiao).stream().map(r -> linha(r, min)).toList();
        return escolher(linhas, atual);
    }

    static Map<String, Object> escolher(List<Map<String, Object>> linhas, String atual) {
        Map<String, Object> sug = null, at = null;
        for (var l : linhas) {
            if (Objects.equals(l.get("chave"), atual)) { at = l; continue; }
            if (sug == null && Boolean.TRUE.equals(l.get("comAmostra"))) sug = l;
        }
        if (sug == null) return null;
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("parceiro", sug.get("parceiro"));
        m.put("taxa", sug.get("taxa"));
        m.put("visitas", sug.get("visitas"));
        m.put("alertas", Map.of("fora", sug.get("fora"), "semCoordenadas", sug.get("semCoordenadas"), "isc", sug.get("isc")));
        m.put("atual", at == null ? null : Map.of("parceiro", at.get("parceiro"), "taxa", at.get("taxa"), "visitas", at.get("visitas")));
        m.put("texto", texto(sug, at));
        return m;
    }

    static String texto(Map<String, Object> sug, Map<String, Object> at) {
        var t = new StringBuilder("Parceiro com mais coleta por visita na região: ").append(sug.get("parceiro")).append(", ")
                .append(br.com.eng.recupera.ponto.Texto.pct(sug.get("taxa"))).append(" em ")
                .append(br.com.eng.recupera.ponto.Texto.inteiro(sug.get("visitas"))).append(" visitas");
        if (at != null) t.append(", contra ").append(br.com.eng.recupera.ponto.Texto.pct(at.get("taxa"))).append(" do ")
                .append(at.get("parceiro")).append(" em ").append(br.com.eng.recupera.ponto.Texto.inteiro(at.get("visitas"))).append(" visitas");
        t.append(". Alertas do sugerido na região: ").append(br.com.eng.recupera.ponto.Texto.inteiro(sug.get("fora"))).append(" fora do raio, ")
                .append(br.com.eng.recupera.ponto.Texto.inteiro(sug.get("semCoordenadas"))).append(" sem coordenadas, ")
                .append(br.com.eng.recupera.ponto.Texto.inteiro(sug.get("isc"))).append(" insucessos seguidos de coleta.");
        return t.toString();
    }

    /** Mapa preguicoso: calcula a sugestao de cada (regiao, parceiro) na primeira consulta. */
    private static final class SugestoesPorRegiao extends HashMap<String, Map<String, Object>> {
        private final Map<String, List<Map<String, Object>>> porRegiao;
        SugestoesPorRegiao(Map<String, List<Map<String, Object>>> porRegiao) { this.porRegiao = porRegiao; }
        @Override public Map<String, Object> get(Object chave) {
            String k = String.valueOf(chave);
            if (containsKey(k)) return super.get(k);
            int i = k.indexOf('|');
            var l = porRegiao.get(k.substring(0, i));
            var s = l == null ? null : escolher(l, k.substring(i + 1));
            put(k, s);
            return s;
        }
    }
}
