package br.com.eng.recupera.agente;

/**
 * O modelo que reescreve o texto montado por regra. O agente so entrega texto ja montado (agregados, datas e
 * identificadores de ordem), nunca cadastro (CLAUDE.md, regra 1).
 */
public interface ModeloDeTexto {

    /** Responde ao texto do usuario sob a instrucao de sistema. Sem texto valido, lanca excecao: o agente volta a regra. */
    String responder(String sistema, String usuario);

    /** Como a tela nomeia a origem da resposta: "modelo local", "modelo Gemini". */
    String descricao();

    /** Falha do modelo com motivo seguro para log: nunca repete o texto enviado nem a resposta. */
    final class FalhaModelo extends RuntimeException {
        public FalhaModelo(String motivo) { super(motivo, null, false, false); }
    }
}
