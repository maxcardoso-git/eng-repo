package br.com.eng.recupera.ponto;

import br.com.eng.recupera.base.BaseService;
import br.com.eng.recupera.filtro.FiltroParams;
import br.com.eng.recupera.filtro.FiltroSql;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.util.MultiValueMap;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.*;

import static br.com.eng.recupera.ponto.Jornada.*;

/**
 * T4 | Frente 1, Rupturas (docs/12): os pontos 1 e 4 lado a lado. Jornada percorrida antes da 1a visita, com a coleta de
 * cada jornada (os grupos somam o recorte); coleta na 1a visita com e sem contato antes; corte por cluster e parceiro.
 * As contas sao as mesmas da analise dos pontos (Jornada), para os numeros baterem entre as telas.
 */
@RestController
public class RupturasController {
    private final NamedParameterJdbcTemplate jdbc;
    private final PontoService pontos;
    private final PontoRepository repo;
    private final BaseService base;
    private final Ponto01 p1;
    private final Ponto04 p4;

    public RupturasController(NamedParameterJdbcTemplate jdbc, PontoService pontos, PontoRepository repo, BaseService base,
                              Ponto01 p1, Ponto04 p4) {
        this.jdbc = jdbc;
        this.pontos = pontos;
        this.repo = repo;
        this.base = base;
        this.p1 = p1;
        this.p4 = p4;
    }

    static final List<String> CAMPOS = List.of("SITUACAO_AGENDAMENTO", "DATA_VIS1", "COLETADO", "QTDE_TOT_VISITA",
            "STATUS_COLETA_VIS1 a VIS_M3", "Aura: Data de envio", "Eventos: categoria JORNADA", "CLUSTER", "PARCEIRO_INICIAL");

    @GetMapping("/api/f1/rupturas")
    public Map<String, Object> rupturas(@RequestParam MultiValueMap<String, String> q) {
        var c = new AnalisePonto.Contexto(FiltroParams.de(q), q, base.dataCorte());
        int minimo = repo.parametro("AMOSTRA_MINIMA", 30);
        Map<String, Object> m = new LinkedHashMap<>();
        var g = p1.grupos(c);
        long total = g.values().stream().mapToLong(Numeros::ordens).sum();
        m.put("total", total);

        var grupos = new ArrayList<Map<String, Object>>();
        for (String codigo : GRUPOS) {
            Numeros n = de(g, codigo);
            Map<String, Object> x = new LinkedHashMap<>();
            x.put("codigo", codigo);
            x.put("rotulo", rotulo(codigo));
            x.put("surpresa", surpresa(codigo));
            x.put("candidato", SURPRESA_SEM.equals(codigo));
            x.put("parte", Quadro.pct(n.ordens(), total));
            x.put("amostraPequena", n.ordens() > 0 && n.ordens() < minimo);
            x.putAll(n.json());
            grupos.add(x);
        }
        m.put("grupos", grupos);

        var contato = new ArrayList<Map<String, Object>>();
        for (String[] par : List.of(new String[]{"AGENDADO", AGENDADA_COM, AGENDADA_SEM}, new String[]{"SURPRESA", SURPRESA_COM, SURPRESA_SEM})) {
            Numeros com = de(g, par[1]), sem = de(g, par[2]);
            Map<String, Object> x = new LinkedHashMap<>();
            x.put("modalidade", par[0]);
            x.put("rotulo", "AGENDADO".equals(par[0]) ? "Agendadas" : "Sem agendamento");
            x.put("grupoCom", par[1]);
            x.put("grupoSem", par[2]);
            x.put("com", com.json());
            x.put("sem", sem.json());
            x.put("diferenca", Ponto04.diferenca(com, sem));
            x.put("amostraPequena", com.ordens() < minimo || sem.ordens() < minimo);
            contato.add(x);
        }
        m.put("contato", contato);

        m.put("cortes", Map.of("cluster", corte(c, "o.cluster", minimo), "parceiro", corte(c, "o.parceiro", minimo)));
        m.put("listas", Map.of("p1", pontos.contar(p1, c), "p4", pontos.contar(p4, c)));
        m.put("regra1", p1.regra(c));
        m.put("regra4", p4.regra(c));
        m.put("campos", CAMPOS);
        m.put("fonte", p1.fonte());
        m.put("amostraMinima", minimo);
        m.put("faltas", repo.ponto(1).get("faltas"));
        m.putAll(pontos.rodape(c));
        return m;
    }

    /**
     * Uma linha por valor da dimensao: ordens do recorte, com visita, quantas foram sem agendamento e sem contato antes e a
     * coleta delas, e a coleta na 1a visita das agendadas com e sem contato antes. As ordens somam o total do recorte.
     */
    private List<Map<String, Object>> corte(AnalisePonto.Contexto c, String coluna, int minimo) {
        var m = Jornada.numeros(jdbc, FiltroSql.completo(c.filtros(), "o"), coluna);
        var valores = new TreeSet<String>();
        m.keySet().forEach(k -> valores.add(k.substring(0, k.lastIndexOf('|'))));
        var linhas = new ArrayList<Map<String, Object>>();
        for (String v : valores) {
            long ordens = GRUPOS.stream().mapToLong(x -> de(m, v + "|" + x).ordens()).sum();
            long vis = COM_VISITA.stream().mapToLong(x -> de(m, v + "|" + x).ordens()).sum();
            Numeros d = de(m, v + "|" + SURPRESA_SEM), com = de(m, v + "|" + AGENDADA_COM), sem = de(m, v + "|" + AGENDADA_SEM);
            Map<String, Object> x = new LinkedHashMap<>();
            x.put("valor", v);
            x.put("ordens", ordens);
            x.put("visitadas", vis);
            x.put("candidatas", d.ordens());
            x.put("parteCandidatas", Quadro.pct(d.ordens(), vis));
            x.put("coletaCandidatas", d.taxa());
            x.put("coleta1Com", com.taxa1());
            x.put("coleta1Sem", sem.taxa1());
            x.put("diferenca", Ponto04.diferenca(com, sem));
            x.put("amostraPequena", vis < minimo);
            linhas.add(x);
        }
        linhas.sort(Comparator.comparingLong((Map<String, Object> x) -> (Long) x.get("ordens")).reversed());
        return linhas;
    }
}
