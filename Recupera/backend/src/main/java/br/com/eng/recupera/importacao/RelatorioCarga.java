package br.com.eng.recupera.importacao;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Relatorio de qualidade de uma carga (tela Dados): rejeitadas com motivo, textos fora de catalogo e colunas
 * ignoradas. So contagens e textos de catalogo: nunca o conteudo de uma linha (CLAUDE.md, regra 1).
 */
public class RelatorioCarga {
    private static final ObjectMapper JSON = new ObjectMapper();
    private static final int MAX_TEXTOS_POR_CAMPO = 40;

    private final Map<String, Integer> rejeitadasPorMotivo = new LinkedHashMap<>();
    private final Map<String, Map<String, Integer>> foraDeCatalogo = new LinkedHashMap<>();
    private List<String> colunasIgnoradas = List.of();
    private int rejeitadas;

    public void rejeitar(String motivo) {
        rejeitadas++;
        rejeitadasPorMotivo.merge(motivo == null || motivo.isBlank() ? "Linha ilegível" : motivo, 1, Integer::sum);
    }

    /** Motivo legivel a partir da excecao. Mensagens de IllegalArgumentException sao escritas por nos, sem dado da linha. */
    public void rejeitar(Exception e) {
        rejeitar(e instanceof IllegalArgumentException && e.getMessage() != null ? e.getMessage() : "Linha ilegível (" + e.getClass().getSimpleName() + ")");
    }

    public void foraDeCatalogo(String campo, String texto, int linhas) {
        var m = foraDeCatalogo.computeIfAbsent(campo, k -> new LinkedHashMap<>());
        if (m.size() < MAX_TEXTOS_POR_CAMPO || m.containsKey(texto)) m.merge(texto, linhas, Integer::sum);
    }

    public void colunasIgnoradas(List<String> colunas) { this.colunasIgnoradas = colunas; }

    public int rejeitadas() { return rejeitadas; }

    public int textosForaDeCatalogo() { return foraDeCatalogo.values().stream().mapToInt(Map::size).sum(); }

    public String json() {
        var m = new LinkedHashMap<String, Object>();
        m.put("rejeitadasPorMotivo", rejeitadasPorMotivo);
        m.put("foraDeCatalogo", foraDeCatalogo);
        m.put("colunasIgnoradas", colunasIgnoradas);
        try { return JSON.writeValueAsString(m); } catch (JsonProcessingException e) { return "{}"; }
    }
}
