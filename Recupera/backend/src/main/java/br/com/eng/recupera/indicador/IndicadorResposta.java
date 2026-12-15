package br.com.eng.recupera.indicador;

import java.time.OffsetDateTime;
import java.util.List;
import java.util.Map;

/**
 * Resposta padrao de todo indicador (CLAUDE.md, convencoes; docs/04: valor | series | linhas). `campos` e `fonte` sao
 * obrigatorios: e como a Vivo audita. `regra` e a conta em uma linha, para o rodape. estado: pronto | preliminar |
 * a_confirmar | aguardando
 */
public record IndicadorResposta(
        String codigo,
        String nome,
        String estado,
        Map<String, Object> valor,          // numeros do cabecalho (ex.: ordens, semContato, percentual)
        Map<String, List<Serie>> series,    // uma serie por chave de pesquisa (ex.: "cluster" -> lista de pontos)
        List<Map<String, Object>> linhas,   // a tabela do indicador (distribuicao, funil, modalidade), quando houver
        List<String> campos,
        String fonte,
        String regra,
        Map<String, List<String>> filtros,
        OffsetDateTime cargaEm
) {
    public record Serie(String chave, String rotulo, long ordens, long valor, double percentual) {}
}
