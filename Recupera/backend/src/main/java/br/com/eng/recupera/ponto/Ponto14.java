package br.com.eng.recupera.ponto;

import br.com.eng.recupera.filtro.FiltroSql;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

import static br.com.eng.recupera.ponto.Quadro.pct;

/**
 * Ponto 14 | Backlog caro sem esgotar o regular: a coleta por numero da tentativa no regular e a coleta depois da
 * transicao ao parceiro especializado, pelo numero de tentativas que a ordem teve no regular antes.
 *
 * O tipo do parceiro nao esta na base: vem do de-para (T17). Sem parceiro ESPECIALIZADO classificado (ficticio ou
 * informado pela Vivo), a analise da transicao mostra o bloco de ausencia; a lista nao depende do tipo.
 * Transicao: a primeira visita de parceiro ESPECIALIZADO. A base traz as tres primeiras visitas e a ultima, entao as
 * tentativas no regular antes dela vao de 0 a "3 ou mais", que e exato com o que existe.
 */
@Component
public class Ponto14 implements AnalisePonto {
    private final NamedParameterJdbcTemplate jdbc;
    private final PontoRepository pontos;

    public Ponto14(NamedParameterJdbcTemplate jdbc, PontoRepository pontos) { this.jdbc = jdbc; this.pontos = pontos; }

    @Override public int numero() { return 14; }

    @Override public String fonte() { return "tentativa, parceiro (de-para do tipo), ordem"; }

    int n() { return pontos.parametro("REGUA_N_VISITAS", 3); }
    int janela() { return pontos.parametro("JANELA_REGULAR_MESES", 6); }

    /** Parceiros especializados com tipo classificado (nao preliminar): nome e origem da classificacao. */
    public List<Map<String, Object>> especializados() {
        return jdbc.queryForList("select nome_normalizado nome, tipo_origem origem from parceiro where tipo = 'ESPECIALIZADO'"
                + " and tipo_origem <> 'PRELIMINAR' order by nome_normalizado", new MapSqlParameterSource());
    }

    public boolean comDePara() { return !especializados().isEmpty(); }

    /** "ficticia" se algum especializado veio da base ficticia; "vivo" se todos foram informados pela Vivo; null sem de-para. */
    public String origemTipo() {
        var e = especializados();
        if (e.isEmpty()) return null;
        return e.stream().anyMatch(m -> "FICTICIO".equals(m.get("origem"))) ? "FICTICIA" : "VIVO";
    }

    @Override
    public AnalisePonto.Aguardando aguardando(Contexto c) {
        if (comDePara()) return null;
        return new AnalisePonto.Aguardando("O tipo do parceiro", "não está na base recebida",
                "A análise da transição precisa saber quais parceiros são especializados. O tipo entra pelo de-para de parceiros,"
                        + " em Parâmetros, até a Vivo informar.");
    }

    @Override
    public String regra(Contexto c) {
        String tipo = switch (String.valueOf(origemTipo())) {
            case "FICTICIA" -> " Tipo do parceiro: classificação fictícia do de-para (RL e TOTAL EXPRESS como especializados).";
            case "VIVO" -> " Tipo do parceiro: de-para informado pela Vivo.";
            default -> " Tipo do parceiro: ainda não classificado.";
        };
        return "Transição: primeira visita (EMPRESA_VIS1 a VIS_M3) de parceiro do tipo ESPECIALIZADO. Tentativas no regular: as visitas"
                + " antes dela. Coleta depois: COLETADO com DATA_COLETA na transição ou depois. Lista: abertas, em visita, no último mês da"
                + " janela regular (" + janela() + " meses de idade), com menos de " + n() + " tentativas (QTDE_TOT_VISITA)." + tipo;
    }

    /** Ordens do recorte com visita de especializado, pelas tentativas no regular antes (0 a 3, 3 = 3 ou mais). */
    public List<Map<String, Object>> transicao(Contexto c) {
        var f = FiltroSql.completo(c.filtros(), "o");
        return jdbc.queryForList("""
            with tr as (
              select o.id, o.coletado, o.data_coleta,
                     min(t.numero) filter (where p.tipo = 'ESPECIALIZADO') t_num,
                     min(t.data) filter (where p.tipo = 'ESPECIALIZADO') t_data
              from ordem o join tentativa t on t.ordem_id = o.id and t.fonte = 'BI' left join parceiro p on p.id = t.parceiro_id
              where %s group by o.id, o.coletado, o.data_coleta)
            select least(t_num - 1, 3) antes, count(*) ordens,
                   count(*) filter (where coletado and coalesce(data_coleta, t_data) >= t_data) coletadas
            from tr where t_num is not null group by 1 order by 1""".formatted(f.where()), f.params());
    }

    /** O mesmo, por parceiro especializado da transicao. */
    public List<Map<String, Object>> porParceiro(Contexto c) {
        var f = FiltroSql.completo(c.filtros(), "o");
        f.params().addValue("p_n", n());
        return jdbc.queryForList("""
            with tr as (
              select o.id, o.coletado, o.data_coleta,
                     min(t.numero) filter (where p.tipo = 'ESPECIALIZADO') t_num,
                     min(t.data) filter (where p.tipo = 'ESPECIALIZADO') t_data,
                     (array_agg(p.nome_normalizado order by t.numero) filter (where p.tipo = 'ESPECIALIZADO'))[1] parceiro
              from ordem o join tentativa t on t.ordem_id = o.id and t.fonte = 'BI' left join parceiro p on p.id = t.parceiro_id
              where %s group by o.id, o.coletado, o.data_coleta)
            select parceiro, count(*) ordens, count(*) filter (where t_num - 1 < cast(:p_n as int)) poucas,
                   count(*) filter (where coletado and coalesce(data_coleta, t_data) >= t_data) coletadas
            from tr where t_num is not null group by 1 order by 2 desc, 1""".formatted(f.where()), f.params());
    }

    /**
     * Coleta por visita no regular, da 1a a 3a: visitas de parceiro nao especializado. Da 4a em diante a base so traz a
     * ultima visita e nao diz o parceiro das intermediarias, entao a conta pararia nas ordens que nunca foram ao
     * especializado, que e um grupo escolhido pelo desfecho. Fica de fora.
     */
    public List<Map<String, Object>> regular(Contexto c) {
        var f = FiltroSql.completo(c.filtros(), "o");
        return jdbc.queryForList("""
            select t.numero k, count(*) visitas, count(*) filter (where t.sucesso) coletas
            from tentativa t join ordem o on o.id = t.ordem_id left join parceiro p on p.id = t.parceiro_id
            where %s and t.fonte = 'BI' and t.numero <= 3 and coalesce(p.tipo, '') <> 'ESPECIALIZADO'
            group by 1 order by 1""".formatted(f.where()), f.params());
    }

    static long l(Map<String, Object> m, String k) { return Ponto12.l(m, k); }

    public static String rotuloAntes(int k) {
        return switch (k) {
            case 0 -> "Nenhuma tentativa no regular";
            case 1 -> "1 tentativa no regular";
            case 3 -> "3 ou mais no regular";
            default -> k + " tentativas no regular";
        };
    }

    @Override
    public Cartao cartao(Contexto c, long tamanhoLista) {
        String nota;
        if (!comDePara()) nota = "O tipo do parceiro ainda não foi classificado: a análise da transição aguarda o de-para.";
        else {
            var tr = transicao(c);
            long total = tr.stream().mapToLong(m -> l(m, "ordens")).sum();
            long poucas = 0, colPoucas = 0, esg = 0, colEsg = 0;
            for (var m : tr) {
                if (((Number) m.get("antes")).intValue() < n()) { poucas += l(m, "ordens"); colPoucas += l(m, "coletadas"); }
                else { esg += l(m, "ordens"); colEsg += l(m, "coletadas"); }
            }
            nota = total == 0 ? "Nenhuma ordem do recorte passou ao especializado."
                    : Texto.inteiro(poucas) + " de " + Texto.inteiro(total) + " ordens chegaram ao especializado com menos de " + n()
                    + " tentativas no regular; lá coletaram " + Texto.pct(pct(colPoucas, poucas)) + ", contra "
                    + Texto.pct(pct(colEsg, esg)) + " das que tiveram " + n() + " ou mais.";
        }
        return new Cartao(tamanhoLista, Texto.plural(tamanhoLista, "ordem", "ordens"),
                "no último mês da janela regular com menos de " + n() + " tentativas", nota);
    }

    @Override
    public List<Quadro> quadros(Contexto c) {
        if (!comDePara()) return List.of();
        int minimo = pontos.parametro("AMOSTRA_MINIMA", 30);
        var lista = new ArrayList<Quadro>();

        var tr = transicao(c);
        long total = tr.stream().mapToLong(m -> l(m, "ordens")).sum();
        var q = Quadro.de("transicao", "Coleta depois da transição, por tentativas no regular antes")
                .nota("Ordens do recorte com visita de parceiro especializado. Em destaque, as que chegaram com menos de " + n()
                        + " tentativas (REGUA_N_VISITAS). Inclui ordens ainda na fase especializada.")
                .coluna("ordens", "Ordens", "int").coluna("parte", "Das que passaram", "pct").coluna("coletadas", "Coletadas depois", "int")
                .coluna("taxa", "Coleta depois da transição", "pct").barra("taxa", "Coleta depois da transição");
        for (int k = 0; k <= 3; k++) {
            var m = Ponto12.de(tr, "antes", k);
            long o = l(m, "ordens"), col = l(m, "coletadas");
            q.linha("a" + k, rotuloAntes(k), null, null, k < n() && o > 0, o > 0 && o < minimo,
                    "ordens", o, "parte", pct(o, total), "coletadas", col, "taxa", pct(col, o));
        }
        lista.add(q.criar());

        var rg = regular(c);
        var r = Quadro.de("regular", "Coleta por número da tentativa no regular")
                .nota("Visitas de parceiro não especializado. Da 4ª em diante a base não diz o parceiro de cada visita: a conta para na 3ª.")
                .coluna("visitas", "Visitas", "int").coluna("coletas", "Coletaram", "int").coluna("taxa", "Coleta", "pct").barra("taxa", "Coleta");
        for (int k = 1; k <= 3; k++) {
            var m = Ponto12.de(rg, "k", k);
            long v = l(m, "visitas"), col = l(m, "coletas");
            r.linha("k" + k, k + "ª visita", null, null, false, v > 0 && v < minimo,
                    "visitas", v, "coletas", col, "taxa", pct(col, v));
        }
        lista.add(r.criar());

        var pp = porParceiro(c);
        var p = Quadro.de("parceiros", "Por parceiro especializado")
                .nota("O parceiro da primeira visita especializada. A coluna do meio mostra quantas chegaram sem esgotar o regular.")
                .coluna("ordens", "Ordens recebidas", "int").coluna("poucas", "Com menos de " + n() + " no regular", "pct")
                .coluna("taxa", "Coleta depois", "pct").barra("taxa", "Coleta depois");
        for (var m : pp) {
            long o = l(m, "ordens");
            String nome = (String) m.get("parceiro");
            p.linha(nome, nome, null, null, false, o < minimo, "ordens", o, "poucas", pct(l(m, "poucas"), o),
                    "taxa", pct(l(m, "coletadas"), o));
        }
        lista.add(p.criar());
        return lista;
    }

    @Override
    public ListaSql lista(Contexto c) {
        var f = FiltroSql.completo(c.filtros(), "o").condicao("not o.coletado").condicao("coalesce(o.canal_retencao, 'PAP') = 'PAP'")
                .condicao("o.idade_meses = cast(:p_janela as int)").condicao("coalesce(o.qtde_tot_visita, 0) < cast(:p_n as int)");
        f.params().addValue("p_janela", janela()).addValue("p_n", n()).addValue("p_corte", c.corte());
        // docs/15, secao 5.6: nesta lista o potencial observado e a ordenacao padrao
        return new ListaSql("", f.where(), f.params(), "o.potencial desc nulls last, coalesce(o.qtde_tot_visita, 0), o.data_desconexao",
                "cast(o.data_desconexao + " + Ponto12.FIM + " as date) - cast(:p_corte as date) p14_dias");
    }

    @Override
    public String motivo(Map<String, Object> l, Contexto c) {
        int v = Texto.n(l, "visitas"), dias = Texto.n(l, "p14_dias");
        String feitas = v == 0 ? "Nenhuma tentativa" : v + (v == 1 ? " tentativa" : " tentativas");
        String prazo = "a janela regular termina em " + dias + (dias == 1 ? " dia" : " dias");
        return feitas + " no regular e " + prazo + ". A referência é de " + n() + " tentativas (REGUA_N_VISITAS) antes da transição"
                + " ao especializado.";
    }
}
