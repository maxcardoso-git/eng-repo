package br.com.eng.recupera.ponto;

import br.com.eng.recupera.filtro.FiltroSql;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Component;

import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.TreeSet;

import static br.com.eng.recupera.ponto.Quadro.pct;

/**
 * Ponto 5 | Prometeu loja e nao devolveu: a devolucao acumulada desde a escolha da loja, com o marco de P5_X_DIAS, e,
 * depois do marco, quem teve novo disparo da Aura. A data da escolha e DATA_RETENCAO_AGENDAMENTO (leitura a confirmar).
 */
@Component
public class Ponto05 implements AnalisePonto {
    private final NamedParameterJdbcTemplate jdbc;
    private final PontoRepository pontos;

    public Ponto05(NamedParameterJdbcTemplate jdbc, PontoRepository pontos) { this.jdbc = jdbc; this.pontos = pontos; }

    @Override public int numero() { return 5; }

    @Override public String fonte() { return "ordem, contato_aura (só a data do disparo)"; }

    int dias() { return pontos.parametro("P5_X_DIAS", 10); }

    static LocalDate corte(Contexto c) { return c.corte() == null ? LocalDate.of(2100, 1, 1) : c.corte(); }

    @Override
    public String regra(Contexto c) {
        return "Ordens com CANAL_RETENCAO = LOJA. Escolha da loja: DATA_RETENCAO_AGENDAMENTO. Devolvida: COLETADO = SIM, em DATA_COLETA."
                + " Novo disparo: disparo da Aura mais de " + dias() + " dias depois da escolha. Lista: loja escolhida há mais de "
                + dias() + " dias, ainda não devolvida.";
    }

    /** Ordens de loja com data de escolha, no recorte. */
    private FiltroSql filtro(Contexto c) {
        var f = FiltroSql.completo(c.filtros(), "o").condicao("o.canal_retencao = 'LOJA'").condicao("o.data_retencao_agendamento is not null");
        f.params().addValue("p_corte", corte(c)).addValue("p_x", dias());
        return f;
    }

    static final String NOVO_DISPARO = "exists (select 1 from contato_aura a where a.ordem_id = o.id"
            + " and a.disparo_em > cast(o.data_retencao_agendamento + cast(:p_x as int) as timestamp))";

    /** Quantas ordens de loja ha no recorte, e quantas tem a data da escolha (a leitura da coluna e a confirmar). */
    public long[] cobertura(Contexto c) {
        var f = FiltroSql.completo(c.filtros(), "o").condicao("o.canal_retencao = 'LOJA'");
        var r = jdbc.queryForMap("select count(*) n, count(o.data_retencao_agendamento) d from ordem o where " + f.where(), f.params());
        return new long[]{((Number) r.get("n")).longValue(), ((Number) r.get("d")).longValue()};
    }

    @Override
    public Cartao cartao(Contexto c, long tamanhoLista) {
        var f = filtro(c).condicao("not o.coletado").condicao(":p_corte - o.data_retencao_agendamento > cast(:p_x as int)");
        var r = jdbc.queryForMap("select count(*) n, count(*) filter (where not " + NOVO_DISPARO + ") sem from ordem o where " + f.where(),
                f.params());
        long n = ((Number) r.get("n")).longValue(), sem = ((Number) r.get("sem")).longValue();
        String nota = n == 0 ? "Nenhuma ordem de loja em atraso no recorte."
                : Texto.inteiro(sem) + " delas (" + Texto.pct(pct(sem, n)) + ") sem novo disparo da Aura registrado depois de " + dias() + " dias.";
        long[] cob = cobertura(c);
        if (cob[0] > 0 && cob[1] == 0) nota = "DATA_RETENCAO_AGENDAMENTO não está na base recebida: sem a data da escolha, o ponto não mede.";
        return new Cartao(tamanhoLista, Texto.plural(tamanhoLista, "ordem", "ordens"),
                "escolheram a loja e não devolveram em " + dias() + " dias", nota);
    }

    @Override
    public List<Quadro> quadros(Contexto c) {
        int x = dias(), minimo = pontos.parametro("AMOSTRA_MINIMA", 30);
        var f = filtro(c);
        // dias ate a devolucao das devolvidas; as nao devolvidas entram so no total
        var r = jdbc.queryForList("""
            select case when o.coletado and o.data_coleta is not null then greatest(0, o.data_coleta - o.data_retencao_agendamento) end d,
                   count(*) n
            from ordem o where %s group by 1""".formatted(f.where()), f.params());
        long total = r.stream().mapToLong(m -> ((Number) m.get("n")).longValue()).sum();
        var limites = new TreeSet<>(List.of(3, 7, x, 15, 30, 60));
        var curva = Quadro.de("curva", "Devolução acumulada desde a escolha da loja")
                .nota("Ordens de loja do recorte. Em destaque, a faixa que fecha no marco de " + x + " dias (P5_X_DIAS). Ordens escolhidas"
                        + " há pouco tempo ainda podem devolver.")
                .coluna("devolvidas", "Devolveram na faixa", "int").coluna("acumulada", "Acumulada", "pct").barra("acumulada", "Acumulada");
        long acum = 0;
        int de = 0;
        for (int ate : limites) {
            final int ini = de, fim = ate;
            long na = r.stream().filter(m -> m.get("d") != null).filter(m -> { int d = ((Number) m.get("d")).intValue(); return d >= ini && d <= fim; })
                    .mapToLong(m -> ((Number) m.get("n")).longValue()).sum();
            acum += na;
            curva.linha("ate" + ate, (ini == 0 ? "Até " + ate : ini + " a " + ate) + " dias", null, null, ate == x, false,
                    "devolvidas", na, "acumulada", pct(acum, total));
            de = ate + 1;
        }
        final int ultimo = de;
        long depois = r.stream().filter(m -> m.get("d") != null && ((Number) m.get("d")).intValue() >= ultimo)
                .mapToLong(m -> ((Number) m.get("n")).longValue()).sum();
        acum += depois;
        curva.linha("depois", ultimo + " dias ou mais", null, null, false, false, "devolvidas", depois, "acumulada", pct(acum, total));
        curva.linha("nao", "Ainda não devolveram", null, null, false, false, "devolvidas", total - acum, "acumulada", null);

        // depois do marco: escolhidas ha mais de X dias e nao devolvidas ate X dias
        var fm = filtro(c).condicao(":p_corte - o.data_retencao_agendamento > cast(:p_x as int)")
                .condicao("not (o.coletado and o.data_coleta is not null and o.data_coleta - o.data_retencao_agendamento <= cast(:p_x as int))");
        var marco = Quadro.de("marco", "Depois do marco de " + x + " dias")
                .nota("Ordens que passaram do marco sem devolver: com e sem novo disparo da Aura depois dele, e quantas devolveram depois.")
                .coluna("ordens", "Ordens", "int").coluna("parte", "Das que passaram", "pct").coluna("devolveram", "Devolveram depois", "int")
                .coluna("taxa", "Devolução depois", "pct").barra("taxa", "Devolução depois");
        var rm = jdbc.queryForList("select " + NOVO_DISPARO + " disparo, count(*) n, count(*) filter (where o.coletado) c from ordem o where "
                + fm.where() + " group by 1", fm.params());
        long passaram = rm.stream().mapToLong(m -> ((Number) m.get("n")).longValue()).sum();
        for (boolean comDisparo : List.of(true, false)) {
            var m = rm.stream().filter(z -> comDisparo == (Boolean) z.get("disparo")).findFirst().orElse(null);
            long n = m == null ? 0 : ((Number) m.get("n")).longValue(), col = m == null ? 0 : ((Number) m.get("c")).longValue();
            marco.linha(comDisparo ? "com" : "sem", comDisparo ? "Com novo disparo da Aura" : "Sem novo disparo registrado", null, null,
                    !comDisparo && n > 0, n > 0 && n < minimo, "ordens", n, "parte", pct(n, passaram), "devolveram", col, "taxa", pct(col, n));
        }
        return List.of(curva.criar(), marco.criar());
    }

    @Override
    public ListaSql lista(Contexto c) {
        var f = filtro(c).condicao("not o.coletado").condicao(":p_corte - o.data_retencao_agendamento > cast(:p_x as int)");
        // esboco telas/v4/06: da escolha mais antiga para a mais recente
        return new ListaSql("", f.where(), f.params(), "o.data_retencao_agendamento",
                "o.data_retencao_agendamento, :p_corte - o.data_retencao_agendamento p5_dias, "
                        + "(select min(a.disparo_em) from contato_aura a where a.ordem_id = o.id"
                        + " and a.disparo_em > cast(o.data_retencao_agendamento + cast(:p_x as int) as timestamp)) p5_disparo");
    }

    @Override
    public List<Coluna> colunas() {
        return List.of(new Coluna("data_retencao_agendamento", "Escolheu a loja em", "data"), new Coluna("p5_dias", "Dias", "n"),
                new Coluna("p5_disparo", "Novo disparo", "simnao"));
    }

    @Override
    public String motivo(Map<String, Object> l, Contexto c) {
        String disparo = l.get("p5_disparo") == null ? "não" : "sim, em " + Texto.dia(l.get("p5_disparo"));
        return "Escolheu a loja em " + Texto.dia(l.get("data_retencao_agendamento")) + ", há " + Texto.n(l, "p5_dias")
                + " dias, e não devolveu. Novo disparo da Aura depois de " + dias() + " dias: " + disparo + ".";
    }

    /** Para o agente: as ordens em atraso e quantas sem novo disparo, com os mesmos filtros da lista. */
    public List<Long> atraso(Contexto c) {
        var f = filtro(c).condicao("not o.coletado").condicao(":p_corte - o.data_retencao_agendamento > cast(:p_x as int)");
        var r = jdbc.queryForMap("select count(*) n, count(*) filter (where not " + NOVO_DISPARO + ") sem from ordem o where " + f.where(),
                f.params());
        return new ArrayList<>(List.of(((Number) r.get("n")).longValue(), ((Number) r.get("sem")).longValue()));
    }
}
