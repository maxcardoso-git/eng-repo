package br.com.eng.recupera.painel;

import br.com.eng.recupera.base.BaseService;
import br.com.eng.recupera.base.RecusaCarga;
import br.com.eng.recupera.filtro.FiltroParams;
import br.com.eng.recupera.filtro.FiltroSql;
import br.com.eng.recupera.ponto.*;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.util.MultiValueMap;
import org.springframework.web.bind.annotation.*;

import java.util.*;

import static br.com.eng.recupera.ponto.Quadro.pct;
import static br.com.eng.recupera.ponto.Quadro.razao;

/**
 * Paineis: Frente 1 (T3), Frente 2 (T8), perfil (T9), parceiros (T10) e Frente 3 (T11). Toda resposta traz campos, regra e
 * fonte de cada numero (CLAUDE.md, regra 6) e os filtros aplicados.
 */
@RestController
public class PainelController {
    private final NamedParameterJdbcTemplate jdbc;
    private final BaseService base;
    private final PontoService pontos;
    private final PontoRepository repo;
    private final Ponto09 p9;
    private final Ponto10 p10;
    private final Ponto11 p11;

    public PainelController(NamedParameterJdbcTemplate jdbc, BaseService base, PontoService pontos, PontoRepository repo,
                            Ponto09 p9, Ponto10 p10, Ponto11 p11) {
        this.jdbc = jdbc; this.base = base; this.pontos = pontos; this.repo = repo; this.p9 = p9; this.p10 = p10; this.p11 = p11;
    }

    private AnalisePonto.Contexto contexto(MultiValueMap<String, String> q) {
        return new AnalisePonto.Contexto(FiltroParams.de(q), q, base.dataCorte());
    }

    private static Map<String, Object> numero(String rotulo, Object valor, String unidade, List<String> campos, String regra) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("rotulo", rotulo);
        m.put("valor", valor);
        m.put("unidade", unidade);
        m.put("campos", campos);
        m.put("regra", regra);
        return m;
    }

    private static long n(Map<String, Object> m, String k) { Object v = m.get(k); return v == null ? 0 : ((Number) v).longValue(); }

    // ---------------------------------------------------------------- T3

    /** Sem nenhum contato registrado, como no F1-01: QTDE_CONTATO_CLIENTE zero, sem disparo da Aura e sem evento de jornada. */
    private static final String SEM_CONTATO = "coalesce(o.qtde_contato_cliente, 0) = 0 and o.contatos_aura = 0 and not exists ("
            + "select 1 from evento e where e.ordem_id = o.id and e.categoria = 'JORNADA' and e.duplicado_de is null)";

    @GetMapping("/api/f1/painel")
    public Map<String, Object> f1(@RequestParam MultiValueMap<String, String> q) {
        var c = contexto(q);
        var f = FiltroSql.completo(c.filtros(), "o");
        var t = jdbc.queryForMap("select count(*) ordens, count(*) filter (where not (" + SEM_CONTATO + ")) contato,"
                + " count(*) filter (where o.situacao_agendamento = 'AGENDADO') agendadas, count(*) filter (where o.coletado) coletadas"
                + " from ordem o where " + f.where(), f.params());
        long ordens = n(t, "ordens");
        var numeros = List.of(
                numero("Ordens", ordens, "ordens", List.of("ORDEM DESCONEXÃO"), "Ordens no recorte."),
                numero("Com alguma jornada de contato", pct(n(t, "contato"), ordens), "pct",
                        List.of("QTDE_CONTATO_CLIENTE", "Aura: Data de envio", "Eventos: EVENTO"),
                        Texto.inteiro(n(t, "contato")) + " ordens com QTDE_CONTATO_CLIENTE acima de zero, disparo da Aura ou evento de jornada."),
                numero("Agendadas", pct(n(t, "agendadas"), ordens), "pct", List.of("SITUACAO_AGENDAMENTO"),
                        Texto.inteiro(n(t, "agendadas")) + " ordens com SITUACAO_AGENDAMENTO igual a AGENDADO."),
                numero("Taxa de coleta", pct(n(t, "coletadas"), ordens), "pct", List.of("COLETADO"),
                        "COLETADO igual a SIM sobre as ordens do recorte."));
        Map<String, Object> r = new LinkedHashMap<>();
        r.put("numeros", numeros);
        r.put("pontos", pontos.cartoes(1, c));
        r.put("fonte", "ordem, contato_aura, evento");
        r.putAll(pontos.rodape(c));
        return r;
    }

    // ---------------------------------------------------------------- T8
    @GetMapping("/api/f2/painel")
    public Map<String, Object> f2(@RequestParam MultiValueMap<String, String> q) {
        var c = contexto(q);
        var f = FiltroSql.completo(c.filtros(), "a");
        var t = jdbc.queryForMap("""
            select coalesce(sum(ordens), 0) ordens, coalesce(sum(coletadas), 0) coletadas, coalesce(sum(encerradas), 0) encerradas,
                   coalesce(sum(coletadas_encerradas), 0) col_enc, coalesce(sum(visitas_encerradas), 0) visitas,
                   coalesce(sum(contatos_encerradas), 0) contatos
            from agg_ordem a where %s""".formatted(f.where()), f.params());
        int janela = repo.parametro("JANELA_REGULAR_MESES", 6);
        String enc = "Nas ordens encerradas (coletadas, ou com mais de " + janela + " meses).";
        var numeros = List.of(
                numero("Ordens", n(t, "ordens"), "ordens", List.of("ORDEM DESCONEXÃO"), "Ordens no recorte."),
                numero("Taxa de coleta", pct(n(t, "coletadas"), n(t, "ordens")), "pct", List.of("COLETADO"), "COLETADO igual a SIM sobre as ordens do recorte."),
                numero("Visitas por coleta", razao(n(t, "visitas"), n(t, "col_enc")), "dec", List.of("QTDE_TOT_VISITA", "COLETADO"),
                        "Soma de QTDE_TOT_VISITA sobre as coletadas. " + enc),
                numero("Contatos por coleta", razao(n(t, "contatos"), n(t, "col_enc")), "dec", List.of("QTDE_CONTATO_CLIENTE", "COLETADO"),
                        "Soma de QTDE_CONTATO_CLIENTE sobre as coletadas. " + enc));
        int minimo = repo.parametro("AMOSTRA_MINIMA", 30);
        var perfis = new ArrayList<Map<String, Object>>();
        for (var p : p10.perfis(c)) {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("codigo", p.get("perfil"));
            m.put("nome", p.get("nome"));
            m.put("ordens", n(p, "ordens"));
            m.put("abertas", n(p, "abertas"));
            m.put("passaram", n(p, "passaram"));
            m.put("potencial", pct(n(p, "passaram_coletadas"), n(p, "passaram")));
            m.put("visitasPorColeta", razao(n(p, "visitas"), n(p, "coletadas_encerradas")));
            m.put("contatosPorColeta", razao(n(p, "contatos"), n(p, "coletadas_encerradas")));
            m.put("amostraPequena", n(p, "passaram") < minimo);
            perfis.add(m);
        }
        Map<String, Object> r = new LinkedHashMap<>();
        r.put("numeros", numeros);
        r.put("perfis", perfis);
        r.put("perfisRegra", p10.regra(c));
        r.put("perfisCampos", repo.campos(10));
        r.put("pontos", pontos.cartoes(2, c));
        r.put("fonte", "agg_ordem, agg_perfil_estado (ordem, tentativa)");
        r.putAll(pontos.rodape(c));
        return r;
    }

    // ---------------------------------------------------------------- T9
    private record Dim(String chave, String rotulo, String coluna) {}

    private static final List<Dim> ABORDAGENS = List.of(
            new Dim("modalidade", "Modalidade de devolução", "coalesce(o.canal_retencao, 'NÃO INFORMADO')"),
            new Dim("contatoAntes", "Contato antes da primeira visita", "o.contato_antes_visita"),
            new Dim("contatos", "Contatos registrados", "o.faixa_contatos"));

    static String rotuloAbordagem(String dim, String v) {
        if (v == null) return "Não informado";
        return switch (dim) {
            case "modalidade" -> switch (v) { case "PAP" -> "Porta a porta"; case "LOJA" -> "Loja"; case "CORREIOS" -> "Correios"; default -> v; };
            case "contatoAntes" -> switch (v) { case "SIM" -> "Com contato antes"; case "NAO" -> "Sem contato antes"; default -> "Sem visita"; };
            case "contatos" -> switch (v) { case "0" -> "Nenhum contato"; case "1" -> "1 contato"; case "3+" -> "3 ou mais"; default -> v + " contatos"; };
            default -> v;
        };
    }

    @GetMapping("/api/f2/perfis/{codigo}")
    public Map<String, Object> perfil(@PathVariable String codigo, @RequestParam MultiValueMap<String, String> q) {
        var perfil = jdbc.queryForList("select * from perfil where codigo = :c", Map.of("c", codigo));
        if (perfil.isEmpty()) throw new RecusaCarga(HttpStatus.NOT_FOUND, "Perfil " + codigo + " não existe nesta base.");
        var base0 = contexto(q);
        var c = new AnalisePonto.Contexto(base0.filtros().comPerfil(null), q, base0.corte());
        int minimo = repo.parametro("AMOSTRA_MINIMA", 30);

        // ordens no perfil atual, no recorte
        var fo = FiltroSql.completo(c.filtros(), "o").condicao("o.perfil = :p_codigo");
        fo.params().addValue("p_codigo", codigo);
        var atual = jdbc.queryForMap("select count(*) ordens, count(*) filter (where not o.coletado) abertas from ordem o where "
                + fo.where(), fo.params());

        // ordens encerradas que passaram pelo perfil, no recorte
        // historico das encerradas: sem a faixa de idade (ver FiltroSql.historico)
        var fe = FiltroSql.sobre(c.filtros(), "o").condicao("s.perfil = :p_codigo").condicao("s.primeiro_no_perfil");
        fe.params().addValue("p_codigo", codigo);
        String passaram = "from ordem_estado s join ordem o on o.id = s.ordem_id where " + fe.where();
        var pass = jdbc.queryForMap("select count(*) n, count(*) filter (where o.coletado) c " + passaram, fe.params());

        var ft = FiltroSql.sobre(c.filtros(), "o").condicao("s.perfil = :p_codigo");
        ft.params().addValue("p_codigo", codigo);
        var tentativas = new ArrayList<Map<String, Object>>();
        jdbc.query("""
            select least(s.tentativa, 6) k, count(*) filter (where s.teve_visita) base, count(*) filter (where s.coletou) col
            from ordem_estado s join ordem o on o.id = s.ordem_id where %s group by 1 order by 1""".formatted(ft.where()), ft.params(), rs -> {
            long b = rs.getLong("base"), col = rs.getLong("col");
            if (b == 0) return;
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("tentativa", rs.getInt("k"));
            m.put("base", b);
            m.put("coletadas", col);
            m.put("taxa", pct(col, b));
            m.put("amostraPequena", b < minimo);
            tentativas.add(m);
        });

        var abordagens = new ArrayList<Map<String, Object>>();
        var recomendacao = new ArrayList<Map<String, Object>>();
        for (Dim d : ABORDAGENS) {
            var linhas = new ArrayList<Map<String, Object>>();
            jdbc.query("select " + d.coluna() + " v, count(*) n, count(*) filter (where o.coletado) col, coalesce(sum(o.qtde_tot_visita), 0) vis, "
                    + "coalesce(sum(o.qtde_contato_cliente), 0) cont " + passaram + " group by 1 order by 1", fe.params(), rs -> {
                long nn = rs.getLong("n"), col = rs.getLong("col"), vis = rs.getLong("vis"), cont = rs.getLong("cont");
                Map<String, Object> m = new LinkedHashMap<>();
                m.put("valor", rs.getString("v"));
                m.put("rotulo", rotuloAbordagem(d.chave(), rs.getString("v")));
                m.put("ordens", nn);
                m.put("coletadas", col);
                m.put("taxa", pct(col, nn));
                m.put("visitasPorColeta", razao(vis, col));
                m.put("contatosPorColeta", razao(cont, col));
                m.put("esforcoPorColeta", razao(vis + cont, col));
                m.put("amostraPequena", nn < minimo);
                linhas.add(m);
            });
            // recomendacao: a maior coleta entre as com amostra; empate de ate 2 pontos fica com o menor esforco por coleta
            var validas = linhas.stream().filter(m -> !(Boolean) m.get("amostraPequena") && m.get("taxa") != null).toList();
            Map<String, Object> escolhida = null;
            if (!validas.isEmpty()) {
                double melhor = validas.stream().mapToDouble(m -> (Double) m.get("taxa")).max().orElse(0);
                escolhida = validas.stream().filter(m -> (Double) m.get("taxa") >= melhor - 2)
                        .min(Comparator.comparingDouble(m -> m.get("esforcoPorColeta") == null ? Double.MAX_VALUE : (Double) m.get("esforcoPorColeta")))
                        .orElse(null);
            }
            for (var m : linhas) m.put("recomendada", m == escolhida);
            Map<String, Object> dm = new LinkedHashMap<>();
            dm.put("chave", d.chave());
            dm.put("rotulo", d.rotulo());
            dm.put("linhas", linhas);
            abordagens.add(dm);
            if (escolhida != null) {
                Map<String, Object> r = new LinkedHashMap<>();
                r.put("dimensao", d.rotulo());
                r.put("valor", escolhida.get("rotulo"));
                r.put("taxa", escolhida.get("taxa"));
                r.put("esforcoPorColeta", escolhida.get("esforcoPorColeta"));
                recomendacao.add(r);
            }
        }

        Map<String, Object> r = new LinkedHashMap<>();
        r.put("perfil", perfil.get(0));
        r.put("ordens", n(atual, "ordens"));
        r.put("abertas", n(atual, "abertas"));
        r.put("passaram", n(pass, "n"));
        r.put("passaramColetadas", n(pass, "c"));
        r.put("potencial", pct(n(pass, "c"), n(pass, "n")));
        r.put("tentativas", tentativas);
        r.put("abordagens", abordagens);
        r.put("recomendacao", recomendacao);
        r.put("regraRecomendacao", "Em cada dimensão, a abordagem com mais coleta entre as que têm " + minimo
                + " ordens ou mais. Diferença de até 2 pontos: fica a de menor esforço (visitas mais contatos por coleta).");
        r.put("regra", p10.regra(c));
        r.put("campos", List.of("SITUACAO_CLIENTE", "SITUACAO_AGENDAMENTO", "COMPLEMENTO", "BLOCO", "CLUSTER", "STATUS_COLETA_VIS1 a VIS_M3",
                "CANAL_RETENCAO", "QTDE_CONTATO_CLIENTE", "QTDE_TOT_VISITA", "COLETADO", "Aura: Data de envio"));
        r.put("fonte", "ordem_estado, ordem, perfil");
        r.put("amostraMinima", minimo);
        r.putAll(pontos.rodape(c));
        return r;
    }

    // ---------------------------------------------------------------- T10
    @GetMapping("/api/f2/parceiros")
    public Map<String, Object> parceiros(@RequestParam MultiValueMap<String, String> q) {
        var c = contexto(q);
        Map<String, Object> r = new LinkedHashMap<>();
        if (c.corte() != null) {
            var s = p9.scorecard(c);
            r.put("periodo", s.periodo());
            r.put("linhas", s.linhas());
            r.put("destaques", s.destaques());
            r.put("limiar", s.limiar());
            r.put("amostraMinima", s.minimo());
            r.put("diasIsc", s.dias());
            r.put("regra", p9.regra(c));
        }
        r.put("parametros", repo.parametros(9));
        r.put("campos", repo.campos(9));
        r.put("fonte", p9.fonte());
        r.putAll(pontos.rodape(c));
        return r;
    }

    // ---------------------------------------------------------------- T11
    @GetMapping("/api/f3/painel")
    public Map<String, Object> f3(@RequestParam MultiValueMap<String, String> q) {
        var c = contexto(q);
        var f = FiltroSql.completo(c.filtros(), "a");
        var faixas = new ArrayList<Map<String, Object>>();
        Map<String, long[]> por = new HashMap<>();
        jdbc.query("select faixa_idade, sum(ordens) o, sum(ordens - coletadas) ab from agg_ordem a where " + f.where() + " group by 1",
                f.params(), rs -> { por.put(rs.getString(1), new long[]{rs.getLong(2), rs.getLong(3)}); });
        long abertas = por.values().stream().mapToLong(v -> v[1]).sum();
        for (String[] fx : new String[][]{{"0-6", "0 a 6 meses", "Regular"}, {"7-12", "7 a 12 meses", "Backlog"},
                {"13-24", "13 a 24 meses", "Bloqueio"}, {"25+", "25 meses ou mais", "Encerramento"}}) {
            long[] v = por.getOrDefault(fx[0], new long[2]);
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("faixa", fx[0]);
            m.put("rotulo", fx[1]);
            m.put("fase", fx[2]);
            m.put("ordens", v[0]);
            m.put("abertas", v[1]);
            m.put("parte", pct(v[1], abertas));
            faixas.add(m);
        }
        Map<String, Object> r = new LinkedHashMap<>();
        r.put("abertas", abertas);
        r.put("faixas", faixas);
        r.put("faixasRegra", "Ordens sem coleta (COLETADO diferente de SIM) pela idade em meses entre DATA_DESCONEXAO e a data de corte.");
        r.put("faixasCampos", List.of("DATA_DESCONEXAO", "COLETADO"));
        if (c.corte() != null) {
            long[] mes = p11.mesDoCorte(c);
            Map<String, Object> fm = new LinkedHashMap<>();
            fm.put("mes", c.corte().withDayOfMonth(1));
            fm.put("desconectadas", mes[0]);
            fm.put("coletadas", mes[1]);
            fm.put("abertas", mes[0] - mes[1]);
            var safras = new ArrayList<Map<String, Object>>();
            for (var s : p11.porSafra(c, 6)) {
                Map<String, Object> m = new LinkedHashMap<>(s);
                m.put("taxa", pct(n(s, "fecharam"), n(s, "ordens")));
                safras.add(m);
            }
            fm.put("safras", safras);
            fm.put("regra", p11.regra(c));
            fm.put("campos", List.of("DATA_DESCONEXAO", "DATA_COLETA", "COLETADO"));
            r.put("fechamento", fm);
        }
        r.put("pontos", pontos.cartoes(3, c));
        r.put("fonte", "agg_ordem, agg_p11_fechamento (ordem)");
        r.putAll(pontos.rodape(c));
        return r;
    }
}
