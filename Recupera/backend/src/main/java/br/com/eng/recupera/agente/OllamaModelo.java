package br.com.eng.recupera.agente;

import org.springframework.ai.chat.client.ChatClient;

/** Modelo local (Spring AI com Ollama), como no kit. */
final class OllamaModelo implements ModeloDeTexto {
    private final ChatClient chat;

    OllamaModelo(ChatClient.Builder builder) { this.chat = builder.build(); }

    @Override
    public String responder(String sistema, String usuario) {
        // o texto vai como parametro do modelo de prompt, para chaves no texto nao virarem variaveis
        return chat.prompt().system(sistema).user(u -> u.text("{t}").param("t", usuario)).call().content();
    }

    @Override
    public String descricao() { return "modelo local"; }
}
