package br.com.eng.recupera.ponto;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Quadro comparativo de um ponto (T13, "O que os dados mostram"): grupos em linhas, medidas em colunas, uma coluna que
 * vira barra. Linha com filtro vira clique que filtra (setFiltro na interface).
 */
public record Quadro(String id, String titulo, String nota, List<Coluna> colunas, List<Linha> linhas, String barra,
                     String barraRotulo) {

    /** tipo: int, pct, dec, pp (pontos percentuais), texto. */
    public record Coluna(String chave, String rotulo, String tipo) {}

    public record Linha(String chave, String rotulo, String filtroChave, String filtroValor, Map<String, Object> valores,
                        boolean destaque, boolean amostraPequena) {}

    public static Construtor de(String id, String titulo) { return new Construtor(id, titulo); }

    public static final class Construtor {
        private final String id, titulo;
        private String nota, barra, barraRotulo;
        private final List<Coluna> colunas = new ArrayList<>();
        private final List<Linha> linhas = new ArrayList<>();

        private Construtor(String id, String titulo) { this.id = id; this.titulo = titulo; }

        public Construtor nota(String n) { this.nota = n; return this; }
        public Construtor coluna(String chave, String rotulo, String tipo) { colunas.add(new Coluna(chave, rotulo, tipo)); return this; }
        public Construtor barra(String coluna, String rotulo) { this.barra = coluna; this.barraRotulo = rotulo; return this; }

        public Construtor linha(String chave, String rotulo, String filtroChave, String filtroValor, boolean destaque,
                                boolean amostraPequena, Object... pares) {
            Map<String, Object> v = new LinkedHashMap<>();
            for (int i = 0; i + 1 < pares.length; i += 2) v.put((String) pares[i], pares[i + 1]);
            linhas.add(new Linha(chave, rotulo, filtroChave, filtroValor, v, destaque, amostraPequena));
            return this;
        }

        public Quadro criar() { return new Quadro(id, titulo, nota, List.copyOf(colunas), List.copyOf(linhas), barra, barraRotulo); }
    }

    public static Double pct(long parte, long total) { return total == 0 ? null : Math.round(parte * 1000.0 / total) / 10.0; }

    public static Double razao(long a, long b) { return b == 0 ? null : Math.round(a * 100.0 / b) / 100.0; }
}
