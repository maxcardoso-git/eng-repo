package br.com.eng.recupera.base;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

/**
 * Cobertura dos dados (docs/12, T16).
 * GET /api/cobertura                            pontos, campos de origem e preenchimento
 * GET /api/cobertura/campo?arquivo=ORDEM&campo=  valores distintos e textos fora do de-para
 */
@RestController
@RequestMapping("/api/cobertura")
public class CoberturaController {
    private final CoberturaService cobertura;

    public CoberturaController(CoberturaService cobertura) { this.cobertura = cobertura; }

    @GetMapping
    public Map<String, Object> pontos() { return cobertura.porPonto(); }

    @GetMapping("/campo")
    public Map<String, Object> campo(@RequestParam String arquivo, @RequestParam String campo) {
        return cobertura.campo(arquivo, campo);
    }
}
