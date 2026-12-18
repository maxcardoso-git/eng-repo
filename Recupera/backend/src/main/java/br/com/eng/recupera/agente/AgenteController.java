package br.com.eng.recupera.agente;

import br.com.eng.recupera.lote.EnvioService;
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
    private final IaService ia;

    public AgenteController(AgenteService agente, IaService ia) { this.agente = agente; this.ia = ia; }

    @GetMapping("/api/ordens/{id}/leitura")
    public Map<String, Object> leitura(@PathVariable String id) { return ia.leitura(id); }

    @GetMapping("/api/temas/{frente}/sugestoes")
    public Map<String, Object> sugestoes(@PathVariable int frente, @org.springframework.web.bind.annotation.RequestParam
            org.springframework.util.MultiValueMap<String, String> q) { return ia.sugestoes(frente, q); }

    @PostMapping("/api/sugestoes/{id}/{decisao}")
    public Map<String, Object> decidir(@PathVariable long id, @PathVariable String decisao, java.security.Principal quem) {
        if (!decisao.equals("aprovar") && !decisao.equals("descartar")) throw new IllegalArgumentException("Decisão inválida.");
        return ia.decidir(id, decisao.equals("aprovar"), quem.getName());
    }

    @PostMapping({"/api/f{frente}/agente", "/api/agente/{frente}"})
    public Map<String, Object> perguntar(@PathVariable int frente, @RequestParam MultiValueMap<String, String> q,
                                         @RequestBody Map<String, String> body) {
        AgenteService.TELA.set(body.get("tela"));
        try { return agente.perguntar(frente, body.getOrDefault("pergunta", ""), q); } finally { AgenteService.TELA.remove(); }
    }

    @GetMapping({"/api/f{frente}/agente/atalhos", "/api/agente/{frente}/atalhos"})
    public Map<String, Object> atalhos(@PathVariable int frente, @RequestParam MultiValueMap<String, String> q) {
        return agente.atalhos(frente, q);
    }

    @PostMapping("/api/envios/rascunho")
    public Map<String, Object> rascunho(@RequestParam MultiValueMap<String, String> q, @RequestBody EnvioService.Pedido pedido) {
        return agente.rascunhoLote(q, pedido);
    }
}
