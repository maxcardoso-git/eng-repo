package br.com.eng.recupera.ponto;

import br.com.eng.recupera.base.BaseService;
import br.com.eng.recupera.base.CargaService;
import br.com.eng.recupera.filtro.FiltroParams;
import br.com.eng.recupera.importacao.Layout;
import br.com.eng.recupera.importacao.Progresso;
import br.com.eng.recupera.painel.OrdemController;
import br.com.eng.recupera.painel.PainelController;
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

import java.time.LocalDate;
import java.time.Period;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Onda 2 sobre a base ficticia inteira (scripts/base_ficticia), pela mesma via da tela Dados. Cada quadro e conferido
 * contra uma consulta independente que parte das colunas de origem, nao das colunas derivadas pelo recalculo (T13).
 * Precisa de Docker. Rodar com: mvn -Dtest=OndaDoisIT test
 */
@SpringBootTest(properties = "spring.ai.ollama.base-url=http://localhost:1")
@Testcontainers
class OndaDoisIT {
    @Container @ServiceConnection
    static PostgreSQLContainer<?> pg = new PostgreSQLContainer<>("postgres:16-alpine");

    static final Map<Layout, String> ARQUIVOS = Map.of(Layout.ORDEM, "base_por_ordem.csv", Layout.EVENTOS, "eventos.csv",
            Layout.AURA, "aura.csv", Layout.CERCA, "cerca.csv");

    @Autowired CargaService carga;
    @Autowired BaseService base;
    @Autowired PontoService pontos;
    @Autowired Ponto09 p9;
    @Autowired Ponto10 p10;
    @Autowired Ponto11 p11;
    @Autowired Ponto15 p15;
    @Autowired PainelController painel;
    @Autowired OrdemController ordens;
    @Autowired JdbcTemplate jdbc;
    @Autowired ObjectMapper json;

    LocalDate corte;

    /** Carrega uma vez (o container e o contexto sao os mesmos para todos os testes da classe). */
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
        corte = base.dataCorte();
    }

    AnalisePonto.Contexto ctx(String... kv) {
        MultiValueMap<String, String> q = new LinkedMultiValueMap<>();
        for (int i = 0; i < kv.length; i += 2) q.add(kv[i], kv[i + 1]);
        return new AnalisePonto.Contexto(FiltroParams.de(q), q, corte);
    }

    static MultiValueMap<String, String> q(String... kv) {
        MultiValueMap<String, String> q = new LinkedMultiValueMap<>();
        for (int i = 0; i < kv.length; i += 2) q.add(kv[i], kv[i + 1]);
        return q;
    }

    long n(String sql, Object... args) {
        Long v = jdbc.queryForObject(sql, Long.class, args);
        return v == null ? 0 : v;
    }

    static long l(Object o) { return o == null ? 0 : ((Number) o).longValue(); }

    /** Idade em meses pela data de corte, calculada em Java (independente do SQL do recalculo). */
    long idade(LocalDate desconexao) { return Math.max(0, Period.between(desconexao, corte).toTotalMonths()); }

    @Test
    void dataDeCorteEaMaiorDataDaBase() {
        assertEquals(LocalDate.of(2026, 11, 30), corte, "a base ficticia termina em 30/11/2026");
    }

    // ------------------------------------------------------------------ T8
    @Test
    void perfisSomamOTotalDoRecorte() {
        long total = n("select count(*) from ordem");
        long soma = p10.perfis(ctx()).stream().mapToLong(p -> l(p.get("ordens"))).sum();
        assertEquals(total, soma, "cada ordem esta em exatamente um perfil (DEMAIS inclusive)");

        String cluster = jdbc.queryForObject("select cluster from ordem group by 1 order by count(*) desc limit 1", String.class);
        long noCluster = n("select count(*) from ordem where cluster = ?", cluster);
        assertEquals(noCluster, p10.perfis(ctx("cluster", cluster)).stream().mapToLong(p -> l(p.get("ordens"))).sum());

        // nenhum perfil com nome que nao seja DEMAIS fica abaixo da amostra minima
        assertEquals(0, n("select count(*) from perfil where codigo <> 'DEMAIS' and ordens < 30"));
    }

    @Test
    void potencialNaoUsaAFaixaDeIdade() {
        // na faixa 0-6 as encerradas sao so as coletadas; o potencial tem de vir do historico do perfil em todas as idades
        var sem = p10.perfis(ctx());
        var com = p10.perfis(ctx("faixaIdade", "0-6"));
        for (var p : com) {
            var igual = sem.stream().filter(x -> x.get("perfil").equals(p.get("perfil"))).findFirst().orElseThrow();
            assertEquals(l(igual.get("passaram")), l(p.get("passaram")), "potencial do perfil " + p.get("perfil"));
        }
    }

    // ------------------------------------------------------------------ T13: ponto 10
    @Test
    void coletaNaPrimeiraVisitaConfereComATentativa() {
        LocalDate limite = corte.minusMonths(7);   // idade > 6 meses
        var r = jdbc.queryForMap("""
            select count(*) filter (where coalesce(o.qtde_tot_visita, 0) >= 1) base,
                   count(*) filter (where exists (select 1 from tentativa t where t.ordem_id = o.id and t.fonte = 'BI'
                                                     and t.numero = 1 and t.sucesso)) col
            from ordem o where o.coletado or o.data_desconexao <= ?""", limite);
        var linha = p10.quadros(ctx()).get(1).linhas().stream().filter(x -> x.chave().equals("1")).findFirst().orElseThrow();
        assertEquals(l(r.get("base")), l(linha.valores().get("base")));
        assertEquals(l(r.get("col")), l(linha.valores().get("coletadas")));
    }

    // ------------------------------------------------------------------ T13: ponto 11
    @Test
    void fechamentoNoMesConfereComADataDeColeta() {
        LocalDate mes = corte.withDayOfMonth(1);
        var r = jdbc.queryForMap("""
            select count(*) o, count(*) filter (where coletado and data_coleta is not null
                                                 and date_trunc('month', data_coleta) = date_trunc('month', data_desconexao)) f
            from ordem where data_desconexao < ?""", mes);
        long[] g = p11.geral(ctx());
        assertEquals(l(r.get("o")), g[0]);
        assertEquals(l(r.get("f")), g[1]);

        // fonte ao vivo (com faixa de idade) devolve o mesmo numero quando a faixa cobre tudo
        long[] vivo = p11.geral(ctx("faixaIdade", "0-6", "faixaIdade", "7-12", "faixaIdade", "13-24", "faixaIdade", "25+"));
        assertArrayEquals(g, vivo);

        long abertasNoMes = n("select count(*) from ordem where not coletado and data_desconexao >= ?", mes);
        assertEquals(abertasNoMes, pontos.contar(p11, ctx()), "lista do ponto 11: abertas desconectadas no mes da data de corte");
    }

    // ------------------------------------------------------------------ T13: ponto 15
    @Test
    void checklistDeEsgotamentoConfereComAOrigem() {
        long faixa = 0;
        for (var m : jdbc.queryForList("select data_desconexao d from ordem where not coletado"))
            if (idade(((java.sql.Date) m.get("d")).toLocalDate()) >= 25) faixa++;
        assertTrue(faixa > 0);
        assertEquals(faixa, pontos.contar(p15, ctx()));

        long divergencia = n("""
            select count(*) from ordem o where o.p15_grupo is not null
              and exists (select 1 from contato_aura a where a.ordem_id = o.id and a.status_normalizado = 'JA_DEVOLVIDO')""");
        var grupos = p15.quadros(ctx()).get(0).linhas();
        assertEquals(divergencia, l(grupos.stream().filter(x -> x.chave().equals("DIVERGENCIA")).findFirst().orElseThrow().valores().get("ordens")));
        assertEquals(faixa, grupos.stream().mapToLong(x -> l(x.valores().get("ordens"))).sum(), "os grupos somam a faixa");

        long poucasVisitas = n("""
            select count(*) from ordem o where o.p15_grupo is not null and coalesce(o.qtde_tot_visita, 0) < 3""");
        var itens = p15.quadros(ctx()).get(1).linhas();
        assertEquals(poucasVisitas, l(itens.stream().filter(x -> x.chave().equals("VISITAS")).findFirst().orElseThrow().valores().get("ordens")));
    }

    // ------------------------------------------------------------------ T10 / T13: ponto 9
    @Test
    void parceiroForaDoPadraoApareceNoCluster() {
        var s = p9.scorecard(ctx());
        assertEquals("3m", s.periodo().chave());
        assertTrue(s.destaques().stream().anyMatch(d -> d.parceiro().equals("MOTTU") && d.cluster().equals("(RJ) RIO DE JANEIRO")
                && d.dimensao().equals("FORA")), "MOTTU no RJ fora do raio e o desvio plantado na base ficticia");

        var r = jdbc.queryForMap("""
            select count(*) v, count(*) filter (where t.posicao = 'FORA') f
            from ocorrencia_toolbox t join ordem o on o.id = t.ordem_id left join parceiro p on p.id = t.parceiro_id
            where coalesce(p.nome_normalizado, t.transportadora) = 'MOTTU' and o.cluster = '(RJ) RIO DE JANEIRO'
              and t.ocorrido_em >= ? and t.ocorrido_em < ? and coalesce(t.motivo_normalizado, '') <> 'ENTREGUE_CD'""",
                s.periodo().inicio(), s.periodo().fim());
        var linha = s.linhas().stream().filter(x -> "MOTTU".equals(x.get("parceiro")) && "(RJ) RIO DE JANEIRO".equals(x.get("cluster")))
                .findFirst().orElseThrow();
        assertEquals(l(r.get("v")), l(linha.get("visitas")));
        @SuppressWarnings("unchecked") var fora = (Map<String, Object>) linha.get("FORA");
        assertEquals(l(r.get("f")), l(fora.get("ocorrencias")));

        // a fonte ao vivo (filtro de faixa) concorda com a view quando a faixa cobre tudo
        var vivo = p9.scorecard(ctx("faixaIdade", "0-6", "faixaIdade", "7-12", "faixaIdade", "13-24", "faixaIdade", "25+"));
        assertEquals(s.destaques(), vivo.destaques());
    }

    // ------------------------------------------------------------------ T5
    @Test
    void listaTemOMesmoTamanhoDoCartaoEDoCsv() {
        for (int numero : List.of(9, 10, 11, 15)) {
            var p = pontos.analise(numero);
            for (var c : List.of(ctx(), ctx("cluster", "(RJ) RIO DE JANEIRO"))) {
                long total = pontos.contar(p, c);
                assertEquals(total, pontos.linhas(p, c, 0, 0).size(), "ponto " + numero);
                var csv = pontos.linhasCsv(p, c);
                assertEquals(total == 0 ? 1 : total, csv.size(), "CSV do ponto " + numero);
                if (total > 0) assertNotNull(csv.get(0).get("por_que_esta_aqui"));
            }
        }
        assertEquals(pontos.contar(p15, ctx()), p15.cartao(ctx(), pontos.contar(p15, ctx())).valor());
        assertEquals(n("select count(*) from ordem where not coletado"), pontos.contar(p10, ctx()));
    }

    // ------------------------------------------------------------------ T11
    @Test
    void faixasDeIdadeUsamADataDeCorte() {
        var r = painel.f3(q());
        @SuppressWarnings("unchecked") var faixas = (List<Map<String, Object>>) r.get("faixas");
        long[] esperado = new long[4], abertas = new long[4];
        for (var m : jdbc.queryForList("select data_desconexao d, coletado c from ordem")) {
            long i = idade(((java.sql.Date) m.get("d")).toLocalDate());
            int k = i <= 6 ? 0 : i <= 12 ? 1 : i <= 24 ? 2 : 3;
            esperado[k]++;
            if (!(Boolean) m.get("c")) abertas[k]++;
        }
        for (int k = 0; k < 4; k++) {
            assertEquals(esperado[k], l(faixas.get(k).get("ordens")), "faixa " + faixas.get(k).get("faixa"));
            assertEquals(abertas[k], l(faixas.get(k).get("abertas")), "abertas na faixa " + faixas.get(k).get("faixa"));
        }
        assertEquals(n("select count(*) from ordem where not coletado"), l(r.get("abertas")));
    }

    // ------------------------------------------------------------------ T6
    @Test
    void ordemNaoExpoeDadoPessoal() throws Exception {
        var alvo = jdbc.queryForList("""
            select o.ordem_id_bi id, a.telefone, a.email from ordem o join contato_aura a on a.ordem_id = o.id
            where a.telefone is not null and a.email is not null and o.p15_grupo is not null limit 3""");
        assertFalse(alvo.isEmpty(), "a base ficticia tem ordens na faixa de encerramento com Aura");
        for (var m : alvo) {
            var r = ordens.ordem((String) m.get("id"), q("visao", "historico"), 15);
            String texto = json.writeValueAsString(r);
            assertFalse(texto.contains((String) m.get("telefone")), "telefone nao aparece");
            assertFalse(texto.contains((String) m.get("email")), "e-mail nao aparece");
            assertFalse(texto.contains("\"lat"), "coordenada nao aparece");
            assertNotNull(r.get("historico"));
            assertNotNull(r.get("navegacao"));
            @SuppressWarnings("unchecked") var linha = (List<Map<String, Object>>) r.get("linha");
            assertTrue(linha.stream().allMatch(i -> List.of("Base por ordem", "Eventos", "Aura", "Cerca").contains(i.get("fonte"))));
            @SuppressWarnings("unchecked") var nos = (List<Map<String, Object>>) r.get("pontos");
            assertTrue(nos.stream().anyMatch(x -> l(x.get("numero")) == 15), "a ordem aparece no ponto 15");
        }
    }
}
