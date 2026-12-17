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

    // A mudanca de parametro passou para /api/regras (docs/15, secao 3.5): efeito antes de salvar, motivo obrigatorio.

    private static String rotulo(String origem) { return "INFORMADO_VIVO".equals(origem) ? "informado pela Vivo" : "preliminar"; }
}
