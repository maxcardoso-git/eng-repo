package br.com.eng.recupera.seguranca;

import br.com.eng.recupera.config.RecuperaProperties;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Component;

/**
 * Cria o primeiro usuario na primeira subida, a partir de RECUPERA_USUARIO_INICIAL e RECUPERA_SENHA_INICIAL
 * (docs/12, T0). Com usuario ja cadastrado, nao faz nada. A senha nunca vai para o log.
 */
@Component
public class UsuarioInicial implements ApplicationRunner {
    private static final Logger log = LoggerFactory.getLogger(UsuarioInicial.class);
    static final int SENHA_MINIMA = 12;
    private final UsuarioRepository usuarios;
    private final PasswordEncoder encoder;
    private final RecuperaProperties props;

    public UsuarioInicial(UsuarioRepository usuarios, PasswordEncoder encoder, RecuperaProperties props) {
        this.usuarios = usuarios; this.encoder = encoder; this.props = props;
    }

    @Override
    public void run(ApplicationArguments args) {
        if (usuarios.contar() > 0) return;
        var u = props.usuarioInicial();
        String login = u.login() == null ? "" : u.login().strip();
        String senha = u.senha() == null ? "" : u.senha();
        if (login.isEmpty() || senha.isEmpty()) {
            log.warn("Nenhum usuário cadastrado. Defina RECUPERA_USUARIO_INICIAL e RECUPERA_SENHA_INICIAL e reinicie a aplicação.");
            return;
        }
        if (senha.length() < SENHA_MINIMA) {
            log.error("RECUPERA_SENHA_INICIAL precisa ter pelo menos {} caracteres. Usuário inicial não criado.", SENHA_MINIMA);
            return;
        }
        String nome = u.nome() == null || u.nome().isBlank() ? login : u.nome().strip();
        usuarios.criar(login, nome, encoder.encode(senha));
        log.info("Usuário inicial criado: {}", login);
    }
}
