package br.com.eng.recupera.lote;

import br.com.eng.recupera.base.CargaBaseService;
import br.com.eng.recupera.base.RecusaCarga;
import br.com.eng.recupera.painel.Rotulos;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.sql.Timestamp;
import java.time.format.DateTimeFormatter;
import java.util.*;

/**
 * Acoes registradas (docs/15, secao 5.5) e Destinos (simulado) (secao 8). A acao guarda os numeros das ordens do piloto e
 * do controle; a cada carga posterior ao envio, procura essas ordens na fotografia da carga (carga_ordem) e conta quantas
 * de cada grupo estao coletadas. Ordem que sumiu da carga conta como "nao encontrada", a parte. Sem texto de ganho.
 */
@Service
public class AcaoRegistradaService {
    private static final DateTimeFormatter DIA = DateTimeFormatter.ofPattern("dd/MM/yyyy");
    private final NamedParameterJdbcTemplate jdbc;
    private final CargaBaseService cargas;

    public AcaoRegistradaService(NamedParameterJdbcTemplate jdbc, CargaBaseService cargas) { this.jdbc = jdbc; this.cargas = cargas; }

    private static final String ACOES = """
        select l.id, l.criada_em, l.usuario, l.data_corte, l.piloto, l.texto, l.filtros, l.origem, l.fora_acao_aberta,
               l.encerrada_em, l.encerrada_por, l.ponto_numero, coalesce(l.rotulo, p.nome) situacao, case when l.rotulo is null then p.slug end slug, l.frente, coalesce(l.rotulo, p.acao) sugerido, p.medida,
               t.id tarefa, t.destino, t.protocolo, t.situacao tarefa_situacao, ds.nome tarefa_nome, t.recebida_em, t.aceito,
               t.executado, t.complemento, t.baixa_por, t.baixa_em,
               (select count(*) from acao_lote_ordem ao where ao.acao_lote_id = l.id and coalesce(ao.grupo, 'ACAO') = 'ACAO') recebem,
               (select count(*) from acao_lote_ordem ao where ao.acao_lote_id = l.id and ao.grupo = 'CONTROLE') controle,
               (select count(*) from carga_base b where b.dados_ate > l.data_corte and b.arquivos @> '{ORDEM,EVENTOS,AURA,CERCA}'::text[]) cargas_depois
        from acao_lote l join ponto p on p.numero = l.ponto_numero
          left join destino_tarefa t on t.acao_lote_id = l.id left join destino_situacao ds on ds.codigo = t.situacao
        where %s order by l.criada_em desc, l.id desc""";

    private Map<String, Object> linha(Map<String, Object> r) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("id", r.get("id"));
        m.put("situacao", r.get("situacao"));
        m.put("slug", r.get("slug"));
        m.put("numero", r.get("ponto_numero"));
        m.put("tema", Rotulos.TEMA.get(((Number) r.get("frente")).intValue()));
        m.put("protocolo", r.get("protocolo"));
        m.put("enviadaEm", instante(r.get("criada_em")));
        m.put("dataCorte", r.get("data_corte"));
        m.put("usuario", r.get("usuario"));
        String destino = (String) r.get("destino");
        m.put("destino", destino);
        m.put("destinoRotulo", destino == null ? null : Destino.de(destino).map(d -> d.rotulo).orElse(destino));
        m.put("piloto", r.get("piloto"));
        m.put("recebem", r.get("recebem"));
        m.put("controle", r.get("controle"));
        m.put("cargasDepois", r.get("cargas_depois"));
        String estado, nome;
        if (r.get("encerrada_em") != null) { estado = "ENCERRADA"; nome = "Encerrada"; }
        else if (((Number) r.get("cargas_depois")).longValue() > 0) { estado = "EM_MEDICAO"; nome = "Em medição"; }
        else if (r.get("baixa_em") != null) { estado = "BAIXADA"; nome = "Baixada"; }
        else if ("RECEBIDA".equals(r.get("tarefa_situacao"))) { estado = "RECEBIDA"; nome = "Recebida"; }
        else { estado = "ENVIADA"; nome = "Enviada"; }
        m.put("estado", estado);
        m.put("estadoNome", nome);
        Map<String, Object> t = new LinkedHashMap<>();
        t.put("id", r.get("tarefa"));
        t.put("situacao", r.get("tarefa_situacao"));
        t.put("nome", r.get("tarefa_nome"));
        t.put("recebidaEm", instante(r.get("recebida_em")));
        t.put("aceito", r.get("aceito"));
        t.put("executado", r.get("executado"));
        t.put("complemento", r.get("complemento"));
        t.put("baixaPor", r.get("baixa_por"));
        t.put("baixaEm", instante(r.get("baixa_em")));
        m.put("tarefa", t);
        return m;
    }

    private static Object instante(Object v) { return v instanceof Timestamp t ? t.toInstant() : v; }

    public Map<String, Object> painel() {
        var acoes = jdbc.queryForList(ACOES.formatted("true"), new MapSqlParameterSource()).stream().map(this::linha).toList();
        Map<String, Object> faixa = new LinkedHashMap<>();
        faixa.put("acoes", acoes.size());
        faixa.put("piloto", acoes.stream().mapToLong(a -> ((Number) a.get("recebem")).longValue()).sum());
        faixa.put("controle", acoes.stream().mapToLong(a -> ((Number) a.get("controle")).longValue()).sum());
        faixa.put("cargasDesde", jdbc.queryForObject("""
            select count(*) from carga_base b where b.dados_ate > (select min(data_corte) from acao_lote where ponto_numero is not null)
              and b.arquivos @> '{ORDEM,EVENTOS,AURA,CERCA}'::text[]""",
                new MapSqlParameterSource(), Long.class));
        var partida = new HashSet<>(jdbc.queryForList("select distinct data_corte::text from acao_lote where ponto_numero is not null",
                new MapSqlParameterSource(), String.class));
        var cs = new ArrayList<Map<String, Object>>();
        for (var c : cargas.listar()) {
            var x = new LinkedHashMap<>(c);
            x.put("pontoDePartida", partida.contains(String.valueOf(c.get("dadosAte"))));
            cs.add(x);
        }
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("faixa", faixa);
        m.put("acoes", acoes);
        m.put("cargas", cs);
        m.put("rotulo", EnvioService.ROTULO);
        return m;
    }

    private Map<String, Object> bruta(long id) {
        var l = jdbc.queryForList(ACOES.formatted("l.id = :id"), new MapSqlParameterSource("id", id));
        if (l.isEmpty()) throw new RecusaCarga(HttpStatus.NOT_FOUND, "A ação " + id + " não existe.");
        return l.get(0);
    }

    /** Uma leitura por carga posterior ao envio: coletadas entre as ordens em aberto no envio, por grupo. */
    private List<Map<String, Object>> curva(long id) {
        var r = jdbc.queryForList("""
            select b.dados_ate, coalesce(ao.grupo, 'ACAO') grupo, count(*) ordens,
                   count(*) filter (where not coalesce(ao.coletado_no_lote, false)) abertas,
                   count(*) filter (where not coalesce(ao.coletado_no_lote, false) and co.coletado) coletadas,
                   count(*) filter (where co.ordem is null) nao_encontradas
            from acao_lote l join carga_base b on b.dados_ate > l.data_corte and b.arquivos @> '{ORDEM,EVENTOS,AURA,CERCA}'::text[]
              join acao_lote_ordem ao on ao.acao_lote_id = l.id
              left join carga_ordem co on co.carga_base_id = b.id and co.ordem = ao.ordem
            where l.id = :id group by 1, 2 order by 1""", new MapSqlParameterSource("id", id));
        var porData = new TreeMap<String, Map<String, Object>>();
        for (var x : r) {
            var p = porData.computeIfAbsent(String.valueOf(x.get("dados_ate")), k -> {
                Map<String, Object> y = new LinkedHashMap<>();
                y.put("dadosAte", x.get("dados_ate"));
                return y;
            });
            long abertas = n(x.get("abertas")), col = n(x.get("coletadas"));
            Map<String, Object> g = new LinkedHashMap<>();
            g.put("ordens", n(x.get("ordens")));
            g.put("abertas", abertas);
            g.put("coletadas", col);
            g.put("pct", abertas == 0 ? null : Math.round(col * 1000.0 / abertas) / 10.0);
            g.put("naoEncontradas", n(x.get("nao_encontradas")));
            p.put("ACAO".equals(x.get("grupo")) ? "piloto" : "controle", g);
        }
        return new ArrayList<>(porData.values());
    }

    private static long n(Object o) { return o == null ? 0 : ((Number) o).longValue(); }

    public Map<String, Object> detalhe(long id) {
        var r = bruta(id);
        var m = linha(r);
        int numero = ((Number) r.get("ponto_numero")).intValue();
        m.put("sugerido", r.get("sugerido"));
        m.put("medida", EnvioService.medida(numero, Boolean.TRUE.equals(r.get("piloto"))));
        m.put("medidaSituacao", r.get("medida"));
        m.put("texto", r.get("texto"));
        m.put("filtros", r.get("filtros"));
        m.put("origem", r.get("origem"));
        m.put("fora", r.get("fora_acao_aberta"));
        m.put("encerradaEm", instante(r.get("encerrada_em")));
        m.put("encerradaPor", r.get("encerrada_por"));
        var curva = curva(id);
        m.put("curva", curva);
        Map<String, Object> ultima = curva.isEmpty() ? null : curva.get(curva.size() - 1);
        m.put("ultima", ultima);
        Double dif = null;
        if (ultima != null && ultima.get("piloto") instanceof Map<?, ?> p && ultima.get("controle") instanceof Map<?, ?> c
                && p.get("pct") != null && c.get("pct") != null)
            dif = Math.round((((Double) p.get("pct")) - ((Double) c.get("pct"))) * 10) / 10.0;
        m.put("diferenca", dif);
        m.put("rotulo", EnvioService.ROTULO);
        return m;
    }

    @Transactional
    public Map<String, Object> encerrar(long id, String usuario) {
        bruta(id);
        jdbc.update("update acao_lote set encerrada_em = coalesce(encerrada_em, now()), encerrada_por = coalesce(encerrada_por, :u) where id = :id",
                new MapSqlParameterSource("id", id).addValue("u", usuario));
        return detalhe(id);
    }

    /** CSV da acao: uma linha por ordem, com o grupo e a situacao em cada carga posterior. */
    public List<Map<String, Object>> csv(long id) {
        var a = bruta(id);
        var datas = jdbc.queryForList("select id, dados_ate from carga_base b where dados_ate > :d and b.arquivos @> '{ORDEM,EVENTOS,AURA,CERCA}'::text[] order by dados_ate",
                new MapSqlParameterSource("d", a.get("data_corte")));
        var col = new HashMap<String, Map<Long, Boolean>>();
        jdbc.query("""
            select ao.ordem, co.carga_base_id, co.coletado from acao_lote_ordem ao
            join carga_ordem co on co.ordem = ao.ordem join carga_base b on b.id = co.carga_base_id and b.dados_ate > :d and b.arquivos @> '{ORDEM,EVENTOS,AURA,CERCA}'::text[]
            where ao.acao_lote_id = :id""", new MapSqlParameterSource("id", id).addValue("d", a.get("data_corte")),
                rs -> { col.computeIfAbsent(rs.getString(1), k -> new HashMap<>()).put(rs.getLong(2), rs.getBoolean(3)); });
        var out = new ArrayList<Map<String, Object>>();
        for (var o : jdbc.queryForList("select ordem, grupo, coletado_no_lote from acao_lote_ordem where acao_lote_id = :id order by grupo nulls first, ordem",
                new MapSqlParameterSource("id", id))) {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("protocolo", a.get("protocolo"));
            m.put("situacao", a.get("situacao"));
            m.put("enviada_em", instante(a.get("criada_em")));
            m.put("destino", a.get("destino"));
            m.put("ordem", o.get("ordem"));
            String g = (String) o.get("grupo");
            m.put("grupo", g == null ? "sem controle" : "ACAO".equals(g) ? "piloto" : "controle");
            m.put("foi_ao_destino", "CONTROLE".equals(g) ? "nao" : "sim");
            m.put("coletada_no_envio", Boolean.TRUE.equals(o.get("coletado_no_lote")) ? "sim" : "nao");
            for (var d : datas) {
                Boolean c = col.getOrDefault((String) o.get("ordem"), Map.of()).get(((Number) d.get("id")).longValue());
                m.put("coletada_em_" + ((java.sql.Date) d.get("dados_ate")).toLocalDate().format(DIA),
                        c == null ? "nao encontrada" : c ? "sim" : "nao");
            }
            m.put("tarefa", a.get("tarefa_nome"));
            m.put("integracao", EnvioService.ROTULO);
            out.add(m);
        }
        return out;
    }

    public String protocolo(long id) { return (String) bruta(id).get("protocolo"); }

    // ------------------------------------------------------------------------------------------------ destinos

    public Map<String, Object> destinos(String destino) {
        Destino d = destino == null ? Destino.AURA : Destino.de(destino).orElse(Destino.AURA);
        var cont = new HashMap<String, Map<String, Object>>();
        for (var r : jdbc.queryForList("""
            select t.destino, count(*) n, count(*) filter (where t.baixa_em is null) aguardando from destino_tarefa t group by 1""",
                new MapSqlParameterSource())) cont.put((String) r.get("destino"), r);
        var abas = new ArrayList<Map<String, Object>>();
        for (Destino x : Destino.values()) {
            var c = cont.get(x.name());
            abas.add(Map.of("codigo", x.name(), "rotulo", x.rotulo, "tarefas", c == null ? 0L : n(c.get("n")),
                    "aguardando", c == null ? 0L : n(c.get("aguardando"))));
        }
        var tarefas = new ArrayList<Map<String, Object>>();
        for (var r : jdbc.queryForList(ACOES.formatted("t.destino = :d"), new MapSqlParameterSource("d", d.name()))) {
            var m = linha(r);
            m.put("sugerido", r.get("sugerido"));
            m.put("texto", r.get("texto"));
            tarefas.add(m);
        }
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("destino", d.name());
        m.put("abas", abas);
        m.put("tarefas", tarefas);
        m.put("situacoes", jdbc.queryForList("select codigo, nome, baixa from destino_situacao order by posicao", new MapSqlParameterSource()));
        m.put("rotulo", EnvioService.ROTULO);
        return m;
    }

    public record Baixa(Boolean aceito, Boolean executado, String complemento) {}

    /** A baixa registra o que a area respondeu. Nao altera a base: a carga seguinte diz se houve coleta. */
    @Transactional
    public Map<String, Object> baixa(long tarefa, Baixa b, String usuario) {
        if (b.aceito() == null) throw new IllegalArgumentException("Informe se a tarefa foi aceita.");
        boolean exec = Boolean.TRUE.equals(b.executado());
        if (!b.aceito() && exec) throw new IllegalArgumentException("Tarefa recusada não pode estar executada.");
        String comp = b.complemento() == null ? null : b.complemento().strip();
        if (comp != null && comp.length() > 4000) throw new IllegalArgumentException("O complemento passa de 4 mil caracteres.");
        String sit = !b.aceito() ? "RECUSADA" : exec ? "EXECUTADA" : "ACEITA";
        int n = jdbc.update("""
            update destino_tarefa set situacao = :s, aceito = :a, executado = :e, complemento = :c, baixa_por = :u, baixa_em = now(),
                   recebida_em = coalesce(recebida_em, criada_em) where id = :id""",
                new MapSqlParameterSource("id", tarefa).addValue("s", sit).addValue("a", b.aceito()).addValue("e", exec)
                        .addValue("c", comp == null || comp.isEmpty() ? null : comp).addValue("u", usuario));
        if (n == 0) throw new RecusaCarga(HttpStatus.NOT_FOUND, "A tarefa " + tarefa + " não existe.");
        var l = jdbc.queryForList(ACOES.formatted("t.id = :id"), new MapSqlParameterSource("id", tarefa));
        return linha(l.get(0));
    }
}
