package br.com.eng.recupera.filtro;

import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;

import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;

/**
 * Converte FiltroParams em uma clausula WHERE sobre as views agg_* (que trazem as chaves de pesquisa como colunas).
 * Uso: var f = FiltroSql.sobre(filtros, "a"); sql = "select ... from agg_x a where " + f.where(); params = f.params().
 */
public final class FiltroSql {
    private final List<String> condicoes = new ArrayList<>();
    private final MapSqlParameterSource params = new MapSqlParameterSource();

    private FiltroSql() {}

    public static FiltroSql sobre(FiltroParams f, String alias) {
        var s = new FiltroSql();
        s.safra(f.safra(), alias);
        s.periodo(f.de(), f.ate(), alias);
        s.in(alias + ".cluster", "cluster", f.cluster());
        s.in(alias + ".regional", "regional", f.regional());
        s.in(alias + ".uf", "uf", f.uf());
        s.in(alias + ".cidade", "cidade", f.cidade());
        s.in(alias + ".tipo_material", "tipoMaterial", f.tipoMaterial());
        s.in(alias + ".parceiro", "parceiro", f.parceiro());
        s.in(alias + ".situacao_cliente", "situacaoCliente", f.situacaoCliente());
        // jornada, perfil e faixaIdade so existem nas views que trazem essas colunas; o indicador adiciona quando couber.
        return s;
    }

    /** Sobre a tabela ordem (ou views com perfil e faixa_idade): as chaves comuns mais perfil e faixa de idade. */
    public static FiltroSql completo(FiltroParams f, String alias) {
        return sobre(f, alias).extra(alias + ".perfil", "perfil", f.perfil()).extra(alias + ".faixa_idade", "faixaIdade", f.faixaIdade())
                .extra(alias + ".comportamento", "comportamento", f.comportamento());
    }

    /**
     * Para o potencial (historico das encerradas): as chaves comuns mais perfil, sem faixa de idade. Encerrada e coletada ou
     * mais velha que a janela regular; filtrar a faixa 0-6 deixaria so as coletadas e o potencial seria sempre 100%.
     */
    public static FiltroSql historico(FiltroParams f, String alias, String aliasPerfil) {
        return sobre(f, alias).extra(aliasPerfil + ".perfil", "perfil", f.perfil());
    }

    public FiltroSql extra(String coluna, String nome, List<String> valores) { in(coluna, nome, valores); return this; }

    public FiltroSql condicao(String sql) { condicoes.add(sql); return this; }

    private void in(String coluna, String nome, List<String> valores) {
        if (valores == null || valores.isEmpty()) return;
        condicoes.add(coluna + " in (:" + nome + ")");
        params.addValue(nome, valores);
    }

    /** safra=2025 cobre o ano; safra=2025-03 cobre o mes. Varios valores somam. */
    private void safra(List<String> safras, String alias) {
        if (safras == null || safras.isEmpty()) return;
        var partes = new ArrayList<String>();
        int i = 0;
        for (String s : safras) {
            String ini = "safraIni" + i, fim = "safraFim" + i;
            LocalDate inicio, fimExcl;
            if (s.length() == 4) { inicio = LocalDate.of(Integer.parseInt(s), 1, 1); fimExcl = inicio.plusYears(1); }
            else { inicio = LocalDate.parse(s + "-01"); fimExcl = inicio.plusMonths(1); }
            partes.add("(" + alias + ".safra_mes >= :" + ini + " and " + alias + ".safra_mes < :" + fim + ")");
            params.addValue(ini, inicio).addValue(fim, fimExcl);
            i++;
        }
        condicoes.add("(" + String.join(" or ", partes) + ")");
    }

    /** Periodo da desconexao por mes (de e ate inclusive), sobre safra_mes: vale na tabela ordem e nas views agg_*. */
    private void periodo(String de, String ate, String alias) {
        if (de != null) {
            condicoes.add(alias + ".safra_mes >= :periodoDe");
            params.addValue("periodoDe", LocalDate.parse(de + "-01"));
        }
        if (ate != null) {
            condicoes.add(alias + ".safra_mes <= :periodoAte");
            params.addValue("periodoAte", LocalDate.parse(ate + "-01"));
        }
    }

    public String where() { return condicoes.isEmpty() ? "true" : String.join(" and ", condicoes); }
    public MapSqlParameterSource params() { return params; }
}
