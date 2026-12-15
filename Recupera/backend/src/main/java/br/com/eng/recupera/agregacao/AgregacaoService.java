package br.com.eng.recupera.agregacao;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

import java.time.LocalDate;
import java.util.List;

/**
 * Atualiza as views materializadas agg_* na ordem registrada em `agregacao`, e recalcula fase_derivada.
 * Toda view precisa de indice unico (refresh concurrently). Ao criar um indicador novo: criar a view na migracao,
 * inserir em `agregacao` com a ordem, e pronto: o refresh passa a incluir.
 */
@Service
public class AgregacaoService {
    private static final Logger log = LoggerFactory.getLogger(AgregacaoService.class);
    private final JdbcTemplate jdbc;

    public AgregacaoService(JdbcTemplate jdbc) { this.jdbc = jdbc; }

    public void refresh() {
        List<String> views = jdbc.queryForList("select nome from agregacao order by ordem", String.class);
        for (String v : views) {
            boolean populada = Boolean.TRUE.equals(jdbc.queryForObject(
                    "select ispopulated from pg_matviews where matviewname = ?", Boolean.class, v));
            jdbc.execute("refresh materialized view " + (populada ? "concurrently " : "") + v);
            log.info("agregacao {} atualizada", v);
        }
    }

    /** Fase pelo fluxo de baixa, derivada por data ate o status do SAP chegar (docs/04, regras transversais). */
    public void recalcularFases(LocalDate dataCorte) {
        jdbc.update("""
            update ordem set fase_derivada = case
              when coletado then 'COLETADA'
              when fase_sap is not null then fase_sap
              when age(?::date, data_desconexao) < interval '7 months'  then 'REGULAR'
              when age(?::date, data_desconexao) < interval '13 months' then 'BACKLOG'
              when age(?::date, data_desconexao) < interval '25 months' then 'BLOQUEIO'
              else 'BAIXA' end
            """, dataCorte, dataCorte, dataCorte);
    }
}
