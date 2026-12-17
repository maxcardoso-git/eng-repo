package br.com.eng.recupera.base;

import br.com.eng.recupera.agregacao.AgregacaoService;
import br.com.eng.recupera.agregacao.RecalculoService;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.context.event.EventListener;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;

/**
 * Ao subir uma versao nova sobre uma base ja carregada (migracao V13 em diante): se a carga em uso ainda nao tem
 * comportamento calculado, fotografia ou views atualizadas, refaz o calculo como tarefa, com andamento na tela.
 */
@Component
public class CompletarCarga {
    private static final Logger log = LoggerFactory.getLogger(CompletarCarga.class);
    private final JdbcTemplate jdbc;
    private final CargaTarefas tarefas;
    private final CargaBaseService cargasBase;
    private final RecalculoService recalculo;
    private final AgregacaoService agregacao;
    private final TransactionTemplate tx;

    public CompletarCarga(JdbcTemplate jdbc, CargaTarefas tarefas, CargaBaseService cargasBase, RecalculoService recalculo,
                          AgregacaoService agregacao, PlatformTransactionManager tm) {
        this.jdbc = jdbc; this.tarefas = tarefas; this.cargasBase = cargasBase; this.recalculo = recalculo; this.agregacao = agregacao;
        this.tx = new TransactionTemplate(tm);
    }

    @EventListener(ApplicationReadyEvent.class)
    public void aoSubir() {
        Long id = cargasBase.atualId();
        if (id == null || !Boolean.TRUE.equals(jdbc.queryForObject("select exists (select 1 from ordem)", Boolean.class))) return;
        boolean falta = Boolean.TRUE.equals(jdbc.queryForObject("""
            select exists (select 1 from ordem where comportamento is null)
                or not exists (select 1 from carga_ordem where carga_base_id = ?)
                or exists (select 1 from pg_matviews where schemaname = 'public' and not ispopulated)""", Boolean.class, id));
        if (!falta) return;
        log.info("carga {}: completando comportamento, views e fotografia", id);
        tarefas.iniciar("Atualização da base para a versão nova", "sistema", tarefa -> {
            tarefa.fase("RECALCULANDO");
            tx.executeWithoutResult(s -> {
                recalculo.recalcular(cargasBase.dadosAte(id));
                tarefa.fase("AGREGANDO");
                agregacao.refresh();
                tarefa.fase("FOTOGRAFANDO");
                cargasBase.fotografar(id);
            });
        });
    }
}
