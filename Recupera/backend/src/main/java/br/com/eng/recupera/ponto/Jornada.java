package br.com.eng.recupera.ponto;

import br.com.eng.recupera.filtro.FiltroSql;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Jornada percorrida antes da primeira visita (pontos 1 e 4, tela T4). Cada ordem do recorte cai em um grupo so, e os
 * grupos somam o recorte inteiro:
 * agendada ou nao (SITUACAO_AGENDAMENTO) x contato antes da 1a visita ou nao (contato_antes_visita, calculado no
 * recalculo: primeiro contato da Aura ou da jornada em dia anterior a DATA_VIS1), mais as ordens sem visita registrada.
 * Agendamento vazio conta como sem agendamento (docs/06, onda 4).
 */
public final class Jornada {
    private Jornada() {}

    public static final String AGENDADA_COM = "AGENDADA_COM_CONTATO";
    public static final String AGENDADA_SEM = "AGENDADA_SEM_CONTATO";
    public static final String SURPRESA_COM = "SURPRESA_COM_CONTATO";
    public static final String SURPRESA_SEM = "SURPRESA_SEM_CONTATO";
    public static final String SEM_VISITA = "SEM_VISITA";
    public static final List<String> GRUPOS = List.of(AGENDADA_COM, AGENDADA_SEM, SURPRESA_COM, SURPRESA_SEM, SEM_VISITA);
    public static final List<String> COM_VISITA = List.of(AGENDADA_COM, AGENDADA_SEM, SURPRESA_COM, SURPRESA_SEM);

    /** Expressao do grupo sobre a tabela ordem com alias "o". */
    public static final String SQL = """
        case when o.contato_antes_visita is null or o.contato_antes_visita = 'SEM_VISITA' then 'SEM_VISITA'
             when o.situacao_agendamento = 'AGENDADO' then
                  case when o.contato_antes_visita = 'SIM' then 'AGENDADA_COM_CONTATO' else 'AGENDADA_SEM_CONTATO' end
             else case when o.contato_antes_visita = 'SIM' then 'SURPRESA_COM_CONTATO' else 'SURPRESA_SEM_CONTATO' end end""";

    /** Data da primeira visita, para o motivo da lista. */
    public static final String DATA_VIS1 = "(select min(t.data) from tentativa t where t.ordem_id = o.id) data_vis1";

    public static String rotulo(String g) {
        return switch (g) {
            case AGENDADA_COM -> "Agendada, com contato antes da 1ª visita";
            case AGENDADA_SEM -> "Agendada, sem contato antes da 1ª visita";
            case SURPRESA_COM -> "Sem agendamento, com contato antes da 1ª visita";
            case SURPRESA_SEM -> "Sem agendamento e sem contato antes da 1ª visita";
            case SEM_VISITA -> "Sem visita registrada";
            default -> g;
        };
    }

    public static boolean surpresa(String g) { return SURPRESA_COM.equals(g) || SURPRESA_SEM.equals(g); }

    /** Numeros de um grupo: ordens, coletadas, coletadas na 1a visita, soma das visitas. */
    public record Numeros(long ordens, long coletadas, long coletadasNa1, long visitas) {
        public static final Numeros ZERO = new Numeros(0, 0, 0, 0);

        public Double taxa() { return Quadro.pct(coletadas, ordens); }

        public Double taxa1() { return Quadro.pct(coletadasNa1, ordens); }

        /** Visitas feitas (em todas as ordens do grupo) por ordem coletada: o esforco do grupo. */
        public Double visitasPorColeta() { return Quadro.razao(visitas, coletadas); }

        public Numeros mais(Numeros o) {
            return new Numeros(ordens + o.ordens, coletadas + o.coletadas, coletadasNa1 + o.coletadasNa1, visitas + o.visitas);
        }

        public Map<String, Object> json() {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("ordens", ordens);
            m.put("coletadas", coletadas);
            m.put("coletadasNa1", coletadasNa1);
            m.put("visitas", visitas);
            m.put("taxa", taxa());
            m.put("taxa1", taxa1());
            m.put("visitasPorColeta", visitasPorColeta());
            return m;
        }
    }

    /**
     * Numeros por grupo e, se dada, por uma dimensao (cluster, parceiro, perfil). Chave do mapa: "dimensao|grupo", ou so
     * o grupo quando a dimensao e nula.
     */
    public static Map<String, Numeros> numeros(NamedParameterJdbcTemplate jdbc, FiltroSql f, String dimensao) {
        String dim = dimensao == null ? "''" : "coalesce(" + dimensao + ", 'NÃO INFORMADO')";
        var r = new LinkedHashMap<String, Numeros>();
        jdbc.query("""
            select %s d, %s g, count(*) n, count(*) filter (where o.coletado) c, count(*) filter (where o.coletada_na = 1) c1,
                   coalesce(sum(o.qtde_tot_visita), 0) v
            from ordem o where %s group by 1, 2""".formatted(dim, SQL, f.where()), f.params(), rs -> {
            String chave = dimensao == null ? rs.getString("g") : rs.getString("d") + "|" + rs.getString("g");
            r.put(chave, new Numeros(rs.getLong("n"), rs.getLong("c"), rs.getLong("c1"), rs.getLong("v")));
        });
        return r;
    }

    public static Numeros de(Map<String, Numeros> m, String chave) { return m.getOrDefault(chave, Numeros.ZERO); }
}
