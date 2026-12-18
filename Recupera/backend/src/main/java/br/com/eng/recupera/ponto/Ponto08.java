package br.com.eng.recupera.ponto;

import br.com.eng.recupera.filtro.FiltroSql;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Component;

import java.util.*;

import static br.com.eng.recupera.ponto.Quadro.pct;
import static br.com.eng.recupera.ponto.Quadro.razao;

/**
 * Ponto 8 | Troca de parceiro mais cedo: nas ordens com duas ou mais visitas na janela regular, a visita em que o parceiro
 * mudou (EMPRESA_VISn): na 2a, na 3a, depois, ou nao mudou. Coleta e visitas por coleta de cada grupo, por cluster.
 * Visita de parceiro ESPECIALIZADO nao entra: mudar para ele e transicao (ponto 14), nao realocacao. A base traz as tres
 * primeiras visitas e a ultima: "depois" e a mudanca vista so na ultima.
 */
@Component
public class Ponto08 implements AnalisePonto {
    private final NamedParameterJdbcTemplate jdbc;
    private final PontoRepository pontos;

    public Ponto08(NamedParameterJdbcTemplate jdbc, PontoRepository pontos) { this.jdbc = jdbc; this.pontos = pontos; }

    @Override public int numero() { return 8; }

    @Override public String fonte() { return "tentativa, parceiro (de-para do tipo), ordem"; }

    public static final List<String> GRUPOS = List.of("NA_2", "NA_3", "DEPOIS", "NAO_MUDOU");

    public static String rotulo(String g) {
        return switch (g) {
            case "NA_2" -> "Mudou na 2ª visita";
            case "NA_3" -> "Mudou na 3ª visita";
            case "DEPOIS" -> "Mudou depois da 3ª";
            default -> "Não mudou";
        };
    }

    /**
     * Visitas regulares na janela de cada ordem (parceiro informado e nao especializado, data antes do fim da janela) e,
     * por ordem com duas ou mais: visitas, se coletou numa delas, a primeira visita com parceiro diferente da 1a e o
     * parceiro da 1a. Visitas: QTDE_TOT_VISITA quando a ultima visita da base esta entre elas; senao, as que tem data.
     */
    // Parametro lido uma vez (cte materializada, subconsulta escalar): dentro do filtro, param_num rodava a cada linha.
    static final String VISITAS = """
        with par as materialized (select cast(param_num('JANELA_REGULAR_MESES') as int) j),
        v as (
          select t.ordem_id, t.numero, t.parceiro_id, t.sucesso, coalesce(o.qtde_tot_visita, 0) qtde,
                 first_value(t.parceiro_id) over w p1, min(t.numero) over w n1
          from tentativa t join ordem o on o.id = t.ordem_id cross join par left join parceiro p on p.id = t.parceiro_id
          where t.fonte = 'BI' and t.parceiro_id is not null and coalesce(p.tipo, '') <> 'ESPECIALIZADO'
            and t.data < o.data_desconexao + make_interval(months => par.j + 1)
          window w as (partition by t.ordem_id order by t.numero)),
        g as (
          select v.ordem_id, case when max(v.numero) = 4 then greatest(max(v.qtde), 4) else count(*) end visitas,
                 bool_or(v.sucesso) coletou, min(v.numero) filter (where v.parceiro_id <> v.p1) muda, min(v.p1) parceiro_id
          from v where v.n1 = 1
          group by v.ordem_id having count(*) >= 2)
        select g.*, case when g.muda is null then 'NAO_MUDOU' when g.muda = 2 then 'NA_2' when g.muda = 3 then 'NA_3' else 'DEPOIS' end grupo
        from g""";

    /**
     * Coleta por visita de cada parceiro (regular) no cluster e a mediana dos parceiros do cluster com amostra minima. A
     * lista usa: o parceiro da ordem abaixo da mediana do cluster.
     */
    static final String TAXAS = """
        with t as (
          select o.cluster, t.parceiro_id, count(*) n, count(*) filter (where t.sucesso) s
          from tentativa t join ordem o on o.id = t.ordem_id left join parceiro p on p.id = t.parceiro_id
          where t.fonte = 'BI' and t.parceiro_id is not null and coalesce(p.tipo, '') <> 'ESPECIALIZADO'
          group by 1, 2),
        m as (select cluster, percentile_cont(0.5) within group (order by s::numeric / n) mediana
              from t where n >= (select param_num('AMOSTRA_MINIMA')) group by cluster)
        select t.cluster, t.parceiro_id, t.n, t.s, m.mediana from t join m on m.cluster = t.cluster
        where t.n >= (select param_num('AMOSTRA_MINIMA'))""";

    @Override
    public String regra(Contexto c) {
        return "Ordens com duas ou mais visitas na janela regular (EMPRESA_VIS1 a VIS_M3, sem parceiro especializado), pela visita em que"
                + " o parceiro mudou. Coleta: visita com sucesso no regular. Lista: sem coleta, ainda na janela regular, duas ou mais visitas"
                + " sem sucesso com o mesmo parceiro, e o parceiro abaixo da mediana de coleta por visita dos parceiros do cluster.";
    }

    /** Por grupo (e cluster, se porCluster): ordens, coletadas, visitas. */
    public List<Map<String, Object>> porGrupo(Contexto c, boolean porCluster) {
        var f = FiltroSql.completo(c.filtros(), "o");
        String chave = porCluster ? "o.cluster, " : "";
        return jdbc.queryForList("select " + chave + "x.grupo, count(*) n, count(*) filter (where x.coletou) col, sum(x.visitas) vis"
                + " from (" + VISITAS + ") x join ordem o on o.id = x.ordem_id where " + f.where()
                + " group by " + chave + "x.grupo", f.params());
    }

    static long l(Map<String, Object> m, String k) { return Ponto12.l(m, k); }

    private static Map<String, Object> de(List<Map<String, Object>> r, String g) {
        return r.stream().filter(m -> g.equals(m.get("grupo"))).findFirst().orElse(null);
    }

    @Override
    public Cartao cartao(Contexto c, long tamanhoLista) {
        var r = porGrupo(c, false);
        var a = de(r, "NA_2");
        var b = de(r, "NAO_MUDOU");
        String nota = "Coleta de " + Texto.pct(pct(l(a, "col"), l(a, "n"))) + " quando o parceiro mudou na 2ª visita, contra "
                + Texto.pct(pct(l(b, "col"), l(b, "n"))) + " quando não mudou, nas ordens com duas ou mais visitas na janela regular.";
        return new Cartao(tamanhoLista, Texto.plural(tamanhoLista, "ordem", "ordens"),
                "na janela regular, com o mesmo parceiro abaixo da mediana do cluster", nota);
    }

    @Override
    public List<Quadro> quadros(Contexto c) {
        int minimo = pontos.parametro("AMOSTRA_MINIMA", 30);
        var r = porGrupo(c, false);
        long total = r.stream().mapToLong(m -> l(m, "n")).sum();
        var nm = de(r, "NAO_MUDOU");
        Double base = pct(l(nm, "col"), l(nm, "n"));
        var q = Quadro.de("grupos", "Coleta pela visita em que o parceiro mudou")
                .nota("Ordens do recorte com duas ou mais visitas na janela regular. Em destaque, coleta 5 pontos ou mais acima de quem não mudou"
                        + " de parceiro.")
                .coluna("ordens", "Ordens", "int").coluna("parte", "Do grupo", "pct").coluna("coletadas", "Coletadas", "int")
                .coluna("taxa", "Coleta", "pct").coluna("visitas", "Visitas por coleta", "dec").barra("taxa", "Coleta");
        for (String g : GRUPOS) {
            var m = de(r, g);
            long n = l(m, "n");
            Double t = pct(l(m, "col"), n);
            boolean destaque = !"NAO_MUDOU".equals(g) && n >= minimo && t != null && base != null && t - base >= 5;
            q.linha(g, rotulo(g), null, null, destaque, n > 0 && n < minimo, "ordens", n, "parte", pct(n, total),
                    "coletadas", l(m, "col"), "taxa", t, "visitas", razao(l(m, "vis"), l(m, "col")));
        }

        var rc = porGrupo(c, true);
        var clusters = new TreeSet<String>();
        rc.forEach(m -> clusters.add((String) m.get("cluster")));
        var p = Quadro.de("clusters", "Por cluster")
                .nota("Coleta de cada grupo no cluster. A barra é a diferença entre mudar na 2ª visita e não mudar. Clique no cluster para"
                        + " filtrar.")
                .coluna("ordens", "Ordens", "int").coluna("na2", "Mudou na 2ª", "pct").coluna("depois", "Mudou na 3ª ou depois", "pct")
                .coluna("nao", "Não mudou", "pct").coluna("dif", "2ª contra não mudou", "pp").barra("dif", "2ª contra não mudou");
        var linhas = new ArrayList<Object[]>();
        for (String cl : clusters) {
            var doCluster = rc.stream().filter(m -> cl.equals(m.get("cluster"))).toList();
            long n = doCluster.stream().mapToLong(m -> l(m, "n")).sum();
            var a = de(doCluster, "NA_2");
            var b = de(doCluster, "NAO_MUDOU");
            long dn = l(de(doCluster, "NA_3"), "n") + l(de(doCluster, "DEPOIS"), "n");
            long dc = l(de(doCluster, "NA_3"), "col") + l(de(doCluster, "DEPOIS"), "col");
            Double ta = pct(l(a, "col"), l(a, "n")), tb = pct(l(b, "col"), l(b, "n"));
            Double dif = ta == null || tb == null ? null : Math.round((ta - tb) * 10) / 10.0;
            boolean pequena = l(a, "n") < minimo || l(b, "n") < minimo;
            linhas.add(new Object[]{cl, n, ta, pct(dc, dn), tb, dif, pequena});
        }
        linhas.sort(Comparator.comparingLong((Object[] x) -> (Long) x[1]).reversed());
        for (Object[] x : linhas)
            p.linha((String) x[0], (String) x[0], "cluster", (String) x[0], false, (Boolean) x[6], "ordens", x[1], "na2", x[2],
                    "depois", x[3], "nao", x[4], "dif", x[5]);
        return List.of(q.criar(), p.criar());
    }

    /**
     * Sugestao de parceiro na troca (docs/15, secao 5.11): os dois parceiros com mais coleta por visita em cada cluster, pela
     * cerca eletronica, com a amostra minima e sem especializado. A lista mostra o primeiro que nao e o parceiro atual.
     */
    static final String TROCA = """
        select cluster,
               max(nome) filter (where rk = 1) n1, max(parceiro_id) filter (where rk = 1) id1, max(taxa) filter (where rk = 1) t1,
               max(n) filter (where rk = 1) v1,
               max(nome) filter (where rk = 2) n2, max(parceiro_id) filter (where rk = 2) id2, max(taxa) filter (where rk = 2) t2,
               max(n) filter (where rk = 2) v2
        from (select x.*, row_number() over (partition by cluster order by taxa desc, n desc) rk
              from (select o.cluster, t.parceiro_id, max(p.nome_normalizado) nome, count(*) n,
                           round(100.0 * count(*) filter (where not coalesce(t.insucesso, false)) / count(*), 1) taxa
                    from ocorrencia_toolbox t join ordem o on o.id = t.ordem_id join parceiro p on p.id = t.parceiro_id
                    where coalesce(t.motivo_normalizado, '') <> 'ENTREGUE_CD' and coalesce(p.tipo, '') <> 'ESPECIALIZADO'
                      and o.cluster is not null and t.ocorrido_em < o.data_desconexao + make_interval(months => (select cast(param_num('JANELA_REGULAR_MESES') as int)) + 1)
                    group by 1, 2 having count(*) >= (select param_num('AMOSTRA_MINIMA'))) x) r
        where rk <= 2 group by cluster""";

    static final String JOIN = "join (" + VISITAS + ") g8 on g8.ordem_id = o.id join (" + TAXAS
            + ") t8 on t8.cluster = o.cluster and t8.parceiro_id = g8.parceiro_id left join parceiro p8 on p8.id = g8.parceiro_id"
            + " left join (" + TROCA + ") s8 on s8.cluster = o.cluster";

    @Override
    public List<Coluna> colunas() { return List.of(new Coluna("p8_sugerido", "Parceiro com mais coleta na região", "texto")); }

    @Override
    public ListaSql lista(Contexto c) {
        var f = FiltroSql.completo(c.filtros(), "o").condicao("not o.coletado").condicao("o.idade_meses <= cast(:p_janela as int)")
                .condicao("g8.muda is null").condicao("not g8.coletou").condicao("t8.s::numeric / t8.n < t8.mediana");
        f.params().addValue("p_janela", pontos.parametro("JANELA_REGULAR_MESES", 6));
        return new ListaSql(JOIN, f.where(), f.params(), "o.potencial desc nulls last, g8.visitas desc, o.data_desconexao desc",
                "g8.visitas p8_visitas, p8.nome_normalizado p8_parceiro, round(100.0 * t8.s / t8.n, 1) p8_taxa,"
                        + " round(cast(100 * t8.mediana as numeric), 1) p8_mediana,"
                        + " case when s8.id1 is distinct from g8.parceiro_id then s8.n1 || ': ' || replace(s8.t1::text, '.', ',') || '% em ' || s8.v1 || ' visitas'"
                        + " when s8.n2 is not null then s8.n2 || ': ' || replace(s8.t2::text, '.', ',') || '% em ' || s8.v2 || ' visitas' end p8_sugerido");
    }

    @Override
    public String motivo(Map<String, Object> l, Contexto c) {
        int v = Texto.n(l, "p8_visitas");
        return v + " visitas sem sucesso na janela regular, todas com " + l.get("p8_parceiro") + ". No cluster " + l.get("cluster")
                + ", esse parceiro coleta " + Texto.pct(l.get("p8_taxa")) + " das visitas, abaixo da mediana dos parceiros ("
                + Texto.pct(l.get("p8_mediana")) + ").";
    }
}
