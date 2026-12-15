package br.com.eng.recupera.parametro;

import br.com.eng.recupera.base.CargaTarefas;
import br.com.eng.recupera.base.RecusaCarga;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

import java.math.BigDecimal;
import java.security.Principal;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.regex.Pattern;

/**
 * T17 | Parametros (docs/12, secao 5.1 e regra de produto 5): valor, origem, quem alterou e quando. Toda alteracao entra em
 * parametro_historico. O resultado das telas so muda depois do recalculo, que a tela oferece logo apos salvar.
 */
@RestController
@RequestMapping("/api/parametros")
public class ParametroController {
    private static final Pattern FAIXAS = Pattern.compile("\\d{1,3}(,\\d{1,3}){0,5}");
    private static final List<String> ORIGENS = List.of("PRELIMINAR", "INFORMADO_VIVO");
    private final JdbcTemplate jdbc;
    private final CargaTarefas tarefas;

    public ParametroController(JdbcTemplate jdbc, CargaTarefas tarefas) { this.jdbc = jdbc; this.tarefas = tarefas; }

    @GetMapping
    public Map<String, Object> listar() {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("parametros", jdbc.queryForList("""
            select chave, valor, valor_texto, descricao, unidade, usado_em, origem, origem_nota, alterado_por, alterado_em,
                   chave = any(?) recalcula
            from parametro where escopo = 'GLOBAL' order by substring(usado_em from '\\d+')::int nulls last, chave""",
                (Object) RecalculoController.PARAMETROS_AGREGADOS.toArray(String[]::new)));
        m.put("historico", jdbc.queryForList("""
            select chave, valor_antes, valor_depois, alterado_por, alterado_em from parametro_historico
            order by alterado_em desc, id desc limit 30"""));
        m.put("recalculo", RecalculoController.situacao(jdbc, tarefas));
        m.put("fonte", "parametro, parametro_historico");
        return m;
    }

    /** valor para parametro numerico; valorTexto para faixa ("3,9"). origem: PRELIMINAR ou INFORMADO_VIVO. */
    public record Alteracao(BigDecimal valor, String valorTexto, String origem, String nota) {}

    @PutMapping("/{chave}")
    @Transactional
    public Map<String, Object> alterar(@PathVariable String chave, @RequestBody Alteracao a, Principal quem) {
        var atual = jdbc.queryForList("select valor, valor_texto, origem from parametro where chave = ? and escopo = 'GLOBAL'", chave);
        if (atual.isEmpty()) throw new RecusaCarga(HttpStatus.NOT_FOUND, "O parâmetro " + chave + " não existe.");
        var antes = atual.get(0);
        boolean numerico = antes.get("valor") != null;
        String origem = a.origem() == null ? (String) antes.get("origem") : a.origem();
        if (!ORIGENS.contains(origem)) throw new IllegalArgumentException("Origem inválida: use preliminar ou informado pela Vivo.");
        String nota = a.nota() == null || a.nota().isBlank() ? null : a.nota().strip();
        if (nota != null && nota.length() > 200) throw new IllegalArgumentException("A nota de origem passa de 200 caracteres.");

        BigDecimal valor = null;
        String texto = null;
        if (numerico) {
            if (a.valor() == null) throw new IllegalArgumentException("Informe o novo valor.");
            if (a.valor().signum() < 0 || a.valor().compareTo(BigDecimal.valueOf(1000)) > 0)
                throw new IllegalArgumentException("O valor precisa estar entre 0 e 1000.");
            valor = a.valor().stripTrailingZeros();
        } else {
            texto = a.valorTexto() == null ? "" : a.valorTexto().replace(" ", "");
            if (!FAIXAS.matcher(texto).matches()) throw new IllegalArgumentException("Informe os limites separados por vírgula, como 3,9.");
            int anterior = -1;
            for (String parte : texto.split(",")) {
                int v = Integer.parseInt(parte);
                if (v <= anterior) throw new IllegalArgumentException("Os limites precisam ser crescentes, como 3,9.");
                anterior = v;
            }
        }
        String valorAntes = numerico ? ((BigDecimal) antes.get("valor")).stripTrailingZeros().toPlainString() : (String) antes.get("valor_texto");
        String valorDepois = numerico ? valor.toPlainString() : texto;
        if (valorAntes.equals(valorDepois) && origem.equals(antes.get("origem")) && nota == null)
            throw new IllegalArgumentException("Nada mudou: o valor e a origem são os mesmos.");

        jdbc.update("""
            update parametro set valor = ?, valor_texto = ?, origem = ?, origem_nota = coalesce(?, case when ? = origem then origem_nota end),
                   alterado_por = ?, alterado_em = now()
            where chave = ? and escopo = 'GLOBAL'""", valor, texto, origem, nota, origem, quem.getName(), chave);
        jdbc.update("insert into parametro_historico (chave, escopo, valor_antes, valor_depois, alterado_por) values (?, 'GLOBAL', ?, ?, ?)",
                chave, valorAntes + ", " + rotulo((String) antes.get("origem")), valorDepois + ", " + rotulo(origem), quem.getName());
        return listar();
    }

    private static String rotulo(String origem) { return "INFORMADO_VIVO".equals(origem) ? "informado pela Vivo" : "preliminar"; }
}
