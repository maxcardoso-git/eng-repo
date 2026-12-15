package br.com.eng.recupera.ponto;

import br.com.eng.recupera.filtro.FiltroSql;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

import static br.com.eng.recupera.ponto.Quadro.pct;

/**
 * Ponto 7 | Loja em predio com portaria: coleta por tipo de domicilio (derivado do complemento) e modalidade de devolucao
 * (visita, loja, Correios), e por historico de insucessos na visita. A base nao diz se o predio tem portaria nem traz a
 * lista de lojas: a tela fala em apartamento, que e o que o complemento permite derivar.
 */
@Component
public class Ponto07 implements AnalisePonto {
    private final NamedParameterJdbcTemplate jdbc;
    private final PontoRepository pontos;

    public Ponto07(NamedParameterJdbcTemplate jdbc, PontoRepository pontos) { this.jdbc = jdbc; this.pontos = pontos; }

    @Override public int numero() { return 7; }

    @Override public String fonte() { return "ordem (tipo_domicilio derivado de COMPLEMENTO)"; }

    static final List<String> DOMICILIOS = List.of("APARTAMENTO", "CASA", "INDEFINIDO");
    static final List<String> MODALIDADES = List.of("PAP", "LOJA", "CORREIOS");

    static final String DOMICILIO = "coalesce(o.tipo_domicilio, 'INDEFINIDO')";
    static final String MODALIDADE = "case when o.canal_retencao in ('LOJA', 'CORREIOS') then o.canal_retencao else 'PAP' end";
    /** Insucessos de visita: as visitas feitas, menos a que coletou. */
    static final String INSUCESSOS = "coalesce(o.qtde_tot_visita, 0) - case when o.coletada_na is not null then 1 else 0 end";

    @Override
    public String regra(Contexto c) {
        return "Domicílio: apartamento, casa ou indefinido, derivado de COMPLEMENTO e BLOCO. Modalidade: CANAL_RETENCAO (loja, Correios;"
                + " o resto é visita). Insucessos: visitas feitas (QTDE_TOT_VISITA) menos a que coletou. Lista: apartamento, em visita,"
                + " com pelo menos um insucesso e sem coleta.";
    }

    private FiltroSql filtro(Contexto c) { return FiltroSql.completo(c.filtros(), "o"); }

    /** Por domicilio e modalidade: ordens e coletadas. */
    public List<Map<String, Object>> porModalidade(Contexto c) {
        var f = filtro(c);
        return jdbc.queryForList("select " + DOMICILIO + " d, " + MODALIDADE + " m, count(*) n, count(*) filter (where o.coletado) col"
                + " from ordem o where " + f.where() + " group by 1, 2", f.params());
    }

    /** Por domicilio e insucessos na visita (0, 1, 2 ou mais): ordens, escolheram loja ou Correios, coletadas. */
    public List<Map<String, Object>> porHistorico(Contexto c) {
        var f = filtro(c);
        return jdbc.queryForList("select " + DOMICILIO + " d, least(" + INSUCESSOS + ", 2) h, count(*) n,"
                + " count(*) filter (where o.canal_retencao in ('LOJA', 'CORREIOS')) loja, count(*) filter (where o.coletado) col"
                + " from ordem o where " + f.where() + " group by 1, 2", f.params());
    }

    static long l(Map<String, Object> m, String k) { return Ponto12.l(m, k); }

    private static Map<String, Object> de(List<Map<String, Object>> r, String d, Object k, String chave) {
        return r.stream().filter(m -> d.equals(m.get("d")) && String.valueOf(k).equals(String.valueOf(m.get(chave)))).findFirst().orElse(null);
    }

    static String rotuloDomicilio(String d) {
        return switch (d) { case "APARTAMENTO" -> "Apartamento"; case "CASA" -> "Casa"; default -> "Domicílio indefinido"; };
    }

    static String rotuloModalidade(String m) {
        return switch (m) { case "LOJA" -> "loja"; case "CORREIOS" -> "Correios"; default -> "visita (PAP)"; };
    }

    @Override
    public Cartao cartao(Contexto c, long tamanhoLista) {
        var r = porModalidade(c);
        long apN = 0, apOutras = 0, casaN = 0, casaOutras = 0;
        var partes = new ArrayList<String>();
        for (String m : MODALIDADES) {
            var x = de(r, "APARTAMENTO", m, "m");
            String onde = switch (m) { case "LOJA" -> "na loja"; case "CORREIOS" -> "nos Correios"; default -> "na visita"; };
            partes.add(Texto.pct(pct(l(x, "col"), l(x, "n"))) + " " + onde);
            apN += l(x, "n");
            if (!"PAP".equals(m)) apOutras += l(x, "n");
            var y = de(r, "CASA", m, "m");
            casaN += l(y, "n");
            if (!"PAP".equals(m)) casaOutras += l(y, "n");
        }
        String nota = "Apartamento coleta " + partes.get(0) + ", " + partes.get(1) + " e " + partes.get(2) + ". "
                + Texto.pct(pct(apOutras, apN)) + " dos apartamentos escolheram loja ou Correios, contra " + Texto.pct(pct(casaOutras, casaN))
                + " das casas.";
        return new Cartao(tamanhoLista, Texto.plural(tamanhoLista, "ordem", "ordens"), "em apartamento, em visita, com insucesso e sem coleta", nota);
    }

    @Override
    public List<Quadro> quadros(Contexto c) {
        int minimo = pontos.parametro("AMOSTRA_MINIMA", 30);
        var r = porModalidade(c);
        var q = Quadro.de("modalidade", "Coleta por domicílio e modalidade de devolução")
                .nota("Em destaque, loja ou Correios com coleta 5 pontos ou mais acima da visita no mesmo domicílio.")
                .coluna("ordens", "Ordens", "int").coluna("parte", "Do domicílio", "pct").coluna("coletadas", "Coletadas", "int")
                .coluna("taxa", "Coleta", "pct").barra("taxa", "Coleta");
        for (String d : DOMICILIOS) {
            long total = MODALIDADES.stream().mapToLong(m -> l(de(r, d, m, "m"), "n")).sum();
            var pap = de(r, d, "PAP", "m");
            Double tPap = pct(l(pap, "col"), l(pap, "n"));
            for (String m : MODALIDADES) {
                var x = de(r, d, m, "m");
                long n = l(x, "n");
                Double t = pct(l(x, "col"), n);
                boolean destaque = !"PAP".equals(m) && n >= minimo && t != null && tPap != null && t - tPap >= 5;
                q.linha(d + "|" + m, rotuloDomicilio(d) + ", " + rotuloModalidade(m), null, null, destaque, n > 0 && n < minimo,
                        "ordens", n, "parte", pct(n, total), "coletadas", l(x, "col"), "taxa", t);
            }
        }

        var h = porHistorico(c);
        var p = Quadro.de("historico", "Por insucessos na visita")
                .nota("Visitas sem sucesso de cada ordem, até a coleta ou até a data de corte. A barra mostra quantas escolheram loja ou Correios.")
                .coluna("ordens", "Ordens", "int").coluna("loja", "Escolheram loja ou Correios", "pct").coluna("taxa", "Coleta", "pct")
                .barra("loja", "Escolheram loja ou Correios");
        for (String d : List.of("APARTAMENTO", "CASA")) {
            for (int k = 0; k <= 2; k++) {
                var x = de(h, d, k, "h");
                long n = l(x, "n");
                String hist = k == 0 ? "sem insucesso" : k == 1 ? "1 insucesso" : "2 ou mais insucessos";
                p.linha(d + "|" + k, rotuloDomicilio(d) + ", " + hist, null, null, false, n > 0 && n < minimo,
                        "ordens", n, "loja", pct(l(x, "loja"), n), "taxa", pct(l(x, "col"), n));
            }
        }
        return List.of(q.criar(), p.criar());
    }

    @Override
    public ListaSql lista(Contexto c) {
        var f = filtro(c).condicao("not o.coletado").condicao(DOMICILIO + " = 'APARTAMENTO'")
                .condicao("coalesce(o.canal_retencao, 'PAP') = 'PAP'").condicao(INSUCESSOS + " >= 1");
        return new ListaSql("", f.where(), f.params(), "o.potencial desc nulls last, " + INSUCESSOS + " desc, o.data_desconexao desc",
                INSUCESSOS + " p7_insucessos, o.ultimo_insucesso p7_ultimo");
    }

    @Override
    public String motivo(Map<String, Object> l, Contexto c) {
        int n = Texto.n(l, "p7_insucessos");
        return "Apartamento, em visita (PAP), com " + n + (n == 1 ? " insucesso" : " insucessos") + " na visita (o último: "
                + Texto.motivo((String) l.get("p7_ultimo")) + ") e sem coleta. Loja e Correios são a alternativa a avaliar para o perfil.";
    }
}
