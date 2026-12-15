package br.com.eng.recupera.lote.sistemas;

import org.springframework.stereotype.Component;

/** SAP (simulado): registra evidencia. Nao ha baixa: a decisao e da Vivo, com a Contabilidade (docs/12, regra 8). */
@Component
class Sap extends SistemaBase {
    @Override public String codigo() { return "SAP"; }
    @Override public String rotulo() { return "SAP (registro de evidência, sem baixa)"; }
    @Override public String tipoTexto() { return "Relato de evidência"; }
    @Override String mensagem(long aceitas, int enviadas) {
        return aceitas == 0 ? "Registro recusado: nenhuma das " + ordens(enviadas) + " pode receber evidência."
                : "Evidência registrada para " + ordens(aceitas) + " de " + enviadas + ". Nenhuma baixa foi feita.";
    }
}
