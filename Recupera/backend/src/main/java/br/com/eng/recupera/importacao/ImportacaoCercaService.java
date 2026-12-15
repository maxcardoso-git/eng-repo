package br.com.eng.recupera.importacao;

import br.com.eng.recupera.config.RecuperaProperties;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Timestamp;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import static br.com.eng.recupera.importacao.Normalizador.*;

/**
 * Relatorio Cerca Eletronica da Toolbox (docs/08, secao 1): arquivo -> raw_cerca -> ocorrencia_toolbox.
 * Uma linha por pedido e dia, com a ultima ocorrencia. A sequencia da ordem se reconstroi carga a carga; o indice unico
 * (ordem, data e hora, ocorrencia) faz a reimportacao nao duplicar. "Endereco Completo" nao e gravado.
 */
@Service
public class ImportacaoCercaService implements Importador {
    private static final Logger log = LoggerFactory.getLogger(ImportacaoCercaService.class);
    private final JdbcTemplate jdbc;
    private final RecuperaProperties props;

    public ImportacaoCercaService(JdbcTemplate jdbc, RecuperaProperties props) {
        this.jdbc = jdbc; this.props = props;
    }

    @Override public Layout layout() { return Layout.CERCA; }

    @Override
    public Resultado importar(long cargaId, Planilha planilha, RelatorioCarga relatorio, Progresso progresso) {
        progresso.fase("LENDO");
        var res = CsvRaw.carregar(jdbc, planilha, "raw_cerca", CsvRaw.colunas(jdbc, "raw_cerca"), cargaId, props.carga().lote(),
                Map.of(), progresso);

        progresso.fase("GRAVANDO");
        Map<String, Long> ordens = new HashMap<>();
        jdbc.query("select ordem_id_bi, id from ordem where ordem_id_bi is not null", rs -> { ordens.put(rs.getString(1), rs.getLong(2)); });
        var parceiros = new ParceiroCache(jdbc);

        int[] semOrdem = {0}, duplicados = {0};
        List<Object[]> ocorrencias = new ArrayList<>();
        jdbc.setFetchSize(props.carga().lote());
        jdbc.query("select * from raw_cerca where carga_id = ? order by linha", rs -> {
            try {
                String pedido = texto(rs.getString("Número Pedido"));
                if (pedido == null) throw new IllegalArgumentException("Sem Número Pedido");
                if (!"PEDIDO REVERSA".equals(chave(rs.getString("Tipo Pedido"))))
                    throw new IllegalArgumentException("Tipo Pedido diferente de Pedido Reversa");
                Long ordemId = ordens.get(pedido);
                if (ordemId == null) { semOrdem[0]++; return; }
                ocorrencias.add(linha(rs, cargaId, ordemId, parceiros));
            } catch (Exception e) {
                relatorio.rejeitar(e);
            }
            if (ocorrencias.size() >= props.carga().lote()) duplicados[0] += gravar(ocorrencias);
        }, cargaId);
        duplicados[0] += gravar(ocorrencias);

        log.info("carga {}: {} linhas, {} rejeitadas, {} duplicados, {} sem ordem",
                cargaId, res.linhas(), relatorio.rejeitadas(), duplicados[0], semOrdem[0]);
        return new Resultado(res.linhas(), duplicados[0], 0, semOrdem[0], res.preenchidos());
    }

    private Object[] linha(ResultSet rs, long cargaId, long ordemId, ParceiroCache parceiros) throws SQLException {
        LocalDateTime ocorrido = dataHoraSeparada(rs.getString("Data Ocorrência"), rs.getString("Hora Ocorrência"));
        if (ocorrido == null) throw new IllegalArgumentException("Data Ocorrência vazia ou ilegível");
        String posicao = posicaoToolbox(rs.getString("Status"));   // texto fora do catalogo: linha rejeitada com o motivo
        Double latO = decimalVirgula(rs.getString("Latitude Ocorrência")), lonO = decimalVirgula(rs.getString("Longitude Ocorrência"));
        Double latD = decimalVirgula(rs.getString("Latitude Destino")), lonD = decimalVirgula(rs.getString("Longitude Destino"));
        if (zero(latO, lonO)) { latO = null; lonO = null; }   // 0,0 e "sem coordenadas", nao um ponto no mapa
        if (zero(latD, lonD)) { latD = null; lonD = null; }
        LocalDateTime processado = dataHoraSeparada(rs.getString("Data Processamento"), rs.getString("Hora Processamento"));
        String ocorrencia = texto(rs.getString("Última Ocorrência"));
        String transportadora = texto(rs.getString("Transportadora"));

        return new Object[]{
                cargaId, ordemId, parceiros.idTransportadora(rs.getString("ID Transportadora"), transportadora),
                transportadora, texto(rs.getString("ID Transportadora")),
                ocorrencia, chave(ocorrencia), Timestamp.valueOf(ocorrido),
                latO, lonO, latD, lonD,
                decimalVirgula(rs.getString("Distância (metros)")), inteiro(rs.getString("Raio Configurado (metros)")),
                posicao, simNao(rs.getString("Foi Insucesso")),
                processado == null ? null : Timestamp.valueOf(processado),
        };
    }

    private static boolean zero(Double lat, Double lon) {
        return lat == null || lon == null || (lat == 0 && lon == 0);
    }

    private int gravar(List<Object[]> ocorrencias) {
        if (ocorrencias.isEmpty()) return 0;
        int[] r = jdbc.batchUpdate("""
            insert into ocorrencia_toolbox (carga_id, ordem_id, parceiro_id, transportadora, id_transportadora, ocorrencia,
              ocorrencia_chave, ocorrido_em, lat_ocorrencia, long_ocorrencia, lat_destino, long_destino, distancia_m, raio_m,
              posicao, insucesso, processado_em)
            values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            on conflict do nothing""", ocorrencias);
        ocorrencias.clear();
        int dup = 0;
        for (int n : r) if (n == 0) dup++;
        return dup;
    }
}
