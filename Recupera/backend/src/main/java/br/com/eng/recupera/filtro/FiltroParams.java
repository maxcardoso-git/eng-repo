package br.com.eng.recupera.filtro;

import java.util.List;
import java.util.Map;
import org.springframework.util.MultiValueMap;

/**
 * Contrato de filtros entre API e UI (docs/03-modelo-de-dados.md, secao Filtros).
 * Todos opcionais e repetiveis. A UI usa os mesmos nomes na URL.
 * safra: "2025" (ano) ou "2025-03" (mes). faixaIdade: 0-6, 7-12, 13-24, 25+.
 */
public record FiltroParams(
        List<String> safra,
        List<String> cluster,
        List<String> regional,
        List<String> uf,
        List<String> cidade,
        List<String> tipoMaterial,
        List<String> parceiro,
        List<String> situacaoCliente,
        List<String> jornada,     // F1
        List<String> perfil,      // F2
        List<String> faixaIdade   // F3
) {
    public static FiltroParams de(MultiValueMap<String, String> q) {
        return new FiltroParams(q.get("safra"), q.get("cluster"), q.get("regional"), q.get("uf"), q.get("cidade"),
                q.get("tipoMaterial"), q.get("parceiro"), q.get("situacaoCliente"), q.get("jornada"), q.get("perfil"),
                q.get("faixaIdade"));
    }

    /** Os mesmos filtros sem parceiro: para quando "parceiro" quer dizer outra coluna (ocorrencia da cerca). */
    public FiltroParams semParceiro() {
        return new FiltroParams(safra, cluster, regional, uf, cidade, tipoMaterial, null, situacaoCliente, jornada, perfil, faixaIdade);
    }

    /** Os mesmos filtros com outro perfil (a tela do perfil manda no perfil). */
    public FiltroParams comPerfil(List<String> outro) {
        return new FiltroParams(safra, cluster, regional, uf, cidade, tipoMaterial, parceiro, situacaoCliente, jornada, outro, faixaIdade);
    }

    /** Os mesmos filtros sem perfil e sem faixa de idade: para views que nao tem essas colunas. */
    public FiltroParams semPerfilNemIdade() {
        return new FiltroParams(safra, cluster, regional, uf, cidade, tipoMaterial, parceiro, situacaoCliente, jornada, null, null);
    }

    /** Representacao para devolver na resposta e gravar em acao_lote. */
    public Map<String, List<String>> comoMapa() {
        var m = new java.util.LinkedHashMap<String, List<String>>();
        if (safra != null) m.put("safra", safra);
        if (cluster != null) m.put("cluster", cluster);
        if (regional != null) m.put("regional", regional);
        if (uf != null) m.put("uf", uf);
        if (cidade != null) m.put("cidade", cidade);
        if (tipoMaterial != null) m.put("tipoMaterial", tipoMaterial);
        if (parceiro != null) m.put("parceiro", parceiro);
        if (situacaoCliente != null) m.put("situacaoCliente", situacaoCliente);
        if (jornada != null) m.put("jornada", jornada);
        if (perfil != null) m.put("perfil", perfil);
        if (faixaIdade != null) m.put("faixaIdade", faixaIdade);
        return m;
    }
}
