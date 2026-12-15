package br.com.eng.recupera.lote.sistemas;

import org.springframework.stereotype.Component;

/** Aura (simulada): recebe o pedido de jornada. A mensagem ao cliente continua sendo a dos modelos da Vivo. */
@Component
class Aura extends SistemaBase {
    @Override public String codigo() { return "AURA"; }
    @Override public String rotulo() { return "Aura"; }
    @Override public String tipoTexto() { return "Pedido de jornada"; }
    @Override String mensagem(long aceitas, int enviadas) {
        return aceitas == 0 ? "Pedido de jornada recusado: nenhuma das " + ordens(enviadas) + " pode entrar."
                : "Pedido de jornada registrado para " + ordens(aceitas) + " de " + enviadas + ". A Aura usa os modelos de mensagem da Vivo.";
    }
}
