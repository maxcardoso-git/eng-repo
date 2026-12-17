package br.com.eng.recupera.base;

import br.com.eng.recupera.parametro.RegraService;
import org.springframework.http.ResponseEntity;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Administracao (docs/15, secao 3.3): a tela inicial com seis blocos, cada um com a linha de situacao; e a busca de ordem
 * do topo (secao 3.1).
 */
@RestController
public class AdministracaoController {
    private final JdbcTemplate jdbc;
    private final BaseService base;
    private final CargaBaseService cargasBase;
    private final RegraService regras;
    private final CoberturaService cobertura;

    public AdministracaoController(JdbcTemplate jdbc, BaseService base, CargaBaseService cargasBase, RegraService regras,
                                   CoberturaService cobertura) {
        this.jdbc = jdbc; this.base = base; this.cargasBase = cargasBase; this.regras = regras; this.cobertura = cobertura;
    }

    @GetMapping("/api/administracao")
    public Map<String, Object> inicio() {
        Map<String, Object> m = new LinkedHashMap<>();
        var cargas = cargasBase.listar();
        m.put("tipo", base.tipoBase());
        m.put("ultimaCarga", cargas.isEmpty() ? null : cargas.get(0));
        Map<String, Object> c = new LinkedHashMap<>();
        c.put("quantas", cargas.size());
        c.put("de", cargas.isEmpty() ? null : cargas.get(cargas.size() - 1).get("dadosAte"));
        c.put("ate", cargas.isEmpty() ? null : cargas.get(0).get("dadosAte"));
        m.put("cargas", c);
        m.put("regras", regras.contagens());
        m.put("destinos", destinos());
        @SuppressWarnings("unchecked")
        var pontos = (List<Map<String, Object>>) cobertura.porPonto().get("pontos");
        m.put("cobertura", Map.of("situacoes", pontos.size(),
                "aguardando", pontos.stream().filter(p -> "AGUARDA_VIVO".equals(p.get("situacao"))).count()));
        m.put("apagar", base.contagens());
        return m;
    }

    /** Tarefas dos destinos simulados aguardando baixa (docs/15, secao 8). */
    private Map<String, Object> destinos() {
        boolean existe = jdbc.queryForObject("select to_regclass('public.destino_tarefa') is not null", Boolean.class);
        if (!existe) return Map.of("tarefas", 0, "aguardando", 0);
        return jdbc.queryForMap("""
            select count(*) tarefas, count(*) filter (where situacao in ('ENVIADA', 'RECEBIDA', 'ACEITA')) aguardando from destino_tarefa""");
    }

    /** Buscar ordem (topo): pelo numero exato da ordem na carga em uso. */
    @GetMapping("/api/ordens/buscar")
    public ResponseEntity<Map<String, Object>> buscar(@RequestParam String numero) {
        String n = numero == null ? "" : numero.strip();
        if (n.isEmpty() || n.length() > 60) throw new IllegalArgumentException("Digite o número da ordem.");
        var l = jdbc.queryForList("select ordem_id_bi from ordem where ordem_id_bi = ? or ordem_id_evento = ? limit 1", String.class, n, n);
        if (l.isEmpty()) return ResponseEntity.status(404).body(Map.of("mensagem", "Não encontrei esta ordem na base carregada."));
        return ResponseEntity.ok(Map.of("ordem", l.get(0)));
    }
}
