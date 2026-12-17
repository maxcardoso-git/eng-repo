package br.com.eng.recupera.ponto;

import br.com.eng.recupera.filtro.FiltroSql;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import static br.com.eng.recupera.ponto.Quadro.pct;

/**
 * Ponto 12 | Regua reversa: tentativas de cada ordem aberta contra o que ordens parecidas receberam na janela regular, e a
 * coleta por numero da tentativa. Nao existe regra unica de tres tentativas: a referencia e a mediana do perfil.
 *
 * Decisoes (docs/06, "Regua, curva e medida"):
 * - Perfil da regua: as quatro dimensoes fixas do perfil do ponto 10 (situacao do cliente, agendamento, domicilio e
 *   regiao). A quinta, o resultado da ultima visita, depende das proprias tentativas e tornaria a comparacao circular.
 * - Referencia: ordens do mesmo perfil, em visita (canal PAP), que ja passaram pela janela regular sem coleta nela. Conta
 *   as visitas com data dentro da janela; a base traz as tres primeiras e a ultima, e as intermediarias sem data so contam
 *   quando a ultima esta dentro da janela. A referencia vem da base inteira: a mesma ordem tem a mesma referencia com
 *   qualquer filtro. Perfil com menos de AMOSTRA_MINIMA ordens de referencia: vale a mediana geral.
 * - Loja e Correios ficam fora: o cliente escolheu nao receber visita (o ponto 5 cuida delas).
 */
@Component
public class Ponto12 implements AnalisePonto {
    private final NamedParameterJdbcTemplate jdbc;
    private final PontoRepository pontos;

    public Ponto12(NamedParameterJdbcTemplate jdbc, PontoRepository pontos) { this.jdbc = jdbc; this.pontos = pontos; }

    @Override public int numero() { return 12; }

    @Override public String fonte() { return "ordem, tentativa (perfil_codigo)"; }

    public static final String ULTIMO_MES = "ULTIMO_MES", SEM_TENTATIVA = "SEM_TENTATIVA";

    int x() { return pontos.parametro("REGUA_X_MESES", 5); }
    int janela() { return pontos.parametro("JANELA_REGULAR_MESES", 6); }

    /** Fim da janela regular de uma ordem: a idade passa de JANELA_REGULAR_MESES (faixa 0 a 6 com janela de 6). */
    // subconsulta escalar: o parametro e lido uma vez por consulta, nao a cada linha
    static final String FIM = "make_interval(months => (select cast(param_num('JANELA_REGULAR_MESES') as int)) + 1)";

    /** Chave das quatro dimensoes do perfil, barata de calcular em toda linha (o codigo sai uma vez por combinacao). */
    static String chave(String a) {
        return "coalesce(" + a + ".situacao_cliente, '') || '|' || coalesce(" + a + ".situacao_agendamento, '') || '|' || coalesce("
                + a + ".tipo_domicilio, '') || '|' || coalesce(" + a + ".regiao, '')";
    }

    /**
     * Referencia por perfil, sobre a base inteira: ordens de referencia, mediana de tentativas na janela, distribuicao (0, 1,
     * 2, 3, 4 ou mais) e a referencia que vale para a lista (a do perfil, ou a geral quando o perfil tem amostra pequena).
     * Uma linha por combinacao das quatro dimensoes existente na base (k), mesmo sem ordem de referencia.
     */
    public static final String REFERENCIA = """
        with par as materialized (select cast(param_num('JANELA_REGULAR_MESES') as int) j, param_num('AMOSTRA_MINIMA') a),
        c as (
          select x.k, regexp_replace(perfil_codigo(x.sc, x.sa, x.td, x.rg, 'NENHUM'), '-[A-Z]+$', '') pf,
                 regexp_replace(perfil_nome(x.sc, x.sa, x.td, x.rg, 'NENHUM'), ', sem visita$', '') nome
          from (select distinct on (k) %1$s k, o.situacao_cliente sc, o.situacao_agendamento sa, o.tipo_domicilio td, o.regiao rg
                from ordem o order by k) x),
        r as (
          select o.id, c.pf, coalesce(o.qtde_tot_visita, 0) v, o.data_desconexao + make_interval(months => par.j + 1) fim
          from ordem o cross join par join c on c.k = %1$s
          where coalesce(o.canal_retencao, 'PAP') = 'PAP' and o.idade_meses > par.j
            and not (o.coletado and (o.data_coleta is null or o.data_coleta < o.data_desconexao + make_interval(months => par.j + 1)))),
        vj as (
          select r.pf, case when max(t.numero) is null then 0
                            when (array_agg(t.data order by t.numero desc))[1] < r.fim then r.v
                            else count(*) filter (where t.numero <= 3 and t.data < r.fim) end vj
          from r left join tentativa t on t.ordem_id = r.id and t.fonte = 'BI'
          group by r.id, r.pf, r.v, r.fim),
        m as (
          select pf, count(*) n, percentile_disc(0.5) within group (order by vj) mediana,
                 count(*) filter (where vj = 0) d0, count(*) filter (where vj = 1) d1, count(*) filter (where vj = 2) d2,
                 count(*) filter (where vj = 3) d3, count(*) filter (where vj >= 4) d4
          from vj group by pf),
        g as (select count(*) n, percentile_disc(0.5) within group (order by vj) mediana from vj)
        select c.k, c.pf, c.nome, coalesce(m.n, 0) n, m.mediana, coalesce(m.d0, 0) d0, coalesce(m.d1, 0) d1, coalesce(m.d2, 0) d2,
               coalesce(m.d3, 0) d3, coalesce(m.d4, 0) d4, g.n n_geral, g.mediana mediana_geral,
               coalesce(m.n, 0) >= par.a do_perfil,
               case when coalesce(m.n, 0) >= par.a then m.mediana else g.mediana end referencia
        from c left join m on m.pf = c.pf cross join g cross join par""".formatted(chave("o"));

    static final String JOIN = "join (" + REFERENCIA + ") r12 on r12.k = " + chave("o");

    @Override
    public String regra(Contexto c) {
        return "Lista: abertas, em visita (canal PAP), com " + x() + " a " + janela() + " meses de idade (dentro da janela regular) e menos"
                + " tentativas (QTDE_TOT_VISITA) que a mediana do perfil. Perfil da régua: situação do cliente, agendamento, domicílio e"
                + " região. Referência: ordens do mesmo perfil que passaram pela janela regular sem coleta nela, na base inteira.";
    }

    /** Filtros da URL sobre as abertas da regua: em visita, de REGUA_X_MESES ao fim da janela regular. */
    FiltroSql naRegua(Contexto c) {
        var f = FiltroSql.completo(c.filtros(), "o").condicao("not o.coletado").condicao("coalesce(o.canal_retencao, 'PAP') = 'PAP'")
                .condicao("o.idade_meses between cast(:p_x as int) and cast(:p_janela as int)");
        f.params().addValue("p_x", x()).addValue("p_janela", janela());
        return f;
    }

    /** Referencia de cada perfil (base inteira), uma linha por perfil. */
    public List<Map<String, Object>> referencia() {
        return jdbc.queryForList("select * from (select distinct on (pf) * from (" + REFERENCIA + ") x order by pf, k) y order by n desc, pf",
                new MapSqlParameterSource());
    }

    /**
     * Abertas da regua no recorte, por perfil e tentativas feitas (0 a 4 ou mais): quantas, quantas abaixo da referencia e
     * quantas no ultimo mes da janela.
     */
    public List<Map<String, Object>> abertas(Contexto c) {
        var f = naRegua(c);
        return jdbc.queryForList("select r12.pf, least(coalesce(o.qtde_tot_visita, 0), 4) v, count(*) n,"
                + " count(*) filter (where coalesce(o.qtde_tot_visita, 0) < r12.referencia) abaixo,"
                + " count(*) filter (where o.idade_meses = cast(:p_janela as int)) ultimo"
                + " from ordem o " + JOIN + " where " + f.where() + " group by 1, 2", f.params());
    }

    /** Coleta na visita k entre as ordens do recorte que tiveram a visita k (6 = sexta ou depois). */
    public List<Map<String, Object>> curva(Contexto c) {
        var f = FiltroSql.completo(c.filtros(), "o");
        return jdbc.queryForList("""
            select least(k, 6) k, count(*) visitas, count(*) filter (where o.coletada_na = k) coletas
            from ordem o cross join lateral generate_series(1, coalesce(o.qtde_tot_visita, 0)) k
            where %s group by 1 order by 1""".formatted(f.where()), f.params());
    }

    /** Distancia para a referencia das abertas da regua no recorte: -3 (3 ou mais abaixo) a 1 (acima). */
    public List<Map<String, Object>> distancia(Contexto c) {
        var f = naRegua(c);
        return jdbc.queryForList("select greatest(-3, least(1, coalesce(o.qtde_tot_visita, 0) - r12.referencia)) d, count(*) n,"
                + " count(*) filter (where o.idade_meses = cast(:p_janela as int)) ultimo from ordem o " + JOIN + " where "
                + f.where() + " group by 1 order by 1", f.params());
    }

    static long l(Map<String, Object> m, String k) { return m == null || m.get(k) == null ? 0 : ((Number) m.get(k)).longValue(); }

    static Map<String, Object> de(List<Map<String, Object>> r, String chave, long valor) {
        return r.stream().filter(m -> ((Number) m.get(chave)).longValue() == valor).findFirst().orElse(null);
    }

    @Override
    public Cartao cartao(Contexto c, long tamanhoLista) {
        var cv = curva(c);
        var v2 = de(cv, "k", 2);
        var v3 = de(cv, "k", 3);
        String nota = "A visita seguinte ainda coleta: " + Texto.pct(pct(l(v2, "coletas"), l(v2, "visitas"))) + " na 2ª visita e "
                + Texto.pct(pct(l(v3, "coletas"), l(v3, "visitas"))) + " na 3ª, entre as ordens que a tiveram.";
        return new Cartao(tamanhoLista, Texto.plural(tamanhoLista, "ordem", "ordens"),
                "com " + x() + " a " + janela() + " meses e menos tentativas que ordens parecidas", nota);
    }

    @Override
    public List<Quadro> quadros(Contexto c) {
        int minimo = pontos.parametro("AMOSTRA_MINIMA", 30);
        var lista = new ArrayList<Quadro>();

        var cv = curva(c);
        var q = Quadro.de("curva", "Coleta por número da tentativa")
                .nota("Cada visita conta uma vez: das ordens do recorte que tiveram a visita, quantas coletaram nela.")
                .coluna("visitas", "Visitas", "int").coluna("coletas", "Coletaram", "int").coluna("taxa", "Coleta", "pct").barra("taxa", "Coleta");
        for (int k = 1; k <= 6; k++) {
            var m = de(cv, "k", k);
            long v = l(m, "visitas"), col = l(m, "coletas");
            q.linha("k" + k, Texto.ordinal(k), null, null, false, v > 0 && v < minimo, "visitas", v, "coletas", col, "taxa", pct(col, v));
        }
        lista.add(q.criar());

        var ref = referencia();
        var ab = abertas(c);
        Map<String, long[]> porPerfil = new LinkedHashMap<>();
        for (var m : ab) {
            var a = porPerfil.computeIfAbsent((String) m.get("pf"), k -> new long[2]);
            a[0] += l(m, "n");
            a[1] += l(m, "abaixo");
        }
        var p = Quadro.de("perfis", "Tentativas na janela regular, por perfil")
                .nota("Referência na base inteira: ordens do perfil que passaram pela janela regular sem coleta nela. Abertas na régua e"
                        + " abaixo da referência seguem os filtros. Perfil com menos de " + minimo + " ordens de referência usa a mediana geral."
                        + " Destaque: 5 ou mais abertas na régua, metade ou mais abaixo da referência.")
                .coluna("referencia", "Ordens de referência", "int").coluna("mediana", "Mediana do perfil", "int")
                .coluna("ate1", "Com 0 ou 1", "pct").coluna("tres", "Com 3 ou mais", "pct")
                .coluna("abertas", "Abertas na régua", "int").coluna("abaixo", "Abaixo da referência", "int").barra("abaixo", "Abaixo da referência");
        for (var m : ref) {
            String pf = (String) m.get("pf");
            long n = l(m, "n");
            long[] a = porPerfil.getOrDefault(pf, new long[2]);
            if (n == 0 && a[0] == 0) continue;
            p.linha(pf, (String) m.get("nome"), null, null, a[1] > 0 && a[1] * 2 >= a[0] && a[0] >= 5, n < minimo,
                    "referencia", n, "mediana", m.get("mediana"), "ate1", pct(l(m, "d0") + l(m, "d1"), n),
                    "tres", pct(l(m, "d3") + l(m, "d4"), n), "abertas", a[0], "abaixo", a[1]);
        }
        lista.add(p.criar());

        var d = distancia(c);
        long total = d.stream().mapToLong(m -> l(m, "n")).sum();
        var dq = Quadro.de("distancia", "Abertas na régua: tentativas feitas contra a referência do perfil")
                .nota("Ordens abertas, em visita, com " + x() + " a " + janela() + " meses. Abaixo da referência: estão na lista.")
                .coluna("ordens", "Ordens", "int").coluna("parte", "Das abertas na régua", "pct").coluna("ultimo", "No último mês da janela", "int")
                .barra("ordens", "Ordens");
        for (int k = -3; k <= 1; k++) {
            var m = de(d, "d", k);
            long n = l(m, "n");
            String rot = switch (k) {
                case -3 -> "3 ou mais tentativas abaixo";
                case -2 -> "2 tentativas abaixo";
                case -1 -> "1 tentativa abaixo";
                case 0 -> "Na referência";
                default -> "Acima da referência";
            };
            dq.linha("d" + k, rot, null, null, k < 0 && n > 0, false, "ordens", n, "parte", pct(n, total), "ultimo", l(m, "ultimo"));
        }
        lista.add(dq.criar());
        return lista;
    }

    @Override
    public ListaSql lista(Contexto c) {
        var f = naRegua(c).condicao("coalesce(o.qtde_tot_visita, 0) < r12.referencia");
        String g = c.param("grupo");
        if (ULTIMO_MES.equals(g)) f.condicao("o.idade_meses = cast(:p_janela as int)");
        else if (SEM_TENTATIVA.equals(g)) f.condicao("coalesce(o.qtde_tot_visita, 0) = 0");
        return new ListaSql(JOIN, f.where(), f.params(),
                "o.idade_meses desc, r12.referencia - coalesce(o.qtde_tot_visita, 0) desc, o.potencial desc nulls last",
                "r12.referencia p12_ref, r12.mediana p12_mediana, r12.nome p12_perfil, r12.n p12_base, r12.do_perfil p12_do_perfil,"
                        + " r12.n_geral p12_base_geral");
    }

    @Override
    public String motivo(Map<String, Object> l, Contexto c) {
        int v = Texto.n(l, "visitas"), ref = Texto.n(l, "p12_ref"), idade = Texto.n(l, "idade_meses");
        String feitas = v == 0 ? "Nenhuma tentativa" : v + (v == 1 ? " tentativa" : " tentativas");
        String referencia = Boolean.TRUE.equals(l.get("p12_do_perfil"))
                ? "ordens parecidas (" + l.get("p12_perfil") + ") receberam " + ref + " na janela regular (mediana de "
                + Texto.inteiro(l.get("p12_base")) + " ordens)"
                : "o perfil (" + l.get("p12_perfil") + ") tem poucas ordens de referência; vale a mediana geral, " + ref
                + " (" + Texto.inteiro(l.get("p12_base_geral")) + " ordens)";
        int resta = janela() - idade;
        String prazo = resta <= 0 ? "Último mês da janela regular." : resta == 1 ? "Resta 1 mês de janela regular." : "Restam " + resta + " meses de janela regular.";
        return feitas + " em " + idade + (idade == 1 ? " mês" : " meses") + "; " + referencia + ". " + prazo;
    }
}
