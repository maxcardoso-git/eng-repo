package br.com.eng.recupera.ponto;

import br.com.eng.recupera.base.BaseService;
import br.com.eng.recupera.base.RecusaCarga;
import br.com.eng.recupera.exportacao.Csv;
import br.com.eng.recupera.filtro.FiltroParams;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.util.MultiValueMap;
import org.springframework.web.bind.annotation.*;

import java.nio.charset.StandardCharsets;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Pontos (docs/12, secao 8): cartoes por frente, analise (T13), lista e CSV (T5), posicao de uma ordem na lista (T6).
 * Todos recebem os filtros da URL; grupo e periodo sao parametros do ponto, tambem na URL.
 */
@RestController
@RequestMapping("/api/pontos")
public class PontoController {
    private final PontoService pontos;
    private final PontoRepository repo;
    private final BaseService base;

    public PontoController(PontoService pontos, PontoRepository repo, BaseService base) {
        this.pontos = pontos; this.repo = repo; this.base = base;
    }

    private AnalisePonto.Contexto contexto(MultiValueMap<String, String> q) {
        return new AnalisePonto.Contexto(FiltroParams.de(q), q, base.dataCorte());
    }

    private void existe(int n) {
        if (repo.ponto(n) == null) throw new RecusaCarga(HttpStatus.NOT_FOUND, "Ponto " + n + " não existe. Os pontos vão de 1 a 15.");
    }

    private AnalisePonto pronto(int n) {
        existe(n);
        AnalisePonto p = pontos.analise(n);
        if (p == null) throw new RecusaCarga(HttpStatus.NOT_FOUND, "A análise do ponto " + n + " ainda está em construção.");
        return p;
    }

    @GetMapping
    public Map<String, Object> cartoes(@RequestParam int frente, @RequestParam MultiValueMap<String, String> q) {
        var c = contexto(q);
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("frente", frente);
        m.put("pontos", pontos.cartoes(frente, c));
        m.putAll(pontos.rodape(c));
        return m;
    }

    @GetMapping("/{n}/analise")
    public Map<String, Object> analise(@PathVariable int n, @RequestParam MultiValueMap<String, String> q) {
        existe(n);
        return pontos.analise(n, contexto(q));
    }

    @GetMapping("/{n}/lista")
    public ResponseEntity<?> lista(@PathVariable int n, @RequestParam MultiValueMap<String, String> q,
                                   @RequestParam(defaultValue = "json") String formato,
                                   @RequestParam(defaultValue = "0") int pagina,
                                   @RequestParam(defaultValue = "25") int limite) {
        AnalisePonto p = pronto(n);
        var c = contexto(q);
        if (c.corte() == null) throw new RecusaCarga(HttpStatus.CONFLICT, "Nenhuma base carregada.");
        if ("csv".equals(formato)) {
            String nome = pontos.prefixoArquivo() + "ponto" + String.format("%02d", n) + "_lista_" + c.corte() + ".csv";
            return ResponseEntity.ok().header(HttpHeaders.CONTENT_DISPOSITION, "attachment; filename=\"" + nome + "\"")
                    .contentType(new MediaType("text", "csv", StandardCharsets.UTF_8)).body(Csv.de(pontos.linhasCsv(p, c)));
        }
        int lim = Math.max(1, Math.min(limite, 200));
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("ponto", repo.ponto(n));
        m.put("parametros", repo.parametros(n));
        m.put("total", pontos.contar(p, c));
        m.put("pagina", Math.max(0, pagina));
        m.put("limite", lim);
        m.put("linhas", pontos.linhas(p, c, Math.max(0, pagina), lim));
        m.put("regra", p.regra(c));
        m.put("campos", repo.campos(n));
        m.put("fonte", p.fonte());
        m.putAll(pontos.rodape(c));
        return ResponseEntity.ok(m);
    }

    @GetMapping("/{n}/lista/posicao")
    public Map<String, Object> posicao(@PathVariable int n, @RequestParam String ordem, @RequestParam MultiValueMap<String, String> q) {
        AnalisePonto p = pronto(n);
        var c = contexto(q);
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("ponto", n);
        m.put("posicao", c.corte() == null ? null : pontos.posicao(p, c, ordem));
        return m;
    }
}
