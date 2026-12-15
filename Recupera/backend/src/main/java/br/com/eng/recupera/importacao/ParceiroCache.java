package br.com.eng.recupera.importacao;

import org.springframework.jdbc.core.JdbcTemplate;

import java.util.HashMap;
import java.util.Map;

/**
 * Resolve o id do parceiro pelo nome normalizado, criando quando nao existe. Uma instancia por carga.
 * O tipo de um parceiro novo e uma leitura preliminar pelo nome; a tela Parametros e de-para corrige.
 */
public class ParceiroCache {
    private final JdbcTemplate jdbc;
    private final Map<String, Long> porNome = new HashMap<>();
    private final Map<String, Long> porCodigo = new HashMap<>();
    private final Map<String, Long> porTransportadora = new HashMap<>();

    public ParceiroCache(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
        jdbc.query("select id, nome_normalizado, codigo_opl, transportadora_toolbox from parceiro", rs -> {
            porNome.put(rs.getString(2), rs.getLong(1));
            if (rs.getString(3) != null) porCodigo.put(rs.getString(3), rs.getLong(1));
            if (rs.getString(4) != null) porTransportadora.put(Normalizador.chave(rs.getString(4)), rs.getLong(1));
        });
    }

    public Long id(String nomeBruto) { return id(nomeBruto, null); }

    /** @param tipoPadrao tipo do parceiro quando ele for criado agora; null usa a leitura pelo nome. */
    public Long id(String nomeBruto, String tipoPadrao) {
        String n = Normalizador.chave(nomeBruto);
        if (n == null) return null;
        return porNome.computeIfAbsent(n, k -> jdbc.queryForObject(
                "insert into parceiro (nome, nome_normalizado, tipo) values (?, ?, ?) returning id",
                Long.class, nomeBruto.strip(), k, tipoPadrao == null ? tipo(k) : tipoPadrao));
    }

    public Long idPorCodigo(String codigoOpl, String nomeBruto) {
        Long id = id(nomeBruto);
        if (id != null && codigoOpl != null && !porCodigo.containsKey(codigoOpl)) {
            jdbc.update("update parceiro set codigo_opl = coalesce(codigo_opl, ?) where id = ?", codigoOpl, id);
            porCodigo.put(codigoOpl, id);
        }
        return id;
    }

    /**
     * Transportadora da cerca: primeiro pelo id da Toolbox (codigo_opl, o mesmo id do JSON de despacho), depois pelo
     * de-para parceiro.transportadora_toolbox, depois pelo nome. Grava o de-para encontrado para a tela Parametros.
     */
    public Long idTransportadora(String idTransportadora, String transportadora) {
        String codigo = Normalizador.texto(idTransportadora);
        String chave = Normalizador.chave(transportadora);
        Long id = codigo == null ? null : porCodigo.get(codigo);
        if (id == null && chave != null) id = porTransportadora.get(chave);
        if (id == null) id = codigo == null ? id(transportadora) : idPorCodigo(codigo, transportadora);
        if (id != null && chave != null && !porTransportadora.containsKey(chave)) {
            jdbc.update("update parceiro set transportadora_toolbox = coalesce(transportadora_toolbox, ?) where id = ?",
                    transportadora.strip(), id);
            porTransportadora.put(chave, id);
        }
        return id;
    }

    static String tipo(String n) {
        if (n.contains("LOJA")) return "LOJA";
        if (n.contains("CORREIOS") && !n.contains("PAP")) return "CORREIOS";   // CORREIOS PAP faz porta a porta
        if (n.equals("VIVO") || n.contains("TECNICO") || n.equals("SAP")) return "INTERNO";
        return "REGULAR";   // especializado: de-para editavel, quando a Vivo informar
    }
}
