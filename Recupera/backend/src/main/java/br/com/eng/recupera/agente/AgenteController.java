package br.com.eng.recupera.agente;

import br.com.eng.recupera.lote.LoteService;
import org.springframework.util.MultiValueMap;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

/**
 * Agente (T7). POST /api/f1/agente?cluster=... (ou /api/agente/1) com {"pergunta": "..."}; GET .../atalhos com as
 * perguntas sugeridas no filtro atual; POST /api/pontos/{n}/lote/rascunho para "Preparar com o agente" (T12).
 */
@RestController
public class AgenteController {
    private final AgenteService agente;

    public AgenteController(AgenteService agente) { this.agente = agente; }

    @PostMapping({"/api/f{frente}/agente", "/api/agente/{frente}"})
    public Map<String, Object> perguntar(@PathVariable int frente, @RequestParam MultiValueMap<String, String> q,
                                         @RequestBody Map<String, String> body) {
        return agente.perguntar(frente, body.getOrDefault("pergunta", ""), q);
    }

    @GetMapping({"/api/f{frente}/agente/atalhos", "/api/agente/{frente}/atalhos"})
    public Map<String, Object> atalhos(@PathVariable int frente, @RequestParam MultiValueMap<String, String> q) {
        return agente.atalhos(frente, q);
    }

    @PostMapping("/api/pontos/{n}/lote/rascunho")
    public Map<String, Object> rascunho(@PathVariable int n, @RequestParam MultiValueMap<String, String> q,
                                        @RequestBody LoteService.Pedido pedido) {
        return agente.rascunhoLote(n, q, pedido);
    }
}
