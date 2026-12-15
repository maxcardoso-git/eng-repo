package br.com.eng.recupera.lote.sistemas;

import org.springframework.stereotype.Component;

/** Gestao de parceiros (simulada): recebe o relato com as ocorrencias para tratar com o parceiro. */
@Component
class GestaoParceiros extends SistemaBase {
    @Override public String codigo() { return "GESTAO_PARCEIROS"; }
    @Override public String rotulo() { return "Gestão de parceiros"; }
    @Override public String tipoTexto() { return "Relato ao parceiro"; }
    @Override String mensagem(long aceitas, int enviadas) {
        return aceitas == 0 ? "Relato recusado: nenhuma das " + ordens(enviadas) + " pode ser tratada."
                : "Relato registrado na gestão de parceiros com " + ordens(aceitas) + " de " + enviadas + ".";
    }
}
