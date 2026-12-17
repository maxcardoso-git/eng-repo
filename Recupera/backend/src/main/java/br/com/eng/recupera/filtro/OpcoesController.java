package br.com.eng.recupera.filtro;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Opcoes da barra de filtros do topo (docs/15, secao 3.2), tiradas da base inteira da carga em uso: regioes (CLUSTER
 * agrupado por REGIONAL), parceiro final, tipo (SITUACAO_CLIENTE) e o intervalo de meses da desconexao, que o atalho
 * "Tudo" mostra. Os atalhos de periodo contam a partir de "Dados ate".
 */
@RestController
public class OpcoesController {
    private final JdbcTemplate jdbc;

    public OpcoesController(JdbcTemplate jdbc) { this.jdbc = jdbc; }

    @GetMapping("/api/filtros")
    public Map<String, Object> opcoes() {
        Map<String, Object> m = new LinkedHashMap<>();
        Map<String, List<Map<String, Object>>> regioes = new LinkedHashMap<>();
        jdbc.query("""
            select coalesce(regional, 'Sem regional') regional, cluster, count(*) ordens from ordem
            where cluster is not null group by 1, 2 order by 1, 2""", rs -> {
            regioes.computeIfAbsent(rs.getString(1), k -> new ArrayList<>())
                    .add(Map.of("cluster", rs.getString(2), "ordens", rs.getLong(3)));
        });
        List<Map<String, Object>> r = new ArrayList<>();
        regioes.forEach((regional, clusters) -> r.add(Map.of("regional", regional, "clusters", clusters)));
        m.put("regioes", r);
        m.put("parceiros", jdbc.queryForList("""
            select parceiro nome, count(*) ordens from ordem where parceiro is not null group by 1 order by 1"""));
        m.put("tipos", jdbc.queryForList("""
            select situacao_cliente valor,
                   case situacao_cliente when 'ADIMPLENTE' then 'Voluntária' when 'INADIMPLENTE' then 'Involuntária'
                        else initcap(situacao_cliente) end rotulo,
                   count(*) ordens
            from ordem where situacao_cliente is not null group by 1 order by 1"""));
        m.put("meses", jdbc.queryForMap("""
            select to_char(min(safra_mes), 'YYYY-MM') de, to_char(max(safra_mes), 'YYYY-MM') ate from ordem"""));
        m.put("dadosAte", jdbc.query("select dados_ate from carga_base order by dados_ate desc, id desc limit 1",
                rs -> rs.next() ? rs.getDate(1).toLocalDate() : null));
        return m;
    }
}
