package br.com.eng.recupera.config;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

/** Verificacao de vida para o proxy e o docker compose. Aberta, sem dado nenhum. */
@RestController
public class SaudeController {
    @GetMapping("/api/saude")
    public Map<String, String> saude() { return Map.of("situacao", "ok"); }
}
