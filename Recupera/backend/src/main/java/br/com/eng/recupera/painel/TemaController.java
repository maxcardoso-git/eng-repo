package br.com.eng.recupera.painel;

import br.com.eng.recupera.base.BaseService;
import br.com.eng.recupera.base.RecusaCarga;
import br.com.eng.recupera.filtro.FiltroParams;
import br.com.eng.recupera.filtro.FiltroSql;
import br.com.eng.recupera.ponto.AnalisePonto;
import br.com.eng.recupera.ponto.PontoRepository;
import br.com.eng.recupera.ponto.PontoService;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.util.MultiValueMap;
import org.springframework.web.bind.annotation.*;

import java.util.*;

/**
 * Telas de tema (docs/15, secoes 5.2 a 5.4 e 6). GET /api/temas/{frente} com os filtros da barra: os gatilhos do tema e os
 * blocos proprios (Auditoria: etapas e o quadro "o contato chegou antes da visita?"; Clusterizacao: comportamentos;
 * Funeral: fases e baixa definitiva). GET /api/temas/2/comportamentos/{codigo}: "o que foi feito depois".
 * Todo numero clicavel abre a lista com o recorte de Recortes.
 */
@RestController
public class TemaController {
    private static final String FROM = " from ordem o left join parceiro pf on pf.id = o.parceiro_final_id ";
    private final NamedParameterJdbcTemplate jdbc;
    private final BaseService base;
    private final PontoService pontos;
    private final PontoRepository repo;

    public TemaController(NamedParameterJdbcTemplate jdbc, BaseService base, PontoService pontos, PontoRepository repo) {
        this.jdbc = jdbc; this.base = base; this.pontos = pontos; this.repo = repo;
    }

    private AnalisePonto.Contexto contexto(MultiValueMap<String, String> q) {
        var corte = base.dataCorte();
        if (corte == null || !base.temOrdens()) throw new RecusaCarga(HttpStatus.CONFLICT, "Nenhuma base carregada.");
        return new AnalisePonto.Contexto(FiltroParams.de(q), q, corte);
    }

    @GetMapping("/api/temas/{frente}")
    public Map<String, Object> tema(@PathVariable int frente, @RequestParam MultiValueMap<String, String> q) {
        if (frente < 1 || frente > 3) throw new RecusaCarga(HttpStatus.NOT_FOUND, "Tema não encontrado.");
        var c = contexto(q);
        var f = FiltroSql.completo(c.filtros(), "o");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("frente", frente);
        m.put("titulo", Rotulos.TEMA.get(frente));
        m.put("gatilhos", pontos.situacoes(c).stream().filter(s -> Objects.equals(s.get("frente"), frente)).toList());
        switch (frente) {
            case 1 -> auditoria(m, f);
            case 2 -> {
                m.put("comportamentos", comportamentos(f));
                m.put("enriquecimento", List.of("Plano e tempo de casa do cliente e outros produtos ativos (cadastro, pelo CPF)",
                        "Contatos alternativos (Golden Record)", "Custo por visita e por parceiro", "Lista de lojas, para medir proximidade"));
            }
            default -> funeral(m, f);
        }
        m.put("aprovadas", aprovadas(frente, f));
        m.putAll(pontos.rodape(c));
        return m;
    }

    /** Gatilhos sugeridos pela IA e aprovados por uma pessoa (docs/15, secao 9.4): entram na tabela de gatilhos com a marca. */
    private List<Map<String, Object>> aprovadas(int frente, FiltroSql f) {
        var out = new ArrayList<Map<String, Object>>();
        for (var h : jdbc.queryForList("""
            select distinct on (campo_a, valor_a, campo_b, valor_b) id, campo_a, valor_a, campo_b, valor_b, frase, acao, destino
            from hipotese_gatilho where frente = :f and situacao = 'APROVADA'
            order by campo_a, valor_a, campo_b, valor_b, decidida_em desc""", Map.of("f", frente))) {
            String ea = br.com.eng.recupera.agente.IaService.expressao((String) h.get("campo_a"));
            String eb = br.com.eng.recupera.agente.IaService.expressao((String) h.get("campo_b"));
            if (ea == null || eb == null) continue;
            var p = f.params().addValue("g_va", h.get("valor_a")).addValue("g_vb", h.get("valor_b"));
            Long ab = jdbc.queryForObject("select count(*) " + FROM + " where not o.coletado and " + ea + " = :g_va and " + eb + " = :g_vb and "
                    + f.where(), p, Long.class);
            Map<String, Object> x = new LinkedHashMap<>();
            x.put("id", h.get("id"));
            x.put("nome", h.get("frase"));
            x.put("acao", h.get("acao"));
            String d = (String) h.get("destino");
            x.put("destino", d == null ? null : br.com.eng.recupera.lote.Destino.de(d).map(z -> z.rotulo).orElse(d));
            x.put("abertas", ab == null ? 0 : ab);
            out.add(x);
        }
        return out;
    }

    private static long n(Object o) { return o == null ? 0 : ((Number) o).longValue(); }
    private static Double pct(long a, long b) { return b == 0 ? null : Math.round(a * 1000.0 / b) / 10.0; }

    private static Map<String, Object> num(String chave, String rotulo, long valor, Object extra) {
        Map<String, Object> x = new LinkedHashMap<>();
        x.put("chave", chave);
        x.put("rotulo", rotulo);
        x.put("valor", valor);
        x.put("extra", extra);
        return x;
    }

    // ------------------------------------------------------------------------------------------------ 5.2 Auditoria

    private void auditoria(Map<String, Object> m, FiltroSql f) {
        var r = jdbc.queryForMap("""
            with b as (
              select o.coletado, o.situacao_agendamento = 'AGENDADO' ag, %s ct, %s agendou, t1.data::date v1, coalesce(t1.sucesso, false) s1,
                     (select min(a.disparo_em)::date from contato_aura a where a.ordem_id = o.id) c1
              %s left join tentativa t1 on t1.ordem_id = o.id and t1.numero = 1 and t1.fonte = 'BI' where %s)
            select count(*) n, count(*) filter (where ct) contato, count(*) filter (where agendou) agendou,
                   count(*) filter (where ct and not agendou) nao_agendou, count(v1) visita, count(*) filter (where coletado) coleta,
                   count(*) filter (where v1 is not null and ag and c1 < v1) ac, count(*) filter (where v1 is not null and ag and c1 < v1 and s1) ac1,
                   count(*) filter (where v1 is not null and ag and c1 < v1 and coletado) acc,
                   count(*) filter (where v1 is not null and ag and not coalesce(c1 < v1, false)) as_, count(*) filter (where v1 is not null and ag and not coalesce(c1 < v1, false) and s1) as1,
                   count(*) filter (where v1 is not null and ag and not coalesce(c1 < v1, false) and coletado) asc_,
                   count(*) filter (where v1 is not null and not ag and c1 < v1) sc, count(*) filter (where v1 is not null and not ag and c1 < v1 and s1) sc1,
                   count(*) filter (where v1 is not null and not ag and c1 < v1 and coletado) scc,
                   count(*) filter (where v1 is not null and not ag and not coalesce(c1 < v1, false)) ss, count(*) filter (where v1 is not null and not ag and not coalesce(c1 < v1, false) and s1) ss1,
                   count(*) filter (where v1 is not null and not ag and not coalesce(c1 < v1, false) and coletado) ssc,
                   count(*) filter (where v1 is not null and not ag and not coalesce(c1 < v1, false) and not coletado) ssa
            from b""".formatted(Recortes.CONTATO, Recortes.AGENDOU, FROM, f.where()), f.params());
        long total = n(r.get("n"));
        var etapas = new ArrayList<Map<String, Object>>();
        etapas.add(etapa("DESCONEXAO", "Desconexão", "ordens na base", total, null, null, 0));
        etapas.add(etapa("CONTATO", "Contato", "ao menos um registro na Aura", n(r.get("contato")), "SEM_CONTATO", "sem nenhum contato", total - n(r.get("contato"))));
        etapas.add(etapa("AGENDAMENTO", "Agendamento", "ao menos um registro AGENDADO na Aura", n(r.get("agendou")), "NAO_AGENDOU", "contatadas que não agendaram", n(r.get("nao_agendou"))));
        etapas.add(etapa("VISITA", "Visita", "primeira visita registrada (DATA_VIS1)", n(r.get("visita")), "SEM_VISITA", "ainda sem visita", total - n(r.get("visita"))));
        etapas.add(etapa("COLETA", "Coleta", "COLETADO = SIM", n(r.get("coleta")), "EM_ABERTO", "em aberto", total - n(r.get("coleta"))));
        m.put("etapas", etapas);
        var casas = new ArrayList<Map<String, Object>>();
        casas.add(casa("AGENDADA_COM", "Agendada", "Com contato antes", n(r.get("ac")), n(r.get("ac1")), n(r.get("acc")), null));
        casas.add(casa("AGENDADA_SEM", "Agendada", "Sem contato antes", n(r.get("as_")), n(r.get("as1")), n(r.get("asc_")), null));
        casas.add(casa("SURPRESA_COM", "Surpresa", "Com contato antes", n(r.get("sc")), n(r.get("sc1")), n(r.get("scc")), null));
        casas.add(casa("SURPRESA_SEM", "Surpresa", "Sem contato antes", n(r.get("ss")), n(r.get("ss1")), n(r.get("ssc")), n(r.get("ssa"))));
        m.put("contatoAntes", casas);
        m.put("contatoAntesTexto", "Visita surpresa é prevista; sem nenhum contato antes, é candidata a ruptura.");
        m.put("enriquecimento", List.of("Registro de envio de e-mail", "Log completo dos disparos", "Jornada prevista para cada tipo de ordem",
                "Canal da desconexão (URA, App, call center ou loja)"));
    }

    private static Map<String, Object> etapa(String chave, String nome, String regra, long passaram, String linha, String atras, long ficaram) {
        Map<String, Object> x = new LinkedHashMap<>();
        x.put("chave", chave);
        x.put("nome", nome);
        x.put("regra", regra);
        x.put("passaram", passaram);
        x.put("linha", linha);
        x.put("ficaramTexto", atras);
        x.put("ficaram", linha == null ? null : ficaram);
        return x;
    }

    private static Map<String, Object> casa(String linha, String agendamento, String contato, long ordens, long primeira, long ate, Long abertas) {
        Map<String, Object> x = new LinkedHashMap<>();
        x.put("linha", linha);
        x.put("agendamento", agendamento);
        x.put("contato", contato);
        x.put("ordens", ordens);
        x.put("primeiraVisita", pct(primeira, ordens));
        x.put("ateHoje", pct(ate, ordens));
        x.put("abertas", abertas);
        return x;
    }

    // ------------------------------------------------------------------------------------------------ 5.3 Clusterizacao

    public List<Map<String, Object>> comportamentos(FiltroSql f) {
        var out = new ArrayList<Map<String, Object>>();
        for (var r : jdbc.queryForList("""
            select c.codigo, c.nome, c.regra, c.com_insucesso, count(x.id) n, count(x.id) filter (where x.coletado) col,
                   count(x.id) filter (where not x.coletado) ab
            from comportamento c left join (select o.id, o.coletado, o.comportamento %s where %s) x on x.comportamento = c.codigo
            group by c.codigo, c.nome, c.regra, c.com_insucesso, c.posicao order by c.posicao""".formatted(FROM, f.where()), f.params())) {
            long n = n(r.get("n"));
            if (n == 0 && "OUTRO".equals(r.get("codigo"))) continue;
            Map<String, Object> x = new LinkedHashMap<>();
            x.put("codigo", r.get("codigo"));
            x.put("nome", r.get("nome"));
            x.put("regra", r.get("regra"));
            x.put("comInsucesso", r.get("com_insucesso"));
            x.put("ordens", n);
            x.put("coletadas", pct(n(r.get("col")), n));
            x.put("abertas", n(r.get("ab")));
            out.add(x);
        }
        return out;
    }

    private static final Map<String, String> PASSOS = new LinkedHashMap<>();
    static {
        PASSOS.put("LOJA_CORREIOS", "Loja ou Correios");
        PASSOS.put("OUTRO_PARCEIRO", "Nova visita, outro parceiro");
        PASSOS.put("MESMO_PARCEIRO", "Nova visita, mesmo parceiro");
        PASSOS.put("SEM_NOVA", "Sem nova tentativa até agora");
    }

    @GetMapping("/api/temas/2/comportamentos/{codigo}")
    public Map<String, Object> comportamento(@PathVariable String codigo, @RequestParam MultiValueMap<String, String> q) {
        var c = contexto(q);
        var nome = jdbc.queryForList("select nome from comportamento where codigo = :c", Map.of("c", codigo), String.class);
        if (nome.isEmpty()) throw new RecusaCarga(HttpStatus.NOT_FOUND, "Comportamento não encontrado.");
        var f = FiltroSql.completo(c.filtros(), "o");
        var p = f.params().addValue("p_comp", codigo);
        String b = """
            with b as (
              select o.*, t1.parceiro_id p1, t2.parceiro_id p2, t2.id is not null tem2 %s
              left join tentativa t1 on t1.ordem_id = o.id and t1.numero = 1 and t1.fonte = 'BI'
              left join tentativa t2 on t2.ordem_id = o.id and t2.numero = 2 and t2.fonte = 'BI'
              where %s and o.comportamento = :p_comp)
            """.formatted(FROM, f.where());
        var passos = new ArrayList<Map<String, Object>>();
        var r = jdbc.queryForList(b + """
            , p as (select %s passo, coletado, qtde_tot_visita, qtde_contato_cliente from b)
            select passo, count(*) n, count(*) filter (where coletado) col, coalesce(sum(qtde_tot_visita), 0) vis,
                   coalesce(sum(qtde_contato_cliente), 0) cont from p group by 1""".formatted(Recortes.PASSO), p);
        String maisColeta = null, menosVisitas = null;
        double melhorPct = -1, menorVis = Double.MAX_VALUE;
        for (var e : PASSOS.entrySet()) {
            var row = r.stream().filter(x -> e.getKey().equals(x.get("passo"))).findFirst().orElse(Map.of());
            long n = n(row.get("n")), col = n(row.get("col"));
            Map<String, Object> x = new LinkedHashMap<>();
            x.put("passo", e.getKey());
            x.put("nome", e.getValue());
            x.put("ordens", n);
            boolean semMedida = "SEM_NOVA".equals(e.getKey());
            Double taxa = semMedida ? null : pct(col, n);
            Double vpc = semMedida || col == 0 ? null : Math.round(n(row.get("vis")) * 10.0 / col) / 10.0;
            x.put("coletadas", taxa);
            x.put("visitasPorColeta", vpc);
            x.put("contatosPorColeta", semMedida || col == 0 ? null : Math.round(n(row.get("cont")) * 10.0 / col) / 10.0);
            passos.add(x);
            if (taxa != null && n > 0 && taxa > melhorPct) { melhorPct = taxa; maisColeta = e.getValue(); }
            if (vpc != null && vpc < menorVis) { menorVis = vpc; menosVisitas = e.getValue(); }
        }
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("codigo", codigo);
        m.put("nome", nome.get(0));
        m.put("passos", passos);
        m.put("conclusao", maisColeta == null ? null : Objects.equals(maisColeta, menosVisitas)
                ? "Nesta base, o passo com mais coleta e menos visitas por coleta foi: " + maisColeta + "."
                : "Nesta base, o passo com mais coleta foi: " + maisColeta + "; o com menos visitas por coleta: " + menosVisitas + ".");
        var comp = jdbc.queryForMap(b + """
            select count(*) n, count(*) filter (where not coletado) abertas, count(*) filter (where situacao_cliente = 'INADIMPLENTE') inv,
                   count(*) filter (where coalesce(situacao_agendamento, '') <> 'AGENDADO') surp,
                   count(*) filter (where tipo_domicilio = 'APARTAMENTO') ap, count(*) filter (where tipo_domicilio = 'CASA') casa
            from b""", p);
        long tot = n(comp.get("n"));
        Map<String, Object> quem = new LinkedHashMap<>();
        quem.put("involuntaria", pct(n(comp.get("inv")), tot));
        quem.put("surpresa", pct(n(comp.get("surp")), tot));
        quem.put("apartamento", pct(n(comp.get("ap")), tot));
        quem.put("casa", pct(n(comp.get("casa")), tot));
        quem.put("naoInformado", pct(tot - n(comp.get("ap")) - n(comp.get("casa")), tot));
        var reg = new ArrayList<Map<String, Object>>();
        for (var x : jdbc.queryForList(b + " select cluster k, count(*) n from b group by 1 order by 2 desc limit 3", p))
            reg.add(Map.of("regiao", Rotulos.nome((String) x.get("k")), "pct", pct(n(x.get("n")), tot)));
        quem.put("regioes", reg);
        m.put("quem", quem);
        m.put("abertas", n(comp.get("abertas")));
        var pot = new ArrayList<Map<String, Object>>();
        for (var x : jdbc.queryForList(b + """
            select least(t.numero, 4) k, count(*) n, count(*) filter (where t.sucesso) s from tentativa t join b on b.id = t.ordem_id
            where t.fonte = 'BI' and t.numero >= 2 group by 1 order by 1""", p))
            pot.add(Map.of("tentativa", n(x.get("k")), "chegaram", n(x.get("n")), "coletadas", n(x.get("s")),
                    "coletaram", pct(n(x.get("s")), n(x.get("n")))));
        m.put("potencial", pot);
        m.put("aviso", "É o que a base mostra sobre o passado. Não prova que um passo causa mais coleta que outro. Para confirmar, a ação sai em piloto.");
        m.put("campos", List.of("CANAL_RETENCAO", "DATA_VIS2", "EMPRESA_VIS1", "EMPRESA_VIS2", "QTDE_TOT_VISITA", "QTDE_CONTATO_CLIENTE", "COLETADO"));
        return m;
    }

    // ------------------------------------------------------------------------------------------------ 5.4 Funeral

    private void funeral(Map<String, Object> m, FiltroSql f) {
        int nv = repo.parametro("REGUA_N_VISITAS", 3), np = repo.parametro("REGUA_N_PARCEIROS", 2);
        var fx = jdbc.queryForList("""
            select o.faixa_idade k, count(*) n, count(*) filter (where o.idade_meses in (6, 12, 24)) mudam %s
            where %s and not o.coletado group by 1""".formatted(FROM, f.where()), f.params());
        var fases = new ArrayList<Map<String, Object>>();
        for (String k : List.of("0-6", "7-12", "13-24", "25+")) {
            var row = fx.stream().filter(x -> k.equals(x.get("k"))).findFirst().orElse(Map.of());
            Map<String, Object> x = new LinkedHashMap<>();
            x.put("faixa", k);
            x.put("nome", Rotulos.fase(k));
            x.put("abertas", n(row.get("n")));
            x.put("mudam", "25+".equals(k) ? null : n(row.get("mudam")));
            fases.add(x);
        }
        m.put("fases", fases);
        var r = jdbc.queryForMap("""
            select count(*) n,
                   count(*) filter (where %s) contato,
                   count(*) filter (where not coalesce(o.erro_despacho_pendente, false)) sem_erro,
                   count(*) filter (where coalesce(o.p15_grupo, '') <> 'DIVERGENCIA') sem_div,
                   count(*) filter (where coalesce(o.qtde_tot_visita, 0) >= :p_nv) visitas,
                   count(*) filter (where coalesce(o.parceiros_distintos, 0) >= :p_np) parceiros,
                   count(*) filter (where o.p15_grupo = 'COMPLETO') completo, count(*) filter (where o.p15_grupo = 'INCOMPLETO') incompleto,
                   count(*) filter (where o.p15_grupo = 'DIVERGENCIA') divergencia
            %s where %s and o.p15_grupo is not null""".formatted(Recortes.CONTATO, FROM, f.where()),
                f.params().addValue("p_nv", nv).addValue("p_np", np));
        m.put("baixa", n(r.get("n")));
        m.put("checklist", List.of(
                num("CONTATO", "Teve contato com o cliente", n(r.get("contato")), null),
                num("ERRO", "Sem erro de despacho pendente", n(r.get("sem_erro")), null),
                num("DIVERGENCIA", "Sem divergência com a Aura", n(r.get("sem_div")), null),
                num("VISITAS", nv + " visitas ou mais", n(r.get("visitas")), "parâmetro em Regras e parâmetros"),
                num("PARCEIROS", np + " parceiros ou mais", n(r.get("parceiros")), "parâmetro em Regras e parâmetros")));
        var faltas = new ArrayList<Map<String, Object>>();
        for (var x : jdbc.queryForList("""
            select i, count(*) n %s cross join unnest(o.p15_itens) i where %s and o.p15_grupo = 'INCOMPLETO' group by 1 order by 2 desc"""
                .formatted(FROM, f.where()), f.params())) {
            String i = (String) x.get("i");
            String rot = switch (i) {
                case "CONTATO" -> "sem contato";
                case "VISITAS" -> "com menos de " + nv + " visitas";
                case "PARCEIROS" -> np == 2 ? "sem segundo parceiro" : "com menos de " + np + " parceiros";
                case "ERRO_DESPACHO" -> "com erro pendente";
                default -> i.toLowerCase(Locale.ROOT);
            };
            faltas.add(Map.of("item", i, "rotulo", rot, "ordens", n(x.get("n"))));
        }
        m.put("grupos", List.of(
                grupo("COMPLETO", "Histórico completo", "sem divergência e com os outros quatro itens atendidos", n(r.get("completo")), List.of()),
                grupo("INCOMPLETO", "Histórico incompleto", "sem divergência e ao menos um item não atendido", n(r.get("incompleto")), faltas),
                grupo("DIVERGENCIA", "Com divergência", "tem registro JA DEVOLVIDO na Aura", n(r.get("divergencia")), List.of())));
        m.put("textos", List.of("O número de visitas e de parceiros é parâmetro preliminar. Quem define é a Vivo, e a tela recalcula.",
                "A ferramenta reúne a evidência. A decisão de baixa é da Vivo, com a Contabilidade."));
        m.put("enriquecimento", List.of("Situação do ativo no SAP", "Itens e quantidades exigidos antes da baixa",
                "Classificação dos parceiros entre regulares e especializados", "Log de eventos de todas as ordens"));
    }

    private static Map<String, Object> grupo(String codigo, String nome, String regra, long ordens, List<Map<String, Object>> faltas) {
        Map<String, Object> x = new LinkedHashMap<>();
        x.put("codigo", codigo);
        x.put("nome", nome);
        x.put("regra", regra);
        x.put("ordens", ordens);
        x.put("faltas", faltas);
        return x;
    }
}
