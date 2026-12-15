package br.com.eng.recupera.indicador.f1;

import br.com.eng.recupera.base.BaseService;
import br.com.eng.recupera.filtro.FiltroParams;
import br.com.eng.recupera.importacao.CargaRepository;
import br.com.eng.recupera.indicador.IndicadorResposta;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;

import java.time.LocalDate;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * F1-06 | Ordens agendaveis sem agendamento (docs/04). ORDEM_AGENDAVEL igual a SIM, FLAG_AGENDADO_DEMANDA igual a NAO e
 * DATA_AGENDADA_DEMANDA vazia. Volume e idade (meses ate a data de corte). A lista de abertura (/f1/lista/agendaveis-sem-
 * agendamento) traz as que ainda estao sem coleta, a mesma regra.
 */
@Service
public class F1Ind06AgendaveisSemAgendamento extends F1Base {
    public static final String CODIGO = "F1-06", NOME = "Ordens agendáveis sem agendamento";
    static final List<String> CAMPOS = List.of("ORDEM_AGENDAVEL", "FLAG_AGENDADO_DEMANDA", "DATA_AGENDADA_DEMANDA", "DATA_DESCONEXAO",
            "COLETADO", "PARCEIRO_ULT_AGENDAMENTO");
    static final String FONTE = "ordem";
    static final String REGRA = "ORDEM_AGENDAVEL igual a SIM, FLAG_AGENDADO_DEMANDA diferente de SIM e DATA_AGENDADA_DEMANDA vazia."
            + " Idade: meses de DATA_DESCONEXAO até a data de corte. A lista traz as que seguem sem coleta.";

    /** A regra do indicador e da lista, sobre "o". */
    public static final String CONDICAO = "o.ordem_agendavel and not coalesce(o.flag_agendado_demanda, false) and o.data_agendada_demanda is null";

    private final BaseService base;

    public F1Ind06AgendaveisSemAgendamento(NamedParameterJdbcTemplate jdbc, CargaRepository cargas, BaseService base) {
        super(jdbc, cargas);
        this.base = base;
    }

    static final String FROM = "from ordem o left join parceiro pa on pa.id = o.parceiro_ult_agendamento_id"
            + " cross join lateral (select (extract(year from age(cast(:p_corte as date), o.data_desconexao)) * 12"
            + " + extract(month from age(cast(:p_corte as date), o.data_desconexao)))::int idade) i";

    public IndicadorResposta calcular(FiltroParams filtros) {
        var f = filtro(filtros);
        LocalDate corte = base.dataCorte() == null ? LocalDate.now() : base.dataCorte();
        f.params().addValue("p_corte", corte);
        String from = FROM + " where " + f.where();
        String sem = CONDICAO, aberta = CONDICAO + " and not o.coletado";
        var r = jdbc.queryForMap("select count(*) n, count(*) filter (where o.ordem_agendavel) agendaveis,"
                + " count(*) filter (where " + sem + ") sem, count(*) filter (where " + aberta + ") abertas,"
                + " percentile_disc(0.5) within group (order by i.idade) filter (where " + aberta + ") mediana,"
                + " count(*) filter (where " + aberta + " and i.idade <= 6) f1, count(*) filter (where " + aberta + " and i.idade between 7 and 12) f2,"
                + " count(*) filter (where " + aberta + " and i.idade between 13 and 24) f3, count(*) filter (where " + aberta + " and i.idade > 24) f4 "
                + from, f.params());
        long abertas = l(r, "abertas");
        var linhas = new ArrayList<Map<String, Object>>();
        String[][] faixas = {{"f1", "0-6", "0 a 6 meses"}, {"f2", "7-12", "7 a 12 meses"}, {"f3", "13-24", "13 a 24 meses"}, {"f4", "25+", "25 meses ou mais"}};
        for (String[] fx : faixas)
            linhas.add(linha("faixa", fx[1], "rotulo", fx[2], "ordens", l(r, fx[0]), "parte", pctOuNulo(l(r, fx[0]), abertas)));
        Map<String, Object> valor = new LinkedHashMap<>();
        valor.put("ordens", l(r, "n"));
        valor.put("agendaveis", l(r, "agendaveis"));
        valor.put("semAgendamento", l(r, "sem"));
        valor.put("percentual", pct(l(r, "sem"), l(r, "agendaveis")));
        valor.put("abertas", abertas);
        valor.put("idadeMedianaMeses", r.get("mediana"));
        var series = series(List.of(CLUSTER, REGIONAL, UF, SAFRA,
                        new Chave("parceiro_ult_agendamento", "coalesce(pa.nome_normalizado, 'SEM AGENDAMENTO ANTERIOR')")),
                from + " and o.ordem_agendavel", f.params(), "count(*)", "count(*) filter (where " + aberta + ")");
        return resposta(CODIGO, NOME, "pronto", valor, series, linhas, CAMPOS, FONTE, REGRA, filtros);
    }
}
