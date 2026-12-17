package br.com.eng.recupera.ponto;

import br.com.eng.recupera.agente.AgenteService;
import br.com.eng.recupera.base.BaseService;
import br.com.eng.recupera.base.CargaService;
import br.com.eng.recupera.filtro.FiltroParams;
import br.com.eng.recupera.importacao.Layout;
import br.com.eng.recupera.importacao.Progresso;
import br.com.eng.recupera.painel.PainelController;
import br.com.eng.recupera.parametro.RegraService;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.testcontainers.service.connection.ServiceConnection;
import org.springframework.core.io.ClassPathResource;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.testcontainers.containers.PostgreSQLContainer;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;

import java.security.Principal;
import java.time.LocalDate;
import java.util.*;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Resto da onda 5 sobre a base ficticia: pontos 2, 3, 7, 8 e 13 e o painel da Frente 1 (T3). Cada lista e conferida contra
 * a regra refeita em Java sobre as linhas cruas; os padroes plantados no doc 13 tem de aparecer. Precisa de Docker.
 */
@SpringBootTest(properties = "spring.ai.ollama.base-url=http://localhost:1")
@Testcontainers
class OndaCincoPontosIT {
    @Container @ServiceConnection
    static PostgreSQLContainer<?> pg = new PostgreSQLContainer<>("postgres:16-alpine");

    static final Map<Layout, String> ARQUIVOS = Map.of(Layout.ORDEM, "base_por_ordem.csv", Layout.EVENTOS, "eventos.csv",
            Layout.AURA, "aura.csv", Layout.CERCA, "cerca.csv");
    static final Principal QUEM = () -> "teste";

    @Autowired CargaService carga;
    @Autowired BaseService base;
    @Autowired PontoService pontos;
    @Autowired Ponto02 p2;
    @Autowired Ponto03 p3;
    @Autowired Ponto07 p7;
    @Autowired Ponto08 p8;
    @Autowired Ponto13 p13;
    @Autowired PainelController painel;
    @Autowired RegraService regras;
    @Autowired AgenteService agente;
    @Autowired JdbcTemplate jdbc;
    @Autowired ObjectMapper json;

    @BeforeEach
    void carregarBaseFicticia() throws Exception {
        if (!base.temOrdens()) {
            for (Layout l : Layout.values()) {
                var r = new ClassPathResource("base_ficticia/" + ARQUIVOS.get(l));
                try (var in = r.getInputStream()) {
                    carga.executar(l, ARQUIVOS.get(l), null, in, true, null, "teste", Progresso.NENHUM);
                }
                if (l == Layout.ORDEM) jdbc.update("update parceiro set tipo = 'ESPECIALIZADO', tipo_origem = 'INFORMADO_VIVO' where nome_normalizado in ('RL', 'TOTAL EXPRESS')");
            }
        }
    }

    static MultiValueMap<String, String> q(String... kv) {
        MultiValueMap<String, String> q = new LinkedMultiValueMap<>();
        for (int i = 0; i < kv.length; i += 2) q.add(kv[i], kv[i + 1]);
        return q;
    }

    AnalisePonto.Contexto ctx(MultiValueMap<String, String> q) {
        return new AnalisePonto.Contexto(FiltroParams.de(q), q, base.dataCorte());
    }

    static long n(Object v) { return ((Number) v).longValue(); }

    Set<String> lista(AnalisePonto p) { return new HashSet<>(pontos.ordensDaLista(p, ctx(q()))); }

    record Ordem(long id, String bi, boolean coletado, LocalDate coleta, String canal, String agendamento, String domicilio,
                 int visitas, int contatos, int contatosAura, Integer coletadaNa, int idade, String cluster, LocalDate desconexao) {}

    List<Ordem> ordens() {
        return jdbc.query("""
            select id, ordem_id_bi, coletado, data_coleta, canal_retencao, situacao_agendamento, tipo_domicilio, coalesce(qtde_tot_visita, 0) v,
                   coalesce(qtde_contato_cliente, 0) c, contatos_aura, coletada_na, idade_meses, cluster, data_desconexao from ordem""",
                (rs, i) -> new Ordem(rs.getLong("id"), rs.getString("ordem_id_bi"), rs.getBoolean("coletado"),
                        rs.getDate("data_coleta") == null ? null : rs.getDate("data_coleta").toLocalDate(), rs.getString("canal_retencao"),
                        rs.getString("situacao_agendamento"), rs.getString("tipo_domicilio"), rs.getInt("v"), rs.getInt("c"),
                        rs.getInt("contatos_aura"), (Integer) rs.getObject("coletada_na"), rs.getInt("idade_meses"), rs.getString("cluster"),
                        rs.getDate("data_desconexao").toLocalDate()));
    }

    // ---------------------------------------------------------------- ponto 2

    @Test
    void listaDoPonto2BateComAsMarcasDaAuraENaoExpoeContato() throws Exception {
        Set<String> respondeu = new HashSet<>(jdbc.queryForList("select texto_origem from de_para_status_aura where respondeu", String.class));
        Map<Long, boolean[]> aura = new HashMap<>();   // 0 disparo, 1 email, 2 respondeu
        jdbc.query("select ordem_id, tem_email, status_chave from contato_aura", rs -> {
            var a = aura.computeIfAbsent(rs.getLong("ordem_id"), k -> new boolean[3]);
            a[0] = true;
            a[1] |= rs.getBoolean("tem_email");
            a[2] |= respondeu.contains(rs.getString("status_chave"));
        });
        var esperada = new HashSet<String>();
        for (var o : ordens()) {
            var a = aura.get(o.id());
            if (!o.coletado() && a != null && a[0] && a[1] && !a[2]) esperada.add(o.bi());
        }
        assertFalse(esperada.isEmpty());
        assertEquals(esperada, lista(p2));
        // os dois grupos da lista somam a lista
        long inv = pontos.contar(p2, ctx(q("grupo", Ponto02.TELEFONE_INVALIDO)));
        long sem = pontos.contar(p2, ctx(q("grupo", Ponto02.SEM_RESPOSTA)));
        assertEquals(esperada.size(), inv + sem);

        // nenhum e-mail ou telefone da Aura sai na analise nem na lista (CLAUDE.md, regra 1)
        String saida = json.writeValueAsString(pontos.analise(2, ctx(q()))) + json.writeValueAsString(pontos.linhas(p2, ctx(q()), 0, 200));
        assertFalse(saida.contains("@"), "nenhum e-mail na saída");
        for (String tel : jdbc.queryForList("select telefone from contato_aura where telefone is not null and length(telefone) >= 8 limit 50", String.class))
            assertFalse(saida.contains(tel), "nenhum telefone na saída");
        // a tela nao afirma que o e-mail nunca foi usado: so a ressalva do ponto fala nisso, e para negar
        assertFalse(saida.replace("Não é possível afirmar que o e-mail nunca foi usado", "").contains("nunca foi usado"));
        assertTrue(saida.contains("nenhum envio de e-mail registrado na base"));
    }

    // ---------------------------------------------------------------- ponto 3

    @Test
    void listaDoPonto3EFaixasDeDiasSeguemOParametro() {
        Set<Long> comJornada = new HashSet<>(jdbc.queryForList(
                "select distinct ordem_id from evento where categoria = 'JORNADA' and duplicado_de is null and ordem_id is not null", Long.class));
        var esperada = new HashSet<String>();
        for (var o : ordens())
            if (!o.coletado() && !"AGENDADO".equals(o.agendamento()) && o.contatos() == 0 && o.contatosAura() == 0 && !comJornada.contains(o.id()))
                esperada.add(o.bi());
        assertFalse(esperada.isEmpty());
        assertEquals(esperada, lista(p3));

        // o quadro dos inadimplentes soma os inadimplentes do recorte; mudar as faixas muda o quadro
        var quadros = p3.quadros(ctx(q()));
        long inad = jdbc.queryForObject("select count(*) from ordem where situacao_cliente = 'INADIMPLENTE'", Long.class);
        assertEquals(inad, quadros.get(0).linhas().stream().mapToLong(l -> n(l.valores().get("ordens"))).sum());
        assertEquals(4, quadros.get(0).linhas().size(), "três faixas de 3,9 e a linha sem contato");
        try {
            regras.gravar(new RegraService.Mudanca("PARAMETRO", "P3_FAIXAS_DIAS", null, "3,9,20", null, null, null, null, null, "teste"), QUEM.getName());
            assertEquals(5, p3.quadros(ctx(q())).get(0).linhas().size());
        } finally {
            regras.gravar(new RegraService.Mudanca("PARAMETRO", "P3_FAIXAS_DIAS", null, "3,9", null, null, null, null, null, "teste"), QUEM.getName());
        }
        // docs/13: abordar com 10 dias ou mais reduz a coleta na primeira visita
        var linhas = quadros.get(0).linhas();
        double cedo = ((Number) linhas.get(0).valores().get("taxa1")).doubleValue();
        double tarde = ((Number) linhas.get(2).valores().get("taxa1")).doubleValue();
        assertTrue(cedo > tarde, "coleta na 1ª visita cai quando o primeiro contato demora");
    }

    // ---------------------------------------------------------------- ponto 7

    @Test
    void listaDoPonto7EOPadraoDoApartamento() {
        var esperada = new HashSet<String>();
        long apPap = 0, apPapCol = 0, casaPap = 0, casaPapCol = 0, ap = 0, apLoja = 0, casa = 0, casaLoja = 0;
        for (var o : ordens()) {
            String dom = o.domicilio() == null ? "INDEFINIDO" : o.domicilio();
            boolean pap = o.canal() == null || "PAP".equals(o.canal());
            int insucessos = o.visitas() - (o.coletadaNa() != null ? 1 : 0);
            if (!o.coletado() && "APARTAMENTO".equals(dom) && pap && insucessos >= 1) esperada.add(o.bi());
            boolean outra = "LOJA".equals(o.canal()) || "CORREIOS".equals(o.canal());
            if ("APARTAMENTO".equals(dom)) { ap++; if (outra) apLoja++; if (pap) { apPap++; if (o.coletado()) apPapCol++; } }
            if ("CASA".equals(dom)) { casa++; if (outra) casaLoja++; if (pap) { casaPap++; if (o.coletado()) casaPapCol++; } }
        }
        assertEquals(esperada, lista(p7));
        // docs/13: apartamento coleta menos na visita e escolhe loja com mais frequencia
        assertTrue(apPapCol * casaPap < casaPapCol * apPap);
        assertTrue(apLoja * casa > casaLoja * ap);
        assertTrue(p7.cartao(ctx(q()), esperada.size()).nota().contains("dos apartamentos escolheram loja ou Correios"));
    }

    // ---------------------------------------------------------------- ponto 8

    record Visita(long ordem, int numero, long parceiro, boolean sucesso, LocalDate data) {}

    @Test
    void gruposEListaDoPonto8BatemComAContaAParte() {
        int janela = jdbc.queryForObject("select param_num('JANELA_REGULAR_MESES')::int", Integer.class);
        int minimo = jdbc.queryForObject("select param_num('AMOSTRA_MINIMA')::int", Integer.class);
        Set<Long> especializados = new HashSet<>(jdbc.queryForList("select id from parceiro where tipo = 'ESPECIALIZADO'", Long.class));
        var ordens = new HashMap<Long, Ordem>();
        ordens().forEach(o -> ordens.put(o.id(), o));
        var regulares = new ArrayList<Visita>();
        jdbc.query("select ordem_id, numero, parceiro_id, sucesso, data from tentativa where fonte = 'BI' and parceiro_id is not null", rs -> {
            if (!especializados.contains(rs.getLong("parceiro_id")))
                regulares.add(new Visita(rs.getLong("ordem_id"), rs.getInt("numero"), rs.getLong("parceiro_id"), rs.getBoolean("sucesso"),
                        rs.getDate("data") == null ? null : rs.getDate("data").toLocalDate()));
        });
        // coleta por visita de cada parceiro no cluster, e a mediana dos parceiros com amostra minima
        Map<String, long[]> taxa = new HashMap<>();
        for (var v : regulares) {
            var a = taxa.computeIfAbsent(ordens.get(v.ordem()).cluster() + "|" + v.parceiro(), k -> new long[2]);
            a[0]++;
            if (v.sucesso()) a[1]++;
        }
        Map<String, List<Double>> porCluster = new HashMap<>();
        taxa.forEach((k, a) -> { if (a[0] >= minimo) porCluster.computeIfAbsent(k.substring(0, k.lastIndexOf('|')), x -> new ArrayList<>()).add((double) a[1] / a[0]); });
        Map<String, Double> mediana = new HashMap<>();
        porCluster.forEach((cl, l) -> {
            Collections.sort(l);
            int m = l.size();
            mediana.put(cl, m % 2 == 1 ? l.get(m / 2) : (l.get(m / 2 - 1) + l.get(m / 2)) / 2);
        });

        Map<Long, List<Visita>> porOrdem = new HashMap<>();
        for (var v : regulares) {
            var o = ordens.get(v.ordem());
            if (v.data() != null && v.data().isBefore(o.desconexao().plusMonths(janela + 1))) porOrdem.computeIfAbsent(v.ordem(), k -> new ArrayList<>()).add(v);
        }
        Map<String, long[]> grupos = new HashMap<>();   // ordens, coletadas
        var esperada = new HashSet<String>();
        porOrdem.forEach((id, vs) -> {
            vs.sort(Comparator.comparingInt(Visita::numero));
            if (vs.size() < 2 || vs.get(0).numero() != 1) return;
            long p1 = vs.get(0).parceiro();
            Integer muda = vs.stream().filter(v -> v.parceiro() != p1).map(Visita::numero).findFirst().orElse(null);
            boolean coletou = vs.stream().anyMatch(Visita::sucesso);
            String g = muda == null ? "NAO_MUDOU" : muda == 2 ? "NA_2" : muda == 3 ? "NA_3" : "DEPOIS";
            var a = grupos.computeIfAbsent(g, k -> new long[2]);
            a[0]++;
            if (coletou) a[1]++;
            var o = ordens.get(id);
            var t = taxa.get(o.cluster() + "|" + p1);
            Double med = mediana.get(o.cluster());
            if (muda == null && !coletou && !o.coletado() && o.idade() <= janela && t != null && t[0] >= minimo && med != null
                    && (double) t[1] / t[0] < med) esperada.add(o.bi());
        });
        var r = p8.porGrupo(ctx(q()), false);
        for (String g : Ponto08.GRUPOS) {
            var m = r.stream().filter(x -> g.equals(x.get("grupo"))).findFirst().orElseThrow();
            assertEquals(grupos.get(g)[0], n(m.get("n")), "ordens do grupo " + g);
            assertEquals(grupos.get(g)[1], n(m.get("col")), "coletadas do grupo " + g);
        }
        // docs/13: realocar na 2a tentativa rende mais do que depois
        long[] a2 = grupos.get("NA_2"), a3 = grupos.get("NA_3");
        assertTrue(a2[1] * a3[0] > a3[1] * a2[0]);
        assertFalse(esperada.isEmpty());
        assertEquals(esperada, lista(p8));
    }

    // ---------------------------------------------------------------- ponto 13

    @Test
    void ponto13BateComOChecklistEMostraOBlocoSemLog() {
        var lista = lista(p13);
        var pendentes = new HashSet<>(jdbc.queryForList("select ordem_id_bi from ordem where erro_despacho_pendente and not coletado", String.class));
        assertFalse(lista.isEmpty());
        assertEquals(pendentes, lista, "mesma regra da coluna usada no checklist do ponto 15");
        assertNull(p13.aguardando(ctx(q())));
        // docs/13: cerca de 4% com erro, mais de um quarto sem redespacho
        var e = p13.erros(ctx(q()));
        long com = e.stream().mapToLong(m -> n(m.get("n"))).sum();
        long sem = e.stream().filter(m -> n(m.get("dias")) < 0).mapToLong(m -> n(m.get("n"))).sum();
        long total = jdbc.queryForObject("select count(*) from ordem", Long.class);
        assertTrue(com * 100 >= total * 3 && com * 100 <= total * 5, "perto de 4% das ordens com erro");
        assertTrue(sem * 4 > com, "mais de um quarto sem redespacho");

        var ids = jdbc.queryForList("select id from evento where categoria = 'DESPACHO'", Long.class);
        try {
            jdbc.update("update evento set categoria = 'OUTRO' where categoria = 'DESPACHO'");
            assertNotNull(p13.aguardando(ctx(q())), "sem despacho no log, bloco cinza no lugar da análise");
            assertTrue(p13.quadros(ctx(q())).isEmpty());
        } finally {
            jdbc.update("update evento set categoria = 'DESPACHO' where id = any(?)", (Object) ids.toArray(Long[]::new));
        }
        assertNull(p13.aguardando(ctx(q())));
    }

    // ---------------------------------------------------------------- T3 e agente

    @Test
    @SuppressWarnings("unchecked")
    void painelDaFrente1TemOsQuatroNumerosEOsCincoPontosProntos() {
        String cluster = jdbc.queryForObject("select cluster from ordem group by 1 order by count(*) desc limit 1", String.class);
        for (var q : List.of(q(), q("cluster", cluster))) {
            var m = painel.f1(q);
            var numeros = (List<Map<String, Object>>) m.get("numeros");
            assertEquals(4, numeros.size());
            long ordens = q.isEmpty() ? jdbc.queryForObject("select count(*) from ordem", Long.class)
                    : jdbc.queryForObject("select count(*) from ordem where cluster = ?", Long.class, cluster);
            assertEquals(ordens, n(numeros.get(0).get("valor")));
            var cartoes = (List<Map<String, Object>>) m.get("pontos");
            assertEquals(List.of(1, 2, 3, 4, 5), cartoes.stream().map(c -> ((Number) c.get("numero")).intValue()).toList());
            for (var c : cartoes) {
                assertEquals(true, c.get("pronto"), "ponto " + c.get("numero"));
                assertEquals(pontos.contar(pontos.analise(((Number) c.get("numero")).intValue()), ctx(q)), n(c.get("lista")),
                        "o cartão respeita o filtro");
            }
        }
    }

    @Test
    void agenteResumeOsNovosPontos() {
        Map<String, String> perguntas = new LinkedHashMap<>();
        perguntas.put("Quantas ordens estão travadas por erro de despacho?", "Ponto 13");
        perguntas.put("O que os apartamentos mostram?", "Ponto 07");
        perguntas.put("Vale a pena a realocação mais cedo?", "Ponto 08");
        perguntas.put("Quantas têm telefone inválido e e-mail?", "Ponto 02");
        perguntas.put("Quanto tempo até o primeiro contato?", "Ponto 03");
        perguntas.forEach((p, ponto) -> {
            var r = agente.perguntar(1, p, q());
            assertEquals("RESUMO_PONTO", r.get("intencao"), p);
            assertTrue(((String) r.get("resposta")).startsWith(ponto), p + " -> " + r.get("resposta"));
            assertFalse(((String) r.get("resposta")).contains("—"));
        });
    }
}
