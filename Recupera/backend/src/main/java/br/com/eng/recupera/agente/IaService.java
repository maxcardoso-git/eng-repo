package br.com.eng.recupera.agente;

import br.com.eng.recupera.base.BaseService;
import br.com.eng.recupera.base.RecusaCarga;
import br.com.eng.recupera.lote.Destino;
import br.com.eng.recupera.painel.OrdemController;
import br.com.eng.recupera.painel.Rotulos;
import br.com.eng.recupera.ponto.PontoRepository;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.util.LinkedMultiValueMap;

import java.util.*;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;

/**
 * IA do pacote v4.8 (docs/15, secao 9). Leitura da ordem (9.2): o modelo recebe a linha do tempo e os campos calculados,
 * nunca cadastro, e escreve ate quatro frases; o texto fica guardado por ordem e carga. Sugestao de gatilhos (9.4): a
 * ferramenta calcula os grupos de dois campos que mais se afastam do conjunto; o modelo so descreve. Sem modelo, as telas
 * mostram "Leitura automatica indisponivel agora" e as sugestoes saem com a frase por regra.
 */
@Service
public class IaService {
    private static final Logger log = LoggerFactory.getLogger(IaService.class);
    public static final String INDISPONIVEL = "Leitura automática indisponível agora.";
    private static final String SISTEMA = """
        Você escreve para a ferramenta Recupera+, de logística reversa da Vivo. Português do Brasil, sem traço longo.
        Use só os números, datas e nomes que estão no texto recebido. Não invente número, regra nem ganho. Não decida baixa.
        Não escreva mensagem ao cliente.""";

    private final NamedParameterJdbcTemplate jdbc;
    private final BaseService base;
    private final OrdemController ordens;
    private final PontoRepository repo;
    private final ModeloDeTexto modelo;
    private final int limite;

    public IaService(NamedParameterJdbcTemplate jdbc, BaseService base, OrdemController ordens, PontoRepository repo, ProvedorModelo provedor,
                     @Value("${recupera.agente.limite-segundos:90}") int limite) {
        this.jdbc = jdbc; this.base = base; this.ordens = ordens; this.repo = repo; this.modelo = provedor.ativo(); this.limite = limite;
    }

    private String chamar(String instrucao) {
        if (modelo == null) return null;
        try {
            String r = CompletableFuture.supplyAsync(() -> modelo.responder(SISTEMA, instrucao)).get(limite, TimeUnit.SECONDS);
            return r == null || r.isBlank() ? null : AgenteService.limpar(r);
        } catch (Exception e) {
            log.warn("IA: o {} não respondeu ({}).", modelo.descricao(), e.getClass().getSimpleName());
            return null;
        }
    }

    private Long cargaAtual() {
        var l = jdbc.queryForList("select id from carga_base order by dados_ate desc, id desc limit 1", new MapSqlParameterSource(), Long.class);
        return l.isEmpty() ? null : l.get(0);
    }

    // ------------------------------------------------------------------------------------------------ 9.2

    @SuppressWarnings("unchecked")
    public Map<String, Object> leitura(String ordem) {
        Long carga = cargaAtual();
        if (carga == null) throw new RecusaCarga(HttpStatus.CONFLICT, "Nenhuma base carregada.");
        var guardada = jdbc.queryForList("select texto, modelo from leitura_ordem where ordem = :o and carga_base_id = :c",
                new MapSqlParameterSource("o", ordem).addValue("c", carga));
        if (!guardada.isEmpty()) return Map.of("texto", guardada.get(0).get("texto"), "origem", String.valueOf(guardada.get(0).get("modelo")), "guardada", true);
        var d = ordens.ordem(ordem, new LinkedMultiValueMap<>(), null);
        var t = new StringBuilder("Ordem ").append(ordem).append(".\nLinha do tempo:\n");
        for (var i : (List<Map<String, Object>>) d.get("linha"))
            t.append("- ").append(Objects.toString(i.get("data"), "")).append(": ").append(Objects.toString(i.get("titulo"), ""))
                    .append(i.get("detalhe") == null ? "" : " (" + i.get("detalhe") + ")").append('\n');
        var l = (Map<String, Object>) d.get("leitura");
        if (l != null) {
            t.append("Comportamento: ").append(l.get("comportamento")).append('\n');
            if (l.get("potencial") instanceof Map<?, ?> p && p.get("texto") != null) t.append("Potencial observado: ").append(p.get("texto")).append('\n');
            if (l.get("troca") instanceof Map<?, ?> tr && tr.get("texto") != null) t.append(tr.get("texto")).append('\n');
        }
        var sug = (List<Map<String, Object>>) d.get("sugeridas");
        if (sug != null) for (var s : sug)
            t.append("Situação: ").append(s.get("nome")).append(". Ação sugerida: ").append(s.get("acao")).append(". Por que: ").append(s.get("porque")).append('\n');
        if (BaseService.FICTICIA.equals(base.tipoBase())) t.append("A base é fictícia.\n");
        String texto = chamar("Em até quatro frases, diga o que aconteceu com esta ordem e por que a ação sugerida é aquela. "
                + "Não crie ação nova.\n\n" + t);
        if (texto == null) return Map.of("texto", INDISPONIVEL, "origem", "indisponivel", "guardada", false);
        jdbc.update("insert into leitura_ordem (ordem, carga_base_id, texto, modelo) values (:o, :c, :t, :m) on conflict do nothing",
                new MapSqlParameterSource("o", ordem).addValue("c", carga).addValue("t", texto).addValue("m", modelo.descricao()));
        return Map.of("texto", texto, "origem", modelo.descricao(), "guardada", false);
    }

    // ------------------------------------------------------------------------------------------------ 9.3

    private static final java.util.regex.Pattern NUMERO = java.util.regex.Pattern.compile("\\d[\\d.,]*\\d|\\d");

    /**
     * Resumo da carga: as linhas ja vem calculadas, cada uma com o numero e o atalho. O modelo so reescreve o texto de cada
     * linha; a linha reescrita que perder algum numero volta ao texto por regra. Guardado por carga. Devolve a origem do texto.
     */
    @SuppressWarnings("unchecked")
    public String resumoCarga(long carga, List<Map<String, Object>> linhas) {
        var guardado = jdbc.queryForList("select linhas::text, modelo from resumo_carga where carga_base_id = :c", Map.of("c", carga));
        if (!guardado.isEmpty()) {
            try {
                var textos = new com.fasterxml.jackson.databind.ObjectMapper().readValue((String) guardado.get(0).get("linhas"), List.class);
                if (textos.size() == linhas.size()) {
                    for (int i = 0; i < linhas.size(); i++) linhas.get(i).put("texto", textos.get(i));
                    return (String) guardado.get(0).get("modelo");
                }
            } catch (Exception ignorada) { /* recalcula */ }
        }
        if (modelo == null || linhas.isEmpty() || !emCurso.add(carga)) return "regra";
        var copia = linhas.stream().map(l -> (String) l.get("texto")).toList();
        CompletableFuture.runAsync(() -> {
            try { escreverResumo(carga, copia); } finally { emCurso.remove(carga); }
        });
        return "regra";
    }

    private final Set<Long> emCurso = java.util.concurrent.ConcurrentHashMap.newKeySet();

    private void escreverResumo(long carga, List<String> originais) {
        var linhas = new ArrayList<Map<String, Object>>();
        for (String t : originais) { Map<String, Object> m = new HashMap<>(); m.put("texto", t); linhas.add(m); }
        var pedido = new StringBuilder("Reescreva cada linha abaixo em português claro, para quem acompanha a operação. Mantenha a mesma "
                + "quantidade de linhas, na mesma ordem, uma por linha, começando com o número da linha e ponto (\"1. \"). Mantenha todos "
                + "os números exatamente como estão e marque os principais com **. No máximo 25 palavras por linha.\n\n");
        for (int i = 0; i < linhas.size(); i++) pedido.append(i + 1).append(". ").append(linhas.get(i).get("texto")).append('\n');
        String r = chamar(pedido.toString());
        if (r == null) return;
        var novas = new HashMap<Integer, String>();
        for (String l : r.split("\\R")) {
            var m = java.util.regex.Pattern.compile("^\\s*(\\d)\\.\\s+(.+)$").matcher(l);
            if (m.matches()) novas.put(Integer.parseInt(m.group(1)), m.group(2).strip());
        }
        boolean algum = false;
        var textos = new ArrayList<String>();
        for (int i = 0; i < linhas.size(); i++) {
            String orig = (String) linhas.get(i).get("texto"), nova = novas.get(i + 1);
            boolean ok = nova != null;
            if (ok) {
                var m = NUMERO.matcher(orig.replace("**", ""));
                while (m.find()) if (!nova.replace("**", "").contains(m.group())) { ok = false; break; }
            }
            if (ok) { linhas.get(i).put("texto", nova); algum = true; }
            textos.add((String) linhas.get(i).get("texto"));
        }
        if (!algum) return;
        try {
            jdbc.update("insert into resumo_carga (carga_base_id, linhas, modelo) values (:c, cast(:l as jsonb), :m) on conflict do nothing",
                    new MapSqlParameterSource("c", carga).addValue("l", new com.fasterxml.jackson.databind.ObjectMapper().writeValueAsString(textos))
                            .addValue("m", modelo.descricao()));
        } catch (Exception e) { log.warn("IA: resumo da carga não foi guardado ({}).", e.getClass().getSimpleName()); }
    }

    // ------------------------------------------------------------------------------------------------ 9.4

    /** Campo: expressao sobre ordem o e rotulo. Os valores viram texto da tela com Rotulos. */
    private static final Map<String, String[]> CAMPOS = new LinkedHashMap<>();
    static {
        CAMPOS.put("comportamento", new String[]{"o.comportamento", "Comportamento"});
        CAMPOS.put("regiao", new String[]{"o.cluster", "Região"});
        CAMPOS.put("parceiro", new String[]{"o.parceiro", "Parceiro"});
        CAMPOS.put("tipo", new String[]{"o.situacao_cliente", "Tipo"});
        CAMPOS.put("agendamento", new String[]{"case when o.situacao_agendamento = 'AGENDADO' then 'AGENDADO' else 'SURPRESA' end", "Agendamento"});
        CAMPOS.put("domicilio", new String[]{"coalesce(o.tipo_domicilio, 'NAO_INFORMADO')", "Domicílio"});
        CAMPOS.put("fase", new String[]{"o.faixa_idade", "Fase"});
    }

    public static String expressao(String campo) { var c = CAMPOS.get(campo); return c == null ? null : c[0]; }

    private String rotulo(String campo, String valor) {
        return switch (campo) {
            case "comportamento" -> jdbc.queryForList("select nome from comportamento where codigo = :c", Map.of("c", valor), String.class)
                    .stream().findFirst().orElse(valor);
            case "regiao", "parceiro" -> Rotulos.nome(valor);
            case "tipo" -> Rotulos.tipo(valor);
            case "agendamento" -> "AGENDADO".equals(valor) ? "visita agendada" : "visita surpresa";
            case "domicilio" -> "APARTAMENTO".equals(valor) ? "apartamento" : "CASA".equals(valor) ? "casa" : "domicílio não informado";
            case "fase" -> Rotulos.fase(valor);
            default -> valor;
        };
    }

    private static int frenteDe(String a, String b) {
        Set<String> s = Set.of(a, b);
        if (s.contains("fase")) return 3;
        if (s.contains("agendamento")) return 1;
        return 2;
    }

    /** Os filtros da barra, em ordem fixa: a chave do calculo guardado. */
    private static String chaveFiltros(br.com.eng.recupera.filtro.FiltroParams f) {
        var m = new TreeMap<String, Object>(f.comoMapa());
        return m.isEmpty() ? "" : m.toString();
    }

    private final Set<String> calculando = java.util.concurrent.ConcurrentHashMap.newKeySet();

    public Map<String, Object> sugestoes(int frente, org.springframework.util.MultiValueMap<String, String> q) {
        Long carga = cargaAtual();
        if (carga == null) throw new RecusaCarga(HttpStatus.CONFLICT, "Nenhuma base carregada.");
        var fp = br.com.eng.recupera.filtro.FiltroParams.de(q == null ? new LinkedMultiValueMap<>() : q);
        String chave = chaveFiltros(fp);
        Long feitas = jdbc.queryForObject("select count(*) from hipotese_gatilho where carga_base_id = :c and frente = :f and filtros = :k",
                new MapSqlParameterSource("c", carga).addValue("f", frente).addValue("k", chave), Long.class);
        String trava = carga + "|" + frente + "|" + chave;
        if ((feitas == null || feitas == 0) && calculando.add(trava)) {
            try { calcular(carga, frente, fp, chave); } finally { calculando.remove(trava); }
        }
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("sugestoes", jdbc.queryForList("""
            select id, campo_a, valor_a, campo_b, valor_b, ordens, coletadas, pct, pct_referencia, abertas, frase, acao, destino, origem_texto,
                   situacao, decidida_por, decidida_em from hipotese_gatilho
            where carga_base_id = :c and frente = :f and filtros = :k and situacao <> 'DESCARTADA' order by (pct - pct_referencia), ordens desc""",
                new MapSqlParameterSource("c", carga).addValue("f", frente).addValue("k", chave)).stream().map(r -> {
                    Map<String, Object> x = new LinkedHashMap<>(r);
                    if ("parceiro".equals(r.get("campo_a")) || "parceiro".equals(r.get("campo_b")))
                        x.put("aviso", "Comparação sem a classificação dos parceiros; pode misturar regulares e especializados.");
                    String d = (String) r.get("destino");
                    x.put("destinoRotulo", d == null ? null : Destino.de(d).map(z -> z.rotulo).orElse(d));
                    return x;
                }).toList());
        m.put("aviso", "São diferenças observadas na base. Não provam causa.");
        m.put("comModelo", modelo != null);
        return m;
    }

    /**
     * Grupos de dois campos que mais se afastam da referencia, dentro dos filtros da barra (docs/16, 2.5). Com a fase no
     * cruzamento, a referencia e a propria fase: ordem nova tem menos coleta por construcao, entao o grupo so se compara com
     * as outras ordens da mesma fase.
     */
    @Transactional
    void calcular(long carga, int frente, br.com.eng.recupera.filtro.FiltroParams fp, String chave) {
        int minimo = repo.parametro("AMOSTRA_MINIMA", 30);
        var fs = br.com.eng.recupera.filtro.FiltroSql.completo(fp, "o");
        var nomes = new ArrayList<>(CAMPOS.keySet());
        nomes.remove("fase");
        nomes.add(0, "fase");   // a fase, quando entra, e sempre o campo de referencia
        var grupos = new ArrayList<Map<String, Object>>();
        for (int i = 0; i < nomes.size(); i++) for (int j = i + 1; j < nomes.size(); j++) {
            String a = nomes.get(i), b = nomes.get(j);
            if (frenteDe(a, b) != frente) continue;
            for (var r : jdbc.queryForList("""
                with g as (select %s va, %s vb, count(*) n, count(*) filter (where o.coletado) c, count(*) filter (where not o.coletado) ab
                           from ordem o left join parceiro pf on pf.id = o.parceiro_final_id where %s group by 1, 2),
                     ref as (select va, sum(n) n, sum(c) c from g group by 1)
                select g.va, g.vb, g.n, g.c, g.ab, round(100.0 * g.c / g.n, 1) pct, round(100.0 * ref.c / ref.n, 1) pref
                from g join ref on ref.va = g.va
                where g.va is not null and g.vb is not null and g.n >= :min and ref.n > g.n and g.ab > 0
                  and 100.0 * g.c / g.n <= 100.0 * ref.c / ref.n - 3""".formatted(CAMPOS.get(a)[0], CAMPOS.get(b)[0], fs.where()),
                    fs.params().addValue("min", minimo))) {
                var x = new HashMap<>(r);
                x.put("a", a);
                x.put("b", b);
                double dif = ((Number) r.get("pref")).doubleValue() - ((Number) r.get("pct")).doubleValue();
                x.put("score", dif * Math.sqrt(((Number) r.get("n")).doubleValue()));
                grupos.add(x);
            }
        }
        grupos.sort(Comparator.comparingDouble(g -> -((Number) g.get("score")).doubleValue()));
        var porFrente = new HashMap<Integer, Integer>();
        for (var g : grupos) {
            String a = (String) g.get("a"), b = (String) g.get("b");
            int f = frenteDe(a, b);
            if (porFrente.merge(f, 1, Integer::sum) > 4) continue;
            String va = (String) g.get("va"), vb = (String) g.get("vb");
            String onde = fp.comoMapa().isEmpty() ? "na base inteira" : "no recorte filtrado";
            String frase = "fase".equals(a)
                    ? "Em " + rotulo(a, va) + ", o grupo \"" + rotulo(b, vb) + "\" tem " + g.get("n") + " ordens e " + pct(g.get("pct"))
                      + " coletadas, contra " + pct(g.get("pref")) + " de todas as ordens da mesma fase " + onde + "."
                    : "Em " + rotulo(b, vb) + ", o grupo \"" + rotulo(a, va) + "\" tem " + g.get("n") + " ordens e "
                      + pct(g.get("pct")) + " coletadas, contra " + pct(g.get("pref")) + " do mesmo grupo " + onde + ".";
            String acao = "Levar à Torre onde a coleta fica abaixo do esperado para este grupo.";
            String destino = "TORRE", origem = "REGRA";
            String doModelo = chamar("Grupo calculado pela ferramenta: " + frase + " Ordens em aberto no grupo: " + g.get("ab")
                    + ". Responda em uma linha, no formato: ação possível | destino. O destino é um destes: Aura, Torre, SAP, "
                    + "Motor de alocação, Gestão de parceiros.");
            if (doModelo != null && doModelo.contains("|")) {
                var partes = doModelo.split("\\|", 2);
                String d = partes[1].strip().toLowerCase(Locale.ROOT);
                for (Destino x : Destino.values()) if (d.startsWith(x.rotulo.toLowerCase(Locale.ROOT))) { destino = x.name(); acao = partes[0].strip(); origem = modelo.descricao(); }
            }
            jdbc.update("""
                insert into hipotese_gatilho (carga_base_id, frente, campo_a, valor_a, campo_b, valor_b, ordens, coletadas, pct, pct_referencia,
                                              abertas, frase, acao, destino, origem_texto, filtros)
                values (:c, :f, :a, :va, :b, :vb, :n, :col, :pct, :pref, :ab, :frase, :acao, :d, :o, :k)""",
                    new MapSqlParameterSource("c", carga).addValue("f", f).addValue("a", a).addValue("va", va).addValue("b", b).addValue("vb", vb)
                            .addValue("n", g.get("n")).addValue("col", g.get("c")).addValue("pct", g.get("pct")).addValue("pref", g.get("pref"))
                            .addValue("ab", g.get("ab")).addValue("frase", frase).addValue("acao", acao).addValue("d", destino).addValue("o", origem).addValue("k", chave));
        }
    }

    private static String pct(Object v) { return br.com.eng.recupera.ponto.Texto.pct(v); }

    public Map<String, Object> decidir(long id, boolean aprovar, String usuario) {
        int n = jdbc.update("update hipotese_gatilho set situacao = :s, decidida_por = :u, decidida_em = now() where id = :id",
                new MapSqlParameterSource("id", id).addValue("s", aprovar ? "APROVADA" : "DESCARTADA").addValue("u", usuario));
        if (n == 0) throw new RecusaCarga(HttpStatus.NOT_FOUND, "Sugestão não encontrada.");
        return Map.of("id", id, "situacao", aprovar ? "APROVADA" : "DESCARTADA");
    }

    /** Condicao da lista "Ver ordens" de uma sugestao. */
    public Map<String, Object> recorte(long id) {
        var l = jdbc.queryForList("select campo_a, valor_a, campo_b, valor_b, frase from hipotese_gatilho where id = :id", Map.of("id", id));
        if (l.isEmpty()) throw new RecusaCarga(HttpStatus.NOT_FOUND, "Sugestão não encontrada.");
        return l.get(0);
    }
}
