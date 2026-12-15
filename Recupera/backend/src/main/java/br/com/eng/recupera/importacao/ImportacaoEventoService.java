package br.com.eng.recupera.importacao;

import br.com.eng.recupera.config.RecuperaProperties;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Timestamp;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import static br.com.eng.recupera.importacao.Normalizador.*;

/**
 * Log de eventos (aba RETORNOS_IOP): arquivo -> raw_evento -> evento, evento_despacho.
 * Trata: "NULL" como texto, categoria, erro de sistema, inversao dia/mes (com a desconexao da ordem), duplicados.
 * A ordem e localizada por ordem_id_evento (igual ao ORDEM do log), por ordem_mapeamento, ou por ordem_id_bi.
 */
@Service
public class ImportacaoEventoService implements Importador {
    private static final Logger log = LoggerFactory.getLogger(ImportacaoEventoService.class);
    private final JdbcTemplate jdbc;
    private final RecuperaProperties props;

    public ImportacaoEventoService(JdbcTemplate jdbc, RecuperaProperties props) {
        this.jdbc = jdbc; this.props = props;
    }

    private record OrdemRef(long id, LocalDate desconexao) {}

    @Override public Layout layout() { return Layout.EVENTOS; }

    @Override
    public Resultado importar(long cargaId, Planilha planilha, RelatorioCarga relatorio, Progresso progresso) {
        progresso.fase("LENDO");
        var res = CsvRaw.carregar(jdbc, planilha, "raw_evento", CsvRaw.colunas(jdbc, "raw_evento"), cargaId, props.carga().lote(), Map.of(), progresso);
        relatorio.colunasIgnoradas(res.colunasIgnoradas());

        progresso.fase("GRAVANDO");
        var parceiros = new ParceiroCache(jdbc);
        Map<String, OrdemRef> ordens = new HashMap<>();
        jdbc.query("select id, data_desconexao, ordem_id_evento, ordem_id_bi from ordem", rs -> {
            var ref = new OrdemRef(rs.getLong(1), rs.getDate(2).toLocalDate());
            if (rs.getString(3) != null) ordens.put(rs.getString(3), ref);
            if (rs.getString(4) != null) ordens.putIfAbsent(rs.getString(4), ref);
        });
        jdbc.query("select m.ordem_id_evento, o.id, o.data_desconexao from ordem_mapeamento m join ordem o on o.ordem_id_bi = m.ordem_id_bi",
                rs -> { ordens.put(rs.getString(1), new OrdemRef(rs.getLong(2), rs.getDate(3).toLocalDate())); });

        int[] corrigidas = {0};
        List<Object[]> eventos = new ArrayList<>(), despachos = new ArrayList<>();

        jdbc.setFetchSize(props.carga().lote());
        jdbc.query("select * from raw_evento where carga_id = ? order by linha", rs -> {
            try {
                linha(rs, cargaId, ordens, parceiros, eventos, despachos, corrigidas);
            } catch (Exception e) {
                relatorio.rejeitar(e);
            }
            if (eventos.size() >= props.carga().lote()) gravar(eventos, despachos);
        }, cargaId);
        gravar(eventos, despachos);

        // ordem_id_evento da ordem: preencher quando o evento casou pela chave da base por ordem ou pelo mapeamento
        jdbc.update("update ordem o set ordem_id_evento = e.ordem_id_evento from evento e where e.ordem_id = o.id and o.ordem_id_evento is null");

        int duplicados = deduplicar(cargaId);
        Integer semOrdem = jdbc.queryForObject("select count(*) from evento where carga_id = ? and ordem_id is null", Integer.class, cargaId);
        log.info("carga {}: {} linhas, {} rejeitadas, {} duplicados, {} datas corrigidas",
                cargaId, res.linhas(), relatorio.rejeitadas(), duplicados, corrigidas[0]);
        return new Resultado(res.linhas(), duplicados, corrigidas[0], semOrdem == null ? 0 : semOrdem, res.preenchidos());
    }

    private void linha(ResultSet rs, long cargaId, Map<String, OrdemRef> ordens, ParceiroCache parceiros,
                       List<Object[]> eventos, List<Object[]> despachos, int[] corrigidas) throws SQLException {
        Integer id = inteiro(rs.getString("ID"));
        String ordemEvento = texto(rs.getString("ORDEM"));
        if (id == null) throw new IllegalArgumentException("ID vazio ou ilegível");
        if (ordemEvento == null) throw new IllegalArgumentException("Sem ORDEM");
        OrdemRef ref = ordens.get(ordemEvento);

        LocalDateTime dataEvento = dataHora(rs.getString("DATA_EVENTO"));
        LocalDateTime dataInput = dataHora(rs.getString("DATA_INPUT"));
        boolean corrigida = false;
        if (ref != null && dataEvento != null) {
            LocalDate c = corrigirDiaMes(dataEvento.toLocalDate(), ref.desconexao(), dataInput == null ? null : dataInput.toLocalDate());
            if (c != null) { dataEvento = c.atTime(dataEvento.toLocalTime()); corrigida = true; corrigidas[0]++; }
        }
        String bruto = texto(rs.getString("RETORNO_IOP_COMPLETO"));
        JsonDespacho j = JsonDespacho.de(bruto);
        String macro = chave(rs.getString("MACROETAPA")), evento = texto(rs.getString("EVENTO")), status = texto(rs.getString("STATUS"));
        String categoria = categoria(macro, evento);

        eventos.add(new Object[]{(long) id, cargaId, ref == null ? null : ref.id(), ordemEvento, macro, chave(rs.getString("TIPO_ORDEM")),
                dataEvento == null ? null : Timestamp.valueOf(dataEvento), corrigida,
                dataInput == null ? null : Timestamp.valueOf(dataInput), evento, status, texto(rs.getString("ORIGEM")), categoria,
                erroSistema(status, j == null ? null : j.resultado())});
        if (j != null) {
            despachos.add(new Object[]{(long) id, parceiros.idPorCodigo(j.codigoOpl(), j.nomeOpl()), j.codigoOpl(), j.nomeOpl(),
                    j.numeroSerie(), j.modelo(), j.tipoProduto(), j.prazoDiasUteis(), j.motivoDevolucao(), j.portabilidade(),
                    j.adimplente(), j.segmentoCliente(), j.centroDistribuicao(), j.resultado(), j.erro()});
        }
    }

    private void gravar(List<Object[]> eventos, List<Object[]> despachos) {
        if (eventos.isEmpty()) return;
        jdbc.batchUpdate("insert into evento (id, carga_id, ordem_id, ordem_id_evento, macroetapa, tipo_ordem, data_evento, "
                + "data_evento_corrigida, data_input, evento, status, origem, categoria, erro_sistema) values (?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
                + "on conflict (id) do update set carga_id = excluded.carga_id, ordem_id = excluded.ordem_id, macroetapa = excluded.macroetapa, "
                + "tipo_ordem = excluded.tipo_ordem, data_evento = excluded.data_evento, data_evento_corrigida = excluded.data_evento_corrigida, "
                + "data_input = excluded.data_input, evento = excluded.evento, status = excluded.status, origem = excluded.origem, "
                + "categoria = excluded.categoria, erro_sistema = excluded.erro_sistema, duplicado_de = null", eventos);
        jdbc.batchUpdate("insert into evento_despacho (evento_id, parceiro_id, codigo_opl, nome_opl, numero_serie, modelo, tipo_produto, "
                + "prazo_dias_uteis, motivo_devolucao, portabilidade, adimplente, segmento_cliente, centro_distribuicao, resultado, erro) "
                + "values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) on conflict (evento_id) do update set parceiro_id = excluded.parceiro_id, "
                + "numero_serie = excluded.numero_serie, modelo = excluded.modelo, tipo_produto = excluded.tipo_produto, "
                + "resultado = excluded.resultado, erro = excluded.erro", despachos);
        eventos.clear(); despachos.clear();
    }

    /** Regra 2 do dicionario: mesmo ordem, evento, status e data_input ao segundo. Mantem o menor id. */
    private int deduplicar(long cargaId) {
        return jdbc.update("""
            update evento e set duplicado_de = d.menor
            from (select ordem_id_evento, evento, status, date_trunc('second', data_input) di, min(id) menor
                  from evento where carga_id = ? group by 1,2,3,4 having count(*) > 1) d
            where e.carga_id = ? and e.ordem_id_evento = d.ordem_id_evento and e.evento is not distinct from d.evento
              and e.status is not distinct from d.status and date_trunc('second', e.data_input) is not distinct from d.di
              and e.id <> d.menor
            """, cargaId, cargaId);
    }
}
