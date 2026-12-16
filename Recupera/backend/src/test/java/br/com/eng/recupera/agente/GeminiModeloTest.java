package br.com.eng.recupera.agente;

import org.junit.jupiter.api.Test;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestClient;

import java.util.concurrent.ExecutionException;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.*;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withStatus;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;

/** Gemini sem rede: o servidor simulado confere o pedido e devolve respostas no formato da API. */
class GeminiModeloTest {
    private static final String URL = "https://gemini.teste/v1beta/models/gemini-3.8-flash:generateContent";

    private MockRestServiceServer servidor;

    private GeminiModelo modelo(String pensamento) {
        RestClient.Builder b = GeminiModelo.configurar(RestClient.builder(), "https://gemini.teste", "chave-de-teste");
        servidor = MockRestServiceServer.bindTo(b).build();
        return new GeminiModelo(b.build(), "gemini-3.8-flash", pensamento, 4096);
    }

    private static String candidato(String fim, String partes) {
        return "{\"candidates\":[{\"content\":{\"role\":\"model\",\"parts\":[" + partes + "]},\"finishReason\":\"" + fim + "\"}]}";
    }

    @Test
    void enviaInstrucaoTextoEPensamentoEDevolveSoATextoFinal() {
        var m = modelo("low");
        servidor.expect(requestTo(URL))
                .andExpect(method(HttpMethod.POST))
                .andExpect(header("x-goog-api-key", "chave-de-teste"))
                .andExpect(jsonPath("$.systemInstruction.parts[0].text").value("Instrução"))
                .andExpect(jsonPath("$.contents[0].role").value("user"))
                .andExpect(jsonPath("$.contents[0].parts[0].text").value("Pergunta: quantas ordens?"))
                .andExpect(jsonPath("$.generationConfig.maxOutputTokens").value(4096))
                .andExpect(jsonPath("$.generationConfig.thinkingConfig.thinkingLevel").value("LOW"))
                .andRespond(withSuccess(candidato("STOP",
                        "{\"text\":\"raciocinio interno\",\"thought\":true},{\"text\":\"São 307 ordens.\",\"thoughtSignature\":\"YWJj\"}"),
                        MediaType.APPLICATION_JSON));

        assertThat(m.responder("Instrução", "Pergunta: quantas ordens?")).isEqualTo("São 307 ordens.");
        servidor.verify();
    }

    @Test
    void semPensamentoConfiguradoNaoMandaThinkingConfig() {
        var m = modelo("");
        servidor.expect(requestTo(URL))
                .andExpect(jsonPath("$.generationConfig.thinkingConfig").doesNotExist())
                .andRespond(withSuccess(candidato("STOP", "{\"text\":\"ok\"}"), MediaType.APPLICATION_JSON));
        assertThat(m.responder("s", "u")).isEqualTo("ok");
    }

    @Test
    void respostaCortadaPeloLimiteEFalha() {
        var m = modelo("low");
        servidor.expect(requestTo(URL))
                .andRespond(withSuccess(candidato("MAX_TOKENS", "{\"text\":\"São 3\"}"), MediaType.APPLICATION_JSON));
        assertThatThrownBy(() -> m.responder("s", "u"))
                .isInstanceOf(ModeloDeTexto.FalhaModelo.class).hasMessage("parada: MAX_TOKENS");
    }

    @Test
    void perguntaBloqueadaEFalha() {
        var m = modelo("low");
        servidor.expect(requestTo(URL))
                .andRespond(withSuccess("{\"promptFeedback\":{\"blockReason\":\"SAFETY\"}}", MediaType.APPLICATION_JSON));
        assertThatThrownBy(() -> m.responder("s", "u"))
                .isInstanceOf(ModeloDeTexto.FalhaModelo.class).hasMessage("pergunta bloqueada: SAFETY");
    }

    @Test
    void erroHttpViraFalhaSoComCodigoEStatus() {
        var m = modelo("low");
        servidor.expect(requestTo(URL))
                .andRespond(withStatus(HttpStatus.FORBIDDEN).contentType(MediaType.APPLICATION_JSON)
                        .body("{\"error\":{\"code\":403,\"message\":\"texto livre que nao vai ao log\",\"status\":\"PERMISSION_DENIED\"}}"));
        assertThatThrownBy(() -> m.responder("s", "u"))
                .isInstanceOf(ModeloDeTexto.FalhaModelo.class).hasMessage("HTTP 403 PERMISSION_DENIED");
    }

    @Test
    void respostaSemTextoEFalha() {
        var m = modelo("low");
        servidor.expect(requestTo(URL))
                .andRespond(withSuccess(candidato("STOP", "{\"text\":\"so raciocinio\",\"thought\":true}"), MediaType.APPLICATION_JSON));
        assertThatThrownBy(() -> m.responder("s", "u"))
                .isInstanceOf(ModeloDeTexto.FalhaModelo.class).hasMessage("resposta sem texto");
    }

    @Test
    void motivoDoLogDesembrulhaAFalhaENaoRepeteTexto() {
        assertThat(AgenteService.motivo(new ExecutionException(new ModeloDeTexto.FalhaModelo("HTTP 429 RESOURCE_EXHAUSTED"))))
                .isEqualTo("HTTP 429 RESOURCE_EXHAUSTED");
        assertThat(AgenteService.motivo(new ExecutionException(new IllegalStateException("Pergunta: dado sensivel"))))
                .isEqualTo("IllegalStateException");
    }
}
