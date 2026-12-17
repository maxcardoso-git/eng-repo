package br.com.eng.recupera.ponto;

import br.com.eng.recupera.base.BaseService;
import br.com.eng.recupera.importacao.CargaRepository;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;

import java.sql.Timestamp;
import java.util.*;

/**
 * Os quinze pontos (docs/12, secao 5) por uma mesma porta: cartoes dos paineis, analise (T13), lista (T5) e a posicao de
 * uma ordem na lista (anterior e proxima em T6). Ponto sem classe registrada aparece como "em construcao".
 */
@Service
public class PontoService {
    private final Map<Integer, AnalisePonto> pontos = new TreeMap<>();
    private final PontoRepository repo;
    private final NamedParameterJdbcTemplate jdbc;
    private final BaseService base;
    private final CargaRepository cargas;

    public PontoService(List<AnalisePonto> lista, PontoRepository repo, NamedParameterJdbcTemplate jdbc, BaseService base,
                        CargaRepository cargas) {
        lista.forEach(p -> pontos.put(p.numero(), p));
        this.repo = repo; this.jdbc = jdbc; this.base = base; this.cargas = cargas;
    }

    public AnalisePonto analise(int n) { return pontos.get(n); }

    public boolean pronto(int n) { return pontos.containsKey(n); }

    /** Situacoes ativas (docs/15, secao 6), na ordem da tela. */
    public List<Integer> ativos() { return repo.ativos(); }

    public static final String COLUNAS = """
        select o.id, o.ordem_id_bi ordem, o.cluster, o.situacao_cliente, o.idade_meses, o.qtde_tot_visita visitas,
               o.qtde_contato_cliente contatos, coalesce(pf.nome_normalizado, 'SEM PARCEIRO') parceiro_atual, o.potencial,
               o.potencial_tentativa, o.potencial_base, o.potencial_coletadas, o.potencial_fonte, o.perfil""";

    public static String from(AnalisePonto.ListaSql l) {
        return " from ordem o left join parceiro pf on pf.id = o.parceiro_final_id " + l.joins() + " where (" + l.where() + ")";
    }

    /** Parceiro ESPECIALIZADO informado pela Vivo (o preliminar nao conta): sem ele, a situacao que depende do tipo aguarda. */
    public boolean parceirosClassificados() {
        return Boolean.TRUE.equals(jdbc.getJdbcOperations().queryForObject(
                "select exists (select 1 from parceiro where tipo = 'ESPECIALIZADO' and tipo_origem <> 'PRELIMINAR')", Boolean.class));
    }

    public static boolean dependeDoTipoDeParceiro(Map<String, Object> meta) {
        return meta != null && meta.get("dependeDe") instanceof List<?> d && d.contains("PARCEIRO_TIPO");
    }

    /**
     * As situacoes ativas (docs/15, secao 6) com a quantidade nos filtros. A que depende da classificacao dos parceiros
     * fica sem numero ("aguarda") enquanto a Vivo nao informar o especializado; a de parceiros conta destaques, nao ordens.
     */
    public List<Map<String, Object>> situacoes(AnalisePonto.Contexto c) {
        boolean classificados = parceirosClassificados();
        var r = new ArrayList<Map<String, Object>>();
        for (int n : ativos()) {
            var meta = repo.ponto(n);
            AnalisePonto p = pontos.get(n);
            boolean aguarda = !classificados && dependeDoTipoDeParceiro(meta);
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("numero", n);
            m.put("slug", meta.get("slug"));
            m.put("nome", meta.get("nome"));
            m.put("frente", meta.get("frente"));
            m.put("acao", meta.get("acao"));
            m.put("destino", meta.get("destinoRotulo"));
            m.put("aguarda", aguarda ? "aguarda a classificação dos parceiros" : null);
            m.put("contaOrdens", p == null || p.contaOrdens());
            Long ordens = p == null || aguarda || c.corte() == null ? null : contar(p, c);
            m.put("ordens", ordens);
            if (p != null && ordens != null && !p.contaOrdens()) {
                var cartao = p.cartao(c, ordens);
                m.put("valor", cartao.valor());
                m.put("unidade", cartao.unidade());
            }
            r.add(m);
        }
        return r;
    }

    public long contar(AnalisePonto p, AnalisePonto.Contexto c) {
        var l = p.lista(c);
        Long n = jdbc.queryForObject("select count(*)" + from(l), l.params(), Long.class);
        return n == null ? 0 : n;
    }

    public Map<String, Object> cartaoDe(int n, AnalisePonto.Contexto c) {
        var meta = repo.ponto(n);
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("numero", n);
        m.put("nome", meta == null ? null : meta.get("nome"));
        AnalisePonto p = pontos.get(n);
        m.put("pronto", p != null);
        if (p != null && c.corte() != null) {
            long lista = contar(p, c);
            m.put("cartao", p.cartao(c, lista));
            m.put("lista", lista);
        }
        return m;
    }

    public List<Map<String, Object>> cartoes(int frente, AnalisePonto.Contexto c) {
        var r = new ArrayList<Map<String, Object>>();
        for (var p : repo.pontosDaFrente(frente)) r.add(cartaoDe(((Number) p.get("numero")).intValue(), c));
        return r;
    }

    public Map<String, Object> analise(int n, AnalisePonto.Contexto c) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("ponto", repo.ponto(n));
        m.put("parametros", repo.parametros(n));
        m.put("campos", repo.campos(n));
        AnalisePonto p = pontos.get(n);
        m.put("pronto", p != null);
        if (p != null && c.corte() != null) {
            long lista = contar(p, c);
            m.put("cartao", p.cartao(c, lista));
            m.put("lista", lista);
            m.put("quadros", p.quadros(c));
            m.put("aguardando", p.aguardando(c));
            m.put("regra", p.regra(c));
            m.put("fonte", p.fonte());
        }
        m.put("observado", true);   // nenhuma comparacao desta versao e de piloto
        m.put("lotes", repo.lotes(n));
        m.putAll(rodape(c));
        return m;
    }

    public Map<String, Object> rodape(AnalisePonto.Contexto c) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("filtros", c.filtros().comoMapa());
        m.put("dataCorte", c.corte());
        var carga = cargas.ultima();
        m.put("cargaEm", carga == null ? null : carga.get("concluida_em") instanceof Timestamp t ? t.toInstant() : null);
        return m;
    }

    /** Uma pagina da lista, com o motivo de cada ordem. limite <= 0: todas (exportacao). */
    public List<Map<String, Object>> linhas(AnalisePonto p, AnalisePonto.Contexto c, int pagina, int limite) {
        var l = p.lista(c);
        var params = l.params();
        String sql = COLUNAS + (l.extras().isBlank() ? "" : ", " + l.extras()) + from(l) + " order by " + l.ordem() + ", o.ordem_id_bi";
        if (limite > 0) {
            sql += " limit :p_limite offset :p_offset";
            params.addValue("p_limite", limite).addValue("p_offset", (long) pagina * limite);
        }
        var r = new ArrayList<Map<String, Object>>();
        for (var row : jdbc.queryForList(sql, params)) {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("ordem", row.get("ordem"));
            m.put("cluster", row.get("cluster"));
            m.put("situacaoCliente", row.get("situacao_cliente"));
            m.put("idadeMeses", row.get("idade_meses"));
            m.put("visitas", row.get("visitas"));
            m.put("contatos", row.get("contatos"));
            m.put("parceiroAtual", row.get("parceiro_atual"));
            m.put("potencial", row.get("potencial"));
            m.put("perfil", row.get("perfil"));
            m.put("motivo", p.motivo(row, c));
            r.add(m);
        }
        return r;
    }

    /** Mesmas linhas para o CSV: nomes de coluna em minusculas, sem acento. */
    public List<Map<String, Object>> linhasCsv(AnalisePonto p, AnalisePonto.Contexto c) {
        var r = new ArrayList<Map<String, Object>>();
        for (var l : linhas(p, c, 0, 0)) {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("ordem", l.get("ordem"));
            m.put("cluster", l.get("cluster"));
            m.put("situacao_cliente", l.get("situacaoCliente"));
            m.put("idade_meses", l.get("idadeMeses"));
            m.put("visitas", l.get("visitas"));
            m.put("contatos", l.get("contatos"));
            m.put("parceiro_atual", l.get("parceiroAtual"));
            m.put("potencial", l.get("potencial") == null ? null : l.get("potencial").toString().replace('.', ','));
            m.put("perfil", l.get("perfil"));
            m.put("por_que_esta_aqui", l.get("motivo"));
            r.add(m);
        }
        if (r.isEmpty()) {
            Map<String, Object> vazio = new LinkedHashMap<>();
            for (String k : List.of("ordem", "cluster", "situacao_cliente", "idade_meses", "visitas", "contatos", "parceiro_atual",
                    "potencial", "perfil", "por_que_esta_aqui")) vazio.put(k, null);
            return List.of(vazio);
        }
        return r;
    }

    /** Todas as ordens da lista, na ordem do ponto (lote com "todas do filtro", T12). */
    public List<String> ordensDaLista(AnalisePonto p, AnalisePonto.Contexto c) {
        var l = p.lista(c);
        return jdbc.queryForList("select o.ordem_id_bi" + from(l) + " order by " + l.ordem() + ", o.ordem_id_bi", l.params(), String.class);
    }

    /** Quais das ordens informadas estao na lista com os filtros atuais (regra "ordem fora do recorte" do lote). */
    public Set<String> naLista(AnalisePonto p, AnalisePonto.Contexto c, Collection<String> ordens) {
        if (ordens.isEmpty()) return Set.of();
        var l = p.lista(c);
        // array em texto: uma lista de ate 50 mil ordens passaria do limite de parametros do driver
        var params = l.params().addValue("p_ordens", String.join(",", ordens));
        return new HashSet<>(jdbc.queryForList("select o.ordem_id_bi" + from(l)
                + " and o.ordem_id_bi = any(string_to_array(:p_ordens, ','))", params, String.class));
    }

    /** Posicao da ordem na lista do ponto, com a anterior e a proxima (T6). Nulo se a ordem nao esta na lista. */
    public Map<String, Object> posicao(AnalisePonto p, AnalisePonto.Contexto c, String ordem) {
        var l = p.lista(c);
        var params = l.params().addValue("p_ordem", ordem);
        var r = jdbc.queryForList("select * from (select o.ordem_id_bi ordem, row_number() over w posicao, lag(o.ordem_id_bi) over w anterior, "
                + "lead(o.ordem_id_bi) over w proxima, count(*) over () total" + from(l)
                + " window w as (order by " + l.ordem() + ", o.ordem_id_bi)) x where x.ordem = :p_ordem", params);
        return r.isEmpty() ? null : r.get(0);
    }

    /** Em quais pontos prontos a ordem aparece, e por que (lateral de T6). */
    public List<Map<String, Object>> pontosDaOrdem(long ordemId, AnalisePonto.Contexto c) {
        var r = new ArrayList<Map<String, Object>>();
        if (c.corte() == null) return r;
        for (var p : pontos.values()) {
            var l = p.lista(c);
            var params = l.params().addValue("p_ordem_id", ordemId);
            var linhas = jdbc.queryForList(COLUNAS + (l.extras().isBlank() ? "" : ", " + l.extras()) + from(l)
                    + " and o.id = :p_ordem_id limit 1", params);
            if (linhas.isEmpty()) continue;
            var meta = repo.ponto(p.numero());
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("numero", p.numero());
            m.put("nome", meta.get("nome"));
            m.put("frente", meta.get("frente"));
            m.put("motivo", p.motivo(linhas.get(0), c));
            r.add(m);
        }
        return r;
    }

    public String prefixoArquivo() { return BaseService.FICTICIA.equals(base.tipoBase()) ? "recupera_base_ficticia_" : "recupera_"; }
}
