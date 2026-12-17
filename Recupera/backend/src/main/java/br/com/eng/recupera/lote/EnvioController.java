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
 * Envio, Acoes registradas e Destinos (simulado) (docs/15, secoes 5.5, 5.8 e 8). Filtros e recorte da lista vem na URL.
 *   POST /api/envios/previa             o que vai, para onde, piloto, medida e o texto por regra
 *   POST /api/envios                    "Confirmar envio (simulado)": grava a acao e a tarefa no destino
 *   GET  /api/acoes-registradas         faixa, acoes e cargas
 *   GET  /api/acoes-registradas/{id}    a acao aberta, com a leitura por carga
 *   POST /api/acoes-registradas/{id}/encerrar
 *   GET  /api/acoes-registradas/{id}/csv
 *   GET  /api/destinos?destino=AURA     abas e tarefas
 *   POST /api/destinos/tarefas/{id}/baixa
 */
@RestController
@RequestMapping("/api")
public class EnvioController {
    private final EnvioService envios;
    private final AcaoRegistradaService acoes;
    private final BaseService base;

    public EnvioController(EnvioService envios, AcaoRegistradaService acoes, BaseService base) {
        this.envios = envios; this.acoes = acoes; this.base = base;
    }

    private AnalisePonto.Contexto contexto(MultiValueMap<String, String> q) {
        return new AnalisePonto.Contexto(FiltroParams.de(q), q, base.dataCorte());
    }

    private static String query(MultiValueMap<String, String> q) {
        return q.entrySet().stream().flatMap(e -> e.getValue().stream().map(v -> e.getKey() + "=" + v)).collect(Collectors.joining("&"));
    }

    @PostMapping("/envios/previa")
    public Map<String, Object> previa(@RequestParam MultiValueMap<String, String> q, @RequestBody EnvioService.Pedido p) {
        return envios.previa(contexto(q), p);
    }

    @PostMapping("/envios")
    public Map<String, Object> registrar(@RequestParam MultiValueMap<String, String> q, @RequestBody EnvioService.Pedido p, Principal quem) {
        return envios.registrar(contexto(q), query(q), p, quem.getName());
    }

    @GetMapping("/acoes-registradas")
    public Map<String, Object> painel() { return acoes.painel(); }

    @GetMapping("/acoes-registradas/{id}")
    public Map<String, Object> detalhe(@PathVariable long id) { return acoes.detalhe(id); }

    @PostMapping("/acoes-registradas/{id}/encerrar")
    public Map<String, Object> encerrar(@PathVariable long id, Principal quem) { return acoes.encerrar(id, quem.getName()); }

    @GetMapping("/acoes-registradas/{id}/csv")
    public ResponseEntity<String> csv(@PathVariable long id) {
        String nome = envios.prefixoArquivo() + "acao_" + acoes.protocolo(id) + "_integracao_simulada.csv";
        return ResponseEntity.ok().header(HttpHeaders.CONTENT_DISPOSITION, "attachment; filename=\"" + nome + "\"")
                .contentType(new MediaType("text", "csv", StandardCharsets.UTF_8)).body(Csv.de(acoes.csv(id)));
    }

    @GetMapping("/destinos")
    public Map<String, Object> destinos(@RequestParam(required = false) String destino) { return acoes.destinos(destino); }

    @PostMapping("/destinos/tarefas/{id}/baixa")
    public Map<String, Object> baixa(@PathVariable long id, @RequestBody AcaoRegistradaService.Baixa b, Principal quem) {
        return acoes.baixa(id, b, quem.getName());
    }
}
