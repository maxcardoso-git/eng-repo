package br.com.eng.recupera.lote;

import java.util.List;
import java.util.Map;

/**
 * Sistema de destino simulado (docs/12, secao 6). Cada destino e uma classe dentro da aplicacao: nao ha chamada de rede
 * para fora. Em producao de verdade, a mesma interface receberia o conector real.
 * A resposta e deterministica, calculada do que a aplicacao sabe da base no momento do envio. Nada de resultado aleatorio,
 * nada de simular que o cliente respondeu, que a visita aconteceu ou que o equipamento voltou.
 */
public interface SistemaSimulado {

    /** TORRE, AURA, MOTOR, SAP ou GESTAO_PARCEIROS, como em ponto.destino. */
    String codigo();

    String rotulo();

    /** Como a tela chama o texto que acompanha o lote para este destino. */
    String tipoTexto();

    Resposta receber(Envio envio);

    /** O que a aplicacao sabe de cada ordem enviada. Nunca dado pessoal: so o identificador e fatos da base. */
    record OrdemEnviada(String ordem, boolean noRecorte, boolean coletada, boolean emLoteAberto) {}

    record Envio(long lote, int ponto, String acao, List<OrdemEnviada> ordens, Map<String, Object> parametros, String texto) {}

    record Resultado(String ordem, boolean aceita, String motivo) {}

    record Resposta(List<Resultado> resultados, String mensagem) {
        public long aceitas() { return resultados.stream().filter(Resultado::aceita).count(); }
    }
}
