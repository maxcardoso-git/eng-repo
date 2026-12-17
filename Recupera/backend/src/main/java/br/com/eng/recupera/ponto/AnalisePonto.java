package br.com.eng.recupera.ponto;

import br.com.eng.recupera.filtro.FiltroParams;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.util.MultiValueMap;

import java.time.LocalDate;
import java.util.List;
import java.util.Map;

/**
 * Um ponto (docs/12, secao 5): numero principal, quadro comparativo, lista e o motivo de cada ordem estar nela.
 * A lista e sempre sobre a tabela ordem (alias "o"), com as colunas fixas de T5; o ponto diz o "where", a ordenacao,
 * colunas extras e como escrever o motivo.
 */
public interface AnalisePonto {

    int numero();

    Cartao cartao(Contexto c, long tamanhoLista);

    List<Quadro> quadros(Contexto c);

    /** Regra em uma linha, para o rodape "Regra" (secao 3). */
    String regra(Contexto c);

    String fonte();

    ListaSql lista(Contexto c);

    String motivo(Map<String, Object> linha, Contexto c);

    /**
     * Bloco "Aguardando definicao" no lugar do quadro, quando a analise depende de dado que nao chegou (CLAUDE.md, regra 4).
     * Nulo: a analise esta completa com o que existe.
     */
    default Aguardando aguardando(Contexto c) { return null; }

    record Aguardando(String titulo, String pergunta, String texto) {}

    /**
     * Colunas proprias da lista (docs/15, secao 5.6), sobre os aliases de {@link ListaSql#extras()}. tipo: data, n, simnao
     * (preenchido = sim) ou texto. Vazio: so as colunas comuns.
     */
    default List<Coluna> colunas() { return List.of(); }

    record Coluna(String chave, String rotulo, String tipo) {}

    /** A situacao conta ordens. A de parceiros fora do padrao conta destaques e nao entra no "O que pede acao agora". */
    default boolean contaOrdens() { return true; }

    /** Filtros da URL, parametros que nao sao filtro (grupo, periodo) e a data de corte da base. */
    record Contexto(FiltroParams filtros, MultiValueMap<String, String> query, LocalDate corte) {
        public String param(String chave) { return query == null ? null : query.getFirst(chave); }
    }

    /** O numero principal do cartao (T3, T8, T11) e da analise (T13). */
    record Cartao(Object valor, String unidade, String rotulo, String nota) {}

    /**
     * joins: depois de "from ordem o left join parceiro pf on pf.id = o.parceiro_final_id".
     * where: condicoes sobre "o" e os joins (os filtros da URL ja entram). extras: colunas a mais, com alias.
     */
    record ListaSql(String joins, String where, MapSqlParameterSource params, String ordem, String extras) {}
}
