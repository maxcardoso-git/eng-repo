package br.com.eng.recupera.config;

import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties(prefix = "recupera")
public record RecuperaProperties(Carga carga, Parametros parametros, Seguranca seguranca, UsuarioInicial usuarioInicial) {
    public record Carga(int lote) {}
    public record Parametros(int reguaXMeses, int reguaNVisitas, int reguaNParceiros) {}

    /** Bloqueio depois de tentativas seguidas (docs/12, secao 12, Fase A). cookieSeguro = true atras de HTTPS. */
    public record Seguranca(Integer maxFalhas, Integer bloqueioMinutos, Boolean cookieSeguro) {
        public int falhas() { return maxFalhas == null ? 5 : maxFalhas; }
        public int minutos() { return bloqueioMinutos == null ? 15 : bloqueioMinutos; }
        public boolean seguro() { return Boolean.TRUE.equals(cookieSeguro); }
    }

    /** Primeiro acesso, por variavel de ambiente. Nunca senha no repositorio. */
    public record UsuarioInicial(String login, String senha, String nome) {}

    public Seguranca seguranca() { return seguranca == null ? new Seguranca(null, null, null) : seguranca; }
    public UsuarioInicial usuarioInicial() { return usuarioInicial == null ? new UsuarioInicial(null, null, null) : usuarioInicial; }
}
