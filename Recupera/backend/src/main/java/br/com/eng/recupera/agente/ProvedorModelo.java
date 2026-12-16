package br.com.eng.recupera.agente;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.ai.chat.client.ChatClient;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;

import java.time.Duration;
import java.util.Locale;

/**
 * Escolhe o modelo do agente por configuracao (recupera.agente.provedor):
 * vazio, modo sem modelo (respostas por regra, docs/12 secao 7); "ollama", modelo local; "gemini", Gemini API.
 * Configuracao incompleta ou desconhecida cai no modo sem modelo, com aviso no log: a demonstracao nao depende do modelo.
 */
@Component
public class ProvedorModelo {
    private static final Logger log = LoggerFactory.getLogger(ProvedorModelo.class);

    private final ModeloDeTexto ativo;

    public ProvedorModelo(ObjectProvider<ChatClient.Builder> ollama, ObjectProvider<RestClient.Builder> rest,
                          @Value("${recupera.agente.provedor:}") String provedor,
                          @Value("${recupera.agente.limite-segundos:90}") int limiteSegundos,
                          @Value("${recupera.gemini.chave:}") String chave,
                          @Value("${recupera.gemini.modelo:gemini-3.8-flash}") String modelo,
                          @Value("${recupera.gemini.pensamento:low}") String pensamento,
                          @Value("${recupera.gemini.max-tokens:4096}") int maxTokens,
                          @Value("${recupera.gemini.url:}") String url) {
        String p = provedor == null ? "" : provedor.strip().toLowerCase(Locale.ROOT);
        ModeloDeTexto m = null;
        switch (p) {
            case "" -> log.info("Agente sem modelo: respostas montadas por regra.");
            case "ollama" -> {
                ChatClient.Builder b = ollama.getIfAvailable();
                if (b == null) log.warn("Agente: provedor ollama sem o Spring AI configurado. Respostas por regra.");
                else m = new OllamaModelo(b);
            }
            case "gemini" -> {
                if (chave == null || chave.isBlank()) {
                    log.warn("Agente: provedor gemini sem chave (RECUPERA_GEMINI_CHAVE). Respostas por regra.");
                } else {
                    RestClient.Builder b = rest.getIfAvailable(RestClient::builder);
                    m = GeminiModelo.criar(b, url, chave, modelo.strip(), pensamento, maxTokens, Duration.ofSeconds(limiteSegundos));
                }
            }
            default -> log.warn("Agente: provedor desconhecido. Use ollama ou gemini. Respostas por regra.");
        }
        this.ativo = m;
        if (m instanceof GeminiModelo) log.info("Agente com o modelo Gemini ({}).", modelo.strip());
        else if (m != null) log.info("Agente com modelo local (Ollama).");
    }

    /** O modelo configurado, ou null no modo sem modelo. */
    public ModeloDeTexto ativo() { return ativo; }
}
