package br.com.eng.recupera.importacao;

import org.springframework.jdbc.core.JdbcTemplate;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Function;

/**
 * Carrega um arquivo tabular em uma tabela raw_* mantendo os nomes de coluna do layout. Colunas do arquivo que nao
 * existem na tabela nao sao gravadas (e o caso do nome e do endereco da Aura); colunas da tabela ausentes no arquivo
 * ficam nulas, a nao ser que venham em `derivadas` (calculadas na leitura, antes de gravar).
 * Conta o preenchimento de todas as colunas do arquivo, gravadas ou nao: so contagens, nunca valores.
 */
public final class CsvRaw {
    private CsvRaw() {}

    public record Resultado(int linhas, List<String> colunasIgnoradas, Map<String, Integer> preenchidos) {}

    public static Resultado carregar(JdbcTemplate jdbc, Planilha planilha, String tabela, List<String> colunasTabela,
                                     long cargaId, int lote, Map<String, Function<Planilha.Linha, String>> derivadas,
                                     Progresso progresso) {
        List<String> cabecalho = planilha.cabecalho();
        List<String> diretas = new ArrayList<>();
        List<String> ignoradas = new ArrayList<>();
        for (String c : cabecalho) { if (colunasTabela.contains(c)) diretas.add(c); else ignoradas.add(c); }
        List<String> calculadas = derivadas.keySet().stream().filter(colunasTabela::contains).filter(c -> !diretas.contains(c)).toList();

        List<String> todas = new ArrayList<>(diretas);
        todas.addAll(calculadas);
        String cols = todas.stream().map(c -> "\"" + c + "\"").reduce((a, b) -> a + ", " + b).orElse("");
        String marcas = todas.stream().map(c -> "?").reduce((a, b) -> a + ", " + b).orElse("");
        String sql = "insert into " + tabela + " (carga_id, linha" + (todas.isEmpty() ? "" : ", " + cols) + ") values (?, ?"
                + (todas.isEmpty() ? "" : ", " + marcas) + ")";

        int[] cont = new int[cabecalho.size()];
        List<Object[]> buffer = new ArrayList<>(lote);
        int linha = 0;
        for (Planilha.Linha r : planilha) {
            Object[] v = new Object[2 + todas.size()];
            v[0] = cargaId;
            v[1] = ++linha;
            int i = 2;
            for (String c : diretas) v[i++] = r.get(c);
            for (String c : calculadas) v[i++] = derivadas.get(c).apply(r);
            for (int k = 0; k < cont.length; k++) if (Normalizador.naoAplicavel(r.get(cabecalho.get(k))) != null) cont[k]++;
            buffer.add(v);
            if (buffer.size() == lote) { jdbc.batchUpdate(sql, buffer); buffer.clear(); progresso.linhas(linha); }
        }
        if (!buffer.isEmpty()) jdbc.batchUpdate(sql, buffer);
        progresso.linhas(linha);

        Map<String, Integer> preenchidos = new LinkedHashMap<>();
        for (int k = 0; k < cont.length; k++) preenchidos.put(cabecalho.get(k), cont[k]);
        return new Resultado(linha, ignoradas, preenchidos);
    }

    /** Colunas de uma tabela, na ordem fisica, lidas do catalogo. */
    public static List<String> colunas(JdbcTemplate jdbc, String tabela) {
        return jdbc.queryForList("select column_name from information_schema.columns where table_name = ? "
                + "and column_name not in ('carga_id','linha') order by ordinal_position", String.class, tabela);
    }
}
