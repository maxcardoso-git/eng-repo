package br.com.eng.recupera.agregacao;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

import java.time.LocalDate;

/**
 * Colunas de analise da ordem, perfis e potencial (docs/12, secao 5 e ponto 10). Refeitos a cada carga, contra a data de
 * corte da base, e depois de mudar parametro ou de-para. Tudo set-based; nada aqui le dado pessoal.
 *
 * Definicoes (docs/12, secao 5):
 * - Idade: meses entre DATA_DESCONEXAO e a data de corte. Encerrada para analise: coletada, ou idade acima da janela regular.
 * - Visita que coletou: a primeira tentativa com sucesso (de-para do resultado). A tentativa 4 da base e a ultima acima da
 *   terceira: vale QTDE_TOT_VISITA.
 * - Estado antes da visita k: as quatro dimensoes fixas mais o resultado da visita k - 1 (k = 1: sem visita). Acima da
 *   terceira, a base so traz a ultima visita: nas intermediarias vale o resultado da terceira.
 * - Perfil da ordem: o estado atual (aberta) ou o ultimo estado antes do desfecho (encerrada). Menos de AMOSTRA_MINIMA
 *   ordens: "Demais". A visita que coletou nunca entra no perfil.
 * - Potencial do perfil: das ordens encerradas que passaram pelo perfil, quantas foram coletadas.
 * - Comportamento (docs/15, secao 5.3): pela primeira visita e pela primeira resposta a Aura, com as regras da tabela
 *   comportamento. A primeira resposta a Aura e o status_cliente do ultimo registro do primeiro dia de disparo.
 * - Potencial observado da ordem aberta (docs/15, secao 5.9): entre as ordens do mesmo comportamento que chegaram a
 *   proxima tentativa, a parcela coletada nela. Proxima = segunda (n = 1), terceira (n = 2) ou quarta em diante (n >= 3,
 *   pela ultima visita depois da terceira). Sem visita: nao ha potencial. Abaixo de AMOSTRA_MINIMA: amostra pequena.
 */
@Service
public class AnaliseService {
    private final JdbcTemplate jdbc;

    public AnaliseService(JdbcTemplate jdbc) { this.jdbc = jdbc; }

    /** Resultado das visitas conhecidas, por ordem (so as sem sucesso). */
    private static final String MOTIVOS = """
        mot as (
          select ordem_id,
                 max(coalesce(motivo, 'OUTRO')) filter (where numero = 1 and not sucesso) m1,
                 max(coalesce(motivo, 'OUTRO')) filter (where numero = 2 and not sucesso) m2,
                 max(coalesce(motivo, 'OUTRO')) filter (where numero = 3 and not sucesso) m3,
                 max(coalesce(motivo, 'OUTRO')) filter (where numero = 4 and not sucesso) m4,
                 min(numero) filter (where sucesso) num_sucesso,
                 max(data) filter (where numero = 1) vis1
          from tentativa where fonte = 'BI' group by ordem_id)""";

    /** Resultado da visita k - 1 (o estado antes da visita k). Usa v = visitas feitas e m1..m4 de MOTIVOS. */
    private static String estado(String k, String v) {
        return "case when " + k + " = 1 then 'NENHUM'"
                + " when " + k + " - 1 = 1 then coalesce(m1, 'OUTRO')"
                + " when " + k + " - 1 = 2 then coalesce(m2, 'OUTRO')"
                + " when " + k + " - 1 = 3 then coalesce(m3, 'OUTRO')"
                + " when " + k + " - 1 >= " + v + " then coalesce(m4, m3, 'OUTRO')"
                + " else coalesce(m3, 'OUTRO') end";
    }

    public void recalcular(LocalDate corte) {
        if (corte == null) return;
        int janela = parametro("JANELA_REGULAR_MESES", 6);
        int minimo = parametro("AMOSTRA_MINIMA", 30);
        int encerramento = parametro("IDADE_ENCERRAMENTO_MESES", 25);
        clusters();
        colunasDaOrdem(corte, janela, encerramento);
        comportamentos();
        perfis(minimo);
        potencial(minimo);
        checklistEncerramento(parametro("IDADE_ENCERRAMENTO_MESES", 25), parametro("REGUA_N_VISITAS", 3),
                parametro("REGUA_N_PARCEIROS", 2));
    }

    int parametro(String chave, int padrao) {
        Number v = jdbc.queryForObject("select param_num(?)", Number.class, chave);
        return v == null ? padrao : v.intValue();
    }

    /** Cluster novo entra no de-para como capital ou interior pela regra do nome; o que ja esta la nao muda. */
    void clusters() {
        jdbc.update("""
            insert into de_para_cluster (cluster, regiao)
            select x.cluster,
                   case when exists (select 1 from capital_uf c where c.uf = x.uf
                                       and (x.cidade = c.capital or x.cidade like c.capital || ' %')) then 'CAPITAL' else 'INTERIOR' end
            from (select distinct on (cluster) cluster,
                         coalesce(upper(uf), substring(cluster from '^\\s*\\(([A-Za-z]{2})\\)')) uf,
                         normalizar_texto(trim(regexp_replace(cluster, '^\\s*\\([^)]*\\)\\s*', ''))) cidade
                  from ordem where cluster is not null order by cluster, uf nulls last) x
            on conflict (cluster) do nothing""");
    }

    /** Fase (faixa_idade): recuperacao interna ate a janela regular, backlog ate 12, bloqueio ate a baixa definitiva. */
    void colunasDaOrdem(LocalDate corte, int janela, int encerramento) {
        jdbc.update("with " + MOTIVOS + """
            ,
            par as (
              select ordem_id, count(distinct parceiro_id) n from (
                select ordem_id, parceiro_id from tentativa where parceiro_id is not null
                union select e.ordem_id, d.parceiro_id from evento e join evento_despacho d on d.evento_id = e.id
                      where e.ordem_id is not null and d.parceiro_id is not null and e.duplicado_de is null
                union select id, parceiro_inicial_id from ordem where parceiro_inicial_id is not null
                union select id, parceiro_final_id from ordem where parceiro_final_id is not null) u
              group by ordem_id),
            err as (
              select distinct e.ordem_id from evento e left join evento_despacho d on d.evento_id = e.id
              where e.ordem_id is not null and e.duplicado_de is null and (e.erro_sistema or d.resultado = 'ERR')
                and not exists (select 1 from evento e2 left join evento_despacho d2 on d2.evento_id = e2.id
                                where e2.ordem_id = e.ordem_id and e2.duplicado_de is null and e2.categoria = 'DESPACHO'
                                  and not e2.erro_sistema and coalesce(d2.resultado, 'OK') <> 'ERR'
                                  and e2.data_evento > e.data_evento)),
            base as (
              select o.id, pf.nome_normalizado parceiro_nome, coalesce(o.qtde_tot_visita, 0) v,
                     mot.m1, mot.m2, mot.m3, mot.m4, mot.num_sucesso, mot.vis1,
                     case when mot.num_sucesso is null then null when mot.num_sucesso >= 4 then greatest(o.qtde_tot_visita, 4)
                          else mot.num_sucesso end coletada_na,
                     greatest(0, (extract(year from age(cast(? as date), o.data_desconexao)) * 12
                                + extract(month from age(cast(? as date), o.data_desconexao)))::int) idade,
                     dc.regiao,
                     case when mot.vis1 is null then 'SEM_VISITA'
                          when o.primeiro_contato_em is not null and o.primeiro_contato_em::date < mot.vis1 then 'SIM' else 'NAO' end contato_antes,
                     case when coalesce(o.qtde_contato_cliente, 0) >= 3 then '3+' else coalesce(o.qtde_contato_cliente, 0)::text end faixa_contatos,
                     coalesce(par.n, 0) parceiros,
                     err.ordem_id is not null erro
              from ordem o
              left join parceiro pf on pf.id = o.parceiro_final_id
              left join mot on mot.ordem_id = o.id
              left join de_para_cluster dc on dc.cluster = o.cluster
              left join par on par.ordem_id = o.id
              left join err on err.ordem_id = o.id),
            novo as (
              select b.*, coalesce(b.coletada_na, b.v + 1) k_atual from base b)
            update ordem o set
              parceiro = coalesce(novo.parceiro_nome, 'SEM PARCEIRO'),
              idade_meses = novo.idade,
              faixa_idade = case when novo.idade <= ? then '0-6' when novo.idade <= greatest(12, ?) then '7-12'
                                 when novo.idade < ? then '13-24' else '25+' end,
              encerrada_analise = o.coletado or novo.idade > ?,
              coletada_na = novo.coletada_na,
              ultimo_insucesso = """ + estado("novo.k_atual", "novo.v") + """
            ,
              regiao = novo.regiao,
              contato_antes_visita = novo.contato_antes,
              faixa_contatos = novo.faixa_contatos,
              fechou_no_mes = o.coletado and o.data_coleta is not null
                              and date_trunc('month', o.data_coleta) = date_trunc('month', o.data_desconexao),
              parceiros_distintos = novo.parceiros,
              erro_despacho_pendente = novo.erro
            from novo where novo.id = o.id""", corte, corte, janela, janela, encerramento, janela);
    }

    void perfis(int minimo) {
        // perfil da ordem: o estado atual; perfis pequenos viram DEMAIS
        jdbc.update("""
            with d as (
              select id, perfil_codigo(situacao_cliente, situacao_agendamento, tipo_domicilio, regiao, ultimo_insucesso) cod from ordem),
            c as (select cod, count(*) n from d group by cod)
            update ordem o set perfil = case when c.n >= ? then d.cod else 'DEMAIS' end
            from d join c on c.cod = d.cod
            where d.id = o.id and o.perfil is distinct from (case when c.n >= ? then d.cod else 'DEMAIS' end)""", minimo, minimo);

        // estados por que passaram as ordens encerradas
        jdbc.update("delete from ordem_estado");
        jdbc.update("insert into ordem_estado (ordem_id, tentativa, perfil, teve_visita, coletou) with " + MOTIVOS + """
            ,
            e as (
              select o.id, o.situacao_cliente s, o.situacao_agendamento a, o.tipo_domicilio d, o.regiao r, o.coletada_na c,
                     coalesce(o.qtde_tot_visita, 0) v, mot.m1, mot.m2, mot.m3, mot.m4
              from ordem o left join mot on mot.ordem_id = o.id
              where o.encerrada_analise)
            select e.id, k, perfil_codigo(e.s, e.a, e.d, e.r, """ + estado("k", "e.v") + """
            ), k <= e.v, k = coalesce(e.c, -1)
            from e cross join lateral generate_series(1, coalesce(e.c, e.v + 1)) k""");
        jdbc.update("""
            update ordem_estado s set perfil = 'DEMAIS'
            where s.perfil <> 'DEMAIS' and not exists (select 1 from ordem o where o.perfil = s.perfil)""");
        jdbc.update("""
            update ordem_estado s set primeiro_no_perfil = true
            from (select ordem_id, perfil, min(tentativa) k from ordem_estado group by ordem_id, perfil) p
            where p.ordem_id = s.ordem_id and p.k = s.tentativa""");

        jdbc.update("delete from perfil_tentativa");
        jdbc.update("delete from perfil");
        jdbc.update("""
            with pa as (
              select s.perfil, count(*) n, count(*) filter (where o.coletado) col
              from ordem_estado s join ordem o on o.id = s.ordem_id where s.primeiro_no_perfil group by s.perfil)
            insert into perfil (codigo, nome, situacao_cliente, situacao_agendamento, tipo_domicilio, regiao, ultimo_insucesso,
                                ordens, abertas, encerradas, coletadas_encerradas, visitas_encerradas, contatos_encerradas,
                                passaram, passaram_coletadas, potencial)
            select o.perfil,
                   case when o.perfil = 'DEMAIS' then 'Demais perfis, cada um com menos de ' || ? || ' ordens'
                        else perfil_nome(min(o.situacao_cliente), min(o.situacao_agendamento), min(o.tipo_domicilio),
                                         min(o.regiao), min(o.ultimo_insucesso)) end,
                   case when o.perfil = 'DEMAIS' then null else min(o.situacao_cliente) end,
                   case when o.perfil = 'DEMAIS' then null else min(o.situacao_agendamento) end,
                   case when o.perfil = 'DEMAIS' then null else min(o.tipo_domicilio) end,
                   case when o.perfil = 'DEMAIS' then null else min(o.regiao) end,
                   case when o.perfil = 'DEMAIS' then null else min(o.ultimo_insucesso) end,
                   count(*), count(*) filter (where not o.coletado), count(*) filter (where o.encerrada_analise),
                   count(*) filter (where o.encerrada_analise and o.coletado),
                   coalesce(sum(o.qtde_tot_visita) filter (where o.encerrada_analise), 0),
                   coalesce(sum(o.qtde_contato_cliente) filter (where o.encerrada_analise), 0),
                   coalesce(min(pa.n), 0), coalesce(min(pa.col), 0),
                   round(100.0 * min(pa.col) / nullif(min(pa.n), 0), 1)
            from ordem o left join pa on pa.perfil = o.perfil
            where o.perfil is not null group by o.perfil""", minimo);
        jdbc.update("""
            insert into perfil_tentativa (perfil, tentativa, base, coletadas)
            select perfil, least(tentativa, 6), count(*) filter (where teve_visita), count(*) filter (where coletou)
            from ordem_estado group by perfil, least(tentativa, 6)""");
    }

    /** Comportamento de cada ordem: a primeira regra da tabela comportamento (por posicao) que casa com ela. */
    void comportamentos() {
        jdbc.update("""
            with a1 as (
              select distinct on (ordem_id) ordem_id, status_cliente
              from contato_aura order by ordem_id, disparo_em::date, disparo_em desc, id desc),
            t1 as (select ordem_id, motivo from tentativa where numero = 1 and fonte = 'BI'),
            x as (
              select o.id, a1.status_cliente aura1,
                     (select c.codigo from comportamento c
                      where (c.vis1 is null or c.vis1 = case when t1.ordem_id is null then 'SEM_VISITA' else coalesce(t1.motivo, 'OUTRO') end)
                        and (c.aura1 is null or c.aura1 = case when a1.status_cliente = 'AGENDADO' then 'AGENDADO' else 'NAO_AGENDADO' end)
                        and (c.canais is null or o.canal_retencao = any(c.canais))
                      order by c.posicao limit 1) cod
              from ordem o left join t1 on t1.ordem_id = o.id left join a1 on a1.ordem_id = o.id)
            update ordem o set comportamento = x.cod, aura1 = x.aura1
            from x where x.id = o.id and (o.comportamento is distinct from x.cod or o.aura1 is distinct from x.aura1)""");
    }

    /** Potencial observado por comportamento e proxima tentativa (docs/15, secao 5.9), gravado em cada ordem aberta. */
    void potencial(int minimo) {
        jdbc.update("""
            update ordem set potencial = null, potencial_tentativa = null, potencial_base = null, potencial_coletadas = null,
                             potencial_fonte = null
            where potencial is not null or potencial_fonte is not null or potencial_tentativa is not null""");
        jdbc.update("""
            with t as (
              select ordem_id, bool_or(sucesso) filter (where numero = 2) s2, bool_or(sucesso) filter (where numero = 3) s3,
                     bool_or(sucesso) filter (where numero = 4) s4
              from tentativa where fonte = 'BI' group by ordem_id),
            pot as (
              select o.comportamento c, k.k, count(*) chegaram,
                     count(*) filter (where (k.k = 2 and t.s2) or (k.k = 3 and t.s3) or (k.k = 4 and t.s4)) coletadas
              from ordem o join comportamento cp on cp.codigo = o.comportamento and cp.com_insucesso
              left join t on t.ordem_id = o.id
              cross join (values (2), (3), (4)) k(k)
              where coalesce(o.qtde_tot_visita, 0) >= k.k
              group by 1, 2),
            alvo as (
              select o.id, o.comportamento, least(greatest(coalesce(o.qtde_tot_visita, 0), 1) + 1, 4) k
              from ordem o join comportamento cp on cp.codigo = o.comportamento and cp.com_insucesso
              where not o.coletado)
            update ordem o set
              potencial_tentativa = alvo.k,
              potencial_base = coalesce(pot.chegaram, 0),
              potencial_coletadas = coalesce(pot.coletadas, 0),
              potencial = case when coalesce(pot.chegaram, 0) >= ? then round(100.0 * pot.coletadas / pot.chegaram, 1) end,
              potencial_fonte = case when coalesce(pot.chegaram, 0) >= ? then 'COMPORTAMENTO' else 'AMOSTRA_PEQUENA' end
            from alvo left join pot on pot.c = alvo.comportamento and pot.k = alvo.k
            where o.id = alvo.id""", minimo, minimo);
        jdbc.update("""
            update ordem o set potencial_fonte = 'SEM_VISITA'
            from comportamento cp
            where cp.codigo = o.comportamento and not cp.com_insucesso and not o.coletado""");
    }

    /** Ponto 15: checklist das ordens sem coleta na faixa de encerramento. Divergencia: Aura diz que ja devolveu. */
    void checklistEncerramento(int idade, int visitas, int parceiros) {
        jdbc.update("update ordem set p15_grupo = null, p15_itens = '{}' where p15_grupo is not null and (coletado or idade_meses < ?)", idade);
        jdbc.update("""
            with x as (
              select id, devolvido_segundo_aura dev, array_remove(array[
                       case when primeiro_contato_em is null and coalesce(qtde_contato_cliente, 0) = 0 then 'CONTATO' end,
                       case when coalesce(qtde_tot_visita, 0) < ? then 'VISITAS' end,
                       case when parceiros_distintos < ? then 'PARCEIROS' end,
                       case when erro_despacho_pendente then 'ERRO_DESPACHO' end], null) itens
              from ordem where not coletado and idade_meses >= ?)
            update ordem o set p15_itens = x.itens,
                   p15_grupo = case when x.dev then 'DIVERGENCIA' when cardinality(x.itens) = 0 then 'COMPLETO' else 'INCOMPLETO' end
            from x where x.id = o.id""", visitas, parceiros, idade);
    }
}
