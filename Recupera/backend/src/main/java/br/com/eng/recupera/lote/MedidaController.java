package br.com.eng.recupera.lote;

import org.springframework.web.bind.annotation.*;

import java.util.Map;

/**
 * T15 | Medida (docs/12, secao 8).
 *   GET    /api/medida                 lotes com piloto e a comparacao dos grupos
 *   POST   /api/medida/{lote}/simular  desfecho ficticio (so com base ficticia)
 *   DELETE /api/medida/{lote}/simular  tira o desfecho ficticio (so com base ficticia)
 */
@RestController
@RequestMapping("/api/medida")
public class MedidaController {
    private final MedidaService medida;

    public MedidaController(MedidaService medida) { this.medida = medida; }

    @GetMapping
    public Map<String, Object> medida() { return medida.medida(); }

    @PostMapping("/{lote}/simular")
    public Map<String, Object> simular(@PathVariable long lote) { return medida.simular(lote); }

    @DeleteMapping("/{lote}/simular")
    public Map<String, Object> desfazer(@PathVariable long lote) { return medida.desfazer(lote); }
}
