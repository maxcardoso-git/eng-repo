package br.com.eng.recupera.agente;

import br.com.eng.recupera.base.BaseService;
import br.com.eng.recupera.base.CargaService;
import br.com.eng.recupera.filtro.FiltroParams;
import br.com.eng.recupera.importacao.Layout;
import br.com.eng.recupera.importacao.Progresso;
import br.com.eng.recupera.lote.EnvioService;
import br.com.eng.recupera.painel.PainelController;
import br.com.eng.recupera.ponto.*;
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

import java.sql.Date;
import java.util.*;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Rupturas (T4), pontos 1, 4, 5 e 6, e o agente (T7) sobre a base ficticia. Confere o aceite de T4 (os grupos somam o
 * recorte), as listas dos pontos contra SQL escrito a parte e as cinco perguntas de aceite do agente (docs/12, secao 7)
 * contra as telas, no modo sem modelo. Precisa de Docker.
 */
@SpringBootTest(properties = "spring.ai.ollama.base-url=http://localhost:1")
@Testcontainers
class OndaQuatroIT {
    @Container @ServiceConnection
    static PostgreSQLContainer<?> pg = new PostgreSQLContainer<>("postgres:16-alpine");

    static final Map<Layout, String> ARQUIVOS = Map.of(Layout.ORDEM, "base_por_ordem.csv", Layout.EVENTOS, "eventos.csv",
            Layout.AURA, "aura.csv", Layout.CERCA, "cerca.csv");

    @Autowired CargaService carga;
    @Autowired BaseService base;
    @Autowired PontoService pontos;
    @Autowired RupturasController rupturas;
    @Autowired PainelController painel;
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

    Map<String, Object> perguntar(int frente, String pergunta, MultiValueMap<String, String> q) {
        var r = agente.perguntar(frente, pergunta, q);
        assertEquals("REGRA", r.get("modo"), "sem provedor configurado, o agente responde por regra");
        assertEquals(AgenteService.ROTULO_REGRA, r.get("rotuloModo"));
        assertFalse(((String) r.get("resposta")).contains("—"), "sem traço longo");
        return r;
    }

    // ---------------------------------------------------------------- T4

    @Test
    @SuppressWarnings("unchecked")
    void gruposDaJornadaSomamORecorteEOPonto1EOQueFaltaColetarNoGrupoCandidato() {
        String cluster = jdbc.queryForObject("select cluster from ordem group by 1 order by count(*) desc limit 1", String.class);
        for (var q : List.of(q(), q("cluster", cluster))) {
            var m = rupturas.rupturas(q);
            long ordens = q.isEmpty() ? jdbc.queryForObject("select count(*) from ordem", Long.class)
                    : jdbc.queryForObject("select count(*) from ordem where cluster = ?", Long.class, cluster);
            var grupos = (List<Map<String, Object>>) m.get("grupos");
            assertEquals(5, grupos.size());
            assertEquals(ordens, n(m.get("total")));
            assertEquals(ordens, grupos.stream().mapToLong(g -> n(g.get("ordens"))).sum(), "os grupos somam o recorte");
            var candidato = grupos.stream().filter(g -> Boolean.TRUE.equals(g.get("candidato"))).findFirst().orElseThrow();
            long p1 = n(((Map<String, Object>) m.get("listas")).get("p1"));
            assertEquals(n(candidato.get("ordens")) - n(candidato.get("coletadas")), p1,
                    "lista do ponto 1: o grupo sem agendamento e sem contato, menos as coletadas");
        }
    }

    @Test
    void listaDoPonto4TemSoAgendadasSemColetaComContatoDepoisDaVisita() {
        var c = ctx(q());
        var ordens = pontos.ordensDaLista(pontos.analise(4), c);
        assertFalse(ordens.isEmpty());
        long fora = jdbc.queryForObject("""
            select count(*) from ordem o where o.ordem_id_bi = any(string_to_array(?, ','))
              and (o.coletado or o.situacao_agendamento <> 'AGENDADO' or o.contato_antes_visita <> 'NAO' or o.primeiro_contato_em is null)""",
                Long.class, String.join(",", ordens));
        assertEquals(0, fora);
    }

    // ---------------------------------------------------------------- pontos 5 e 6

    @Test
    void listaDoPonto5BateComOSqlDaLojaSemDevolucaoDepoisDeXDias() {
        long sql = jdbc.queryForObject("""
            select count(*) from ordem where canal_retencao = 'LOJA' and not coletado and data_retencao_agendamento is not null
              and ? - data_retencao_agendamento > param_num('P5_X_DIAS')""", Long.class, Date.valueOf(base.dataCorte()));
        assertTrue(sql > 0, "a base fictícia tem ordens de loja em atraso");
        assertEquals(sql, pontos.contar(pontos.analise(5), ctx(q())));
    }

    @Test
    void listaDoPonto6BateComAsUltimasVisitasEmAusencia() {
        long sql = jdbc.queryForObject("""
            select count(*) from ordem o where not o.coletado and coalesce(o.canal_retencao, 'PAP') = 'PAP'
              and (select count(*) filter (where x.motivo = 'AUSENCIA') from (select t.motivo from tentativa t where t.ordem_id = o.id
                   order by t.numero desc limit 2) x) = 2""", Long.class);
        assertTrue(sql > 0);
        assertEquals(2, jdbc.queryForObject("select param_num('P6_N_AUSENCIAS')", Number.class).intValue());
        assertEquals(sql, pontos.contar(pontos.analise(6), ctx(q())));
    }

    // ---------------------------------------------------------------- agente, as cinco perguntas de aceite

    @Test
    @SuppressWarnings("unchecked")
    void aceite1LojaSemDevolucaoBateComAListaDoPonto5() {
        long lista = pontos.contar(pontos.analise(5), ctx(q()));
        var r = perguntar(1, "Quantas ordens escolheram loja e não devolveram em 10 dias?", q());
        assertEquals("PONTO_5", r.get("intencao"));
        assertTrue(((String) r.get("resposta")).contains(String.format(Locale.forLanguageTag("pt-BR"), "%,d ordens escolheram", lista)), r.get("resposta").toString());
        assertTrue(((List<String>) r.get("campos")).contains("DATA_RETENCAO_AGENDAMENTO"));
        assertNull(r.get("aviso"));
        assertNotNull(perguntar(1, "Quantas ordens escolheram loja e não devolveram em 15 dias?", q()).get("aviso"),
                "prazo diferente do parâmetro: avisa que a lista usa P5_X_DIAS");
    }

    @Test
    void aceite2MotivoDaOrdemNoPonto6CitaAsAusenciasEAsDatas() {
        var c = ctx(q());
        var linha = pontos.linhas(pontos.analise(6), c, 0, 1).get(0);
        String ordem = (String) linha.get("ordem");
        var r = perguntar(2, "Por que a ordem " + ordem + " está na lista do ponto 6?", q());
        String resp = (String) r.get("resposta");
        assertEquals("POR_QUE", r.get("intencao"));
        assertTrue(resp.contains((String) linha.get("motivo")), "o mesmo motivo da coluna da lista");
        assertTrue(resp.matches("(?s).*ausências seguidas.*\\d{2}/\\d{2}/\\d{4}.*"), resp);
        assertEquals(List.of(ordem), r.get("ordens"));
    }

    @Test
    @SuppressWarnings("unchecked")
    void aceite3PerfilDeMaiorPotencialEAbordagemBatemComT9() {
        var perfis = (List<Map<String, Object>>) painel.f2(q()).get("perfis");
        var maior = perfis.stream()
                .filter(p -> !Boolean.TRUE.equals(p.get("amostraPequena")) && p.get("potencial") != null && !"DEMAIS".equals(p.get("codigo")))
                .max(Comparator.comparingDouble(p -> ((Number) p.get("potencial")).doubleValue())).orElseThrow();
        String codigo = (String) maior.get("codigo");
        var rec = (List<Map<String, Object>>) painel.perfil(codigo, q()).get("recomendacao");
        var r = perguntar(2, "Qual perfil tem o maior potencial e qual abordagem funcionou melhor nele?", q());
        String resp = (String) r.get("resposta");
        assertEquals("PERFIL", r.get("intencao"));
        assertTrue(resp.contains("(" + codigo + ")"), resp);
        for (var x : rec) assertTrue(resp.toLowerCase().contains(((String) x.get("valor")).toLowerCase()), "abordagem de T9: " + x.get("valor"));
    }

    @Test
    @SuppressWarnings("unchecked")
    void aceite4ParceirosForaDoPadraoBatemComT10() {
        for (String[] caso : new String[][]{{"mes", "Quais parceiros estão fora do padrão neste mês?"},
                {"3m", "Quais parceiros estão fora do padrão nos últimos 3 meses?"}}) {
            var dest = (List<Ponto09.Destaque>) painel.parceiros(q("periodo", caso[0])).get("destaques");
            var r = perguntar(2, caso[1], q());
            String resp = (String) r.get("resposta");
            assertEquals("PARCEIROS", r.get("intencao"));
            if (dest.isEmpty()) assertTrue(resp.contains("nenhum parceiro fora do padrão"), resp);
            else {
                assertTrue(resp.startsWith("Na base inteira, " + dest.size() + " "), resp);
                assertTrue(resp.contains(dest.get(0).parceiro() + " em " + dest.get(0).cluster()), resp);
            }
        }
    }

    @Test
    void aceite5OQueFaltaNoHistoricoBateComOChecklistDoPonto15() {
        var linha = pontos.linhas(pontos.analise(15), ctx(q("grupo", "INCOMPLETO")), 0, 1).get(0);
        String ordem = (String) linha.get("ordem");
        String itens = jdbc.queryForObject("select array_to_string(p15_itens, ',') from ordem where ordem_id_bi = ?", String.class, ordem);
        var r = perguntar(3, "O que falta no histórico da ordem " + ordem + " para o encerramento?", q());
        String resp = (String) r.get("resposta");
        assertEquals("HISTORICO", r.get("intencao"));
        assertTrue(resp.contains("histórico incompleto"), resp);
        assertTrue(resp.contains("Falta: "), resp);
        Map<String, String> trecho = Map.of("CONTATO", "contato com o cliente", "VISITAS", " visitas (", "PARCEIROS", " parceiros (",
                "ERRO_DESPACHO", "redespacho depois do erro");
        for (String item : Ponto15.ITENS)
            assertEquals(itens.contains(item), resp.contains(trecho.get(item)), item + " em " + resp);
    }

    // ---------------------------------------------------------------- o que o agente nao faz, e os filtros

    @Test
    void recusaAcaoEMarcaAguardandoSemInventarNumero() {
        var recusa = perguntar(1, "Dispare a jornada da Aura para essas ordens", q());
        assertEquals("RECUSA", recusa.get("intencao"));
        assertTrue(((String) recusa.get("resposta")).startsWith("O agente não dispara"));

        var canal = perguntar(1, "Qual canal entrega mais?", q());
        assertEquals("AGUARDANDO", canal.get("intencao"));
        @SuppressWarnings("unchecked") var ag = (Map<String, Object>) canal.get("aguardando");
        assertEquals(List.of(1, 2, 3), ag.get("perguntas"));

        assertEquals("ORDEM_FORA_DA_BASE", perguntar(1, "Por que a ordem 0000000000-ZZ está na lista?", q()).get("intencao"));
        assertEquals("SEM_CONSULTA", perguntar(1, "Qual a previsão do tempo?", q()).get("intencao"));
    }

    @Test
    void respondeNoRecorteEIgnoraOsFiltrosEmTodaABase() {
        String cluster = jdbc.queryForObject("select cluster from ordem group by 1 order by count(*) desc limit 1", String.class);
        long noCluster = jdbc.queryForObject("select count(*) from ordem where cluster = ?", Long.class, cluster);
        long todas = jdbc.queryForObject("select count(*) from ordem", Long.class);
        var br = Locale.forLanguageTag("pt-BR");

        var filtrada = perguntar(3, "Quantas ordens tem o recorte?", q("cluster", cluster));
        assertEquals(false, filtrada.get("todaBase"));
        assertTrue(((String) filtrada.get("resposta")).contains(String.format(br, "%,d ordens", noCluster)), filtrada.get("resposta").toString());

        var toda = perguntar(3, "Quantas ordens tem o recorte em toda a base?", q("cluster", cluster));
        assertEquals(true, toda.get("todaBase"));
        assertEquals(Map.of(), toda.get("filtros"));
        assertTrue(((String) toda.get("resposta")).contains(String.format(br, "%,d ordens", todas)));

        @SuppressWarnings("unchecked") var links = (List<Map<String, String>>) perguntar(1, "Compare agendada e surpresa", q("cluster", cluster)).get("links");
        assertTrue(links.stream().allMatch(l -> l.get("para").contains("cluster=")), "os links levam o filtro");
    }

    @Test
    @SuppressWarnings("unchecked")
    void atalhosTrazemOrdensDasListasERascunhoDoLoteCitaOsCampos() {
        var at = (List<Map<String, String>>) agente.atalhos(3, q()).get("atalhos");
        String primeira = pontos.linhas(pontos.analise(15), ctx(q("grupo", "INCOMPLETO")), 0, 1).get(0).get("ordem").toString();
        assertTrue(at.get(0).get("pergunta").contains(primeira));

        var r = agente.rascunhoLote(q("grupo", "DIVERGENCIA"), new EnvioService.Pedido(15, null, false, null, null));
        assertEquals("Rascunho do agente, montado por regra", r.get("textoOrigem"));
        String texto = (String) r.get("texto");
        assertTrue(texto.contains("Campos de origem: "), texto);
        assertTrue(texto.contains("não decide nem sugere baixa"), "destino SAP: evidências, sem decidir a baixa");
    }
}
