package br.com.eng.recupera.agregacao;

import br.com.eng.recupera.importacao.Layout;
import br.com.eng.recupera.importacao.RelatorioCarga;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

import java.time.LocalDate;

/**
 * Tudo o que a aplicacao calcula a partir da base, refeito ao fim de cada carga e depois de editar um de-para:
 * sucesso e motivo das tentativas, status da Aura, motivo da ocorrencia da cerca, colunas derivadas da ordem e fase.
 * Catalogo de texto da Vivo vira valor por tabela de-para, nunca por if no codigo.
 */
@Service
public class RecalculoService {
    private final JdbcTemplate jdbc;
    private final AgregacaoService agregacao;
    private final AnaliseService analise;

    public RecalculoService(JdbcTemplate jdbc, AgregacaoService agregacao, AnaliseService analise) {
        this.jdbc = jdbc; this.agregacao = agregacao; this.analise = analise;
    }

    public void recalcular(LocalDate dataCorte) {
        aplicarDePara();
        derivadosDaOrdem();
        if (dataCorte != null) agregacao.recalcularFases(dataCorte);
        analise.recalcular(dataCorte);
    }

    void aplicarDePara() {
        // tentativa: resultado da visita (ja normalizado na carga) -> sucesso e motivo
        jdbc.update("""
            update tentativa t set sucesso = d.sucesso, motivo = d.motivo_normalizado
            from de_para_resultado_visita d
            where d.texto_origem = t.resultado and (t.sucesso is distinct from d.sucesso or t.motivo is distinct from d.motivo_normalizado)""");
        jdbc.update("""
            update tentativa t set sucesso = false, motivo = null
            where (t.sucesso or t.motivo is not null)
              and (t.resultado is null or not exists (select 1 from de_para_resultado_visita d where d.texto_origem = t.resultado))""");
        // ordem: o motivo do insucesso e o status da ultima visita quando ele nao conta como coleta
        jdbc.update("""
            update ordem o set motivo_insucesso = case when coalesce(d.sucesso, false) then null else o.status_ultima_visita end
            from ordem o2 left join de_para_resultado_visita d on d.texto_origem = o2.status_ultima_visita
            where o2.id = o.id and o.motivo_insucesso is distinct from
                  (case when coalesce(d.sucesso, false) then null else o.status_ultima_visita end)""");
        // Aura e cerca
        jdbc.update("""
            update contato_aura c set status_normalizado = d.status_normalizado
            from de_para_status_aura d where d.texto_origem = c.status_chave and c.status_normalizado is distinct from d.status_normalizado""");
        jdbc.update("""
            update contato_aura c set status_normalizado = null where c.status_normalizado is not null
              and not exists (select 1 from de_para_status_aura d where d.texto_origem = c.status_chave)""");
        jdbc.update("""
            update ocorrencia_toolbox t set motivo_normalizado = d.motivo_normalizado
            from de_para_ocorrencia d where d.texto_origem = t.ocorrencia_chave and t.motivo_normalizado is distinct from d.motivo_normalizado""");
        jdbc.update("""
            update ocorrencia_toolbox t set motivo_normalizado = null where t.motivo_normalizado is not null
              and not exists (select 1 from de_para_ocorrencia d where d.texto_origem = t.ocorrencia_chave)""");
    }

    void derivadosDaOrdem() {
        jdbc.update("""
            with a as (
              select ordem_id, count(*) n, coalesce(bool_or(status_normalizado = 'JA_DEVOLVIDO'), false) dev
              from contato_aura group by ordem_id),
            c as (
              select ordem_id, min(em) primeiro from (
                select ordem_id, disparo_em em from contato_aura
                union all
                select ordem_id, data_evento from evento
                where categoria = 'JORNADA' and duplicado_de is null and ordem_id is not null and data_evento is not null) u
              group by ordem_id),
            t as (
              select distinct on (ordem_id) ordem_id, posicao from ocorrencia_toolbox order by ordem_id, ocorrido_em desc, id desc),
            novo as (
              select o.id, coalesce(a.n, 0) n, coalesce(a.dev, false) dev, c.primeiro, t.posicao
              from ordem o left join a on a.ordem_id = o.id left join c on c.ordem_id = o.id left join t on t.ordem_id = o.id)
            update ordem o set contatos_aura = novo.n, devolvido_segundo_aura = novo.dev,
                   primeiro_contato_em = novo.primeiro, ultima_posicao_toolbox = novo.posicao
            from novo
            where novo.id = o.id and (o.contatos_aura <> novo.n or o.devolvido_segundo_aura <> novo.dev
                   or o.primeiro_contato_em is distinct from novo.primeiro or o.ultima_posicao_toolbox is distinct from novo.posicao)""");
    }

    /** Textos da carga que nao estao no de-para: entram sem motivo e aparecem no relatorio para a Vivo classificar. */
    public void foraDeCatalogo(long cargaId, Layout layout, RelatorioCarga relatorio) {
        String sql = switch (layout) {
            case ORDEM -> """
                select t.resultado, count(*) from tentativa t join ordem o on o.id = t.ordem_id
                where o.carga_id = ? and t.resultado is not null
                  and not exists (select 1 from de_para_resultado_visita d where d.texto_origem = t.resultado)
                group by 1 order by 2 desc""";
            case AURA -> """
                select c.status_chave, count(*) from contato_aura c where c.carga_id = ? and c.status_chave is not null
                  and not exists (select 1 from de_para_status_aura d where d.texto_origem = c.status_chave)
                group by 1 order by 2 desc""";
            case CERCA -> """
                select t.ocorrencia_chave, count(*) from ocorrencia_toolbox t where t.carga_id = ? and t.ocorrencia_chave is not null
                  and not exists (select 1 from de_para_ocorrencia d where d.texto_origem = t.ocorrencia_chave)
                group by 1 order by 2 desc""";
            case EVENTOS -> null;
        };
        if (sql == null) return;
        String campo = switch (layout) {
            case ORDEM -> "STATUS_COLETA_VIS1 a VIS_M3 (resultado da visita)";
            case AURA -> "status";
            case CERCA -> "Última Ocorrência";
            default -> "";
        };
        jdbc.query(sql, rs -> { relatorio.foraDeCatalogo(campo, rs.getString(1), rs.getInt(2)); }, cargaId);
    }
}
