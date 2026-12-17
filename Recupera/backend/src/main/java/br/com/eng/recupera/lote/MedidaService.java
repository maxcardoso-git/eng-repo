package br.com.eng.recupera.lote;

import br.com.eng.recupera.base.BaseService;
import br.com.eng.recupera.base.RecusaCarga;
import br.com.eng.recupera.ponto.PontoRepository;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.sql.Timestamp;
import java.util.*;

/**
 * T15 | Medida (docs/12). Uma linha por lote com piloto. Depois de uma nova carga da base por ordem, compara os dois
 * grupos: coletadas, visitas e contatos desde o lote (a situacao no lote ficou gravada em acao_lote_ordem). Sem carga
 * posterior: aguardando. Com a base ficticia, "Simular a proxima carga" aplica um desfecho ficticio, deterministico pela
 * semente do lote, com o rotulo "Desfecho simulado". A simulacao nao existe com base real (a API recusa).
 *
 * Comparacao por intencao de tratar: todo o grupo de acao, inclusive as ordens que o sistema simulado recusou, contra todo
 * o controle. A taxa conta so as ordens sem coleta no momento do lote.
 */
@Service
public class MedidaService {
    public static final String ROTULO_SIMULADO = "Desfecho simulado";

    private final NamedParameterJdbcTemplate jdbc;
    private final BaseService base;
    private final PontoRepository repo;

    public MedidaService(NamedParameterJdbcTemplate jdbc, BaseService base, PontoRepository repo) {
        this.jdbc = jdbc; this.base = base; this.repo = repo;
    }

    private static final String LOTES = """
        select l.id, l.ponto_numero ponto, p.nome ponto_nome, p.medida, p.destino_rotulo, l.criada_em, l.usuario, l.qtd_ordens,
               l.data_corte, l.desfecho_simulado_em, i.id integracao, i.protocolo,
               count(*) filter (where lo.grupo = 'ACAO') acao, count(*) filter (where lo.grupo = 'CONTROLE') controle,
               (select min(c.concluida_em) from carga c where c.tipo = 'BI' and c.concluida_em > l.criada_em) carga_em
        from acao_lote l join ponto p on p.numero = l.ponto_numero
          join acao_lote_ordem lo on lo.acao_lote_id = l.id left join integracao_simulada i on i.acao_lote_id = l.id
        where l.piloto %s
        group by l.id, p.nome, p.medida, p.destino_rotulo, i.id, i.protocolo
        order by l.criada_em desc, l.id desc""";

    public Map<String, Object> medida() {
        String tipo = base.tipoBase();
        int minimo = repo.parametro("AMOSTRA_MINIMA", 30);
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("tipoBase", tipo);
        m.put("simulavel", BaseService.FICTICIA.equals(tipo));
        m.put("amostraMinima", minimo);
        var ultima = jdbc.queryForList("select max(concluida_em) from carga where tipo = 'BI' and concluida_em is not null",
                new MapSqlParameterSource(), Timestamp.class);
        m.put("ultimaCargaEm", ultima.isEmpty() || ultima.get(0) == null ? null : ultima.get(0).toInstant());
        m.put("dataCorte", base.dataCorte());
        var lotes = new ArrayList<Map<String, Object>>();
        for (var l : jdbc.queryForList(LOTES.formatted(""), new MapSqlParameterSource())) lotes.add(linha(l, minimo));
        m.put("lotes", lotes);
        Long sem = jdbc.queryForObject("select count(*) from acao_lote where not piloto", new MapSqlParameterSource(), Long.class);
        m.put("semPiloto", sem == null ? 0 : sem);
        m.put("rotuloSimulado", ROTULO_SIMULADO);
        m.put("regra", "Grupos sorteados no registro do lote, com semente gravada. Desde o lote: coletadas entre as ordens sem coleta no"
                + " lote, e visitas (QTDE_TOT_VISITA) e contatos (QTDE_CONTATO_CLIENTE) a mais, por ordem. Todo o grupo de ação entra,"
                + " inclusive as ordens recusadas pelo sistema simulado.");
        m.put("campos", List.of("COLETADO", "QTDE_TOT_VISITA", "QTDE_CONTATO_CLIENTE"));
        m.put("fonte", "acao_lote, acao_lote_ordem, ordem, carga");
        return m;
    }

    private Map<String, Object> linha(Map<String, Object> l, int minimo) {
        long id = ((Number) l.get("id")).longValue();
        Map<String, Object> x = new LinkedHashMap<>();
        x.put("lote", id);
        x.put("ponto", l.get("ponto"));
        x.put("pontoNome", l.get("ponto_nome"));
        x.put("medidaPonto", l.get("medida"));
        x.put("destino", l.get("destino_rotulo"));
        x.put("criadaEm", instante(l.get("criada_em")));
        x.put("usuario", l.get("usuario"));
        x.put("ordens", l.get("qtd_ordens"));
        x.put("dataCorte", l.get("data_corte"));
        x.put("integracao", l.get("integracao"));
        x.put("protocolo", l.get("protocolo"));
        x.put("acao", l.get("acao"));
        x.put("controle", l.get("controle"));
        Object carga = l.get("carga_em");
        Object simulado = l.get("desfecho_simulado_em");
        String situacao = carga != null ? "CARGA" : simulado != null ? "SIMULADO" : "AGUARDANDO";
        x.put("situacao", situacao);
        x.put("cargaEm", instante(carga));
        x.put("simuladoEm", instante(simulado));
        if (!"AGUARDANDO".equals(situacao)) x.put("comparacao", comparar(id, "SIMULADO".equals(situacao), minimo));
        return x;
    }

    private static Object instante(Object v) { return v instanceof Timestamp t ? t.toInstant() : v; }

    /** Desfecho dos dois grupos desde o lote: pela carga seguinte, ou pelo desfecho simulado. */
    private Map<String, Object> comparar(long lote, boolean simulado, int minimo) {
        String col = simulado ? "coalesce((lo.desfecho_simulado->>'coletado')::boolean, false)" : "o.coletado";
        String vis = simulado ? "coalesce((lo.desfecho_simulado->>'visitas')::int, 0)"
                : "greatest(coalesce(o.qtde_tot_visita, 0) - coalesce(lo.visitas_no_lote, 0), 0)";
        String con = simulado ? "coalesce((lo.desfecho_simulado->>'contatos')::int, 0)"
                : "greatest(coalesce(o.qtde_contato_cliente, 0) - coalesce(lo.contatos_no_lote, 0), 0)";
        var r = jdbc.queryForList("""
            select lo.grupo, count(*) ordens, count(*) filter (where not coalesce(lo.coletado_no_lote, false)) abertas,
                   count(*) filter (where not coalesce(lo.coletado_no_lote, false) and %s) coletadas,
                   coalesce(sum(%s), 0) visitas, coalesce(sum(%s), 0) contatos
            from acao_lote_ordem lo left join ordem o on o.ordem_id_bi = lo.ordem
            where lo.acao_lote_id = :lote and lo.grupo is not null group by 1""".formatted(col, vis, con),
                new MapSqlParameterSource("lote", lote));
        Map<String, Object> m = new LinkedHashMap<>();
        Double ta = null, tc = null;
        boolean pequena = false;
        for (String g : List.of("ACAO", "CONTROLE")) {
            var row = r.stream().filter(z -> g.equals(z.get("grupo"))).findFirst().orElse(Map.of());
            long ordens = n(row, "ordens"), abertas = n(row, "abertas"), coletadas = n(row, "coletadas");
            Map<String, Object> y = new LinkedHashMap<>();
            y.put("ordens", ordens);
            y.put("abertas", abertas);
            y.put("coletadas", coletadas);
            Double taxa = abertas == 0 ? null : Math.round(coletadas * 1000.0 / abertas) / 10.0;
            y.put("taxa", taxa);
            y.put("visitas", n(row, "visitas"));
            y.put("contatos", n(row, "contatos"));
            y.put("visitasPorOrdem", porOrdem(n(row, "visitas"), ordens));
            y.put("contatosPorOrdem", porOrdem(n(row, "contatos"), ordens));
            m.put(g.equals("ACAO") ? "acao" : "controle", y);
            if (g.equals("ACAO")) ta = taxa; else tc = taxa;
            if (abertas < minimo) pequena = true;
        }
        m.put("diferenca", ta == null || tc == null ? null : Math.round((ta - tc) * 10) / 10.0);
        m.put("amostraPequena", pequena);
        m.put("simulado", simulado);
        return m;
    }

    private static long n(Map<String, Object> m, String k) { Object v = m.get(k); return v == null ? 0 : ((Number) v).longValue(); }

    private static Double porOrdem(long total, long ordens) {
        return ordens == 0 ? null : BigDecimal.valueOf(total).divide(BigDecimal.valueOf(ordens), 2, RoundingMode.HALF_UP).doubleValue();
    }

    private Map<String, Object> lote(long id) {
        var l = jdbc.queryForList(LOTES.formatted("and l.id = :id"), new MapSqlParameterSource("id", id));
        if (l.isEmpty()) {
            Long existe = jdbc.queryForObject("select count(*) from acao_lote where id = :id", new MapSqlParameterSource("id", id), Long.class);
            if (existe != null && existe > 0)
                throw new RecusaCarga(HttpStatus.CONFLICT, "O lote " + id + " não tem piloto: sem grupo de controle, não há o que comparar.");
            throw new RecusaCarga(HttpStatus.NOT_FOUND, "O lote " + id + " não existe.");
        }
        return l.get(0);
    }

    private void exigirFicticia() {
        if (!BaseService.FICTICIA.equals(base.tipoBase()))
            throw new RecusaCarga(HttpStatus.CONFLICT, "A simulação só existe com a base fictícia. Com a base real, a medida espera a próxima carga.");
    }

    /**
     * Desfecho ficticio para cada ordem do lote, so para mostrar a tela funcionando. Deterministico: a mesma semente da o
     * mesmo desfecho. O grupo de acao, quando aceito pelo sistema simulado, coleta mais e recebe mais visitas e contatos.
     */
    @Transactional
    public Map<String, Object> simular(long id) {
        exigirFicticia();
        var l = lote(id);
        if (l.get("carga_em") != null)
            throw new RecusaCarga(HttpStatus.CONFLICT, "O lote " + id + " já tem carga posterior: a medida usa o desfecho dela.");
        Long semente = jdbc.queryForObject("select coalesce(semente, id) from acao_lote where id = :id", new MapSqlParameterSource("id", id), Long.class);
        var ordens = jdbc.queryForList("""
            select lo.ordem, lo.grupo, coalesce(lo.aceita, false) aceita, coalesce(lo.coletado_no_lote, false) coletado,
                   o.potencial, coalesce(o.canal_retencao, 'PAP') canal
            from acao_lote_ordem lo join ordem o on o.ordem_id_bi = lo.ordem where lo.acao_lote_id = :id and lo.grupo is not null""",
                new MapSqlParameterSource("id", id));
        var linhas = new ArrayList<MapSqlParameterSource>(ordens.size());
        for (var o : ordens) {
            String ordem = (String) o.get("ordem");
            var r = new Random((semente == null ? id : semente) * 31 + ordem.hashCode());
            boolean tratada = "ACAO".equals(o.get("grupo")) && Boolean.TRUE.equals(o.get("aceita"));
            boolean coletou;
            int visitas = 0, contatos = 0;
            if (Boolean.TRUE.equals(o.get("coletado"))) coletou = true;
            else {
                double pot = o.get("potencial") == null ? 20 : ((Number) o.get("potencial")).doubleValue();
                double p = Math.max(0.03, Math.min(0.55, pot / 100 * 0.55));
                if (tratada) p = Math.min(0.85, p * 1.45 + 0.03);
                coletou = r.nextDouble() < p;
                double pv = tratada ? 0.75 : 0.40;
                if (r.nextDouble() < pv) visitas++;
                if (r.nextDouble() < pv * 0.25) visitas++;
                if (coletou && visitas == 0 && "PAP".equals(o.get("canal"))) visitas = 1;
                double pc = tratada ? 0.65 : 0.30;
                if (r.nextDouble() < pc) contatos++;
                if (r.nextDouble() < pc * 0.3) contatos++;
            }
            linhas.add(new MapSqlParameterSource().addValue("lote", id).addValue("ordem", ordem)
                    .addValue("desfecho", "{\"coletado\":" + coletou + ",\"visitas\":" + visitas + ",\"contatos\":" + contatos + "}"));
        }
        jdbc.batchUpdate("update acao_lote_ordem set desfecho_simulado = cast(:desfecho as jsonb) where acao_lote_id = :lote and ordem = :ordem",
                linhas.toArray(MapSqlParameterSource[]::new));
        jdbc.update("update acao_lote set desfecho_simulado_em = now() where id = :id", new MapSqlParameterSource("id", id));
        return linha(lote(id), repo.parametro("AMOSTRA_MINIMA", 30));
    }

    /** Tira o desfecho simulado: o lote volta a aguardar a proxima carga. */
    @Transactional
    public Map<String, Object> desfazer(long id) {
        exigirFicticia();
        lote(id);
        jdbc.update("update acao_lote_ordem set desfecho_simulado = null where acao_lote_id = :id", new MapSqlParameterSource("id", id));
        jdbc.update("update acao_lote set desfecho_simulado_em = null where id = :id", new MapSqlParameterSource("id", id));
        return linha(lote(id), repo.parametro("AMOSTRA_MINIMA", 30));
    }
}
