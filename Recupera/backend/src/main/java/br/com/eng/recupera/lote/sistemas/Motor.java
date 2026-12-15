package br.com.eng.recupera.lote.sistemas;

import org.springframework.stereotype.Component;

/** Motor de alocacao (simulado): recebe o pedido de realocacao. */
@Component
class Motor extends SistemaBase {
    @Override public String codigo() { return "MOTOR"; }
    @Override public String rotulo() { return "Motor de alocação"; }
    @Override public String tipoTexto() { return "Pedido ao motor"; }
    @Override String mensagem(long aceitas, int enviadas) {
        return aceitas == 0 ? "Pedido recusado pelo motor: nenhuma das " + ordens(enviadas) + " pode ser realocada."
                : "Pedido de realocação registrado no motor para " + ordens(aceitas) + " de " + enviadas + ".";
    }
}
