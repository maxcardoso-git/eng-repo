package br.com.eng.recupera.agente;

import com.fasterxml.jackson.databind.JsonNode;
import org.springframework.http.MediaType;
import org.springframework.http.client.JdkClientHttpRequestFactory;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientResponseException;

import java.net.http.HttpClient;
import java.time.Duration;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * Gemini pela API REST (generateContent), com a chave no cabecalho x-goog-api-key, nunca na URL. Sem SDK: uma chamada
 * de texto para texto, sem ferramenta. O que sai daqui e o mesmo que ia ao modelo local: o texto montado por regra.
 */
final class GeminiModelo implements ModeloDeTexto {
    static final String URL_PADRAO = "https://generativelanguage.googleapis.com";

    private final RestClient http;
    private final String modelo;
    private final Map<String, Object> geracao;

    GeminiModelo(RestClient http, String modelo, String pensamento, int maxTokens) {
        this.http = http;
        this.modelo = modelo;
        // maxOutputTokens inclui os tokens de raciocinio; sem pensamento configurado, vale o padrao do modelo
        this.geracao = pensamento == null || pensamento.isBlank()
                ? Map.of("maxOutputTokens", maxTokens)
                : Map.of("maxOutputTokens", maxTokens,
                         "thinkingConfig", Map.of("thinkingLevel", pensamento.strip().toUpperCase(Locale.ROOT)));
    }

    /** Endereco e chave. Separado da fabrica de requisicoes para o teste ligar o servidor simulado. */
    static RestClient.Builder configurar(RestClient.Builder b, String url, String chave) {
        return b.baseUrl(url == null || url.isBlank() ? URL_PADRAO : url.strip())
                .defaultHeader("x-goog-api-key", chave.strip());
    }

    static GeminiModelo criar(RestClient.Builder b, String url, String chave, String modelo, String pensamento,
                              int maxTokens, Duration limite) {
        var f = new JdkClientHttpRequestFactory(HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(10)).build());
        f.setReadTimeout(limite);
        return new GeminiModelo(configurar(b, url, chave).requestFactory(f).build(), modelo, pensamento, maxTokens);
    }

    @Override
    public String responder(String sistema, String usuario) {
        Map<String, Object> corpo = Map.of(
                "systemInstruction", Map.of("parts", List.of(Map.of("text", sistema))),
                "contents", List.of(Map.of("role", "user", "parts", List.of(Map.of("text", usuario)))),
                "generationConfig", geracao);
        JsonNode r;
        try {
            r = http.post().uri("/v1beta/models/{modelo}:generateContent", modelo)
                    .contentType(MediaType.APPLICATION_JSON).body(corpo).retrieve().body(JsonNode.class);
        } catch (RestClientResponseException e) {
            throw new FalhaModelo("HTTP " + e.getStatusCode().value() + statusDoErro(e));
        }
        return texto(r);
    }

    /** O texto da resposta, sem as partes de raciocinio. Recusa, corte por limite ou resposta vazia viram falha. */
    static String texto(JsonNode r) {
        if (r == null) throw new FalhaModelo("resposta vazia");
        String bloqueio = r.path("promptFeedback").path("blockReason").asText("");
        if (!bloqueio.isEmpty()) throw new FalhaModelo("pergunta bloqueada: " + bloqueio);
        JsonNode c = r.path("candidates").path(0);
        if (c.isMissingNode()) throw new FalhaModelo("sem candidato");
        String fim = c.path("finishReason").asText("");
        // MAX_TOKENS cortaria o texto no meio de um numero; SAFETY, RECITATION e afins nao trazem resposta utilizavel
        if (!"STOP".equals(fim)) throw new FalhaModelo("parada: " + (fim.isEmpty() ? "sem motivo" : fim));
        var sb = new StringBuilder();
        for (JsonNode p : c.path("content").path("parts")) {
            if (!p.path("thought").asBoolean(false)) sb.append(p.path("text").asText(""));
        }
        if (sb.toString().isBlank()) throw new FalhaModelo("resposta sem texto");
        return sb.toString();
    }

    /** So o codigo de status do Google (INVALID_ARGUMENT, PERMISSION_DENIED...), nunca a mensagem livre. */
    private static String statusDoErro(RestClientResponseException e) {
        try {
            JsonNode j = new com.fasterxml.jackson.databind.ObjectMapper().readTree(e.getResponseBodyAsString());
            String s = j.path("error").path("status").asText("");
            return s.matches("[A-Z_]{1,40}") ? " " + s : "";
        } catch (Exception ignorado) {
            return "";
        }
    }

    @Override
    public String descricao() { return "modelo Gemini"; }
}
