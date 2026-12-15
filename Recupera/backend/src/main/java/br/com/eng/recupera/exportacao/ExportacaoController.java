package br.com.eng.recupera.exportacao;

import br.com.eng.recupera.base.BaseService;

import br.com.eng.recupera.filtro.FiltroParams;
import br.com.eng.recupera.filtro.FiltroSql;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.util.MultiValueMap;
import org.springframework.web.bind.annotation.*;

import java.nio.charset.StandardCharsets;
import java.time.LocalDate;
import java.util.List;
import java.util.Map;

/**
 * Listas de abertura e exportacao em CSV, sempre com os filtros da URL. Nunca inclui colunas de ordem_contato (DP).
 * GET /api/f1/listas/agendaveis-sem-agendamento?formato=json|csv&safra=2025&cluster=...
 */
@RestController
@RequestMapping("/api/f1/listas")
public class ExportacaoController {
    private final NamedParameterJdbcTemplate jdbc;
    private final BaseService base;

    public ExportacaoController(NamedParameterJdbcTemplate jdbc, BaseService base) { this.jdbc = jdbc; this.base = base; }

    private static final String SQL_AGENDAVEIS = """
        select o.ordem_id_bi ordem, o.data_desconexao, o.cluster, o.uf,
               (extract(year from age(cast(:corte as date), o.data_desconexao)) * 12 + extract(month from age(cast(:corte as date), o.data_desconexao)))::int idade_meses,
               o.qtde_contato_cliente contatos, o.qtde_tot_visita visitas, o.dt_ult_ocorrencia ultimo_evento,
               p.nome_normalizado parceiro_ult_agendamento, o.situacao_cliente, o.tipo_material
        from ordem o
        left join parceiro p on p.id = o.parceiro_ult_agendamento_id
        left join parceiro pi on pi.id = o.parceiro_inicial_id
        where o.ordem_agendavel and not coalesce(o.flag_agendado_demanda, false) and o.data_agendada_demanda is null and not o.coletado and %s
        order by o.data_desconexao
        limit :limite offset :pagina
        """;

    @GetMapping("/agendaveis-sem-agendamento")
    public ResponseEntity<?> agendaveis(@RequestParam MultiValueMap<String, String> q,
                                        @RequestParam(defaultValue = "json") String formato,
                                        @RequestParam(defaultValue = "25") int limite,
                                        @RequestParam(defaultValue = "0") int pagina) {
        FiltroParams filtros = FiltroParams.de(q);
        // a lista le a tabela ordem diretamente; alias "o" tem as chaves, parceiro via "pi"
        var f = FiltroSql.sobre(filtros, "o");
        String where = f.where().replace("o.parceiro in", "pi.nome_normalizado in");
        LocalDate corte = base.dataCorte() == null ? LocalDate.now() : base.dataCorte();
        var params = f.params().addValue("corte", corte).addValue("limite", "csv".equals(formato) ? 100_000 : limite).addValue("pagina", pagina * limite);
        List<Map<String, Object>> linhas = jdbc.queryForList(String.format(SQL_AGENDAVEIS, where), params);

        if ("csv".equals(formato)) {
            String csv = Csv.de(linhas);
            String prefixo = BaseService.FICTICIA.equals(base.tipoBase()) ? "recupera_base_ficticia_" : "recupera_";
            String nome = prefixo + "f1_agendaveis_sem_agendamento_" + corte + ".csv";
            return ResponseEntity.ok().header(HttpHeaders.CONTENT_DISPOSITION, "attachment; filename=\"" + nome + "\"")
                    .contentType(new MediaType("text", "csv", StandardCharsets.UTF_8)).body(csv);
        }
        return ResponseEntity.ok(Map.of("linhas", linhas, "filtros", filtros.comoMapa(), "pagina", pagina, "limite", limite));
    }
}
