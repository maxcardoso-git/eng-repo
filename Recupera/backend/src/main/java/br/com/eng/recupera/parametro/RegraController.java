package br.com.eng.recupera.parametro;

import br.com.eng.recupera.exportacao.Csv;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.nio.charset.StandardCharsets;
import java.security.Principal;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Regras e parametros (docs/15, secao 3.5), em Administracao.
 * GET  /api/regras                 regras por tema, comportamentos, classificacao dos parceiros, historico recente
 * POST /api/regras/efeito          efeito da mudanca antes de salvar (nada e gravado)
 * PUT  /api/regras                 grava com motivo e recalcula a base em uso
 * GET  /api/regras/historico.csv   historico completo das alteracoes
 */
@RestController
@RequestMapping("/api/regras")
public class RegraController {
    private final RegraService regras;

    public RegraController(RegraService regras) { this.regras = regras; }

    @GetMapping
    public Map<String, Object> listar() { return regras.listar(); }

    @PostMapping("/efeito")
    public Map<String, Object> efeito(@RequestBody RegraService.Mudanca m) { return regras.efeito(m); }

    @PutMapping
    public Map<String, Object> salvar(@RequestBody RegraService.Mudanca m, Principal quem) { return regras.salvar(m, quem.getName()); }

    @GetMapping("/historico.csv")
    public ResponseEntity<String> historico() {
        List<Map<String, Object>> linhas = regras.historico(0).stream().map(h -> {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("quando", h.get("alterado_em"));
            m.put("quem", h.get("alterado_por"));
            m.put("tipo", h.get("tipo"));
            m.put("regra", h.get("regra") == null ? h.get("chave") : h.get("regra"));
            m.put("valor_anterior", h.get("valor_antes"));
            m.put("valor_novo", h.get("valor_depois"));
            m.put("motivo", h.get("motivo"));
            return m;
        }).toList();
        if (linhas.isEmpty()) linhas = List.of(new LinkedHashMap<>(Map.of("quando", "", "quem", "", "tipo", "", "regra", "",
                "valor_anterior", "", "valor_novo", "", "motivo", "")));
        return ResponseEntity.ok().header(HttpHeaders.CONTENT_DISPOSITION, "attachment; filename=\"recupera_historico_regras.csv\"")
                .contentType(new MediaType("text", "csv", StandardCharsets.UTF_8)).body(Csv.de(linhas));
    }
}
