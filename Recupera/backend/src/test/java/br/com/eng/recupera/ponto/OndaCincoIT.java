package br.com.eng.recupera.ponto;

import br.com.eng.recupera.agente.AgenteService;
import br.com.eng.recupera.base.BaseService;
import br.com.eng.recupera.base.CargaService;
import br.com.eng.recupera.base.RecusaCarga;
import br.com.eng.recupera.filtro.FiltroParams;
import br.com.eng.recupera.importacao.Layout;
import br.com.eng.recupera.importacao.Progresso;
import br.com.eng.recupera.lote.LoteController;
import br.com.eng.recupera.lote.LoteService;
import br.com.eng.recupera.lote.MedidaService;
import br.com.eng.recupera.parametro.RegraService;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.testcontainers.service.connection.ServiceConnection;
import org.springframework.core.io.ClassPathResource;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.testcontainers.containers.PostgreSQLContainer;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;

import java.math.BigDecimal;
import java.security.Principal;
import java.sql.Timestamp;
import java.time.LocalDate;
import java.util.*;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Regua (ponto 12), curva (ponto 14) e medida (T15) sobre a base ficticia. As listas dos pontos sao conferidas contra a
 * mesma regra refeita em Java, a partir das linhas cruas; o aceite de T11 (mudar REGUA_X_MESES muda a lista) e o de T15
 * (sem simulacao com base real) sao testados direto. Precisa de Docker.
 */
@SpringBootTest(properties = "spring.ai.ollama.base-url=http://localhost:1")
@Testcontainers
class OndaCincoIT {
    @Container @ServiceConnection
    static PostgreSQLContainer<?> pg = new PostgreSQLContainer<>("postgres:16-alpine");

    static final Map<Layout, String> ARQUIVOS = Map.of(Layout.ORDEM, "base_por_ordem.csv", Layout.EVENTOS, "eventos.csv",
            Layout.AURA, "aura.csv", Layout.CERCA, "cerca.csv");
    static final Principal QUEM = () -> "teste";

    @Autowired CargaService carga;
    @Autowired BaseService base;
    @Autowired PontoService pontos;
    @Autowired Ponto12 p12;
    @Autowired Ponto14 p14;
    @Autowired ReguaController regua;
    @Autowired LoteController loteController;
    @Autowired MedidaService medida;
    @Autowired RegraService regras;
    @Autowired AgenteService agente;
    @Autowired JdbcTemplate jdbc;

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

    int param(String chave) { return jdbc.queryForObject("select param_num(?)::int", Integer.class, chave); }

    // ---------------------------------------------------------------- ponto 12, refeito em Java

    record Ordem(long id, String bi, String perfil, int visitas, LocalDate desconexao, boolean coletado, LocalDate coleta,
                 String canal, int idade) {
        boolean emVisita() { return canal == null || "PAP".equals(canal); }
    }

    record Visita(int numero, LocalDate data) {}

    List<Ordem> ordens() {
        return jdbc.query("""
            select o.id, o.ordem_id_bi, perfil_codigo(o.situacao_cliente, o.situacao_agendamento, o.tipo_domicilio, o.regiao, 'NENHUM') cod,
                   coalesce(o.qtde_tot_visita, 0) v, o.data_desconexao, o.coletado, o.data_coleta, o.canal_retencao, o.idade_meses
            from ordem o""", (rs, i) -> new Ordem(rs.getLong("id"), rs.getString("ordem_id_bi"),
                rs.getString("cod").substring(0, rs.getString("cod").lastIndexOf('-')), rs.getInt("v"),
                rs.getDate("data_desconexao").toLocalDate(), rs.getBoolean("coletado"),
                rs.getDate("data_coleta") == null ? null : rs.getDate("data_coleta").toLocalDate(), rs.getString("canal_retencao"),
                rs.getInt("idade_meses")));
    }

    Map<Long, List<Visita>> visitas() {
        Map<Long, List<Visita>> m = new HashMap<>();
        jdbc.query("select ordem_id, numero, data from tentativa where fonte = 'BI'", rs -> {
            m.computeIfAbsent(rs.getLong("ordem_id"), k -> new ArrayList<>())
                    .add(new Visita(rs.getInt("numero"), rs.getDate("data") == null ? null : rs.getDate("data").toLocalDate()));
        });
        return m;
    }

    /** percentile_disc(0.5): o menor valor com metade ou mais das ordens ate ele. */
    static int mediana(List<Integer> v) {
        var s = new ArrayList<>(v);
        Collections.sort(s);
        return s.get((int) Math.ceil(s.size() * 0.5) - 1);
    }

    /** Referencia de cada perfil da regua (mediana do perfil, ou a geral com amostra pequena), contada a parte. */
    Map<String, Integer> referencias(List<Ordem> ordens) {
        int janela = param("JANELA_REGULAR_MESES"), minimo = param("AMOSTRA_MINIMA");
        var vis = visitas();
        Map<String, List<Integer>> porPerfil = new HashMap<>();
        var todas = new ArrayList<Integer>();
        for (var o : ordens) {
            LocalDate fim = o.desconexao().plusMonths(janela + 1);
            if (!o.emVisita() || o.idade() <= janela) continue;
            if (o.coletado() && (o.coleta() == null || o.coleta().isBefore(fim))) continue;
            var vs = vis.getOrDefault(o.id(), List.of());
            int vj;
            if (vs.isEmpty()) vj = 0;
            else {
                var ultima = vs.stream().max(Comparator.comparingInt(Visita::numero)).orElseThrow();
                if (ultima.data() != null && ultima.data().isBefore(fim)) vj = o.visitas();
                else vj = (int) vs.stream().filter(v -> v.numero() <= 3 && v.data() != null && v.data().isBefore(fim)).count();
            }
            porPerfil.computeIfAbsent(o.perfil(), k -> new ArrayList<>()).add(vj);
            todas.add(vj);
        }
        int geral = mediana(todas);
        Map<String, Integer> ref = new HashMap<>();
        for (var o : ordens) {
            var l = porPerfil.get(o.perfil());
            ref.put(o.perfil(), l != null && l.size() >= minimo ? mediana(l) : geral);
        }
        return ref;
    }

    Set<String> listaEsperada12(int x) {
        int janela = param("JANELA_REGULAR_MESES");
        var ordens = ordens();
        var ref = referencias(ordens);
        var r = new HashSet<String>();
        for (var o : ordens)
            if (!o.coletado() && o.emVisita() && o.idade() >= x && o.idade() <= janela && o.visitas() < ref.get(o.perfil())) r.add(o.bi());
        return r;
    }

    @Test
    void listaDoPonto12BateComARegraRefeitaAParte() {
        var lista = new HashSet<>(pontos.ordensDaLista(p12, ctx(q())));
        assertFalse(lista.isEmpty(), "a base ficticia planta ordens tentadas menos que as parecidas");
        assertEquals(listaEsperada12(param("REGUA_X_MESES")), lista);
        // toda ordem da lista explica o motivo com a referencia do perfil
        for (var l : pontos.linhas(p12, ctx(q()), 0, 10)) {
            String m = (String) l.get("motivo");
            assertTrue(m.contains("janela regular"), m);
            assertFalse(m.contains("—"), "sem traço longo");
        }
    }

    @Test
    void mudarReguaXMesesMudaAListaDoPonto12() {
        int antes = param("REGUA_X_MESES");
        long com5 = pontos.contar(p12, ctx(q()));
        try {
            regras.gravar(new RegraService.Mudanca("PARAMETRO", "REGUA_X_MESES", new BigDecimal(antes - 1), null, null, null, null, null, null, "teste"), QUEM.getName());
            long com4 = pontos.contar(p12, ctx(q()));
            assertTrue(com4 > com5, "com X menor, mais ordens entram na régua");
            assertEquals(listaEsperada12(antes - 1), new HashSet<>(pontos.ordensDaLista(p12, ctx(q()))));
        } finally {
            regras.gravar(new RegraService.Mudanca("PARAMETRO", "REGUA_X_MESES", new BigDecimal(antes), null, null, null, null, null, null, "teste"), QUEM.getName());
        }
        assertEquals(com5, pontos.contar(p12, ctx(q())));
    }

    @Test
    @SuppressWarnings("unchecked")
    void telaDaReguaBateComAListaDoPonto() {
        String cluster = jdbc.queryForObject("select cluster from ordem group by 1 order by count(*) desc limit 1", String.class);
        for (var q : List.of(q(), q("cluster", cluster))) {
            var m = regua.regua(q);
            var c = ctx(q);
            long lista = pontos.contar(p12, c);
            assertEquals(lista, n(m.get("lista")));
            var perfis = (List<Map<String, Object>>) m.get("perfis");
            assertEquals(lista, perfis.stream().mapToLong(p -> n(p.get("abaixo"))).sum(), "os perfis somam a lista");
            assertEquals(n(m.get("abertasRegua")), perfis.stream().mapToLong(p -> n(p.get("totalAbertas"))).sum());
            var cg = new LinkedMultiValueMap<>(q);
            cg.add("grupo", Ponto12.ULTIMO_MES);
            assertEquals(pontos.contar(p12, ctx(cg)), n(m.get("ultimoMes")));
            var cs = new LinkedMultiValueMap<>(q);
            cs.add("grupo", Ponto12.SEM_TENTATIVA);
            assertEquals(pontos.contar(p12, ctx(cs)), n(m.get("semTentativa")));
        }
        // a referencia vem da base inteira: o filtro nao muda a mediana de um perfil
        var semFiltro = (List<Map<String, Object>>) regua.regua(q()).get("perfis");
        var comFiltro = (List<Map<String, Object>>) regua.regua(q("cluster", cluster)).get("perfis");
        for (var p : comFiltro) {
            var mesmo = semFiltro.stream().filter(s -> s.get("codigo").equals(p.get("codigo"))).findFirst().orElseThrow();
            assertEquals(mesmo.get("referenciaUsada"), p.get("referenciaUsada"));
        }
    }

    @Test
    void coletaPorTentativaBateComAsVisitasDaBase() {
        var curva = p12.curva(ctx(q()));
        for (int k = 1; k <= 3; k++) {
            var linha = Ponto12.de(curva, "k", k);
            assertEquals(jdbc.queryForObject("select count(*) from tentativa where fonte = 'BI' and numero = ?", Long.class, k), n(linha.get("visitas")));
            assertEquals(jdbc.queryForObject("select count(*) from tentativa where fonte = 'BI' and numero = ? and sucesso", Long.class, k),
                    n(linha.get("coletas")));
        }
    }

    // ---------------------------------------------------------------- ponto 14

    @Test
    void transicaoAoEspecializadoBateComAContaAParteEMostraOPadraoPlantado() {
        Map<Long, Integer> primeira = new HashMap<>();
        Map<Long, LocalDate> data = new HashMap<>();
        jdbc.query("""
            select t.ordem_id, t.numero, t.data from tentativa t join parceiro p on p.id = t.parceiro_id
            where t.fonte = 'BI' and p.tipo = 'ESPECIALIZADO' order by t.ordem_id, t.numero""", rs -> {
            long id = rs.getLong("ordem_id");
            if (!primeira.containsKey(id)) { primeira.put(id, rs.getInt("numero")); data.put(id, rs.getDate("data").toLocalDate()); }
        });
        long[] ordens = new long[4], coletadas = new long[4];
        for (var o : ordens()) {
            Integer t = primeira.get(o.id());
            if (t == null) continue;
            int k = Math.min(t - 1, 3);
            ordens[k]++;
            if (o.coletado() && (o.coleta() == null || !o.coleta().isBefore(data.get(o.id())))) coletadas[k]++;
        }
        var tr = p14.transicao(ctx(q()));
        for (int k = 0; k <= 3; k++) {
            var linha = Ponto12.de(tr, "antes", k);
            assertEquals(ordens[k], linha == null ? 0 : n(linha.get("ordens")), "ordens com " + k + " tentativas antes");
            assertEquals(coletadas[k], linha == null ? 0 : n(linha.get("coletadas")), "coletadas depois com " + k + " tentativas antes");
        }
        // docs/13: o especializado coleta mais quando a ordem chega com poucas tentativas no regular
        assertTrue(coletadas[1] * ordens[3] > coletadas[3] * ordens[1], "coleta com 1 tentativa antes maior que com 3 ou mais");
    }

    @Test
    void listaDoPonto14TemSoOUltimoMesDaJanelaComMenosTentativasQueAReferencia() {
        int janela = param("JANELA_REGULAR_MESES"), nv = param("REGUA_N_VISITAS");
        var lista = new HashSet<>(pontos.ordensDaLista(p14, ctx(q())));
        assertFalse(lista.isEmpty());
        var esperada = new HashSet<String>();
        for (var o : ordens()) if (!o.coletado() && o.emVisita() && o.idade() == janela && o.visitas() < nv) esperada.add(o.bi());
        assertEquals(esperada, lista);
        for (var l : pontos.linhas(p14, ctx(q()), 0, 5)) assertTrue(((String) l.get("motivo")).contains("janela regular termina em"));
    }

    @Test
    @SuppressWarnings("unchecked")
    void semOTipoDoParceiroAAnaliseDaTransicaoMostraOBlocoDeAusencia() {
        assertNull(p14.aguardando(ctx(q())));
        assertEquals("FICTICIA", regua.curva(q()).get("origemTipo"));
        long lista = pontos.contar(p14, ctx(q()));
        try {
            jdbc.update("update parceiro set tipo = 'REGULAR', tipo_origem = 'PRELIMINAR' where tipo = 'ESPECIALIZADO'");
            var c = ctx(q());
            assertNotNull(p14.aguardando(c), "sem de-para, bloco cinza no lugar da análise");
            assertTrue(p14.quadros(c).isEmpty());
            var m = regua.curva(q());
            assertEquals(false, m.get("dePara"));
            assertNull(m.get("transicao"), "nenhum número de transição inventado");
            assertEquals(lista, n(m.get("lista")), "a lista não depende do tipo");
            var analise = pontos.analise(14, c);
            assertNotNull(analise.get("aguardando"));
            assertTrue(((List<Object>) analise.get("quadros")).isEmpty());
        } finally {
            jdbc.update("update parceiro set tipo = 'ESPECIALIZADO', tipo_origem = 'INFORMADO_VIVO' where nome_normalizado in ('RL', 'TOTAL EXPRESS')");
        }
        assertNull(p14.aguardando(ctx(q())));
    }

    // ---------------------------------------------------------------- medida (T15)

    @SuppressWarnings("unchecked")
    Map<String, Object> loteNaMedida(long lote) {
        return ((List<Map<String, Object>>) medida.medida().get("lotes")).stream().filter(l -> n(l.get("lote")) == lote).findFirst().orElse(null);
    }

    @Test
    @SuppressWarnings("unchecked")
    void medidaAguardaAProximaCargaESimulaSoComBaseFicticia() {
        var r = loteController.registrar(12, q(), new LoteService.Pedido(null, true, true, "piloto da régua"), QUEM);
        long lote = n(r.get("lote"));
        var l = loteNaMedida(lote);
        assertNotNull(l, "lote com piloto aparece na medida");
        assertEquals("AGUARDANDO", l.get("situacao"));
        assertNull(l.get("comparacao"), "sem carga posterior, nenhuma comparação");
        assertEquals(n(r.get("ordens")), n(l.get("acao")) + n(l.get("controle")));
        assertEquals(true, medida.medida().get("simulavel"));

        var s = medida.simular(lote);
        assertEquals("SIMULADO", s.get("situacao"));
        var comp = (Map<String, Object>) s.get("comparacao");
        assertEquals(true, comp.get("simulado"));
        var acao = (Map<String, Object>) comp.get("acao");
        var controle = (Map<String, Object>) comp.get("controle");
        assertEquals(n(l.get("acao")), n(acao.get("ordens")));
        assertEquals(n(l.get("controle")), n(controle.get("ordens")));
        // a mesma semente da o mesmo desfecho
        var de_novo = (Map<String, Object>) medida.simular(lote).get("comparacao");
        assertEquals(acao.get("coletadas"), ((Map<String, Object>) de_novo.get("acao")).get("coletadas"));
        assertEquals(controle.get("coletadas"), ((Map<String, Object>) de_novo.get("controle")).get("coletadas"));
        assertEquals(MedidaService.ROTULO_SIMULADO, medida.medida().get("rotuloSimulado"));
        assertEquals("AGUARDANDO", medida.desfazer(lote).get("situacao"));

        // lote sem piloto: sem grupo de controle, nada a simular
        var sem = loteController.registrar(14, q(), new LoteService.Pedido(null, true, false, "sem piloto"), QUEM);
        var e = assertThrows(RecusaCarga.class, () -> medida.simular(n(sem.get("lote"))));
        assertEquals(HttpStatus.CONFLICT, e.status());
        assertNull(loteNaMedida(n(sem.get("lote"))));

        // base real: o botao nao existe e a API recusa
        try {
            jdbc.update("update carga set sintetica = false");
            assertEquals(false, medida.medida().get("simulavel"));
            var real = assertThrows(RecusaCarga.class, () -> medida.simular(lote));
            assertEquals(HttpStatus.CONFLICT, real.status());
        } finally {
            jdbc.update("update carga set sintetica = true");
        }

        // carga da base por ordem depois do lote: compara os grupos pela base (nada mudou, entao ninguem coletou)
        Timestamp antes = jdbc.queryForObject("select max(concluida_em) from carga where tipo = 'BI'", Timestamp.class);
        try {
            jdbc.update("update carga set concluida_em = now() + interval '1 hour' where tipo = 'BI' and concluida_em = ?", antes);
            var depois = loteNaMedida(lote);
            assertEquals("CARGA", depois.get("situacao"));
            var cmp = (Map<String, Object>) depois.get("comparacao");
            assertEquals(false, cmp.get("simulado"));
            assertEquals(0L, n(((Map<String, Object>) cmp.get("acao")).get("coletadas")));
            assertEquals(0L, n(((Map<String, Object>) cmp.get("controle")).get("coletadas")));
            assertThrows(RecusaCarga.class, () -> medida.simular(lote), "com carga posterior, vale o desfecho da carga");
        } finally {
            jdbc.update("update carga set concluida_em = ? where tipo = 'BI' and concluida_em > now()", antes);
        }
    }

    // ---------------------------------------------------------------- agente

    @Test
    void agenteResumeAReguaEACurva() {
        var r = agente.perguntar(3, "Resuma a régua reversa", q());
        assertEquals("RESUMO_PONTO", r.get("intencao"));
        assertTrue(((String) r.get("resposta")).startsWith("Ponto 12"), (String) r.get("resposta"));
        var c = agente.perguntar(3, "Como está a transição ao especializado?", q());
        assertTrue(((String) c.get("resposta")).startsWith("Ponto 14"), (String) c.get("resposta"));
        assertFalse(((String) c.get("resposta")).contains("—"));
    }
}
