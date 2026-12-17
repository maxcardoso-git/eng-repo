package br.com.eng.recupera.lote;

import br.com.eng.recupera.agregacao.RecalculoService;
import br.com.eng.recupera.base.BaseService;
import br.com.eng.recupera.base.CargaService;
import br.com.eng.recupera.filtro.FiltroParams;
import br.com.eng.recupera.importacao.Layout;
import br.com.eng.recupera.importacao.Progresso;
import br.com.eng.recupera.parametro.DeParaController;
import br.com.eng.recupera.parametro.RegraService;
import br.com.eng.recupera.ponto.AnalisePonto;
import br.com.eng.recupera.ponto.PontoService;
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

import java.math.BigDecimal;
import java.security.Principal;
import java.util.*;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Onda 3 sobre a base ficticia: lote com integracao simulada (T12, T14), parametros e de-para (T17). Confere os aceites
 * do doc 12: todo lote gera exatamente uma integracao; o CSV do lote tem a marca do grupo; mudar o de-para de um
 * resultado de visita muda a contagem de coletas depois de recalcular. Precisa de Docker.
 */
@SpringBootTest(properties = "spring.ai.ollama.base-url=http://localhost:1")
@Testcontainers
class OndaTresIT {
    @Container @ServiceConnection
    static PostgreSQLContainer<?> pg = new PostgreSQLContainer<>("postgres:16-alpine");

    static final Map<Layout, String> ARQUIVOS = Map.of(Layout.ORDEM, "base_por_ordem.csv", Layout.EVENTOS, "eventos.csv",
            Layout.AURA, "aura.csv", Layout.CERCA, "cerca.csv");
    static final Principal QUEM = () -> "teste";

    @Autowired CargaService carga;
    @Autowired BaseService base;
    @Autowired PontoService pontos;
    @Autowired LoteService lotes;
    @Autowired LoteController loteController;
    @Autowired IntegracaoController integracoes;
    @Autowired RegraService regras;
    @Autowired DeParaController depara;
    @Autowired RecalculoService recalculo;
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

    long integracoesDoLote(long lote) {
        return jdbc.queryForObject("select count(*) from integracao_simulada where acao_lote_id = ?", Long.class, lote);
    }

    @Test
    void loteComTodasDoFiltroGeraUmaIntegracaoComAsOrdensDaLista() {
        var q = q("grupo", "DIVERGENCIA");
        var c = ctx(q);
        long naLista = pontos.contar(pontos.analise(15), c);
        assertTrue(naLista > 0);

        var previa = lotes.previa(15, c, new LoteService.Pedido(null, true, false, null));
        assertEquals("SAP", previa.get("destino"));
        assertEquals(naLista, ((Number) previa.get("quantidade")).longValue());
        String rascunho = (String) previa.get("texto");
        assertTrue(rascunho.contains("sem baixa"), rascunho);
        assertFalse(rascunho.contains("—"), "texto de interface sem travessao longo");

        var r = loteController.registrar(15, q, new LoteService.Pedido(null, true, false, rascunho), QUEM);
        long lote = ((Number) r.get("lote")).longValue();
        assertEquals(1, integracoesDoLote(lote), "todo lote gera exatamente uma integracao");
        assertEquals(naLista, ((Number) r.get("enviadas")).longValue());
        assertEquals("ACEITO", r.get("situacao"));
        assertTrue(((String) r.get("protocolo")).matches("SIM-SAP-\\d{6}"), (String) r.get("protocolo"));
        assertEquals(LoteService.ROTULO_SIMULADO, r.get("rotulo"));

        // a caixa de saida mostra o envio, e o detalhe nao traz a lista inteira de ordens no JSON enviado
        var caixa = integracoes.listar(List.of("SAP"), List.of(15));
        assertTrue(((List<?>) caixa.get("linhas")).stream().anyMatch(l -> ((Map<?, ?>) l).get("lote").equals(lote)));
        assertEquals(LoteService.ROTULO_SIMULADO, caixa.get("rotulo"));
    }

    @Test
    void loteRepetidoEOrdemForaDoRecorteSaoRecusadosComMotivo() {
        var q = q("grupo", "COMPLETO");
        var lista = pontos.ordensDaLista(pontos.analise(15), ctx(q));
        var duas = lista.subList(0, 2);
        var primeiro = loteController.registrar(15, q, new LoteService.Pedido(duas, false, false, "x"), QUEM);
        assertEquals(2L, ((Number) primeiro.get("aceitas")).longValue());

        // a mesma ordem de novo, mais uma ordem coletada (fora da lista do ponto 15)
        String coletada = jdbc.queryForObject("select ordem_id_bi from ordem where coletado order by ordem_id_bi limit 1", String.class);
        var segundo = loteController.registrar(15, q, new LoteService.Pedido(List.of(duas.get(0), coletada), false, false, "x"), QUEM);
        assertEquals("RECUSADO", segundo.get("situacao"));
        @SuppressWarnings("unchecked") var motivos = (Map<String, Long>) segundo.get("motivos");
        assertEquals(1L, motivos.get("ordem já está em lote aberto para o mesmo ponto"));
        assertEquals(1L, motivos.get("ordem fora do recorte"));

        long lote = ((Number) segundo.get("lote")).longValue();
        assertEquals(2, jdbc.queryForObject("select count(*) from acao_lote_ordem where acao_lote_id = ? and not aceita", Long.class, lote));
    }

    @Test
    void pilotoDivideMetadeEMetadeComSementeGravadaESoOGrupoDeAcaoVaiAoSistema() {
        var q = q("grupo", "INCOMPLETO");
        var c = ctx(q);
        var r = loteController.registrar(15, q, new LoteService.Pedido(null, true, true, "piloto"), QUEM);
        long lote = ((Number) r.get("lote")).longValue();
        int total = ((Number) r.get("ordens")).intValue();
        int acao = ((Number) r.get("grupoAcao")).intValue();
        assertEquals((total + 1) / 2, acao);
        assertEquals(total - acao, ((Number) r.get("grupoControle")).intValue());
        assertEquals(acao, ((Number) r.get("enviadas")).intValue(), "o controle nao vai ao sistema");

        // o sorteio pode ser refeito com a semente gravada
        long semente = jdbc.queryForObject("select semente from acao_lote where id = ?", Long.class, lote);
        var sorteio = new ArrayList<>(pontos.ordensDaLista(pontos.analise(15), c));
        Collections.sort(sorteio);
        Collections.shuffle(sorteio, new Random(semente));
        var esperado = new HashSet<>(sorteio.subList(0, acao));
        var gravado = new HashSet<>(jdbc.queryForList("""
            select o.ordem_id_bi from acao_lote_ordem lo join ordem o on o.id = lo.ordem_id
            where lo.acao_lote_id = ? and lo.grupo = 'ACAO'""", String.class, lote));
        assertEquals(esperado, gravado);
        assertEquals(0, jdbc.queryForObject("select count(*) from acao_lote_ordem where acao_lote_id = ? and grupo = 'CONTROLE' and aceita is not null",
                Long.class, lote));

        // o CSV do lote leva a marca do grupo e a palavra da integracao simulada
        var linhas = lotes.linhasCsv(lote);
        assertEquals(total, linhas.size());
        assertTrue(linhas.stream().allMatch(l -> Set.of("ACAO", "CONTROLE").contains(l.get("grupo"))));
        assertTrue(linhas.stream().allMatch(l -> "Integração simulada".equals(l.get("integracao"))));
        assertTrue(lotes.prefixoArquivo().contains("base_ficticia"));
    }

    @Test
    void mudarODeParaDeUmResultadoMudaAContagemDeColetasDepoisDeRecalcular() {
        long ausentes = jdbc.queryForObject("select count(*) from tentativa where resultado = 'CLIENTE AUSENTE'", Long.class);
        assertTrue(ausentes > 0);
        long antes = jdbc.queryForObject("select count(*) from tentativa where sucesso", Long.class);
        depara.alterar("resultado", new DeParaController.Alteracao("Cliente ausente", "COLETA", true, null, null, null, null, null, null,
                "PRELIMINAR", "teste"), QUEM);
        assertEquals(antes, jdbc.queryForObject("select count(*) from tentativa where sucesso", Long.class), "so muda depois de recalcular");
        recalculo.recalcular(base.dataCorte());
        assertEquals(antes + ausentes, jdbc.queryForObject("select count(*) from tentativa where sucesso", Long.class));

        // volta ao que era, para nao contaminar os outros testes
        depara.alterar("resultado", new DeParaController.Alteracao("CLIENTE AUSENTE", "AUSENCIA", false, null, null, null, null, null, null,
                "PRELIMINAR", "teste"), QUEM);
        recalculo.recalcular(base.dataCorte());
        assertEquals(antes, jdbc.queryForObject("select count(*) from tentativa where sucesso", Long.class));
    }

    @Test
    void parametroAlteradoEntraNoHistoricoEValorInvalidoERecusado() {
        long hist = jdbc.queryForObject("select count(*) from parametro_historico", Long.class);
        regras.gravar(new RegraService.Mudanca("PARAMETRO", "P9_LIMIAR_PP", new BigDecimal("12"), null, null, null, null, null, null, "teste"), QUEM.getName());
        assertEquals(12, jdbc.queryForObject("select valor from parametro where chave = 'P9_LIMIAR_PP'", Integer.class));
        assertEquals(hist + 1, jdbc.queryForObject("select count(*) from parametro_historico", Long.class));
        assertEquals("teste", jdbc.queryForObject("select alterado_por from parametro where chave = 'P9_LIMIAR_PP'", String.class));

        assertThrows(IllegalArgumentException.class, () ->
                regras.gravar(new RegraService.Mudanca("PARAMETRO", "P9_LIMIAR_PP", new BigDecimal("-1"), null, null, null, null, null, null, "teste"), QUEM.getName()));
        assertThrows(IllegalArgumentException.class, () ->
                regras.gravar(new RegraService.Mudanca("PARAMETRO", "P3_FAIXAS_DIAS", null, "9,3", null, null, null, null, null, "teste"), QUEM.getName()));
        // mesmo valor com espaco: nada muda, e a mudanca sem efeito e recusada
        assertThrows(IllegalArgumentException.class, () -> regras.gravar(new RegraService.Mudanca("PARAMETRO", "P3_FAIXAS_DIAS", null, "3, 9", null, null, null, null, null, "teste"), QUEM.getName()));
        assertEquals("3,9", jdbc.queryForObject("select valor_texto from parametro where chave = 'P3_FAIXAS_DIAS'", String.class));

        regras.gravar(new RegraService.Mudanca("PARAMETRO", "P9_LIMIAR_PP", new BigDecimal("10"), null, null, null, null, null, null, "teste"), QUEM.getName());
    }
}
