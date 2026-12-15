package br.com.eng.recupera.importacao;

/** Andamento de uma carga, para a barra de progresso da tela Dados. Nunca recebe conteudo de linha. */
public interface Progresso {
    void fase(String fase);

    void linhas(int lidas);

    Progresso NENHUM = new Progresso() {
        @Override public void fase(String fase) {}
        @Override public void linhas(int lidas) {}
    };
}
