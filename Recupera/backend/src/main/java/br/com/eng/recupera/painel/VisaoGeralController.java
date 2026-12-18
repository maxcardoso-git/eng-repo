package br.com.eng.recupera.painel;

import br.com.eng.recupera.base.BaseService;
import br.com.eng.recupera.filtro.FiltroParams;
import br.com.eng.recupera.filtro.FiltroSql;
import br.com.eng.recupera.ponto.AnalisePonto;
import br.com.eng.recupera.ponto.PontoService;
import br.com.eng.recupera.ponto.Texto;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.util.MultiValueMap;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.util.*;

/**
 * Visao geral (docs/15, secao 5.1): ordens em aberto, fases do fluxo de baixa, os sete quadros de distribuicao, as cinco
 * situacoes com mais ordens e o resumo da carga. Respeita os filtros da barra e a fase (faixaIdade), que entra pelo clique
 * na barra de fases. A barra de fases ignora a propria fase, para continuar mostrando as quatro.
 * GET /api/visao-geral
 */
@RestController
public class VisaoGeralController {
    private static final DateTimeFormatter MES = DateTimeFormatter.ofPattern("MMMM", Locale.forLanguageTag("pt-BR"));

    private final NamedParameterJdbcTemplate jdbc;
    private final BaseService base;
    private final PontoService pontos;

    private final br.com.eng.recupera.agente.IaService ia;

    public VisaoGeralController(NamedParameterJdbcTemplate jdbc, BaseService base, PontoService pontos, br.com.eng.recupera.agente.IaService ia) {
        this.jdbc = jdbc; this.base = base; this.pontos = pontos; this.ia = ia;
    }

    /** Um quadro: titulo, nome da coluna de grupo, campo de origem e a expressao de agrupamento sobre "o". */
    private record Def(String codigo, String titulo, String coluna, String campo, String expr, boolean soAbertas, String ordem) {}

    private static final List<Def> QUADROS = List.of(
            new Def("tipo", "Tipo de desconexão", "Tipo de desconexão", "SITUACAO_CLIENTE", "o.situacao_cliente", false, "abertas desc"),
            new Def("agendamento", "Agendada ou surpresa", "Situação do agendamento", "SITUACAO_AGENDAMENTO", "o.situacao_agendamento", false,
                    "abertas desc"),
            new Def("parceiro", "Parceiro", "Parceiro atual da ordem", "PARCEIRO_FINAL", "o.parceiro", false, "abertas desc"),
            new Def("regiao", "Região", "Cluster", "CLUSTER, UF, REGIONAL", "o.cluster", false, "abertas desc"),
            new Def("resultado", "Último resultado da visita", "Último resultado da visita", "STATUS_ULTIMA_VISITA",
                    "coalesce(o.status_ultima_visita, 'NAO VISITADO')", true, "abertas desc"),
            new Def("ano", "Ano da desconexão", "Ano da desconexão", "DATA_DESCONEXAO",
                    "extract(year from o.data_desconexao)::int::text", false, "valor desc"),
            new Def("equipamento", "Equipamento", "Equipamento a recolher", "QTDE_IPTV",
                    "case when coalesce(o.qtde_iptv, 0) > 0 then 'HGU_IPTV' else 'HGU' end", false, "valor"));

    /** Expressao do quadro, para a lista de ordens aplicar o mesmo recorte. Nulo: quadro desconhecido. */
    public static String expressao(String quadro) {
        return QUADROS.stream().filter(d -> d.codigo().equals(quadro)).map(Def::expr).findFirst().orElse(null);
    }

    public static String tituloQuadro(String quadro) {
        return QUADROS.stream().filter(d -> d.codigo().equals(quadro)).map(Def::titulo).findFirst().orElse(null);
    }

    /** Nome da linha como a tela mostra: Involuntaria, Visita surpresa, Ainda nao visitada, So HGU, Fortaleza, Mottu. */
    public static String rotuloLinha(String quadro, String valor) {
        return switch (quadro) {
            case "tipo" -> Rotulos.tipo(valor);
            case "agendamento" -> valor == null ? "Não informado" : Rotulos.AGENDAMENTO.getOrDefault(valor, valor);
            case "resultado" -> Rotulos.resultado(valor);
            case "equipamento" -> Rotulos.EQUIPAMENTO.getOrDefault(valor, valor);
            case "parceiro", "regiao" -> valor == null ? "Não informado" : Rotulos.nome(valor);
            default -> valor == null ? "Não informado" : valor;
        };
    }

    @GetMapping("/api/visao-geral")
    public Map<String, Object> visaoGeral(@RequestParam MultiValueMap<String, String> q) {
        Map<String, Object> r = new LinkedHashMap<>();
        LocalDate corte = base.dataCorte();
        FiltroParams filtros = FiltroParams.de(q);
        r.put("dataCorte", corte);
        r.put("tipo", base.tipoBase());
        r.put("filtros", filtros.comoMapa());
        if (corte == null || !base.temOrdens()) { r.put("vazia", true); return r; }
        r.put("vazia", false);

        var f = FiltroSql.completo(filtros, "o");
        var tot = jdbc.queryForMap("select count(*) ordens, count(*) filter (where o.coletado) coletadas from ordem o where " + f.where(), f.params());
        long ordens = n(tot.get("ordens")), coletadas = n(tot.get("coletadas"));
        r.put("ordens", ordens);
        r.put("coletadas", coletadas);
        r.put("abertas", ordens - coletadas);
        r.put("taxaColeta", pct(coletadas, ordens));

        // fases: so as em aberto, sem o filtro de fase (a barra continua com as quatro; a ativa fica marcada)
        var sf = FiltroSql.completo(filtros.semFase(), "o");
        Map<String, Long> porFase = new HashMap<>();
        jdbc.query("select o.faixa_idade, count(*) from ordem o where not o.coletado and " + sf.where() + " group by 1", sf.params(),
                rs -> { porFase.put(rs.getString(1), rs.getLong(2)); });
        var fases = new ArrayList<Map<String, Object>>();
        for (var e : Rotulos.FASE.entrySet()) {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("faixa", e.getKey());
            m.put("nome", e.getValue());
            m.put("meses", Rotulos.FASE_MESES.get(e.getKey()));
            m.put("abertas", porFase.getOrDefault(e.getKey(), 0L));
            fases.add(m);
        }
        r.put("fases", fases);
        r.put("fasesRegra", "Meses completos entre DATA_DESCONEXAO e a data de referência da carga, só ordens com COLETADO = NÃO.");

        var quadros = new ArrayList<Map<String, Object>>();
        for (Def d : QUADROS) quadros.add(quadro(d, f, corte));
        r.put("quadros", quadros);

        // o que pede acao agora: as cinco situacoes com mais ordens
        var ctx = new AnalisePonto.Contexto(filtros, q, corte);
        var todas = pontos.situacoes(ctx);
        r.put("situacoes", todas.stream()
                .filter(s -> Boolean.TRUE.equals(s.get("contaOrdens")) && s.get("ordens") != null && n(s.get("ordens")) > 0)
                .sorted(Comparator.comparingLong((Map<String, Object> s) -> n(s.get("ordens"))).reversed())
                .limit(5).toList());
        r.put("situacoesTotal", todas.size());

        r.put("resumoCarga", resumoCarga(filtros));
        r.put("campos", List.of("COLETADO", "DATA_DESCONEXAO", "SITUACAO_CLIENTE", "SITUACAO_AGENDAMENTO", "PARCEIRO_FINAL", "CLUSTER", "UF",
                "REGIONAL", "STATUS_ULTIMA_VISITA", "QTDE_IPTV"));
        r.put("fonte", "ordem, carga_ordem");
        return r;
    }

    /** Todas as situacoes, agrupadas por tema, com a quantidade nos filtros ("Ver todas as situacoes", docs/15, secao 5.1). */
    @GetMapping("/api/situacoes")
    public Map<String, Object> situacoes(@RequestParam MultiValueMap<String, String> q) {
        LocalDate corte = base.dataCorte();
        FiltroParams filtros = FiltroParams.de(q);
        var todas = pontos.situacoes(new AnalisePonto.Contexto(filtros, q, corte));
        var temas = new ArrayList<Map<String, Object>>();
        for (int frente = 1; frente <= 3; frente++) {
            int fr = frente;
            Map<String, Object> t = new LinkedHashMap<>();
            t.put("frente", frente);
            t.put("tema", Rotulos.TEMA.get(frente));
            t.put("situacoes", todas.stream().filter(s -> ((Number) s.get("frente")).intValue() == fr).toList());
            temas.add(t);
        }
        Map<String, Object> r = new LinkedHashMap<>();
        r.put("temas", temas);
        r.put("dataCorte", corte);
        r.put("filtros", filtros.comoMapa());
        r.put("fonte", "ponto, ordem");
        return r;
    }

    private Map<String, Object> quadro(Def d, FiltroSql f, LocalDate corte) {
        String sql = "select " + d.expr() + " valor, min(o.uf) uf, min(o.regional) regional, min(o.data_desconexao) primeira, "
                + "max(o.data_desconexao) ultima, count(*) ordens, count(*) filter (where o.coletado) coletadas, "
                + "count(*) filter (where not o.coletado) abertas, "
                + "count(*) filter (where not o.coletado and o.faixa_idade = '0-6') f1, "
                + "count(*) filter (where not o.coletado and o.faixa_idade = '7-12') f2, "
                + "count(*) filter (where not o.coletado and o.faixa_idade = '13-24') f3, "
                + "count(*) filter (where not o.coletado and o.faixa_idade = '25+') f4 "
                + "from ordem o where " + f.where() + (d.soAbertas() ? " and not o.coletado" : "")
                + " group by 1 order by " + d.ordem() + ", 1";
        var linhas = new ArrayList<Map<String, Object>>();
        for (var row : jdbc.queryForList(sql, f.params())) {
            String valor = (String) row.get("valor");
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("valor", valor);
            m.put("rotulo", rotuloLinha(d.codigo(), valor));
            m.put("sub", sub(d.codigo(), valor, row, corte));
            if (!d.soAbertas()) {
                m.put("ordens", n(row.get("ordens")));
                m.put("coletadas", n(row.get("coletadas")));
                m.put("taxaColeta", pct(n(row.get("coletadas")), n(row.get("ordens"))));
            }
            m.put("abertas", n(row.get("abertas")));
            m.put("fases", List.of(n(row.get("f1")), n(row.get("f2")), n(row.get("f3")), n(row.get("f4"))));
            linhas.add(m);
        }
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("codigo", d.codigo());
        m.put("titulo", d.titulo());
        m.put("coluna", d.coluna());
        m.put("campo", d.campo());
        m.put("soAbertas", d.soAbertas());
        m.put("linhas", linhas);
        return m;
    }

    /** Subtitulo da linha: o cliente do tipo, UF e regional do cluster, o mes de corte do ano parcial. */
    private static String sub(String quadro, String valor, Map<String, Object> row, LocalDate corte) {
        return switch (quadro) {
            case "tipo" -> Rotulos.TIPO_SUB.get(valor);
            case "agendamento" -> Rotulos.AGENDAMENTO_SUB.get(valor);
            case "regiao" -> row.get("uf") == null ? null : row.get("uf") + " · " + Rotulos.nome((String) row.get("regional"));
            case "ano" -> {
                var primeira = data(row.get("primeira")); var ultima = data(row.get("ultima"));
                if (ultima != null && ultima.getYear() == corte.getYear() && corte.getMonthValue() < 12) yield "até " + MES.format(corte);
                if (primeira != null && primeira.getMonthValue() > 1) yield "a partir de " + MES.format(primeira);
                yield null;
            }
            default -> null;
        };
    }

    /**
     * Diferencas entre as duas ultimas cargas (docs/15, secao 9.3), da fotografia por ordem. Texto deterministico: o resumo
     * escrito pelo modelo entra na etapa da IA, sobre estes mesmos numeros. Com uma carga so, nao aparece.
     */
    private Map<String, Object> resumoCarga(FiltroParams filtros) {
        // docs/17, item 2.4: carga incompleta (sem os quatro arquivos) fica fora do resumo
        var cargas = jdbc.queryForList("select id, dados_ate from carga_base b where b.arquivos @> '{ORDEM,EVENTOS,AURA,CERCA}'::text[] order by dados_ate desc, id desc limit 2", Map.of());
        var incompleta = jdbc.queryForList("select dados_ate from carga_base b where not b.arquivos @> '{ORDEM,EVENTOS,AURA,CERCA}'::text[]"
                + " and dados_ate > coalesce((select max(dados_ate) from carga_base b where b.arquivos @> '{ORDEM,EVENTOS,AURA,CERCA}'::text[]),"
                + " date '1900-01-01') order by dados_ate desc limit 1", Map.of());
        if (cargas.size() < 2) return null;
        long ult = n(cargas.get(0).get("id")), ant = n(cargas.get(1).get("id"));
        var p = new MapSqlParameterSource("ult", ult).addValue("ant", ant);
        var fotografadas = jdbc.queryForObject("select count(*) from carga_ordem where carga_base_id in (:ult, :ant)", p, Long.class);
        if (fotografadas == null || fotografadas == 0) return null;
        var x = jdbc.queryForMap("""
            select count(*) filter (where a.ordem is null) novas,
                   count(*) filter (where n.coletado and (a.ordem is null or not a.coletado)) coletadas,
                   count(*) filter (where not n.coletado) abertas,
                   count(*) filter (where not n.coletado and n.fase = '25+') baixa,
                   count(*) filter (where not n.coletado and n.fase = '0-6') interna
            from carga_ordem n left join carga_ordem a on a.carga_base_id = :ant and a.ordem = n.ordem
            where n.carga_base_id = :ult""", p);
        var y = jdbc.queryForMap("""
            select count(*) filter (where not coletado) abertas, count(*) filter (where not coletado and fase = '25+') baixa,
                   count(*) filter (where not coletado and fase = '0-6') interna
            from carga_ordem where carga_base_id = :ant""", p);
        var linhas = new ArrayList<Map<String, Object>>();
        linhas.add(linha("**" + Texto.inteiro(x.get("novas")) + "** " + plural(n(x.get("novas")), "ordem nova", "ordens novas") + " e **"
                + Texto.inteiro(x.get("coletadas")) + "** " + plural(n(x.get("coletadas")), "coletada", "coletadas")
                + " no período. Em aberto: de " + Texto.inteiro(y.get("abertas")) + " para **" + Texto.inteiro(x.get("abertas")) + "**.",
                Map.of("quadro", "carga", "linha", "novas")));
        linhas.add(linha("Baixa definitiva " + variou(n(y.get("baixa")), n(x.get("baixa")), "**") + ". Recuperação interna "
                + variou(n(y.get("interna")), n(x.get("interna")), "") + ".", Map.of("aberto", "1", "faixaIdade", "25+")));

        // parceiro: maior queda e maior alta de ordens em aberto
        var porParceiro = jdbc.queryForList("""
            select coalesce(parceiro, 'SEM PARCEIRO') parceiro,
                   count(*) filter (where carga_base_id = :ult) - count(*) filter (where carga_base_id = :ant) dif
            from carga_ordem where carga_base_id in (:ult, :ant) and not coletado group by 1 order by 2, 1""", p);
        if (!porParceiro.isEmpty()) {
            var queda = porParceiro.get(0);
            var alta = porParceiro.get(porParceiro.size() - 1);
            var partes = new ArrayList<String>();
            if (n(queda.get("dif")) < 0) partes.add("a maior queda de ordens em aberto foi na " + Rotulos.nome((String) queda.get("parceiro")) + " ("
                    + Texto.inteiro(-n(queda.get("dif"))) + " a menos)");
            if (n(alta.get("dif")) > 0) partes.add("a maior alta na " + Rotulos.nome((String) alta.get("parceiro")) + " ("
                    + Texto.inteiro(alta.get("dif")) + " a mais)");
            if (!partes.isEmpty()) {
                String destaque = (String) (n(queda.get("dif")) < 0 ? queda : alta).get("parceiro");
                linhas.add(linha("Por parceiro, " + String.join(" e ", partes) + ".",
                        Map.of("quadro", "parceiro", "linha", destaque, "aberto", "1")));
            }
        }
        // regiao: maior variacao de ordens em aberto (regiao atual da ordem)
        var porRegiao = jdbc.queryForList("""
            select coalesce(o.cluster, 'SEM REGIAO') regiao,
                   count(*) filter (where c.carga_base_id = :ult) - count(*) filter (where c.carga_base_id = :ant) dif
            from carga_ordem c join ordem o on o.ordem_id_bi = c.ordem
            where c.carga_base_id in (:ult, :ant) and not c.coletado group by 1 having
                   count(*) filter (where c.carga_base_id = :ult) <> count(*) filter (where c.carga_base_id = :ant)
            order by abs(count(*) filter (where c.carga_base_id = :ult) - count(*) filter (where c.carga_base_id = :ant)) desc, 1 limit 1""", p);
        if (!porRegiao.isEmpty()) {
            var r = porRegiao.get(0);
            long dif = n(r.get("dif"));
            linhas.add(linha("Por região, a maior variação foi em " + Rotulos.nome((String) r.get("regiao")) + ": **" + Texto.inteiro(Math.abs(dif))
                    + "** ordens em aberto a " + (dif < 0 ? "menos" : "mais") + ".", Map.of("quadro", "regiao", "linha", (String) r.get("regiao"), "aberto", "1")));
        }

        // gatilhos: entradas e saidas da situacao que mais mudou
        var porGatilho = jdbc.queryForList("""
            with u as (select ordem, unnest(gatilhos) g from carga_ordem where carga_base_id = :ult),
                 a as (select ordem, unnest(gatilhos) g from carga_ordem where carga_base_id = :ant),
                 e as (select u.g, count(*) n from u left join a on a.ordem = u.ordem and a.g = u.g where a.ordem is null group by 1),
                 s as (select a.g, count(*) n from a left join u on u.ordem = a.ordem and u.g = a.g where u.ordem is null group by 1)
            select p.numero, p.nome, coalesce(e.n, 0) entraram, coalesce(s.n, 0) sairam
            from ponto p left join e on e.g = p.numero left join s on s.g = p.numero
            where p.ativo and coalesce(e.n, 0) + coalesce(s.n, 0) > 0
            order by coalesce(e.n, 0) + coalesce(s.n, 0) desc, p.posicao limit 1""", p);
        if (!porGatilho.isEmpty()) {
            var g = porGatilho.get(0);
            linhas.add(linha("No gatilho \"" + g.get("nome") + "\", entraram **" + Texto.inteiro(g.get("entraram")) + "** ordens e saíram "
                    + Texto.inteiro(g.get("sairam")) + ".", Map.of("situacao", String.valueOf(g.get("numero")))));
        }

        // acoes registradas: enviadas entre as duas cargas e em medicao
        var acoes = jdbc.queryForMap("""
            select count(*) filter (where criada_em::date > (select dados_ate from carga_base where id = :ant)) novas,
                   count(*) filter (where encerrada_em is null) abertas
            from acao_lote where ponto_numero is not null""", p);
        if (n(acoes.get("abertas")) > 0) {
            var l = linha("Ações registradas: **" + Texto.inteiro(acoes.get("abertas")) + "** em acompanhamento, "
                    + Texto.inteiro(acoes.get("novas")) + " enviadas desde a carga anterior.", Map.of());
            l.put("link", "/acoes");
            linhas.add(l);
        }
        while (linhas.size() > 6) linhas.remove(linhas.size() - 1);
        var escrito = ia.resumoCarga(ult, linhas);

        Map<String, Object> m = new LinkedHashMap<>();
        m.put("origem", escrito);
        m.put("ultima", data(cargas.get(0).get("dados_ate")));
        m.put("anterior", data(cargas.get(1).get("dados_ate")));
        m.put("linhas", linhas);
        m.put("baseInteira", !filtros.comoMapa().isEmpty());
        m.put("regra", "Compara a fotografia por ordem das duas últimas cargas: ordens que entraram, coletadas entre uma e outra, "
                + "em aberto por fase e por parceiro. Carga incompleta (sem os quatro arquivos) fica fora."
                + (incompleta.isEmpty() ? "" : " A carga com dados até " + Texto.dia(incompleta.get(0).get("dados_ate"))
                + " está incompleta e não entra no resumo."));
        return m;
    }

    private static Map<String, Object> linha(String texto, Map<String, String> destino) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("texto", texto);
        m.put("destino", destino);
        return m;
    }

    /** "passou de 400 para **436** ordens" ou "caiu de 1.043 para 984" ou "ficou em 436". */
    private static String variou(long antes, long depois, String negrito) {
        if (antes == depois) return "ficou em " + negrito + Texto.inteiro(depois) + negrito + " ordens";
        return (depois > antes ? "passou" : "caiu") + " de " + Texto.inteiro(antes) + " para " + negrito + Texto.inteiro(depois) + negrito
                + (negrito.isEmpty() ? "" : " ordens");
    }

    private static String plural(long n, String um, String varios) { return n == 1 ? um : varios; }

    private static LocalDate data(Object o) {
        if (o instanceof java.sql.Date d) return d.toLocalDate();
        if (o instanceof LocalDate d) return d;
        return null;
    }

    private static long n(Object o) { return o == null ? 0 : ((Number) o).longValue(); }

    private static double pct(long parte, long total) { return total == 0 ? 0 : Math.round(parte * 1000.0 / total) / 10.0; }
}
