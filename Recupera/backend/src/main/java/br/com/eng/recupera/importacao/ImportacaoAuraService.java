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
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.function.Function;
import java.util.stream.Collectors;
import java.util.stream.Stream;

import static br.com.eng.recupera.importacao.Normalizador.*;

/**
 * Mailing Aura (docs/08, secao 2): arquivo -> raw_aura -> contato_aura. Uma linha por disparo.
 * Telefone e e-mail em claro (docs/10, secao 5). Nome, logradouro, numero, complemento, bairro, CEP e ponto de
 * referencia nao sao gravados: viram, na leitura, complemento_tipo, endereco_alterado e tem_ponto_referencia.
 * Linha cuja ordem nao existe na base por ordem fica so na raw e conta em linhas sem ordem.
 */
@Service
public class ImportacaoAuraService implements Importador {
    private static final Logger log = LoggerFactory.getLogger(ImportacaoAuraService.class);
    private final JdbcTemplate jdbc;
    private final RecuperaProperties props;

    public ImportacaoAuraService(JdbcTemplate jdbc, RecuperaProperties props) {
        this.jdbc = jdbc; this.props = props;
    }

    @Override public Layout layout() { return Layout.AURA; }

    private static final List<String> NOVO_ENDERECO = List.of("novo_logradouro", "novo_numero", "novo_complemento",
            "novo_bairro", "novo_cidade", "novo_estado", "novo_cep");

    /** Calculadas na leitura, antes de gravar: a raw nunca recebe o endereco. */
    private static Map<String, Function<Planilha.Linha, String>> derivadas() {
        Map<String, Function<Planilha.Linha, String>> m = new LinkedHashMap<>();
        m.put("complemento_tipo", r -> {
            String c = naoAplicavel(r.get("complemento"));
            return c == null ? null : tipoDomicilio(c, null);
        });
        m.put("endereco_alterado", r -> NOVO_ENDERECO.stream().anyMatch(c -> naoAplicavel(r.get(c)) != null) ? "SIM" : "NAO");
        m.put("tem_ponto_referencia", r -> naoAplicavel(r.get("ponto_referencia")) != null ? "SIM" : "NAO");
        return m;
    }

    @Override
    public Resultado importar(long cargaId, Planilha planilha, RelatorioCarga relatorio, Progresso progresso) {
        progresso.fase("LENDO");
        var res = CsvRaw.carregar(jdbc, planilha, "raw_aura", CsvRaw.colunas(jdbc, "raw_aura"), cargaId, props.carga().lote(),
                derivadas(), progresso);
        // as colunas nao gravadas da Aura sao o dado pessoal, de proposito: nao vao para o relatorio como "ignoradas"

        progresso.fase("GRAVANDO");
        Map<String, Long> ordens = new HashMap<>();
        jdbc.query("select ordem_id_bi, id from ordem where ordem_id_bi is not null", rs -> { ordens.put(rs.getString(1), rs.getLong(2)); });
        var parceiros = new ParceiroCache(jdbc);

        int[] semOrdem = {0}, duplicados = {0};
        List<Object[]> contatos = new ArrayList<>();
        jdbc.setFetchSize(props.carga().lote());
        jdbc.query("select * from raw_aura where carga_id = ? order by linha", rs -> {
            try {
                Long ordemId = ordens.get(texto(rs.getString("ordem")));
                if (ordemId == null) {
                    if (texto(rs.getString("ordem")) == null) throw new IllegalArgumentException("Sem ordem");
                    semOrdem[0]++;
                    return;
                }
                contatos.add(linha(rs, cargaId, ordemId, parceiros));
            } catch (Exception e) {
                relatorio.rejeitar(e);
            }
            if (contatos.size() >= props.carga().lote()) duplicados[0] += gravar(contatos);
        }, cargaId);
        duplicados[0] += gravar(contatos);

        // e-mail mais recente da ordem, junto do telefone da base por ordem (dado pessoal, so para a lista da operacao)
        jdbc.update("""
            insert into ordem_contato (ordem_id, email)
            select distinct on (ordem_id) ordem_id, email from contato_aura where carga_id = ? and email is not null
            order by ordem_id, disparo_em desc
            on conflict (ordem_id) do update set email = excluded.email""", cargaId);

        log.info("carga {}: {} linhas, {} rejeitadas, {} duplicados, {} sem ordem",
                cargaId, res.linhas(), relatorio.rejeitadas(), duplicados[0], semOrdem[0]);
        return new Resultado(res.linhas(), duplicados[0], 0, semOrdem[0], res.preenchidos());
    }

    private Object[] linha(ResultSet rs, long cargaId, long ordemId, ParceiroCache parceiros) throws SQLException {
        LocalDateTime disparo = dataHoraAura(rs.getString("Data de envio"));
        if (disparo == null) throw new IllegalArgumentException("Data de envio vazia ou ilegível");
        String telefone = naoAplicavel(rs.getString("telefone recebido"));
        String valido = naoAplicavel(rs.getString("telefone válido"));
        String email = naoAplicavel(rs.getString("email"));
        String status = texto(rs.getString("status"));

        List<LocalDate> opcoes = new ArrayList<>();
        for (int i = 1; i <= 6; i++) {
            LocalDateTime o = dataHoraAura(rs.getString("opcao_" + i));
            if (o != null) opcoes.add(o.toLocalDate());
        }
        LocalDateTime selecionada = dataHoraAura(rs.getString("data_selecionada"));
        String destino = Stream.of(rs.getString("dest_nome"), rs.getString("dest_cidade"))
                .map(Normalizador::naoAplicavel).filter(Objects::nonNull).collect(Collectors.joining(", "));

        return new Object[]{
                cargaId, ordemId, Timestamp.valueOf(disparo),
                telefone, telefone != null && telefone.equals(valido),
                email, email != null,
                status, chave(status), texto(rs.getString("status_cliente")),
                parceiros.id(naoAplicavel(rs.getString("empresa")), "OUTRO"),
                opcoes.isEmpty() ? null : opcoes.stream().map(LocalDate::toString).collect(Collectors.joining(",", "{", "}")),
                selecionada == null ? null : java.sql.Date.valueOf(selecionada.toLocalDate()),
                simNao(rs.getString("veio_silencio")),
                "SIM".equals(rs.getString("endereco_alterado")),
                "SIM".equals(rs.getString("tem_ponto_referencia")),
                simNao(rs.getString("inadimplente")),
                naoAplicavel(rs.getString("email_alterado")) != null,
                destino.isEmpty() ? null : destino,
                naoAplicavel(rs.getString("codigo_postagem")) != null,
                naoAplicavel(rs.getString("erro_validacao")),
        };
    }

    /** Devolve quantas linhas o indice unico recusou (o mesmo disparo carregado de novo). */
    private int gravar(List<Object[]> contatos) {
        if (contatos.isEmpty()) return 0;
        int[] r = jdbc.batchUpdate("""
            insert into contato_aura (carga_id, ordem_id, disparo_em, telefone, telefone_valido, email, tem_email, status,
              status_chave, status_cliente, parceiro_id, opcoes, data_selecionada, veio_silencio, endereco_alterado,
              tem_ponto_referencia, inadimplente, email_alterado, cd_destino, canal_correios, erro_validacao)
            values (?,?,?,?,?,?,?,?,?,?,?,cast(? as date[]),?,?,?,?,?,?,?,?,?)
            on conflict do nothing""", contatos);
        contatos.clear();
        int dup = 0;
        for (int n : r) if (n == 0) dup++;
        return dup;
    }
}
