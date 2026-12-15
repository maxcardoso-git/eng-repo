package br.com.eng.recupera.parametro;

import br.com.eng.recupera.base.CargaTarefas;
import br.com.eng.recupera.base.RecusaCarga;
import br.com.eng.recupera.importacao.Normalizador;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

import java.security.Principal;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * T17 | De-para editaveis (docs/12, T17 e secao 9): resultado da visita, status da Aura, ocorrencia da cerca e parceiro.
 * Catalogo de texto da Vivo vira valor por tabela, nunca por if no codigo. Texto da base que nao esta no de-para aparece
 * na fila "a classificar"; para o parceiro, a fila e a dos parceiros com tipo lido pelo nome, ainda nao confirmado.
 * A alteracao vale para as telas depois do recalculo (RecalculoController).
 */
@RestController
@RequestMapping("/api/depara")
public class DeParaController {
    static final List<String> MOTIVOS_VISITA = List.of("COLETA", "AUSENCIA", "ENDERECO", "RECUSA", "OUTRO");
    static final List<String> STATUS_AURA = List.of("DISPARO_VALIDADO", "AGENDOU", "JA_DEVOLVIDO", "PRECISA_AJUDA", "OUTRO");
    static final List<String> MOTIVOS_OCORRENCIA = List.of("COLETA", "AUSENCIA", "ENDERECO", "RECUSA", "ENTREGUE_CD", "OUTRO");
    static final List<String> TIPOS_PARCEIRO = List.of("REGULAR", "ESPECIALIZADO", "LOJA", "CORREIOS", "INTERNO", "OUTRO");
    static final List<String> ORIGENS = List.of("PRELIMINAR", "INFORMADO_VIVO");

    private final JdbcTemplate jdbc;
    private final CargaTarefas tarefas;

    public DeParaController(JdbcTemplate jdbc, CargaTarefas tarefas) { this.jdbc = jdbc; this.tarefas = tarefas; }

    @GetMapping("/{tipo}")
    public Map<String, Object> listar(@PathVariable String tipo) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("tipo", tipo);
        switch (tipo) {
            case "resultado" -> {
                m.put("rotulo", "Resultado da visita");
                m.put("campo", "STATUS_COLETA_VIS1 a STATUS_COLETA_VIS_M3");
                m.put("opcoes", Map.of("motivo", MOTIVOS_VISITA));
                m.put("linhas", jdbc.queryForList("""
                    select d.texto_origem chave, d.motivo_normalizado motivo, d.sucesso, d.origem, d.alterado_por, d.alterado_em,
                           (select count(*) from tentativa t where t.resultado = d.texto_origem) uso
                    from de_para_resultado_visita d order by uso desc, d.texto_origem"""));
                m.put("aClassificar", jdbc.queryForList("""
                    select t.resultado chave, count(*) uso from tentativa t
                    where t.resultado is not null and not exists (select 1 from de_para_resultado_visita d where d.texto_origem = t.resultado)
                    group by 1 order by 2 desc, 1 limit 100"""));
                m.put("fonte", "de_para_resultado_visita, tentativa");
            }
            case "aura" -> {
                m.put("rotulo", "Status da Aura");
                m.put("campo", "Aura: status");
                m.put("opcoes", Map.of("status", STATUS_AURA));
                m.put("linhas", jdbc.queryForList("""
                    select d.texto_origem chave, d.status_normalizado status, d.respondeu, d.agendou, d.origem, d.alterado_por, d.alterado_em,
                           (select count(*) from contato_aura c where c.status_chave = d.texto_origem) uso
                    from de_para_status_aura d order by uso desc, d.texto_origem"""));
                m.put("aClassificar", jdbc.queryForList("""
                    select c.status_chave chave, count(*) uso from contato_aura c
                    where c.status_chave is not null and not exists (select 1 from de_para_status_aura d where d.texto_origem = c.status_chave)
                    group by 1 order by 2 desc, 1 limit 100"""));
                m.put("fonte", "de_para_status_aura, contato_aura");
            }
            case "ocorrencia" -> {
                m.put("rotulo", "Ocorrência da cerca");
                m.put("campo", "Cerca: Última Ocorrência");
                m.put("opcoes", Map.of("motivo", MOTIVOS_OCORRENCIA));
                m.put("linhas", jdbc.queryForList("""
                    select d.texto_origem chave, d.motivo_normalizado motivo, d.insucesso, d.origem, d.alterado_por, d.alterado_em,
                           (select count(*) from ocorrencia_toolbox t where t.ocorrencia_chave = d.texto_origem) uso
                    from de_para_ocorrencia d order by uso desc, d.texto_origem"""));
                m.put("aClassificar", jdbc.queryForList("""
                    select t.ocorrencia_chave chave, count(*) uso from ocorrencia_toolbox t
                    where t.ocorrencia_chave is not null and not exists (select 1 from de_para_ocorrencia d where d.texto_origem = t.ocorrencia_chave)
                    group by 1 order by 2 desc, 1 limit 100"""));
                m.put("fonte", "de_para_ocorrencia, ocorrencia_toolbox");
            }
            case "parceiro" -> {
                m.put("rotulo", "Parceiro");
                m.put("campo", "EMPRESA_VIS1 a EMPRESA_VIS_M3, Cerca: Transportadora");
                m.put("opcoes", Map.of("tipo", TIPOS_PARCEIRO));
                var sql = """
                    select p.nome_normalizado chave, p.tipo, p.transportadora_toolbox transportadora, p.tipo_origem origem,
                           p.alterado_por, p.alterado_em,
                           (select count(*) from tentativa t where t.parceiro_id = p.id) uso
                    from parceiro p %s order by uso desc, p.nome_normalizado""";
                m.put("linhas", jdbc.queryForList(sql.formatted("where p.tipo_origem <> 'PRELIMINAR'")));
                m.put("aClassificar", jdbc.queryForList(sql.formatted("where p.tipo_origem = 'PRELIMINAR'")));
                m.put("fonte", "parceiro, tentativa");
            }
            default -> throw new RecusaCarga(HttpStatus.NOT_FOUND, "De-para desconhecido. Use resultado, aura, ocorrencia ou parceiro.");
        }
        m.put("recalculo", RecalculoController.situacao(jdbc, tarefas));
        return m;
    }

    /**
     * chave: o texto como esta na base (ja normalizado) ou o nome do parceiro. Os demais campos dependem do tipo:
     * resultado {motivo, sucesso}, aura {status, respondeu, agendou}, ocorrencia {motivo, insucesso}, parceiro {tipo, transportadora}.
     */
    public record Alteracao(String chave, String motivo, Boolean sucesso, String status, Boolean respondeu, Boolean agendou,
                            Boolean insucesso, String tipo, String transportadora, String origem) {}

    @PutMapping("/{tipo}")
    @Transactional
    public Map<String, Object> alterar(@PathVariable String tipo, @RequestBody Alteracao a, Principal quem) {
        String chave = "parceiro".equals(tipo) ? (a.chave() == null ? null : a.chave().strip()) : Normalizador.chave(a.chave());
        if (chave == null || chave.isBlank() || chave.length() > 200) throw new IllegalArgumentException("Informe o texto a classificar.");
        String origem = a.origem() == null ? "PRELIMINAR" : a.origem();
        if (!ORIGENS.contains(origem)) throw new IllegalArgumentException("Origem inválida: use preliminar ou informado pela Vivo.");
        String u = quem.getName();
        switch (tipo) {
            case "resultado" -> {
                exigir(MOTIVOS_VISITA, a.motivo(), "motivo");
                jdbc.update("""
                    insert into de_para_resultado_visita (texto_origem, motivo_normalizado, sucesso, origem, alterado_por, alterado_em)
                    values (?, ?, ?, ?, ?, now())
                    on conflict (texto_origem) do update set motivo_normalizado = excluded.motivo_normalizado, sucesso = excluded.sucesso,
                      origem = excluded.origem, alterado_por = excluded.alterado_por, alterado_em = now()""",
                        chave, a.motivo(), Boolean.TRUE.equals(a.sucesso()), origem, u);
            }
            case "aura" -> {
                exigir(STATUS_AURA, a.status(), "status");
                jdbc.update("""
                    insert into de_para_status_aura (texto_origem, status_normalizado, respondeu, agendou, origem, alterado_por, alterado_em)
                    values (?, ?, ?, ?, ?, ?, now())
                    on conflict (texto_origem) do update set status_normalizado = excluded.status_normalizado, respondeu = excluded.respondeu,
                      agendou = excluded.agendou, origem = excluded.origem, alterado_por = excluded.alterado_por, alterado_em = now()""",
                        chave, a.status(), Boolean.TRUE.equals(a.respondeu()), Boolean.TRUE.equals(a.agendou()), origem, u);
            }
            case "ocorrencia" -> {
                exigir(MOTIVOS_OCORRENCIA, a.motivo(), "motivo");
                jdbc.update("""
                    insert into de_para_ocorrencia (texto_origem, motivo_normalizado, insucesso, origem, alterado_por, alterado_em)
                    values (?, ?, ?, ?, ?, now())
                    on conflict (texto_origem) do update set motivo_normalizado = excluded.motivo_normalizado, insucesso = excluded.insucesso,
                      origem = excluded.origem, alterado_por = excluded.alterado_por, alterado_em = now()""",
                        chave, a.motivo(), Boolean.TRUE.equals(a.insucesso()), origem, u);
            }
            case "parceiro" -> {
                exigir(TIPOS_PARCEIRO, a.tipo(), "tipo");
                String transp = a.transportadora() == null || a.transportadora().isBlank() ? null : a.transportadora().strip();
                if (transp != null && transp.length() > 120) throw new IllegalArgumentException("A transportadora passa de 120 caracteres.");
                // o parceiro sai da fila quando a origem deixa de ser a leitura preliminar pelo nome
                int n = jdbc.update("""
                    update parceiro set tipo = ?, transportadora_toolbox = ?, tipo_origem = ?, alterado_por = ?, alterado_em = now()
                    where nome_normalizado = ?""", a.tipo(), transp, origem, u, chave);
                if (n == 0) throw new RecusaCarga(HttpStatus.NOT_FOUND, "O parceiro " + chave + " não está na base.");
            }
            default -> throw new RecusaCarga(HttpStatus.NOT_FOUND, "De-para desconhecido. Use resultado, aura, ocorrencia ou parceiro.");
        }
        return listar(tipo);
    }

    private static void exigir(List<String> validos, String v, String campo) {
        if (v == null || !validos.contains(v)) throw new IllegalArgumentException("Valor inválido para " + campo + ".");
    }
}
