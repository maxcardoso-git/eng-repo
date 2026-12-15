package br.com.eng.recupera.lote;

import br.com.eng.recupera.base.BaseService;
import br.com.eng.recupera.exportacao.Csv;
import br.com.eng.recupera.filtro.FiltroParams;
import br.com.eng.recupera.ponto.AnalisePonto;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.util.MultiValueMap;
import org.springframework.web.bind.annotation.*;

import java.nio.charset.StandardCharsets;
import java.security.Principal;
import java.util.Map;
import java.util.stream.Collectors;

/**
 * Lote de um ponto (docs/12, T12 e secao 8). Os filtros vem na URL, como na lista; o corpo traz as ordens marcadas
 * (ou "todas"), o piloto e o texto editado. O usuario e o da sessao, nunca o do corpo.
 *   POST /api/pontos/{n}/lote/previa   destino, quantidade e rascunho por regra
 *   POST /api/pontos/{n}/lote          registra e chama o sistema simulado ("Disparar (simulado)")
 *   GET  /api/lotes/{id}/csv           o lote com o grupo do piloto e a resposta
 */
@RestController
@RequestMapping("/api")
public class LoteController {
    private final LoteService lotes;
    private final BaseService base;

    public LoteController(LoteService lotes, BaseService base) { this.lotes = lotes; this.base = base; }

    private AnalisePonto.Contexto contexto(MultiValueMap<String, String> q) {
        return new AnalisePonto.Contexto(FiltroParams.de(q), q, base.dataCorte());
    }

    /** A query de filtros como veio, para gravar no lote (o que a tela mostrava em chip). */
    private static String query(MultiValueMap<String, String> q) {
        return q.entrySet().stream().flatMap(e -> e.getValue().stream().map(v -> e.getKey() + "=" + v)).collect(Collectors.joining("&"));
    }

    @PostMapping("/pontos/{n}/lote/previa")
    public Map<String, Object> previa(@PathVariable int n, @RequestParam MultiValueMap<String, String> q,
                                      @RequestBody LoteService.Pedido pedido) {
        return lotes.previa(n, contexto(q), pedido);
    }

    @PostMapping("/pontos/{n}/lote")
    public Map<String, Object> registrar(@PathVariable int n, @RequestParam MultiValueMap<String, String> q,
                                         @RequestBody LoteService.Pedido pedido, Principal quem) {
        return lotes.registrar(n, contexto(q), query(q), pedido, quem.getName());
    }

    @GetMapping("/lotes/{id}/csv")
    public ResponseEntity<String> csv(@PathVariable long id) {
        String nome = lotes.prefixoArquivo() + "lote_" + id + "_integracao_simulada.csv";
        return ResponseEntity.ok().header(HttpHeaders.CONTENT_DISPOSITION, "attachment; filename=\"" + nome + "\"")
                .contentType(new MediaType("text", "csv", StandardCharsets.UTF_8)).body(Csv.de(lotes.linhasCsv(id)));
    }
}
