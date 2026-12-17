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
 * Ponto 13 | Travada por erro de sistema: ordens com evento de despacho com erro (RETORNO_IOP_COMPLETO com resultado ERR, ou
 * erro de sistema no evento), o tempo ate o despacho seguinte aceito, quantas seguem sem redespacho e a coleta contra as
 * ordens sem erro. Corte pelo texto do erro. Vale o ultimo erro da ordem: sem despacho aceito depois dele, a ordem esta
 * travada (a mesma regra da coluna erro_despacho_pendente, usada no checklist do ponto 15).
 *
 * O log de eventos recebido pode nao cobrir todas as ordens: a analise olha as ordens com despacho no log e diz a
 * cobertura. Sem nenhum despacho no log, o bloco de ausencia entra no lugar da analise.
 */
@Component
public class Ponto13 implements AnalisePonto {
    private final NamedParameterJdbcTemplate jdbc;
    private final PontoRepository pontos;

    public Ponto13(NamedParameterJdbcTemplate jdbc, PontoRepository pontos) { this.jdbc = jdbc; this.pontos = pontos; }

    @Override public int numero() { return 13; }

    @Override public String fonte() { return "evento, evento_despacho, ordem"; }

    /** Ultimo erro de despacho da ordem (data e texto), agregado uma vez, e o primeiro despacho aceito depois dele. */
    public static final String ERRO = """
        join (
          select e.ordem_id, max(e.data_evento) ult,
                 (array_agg(coalesce(nullif(trim(d.erro), ''), 'Sem texto do erro') order by e.data_evento desc nulls last))[1] erro
          from evento e left join evento_despacho d on d.evento_id = e.id
          where e.ordem_id is not null and e.duplicado_de is null and (e.erro_sistema or d.resultado = 'ERR')
          group by e.ordem_id) x13 on x13.ordem_id = o.id
        left join lateral (
          select min(e2.data_evento) redesp from evento e2 left join evento_despacho d2 on d2.evento_id = e2.id
          where e2.ordem_id = o.id and e2.duplicado_de is null and e2.categoria = 'DESPACHO' and not e2.erro_sistema
            and coalesce(d2.resultado, 'OK') <> 'ERR' and e2.data_evento > x13.ult) r13 on true""";

    /** Ordens com despacho no log (lg) e ordens com algum erro (er), como conjuntos para juntar a ordem. */
    static final String CONJUNTOS = """
        left join (select distinct ordem_id from evento where categoria = 'DESPACHO' and duplicado_de is null) lg on lg.ordem_id = o.id
        left join (select distinct e.ordem_id from evento e left join evento_despacho d on d.evento_id = e.id
                   where e.duplicado_de is null and (e.erro_sistema or d.resultado = 'ERR')) er on er.ordem_id = o.id""";

    public boolean temLog() {
        Boolean b = jdbc.queryForObject("select exists (select 1 from evento where categoria = 'DESPACHO' and duplicado_de is null)",
                new MapSqlParameterSource(), Boolean.class);
        return Boolean.TRUE.equals(b);
    }

    @Override
    public AnalisePonto.Aguardando aguardando(Contexto c) {
        if (temLog()) return null;
        return new AnalisePonto.Aguardando("O log de eventos de despacho", "não está na base recebida",
                "Sem o log de eventos, não há como saber quais despachos voltaram com erro nem quanto tempo a ordem ficou parada.");
    }

    @Override
    public String regra(Contexto c) {
        return "Erro: evento com erro de sistema ou despacho com resultado ERR (RETORNO_IOP_COMPLETO). Redespacho: o primeiro despacho"
                + " aceito depois do último erro da ordem. Lista: sem coleta, com erro e sem redespacho depois dele, pelos dias parados"
                + " desde o erro até a data de corte. Só as ordens com despacho no log de eventos entram.";
    }

    /** Ordens do recorte: todas, com despacho no log, e as do log sem nenhum erro (quantas e coletadas). */
    public long[] cobertura(Contexto c) {
        var f = FiltroSql.completo(c.filtros(), "o");
        var r = jdbc.queryForMap("select count(*) t, count(lg.ordem_id) log, count(*) filter (where lg.ordem_id is not null and er.ordem_id is null)"
                + " sem_erro, count(*) filter (where lg.ordem_id is not null and er.ordem_id is null and o.coletado) sem_erro_col from ordem o "
                + CONJUNTOS + " where " + f.where(), f.params());
        return new long[]{Ponto12.l(r, "t"), Ponto12.l(r, "log"), Ponto12.l(r, "sem_erro"), Ponto12.l(r, "sem_erro_col")};
    }

    /** Ordens com erro, por faixa de dias ate o redespacho (-1 sem redespacho) e texto do erro: quantas e coletadas. */
    public List<Map<String, Object>> erros(Contexto c) {
        var f = FiltroSql.completo(c.filtros(), "o");
        return jdbc.queryForList("""
            select x13.erro, case when r13.redesp is null then -1 else r13.redesp::date - x13.ult::date end dias,
                   count(*) n, count(*) filter (where o.coletado) col
            from ordem o %s where %s group by 1, 2""".formatted(ERRO, f.where()), f.params());
    }

    static long l(Map<String, Object> m, String k) { return Ponto12.l(m, k); }

    record Faixa(String chave, String rotulo, int de, int ate) {}

    static final List<Faixa> FAIXAS = List.of(new Faixa("d1", "Redespachada em até 1 dia", 0, 1),
            new Faixa("d3", "2 a 3 dias", 2, 3), new Faixa("d7", "4 a 7 dias", 4, 7), new Faixa("d15", "8 a 15 dias", 8, 15),
            new Faixa("d30", "16 a 30 dias", 16, 30), new Faixa("d31", "Mais de 30 dias", 31, Integer.MAX_VALUE));

    /** Mediana de dias ate o redespacho (das redespachadas), a partir das linhas de erros(). */
    static Integer mediana(List<Map<String, Object>> e) {
        var dias = new ArrayList<long[]>();
        long total = 0;
        for (var m : e) {
            long d = l(m, "dias");
            if (d < 0) continue;
            dias.add(new long[]{d, l(m, "n")});
            total += l(m, "n");
        }
        if (total == 0) return null;
        dias.sort((a, b) -> Long.compare(a[0], b[0]));
        long acc = 0;
        for (long[] d : dias) { acc += d[1]; if (acc * 2 >= total) return (int) d[0]; }
        return null;
    }

    @Override
    public Cartao cartao(Contexto c, long tamanhoLista) {
        if (!temLog()) return new Cartao(tamanhoLista, Texto.plural(tamanhoLista, "ordem", "ordens"),
                "com erro de despacho sem redespacho", "O log de eventos não foi carregado: a análise aguarda o log.");
        var e = erros(c);
        long[] cob = cobertura(c);
        long com = e.stream().mapToLong(m -> l(m, "n")).sum();
        long sem = e.stream().filter(m -> l(m, "dias") < 0).mapToLong(m -> l(m, "n")).sum();
        Integer med = mediana(e);
        String nota = Texto.inteiro(com) + " ordens com erro de despacho (" + Texto.pct(pct(com, cob[1])) + " das que têm despacho no log); "
                + Texto.pct(pct(sem, com)) + " seguem sem redespacho." + (med == null ? "" : " Mediana de " + med
                + (med == 1 ? " dia" : " dias") + " até o redespacho.") + (cob[1] < cob[0] ? " O log cobre " + Texto.pct(pct(cob[1], cob[0]))
                + " das ordens do recorte." : "");
        return new Cartao(tamanhoLista, Texto.plural(tamanhoLista, "ordem", "ordens"), "sem coleta, com erro de despacho e sem redespacho", nota);
    }

    @Override
    public List<Quadro> quadros(Contexto c) {
        if (!temLog()) return List.of();
        int minimo = pontos.parametro("AMOSTRA_MINIMA", 30);
        var e = erros(c);
        long com = e.stream().mapToLong(m -> l(m, "n")).sum();

        var q = Quadro.de("tempo", "Tempo até o redespacho")
                .nota("Do último erro de despacho da ordem ao primeiro despacho aceito depois dele. Em destaque, as que seguem sem redespacho.")
                .coluna("ordens", "Ordens", "int").coluna("parte", "Das com erro", "pct").coluna("taxa", "Coleta", "pct").barra("ordens", "Ordens");
        for (var fx : FAIXAS) {
            long n = 0, col = 0;
            for (var m : e) { long d = l(m, "dias"); if (d >= fx.de() && d <= fx.ate()) { n += l(m, "n"); col += l(m, "col"); } }
            q.linha(fx.chave(), fx.rotulo(), null, null, false, n > 0 && n < minimo, "ordens", n, "parte", pct(n, com), "taxa", pct(col, n));
        }
        long sn = 0, sc = 0;
        for (var m : e) if (l(m, "dias") < 0) { sn += l(m, "n"); sc += l(m, "col"); }
        q.linha("sem", "Sem redespacho", null, null, sn > 0, sn > 0 && sn < minimo, "ordens", sn, "parte", pct(sn, com), "taxa", pct(sc, sn));

        long[] cob = cobertura(c);
        long redN = com - sn, redC = e.stream().mapToLong(m -> l(m, "col")).sum() - sc;
        long semErroN = cob[2], semErroC = cob[3];
        var k = Quadro.de("coleta", "Coleta: com erro contra sem erro")
                .nota("Ordens com despacho no log de eventos. A diferença mostra o impacto do erro sobre a recuperação.")
                .coluna("ordens", "Ordens", "int").coluna("taxa", "Coleta", "pct").barra("taxa", "Coleta");
        k.linha("sem_erro", "Sem erro de despacho", null, null, false, semErroN > 0 && semErroN < minimo, "ordens", semErroN, "taxa", pct(semErroC, semErroN));
        k.linha("redespachada", "Com erro, redespachada", null, null, false, redN > 0 && redN < minimo, "ordens", redN, "taxa", pct(redC, redN));
        k.linha("travada", "Com erro, sem redespacho", null, null, sn > 0, sn > 0 && sn < minimo, "ordens", sn, "taxa", pct(sc, sn));

        var porErro = new java.util.TreeMap<String, long[]>();
        for (var m : e) {
            var a = porErro.computeIfAbsent((String) m.get("erro"), x -> new long[3]);
            a[0] += l(m, "n");
            if (l(m, "dias") < 0) a[1] += l(m, "n");
            a[2] += l(m, "col");
        }
        var t = Quadro.de("erros", "Pelo texto do erro")
                .nota("Texto do último erro de cada ordem, como veio no retorno do despacho.")
                .coluna("ordens", "Ordens", "int").coluna("sem", "Sem redespacho", "pct").coluna("taxa", "Coleta", "pct").barra("sem", "Sem redespacho");
        porErro.entrySet().stream().sorted((a, b) -> Long.compare(b.getValue()[0], a.getValue()[0])).forEach(en -> {
            long[] a = en.getValue();
            t.linha(en.getKey(), en.getKey(), null, null, false, a[0] < minimo, "ordens", a[0], "sem", pct(a[1], a[0]), "taxa", pct(a[2], a[0]));
        });
        return List.of(q.criar(), k.criar(), t.criar());
    }

    @Override
    public ListaSql lista(Contexto c) {
        var f = FiltroSql.completo(c.filtros(), "o").condicao("not o.coletado").condicao("r13.redesp is null");
        f.params().addValue("p_corte", c.corte());
        return new ListaSql(ERRO, f.where(), f.params(), "x13.ult nulls last, o.potencial desc nulls last",
                "x13.ult p13_erro_em, x13.erro p13_erro, cast(:p_corte as date) - x13.ult::date p13_dias");
    }

    @Override
    public String motivo(Map<String, Object> l, Contexto c) {
        int d = Texto.n(l, "p13_dias");
        return "Despacho com erro em " + Texto.dia(l.get("p13_erro_em")) + " (\"" + l.get("p13_erro") + "\") e nenhum despacho aceito depois."
                + " Parada há " + d + (d == 1 ? " dia" : " dias") + ", sem coleta.";
    }
}
