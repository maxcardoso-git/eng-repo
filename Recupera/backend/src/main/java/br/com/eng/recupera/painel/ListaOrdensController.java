package br.com.eng.recupera.painel;

import br.com.eng.recupera.base.BaseService;
import br.com.eng.recupera.base.RecusaCarga;
import br.com.eng.recupera.exportacao.Csv;
import br.com.eng.recupera.filtro.FiltroParams;
import br.com.eng.recupera.filtro.FiltroSql;
import br.com.eng.recupera.ponto.AnalisePonto;
import br.com.eng.recupera.ponto.PontoRepository;
import br.com.eng.recupera.ponto.PontoService;
import br.com.eng.recupera.ponto.Texto;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.util.MultiValueMap;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.nio.charset.StandardCharsets;
import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.util.*;
import java.util.function.Function;

/**
 * Lista de ordens (docs/15, secao 5.6): a mesma tela para todos os cliques. O recorte vem na URL, junto dos filtros:
 * situacao (slug ou numero: a lista do gatilho, com o "Por que esta aqui" dele), quadro e linha (um grupo da Visao geral),
 * aberto=1 (so em aberto). Sem recorte, todas as ordens dos filtros. Colunas comuns, as proprias da situacao, potencial
 * observado e o motivo; ordenacao por qualquer coluna, no servidor, e CSV com as mesmas linhas.
 * GET /api/ordens
 */
@RestController
public class ListaOrdensController {
    private static final DateTimeFormatter DIA = DateTimeFormatter.ofPattern("dd/MM/yyyy");
    private static final String COLUNAS = PontoService.COLUNAS + ", o.data_desconexao, o.cidade, o.uf, o.faixa_idade, o.coletado, "
            + "o.data_coleta, o.status_ultima_visita";
    /** Colunas comuns que ordenam a lista, com a expressao no banco. */
    private static final Map<String, String> ORDENAR = Map.of("ordem", "o.ordem_id_bi", "desconexao", "o.data_desconexao",
            "cidade", "o.cidade", "parceiro", "parceiro_atual", "tipo", "o.situacao_cliente", "fase", "o.idade_meses",
            "potencial", "o.potencial");

    private final NamedParameterJdbcTemplate jdbc;
    private final BaseService base;
    private final PontoService pontos;
    private final PontoRepository repo;

    public ListaOrdensController(NamedParameterJdbcTemplate jdbc, BaseService base, PontoService pontos, PontoRepository repo) {
        this.jdbc = jdbc; this.base = base; this.pontos = pontos; this.repo = repo;
    }

    /** O que define a lista: titulo, de onde veio, o SQL, as colunas proprias e como escrever o motivo. */
    private record Recorte(String titulo, String slug, Map<String, Object> origem, Map<String, Object> situacao, String aguarda,
                           AnalisePonto.ListaSql sql, List<AnalisePonto.Coluna> colunas, Function<Map<String, Object>, String> motivo,
                           String regra, String fonte, List<String> campos, String ordenacaoPadrao) {}

    @GetMapping("/api/ordens")
    public ResponseEntity<?> lista(@RequestParam MultiValueMap<String, String> q,
                                   @RequestParam(defaultValue = "json") String formato,
                                   @RequestParam(defaultValue = "0") int pagina,
                                   @RequestParam(defaultValue = "25") int limite,
                                   @RequestParam(required = false) String ordenar,
                                   @RequestParam(required = false) String direcao) {
        LocalDate corte = base.dataCorte();
        if (corte == null || !base.temOrdens()) throw new RecusaCarga(HttpStatus.CONFLICT, "Nenhuma base carregada.");
        var c = new AnalisePonto.Contexto(FiltroParams.de(q), q, corte);
        Recorte r = recorte(q, c);

        String ordem = ordenacao(r, ordenar, direcao);
        if ("csv".equals(formato)) {
            String nome = pontos.prefixoArquivo() + "lista_" + r.slug() + "_" + corte + ".csv";
            return ResponseEntity.ok().header(HttpHeaders.CONTENT_DISPOSITION, "attachment; filename=\"" + nome + "\"")
                    .contentType(new MediaType("text", "csv", StandardCharsets.UTF_8)).body(Csv.de(csv(r, c, ordem)));
        }

        int lim = Math.max(1, Math.min(limite, 200)), pag = Math.max(0, pagina);
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("titulo", r.titulo());
        m.put("origem", r.origem());
        m.put("situacao", r.situacao());
        m.put("aguarda", r.aguarda());
        m.put("recorte", recorteDaUrl(q));
        m.put("colunas", r.colunas());
        if (r.aguarda() != null) {
            m.put("total", 0);
            m.put("resumo", List.of());
            m.put("linhas", List.of());
        } else {
            var resumo = resumo(r);
            m.put("total", resumo.get(0).get("valor"));
            m.put("resumo", resumo);
            m.put("linhas", linhas(r, c, ordem, pag, lim));
        }
        m.put("pagina", pag);
        m.put("limite", lim);
        m.put("ordenar", ordenar);
        m.put("direcao", "desc".equals(direcao) ? "desc" : "asc");
        m.put("ordenacaoPadrao", r.ordenacaoPadrao());
        m.put("regra", r.regra());
        m.put("campos", r.campos());
        m.put("fonte", r.fonte());
        m.putAll(pontos.rodape(c));
        return ResponseEntity.ok(m);
    }

    private static Map<String, String> recorteDaUrl(MultiValueMap<String, String> q) {
        Map<String, String> m = new LinkedHashMap<>();
        for (String k : List.of("situacao", "quadro", "linha", "aberto", "acao", "grupo")) if (q.getFirst(k) != null) m.put(k, q.getFirst(k));
        return m;
    }

    private Recorte recorte(MultiValueMap<String, String> q, AnalisePonto.Contexto c) {
        String situacao = q.getFirst("situacao");
        if (situacao != null && !situacao.isBlank()) return daSituacao(situacao, c);

        var f = FiltroSql.completo(c.filtros(), "o");
        var conds = new ArrayList<String>(List.of(f.where()));
        var params = f.params();
        String quadro = q.getFirst("quadro"), linha = q.getFirst("linha");
        boolean aberto = "1".equals(q.getFirst("aberto"));
        String titulo, slug, regra;
        Map<String, Object> origem = new LinkedHashMap<>();
        origem.put("tema", "Visão geral");
        origem.put("destino", "/");
        String acao = q.getFirst("acao");
        if (acao != null && !acao.isBlank()) {
            long id;
            try { id = Long.parseLong(acao); } catch (NumberFormatException e) { throw new RecusaCarga(HttpStatus.BAD_REQUEST, "Ação inválida."); }
            var a = jdbc.queryForList("""
                select l.id, l.criada_em, p.nome, t.protocolo from acao_lote l join ponto p on p.numero = l.ponto_numero
                left join destino_tarefa t on t.acao_lote_id = l.id where l.id = :id""", Map.of("id", id));
            if (a.isEmpty()) throw new RecusaCarga(HttpStatus.NOT_FOUND, "A ação " + id + " não existe.");
            String g = q.getFirst("grupo");
            String cond = "controle".equals(g) ? " and ao.grupo = 'CONTROLE'" : "piloto".equals(g) ? " and coalesce(ao.grupo, 'ACAO') = 'ACAO'" : "";
            conds.add("exists (select 1 from acao_lote_ordem ao where ao.acao_lote_id = :p_acao and ao.ordem = o.ordem_id_bi" + cond + ")");
            params.addValue("p_acao", id);
            String nomeGrupo = "controle".equals(g) ? "grupo de controle" : "piloto".equals(g) ? "piloto" : "todas as ordens";
            titulo = a.get(0).get("nome") + ", " + nomeGrupo;
            slug = "acao_" + id + (g == null ? "" : "_" + g);
            origem.put("tema", "Ações registradas");
            origem.put("destino", "/acoes");
            origem.put("bloco", a.get(0).get("protocolo") == null ? "Ações" : (String) a.get(0).get("protocolo"));
            regra = "Ordens da ação " + (a.get(0).get("protocolo") == null ? id : a.get(0).get("protocolo")) + ", " + nomeGrupo
                    + ". Ordens que não estão na carga em uso não aparecem na lista.";
        } else if ("carga".equals(quadro)) {
            var cargas = jdbc.queryForList("select id, dados_ate from carga_base order by dados_ate desc, id desc limit 2", Map.of());
            if (cargas.size() < 2) throw new RecusaCarga(HttpStatus.NOT_FOUND, "Há uma carga só: não há ordens novas para comparar.");
            conds.add("not exists (select 1 from carga_ordem a where a.carga_base_id = :p_anterior and a.ordem = o.ordem_id_bi)");
            params.addValue("p_anterior", cargas.get(1).get("id"));
            titulo = "Ordens novas desde a carga de " + dia(cargas.get(1).get("dados_ate"));
            slug = "novas";
            origem.put("bloco", "Resumo da carga");
            regra = "Ordens da carga em uso que não estavam na carga anterior (fotografia por ordem).";
        } else if (Recortes.de(quadro, linha) != null) {
            var rt = Recortes.de(quadro, linha);
            conds.add(rt[4]);
            titulo = rt[3];
            slug = quadro + "_" + linha.toLowerCase(Locale.ROOT);
            origem.put("tema", rt[0]);
            origem.put("destino", rt[1]);
            origem.put("bloco", rt[2]);
            regra = rt[2] + ": " + titulo + ".";
        } else if ("sugestao".equals(quadro) && linha != null) {
            var h = jdbc.queryForList("select campo_a, valor_a, campo_b, valor_b, frase from hipotese_gatilho where id = :id",
                    Map.of("id", Long.parseLong(linha.replaceAll("\\D", "0"))));
            if (h.isEmpty()) throw new RecusaCarga(HttpStatus.NOT_FOUND, "Sugestão não encontrada.");
            var x = h.get(0);
            conds.add(br.com.eng.recupera.agente.IaService.expressao((String) x.get("campo_a")) + " = :p_va and "
                    + br.com.eng.recupera.agente.IaService.expressao((String) x.get("campo_b")) + " = :p_vb");
            params.addValue("p_va", x.get("valor_a")).addValue("p_vb", x.get("valor_b"));
            titulo = (String) x.get("frase");
            slug = "sugestao_" + linha;
            origem.put("tema", "Sugestões da IA");
            origem.put("destino", "/");
            origem.put("bloco", "Sugestões da IA para avaliar");
            regra = "Grupo calculado pela ferramenta: " + x.get("frase");
        } else if ("comportamento".equals(quadro) && linha != null) {
            var nome = jdbc.queryForList("select nome from comportamento where codigo = :c", Map.of("c", linha), String.class);
            if (nome.isEmpty()) throw new RecusaCarga(HttpStatus.NOT_FOUND, "Comportamento não encontrado.");
            conds.add("o.comportamento = :p_linha");
            params.addValue("p_linha", linha);
            titulo = nome.get(0);
            slug = "comportamento_" + linha.toLowerCase(Locale.ROOT);
            origem.put("tema", "Clusterização");
            origem.put("destino", "/f2");
            origem.put("bloco", "Comportamento");
            regra = "Comportamento na primeira tentativa: " + titulo + ".";
        } else if (quadro != null && !quadro.isBlank()) {
            String expr = VisaoGeralController.expressao(quadro);
            if (expr == null || linha == null) throw new RecusaCarga(HttpStatus.BAD_REQUEST, "Recorte desconhecido: " + quadro + ".");
            conds.add(expr + " = :p_linha");
            params.addValue("p_linha", linha);
            titulo = VisaoGeralController.rotuloLinha(quadro, linha);
            slug = quadro + "_" + linha.toLowerCase(Locale.ROOT).replaceAll("[^a-z0-9]+", "_");
            origem.put("bloco", VisaoGeralController.tituloQuadro(quadro));
            regra = VisaoGeralController.tituloQuadro(quadro) + ": " + titulo + ".";
        } else {
            titulo = aberto ? "Ordens em aberto" : "Ordens da base";
            slug = aberto ? "em_aberto" : "ordens";
            regra = "Ordens da base nos filtros da barra.";
        }
        if (aberto) {
            conds.add("not o.coletado");
            if (quadro != null && !quadro.isBlank()) titulo += ", em aberto";
            regra += " Só as em aberto (COLETADO = NÃO).";
        }
        var sql = new AnalisePonto.ListaSql("", String.join(" and ", conds), params, "o.data_desconexao", "");
        return new Recorte(titulo, slug, origem, null, null, sql, List.of(), ListaOrdensController::motivoGeral, regra, "ordem",
                List.of("ORDEM DESCONEXÃO", "DATA_DESCONEXAO", "CIDADE", "UF", "PARCEIRO_FINAL", "SITUACAO_CLIENTE", "COLETADO",
                        "QTDE_TOT_VISITA", "STATUS_ULTIMA_VISITA"), "da mais antiga para a mais recente");
    }

    private Recorte daSituacao(String slugOuNumero, AnalisePonto.Contexto c) {
        Integer n = repo.numeroDe(slugOuNumero);
        if (n == null) throw new RecusaCarga(HttpStatus.NOT_FOUND, "Situação não encontrada: " + slugOuNumero + ".");
        AnalisePonto p = pontos.analise(n);
        var meta = repo.ponto(n);
        if (p == null) throw new RecusaCarga(HttpStatus.NOT_FOUND, "A lista de \"" + meta.get("nome") + "\" ainda está em construção.");
        int frente = ((Number) meta.get("frente")).intValue();
        Map<String, Object> origem = new LinkedHashMap<>();
        origem.put("tema", Rotulos.TEMA.get(frente));
        origem.put("destino", "/f" + frente);
        origem.put("bloco", "Gatilhos");
        Map<String, Object> sit = new LinkedHashMap<>(meta);
        String aguarda = !pontos.parceirosClassificados() && PontoService.dependeDoTipoDeParceiro(meta)
                ? "Esta situação aguarda a classificação dos parceiros pela Vivo (regular ou especializado). Sem ela, não há lista."
                : null;
        return new Recorte((String) meta.get("nome"), (String) meta.get("slug"), origem, sit, aguarda, p.lista(c), p.colunas(),
                row -> p.motivo(row, c), p.regra(c), p.fonte(), repo.campos(n), "a ordem da situação");
    }

    /** ORDER BY: a coluna pedida (comum ou propria da situacao), com a ordem do recorte depois, para desempate. */
    private static String ordenacao(Recorte r, String ordenar, String direcao) {
        String padrao = r.sql().ordem() + ", o.ordem_id_bi";
        if (ordenar == null || ordenar.isBlank()) return padrao;
        String expr = ORDENAR.get(ordenar);
        if (expr == null && r.colunas().stream().anyMatch(x -> x.chave().equals(ordenar))) expr = ordenar;
        if (expr == null) throw new RecusaCarga(HttpStatus.BAD_REQUEST, "Não dá para ordenar por " + ordenar + ".");
        return expr + ("desc".equals(direcao) ? " desc" : " asc") + " nulls last, " + padrao;
    }

    private String select(Recorte r) {
        return COLUNAS + (r.sql().extras().isBlank() ? "" : ", " + r.sql().extras()) + PontoService.from(r.sql());
    }

    private List<Map<String, Object>> linhas(Recorte r, AnalisePonto.Contexto c, String ordem, int pagina, int limite) {
        var params = r.sql().params();
        String sql = select(r) + " order by " + ordem;
        if (limite > 0) {
            sql += " limit :p_limite offset :p_offset";
            params.addValue("p_limite", limite).addValue("p_offset", (long) pagina * limite);
        }
        var out = new ArrayList<Map<String, Object>>();
        for (var row : jdbc.queryForList(sql, params)) {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("ordem", row.get("ordem"));
            m.put("desconexao", row.get("data_desconexao"));
            m.put("cidade", Rotulos.nome((String) row.get("cidade")));
            m.put("uf", row.get("uf"));
            m.put("parceiroAtual", Rotulos.nome((String) row.get("parceiro_atual")));
            m.put("tipo", Rotulos.tipo((String) row.get("situacao_cliente")));
            m.put("fase", Rotulos.fase((String) row.get("faixa_idade")));
            m.put("faixa", row.get("faixa_idade"));
            m.put("idadeMeses", row.get("idade_meses"));
            m.put("coletado", row.get("coletado"));
            m.put("potencial", row.get("potencial"));
            m.put("potencialFonte", row.get("potencial_fonte"));
            m.put("potencialTentativa", row.get("potencial_tentativa"));
            Map<String, Object> extras = new LinkedHashMap<>();
            for (var col : r.colunas()) extras.put(col.chave(), row.get(col.chave()));
            m.put("extras", extras);
            m.put("motivo", r.motivo().apply(row));
            out.add(m);
        }
        return out;
    }

    /** Dois ou tres numeros que descrevem a lista; o primeiro e o total. */
    private List<Map<String, Object>> resumo(Recorte r) {
        var x = jdbc.queryForMap("select count(*) total, count(*) filter (where not o.coletado) abertas, "
                + "count(*) filter (where coalesce(o.qtde_tot_visita, 0) = 0) sem_visita, "
                + "count(*) filter (where coalesce(o.qtde_tot_visita, 0) >= 3) tres" + PontoService.from(r.sql()), r.sql().params());
        long total = n(x.get("total")), abertas = n(x.get("abertas"));
        var out = new ArrayList<Map<String, Object>>();
        out.add(numero(total, "ordens na lista"));
        if (total == 0) return out;
        if (abertas != total) out.add(numero(abertas, "em aberto"));
        out.add(numero(n(x.get("sem_visita")), "ainda sem nenhuma visita"));
        if (out.size() < 3) out.add(numero(n(x.get("tres")), "com três visitas ou mais"));
        return out;
    }

    private List<Map<String, Object>> csv(Recorte r, AnalisePonto.Contexto c, String ordem) {
        var out = new ArrayList<Map<String, Object>>();
        var linhas = r.aguarda() != null ? List.<Map<String, Object>>of() : linhas(r, c, ordem, 0, 0);
        for (var l : linhas) {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("ordem", l.get("ordem"));
            m.put("desconexao", l.get("desconexao"));
            m.put("cidade", l.get("cidade"));
            m.put("uf", l.get("uf"));
            m.put("parceiro_atual", l.get("parceiroAtual"));
            m.put("tipo", l.get("tipo"));
            m.put("fase", l.get("fase"));
            @SuppressWarnings("unchecked") var extras = (Map<String, Object>) l.get("extras");
            for (var col : r.colunas()) m.put(col.chave(), extras.get(col.chave()));
            m.put("potencial_observado", potencialTexto(l));
            m.put("por_que_esta_aqui", l.get("motivo"));
            out.add(m);
        }
        if (out.isEmpty()) {
            Map<String, Object> vazio = new LinkedHashMap<>();
            for (String k : List.of("ordem", "desconexao", "cidade", "uf", "parceiro_atual", "tipo", "fase")) vazio.put(k, null);
            for (var col : r.colunas()) vazio.put(col.chave(), null);
            vazio.put("potencial_observado", null);
            vazio.put("por_que_esta_aqui", null);
            out.add(vazio);
        }
        return out;
    }

    /** Potencial como a tela mostra: "31,7", "sem visita", "amostra pequena". */
    static String potencialTexto(Map<String, Object> l) {
        Object fonte = l.get("potencialFonte");
        if ("SEM_VISITA".equals(fonte)) return "sem visita";
        if ("AMOSTRA_PEQUENA".equals(fonte)) return "amostra pequena";
        return l.get("potencial") == null ? null : Texto.pct(l.get("potencial"));
    }

    /** Motivo de uma ordem num recorte da Visao geral: em que pe ela esta, em frase. */
    static String motivoGeral(Map<String, Object> row) {
        if (Boolean.TRUE.equals(row.get("coletado")))
            return "Coletada" + (row.get("data_coleta") == null ? "" : " em " + dia(row.get("data_coleta"))) + ".";
        long meses = n(row.get("idade_meses")), visitas = n(row.get("visitas")), contatos = n(row.get("contatos"));
        String v = visitas == 0 ? "nenhuma visita"
                : visitas + (visitas == 1 ? " visita" : " visitas") + ", última: " + Rotulos.resultado((String) row.get("status_ultima_visita")).toLowerCase();
        String ct = contatos == 0 ? "nenhum contato registrado" : contatos + (contatos == 1 ? " contato registrado" : " contatos registrados");
        return "Em aberto há " + meses + (meses == 1 ? " mês" : " meses") + " desde a desconexão; " + v + "; " + ct + ".";
    }

    private static Map<String, Object> numero(long valor, String rotulo) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("valor", valor);
        m.put("rotulo", rotulo);
        return m;
    }

    private static String dia(Object o) {
        if (o instanceof java.sql.Date d) return d.toLocalDate().format(DIA);
        if (o instanceof LocalDate d) return d.format(DIA);
        return o == null ? "" : o.toString();
    }

    private static long n(Object o) { return o == null ? 0 : ((Number) o).longValue(); }
}
