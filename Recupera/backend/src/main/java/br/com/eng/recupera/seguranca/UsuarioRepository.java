package br.com.eng.recupera.seguranca;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.userdetails.User;
import org.springframework.security.core.userdetails.UserDetails;
import org.springframework.security.core.userdetails.UserDetailsService;
import org.springframework.security.core.userdetails.UsernameNotFoundException;
import org.springframework.stereotype.Repository;

import java.sql.Timestamp;
import java.time.Instant;
import java.util.List;

/** Usuarios da aplicacao (tabela usuario) e registro de acesso (acesso_log). Sem perfis: quem entra ve tudo. */
@Repository
public class UsuarioRepository implements UserDetailsService {
    private final JdbcTemplate jdbc;

    public UsuarioRepository(JdbcTemplate jdbc) { this.jdbc = jdbc; }

    public record Usuario(long id, String login, String nome, String senhaHash, boolean ativo, Instant bloqueadoAte) {
        public boolean bloqueado() { return bloqueadoAte != null && bloqueadoAte.isAfter(Instant.now()); }
    }

    public Usuario buscar(String login) {
        List<Usuario> l = jdbc.query("select id, login, nome, senha_hash, ativo, bloqueado_ate from usuario where login = ?",
                (rs, i) -> {
                    Timestamp b = rs.getTimestamp(6);
                    return new Usuario(rs.getLong(1), rs.getString(2), rs.getString(3), rs.getString(4), rs.getBoolean(5),
                            b == null ? null : b.toInstant());
                }, login);
        return l.isEmpty() ? null : l.get(0);
    }

    @Override
    public UserDetails loadUserByUsername(String login) {
        Usuario u = buscar(login);
        if (u == null) throw new UsernameNotFoundException("usuario inexistente");
        return User.withUsername(u.login()).password(u.senhaHash()).disabled(!u.ativo()).accountLocked(u.bloqueado())
                .authorities("USUARIO").build();
    }

    public long contar() {
        Long n = jdbc.queryForObject("select count(*) from usuario", Long.class);
        return n == null ? 0 : n;
    }

    public void criar(String login, String nome, String senhaHash) {
        jdbc.update("insert into usuario (login, nome, senha_hash) values (?, ?, ?)", login, nome, senhaHash);
    }

    /** Conta a falha; na N-esima seguida, bloqueia por M minutos. Devolve true se o usuario ficou bloqueado agora. */
    public boolean registrarFalha(long id, int maxFalhas, int minutos) {
        Boolean bloqueou = jdbc.queryForObject("""
            update usuario set
              falhas_seguidas = case when falhas_seguidas + 1 >= ? then 0 else falhas_seguidas + 1 end,
              bloqueado_ate  = case when falhas_seguidas + 1 >= ? then now() + (? * interval '1 minute') else bloqueado_ate end
            where id = ? returning bloqueado_ate is not null and bloqueado_ate > now()""",
                Boolean.class, maxFalhas, maxFalhas, minutos, id);
        return Boolean.TRUE.equals(bloqueou);
    }

    public void registrarEntrada(long id) {
        jdbc.update("update usuario set falhas_seguidas = 0, bloqueado_ate = null, ultimo_acesso_em = now() where id = ?", id);
    }

    public void registrarAcesso(String login, String evento, String ip) {
        jdbc.update("insert into acesso_log (login, evento, origem_ip) values (?, ?, ?)",
                login == null ? null : login.substring(0, Math.min(login.length(), 120)), evento, ip);
    }
}
