package br.com.eng.recupera.ponto;

import br.com.eng.recupera.filtro.FiltroSql;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Component;

import java.util.List;
import java.util.Map;

import static br.com.eng.recupera.ponto.Quadro.pct;

/**
 * Ponto 6 | Ausencia recorrente: a coleta na tentativa seguinte depois de 0, 1, 2 e 3 ausencias seguidas, e a coleta de
 * quem trocou a visita por loja ou Correios depois de uma ausencia. Ausencia vem do de-para de resultado (motivo
 * AUSENCIA), nunca de texto fixo. A base por ordem so traz as tres primeiras visitas e a ultima.
 */
@Component
public class Ponto06 implements AnalisePonto {
    private final NamedParameterJdbcTemplate jdbc;
    private final PontoRepository pontos;

    public Ponto06(NamedParameterJdbcTemplate jdbc, PontoRepository pontos) { this.jdbc = jdbc; this.pontos = pontos; }

    @Override public int numero() { return 6; }

    @Override public String fonte() { return "tentativa, ordem (de_para_resultado_visita)"; }

    int n() { return pontos.parametro("P6_N_AUSENCIAS", 2); }

    @Override
    public String regra(Contexto c) {
        return "Ausência: resultado da visita com motivo AUSENCIA no de-para (STATUS_COLETA_VIS1 a VIS_M3). Ausências seguidas: as visitas"
                + " imediatamente anteriores, todas ausência. Troca de modalidade: CANAL_RETENCAO diferente de PAP com escolha depois da"
                + " primeira ausência. Lista: PAP, sem coleta, com " + n() + " ou mais ausências seguidas nas últimas visitas.";
    }

    private FiltroSql filtro(Contexto c) { return FiltroSql.completo(c.filtros(), "o"); }

    /** Ausencias seguidas imediatamente antes de cada tentativa. */
    static final String AUSENCIAS_ANTES = """
        (t.numero - 1) - coalesce((select max(t2.numero) from tentativa t2 where t2.ordem_id = t.ordem_id and t2.numero < t.numero
                                    and coalesce(t2.motivo, '') <> 'AUSENCIA'), 0)""";

    /** Por 0, 1, 2 e 3 ou mais ausencias seguidas antes: tentativas e quantas coletaram. */
    public List<Map<String, Object>> porAusencias(Contexto c) {
        var f = filtro(c);
        return jdbc.queryForList("""
            select least(a, 3) k, count(*) n, count(*) filter (where sucesso) c
            from (select t.sucesso, %s a from tentativa t join ordem o on o.id = t.ordem_id where %s) x
            group by 1 order by 1""".formatted(AUSENCIAS_ANTES, f.where()), f.params());
    }

    private static long l(Map<String, Object> m, String k) { return m == null || m.get(k) == null ? 0 : ((Number) m.get(k)).longValue(); }

    private static Map<String, Object> linha(List<Map<String, Object>> r, int k) {
        return r.stream().filter(m -> ((Number) m.get("k")).intValue() == k).findFirst().orElse(null);
    }

    @Override
    public Cartao cartao(Contexto c, long tamanhoLista) {
        var r = porAusencias(c);
        Double t0 = pct(l(linha(r, 0), "c"), l(linha(r, 0), "n")), tn = pct(l(linha(r, Math.min(n(), 3)), "c"), l(linha(r, Math.min(n(), 3)), "n"));
        String nota = "Coleta na visita seguinte: " + Texto.pct(t0) + " sem ausência antes, " + Texto.pct(tn) + " depois de " + n()
                + (n() >= 3 ? " ou mais" : "") + " ausências seguidas.";
        return new Cartao(tamanhoLista, Texto.plural(tamanhoLista, "ordem", "ordens"),
                "em PAP com " + n() + " ou mais ausências seguidas, ainda sem coleta", nota);
    }

    @Override
    public List<Quadro> quadros(Contexto c) {
        int minimo = pontos.parametro("AMOSTRA_MINIMA", 30);
        var r = porAusencias(c);
        var q = Quadro.de("ausencias", "Coleta na visita seguinte, por ausências seguidas antes")
                .nota("Cada visita conta uma vez, pelas ausências seguidas logo antes dela. Em destaque, a partir de " + n()
                        + " ausências (P6_N_AUSENCIAS). A base só traz as três primeiras visitas e a última.")
                .coluna("visitas", "Visitas", "int").coluna("coletas", "Coletaram", "int").coluna("taxa", "Coleta", "pct").barra("taxa", "Coleta");
        for (int k = 0; k <= 3; k++) {
            var m = linha(r, k);
            long v = l(m, "n"), col = l(m, "c");
            String rot = k == 0 ? "Sem ausência antes" : k == 3 ? "3 ou mais ausências seguidas" : k + (k == 1 ? " ausência antes" : " ausências seguidas");
            q.linha("k" + k, rot, null, null, k >= n() && v > 0, v > 0 && v < minimo, "visitas", v, "coletas", col, "taxa", pct(col, v));
        }

        var f = filtro(c);
        var tr = jdbc.queryForList("""
            select case when o.canal_retencao in ('LOJA', 'CORREIOS') and o.data_retencao_agendamento > a.primeira then o.canal_retencao
                        else 'PAP' end g, count(*) n, count(*) filter (where o.coletado) c
            from ordem o join (select t.ordem_id, min(t.data) primeira from tentativa t where t.motivo = 'AUSENCIA' group by 1) a
              on a.ordem_id = o.id
            where %s group by 1""".formatted(f.where()), f.params());
        long total = tr.stream().mapToLong(m -> l(m, "n")).sum();
        var t = Quadro.de("troca", "Depois da primeira ausência: trocou de modalidade?")
                .nota("Ordens com pelo menos uma ausência. Loja ou Correios escolhidos depois da primeira ausência contra quem seguiu na visita.")
                .coluna("ordens", "Ordens", "int").coluna("parte", "Das com ausência", "pct").coluna("coletadas", "Coletadas", "int")
                .coluna("taxa", "Coleta", "pct").barra("taxa", "Coleta");
        for (String g : List.of("LOJA", "CORREIOS", "PAP")) {
            var m = tr.stream().filter(z -> g.equals(z.get("g"))).findFirst().orElse(null);
            long nn = l(m, "n"), col = l(m, "c");
            String rot = switch (g) { case "LOJA" -> "Passou para a loja"; case "CORREIOS" -> "Passou para os Correios"; default -> "Seguiu na visita (PAP)"; };
            t.linha(g, rot, null, null, false, nn > 0 && nn < minimo, "ordens", nn, "parte", pct(nn, total), "coletadas", col, "taxa", pct(col, nn));
        }
        return List.of(q.criar(), t.criar());
    }

    /** Ultima tentativa e a ultima que nao foi ausencia: a diferenca e a sequencia de ausencias no fim. */
    static final String JOIN = """
        join lateral (select max(t.numero) ult, coalesce(max(t.numero) filter (where coalesce(t.motivo, '') <> 'AUSENCIA'), 0) ult_nao
                      from tentativa t where t.ordem_id = o.id) p6 on true""";

    @Override
    public ListaSql lista(Contexto c) {
        var f = filtro(c).condicao("not o.coletado").condicao("coalesce(o.canal_retencao, 'PAP') = 'PAP'")
                .condicao("p6.ult - p6.ult_nao >= cast(:p_n as int)");
        f.params().addValue("p_n", n());
        return new ListaSql(JOIN, f.where(), f.params(), "p6.ult - p6.ult_nao desc, o.potencial desc nulls last, o.data_desconexao desc",
                "p6.ult - p6.ult_nao p6_seguidas, (select string_agg(to_char(t.data, 'DD/MM/YYYY'), ', ' order by t.numero) from tentativa t"
                        + " where t.ordem_id = o.id and t.numero > p6.ult_nao) p6_datas");
    }

    @Override
    public String motivo(Map<String, Object> l, Contexto c) {
        int s = Texto.n(l, "p6_seguidas");
        return s + " ausências seguidas nas últimas visitas (" + (l.get("p6_datas") == null ? "sem data" : l.get("p6_datas"))
                + "). Canal PAP, sem coleta. A partir de " + n() + " ausências, a nova visita coleta menos.";
    }
}
