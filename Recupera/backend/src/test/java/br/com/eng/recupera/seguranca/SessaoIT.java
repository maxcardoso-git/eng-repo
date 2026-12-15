package br.com.eng.recupera.seguranca;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.testcontainers.service.connection.ServiceConnection;
import org.springframework.http.MediaType;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.mock.web.MockHttpSession;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.test.web.servlet.MockMvc;
import org.testcontainers.containers.PostgreSQLContainer;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.csrf;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

/** Login obrigatorio (docs/12, T0 e secao 12): sem sessao, 401; entra, usa, sai; bloqueio depois de 5 falhas seguidas. */
@SpringBootTest(properties = {"spring.ai.ollama.base-url=http://localhost:1",
        "recupera.usuario-inicial.login=operacao", "recupera.usuario-inicial.senha=senha-de-teste-123"})
@AutoConfigureMockMvc
@Testcontainers
class SessaoIT {
    @Container @ServiceConnection
    static PostgreSQLContainer<?> pg = new PostgreSQLContainer<>("postgres:16-alpine");

    @Autowired MockMvc mvc;
    @Autowired UsuarioRepository usuarios;
    @Autowired PasswordEncoder encoder;
    @Autowired JdbcTemplate jdbc;

    @Test
    void semSessaoAApiResponde401EASaudeFicaAberta() throws Exception {
        mvc.perform(get("/api/base")).andExpect(status().isUnauthorized());
        mvc.perform(get("/api/f1/indicadores/01")).andExpect(status().isUnauthorized());
        mvc.perform(get("/api/saude")).andExpect(status().isOk());
        mvc.perform(get("/api/sessao")).andExpect(status().isUnauthorized());
    }

    @Test
    void usuarioInicialEntraUsaESai() throws Exception {
        var res = mvc.perform(post("/api/sessao").with(csrf()).contentType(MediaType.APPLICATION_JSON)
                        .content("{\"login\":\"operacao\",\"senha\":\"senha-de-teste-123\"}"))
                .andExpect(status().isOk()).andExpect(jsonPath("$.login").value("operacao")).andReturn();
        var sessao = (MockHttpSession) res.getRequest().getSession(false);
        mvc.perform(get("/api/base").session(sessao)).andExpect(status().isOk()).andExpect(jsonPath("$.vazia").value(true));
        mvc.perform(get("/api/sessao").session(sessao)).andExpect(status().isOk());
        mvc.perform(post("/api/sessao").contentType(MediaType.APPLICATION_JSON).content("{}")).andExpect(status().isForbidden());
        mvc.perform(delete("/api/sessao").session(sessao).with(csrf())).andExpect(status().isNoContent());
        mvc.perform(get("/api/base").session(sessao)).andExpect(status().isUnauthorized());
        assertEquals(1, jdbc.queryForObject("select count(*) from acesso_log where evento = 'ENTROU'", Integer.class));
    }

    @Test
    void bloqueiaDepoisDeCincoFalhasSeguidas() throws Exception {
        usuarios.criar("bloqueio", "Teste de bloqueio", encoder.encode("outra-senha-123456"));
        for (int i = 0; i < 4; i++) {
            mvc.perform(post("/api/sessao").with(csrf()).contentType(MediaType.APPLICATION_JSON)
                    .content("{\"login\":\"bloqueio\",\"senha\":\"errada\"}")).andExpect(status().isUnauthorized());
        }
        mvc.perform(post("/api/sessao").with(csrf()).contentType(MediaType.APPLICATION_JSON)
                .content("{\"login\":\"bloqueio\",\"senha\":\"errada\"}")).andExpect(status().isLocked());
        // bloqueado: nem a senha certa entra
        mvc.perform(post("/api/sessao").with(csrf()).contentType(MediaType.APPLICATION_JSON)
                .content("{\"login\":\"bloqueio\",\"senha\":\"outra-senha-123456\"}")).andExpect(status().isLocked());
    }
}
