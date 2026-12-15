package br.com.eng.recupera.base;

import org.springframework.http.HttpStatus;

import java.util.List;

/** A carga (ou a limpeza) nao comeca. A mensagem vai para a tela como esta: nunca com conteudo de linha. */
public class RecusaCarga extends RuntimeException {
    private final HttpStatus status;
    private final List<String> faltando;
    private final List<String> sobrando;

    public RecusaCarga(HttpStatus status, String mensagem) { this(status, mensagem, List.of(), List.of()); }

    public RecusaCarga(HttpStatus status, String mensagem, List<String> faltando, List<String> sobrando) {
        super(mensagem);
        this.status = status; this.faltando = faltando; this.sobrando = sobrando;
    }

    public HttpStatus status() { return status; }
    public List<String> faltando() { return faltando; }
    public List<String> sobrando() { return sobrando; }
}
