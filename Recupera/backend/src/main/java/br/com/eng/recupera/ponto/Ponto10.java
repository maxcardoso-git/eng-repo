package br.com.eng.recupera.ponto;

import br.com.eng.recupera.filtro.FiltroSql;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Component;

import java.util.List;
import java.util.Map;

import static br.com.eng.recupera.ponto.Quadro.pct;
import static br.com.eng.recupera.ponto.Quadro.razao;

/** Ponto 10 | Esforco proporcional: perfis, potencial do perfil e da ordem (docs/12, secao 5). */
@Component
public class Ponto10 implements AnalisePonto {
    private final NamedParameterJdbcTemplate jdbc;
    private final PontoRepository pontos;

    public Ponto10(NamedParameterJdbcTemplate jdbc, PontoRepository pontos) { this.jdbc = jdbc; this.pontos = pontos; }

    @Override public int numero() { return 10; }

    @Override public String fonte() { return "agg_ordem, agg_perfil_estado, ordem_estado, perfil (ordem, tentativa, de_para_cluster)"; }

    @Override
    public String regra(Contexto c) {
        return "Perfil: situação do cliente, agendamento, tipo de domicílio, capital ou interior e resultado da última visita. "
                + "Potencial do perfil: coletadas entre as ordens encerradas que passaram por ele. Potencial da ordem: coleta "
                + "na próxima visita em ordens do mesmo perfil. Encerrada: coletada ou com mais de "
                + pontos.parametro("JANELA_REGULAR_MESES", 6) + " meses. O filtro de faixa de idade escolhe as ordens; o potencial "
                + "usa o histórico do perfil em todas as idades.";
    }

    /** Perfis do recorte: ordens pelo perfil atual, potencial pelas encerradas que passaram pelo perfil. */
    public List<Map<String, Object>> perfis(Contexto c) {
        var f = FiltroSql.completo(c.filtros(), "a");
        var h = FiltroSql.historico(c.filtros(), "a", "a");   // mesmos nomes de parametro, sem a faixa de idade
        return jdbc.queryForList("""
            with o as (
              select perfil, sum(ordens) ordens, sum(ordens - coletadas) abertas, sum(encerradas) encerradas,
                     sum(coletadas_encerradas) coletadas_encerradas, sum(visitas_encerradas) visitas, sum(contatos_encerradas) contatos
              from agg_ordem a where %1$s group by perfil),
            e as (select perfil, sum(passaram) passaram, sum(coletadas) coletadas from agg_perfil_estado a where %2$s group by perfil)
            select o.perfil, p.nome, o.ordens, o.abertas, o.encerradas, o.coletadas_encerradas, o.visitas, o.contatos,
                   coalesce(e.passaram, 0) passaram, coalesce(e.coletadas, 0) passaram_coletadas
            from o left join e on e.perfil = o.perfil left join perfil p on p.codigo = o.perfil
            where o.ordens > 0
            order by o.ordens desc, o.perfil""".formatted(f.where(), h.where()), f.params());
    }

    @Override
    public Cartao cartao(Contexto c, long tamanhoLista) {
        int minimo = pontos.parametro("AMOSTRA_MINIMA", 30);
        var ps = perfis(c);
        long n = ps.stream().filter(p -> !"DEMAIS".equals(p.get("perfil"))).count();
        Double min = null, max = null;
        for (var p : ps) {
            long base = ((Number) p.get("passaram")).longValue();
            if (base < minimo || "DEMAIS".equals(p.get("perfil"))) continue;
            double v = pct(((Number) p.get("passaram_coletadas")).longValue(), base);
            min = min == null ? v : Math.min(min, v);
            max = max == null ? v : Math.max(max, v);
        }
        String nota = min == null ? "Sem ordens encerradas para comparar no recorte."
                : "Potencial de " + Texto.pct(min) + " a " + Texto.pct(max) + " entre os perfis.";
        return new Cartao(n, Texto.plural(n, "perfil", "perfis"), "de ordem no recorte", nota);
    }

    @Override
    public List<Quadro> quadros(Contexto c) {
        int minimo = pontos.parametro("AMOSTRA_MINIMA", 30);
        var q = Quadro.de("perfis", "Perfis e potencial")
                .nota("Ordens pelo perfil atual. Potencial: coletadas entre as encerradas que passaram pelo perfil. "
                        + "Visitas e contatos por coleta nas encerradas do perfil.")
                .coluna("ordens", "Ordens", "int").coluna("abertas", "Abertas", "int")
                .coluna("potencial", "Potencial", "pct").coluna("passaram", "Encerradas que passaram", "int")
                .coluna("visitasPorColeta", "Visitas por coleta", "dec").coluna("contatosPorColeta", "Contatos por coleta", "dec")
                .barra("potencial", "Potencial do perfil");
        for (var p : perfis(c)) {
            long passaram = n(p, "passaram"), colEnc = n(p, "coletadas_encerradas");
            String codigo = (String) p.get("perfil");
            q.linha(codigo, codigo + " · " + p.get("nome"), "perfil", codigo, false, passaram < minimo,
                    "ordens", n(p, "ordens"), "abertas", n(p, "abertas"),
                    "potencial", pct(n(p, "passaram_coletadas"), passaram), "passaram", passaram,
                    "visitasPorColeta", razao(n(p, "visitas"), colEnc), "contatosPorColeta", razao(n(p, "contatos"), colEnc));
        }

        var f = FiltroSql.historico(c.filtros(), "o", "s");
        var t = Quadro.de("tentativas", "Coleta por número da visita")
                .nota("Ordens encerradas que tiveram a visita sem ter coletado antes, e quantas coletaram nela. "
                        + "Com filtro de perfil, as que estavam no perfil antes da visita.")
                .coluna("base", "Tiveram a visita", "int").coluna("coletadas", "Coletaram nela", "int").coluna("taxa", "Coleta", "pct")
                .barra("taxa", "Coleta na visita");
        jdbc.query("""
            select least(s.tentativa, 6) k, count(*) filter (where s.teve_visita) base, count(*) filter (where s.coletou) col
            from ordem_estado s join ordem o on o.id = s.ordem_id where %s group by 1 order by 1""".formatted(f.where()), f.params(), rs -> {
            int k = rs.getInt("k");
            long base = rs.getLong("base"), col = rs.getLong("col");
            if (base > 0) t.linha(String.valueOf(k), k >= 6 ? "6ª ou depois" : k + "ª visita", null, null, false, base < minimo,
                    "base", base, "coletadas", col, "taxa", pct(col, base));
        });
        return List.of(q.criar(), t.criar());
    }

    @Override
    public ListaSql lista(Contexto c) {
        var f = FiltroSql.completo(c.filtros(), "o").condicao("not o.coletado");
        return new ListaSql("", f.where(), f.params(), "o.potencial desc nulls last, o.idade_meses", "");
    }

    @Override
    public String motivo(Map<String, Object> l, Contexto c) {
        return "Aberta, perfil " + l.get("perfil") + ". " + Texto.potencial(l, pontos.parametro("AMOSTRA_MINIMA", 30));
    }

    private static long n(Map<String, Object> m, String k) { Object v = m.get(k); return v == null ? 0 : ((Number) v).longValue(); }
}
