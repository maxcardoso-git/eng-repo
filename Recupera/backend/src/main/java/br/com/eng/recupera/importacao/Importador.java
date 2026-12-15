package br.com.eng.recupera.importacao;

import java.util.Map;

/**
 * Um importador por arquivo da Vivo (base por ordem, eventos, Aura, cerca). Recebe a carga ja aberta e grava raw e
 * modelo. Nao fecha a carga, nao recalcula e nao atualiza agregacoes: quem orquestra e o CargaService, numa transacao.
 */
public interface Importador {
    Layout layout();

    Resultado importar(long cargaId, Planilha planilha, RelatorioCarga relatorio, Progresso progresso);

    /**
     * @param preenchidos por coluna do arquivo, linhas com valor (nem vazio, nem NULL, nem N/A). Alimenta a tela Cobertura.
     */
    record Resultado(int linhas, int duplicados, int datasCorrigidas, int semOrdem, Map<String, Integer> preenchidos) {}
}
