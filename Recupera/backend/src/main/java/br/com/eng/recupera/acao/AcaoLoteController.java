package br.com.eng.recupera.acao;

import br.com.eng.recupera.base.BaseService;
import br.com.eng.recupera.exportacao.Csv;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.jdbc.support.GeneratedKeyHolder;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

import java.nio.charset.StandardCharsets;
import java.security.Principal;
import java.util.List;
import java.util.Map;

/**
 * Acoes em lote (CLAUDE.md, regra 2): gravam quem, quando, filtros e ordens, e devolvem o id para a exportacao.
 * Nunca escrevem em sistema da Vivo. A lista gerada e para a operacao executar.
 * POST /api/acoes {frente, acao, filtros, ordens: ["7220980041-NX", ...], observacao}. O usuario e o da sessao, nunca o do corpo.
 */
@RestController
@RequestMapping("/api/acoes")
public class AcaoLoteController {
    private final NamedParameterJdbcTemplate jdbc;
    private final BaseService base;

    public AcaoLoteController(NamedParameterJdbcTemplate jdbc, BaseService base) { this.jdbc = jdbc; this.base = base; }

    public record Pedido(int frente, String acao, String filtros, List<String> ordens, String observacao) {}

    private static final int MAX_ORDENS = 50_000;

    private static final List<String> ACOES = List.of("NOVA_JORNADA", "VISITA_AGENDADA", "LISTA_COMITE", "MOVER_REENTRADA");

    @PostMapping
    @Transactional
    public Map<String, Object> criar(@RequestBody Pedido p, Principal quem) {
        if (!ACOES.contains(p.acao())) throw new IllegalArgumentException("Ação desconhecida.");
        if (p.ordens() == null || p.ordens().isEmpty()) throw new IllegalArgumentException("Selecione ao menos uma ordem.");
        if (p.ordens().size() > MAX_ORDENS) throw new IllegalArgumentException("Lote acima de " + MAX_ORDENS + " ordens. Divida em lotes menores.");
        var kh = new GeneratedKeyHolder();
        jdbc.update("insert into acao_lote (frente, acao, filtros, qtd_ordens, usuario) values (:f, :a, :fi, :q, :u)",
                new MapSqlParameterSource().addValue("f", p.frente()).addValue("a", p.acao()).addValue("fi", p.filtros() == null ? "" : p.filtros())
                        .addValue("q", p.ordens().size()).addValue("u", quem.getName()), kh, new String[]{"id"});
        long id = kh.getKey().longValue();
        jdbc.update("insert into acao_lote_ordem (acao_lote_id, ordem, observacao) "
                        + "select :id, o.ordem_id_bi, :obs from ordem o where o.ordem_id_bi in (:ordens)",
                new MapSqlParameterSource().addValue("id", id).addValue("obs", p.observacao()).addValue("ordens", p.ordens()));
        return Map.of("id", id, "acao", p.acao(), "ordens", p.ordens().size(),
                "exportacao", "/api/acoes/" + id + "/csv");
    }

    @GetMapping("/{id}/csv")
    public ResponseEntity<String> csv(@PathVariable long id) {
        var linhas = jdbc.queryForList("""
            select o.ordem_id_bi ordem, a.acao, a.criada_em, a.usuario, o.cluster, o.uf, o.data_desconexao,
                   o.qtde_contato_cliente contatos, o.qtde_tot_visita visitas, ao.observacao
            from acao_lote a join acao_lote_ordem ao on ao.acao_lote_id = a.id join ordem o on o.ordem_id_bi = ao.ordem
            where a.id = :id order by o.data_desconexao""", Map.of("id", id));
        // Exportacao de base ficticia leva a palavra no nome do arquivo (docs/12, secao 2, regra 4).
        String prefixo = BaseService.FICTICIA.equals(base.tipoBase()) ? "recupera_base_ficticia_" : "recupera_";
        return ResponseEntity.ok().header(HttpHeaders.CONTENT_DISPOSITION, "attachment; filename=\"" + prefixo + "lote_" + id + ".csv\"")
                .contentType(new MediaType("text", "csv", StandardCharsets.UTF_8)).body(Csv.de(linhas));
    }
}
