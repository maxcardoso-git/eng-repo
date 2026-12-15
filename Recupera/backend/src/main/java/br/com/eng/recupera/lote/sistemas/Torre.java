package br.com.eng.recupera.lote.sistemas;

import org.springframework.stereotype.Component;

/** Torre de controle (simulada): recebe o chamado com a lista para priorizar. */
@Component
class Torre extends SistemaBase {
    @Override public String codigo() { return "TORRE"; }
    @Override public String rotulo() { return "Torre"; }
    @Override public String tipoTexto() { return "Texto do chamado"; }
    @Override String mensagem(long aceitas, int enviadas) {
        return aceitas == 0 ? "Chamado recusado: nenhuma das " + ordens(enviadas) + " pode entrar na fila."
                : "Chamado aberto na fila da Torre com " + ordens(aceitas) + " de " + enviadas + ".";
    }
}
