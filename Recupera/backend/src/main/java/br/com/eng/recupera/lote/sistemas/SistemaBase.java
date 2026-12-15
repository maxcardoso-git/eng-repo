package br.com.eng.recupera.lote.sistemas;

import br.com.eng.recupera.lote.SistemaSimulado;

import java.util.ArrayList;

/**
 * Regras comuns aos cinco destinos simulados (docs/12, secao 6): a ordem e recusada quando saiu do recorte, quando ja foi
 * coletada ou quando ja esta em lote aberto para o mesmo ponto. O que muda por destino e a mensagem de recebimento.
 */
abstract class SistemaBase implements SistemaSimulado {
    static final String FORA_DO_RECORTE = "ordem fora do recorte";
    static final String JA_COLETADA = "ordem já coletada";
    static final String LOTE_ABERTO = "ordem já está em lote aberto para o mesmo ponto";

    /** Frase do sistema ao receber o lote, com quantas ordens aceitou. */
    abstract String mensagem(long aceitas, int enviadas);

    @Override
    public Resposta receber(Envio envio) {
        var r = new ArrayList<Resultado>(envio.ordens().size());
        for (var o : envio.ordens()) {
            String motivo = !o.noRecorte() ? FORA_DO_RECORTE : o.coletada() ? JA_COLETADA : o.emLoteAberto() ? LOTE_ABERTO : null;
            r.add(new Resultado(o.ordem(), motivo == null, motivo));
        }
        long aceitas = r.stream().filter(Resultado::aceita).count();
        return new Resposta(r, mensagem(aceitas, r.size()));
    }

    static String ordens(long n) { return n == 1 ? "1 ordem" : n + " ordens"; }
}
