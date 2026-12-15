package br.com.eng.recupera.ponto;

import br.com.eng.recupera.filtro.FiltroSql;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

import static br.com.eng.recupera.ponto.Quadro.pct;

/**
 * Ponto 15 | Checklist de esgotamento: o historico das ordens sem coleta na faixa de encerramento. A ferramenta prepara
 * evidencias; nao decide nem sugere baixa (docs/12, regra de produto 8).
 */
@Component
public class Ponto15 implements AnalisePonto {
    private final NamedParameterJdbcTemplate jdbc;
    private final PontoRepository pontos;

    public Ponto15(NamedParameterJdbcTemplate jdbc, PontoRepository pontos) { this.jdbc = jdbc; this.pontos = pontos; }

    @Override public int numero() { return 15; }

    @Override public String fonte() { return "ordem (tentativa, evento, evento_despacho, contato_aura)"; }

    public static final List<String> GRUPOS = List.of("DIVERGENCIA", "INCOMPLETO", "COMPLETO");
    public static final List<String> ITENS = List.of("CONTATO", "VISITAS", "PARCEIROS", "ERRO_DESPACHO");

    public static String rotuloGrupo(String g) {
        return switch (g) {
            case "COMPLETO" -> "Histórico completo";
            case "INCOMPLETO" -> "Histórico incompleto";
            case "DIVERGENCIA" -> "Com divergência";
            default -> g;
        };
    }

    public String rotuloItem(String i) {
        return switch (i) {
            case "CONTATO" -> "Sem contato registrado";
            case "VISITAS" -> "Menos de " + pontos.parametro("REGUA_N_VISITAS", 3) + " visitas";
            case "PARCEIROS" -> "Menos de " + pontos.parametro("REGUA_N_PARCEIROS", 2) + " parceiros";
            case "ERRO_DESPACHO" -> "Erro de despacho sem redespacho";
            default -> i;
        };
    }

    @Override
    public String regra(Contexto c) {
        return "Ordens sem coleta com " + pontos.parametro("IDADE_ENCERRAMENTO_MESES", 25) + " meses ou mais. Completo: teve contato, "
                + pontos.parametro("REGUA_N_VISITAS", 3) + " ou mais visitas, " + pontos.parametro("REGUA_N_PARCEIROS", 2)
                + " ou mais parceiros e nenhum erro de despacho sem redespacho. Divergência: status da Aura \"Cliente já devolveu\" sem coleta.";
    }

    private FiltroSql filtro(Contexto c) { return FiltroSql.completo(c.filtros(), "o").condicao("o.p15_grupo is not null"); }

    @Override
    public Cartao cartao(Contexto c, long tamanhoLista) {
        var f = filtro(c);
        var r = jdbc.queryForMap("""
            select count(*) filter (where p15_grupo = 'COMPLETO') c, count(*) filter (where p15_grupo = 'INCOMPLETO') i,
                   count(*) filter (where p15_grupo = 'DIVERGENCIA') d from ordem o where %s""".formatted(f.where()), f.params());
        String nota = Texto.inteiro(r.get("c")) + " com histórico completo, " + Texto.inteiro(r.get("i")) + " incompleto, "
                + Texto.inteiro(r.get("d")) + " com divergência.";
        return new Cartao(tamanhoLista, Texto.plural(tamanhoLista, "ordem", "ordens"), "sem coleta com " + pontos.parametro("IDADE_ENCERRAMENTO_MESES", 25)
                + " meses ou mais", nota);
    }

    @Override
    public List<Quadro> quadros(Contexto c) {
        var f = filtro(c);
        var r = jdbc.queryForList("""
            select p15_grupo g, count(*) n, avg(qtde_tot_visita) v, avg(qtde_contato_cliente) ct, avg(parceiros_distintos) p
            from ordem o where %s group by 1""".formatted(f.where()), f.params());
        long total = r.stream().mapToLong(m -> ((Number) m.get("n")).longValue()).sum();
        var g = Quadro.de("grupos", "Histórico para o encerramento")
                .nota("Ordens da faixa por situação do histórico, com o esforço médio registrado.")
                .coluna("ordens", "Ordens", "int").coluna("parte", "Da faixa", "pct").coluna("visitas", "Visitas, média", "dec")
                .coluna("contatos", "Contatos, média", "dec").coluna("parceiros", "Parceiros, média", "dec")
                .barra("parte", "Parte da faixa");
        for (String grupo : GRUPOS) {
            var m = r.stream().filter(x -> grupo.equals(x.get("g"))).findFirst().orElse(null);
            long n = m == null ? 0 : ((Number) m.get("n")).longValue();
            g.linha(grupo, rotuloGrupo(grupo), "grupo", grupo, "DIVERGENCIA".equals(grupo) && n > 0, false,
                    "ordens", n, "parte", pct(n, total), "visitas", media(m, "v"), "contatos", media(m, "ct"), "parceiros", media(m, "p"));
        }

        var it = Quadro.de("itens", "Itens em aberto")
                .nota("Uma ordem pode ter mais de um item em aberto.")
                .coluna("ordens", "Ordens", "int").coluna("parte", "Da faixa", "pct").barra("parte", "Parte da faixa");
        var ri = jdbc.queryForList("""
            select i, count(*) n from ordem o cross join lateral unnest(o.p15_itens) i where %s group by 1""".formatted(f.where()), f.params());
        for (String item : ITENS) {
            long n = ri.stream().filter(x -> item.equals(x.get("i"))).mapToLong(x -> ((Number) x.get("n")).longValue()).sum();
            it.linha(item, rotuloItem(item), "grupo", item, false, false, "ordens", n, "parte", pct(n, total));
        }
        return List.of(g.criar(), it.criar());
    }

    private static Double media(Map<String, Object> m, String k) {
        if (m == null || m.get(k) == null) return null;
        return Math.round(((Number) m.get(k)).doubleValue() * 10) / 10.0;
    }

    @Override
    public ListaSql lista(Contexto c) {
        var f = filtro(c);
        String grupo = c.param("grupo");
        if (grupo != null && GRUPOS.contains(grupo)) { f.condicao("o.p15_grupo = :p_grupo"); f.params().addValue("p_grupo", grupo); }
        else if (grupo != null && ITENS.contains(grupo)) { f.condicao(":p_item = any(o.p15_itens)"); f.params().addValue("p_item", grupo); }
        return new ListaSql("", f.where(), f.params(),
                "case o.p15_grupo when 'DIVERGENCIA' then 0 when 'INCOMPLETO' then 1 else 2 end, o.idade_meses desc",
                "o.p15_grupo, array_to_string(o.p15_itens, ',') p15_itens, o.parceiros_distintos");
    }

    @Override
    public String motivo(Map<String, Object> l, Contexto c) {
        String grupo = (String) l.get("p15_grupo");
        var itens = new ArrayList<String>();
        Object a = l.get("p15_itens");
        if (a != null && !a.toString().isBlank()) itens.addAll(List.of(a.toString().split(",")));
        int nv = pontos.parametro("REGUA_N_VISITAS", 3), np = pontos.parametro("REGUA_N_PARCEIROS", 2);
        var abertos = new ArrayList<String>();
        for (String i : itens) abertos.add(switch (i) {
            case "CONTATO" -> "sem contato registrado";
            case "VISITAS" -> Texto.n(l, "visitas") + " de " + nv + " visitas";
            case "PARCEIROS" -> Texto.n(l, "parceiros_distintos") + " de " + np + " parceiros";
            case "ERRO_DESPACHO" -> "erro de despacho sem redespacho";
            default -> i.toLowerCase();
        });
        String base = Texto.n(l, "idade_meses") + " meses sem coleta. ";
        if ("DIVERGENCIA".equals(grupo))
            return base + "Divergência: a Aura registra \"Cliente já devolveu\" e a base não tem coleta."
                    + (abertos.isEmpty() ? "" : " Em aberto: " + String.join("; ", abertos) + ".");
        if ("COMPLETO".equals(grupo))
            return base + "Histórico completo: contato, " + Texto.n(l, "visitas") + " visitas, " + Texto.n(l, "parceiros_distintos")
                    + " parceiros, sem erro de despacho pendente.";
        return base + "Em aberto: " + String.join("; ", abertos) + ".";
    }
}
