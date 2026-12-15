package br.com.eng.recupera.config;

import br.com.eng.recupera.base.RecusaCarga;
import br.com.eng.recupera.importacao.Planilha;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.core.AuthenticationException;
import org.springframework.web.bind.MissingServletRequestParameterException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.multipart.MaxUploadSizeExceededException;
import org.springframework.web.multipart.support.MissingServletRequestPartException;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.web.servlet.resource.NoResourceFoundException;

import java.sql.SQLException;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Erros da API como {mensagem}. Mensagem de banco nunca vai para a tela nem para o log: pode trazer o valor de uma
 * coluna com dado pessoal (CLAUDE.md, regra 1). Vai so a classe e o SQLState.
 */
@RestControllerAdvice
public class ErroHandler {
    private static final Logger log = LoggerFactory.getLogger(ErroHandler.class);

    @ExceptionHandler(RecusaCarga.class)
    ResponseEntity<Map<String, Object>> recusa(RecusaCarga e) {
        Map<String, Object> m = corpo(e.getMessage());
        if (!e.faltando().isEmpty()) m.put("faltando", e.faltando());
        if (!e.sobrando().isEmpty()) m.put("sobrando", e.sobrando());
        return ResponseEntity.status(e.status()).body(m);
    }

    @ExceptionHandler(Planilha.FormatoNaoSuportado.class)
    ResponseEntity<Map<String, Object>> formato(Planilha.FormatoNaoSuportado e) {
        return ResponseEntity.status(HttpStatus.UNSUPPORTED_MEDIA_TYPE).body(corpo(e.getMessage()));
    }

    @ExceptionHandler(IllegalArgumentException.class)
    ResponseEntity<Map<String, Object>> argumento(IllegalArgumentException e) {
        return ResponseEntity.badRequest().body(corpo(e.getMessage() == null ? "Pedido inválido." : e.getMessage()));
    }

    @ExceptionHandler({MissingServletRequestParameterException.class, MissingServletRequestPartException.class})
    ResponseEntity<Map<String, Object>> faltaParametro(Exception e) {
        return ResponseEntity.badRequest().body(corpo("Pedido incompleto: " + e.getMessage()));
    }

    @ExceptionHandler(MaxUploadSizeExceededException.class)
    ResponseEntity<Map<String, Object>> grande(MaxUploadSizeExceededException e) {
        return ResponseEntity.status(HttpStatus.PAYLOAD_TOO_LARGE).body(corpo("Arquivo maior que o limite aceito."));
    }

    @ExceptionHandler(ResponseStatusException.class)
    ResponseEntity<Map<String, Object>> status(ResponseStatusException e) {
        return ResponseEntity.status(e.getStatusCode()).body(corpo(e.getReason() == null ? "Pedido recusado." : e.getReason()));
    }

    @ExceptionHandler(NoResourceFoundException.class)
    ResponseEntity<Map<String, Object>> naoEncontrado(NoResourceFoundException e) {
        return ResponseEntity.status(HttpStatus.NOT_FOUND).body(corpo("Rota não encontrada."));
    }

    @ExceptionHandler({AuthenticationException.class, AccessDeniedException.class})
    void seguranca(Exception e) throws Exception { throw e; }   // o filtro do Spring Security responde 401 ou 403

    @ExceptionHandler(Exception.class)
    ResponseEntity<Map<String, Object>> geral(Exception e) {
        Throwable causa = e;
        String sqlState = null;
        while (causa != null) {
            if (causa instanceof SQLException s) { sqlState = s.getSQLState(); break; }
            causa = causa.getCause();
        }
        log.error("erro na API: {}{}", e.getClass().getName(), sqlState == null ? "" : " SQLState " + sqlState);
        return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR)
                .body(corpo("Erro interno. O registro técnico está no log da aplicação."));
    }

    private static Map<String, Object> corpo(String mensagem) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("mensagem", mensagem);
        return m;
    }
}
