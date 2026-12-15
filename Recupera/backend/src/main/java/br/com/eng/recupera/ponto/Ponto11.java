package br.com.eng.recupera.ponto;

import br.com.eng.recupera.filtro.FiltroParams;
import br.com.eng.recupera.filtro.FiltroSql;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Component;

import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

import static br.com.eng.recupera.ponto.Quadro.pct;

/** Ponto 11 | Vai virar backlog no fechamento: o que distingue as ordens que fecham no mes da desconexao. */
@Component
public class Ponto11 implements AnalisePonto {
    private final NamedParameterJdbcTemplate jdbc;
    private final PontoRepository pontos;

    public Ponto11(NamedParameterJdbcTemplate jdbc, PontoRepository pontos) { this.jdbc = jdbc; this.pontos = pontos; }

    @Override public int numero() { return 11; }

    @Override public String fonte() { return "agg_p11_fechamento, agg_ordem (ordem)"; }

    static LocalDate mesCorte(Contexto c) { return c.corte() == null ? LocalDate.of(1900, 1, 1) : c.corte().withDayOfMonth(1); }

    @Override
    public String regra(Contexto c) {
        String mes = Texto.mes(mesCorte(c));
        return "Fechou no mês: DATA_COLETA no mesmo mês de DATA_DESCONEXAO. Comparação nas safras encerradas, desconectadas antes de "
                + mes + ". Lista: desconectadas em " + mes + ", ainda sem coleta, pelo potencial do ponto 10.";
    }

    private record Car(String chave, String rotulo, String filtro) {}

    private static final List<Car> CARACTERISTICAS = List.of(
            new Car("situacao_cliente", "Situação do cliente", "situacaoCliente"),
            new Car("situacao_agendamento", "Situação do agendamento", null),
            new Car("tipo_domicilio", "Tipo de domicílio", null),
            new Car("faixa_contatos", "Contatos registrados", null),
            new Car("dia_desconexao", "Dia da desconexão no mês", null),
            new Car("cluster", "Cluster", "cluster"),
            new Car("parceiro", "Parceiro inicial", "parceiro"));

    /**
     * Fonte da comparacao: a view, ou a tabela ordem quando ha filtro de perfil ou de faixa de idade (a view nao tem essas
     * colunas e nenhum filtro pode ser ignorado em silencio).
     */
    private record Fonte(String from, FiltroSql filtro) {}

    private Fonte fonte(Contexto c) {
        FiltroParams f = c.filtros();
        boolean aoVivo = (f.perfil() != null && !f.perfil().isEmpty()) || (f.faixaIdade() != null && !f.faixaIdade().isEmpty());
        if (!aoVivo) return new Fonte("agg_p11_fechamento a", FiltroSql.sobre(f, "a"));
        var filtro = FiltroSql.completo(f, "a");
        filtro.params().addValue("p_mes", mesCorte(c));
        return new Fonte("""
            (select o.safra_mes, o.cluster, o.regional, o.uf, o.cidade, o.tipo_material, o.situacao_cliente, o.parceiro, o.perfil,
                    o.faixa_idade, x.caracteristica, x.valor, 1 ordens, case when o.fechou_no_mes then 1 else 0 end fecharam
             from ordem o cross join lateral (values
               ('situacao_cliente', coalesce(o.situacao_cliente, 'NÃO INFORMADO')),
               ('situacao_agendamento', coalesce(o.situacao_agendamento, 'NÃO INFORMADO')),
               ('tipo_domicilio', coalesce(o.tipo_domicilio, 'INDEFINIDO')),
               ('cluster', coalesce(o.cluster, 'NÃO INFORMADO')),
               ('parceiro', coalesce(o.parceiro, 'SEM PARCEIRO')),
               ('faixa_contatos', coalesce(o.faixa_contatos, '0')),
               ('dia_desconexao', case when extract(day from o.data_desconexao) <= 10 then '1 a 10'
                                       when extract(day from o.data_desconexao) <= 20 then '11 a 20' else '21 ou mais' end)
             ) as x(caracteristica, valor)
             where o.safra_mes < :p_mes) a""", filtro);
    }

    /** Safras encerradas do recorte: ordens e quantas fecharam no mes. */
    public long[] geral(Contexto c) {
        var fo = fonte(c);
        var r = jdbc.queryForMap("select coalesce(sum(ordens), 0) o, coalesce(sum(fecharam), 0) f from " + fo.from()
                + " where a.caracteristica = 'situacao_cliente' and " + fo.filtro().where(), fo.filtro().params());
        return new long[]{((Number) r.get("o")).longValue(), ((Number) r.get("f")).longValue()};
    }

    /** As ultimas safras encerradas do recorte: ordens e quantas fecharam no mes da desconexao. */
    public List<Map<String, Object>> porSafra(Contexto c, int quantas) {
        var fo = fonte(c);
        var params = fo.filtro().params().addValue("p_quantas", quantas);
        return jdbc.queryForList("select * from (select a.safra_mes safra, sum(a.ordens) ordens, sum(a.fecharam) fecharam from " + fo.from()
                + " where a.caracteristica = 'situacao_cliente' and " + fo.filtro().where()
                + " group by 1 order by 1 desc limit :p_quantas) x order by safra", params);
    }

    /** Mes da data de corte no recorte: desconectadas e coletadas. */
    public long[] mesDoCorte(Contexto c) {
        var f = FiltroSql.completo(c.filtros(), "a");
        var r = jdbc.queryForMap("select coalesce(sum(mes_corte), 0) t, coalesce(sum(mes_corte_coletadas), 0) c from agg_ordem a where "
                + f.where(), f.params());
        return new long[]{((Number) r.get("t")).longValue(), ((Number) r.get("c")).longValue()};
    }

    @Override
    public Cartao cartao(Contexto c, long tamanhoLista) {
        long[] mes = mesDoCorte(c), g = geral(c);
        String nota = Texto.inteiro(mes[1]) + " de " + Texto.inteiro(mes[0]) + " já coletadas. Nas safras encerradas, "
                + (g[0] == 0 ? "sem ordens no recorte." : Texto.pct(pct(g[1], g[0])) + " fecharam no mês da desconexão.");
        return new Cartao(tamanhoLista, Texto.plural(tamanhoLista, "ordem", "ordens"),
                Texto.plural(tamanhoLista, "aberta", "abertas") + " entre as desconectadas em " + Texto.mes(mesCorte(c)), nota);
    }

    @Override
    public List<Quadro> quadros(Contexto c) {
        int minimo = pontos.parametro("AMOSTRA_MINIMA", 30);
        long[] g = geral(c);
        Double taxaGeral = pct(g[1], g[0]);
        var fo = fonte(c);
        var lista = new ArrayList<Quadro>();
        for (Car car : CARACTERISTICAS) {
            var q = Quadro.de(car.chave(), car.rotulo())
                    .nota("Safras encerradas do recorte. Destaque: 5 pontos ou mais acima da média geral ("
                            + (taxaGeral == null ? "sem dado" : Texto.pct(taxaGeral)) + ").")
                    .coluna("ordens", "Ordens", "int").coluna("fecharam", "Fecharam no mês", "int")
                    .coluna("backlog", "Viraram backlog", "int").coluna("taxa", "Fechou no mês", "pct")
                    .barra("taxa", "Fechou no mês");
            var params = fo.filtro().params();
            params.addValue("p_car", car.chave());
            boolean porVolume = car.filtro() != null && !car.chave().equals("situacao_cliente");
            jdbc.query("select a.valor, sum(a.ordens) o, sum(a.fecharam) f from " + fo.from() + " where a.caracteristica = :p_car and "
                    + fo.filtro().where() + " group by a.valor order by " + (porVolume ? "o desc, a.valor" : "a.valor"), params, rs -> {
                String v = rs.getString("valor");
                long o = rs.getLong("o"), f = rs.getLong("f");
                Double t = pct(f, o);
                boolean destaque = o >= minimo && t != null && taxaGeral != null && t - taxaGeral >= 5;
                q.linha(v, rotulo(car.chave(), v), car.filtro(), v, destaque, o < minimo,
                        "ordens", o, "fecharam", f, "backlog", o - f, "taxa", t);
            });
            lista.add(q.criar());
        }
        return lista;
    }

    static String rotulo(String car, String v) {
        if (v == null) return "Não informado";
        return switch (car) {
            case "faixa_contatos" -> switch (v) { case "0" -> "Nenhum contato"; case "1" -> "1 contato"; case "3+" -> "3 ou mais"; default -> v + " contatos"; };
            case "dia_desconexao" -> "Dias " + v;
            case "situacao_agendamento" -> switch (v) { case "AGENDADO" -> "Agendado"; case "SURPRESA" -> "Surpresa (sem agendamento)"; default -> v; };
            case "situacao_cliente", "tipo_domicilio" -> v.charAt(0) + v.substring(1).toLowerCase();
            default -> v;
        };
    }

    @Override
    public ListaSql lista(Contexto c) {
        var f = FiltroSql.completo(c.filtros(), "o").condicao("not o.coletado").condicao("o.safra_mes = :p_mes");
        f.params().addValue("p_mes", mesCorte(c));
        return new ListaSql("", f.where(), f.params(), "o.potencial desc nulls last, o.data_desconexao", "o.data_desconexao");
    }

    @Override
    public String motivo(Map<String, Object> l, Contexto c) {
        return "Desconectada em " + Texto.dia(l.get("data_desconexao")) + ", sem coleta até a data de corte. "
                + Texto.potencial(l, pontos.parametro("AMOSTRA_MINIMA", 30));
    }
}
