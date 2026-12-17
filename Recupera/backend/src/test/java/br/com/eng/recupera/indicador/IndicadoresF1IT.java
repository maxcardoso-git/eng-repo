package br.com.eng.recupera.indicador;

import br.com.eng.recupera.base.BaseService;
import br.com.eng.recupera.base.CargaService;
import br.com.eng.recupera.exportacao.ExportacaoController;
import br.com.eng.recupera.importacao.Layout;
import br.com.eng.recupera.importacao.Progresso;
import br.com.eng.recupera.indicador.f1.F1IndicadorController;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.testcontainers.service.connection.ServiceConnection;
import org.springframework.core.io.ClassPathResource;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.springframework.web.server.ResponseStatusException;
import org.testcontainers.containers.PostgreSQLContainer;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;

import java.time.LocalDate;
import java.time.ZoneId;
import java.util.*;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Indicadores F1-02 a F1-07 (docs/04) sobre a base ficticia: cada conta refeita a parte sobre as linhas cruas, as partes
 * somam o todo, os filtros reduzem o recorte e a resposta traz campos, regra e fonte. Precisa de Docker.
 */
@SpringBootTest(properties = "spring.ai.ollama.base-url=http://localhost:1")
@Testcontainers
class IndicadoresF1IT {
    @Container @ServiceConnection
    static PostgreSQLContainer<?> pg = new PostgreSQLContainer<>("postgres:16-alpine");

    static final Map<Layout, String> ARQUIVOS = Map.of(Layout.ORDEM, "base_por_ordem.csv", Layout.EVENTOS, "eventos.csv",
            Layout.AURA, "aura.csv", Layout.CERCA, "cerca.csv");

    @Autowired CargaService carga;
    @Autowired BaseService base;
    @Autowired F1IndicadorController indicadores;
    @Autowired ExportacaoController exportacao;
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

    static long n(Object v) { return ((Number) v).longValue(); }

    IndicadorResposta ind(String c, MultiValueMap<String, String> q) {
        var r = indicadores.indicador(c, q);
        assertFalse(r.campos().isEmpty(), "F1-" + c + " cita os campos");
        assertNotNull(r.fonte());
        assertNotNull(r.regra());
        assertFalse(r.regra().contains("—"), "sem traço longo");
        return r;
    }

    /** Datas de contato por ordem: eventos de jornada (DATA_INPUT) e disparos da Aura, no fuso do banco. */
    Map<Long, List<LocalDate>> contatos() {
        ZoneId fuso = ZoneId.of(jdbc.queryForObject("show timezone", String.class));
        Map<Long, List<LocalDate>> m = new HashMap<>();
        jdbc.query("select ordem_id, coalesce(data_input, data_evento) em from evento where categoria = 'JORNADA' and duplicado_de is null"
                + " and ordem_id is not null", rs -> {
            if (rs.getTimestamp("em") != null)
                m.computeIfAbsent(rs.getLong("ordem_id"), k -> new ArrayList<>()).add(rs.getTimestamp("em").toInstant().atZone(fuso).toLocalDate());
        });
        jdbc.query("select ordem_id, disparo_em from contato_aura", rs -> {
            m.computeIfAbsent(rs.getLong("ordem_id"), k -> new ArrayList<>()).add(rs.getTimestamp("disparo_em").toInstant().atZone(fuso).toLocalDate());
        });
        return m;
    }

    @Test
    void f1_02ContatosAntesDaVisitaBatemComAContaAParte() {
        var contatos = contatos();
        long[] esperado = new long[4];
        jdbc.query("select o.id, t.data from ordem o join tentativa t on t.ordem_id = o.id and t.numero = 1 and t.fonte = 'BI' where t.data is not null",
                rs -> {
                    LocalDate vis1 = rs.getDate("data").toLocalDate();
                    long dias = contatos.getOrDefault(rs.getLong("id"), List.of()).stream().filter(d -> d.isBefore(vis1)).distinct().count();
                    esperado[(int) Math.min(dias, 3)]++;
                });
        var r = ind("02", q());
        for (int k = 0; k <= 3; k++) assertEquals(esperado[k], n(r.linhas().get(k).get("ordens")), k + " contatos antes");
        assertEquals(Arrays.stream(esperado).sum(), n(r.valor().get("visitadas")));
        // docs/13: contato antes da primeira visita aumenta a coleta nela
        assertTrue(((Number) r.valor().get("taxa1ComContato")).doubleValue() > ((Number) r.valor().get("taxa1SemContato")).doubleValue());
    }

    @Test
    @SuppressWarnings("unchecked")
    void f1_03FunilSomaAsJornadasEOFiltroDeJornadaVale() {
        long jornadas = jdbc.queryForObject("select count(*) from evento where categoria = 'JORNADA' and duplicado_de is null and ordem_id is not null", Long.class);
        var r = ind("03", q());
        assertEquals("preliminar", r.estado(), "o status da jornada é lido pelo texto até o catálogo da Vivo");
        assertEquals(jornadas, n(r.valor().get("jornadas")));
        var etapas = (List<Map<String, Object>>) r.valor().get("etapas");
        assertEquals(jornadas, etapas.stream().mapToLong(e -> n(e.get("jornadas"))).sum(), "as etapas somam as jornadas");
        long agendadas = jdbc.queryForObject("select count(*) from evento where categoria = 'JORNADA' and duplicado_de is null and ordem_id is not null"
                + " and normalizar_texto(status) = 'AGENDADO'", Long.class);
        assertEquals(agendadas, n(r.valor().get("agendadas")));
        assertEquals(Math.round(agendadas * 1000.0 / jornadas) / 10.0, ((Number) r.valor().get("conversao")).doubleValue());
        String nome = (String) r.linhas().get(0).get("jornada");
        assertEquals(jornadas, n(ind("03", q("jornada", nome)).valor().get("jornadas")));
        assertEquals(0, n(ind("03", q("jornada", "JORNADA QUE NAO EXISTE")).valor().get("jornadas")));
    }

    @Test
    void f1_04MedianaEFaixasBatemComAContaAParte() {
        var contatos = contatos();
        var dias = new ArrayList<Long>();
        long[] total = {0};
        jdbc.query("select id, data_desconexao from ordem", rs -> {
            total[0]++;
            var c = contatos.get(rs.getLong("id"));
            if (c != null && !c.isEmpty())
                dias.add(java.time.temporal.ChronoUnit.DAYS.between(rs.getDate("data_desconexao").toLocalDate(), Collections.min(c)));
        });
        var naoNegativos = dias.stream().filter(d -> d >= 0).sorted().toList();
        long mediana = naoNegativos.get((int) Math.ceil(naoNegativos.size() * 0.5) - 1);
        var r = ind("04", q());
        assertEquals(mediana, n(r.valor().get("medianaDias")));
        assertEquals(dias.size(), n(r.valor().get("comContato")));
        assertEquals(dias.stream().filter(d -> d >= 0 && d <= 3).count(), n(r.valor().get("ate3Dias")));
        assertEquals(total[0], r.linhas().stream().mapToLong(l -> n(l.get("ordens"))).sum(), "as faixas somam o recorte");
    }

    @Test
    void f1_05ModalidadesSomamAsVisitadasEAgendadaColetaMais() {
        var r = ind("05", q());
        long visitadas = jdbc.queryForObject("select count(*) from tentativa where numero = 1 and fonte = 'BI'", Long.class);
        assertEquals(visitadas, n(r.valor().get("visitadas")));
        assertEquals(visitadas, r.linhas().stream().mapToLong(l -> n(l.get("ordens"))).sum());
        long cumprida = jdbc.queryForObject("select count(*) from ordem o join tentativa t on t.ordem_id = o.id and t.numero = 1 and t.fonte = 'BI'"
                + " where o.situacao_agendamento = 'AGENDADO' and o.agenda_cumprida", Long.class);
        assertEquals(cumprida, n(r.linhas().get(0).get("ordens")));
        double ag = ((Number) r.valor().get("taxa1Agendada")).doubleValue(), su = ((Number) r.valor().get("taxa1Surpresa")).doubleValue();
        assertTrue(ag > su, "a visita agendada coleta mais na 1ª visita");
        assertEquals(Math.round((ag - su) * 10) / 10.0, ((Number) r.valor().get("diferenca")).doubleValue(), 0.11);
    }

    @Test
    @SuppressWarnings("unchecked")
    void f1_06IndicadorELista() {
        long sem = jdbc.queryForObject("select count(*) from ordem where ordem_agendavel and not coalesce(flag_agendado_demanda, false)"
                + " and data_agendada_demanda is null", Long.class);
        long abertas = jdbc.queryForObject("select count(*) from ordem where ordem_agendavel and not coalesce(flag_agendado_demanda, false)"
                + " and data_agendada_demanda is null and not coletado", Long.class);
        var r = ind("06", q());
        assertEquals(sem, n(r.valor().get("semAgendamento")));
        assertEquals(abertas, n(r.valor().get("abertas")));
        assertEquals(abertas, r.linhas().stream().mapToLong(l -> n(l.get("ordens"))).sum(), "as faixas de idade somam as abertas");
        var lista = (Map<String, Object>) exportacao.agendaveis(q(), "json", 100_000, 0).getBody();
        assertEquals(abertas, ((List<?>) lista.get("linhas")).size(), "a lista de abertura é a mesma regra");
    }

    @Test
    void f1_07CanaisSomamAsDevolucoes() {
        long coletadas = jdbc.queryForObject("select count(*) from ordem where coletado and (coalesce(canal_retencao, 'PAP') not in ('LOJA', 'CORREIOS')"
                + " or status_retencao = 'RETIDO')", Long.class);
        var r = ind("07", q());
        assertEquals(coletadas, n(r.valor().get("devolucoes")));
        assertEquals(coletadas, r.linhas().stream().mapToLong(l -> n(l.get("devolveram"))).sum());
        double soma = r.linhas().stream().mapToDouble(l -> ((Number) l.get("participacao")).doubleValue()).sum();
        assertEquals(100.0, soma, 0.2, "as participações somam 100%");
        long loja = jdbc.queryForObject("select count(*) from ordem where canal_retencao = 'LOJA'", Long.class);
        assertEquals(loja, n(r.linhas().get(1).get("escolheram")));
    }

    @Test
    void filtrosReduzemORecorteEAsSeriesSomamOTodo() {
        String cluster = jdbc.queryForObject("select cluster from ordem group by 1 order by count(*) desc limit 1", String.class);
        long doCluster = jdbc.queryForObject("select count(*) from ordem o join tentativa t on t.ordem_id = o.id and t.numero = 1 and t.fonte = 'BI'"
                + " where o.cluster = ?", Long.class, cluster);
        assertEquals(doCluster, n(ind("05", q("cluster", cluster)).valor().get("visitadas")));
        for (String c : List.of("02", "03", "04", "05", "06", "07")) {
            var r = ind(c, q());
            var serie = r.series().get("cluster");
            assertNotNull(serie, "F1-" + c + " tem o corte por cluster");
            var filtrado = ind(c, q("cluster", cluster));
            assertEquals(Map.of("cluster", List.of(cluster)), filtrado.filtros(), "a resposta devolve o filtro aplicado");
        }
        var r2 = ind("02", q());
        assertEquals(n(r2.valor().get("visitadas")), r2.series().get("cluster").stream().mapToLong(IndicadorResposta.Serie::ordens).sum());
        assertThrows(ResponseStatusException.class, () -> indicadores.indicador("99", q()));
    }
}
