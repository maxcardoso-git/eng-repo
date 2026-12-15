package br.com.eng.recupera.importacao;

import br.com.eng.recupera.config.RecuperaProperties;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

import java.sql.ResultSet;
import java.sql.SQLException;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

import static br.com.eng.recupera.importacao.Normalizador.*;

/**
 * Base por ordem (uma linha por ordem): arquivo -> raw_bi -> ordem, ordem_contato, tentativa (1, 2, 3 e M3), parceiro.
 * Reimportar a mesma ordem atualiza (upsert por ordem_id_bi). Sucesso e motivo da tentativa vem do de-para, no recalculo.
 */
@Service
public class ImportacaoBiService implements Importador {
    private static final Logger log = LoggerFactory.getLogger(ImportacaoBiService.class);
    private final JdbcTemplate jdbc;
    private final RecuperaProperties props;

    public ImportacaoBiService(JdbcTemplate jdbc, RecuperaProperties props) {
        this.jdbc = jdbc; this.props = props;
    }

    @Override public Layout layout() { return Layout.ORDEM; }

    @Override
    public Resultado importar(long cargaId, Planilha planilha, RelatorioCarga relatorio, Progresso progresso) {
        progresso.fase("LENDO");
        var res = CsvRaw.carregar(jdbc, planilha, "raw_bi", CsvRaw.colunas(jdbc, "raw_bi"), cargaId, props.carga().lote(), Map.of(), progresso);
        relatorio.colunasIgnoradas(res.colunasIgnoradas());

        progresso.fase("GRAVANDO");
        var parceiros = new ParceiroCache(jdbc);
        List<Object[]> ordens = new ArrayList<>(), contatos = new ArrayList<>(), tentativas = new ArrayList<>();

        jdbc.setFetchSize(props.carga().lote());
        jdbc.query("select * from raw_bi where carga_id = ? order by linha", rs -> {
            try {
                linha(rs, cargaId, parceiros, ordens, contatos, tentativas);
            } catch (Exception e) {
                relatorio.rejeitar(e);
                // nunca logar o conteudo da linha: dado pessoal
            }
            if (ordens.size() >= props.carga().lote()) { gravar(ordens, contatos, tentativas); }
        }, cargaId);
        gravar(ordens, contatos, tentativas);
        log.info("carga {}: {} linhas, {} rejeitadas", cargaId, res.linhas(), relatorio.rejeitadas());
        return new Resultado(res.linhas(), 0, 0, 0, res.preenchidos());
    }

    private void linha(ResultSet rs, long cargaId, ParceiroCache parceiros, List<Object[]> ordens, List<Object[]> contatos,
                       List<Object[]> tentativas) throws SQLException {
        String idBi = texto(rs.getString("ORDEM DESCONEXÃO"));
        LocalDate desconexao = data(rs.getString("DATA_DESCONEXAO"));
        if (idBi == null) throw new IllegalArgumentException("Sem ORDEM DESCONEXÃO");
        if (desconexao == null) throw new IllegalArgumentException("DATA_DESCONEXAO vazia ou ilegível");

        ordens.add(new Object[]{
                cargaId, idBi, desconexao, data(rs.getString("DATA_ENVIO_MOTOR")), data(rs.getString("DATA_ENVIO")),
                data(rs.getString("DATA_DESPACHO")), data(rs.getString("DATA_COLETA")), data(rs.getString("DATA_DEVOLUCAO_CD")),
                desconexao.withDayOfMonth(1),
                texto(rs.getString("CLUSTER")), texto(rs.getString("REGIONAL")), texto(rs.getString("UF")), texto(rs.getString("CIDADE")),
                chave(rs.getString("SITUACAO_CLIENTE")), texto(rs.getString("ORIGEM_DESCONEXAO")), texto(rs.getString("TIPO_MATERIAL")),
                n(inteiro(rs.getString("QTDE_HGU"))), n(inteiro(rs.getString("QTDE_IPTV"))), n(inteiro(rs.getString("QTDE_IPTV4"))),
                n(inteiro(rs.getString("QTDE_WIFI6"))), n(inteiro(rs.getString("QTDE_NI"))), n(inteiro(rs.getString("QTDE_EQUIP"))),
                tipoDomicilio(rs.getString("COMPLEMENTO"), rs.getString("BLOCO")),
                Boolean.TRUE.equals(simNao(rs.getString("COLETADO"))),
                chave(rs.getString("STATUS_RETENCAO")), chave(rs.getString("TIPO_RETENCAO")), chave(rs.getString("CANAL_RETENCAO")), texto(rs.getString("DETALHE_RETIDO")),
                parceiros.id(rs.getString("PARCEIRO_INICIAL")), parceiros.id(rs.getString("PARCEIRO_FINAL")),
                parceiros.id(rs.getString("PARCEIRO_COLETA")), parceiros.id(rs.getString("PARCEIRO_ULT_AGENDAMENTO")),
                chave(rs.getString("SITUACAO_AGENDAMENTO")), simNao(rs.getString("AGENDA_CUMPRIDA")), simNao(rs.getString("ORDEM_AGENDAVEL")),
                simNao(rs.getString("FLAG_AGENDADO_DEMANDA")), data(rs.getString("DATA_AGENDADA_DEMANDA")), data(rs.getString("DATA_ULT_AGENDAMENTO")),
                chave(rs.getString("EMPRESA_AGENDADORA")),
                n(inteiro(rs.getString("QTDE_CONTATO_CLIENTE"))), n(inteiro(rs.getString("QTDE_TOT_VISITA"))), texto(rs.getString("QTDE_VISITA")),
                chave(rs.getString("STATUS_ULTIMA_VISITA")), chave(rs.getString("STATUS_ULTIMA_VISITA")),
                chave(rs.getString("SLA_VISITA")), chave(rs.getString("PRAZO_CUMPRIDO")), chave(rs.getString("COBERTURA_PAP_DESPACHADO")),
                chave(rs.getString("STATUS_ALOCACAO")), chave(rs.getString("STATUS_REALOCACAO")),
                data(rs.getString("DT_ULT_OCORRENCIA")), data(rs.getString("DT_ULT_OCORRENCIA_VIS")), data(rs.getString("DATA_ULT_DESP")),
                inteiro(rs.getString("AGING_DESCONEXAO_ENVIO_MOTOR")), inteiro(rs.getString("AGING_ENVIO_MOTOR_DESPACHO")),
                inteiro(rs.getString("AGING_DESPACHO_VIS1")), inteiro(rs.getString("AGING_VIS1_VIS2")), inteiro(rs.getString("AGING_VIS2_VIS3")),
                inteiro(rs.getString("AGING_VIS3_ULT_VIS")), inteiro(rs.getString("AGING_DESPACHO_COLETA")), inteiro(rs.getString("AGING_DATA_VIS1_COLETA")),
                inteiro(rs.getString("AGING_COLETA_DEVOLUCAO_CD")), inteiro(rs.getString("AGING_DESCONEXAO_DESPACHO")),
                inteiro(rs.getString("AGING_DESPACHO_VIS2")), inteiro(rs.getString("AGING_DESPACHO_VIS3")), inteiro(rs.getString("TMA")),
                data(rs.getString("DATA_RETENCAO_AGENDAMENTO")),
        });
        contatos.add(new Object[]{idBi, texto(rs.getString("TELEFONE_CELULAR")), texto(rs.getString("RUA")), texto(rs.getString("NUMERO")),
                texto(rs.getString("COMPLEMENTO")), texto(rs.getString("BAIRRO")), texto(rs.getString("BLOCO")), texto(rs.getString("CEP"))});

        String agendada = chave(rs.getString("SITUACAO_AGENDAMENTO"));
        Boolean foiAgendada = agendada == null ? null : agendada.equals("AGENDADO");
        String[][] visitas = {{"DATA_VIS1", "EMPRESA_VIS1", "STATUS_COLETA_VIS1"}, {"DATA_VIS2", "EMPRESA_VIS2", "STATUS_COLETA_VIS2"},
                {"DATA_VIS3", "EMPRESA_VIS3", "STATUS_COLETA_VIS3"}, {"DATA_VIS_M3", "EMPRESA_VIS_M3", "STATUS_COLETA_VIS_M3"}};
        for (int i = 0; i < visitas.length; i++) {
            LocalDate d = data(rs.getString(visitas[i][0]));
            String resultado = chave(rs.getString(visitas[i][2]));
            if (d == null && resultado == null) continue;
            tentativas.add(new Object[]{idBi, i + 1, d, parceiros.id(rs.getString(visitas[i][1])), resultado, false, foiAgendada});
        }
    }

    private static int n(Integer v) { return v == null ? 0 : v; }

    private void gravar(List<Object[]> ordens, List<Object[]> contatos, List<Object[]> tentativas) {
        if (ordens.isEmpty()) return;
        jdbc.batchUpdate(SQL_ORDEM, ordens);
        jdbc.batchUpdate("insert into ordem_contato (ordem_id, telefone, rua, numero, complemento, bairro, bloco, cep) "
                + "select id, ?, ?, ?, ?, ?, ?, ? from ordem where ordem_id_bi = ? "
                + "on conflict (ordem_id) do update set telefone = excluded.telefone, rua = excluded.rua, numero = excluded.numero, "
                + "complemento = excluded.complemento, bairro = excluded.bairro, bloco = excluded.bloco, cep = excluded.cep",
                contatos.stream().map(c -> new Object[]{c[1], c[2], c[3], c[4], c[5], c[6], c[7], c[0]}).toList());
        jdbc.batchUpdate("insert into tentativa (ordem_id, numero, data, parceiro_id, resultado, sucesso, agendada, fonte) "
                + "select id, ?, ?, ?, ?, ?, ?, 'BI' from ordem where ordem_id_bi = ? "
                + "on conflict (ordem_id, numero, fonte) do update set data = excluded.data, parceiro_id = excluded.parceiro_id, "
                + "resultado = excluded.resultado, sucesso = excluded.sucesso, agendada = excluded.agendada",
                tentativas.stream().map(t -> new Object[]{t[1], t[2], t[3], t[4], t[5], t[6], t[0]}).toList());
        ordens.clear(); contatos.clear(); tentativas.clear();
    }

    private static final String SQL_ORDEM = """
        insert into ordem (carga_id, ordem_id_bi, data_desconexao, data_envio_motor, data_envio, data_despacho, data_coleta,
          data_devolucao_cd, safra_mes, cluster, regional, uf, cidade, situacao_cliente, origem_desconexao, tipo_material,
          qtde_hgu, qtde_iptv, qtde_iptv4, qtde_wifi6, qtde_ni, qtde_equip, tipo_domicilio, coletado,
          status_retencao, tipo_retencao, canal_retencao, detalhe_retido,
          parceiro_inicial_id, parceiro_final_id, parceiro_coleta_id, parceiro_ult_agendamento_id,
          situacao_agendamento, agenda_cumprida, ordem_agendavel, flag_agendado_demanda, data_agendada_demanda, data_ult_agendamento,
          empresa_agendadora, qtde_contato_cliente, qtde_tot_visita, qtde_visita_original, status_ultima_visita, motivo_insucesso,
          sla_visita, prazo_cumprido, cobertura_pap_despachado, status_alocacao, status_realocacao,
          dt_ult_ocorrencia, dt_ult_ocorrencia_vis, data_ult_desp,
          aging_desconexao_envio_motor, aging_envio_motor_despacho, aging_despacho_vis1, aging_vis1_vis2, aging_vis2_vis3,
          aging_vis3_ult_vis, aging_despacho_coleta, aging_data_vis1_coleta, aging_coleta_devolucao_cd, aging_desconexao_despacho,
          aging_despacho_vis2, aging_despacho_vis3, tma, data_retencao_agendamento)
        values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        on conflict (ordem_id_bi) do update set
          carga_id = excluded.carga_id, data_desconexao = excluded.data_desconexao, data_envio_motor = excluded.data_envio_motor,
          data_envio = excluded.data_envio, data_despacho = excluded.data_despacho, data_coleta = excluded.data_coleta,
          data_devolucao_cd = excluded.data_devolucao_cd, safra_mes = excluded.safra_mes, cluster = excluded.cluster,
          regional = excluded.regional, uf = excluded.uf, cidade = excluded.cidade, situacao_cliente = excluded.situacao_cliente,
          origem_desconexao = excluded.origem_desconexao, tipo_material = excluded.tipo_material, qtde_hgu = excluded.qtde_hgu,
          qtde_iptv = excluded.qtde_iptv, qtde_iptv4 = excluded.qtde_iptv4, qtde_wifi6 = excluded.qtde_wifi6, qtde_ni = excluded.qtde_ni,
          qtde_equip = excluded.qtde_equip, tipo_domicilio = excluded.tipo_domicilio, coletado = excluded.coletado,
          status_retencao = excluded.status_retencao, tipo_retencao = excluded.tipo_retencao, canal_retencao = excluded.canal_retencao,
          detalhe_retido = excluded.detalhe_retido, parceiro_inicial_id = excluded.parceiro_inicial_id,
          parceiro_final_id = excluded.parceiro_final_id, parceiro_coleta_id = excluded.parceiro_coleta_id,
          parceiro_ult_agendamento_id = excluded.parceiro_ult_agendamento_id, situacao_agendamento = excluded.situacao_agendamento,
          agenda_cumprida = excluded.agenda_cumprida, ordem_agendavel = excluded.ordem_agendavel,
          flag_agendado_demanda = excluded.flag_agendado_demanda, data_agendada_demanda = excluded.data_agendada_demanda,
          data_ult_agendamento = excluded.data_ult_agendamento, empresa_agendadora = excluded.empresa_agendadora,
          qtde_contato_cliente = excluded.qtde_contato_cliente, qtde_tot_visita = excluded.qtde_tot_visita,
          qtde_visita_original = excluded.qtde_visita_original, status_ultima_visita = excluded.status_ultima_visita,
          motivo_insucesso = excluded.motivo_insucesso, sla_visita = excluded.sla_visita, prazo_cumprido = excluded.prazo_cumprido,
          cobertura_pap_despachado = excluded.cobertura_pap_despachado, status_alocacao = excluded.status_alocacao,
          status_realocacao = excluded.status_realocacao, dt_ult_ocorrencia = excluded.dt_ult_ocorrencia,
          dt_ult_ocorrencia_vis = excluded.dt_ult_ocorrencia_vis, data_ult_desp = excluded.data_ult_desp,
          aging_desconexao_envio_motor = excluded.aging_desconexao_envio_motor, aging_envio_motor_despacho = excluded.aging_envio_motor_despacho,
          aging_despacho_vis1 = excluded.aging_despacho_vis1, aging_vis1_vis2 = excluded.aging_vis1_vis2, aging_vis2_vis3 = excluded.aging_vis2_vis3,
          aging_vis3_ult_vis = excluded.aging_vis3_ult_vis, aging_despacho_coleta = excluded.aging_despacho_coleta,
          aging_data_vis1_coleta = excluded.aging_data_vis1_coleta, aging_coleta_devolucao_cd = excluded.aging_coleta_devolucao_cd,
          aging_desconexao_despacho = excluded.aging_desconexao_despacho, aging_despacho_vis2 = excluded.aging_despacho_vis2,
          aging_despacho_vis3 = excluded.aging_despacho_vis3, tma = excluded.tma,
          data_retencao_agendamento = excluded.data_retencao_agendamento
        """;
}
