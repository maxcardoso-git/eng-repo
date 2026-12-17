package br.com.eng.recupera.base;

import br.com.eng.recupera.agregacao.AgregacaoService;
import br.com.eng.recupera.importacao.CargaRepository;
import br.com.eng.recupera.importacao.Layout;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.sql.Date;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * A base carregada como um todo (tela Dados): tipo (ficticia ou real), data de corte, ultima carga de cada arquivo e
 * a limpeza completa. A data de corte e a maior data encontrada na base por ordem, nunca o relogio do servidor.
 */
@Service
public class BaseService {
    private static final Logger log = LoggerFactory.getLogger(BaseService.class);
    private static final ObjectMapper JSON = new ObjectMapper();
    public static final String FICTICIA = "FICTICIA", REAL = "REAL";

    private final JdbcTemplate jdbc;
    private final CargaRepository cargas;
    private final AgregacaoService agregacao;

    public BaseService(JdbcTemplate jdbc, CargaRepository cargas, AgregacaoService agregacao) {
        this.jdbc = jdbc; this.cargas = cargas; this.agregacao = agregacao;
    }

    /** FICTICIA, REAL, ou null sem carga. Ficticia e real nunca se misturam (docs/15, secao 7). */
    public String tipoBase() {
        var l = jdbc.queryForList("select distinct tipo from carga_base", String.class);
        return l.isEmpty() ? null : l.contains(REAL) ? REAL : FICTICIA;
    }

    public boolean temOrdens() {
        return Boolean.TRUE.equals(jdbc.queryForObject("select exists (select 1 from ordem)", Boolean.class));
    }

    /** Data de referencia da carga em uso ("Dados ate"): a da carga mais recente. */
    public LocalDate dataCorte() {
        List<Date> d = jdbc.queryForList("select dados_ate from carga_base order by dados_ate desc, id desc limit 1", Date.class);
        return d.isEmpty() ? null : d.get(0).toLocalDate();
    }

    /**
     * Maior data de evento da ordem na base. Datas depois de hoje sao erro de digitacao na origem e ficam de fora:
     * o relogio so serve de limite, nunca de referencia.
     */
    public LocalDate calcularDataCorte() {
        Date d = jdbc.queryForObject("""
            select max(d) from (
              select unnest(array[data_desconexao, data_envio_motor, data_envio, data_despacho, data_coleta, data_devolucao_cd,
                                  dt_ult_ocorrencia, dt_ult_ocorrencia_vis, data_ult_desp]) d from ordem
              union all select data from tentativa) x
            where d <= current_date""", Date.class);
        return d == null ? null : d.toLocalDate();
    }

    public Map<String, Long> contagens() {
        Map<String, Long> m = new LinkedHashMap<>();
        m.put("ordens", conta("ordem"));
        m.put("tentativas", conta("tentativa"));
        m.put("eventos", conta("evento"));
        m.put("contatosAura", conta("contato_aura"));
        m.put("ocorrenciasCerca", conta("ocorrencia_toolbox"));
        m.put("cargas", conta("carga_base"));
        m.put("arquivos", conta("carga"));
        m.put("lotes", conta("acao_lote"));
        m.put("integracoes", conta("integracao_simulada"));
        return m;
    }

    private long conta(String tabela) {
        Long n = jdbc.queryForObject("select count(*) from " + tabela, Long.class);
        return n == null ? 0 : n;
    }

    public Map<String, Object> estado() {
        Map<String, Object> m = new LinkedHashMap<>();
        String tipo = tipoBase();
        boolean temOrdens = temOrdens();
        m.put("vazia", tipo == null);
        m.put("tipo", tipo);
        m.put("dataCorte", dataCorte());
        m.put("cargas", conta("carga_base"));
        Map<String, Object> ultima = cargas.ultima();
        m.put("ultimaCargaEm", ultima.get("concluida_em"));
        m.put("ordens", conta("ordem"));

        Map<String, Map<String, Object>> porTipo = new LinkedHashMap<>();
        for (Map<String, Object> c : cargas.ultimasPorTipo()) porTipo.put((String) c.get("tipo"), c);
        List<Map<String, Object>> arquivos = new ArrayList<>();
        for (Layout l : Layout.values()) {
            Map<String, Object> a = new LinkedHashMap<>();
            a.put("tipo", l.caminho());
            a.put("rotulo", l.rotulo());
            a.put("habilitado", l == Layout.ORDEM || temOrdens);
            Map<String, Object> c = porTipo.get(l.tipoCarga());
            a.put("carga", c == null ? null : carga(c));
            arquivos.add(a);
        }
        m.put("arquivos", arquivos);
        return m;
    }

    /** Carga para a API, em camelCase, com o relatorio de qualidade ja como objeto. */
    public static Map<String, Object> carga(Map<String, Object> c) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("id", c.get("id"));
        m.put("arquivo", c.get("arquivo"));
        Layout l = Layout.doTipoCarga((String) c.get("tipo"));
        m.put("tipo", l == null ? c.get("tipo") : l.caminho());
        m.put("rotulo", l == null ? c.get("tipo") : l.rotulo());
        m.put("linhasLidas", c.get("linhas_lidas"));
        m.put("linhasRejeitadas", c.get("linhas_rejeitadas"));
        m.put("duplicados", c.get("duplicados"));
        m.put("datasCorrigidas", c.get("datas_corrigidas"));
        m.put("linhasSemOrdem", c.get("linhas_sem_ordem"));
        m.put("foraCatalogo", c.get("fora_catalogo"));
        m.put("iniciadaEm", c.get("iniciada_em"));
        m.put("concluidaEm", c.get("concluida_em"));
        m.put("dataCorte", c.get("data_corte"));
        m.put("sintetica", c.get("sintetica"));
        m.put("usuario", c.get("usuario"));
        Object rel = c.get("relatorio");
        try {
            m.put("relatorio", rel == null ? Map.of() : JSON.readValue(rel.toString(), new TypeReference<Map<String, Object>>() {}));
        } catch (Exception e) {
            m.put("relatorio", Map.of());
        }
        return m;
    }

    /** O que apagar (docs/15, secao 7): so as cargas, guardando as acoes registradas, ou tudo, inclusive as acoes. */
    public enum Escopo { CARGAS, TUDO }

    /**
     * Apaga numa transacao. CARGAS: as cargas e a base (tabelas de trabalho, fotografias, arquivos); as acoes ficam e passam a
     * ser medidas contra as proximas cargas. TUDO: tambem acoes, integracoes e tarefas dos destinos. Ficam sempre usuario,
     * parametro e seu historico, de-para, situacoes e o registro de limpezas.
     */
    @Transactional
    public Map<String, Object> apagar(String usuario, Escopo escopo) {
        String tipo = tipoBase();
        boolean temAcoes = conta("acao_lote") > 0;
        if (tipo == null && !temOrdens() && (escopo == Escopo.CARGAS || !temAcoes))
            throw new RecusaCarga(HttpStatus.CONFLICT, "Nenhuma base carregada. Não há o que apagar.");
        Map<String, Long> antes = contagens();
        for (String t : CargaBaseService.TABELAS_DA_BASE) jdbc.update("delete from " + t);
        jdbc.update("delete from carga_ordem");
        jdbc.update("delete from carga");
        jdbc.update("delete from carga_base");
        jdbc.update("delete from equipamento");
        jdbc.update("delete from cliente");
        jdbc.update("delete from ativo_contabil");
        if (escopo == Escopo.TUDO) {
            for (String t : ACOES) jdbc.update("delete from " + t);
        }
        jdbc.update("delete from de_para_cluster where origem <> 'INFORMADO_VIVO'");
        jdbc.update("delete from parceiro p where p.tipo_origem <> 'INFORMADO_VIVO' "
                + "and not exists (select 1 from custo_parceiro c where c.parceiro_id = p.id)");
        agregacao.refresh();
        Map<String, Object> registro = new LinkedHashMap<>(antes);
        registro.put("escopo", escopo.name());
        jdbc.update("insert into limpeza_base (usuario, tipo_base, contagens) values (?, ?, cast(? as jsonb))",
                usuario, tipo == null ? REAL : tipo, json(registro));
        log.info("base apagada por {} ({}): {} ordens, {} cargas", usuario, escopo, antes.get("ordens"), antes.get("cargas"));
        Map<String, Object> r = new LinkedHashMap<>();
        r.put("apagado", antes);
        r.put("escopo", escopo.name());
        r.put("tipoBase", tipo);
        return r;
    }

    /** Acoes e o que delas decorre: so saem em "apagar tudo". As tabelas que ainda nao existirem sao ignoradas. */
    static final List<String> ACOES = List.of("destino_tarefa", "integracao_simulada", "acao_lote_ordem", "acao_lote");

    /** Lotes registrados, para exportar antes de apagar. So identificadores de ordem, nunca dado pessoal. */
    public List<Map<String, Object>> lotes() {
        return jdbc.queryForList("""
            select a.id lote, a.criada_em, a.usuario, a.frente, a.ponto_numero ponto, a.acao, a.simulado, a.piloto,
                   ao.ordem, ao.grupo, t.destino sistema, t.protocolo, t.situacao, t.complemento, a.encerrada_em
            from acao_lote a
            left join acao_lote_ordem ao on ao.acao_lote_id = a.id
            left join destino_tarefa t on t.acao_lote_id = a.id
            order by a.id, ao.ordem""");
    }

    private static String json(Object o) {
        try { return JSON.writeValueAsString(o); } catch (Exception e) { return "{}"; }
    }
}
