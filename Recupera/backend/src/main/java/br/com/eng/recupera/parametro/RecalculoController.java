package br.com.eng.recupera.parametro;

import br.com.eng.recupera.base.BaseService;
import br.com.eng.recupera.base.CargaTarefas;
import br.com.eng.recupera.base.RecusaCarga;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.bind.annotation.*;

import java.security.Principal;
import java.sql.Timestamp;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Recalculo da base depois de editar parametro ou de-para (docs/12, T17): refaz o que a carga refaz no fim (de-para,
 * colunas derivadas, fases, perfis e pontos, views). Roda como tarefa, com andamento na tela, uma por vez com as cargas.
 * A tela sabe se ha alteracao pendente comparando a ultima alteracao com o ultimo calculo (carga ou recalculo).
 */
@RestController
@RequestMapping("/api/base")
public class RecalculoController {
    private final JdbcTemplate jdbc;
    private final BaseService base;
    private final CargaTarefas tarefas;
    private final RegraService regras;

    public RecalculoController(JdbcTemplate jdbc, BaseService base, CargaTarefas tarefas, RegraService regras) {
        this.jdbc = jdbc; this.base = base; this.tarefas = tarefas; this.regras = regras;
    }

    @PostMapping("/recalcular")
    public ResponseEntity<Map<String, Object>> recalcular(@RequestBody(required = false) Map<String, String> corpo, Principal quem) {
        if (!base.temOrdens()) throw new RecusaCarga(HttpStatus.CONFLICT, "Nenhuma base carregada. Não há o que recalcular.");
        if (tarefas.emAndamento()) throw new RecusaCarga(HttpStatus.CONFLICT, "Há uma carga ou recálculo em andamento. Aguarde terminar.");
        String motivo = corpo == null ? null : corpo.get("motivo");
        // o mesmo recalculo das regras: refaz a base em uso e a fotografia da carga (docs/15, secao 7)
        return ResponseEntity.accepted().body(regras.recalcular(quem.getName(), motivo));
    }

    /** Ha parametro ou de-para alterado depois do ultimo calculo? */
    @GetMapping("/recalculo")
    public Map<String, Object> situacao() { return situacao(jdbc, tarefas); }

    /**
     * Parametros que entram em view materializada (V9: P9_DIAS_ISC em agg_p9_*). Os demais sao lidos a cada consulta e
     * nao pedem recalculo; o de-para pede sempre, porque reescreve motivo, sucesso e agendamento nas tabelas da base.
     */
    public static final java.util.Set<String> PARAMETROS_AGREGADOS = java.util.Set.of("P9_DIAS_ISC");

    static Map<String, Object> situacao(JdbcTemplate jdbc, CargaTarefas tarefas) {
        var r = jdbc.queryForMap("""
            select greatest((select max(alterado_em) from parametro where chave = any(?)), (select max(alterado_em) from de_para_resultado_visita),
                            (select max(alterado_em) from de_para_status_aura), (select max(alterado_em) from de_para_ocorrencia),
                            (select max(alterado_em) from parceiro)) ultima_alteracao,
                   greatest((select max(concluida_em) from carga), (select max(concluido_em) from recalculo)) ultimo_calculo""", (Object) PARAMETROS_AGREGADOS.toArray(String[]::new));
        var alt = (Timestamp) r.get("ultima_alteracao");
        var calc = (Timestamp) r.get("ultimo_calculo");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("ultimaAlteracao", alt == null ? null : alt.toInstant());
        m.put("ultimoCalculo", calc == null ? null : calc.toInstant());
        m.put("pendente", alt != null && calc != null && alt.after(calc));
        var t = tarefas.ultima();
        m.put("tarefa", t == null ? null : t.json());
        return m;
    }
}
