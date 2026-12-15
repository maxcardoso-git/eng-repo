package br.com.eng.recupera.seguranca;

import br.com.eng.recupera.config.RecuperaProperties;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.authentication.AnonymousAuthenticationToken;
import org.springframework.security.authentication.AuthenticationManager;
import org.springframework.security.authentication.LockedException;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.AuthenticationException;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.security.web.context.SecurityContextRepository;
import org.springframework.security.web.csrf.CookieCsrfTokenRepository;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

/**
 * Entrar, consultar e encerrar a sessao (docs/12, T0).
 * POST   /api/sessao {login, senha}   entra; 401 credencial errada; 423 bloqueado
 * GET    /api/sessao                  quem esta na sessao; 401 sem sessao
 * DELETE /api/sessao                  sai
 */
@RestController
@RequestMapping("/api/sessao")
public class SessaoController {
    private final AuthenticationManager autenticacao;
    private final UsuarioRepository usuarios;
    private final SecurityContextRepository contexto;
    private final CookieCsrfTokenRepository csrf;
    private final RecuperaProperties props;

    public SessaoController(AuthenticationManager autenticacao, UsuarioRepository usuarios, SecurityContextRepository contexto,
                            CookieCsrfTokenRepository csrf, RecuperaProperties props) {
        this.autenticacao = autenticacao; this.usuarios = usuarios; this.contexto = contexto; this.csrf = csrf; this.props = props;
    }

    public record Credenciais(String login, String senha) {}

    @PostMapping
    public ResponseEntity<Map<String, Object>> entrar(@RequestBody Credenciais c, HttpServletRequest req, HttpServletResponse res) {
        String login = c.login() == null ? "" : c.login().strip();
        if (login.isEmpty() || c.senha() == null || c.senha().isEmpty())
            return erro(HttpStatus.BAD_REQUEST, "Informe usuário e senha.");
        String ip = req.getRemoteAddr();
        var u = usuarios.buscar(login);
        if (u != null && u.bloqueado()) {
            usuarios.registrarAcesso(login, "BLOQUEADO", ip);
            return bloqueado();
        }
        Authentication auth;
        try {
            auth = autenticacao.authenticate(UsernamePasswordAuthenticationToken.unauthenticated(login, c.senha()));
        } catch (LockedException e) {
            usuarios.registrarAcesso(login, "BLOQUEADO", ip);
            return bloqueado();
        } catch (AuthenticationException e) {
            if (u != null && usuarios.registrarFalha(u.id(), props.seguranca().falhas(), props.seguranca().minutos())) {
                usuarios.registrarAcesso(login, "BLOQUEADO", ip);
                return bloqueado();
            }
            usuarios.registrarAcesso(login, "FALHOU", ip);
            return erro(HttpStatus.UNAUTHORIZED, "Usuário ou senha incorretos.");
        }

        usuarios.registrarEntrada(u.id());
        if (req.getSession(false) != null) req.changeSessionId(); else req.getSession(true);
        var ctx = SecurityContextHolder.createEmptyContext();
        ctx.setAuthentication(auth);
        SecurityContextHolder.setContext(ctx);
        contexto.saveContext(ctx, req, res);
        renovarCsrf(req, res);
        usuarios.registrarAcesso(login, "ENTROU", ip);
        return ResponseEntity.ok(Map.of("login", u.login(), "nome", u.nome()));
    }

    @GetMapping
    public ResponseEntity<Map<String, Object>> atual(Authentication auth) {
        if (auth == null || auth instanceof AnonymousAuthenticationToken || !auth.isAuthenticated())
            return erro(HttpStatus.UNAUTHORIZED, "Sem sessão.");
        var u = usuarios.buscar(auth.getName());
        if (u == null || !u.ativo()) return erro(HttpStatus.UNAUTHORIZED, "Sem sessão.");
        return ResponseEntity.ok(Map.of("login", u.login(), "nome", u.nome()));
    }

    @DeleteMapping
    public ResponseEntity<Void> sair(Authentication auth, HttpServletRequest req, HttpServletResponse res) {
        var sessao = req.getSession(false);
        if (sessao != null) sessao.invalidate();
        SecurityContextHolder.clearContext();
        renovarCsrf(req, res);
        if (auth != null && !(auth instanceof AnonymousAuthenticationToken)) usuarios.registrarAcesso(auth.getName(), "SAIU", req.getRemoteAddr());
        return ResponseEntity.noContent().build();
    }

    private void renovarCsrf(HttpServletRequest req, HttpServletResponse res) {
        csrf.saveToken(null, req, res);
        csrf.saveToken(csrf.generateToken(req), req, res);
    }

    private ResponseEntity<Map<String, Object>> bloqueado() {
        return erro(HttpStatus.LOCKED, "Acesso bloqueado por " + props.seguranca().minutos() + " minutos depois de "
                + props.seguranca().falhas() + " tentativas seguidas.");
    }

    private static ResponseEntity<Map<String, Object>> erro(HttpStatus status, String mensagem) {
        return ResponseEntity.status(status).body(Map.of("mensagem", mensagem));
    }
}
