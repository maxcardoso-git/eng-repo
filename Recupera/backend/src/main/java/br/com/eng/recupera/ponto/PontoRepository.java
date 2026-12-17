package br.com.eng.recupera.ponto;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;

import java.sql.Array;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Cadastro dos quinze pontos (V7), seus campos de origem, parametros com origem e lotes registrados. */
@Repository
public class PontoRepository {
    private final JdbcTemplate jdbc;

    public PontoRepository(JdbcTemplate jdbc) { this.jdbc = jdbc; }

    public Map<String, Object> ponto(int n) {
        var l = jdbc.query("select * from ponto where numero = ?", (rs, i) -> {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("numero", rs.getInt("numero"));
            m.put("frente", rs.getInt("frente"));
            m.put("nome", rs.getString("nome"));
            m.put("pergunta", rs.getString("pergunta"));
            m.put("recomendacao", rs.getString("recomendacao"));
            m.put("medida", rs.getString("medida"));
            m.put("destino", rs.getString("destino"));
            m.put("destinoRotulo", rs.getString("destino_rotulo"));
            m.put("dependeDe", lista(rs.getArray("depende_de")));
            m.put("atencao", rs.getString("atencao"));
            m.put("faltas", lista(rs.getArray("faltas")));
            m.put("piloto", rs.getBoolean("piloto"));
            m.put("slug", rs.getString("slug"));
            m.put("posicao", rs.getInt("posicao"));
            m.put("ativo", rs.getBoolean("ativo"));
            m.put("acao", rs.getString("acao"));
            return m;
        }, n);
        return l.isEmpty() ? null : l.get(0);
    }

    public List<Map<String, Object>> pontosDaFrente(int frente) {
        return jdbc.queryForList("select numero, nome from ponto where frente = ? order by numero", frente);
    }

    /** As situacoes da secao 6 do doc 15, na ordem da tela. O ponto 10 deixou de ser situacao. */
    public List<Integer> ativos() {
        return jdbc.queryForList("select numero from ponto where ativo order by posicao", Integer.class);
    }

    /** Numero da situacao pelo slug da URL (sem "ponto N" na URL visivel); aceita o numero, para links antigos. */
    public Integer numeroDe(String slugOuNumero) {
        var l = jdbc.queryForList("select numero from ponto where slug = ? or numero::text = ?", Integer.class, slugOuNumero, slugOuNumero);
        return l.isEmpty() ? null : l.get(0);
    }

    /** Campos de origem como a Vivo manda, com o arquivo: "SITUACAO_CLIENTE" (Base por ordem), "status" (Aura). */
    public List<String> campos(int n) {
        return jdbc.query("select arquivo, campo from ponto_campo where ponto_numero = ? order by posicao", (rs, i) -> {
            String arq = switch (rs.getString("arquivo")) {
                case "ORDEM" -> "";
                case "EVENTOS" -> "Eventos: ";
                case "AURA" -> "Aura: ";
                case "CERCA" -> "Cerca: ";
                default -> rs.getString("arquivo") + ": ";
            };
            return arq + rs.getString("campo");
        }, n);
    }

    public List<Map<String, Object>> parametros(int n) {
        return jdbc.query("""
            select p.chave, p.valor, p.valor_texto, p.descricao, p.unidade, p.origem, p.origem_nota, p.alterado_por, p.alterado_em
            from ponto_parametro pp join parametro p on p.chave = pp.chave and p.escopo = 'GLOBAL'
            where pp.ponto_numero = ? order by pp.posicao""", (rs, i) -> {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("chave", rs.getString("chave"));
            m.put("valor", rs.getBigDecimal("valor"));
            m.put("valorTexto", rs.getString("valor_texto"));
            m.put("descricao", rs.getString("descricao"));
            m.put("unidade", rs.getString("unidade"));
            m.put("origem", rs.getString("origem"));
            m.put("origemNota", rs.getString("origem_nota"));
            return m;
        }, n);
    }

    public int parametro(String chave, int padrao) {
        Number v = jdbc.queryForObject("select param_num(?)", Number.class, chave);
        return v == null ? padrao : v.intValue();
    }

    public List<Map<String, Object>> lotes(int n) {
        return jdbc.queryForList("""
            select l.id, l.criada_em, l.usuario, l.qtd_ordens, l.piloto, l.acao, l.id integracao, t.destino sistema, ds.nome situacao, t.protocolo
            from acao_lote l left join destino_tarefa t on t.acao_lote_id = l.id left join destino_situacao ds on ds.codigo = t.situacao
            where l.ponto_numero = ? order by l.criada_em desc limit 20""", n);
    }

    private static List<String> lista(Array a) throws SQLException {
        if (a == null) return List.of();
        var r = new ArrayList<String>();
        for (Object o : (Object[]) a.getArray()) r.add((String) o);
        return r;
    }
}
