package br.com.eng.recupera.indicador.f1;

import br.com.eng.recupera.filtro.FiltroParams;
import br.com.eng.recupera.importacao.CargaRepository;
import br.com.eng.recupera.indicador.IndicadorResposta;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * F1-07 | Retencao por canal alternativo (docs/04). Participacao de cada canal na devolucao: coleta porta a porta, loja e
 * Correios (CANAL_RETENCAO, com STATUS_RETENCAO e TIPO_RETENCAO dizendo se a devolucao por loja ou Correios aconteceu).
 * Tambem a conversao de cada canal: das ordens que escolheram o canal, quantas devolveram. RETIDO_CORREIOS_LOJA repete o
 * canal da retencao e nao e lido.
 */
@Service
public class F1Ind07RetencaoPorCanal extends F1Base {
    public static final String CODIGO = "F1-07", NOME = "Retenção por canal alternativo";
    static final List<String> CAMPOS = List.of("CANAL_RETENCAO", "STATUS_RETENCAO", "TIPO_RETENCAO", "COLETADO");
    static final String FONTE = "ordem";
    static final String REGRA = "Canal: CANAL_RETENCAO (loja, Correios; o resto é coleta porta a porta). Devolução: COLETADO igual a SIM;"
            + " na loja e nos Correios, STATUS_RETENCAO igual a RETIDO. Participação: devoluções do canal sobre todas as devoluções.";

    public F1Ind07RetencaoPorCanal(NamedParameterJdbcTemplate jdbc, CargaRepository cargas) { super(jdbc, cargas); }

    static final String CANAL = "case when o.canal_retencao in ('LOJA', 'CORREIOS') then o.canal_retencao else 'PAP' end";
    static final String DEVOLVEU = "o.coletado and (" + CANAL + " = 'PAP' or o.status_retencao = 'RETIDO')";

    public static final List<String> CANAIS = List.of("PAP", "LOJA", "CORREIOS");

    public static String rotulo(String c) {
        return switch (c) { case "LOJA" -> "Loja"; case "CORREIOS" -> "Correios"; default -> "Coleta porta a porta"; };
    }

    public IndicadorResposta calcular(FiltroParams filtros) {
        var f = filtro(filtros);
        String from = "from ordem o where " + f.where();
        var r = jdbc.queryForList("select " + CANAL + " c, count(*) n, count(*) filter (where " + DEVOLVEU + ") dev,"
                + " count(*) filter (where o.status_retencao = 'RETIDO') retidas " + from + " group by 1", f.params());
        long devolucoes = r.stream().mapToLong(m -> l(m, "dev")).sum();
        var linhas = new ArrayList<Map<String, Object>>();
        long alt = 0, altDev = 0;
        for (String c : CANAIS) {
            var m = r.stream().filter(x -> c.equals(x.get("c"))).findFirst().orElse(null);
            long n = l(m, "n"), dev = l(m, "dev");
            if (!"PAP".equals(c)) { alt += n; altDev += dev; }
            linhas.add(linha("canal", c, "rotulo", rotulo(c), "escolheram", n, "devolveram", dev, "conversao", pctOuNulo(dev, n),
                    "participacao", pctOuNulo(dev, devolucoes)));
        }
        Map<String, Object> valor = new LinkedHashMap<>();
        valor.put("ordens", r.stream().mapToLong(m -> l(m, "n")).sum());
        valor.put("devolucoes", devolucoes);
        valor.put("devolucoesAlternativas", altDev);
        valor.put("participacaoAlternativa", pct(altDev, devolucoes));
        valor.put("escolheramAlternativo", alt);
        valor.put("conversaoAlternativa", pctOuNulo(altDev, alt));
        var series = series(List.of(CLUSTER, REGIONAL, UF, TIPO_MATERIAL, SITUACAO), from + " and (" + DEVOLVEU + ")", f.params(),
                "count(*)", "count(*) filter (where " + CANAL + " <> 'PAP')");
        return resposta(CODIGO, NOME, "pronto", valor, series, linhas, CAMPOS, FONTE, REGRA, filtros);
    }
}
