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

    /** FICTICIA, REAL, ou null sem base. Se houver mistura (cargas antigas), vale REAL: o cuidado maior. */
    public String tipoBase() {
        Map<String, Object> r = jdbc.queryForMap(
                "select count(*) n, bool_and(sintetica) todas from carga where concluida_em is not null");
        if (((Number) r.get("n")).longValue() == 0) return null;
        return Boolean.TRUE.equals(r.get("todas")) ? FICTICIA : REAL;
    }

    public boolean temOrdens() {
        return Boolean.TRUE.equals(jdbc.queryForObject("select exists (select 1 from ordem)", Boolean.class));
    }

    /** Data de corte da base: a da ultima carga da base por ordem. */
    public LocalDate dataCorte() {
        List<Date> d = jdbc.queryForList("select data_corte from carga where tipo = 'BI' and concluida_em is not null "
                + "and data_corte is not null order by concluida_em desc limit 1", Date.class);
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
        m.put("cargas", conta("carga"));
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

    /**
     * Apaga toda a base numa transacao (tela T2). Preserva usuario, parametro, de-para, ponto e o proprio registro de
     * limpezas. Parceiros criados pelas cargas saem junto; os informados pela Vivo ficam.
     */
    @Transactional
    public Map<String, Object> apagar(String usuario) {
        String tipo = tipoBase();
        if (tipo == null && !temOrdens()) throw new RecusaCarga(HttpStatus.CONFLICT, "Nenhuma base carregada. Não há o que apagar.");
        Map<String, Long> antes = contagens();
        jdbc.execute("""
            truncate table integracao_simulada, acao_lote_ordem, acao_lote, contato_aura, ocorrencia_toolbox,
              evento_despacho, evento, tentativa, ordem_opl, ordem_contato, comunicacao, ordem, ordem_mapeamento,
              cobertura_campo, raw_bi, raw_evento, raw_coleta, raw_ordem_opl, raw_aura, raw_cerca, carga,
              equipamento, cliente, ativo_contabil, perfil, perfil_tentativa, ordem_estado
            restart identity""");
        jdbc.update("delete from de_para_cluster where origem <> 'INFORMADO_VIVO'");
        jdbc.update("delete from parceiro p where p.tipo_origem <> 'INFORMADO_VIVO' "
                + "and not exists (select 1 from custo_parceiro c where c.parceiro_id = p.id)");
        agregacao.refresh();
        jdbc.update("insert into limpeza_base (usuario, tipo_base, contagens) values (?, ?, cast(? as jsonb))",
                usuario, tipo == null ? REAL : tipo, json(antes));
        log.info("base apagada por {}: {} ordens", usuario, antes.get("ordens"));
        Map<String, Object> r = new LinkedHashMap<>();
        r.put("apagado", antes);
        r.put("tipoBase", tipo);
        return r;
    }

    /** Lotes registrados, para exportar antes de apagar. So identificadores de ordem, nunca dado pessoal. */
    public List<Map<String, Object>> lotes() {
        return jdbc.queryForList("""
            select a.id lote, a.criada_em, a.usuario, a.frente, a.ponto_numero ponto, a.acao, a.simulado, a.piloto,
                   o.ordem_id_bi ordem, ao.grupo, ao.aceita, ao.motivo_recusa, i.sistema, i.protocolo, i.situacao
            from acao_lote a
            left join acao_lote_ordem ao on ao.acao_lote_id = a.id
            left join ordem o on o.id = ao.ordem_id
            left join integracao_simulada i on i.acao_lote_id = a.id
            order by a.id, o.ordem_id_bi""");
    }

    public void marcarParceirosFicticios() {
        // docs/13, secao 3: na base ficticia RL e TOTAL EXPRESS atuam como especializados. Classificacao ficticia, editavel.
        jdbc.update("update parceiro set tipo = 'ESPECIALIZADO', tipo_origem = 'FICTICIO', alterado_por = 'base ficticia', "
                + "alterado_em = now() where nome_normalizado in ('RL', 'TOTAL EXPRESS') and tipo_origem <> 'INFORMADO_VIVO'");
    }

    private static String json(Object o) {
        try { return JSON.writeValueAsString(o); } catch (Exception e) { return "{}"; }
    }
}
