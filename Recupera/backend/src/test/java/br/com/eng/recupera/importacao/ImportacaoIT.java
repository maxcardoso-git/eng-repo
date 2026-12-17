package br.com.eng.recupera.importacao;

import br.com.eng.recupera.base.BaseService;
import br.com.eng.recupera.base.CargaService;
import br.com.eng.recupera.base.CoberturaService;
import br.com.eng.recupera.base.RecusaCarga;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.testcontainers.service.connection.ServiceConnection;
import org.springframework.jdbc.core.JdbcTemplate;
import org.testcontainers.containers.PostgreSQLContainer;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;

import java.io.ByteArrayInputStream;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Integracao: Postgres em container, migracoes, as quatro cargas pela mesma via da tela Dados, de-para, dedup,
 * recusa de cabecalho, mistura de bases e limpeza. Precisa de Docker. Rodar com: mvn -Dtest=ImportacaoIT test
 * Telefones e e-mails abaixo sao ficticios e reconheciveis como tal.
 */
@SpringBootTest(properties = "spring.ai.ollama.base-url=http://localhost:1")
@Testcontainers
class ImportacaoIT {
    @Container @ServiceConnection
    static PostgreSQLContainer<?> pg = new PostgreSQLContainer<>("postgres:16-alpine");

    @Autowired CargaService carga;
    @Autowired BaseService base;
    @Autowired CoberturaService cobertura;
    @Autowired JdbcTemplate jdbc;

    @BeforeEach
    void limpar() {
        if (base.temOrdens() || base.tipoBase() != null) base.apagar("teste", BaseService.Escopo.TUDO);
    }

    /** Monta um CSV com o cabecalho completo do layout; colunas nao informadas vao como "NULL" (como a Vivo manda). */
    static String csv(Layout layout, List<Map<String, String>> linhas) {
        String cab = String.join(";", layout.colunas());
        String corpo = linhas.stream().map(l -> layout.colunas().stream().map(c -> l.getOrDefault(c, layout == Layout.ORDEM || layout == Layout.EVENTOS ? "NULL" : ""))
                .collect(Collectors.joining(";"))).collect(Collectors.joining("\n"));
        return cab + "\n" + corpo;
    }

    long carregar(Layout layout, String conteudo, boolean sintetica) {
        return carga.executar(layout, layout.caminho() + ".csv", null,
                new ByteArrayInputStream(conteudo.getBytes(StandardCharsets.UTF_8)), sintetica, null, "teste", Progresso.NENHUM);
    }

    static final List<Map<String, String>> ORDENS = List.of(
            m("ORDEM DESCONEXÃO", "1-NX", "DATA_DESCONEXAO", "2025-03-10", "CLUSTER", "(BA) SALVADOR", "UF", "BA", "COLETADO", "NÃO",
                    "QTDE_CONTATO_CLIENTE", "0", "DATA_VIS1", "2025-03-20", "EMPRESA_VIS1", "CORREIOS PAP",
                    "STATUS_COLETA_VIS1", "Cliente Ausente", "COMPLEMENTO", "AP 12"),
            m("ORDEM DESCONEXÃO", "2-NX", "DATA_DESCONEXAO", "2025-03-11", "CLUSTER", "(BA) SALVADOR", "UF", "BA", "COLETADO", "SIM",
                    "QTDE_CONTATO_CLIENTE", "2", "DATA_VIS1", "2025-03-15", "EMPRESA_VIS1", "CSS",
                    "STATUS_COLETA_VIS1", "Material coletado pelo técnico", "DATA_COLETA", "2025-03-15"),
            m("ORDEM DESCONEXÃO", "3-NX", "DATA_DESCONEXAO", "2025-04-02", "CLUSTER", "(SP) CAMPINAS", "UF", "SP", "COLETADO", "NÃO",
                    "DATA_VIS1", "2025-04-05", "EMPRESA_VIS1", "CSS", "STATUS_COLETA_VIS1", "Visita improdutiva", "COMPLEMENTO", "CS CASA B"),
            m("ORDEM DESCONEXÃO", "NULL", "DATA_DESCONEXAO", "2025-04-02"));

    @Test
    void carregaOsQuatroArquivosAplicaDeParaEApaga() {
        long idOrdem = carregar(Layout.ORDEM, csv(Layout.ORDEM, ORDENS), true);
        assertEquals(3, conta("ordem"));
        assertEquals(3, conta("tentativa"));
        assertEquals(1, jdbc.queryForObject("select count(*) from tentativa where sucesso", Integer.class), "sucesso vem do de-para");
        assertEquals("AUSENCIA", jdbc.queryForObject("select t.motivo from tentativa t join ordem o on o.id = t.ordem_id where o.ordem_id_bi = '1-NX'", String.class));
        assertEquals("APARTAMENTO", jdbc.queryForObject("select tipo_domicilio from ordem where ordem_id_bi = '1-NX'", String.class));
        assertEquals("2025-04-05", jdbc.queryForObject("select data_corte::text from carga where id = ?", String.class, idOrdem),
                "data de corte = maior data da base");
        var c = jdbc.queryForMap("select linhas_lidas, linhas_rejeitadas, fora_catalogo, relatorio::text r from carga where id = ?", idOrdem);
        assertEquals(4, c.get("linhas_lidas"));
        assertEquals(1, c.get("linhas_rejeitadas"));
        assertEquals(1, c.get("fora_catalogo"));
        assertTrue(c.get("r").toString().contains("VISITA IMPRODUTIVA"), "texto fora do de-para aparece no relatorio");
        assertTrue(c.get("r").toString().contains("Sem ORDEM DESCONEXÃO"), "rejeitada com motivo");
        assertEquals(2, jdbc.queryForObject("select sum(sem_contato) from agg_f1_01_sem_contato", Integer.class));
        assertEquals("FICTICIA", base.tipoBase());

        // Aura: uma linha casa com 1-NX, outra nao tem ordem
        String aura = csv(Layout.AURA, List.of(
                m("telefone recebido", "5511900000001", "telefone válido", "5511900000001", "status", "Cliente já devolveu",
                        "Data de envio", "2025-03-12 12:19", "ordem", "1-NX", "nome", "CLIENTE FICTICIO 1", "email", "cliente1@exemplo.invalid",
                        "data_selecionada", "qui 13/03/2025", "inadimplente", "Nao", "codigo_postagem", "N/A", "complemento", "AP 3"),
                m("telefone recebido", "5511900000002", "status", "Cliente agendou coleta", "Data de envio", "2025-03-12 12:19",
                        "ordem", "9-NX")));
        long idAura = carregar(Layout.AURA, aura, true);
        var ca = jdbc.queryForMap("select linhas_sem_ordem, duplicados from carga where id = ?", idAura);
        assertEquals(1, ca.get("linhas_sem_ordem"));
        var o1 = jdbc.queryForMap("select contatos_aura, devolvido_segundo_aura, primeiro_contato_em is not null pc from ordem where ordem_id_bi = '1-NX'");
        assertEquals(1, o1.get("contatos_aura"));
        assertEquals(true, o1.get("devolvido_segundo_aura"));
        assertEquals(true, o1.get("pc"));
        assertEquals("JA_DEVOLVIDO", jdbc.queryForObject("select status_normalizado from contato_aura", String.class));
        assertEquals(1, jdbc.queryForObject("select sum(sem_contato) from agg_f1_01_sem_contato", Integer.class),
                "linha da Aura conta como contato");
        assertEquals(0, jdbc.queryForObject("select count(*) from information_schema.columns where table_name = 'raw_aura' "
                + "and column_name in ('nome','logradouro','numero','complemento','bairro','cep')", Integer.class), "raw sem nome nem endereco");
        long idAura2 = carregar(Layout.AURA, aura, true);
        assertEquals(1, jdbc.queryForObject("select duplicados from carga where id = ?", Integer.class, idAura2), "reimportar nao duplica");
        assertEquals(1, conta("contato_aura"));

        // Cerca: uma dentro do raio, uma sem coordenadas, uma que nao e reversa
        String cerca = csv(Layout.CERCA, List.of(
                m("Número Pedido", "2-NX", "Transportadora", "CSS Solutions", "ID Transportadora", "72", "Tipo Pedido", "Pedido Reversa",
                        "Última Ocorrência", "Material coletado pelo técnico", "Data Ocorrência", "15/03/2025", "Hora Ocorrência", "10:00:00",
                        "Latitude Ocorrência", "-12,9576285115", "Longitude Ocorrência", "-38,5482415786", "Distância (metros)", "197,35",
                        "Raio Configurado (metros)", "300", "Status", "Dentro do raio", "Foi Insucesso", "Não"),
                m("Número Pedido", "1-NX", "Transportadora", "CORREIOS PAP", "ID Transportadora", "901", "Tipo Pedido", "Pedido Reversa",
                        "Última Ocorrência", "Cliente Ausente", "Data Ocorrência", "20/03/2025", "Hora Ocorrência", "09:30:00",
                        "Latitude Ocorrência", "0,0000000000", "Longitude Ocorrência", "0,0000000000", "Status", "Sem coordenadas",
                        "Foi Insucesso", "Sim"),
                m("Número Pedido", "3-NX", "Tipo Pedido", "Pedido Venda", "Status", "Dentro do raio", "Data Ocorrência", "20/03/2025")));
        long idCerca = carregar(Layout.CERCA, cerca, true);
        assertEquals(2, conta("ocorrencia_toolbox"));
        assertEquals(1, jdbc.queryForObject("select linhas_rejeitadas from carga where id = ?", Integer.class, idCerca));
        assertEquals("SEM_COORDENADAS", jdbc.queryForObject("select ultima_posicao_toolbox from ordem where ordem_id_bi = '1-NX'", String.class));
        assertNull(jdbc.queryForObject("select lat_ocorrencia from ocorrencia_toolbox where posicao = 'SEM_COORDENADAS'", Double.class));
        assertEquals("CORREIOS PAP", jdbc.queryForObject("select p.nome_normalizado from ocorrencia_toolbox t join parceiro p on p.id = t.parceiro_id "
                + "where t.posicao = 'SEM_COORDENADAS'", String.class), "transportadora casa com o parceiro pelo nome");
        assertEquals("REGULAR", jdbc.queryForObject("select tipo from parceiro where nome_normalizado = 'CORREIOS PAP'", String.class),
                "Correios PAP faz porta a porta");

        // Cobertura: os quinze pontos, campo pessoal sem valores
        assertEquals(15, ((List<?>) cobertura.porPonto().get("pontos")).size());
        assertNull(cobertura.campo("ORDEM", "COMPLEMENTO").get("valores"));
        assertNotNull(cobertura.campo("ORDEM", "STATUS_COLETA_VIS1").get("valores"));

        // Apagar: tudo some, de-para, parametro e o registro da limpeza ficam
        int limpezas = conta("limpeza_base");
        base.apagar("teste", BaseService.Escopo.TUDO);
        assertEquals(0, conta("ordem"));
        assertEquals(0, conta("carga"));
        assertEquals(0, conta("parceiro"));
        assertEquals(0, jdbc.queryForObject("select coalesce(sum(ordens), 0) from agg_f1_01_sem_contato", Integer.class));
        assertEquals(9, conta("de_para_resultado_visita"));
        assertTrue(conta("parametro") >= 11);
        assertEquals(limpezas + 1, conta("limpeza_base"));
        assertEquals("FICTICIA", jdbc.queryForObject("select tipo_base from limpeza_base order by id desc limit 1", String.class));
        assertNull(base.tipoBase());
    }

    @Test
    void recusaCabecalhoDivergenteForaDeOrdemEMistura() {
        var semCluster = csv(Layout.ORDEM, ORDENS).replaceFirst(";CLUSTER;", ";CLUSTERX;");
        var e = assertThrows(RecusaCarga.class, () -> carregar(Layout.ORDEM, semCluster, true));
        assertEquals(List.of("CLUSTER"), e.faltando());
        assertEquals(List.of("CLUSTERX"), e.sobrando());
        assertEquals(0, conta("carga"), "nada gravado");

        assertThrows(RecusaCarga.class, () -> carregar(Layout.AURA, csv(Layout.AURA, List.of()), true), "Aura antes da base por ordem");

        carregar(Layout.ORDEM, csv(Layout.ORDEM, ORDENS), true);
        var mistura = assertThrows(RecusaCarga.class, () -> carregar(Layout.ORDEM, csv(Layout.ORDEM, ORDENS), false));
        assertTrue(mistura.getMessage().startsWith("Apague a base atual"));
    }

    static Map<String, String> m(String... kv) {
        Map<String, String> r = new java.util.HashMap<>();
        for (int i = 0; i < kv.length; i += 2) r.put(kv[i], kv[i + 1]);
        return r;
    }

    private int conta(String tabela) {
        return jdbc.queryForObject("select count(*) from " + tabela, Integer.class);
    }
}
