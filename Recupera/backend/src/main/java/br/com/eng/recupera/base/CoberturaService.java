package br.com.eng.recupera.base;

import br.com.eng.recupera.importacao.Layout;
import br.com.eng.recupera.importacao.Normalizador;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * Cobertura dos dados (tela T16): para cada ponto, os campos de origem que ele usa e quanto cada um veio preenchido
 * na ultima carga do arquivo. E a tela usada quando a base real se comporta diferente da ficticia.
 */
@Service
public class CoberturaService {
    private static final int MAX_DISTINTOS = 60;
    private final JdbcTemplate jdbc;

    public CoberturaService(JdbcTemplate jdbc) { this.jdbc = jdbc; }

    public void gravar(long cargaId, Layout layout, int total, Map<String, Integer> preenchidos) {
        List<Object[]> linhas = new ArrayList<>();
        preenchidos.forEach((campo, n) -> linhas.add(new Object[]{cargaId, layout.name(), campo, total, n}));
        jdbc.batchUpdate("insert into cobertura_campo (carga_id, arquivo, campo, total, preenchidos) values (?,?,?,?,?) "
                + "on conflict (carga_id, campo) do update set total = excluded.total, preenchidos = excluded.preenchidos", linhas);
    }

    /** Ultima carga concluida de cada arquivo (ORDEM, EVENTOS, AURA, CERCA) -> id. */
    private Map<String, Long> ultimas() {
        Map<String, Long> m = new HashMap<>();
        jdbc.query("select distinct on (tipo) tipo, id from carga where concluida_em is not null order by tipo, concluida_em desc", rs -> {
            Layout l = Layout.doTipoCarga(rs.getString(1));
            if (l != null) m.put(l.name(), rs.getLong(2));
        });
        return m;
    }

    public Map<String, Object> porPonto() {
        Map<String, Long> ultimas = ultimas();
        Map<String, Map<String, int[]>> cobertura = new HashMap<>();   // arquivo -> campo -> [total, preenchidos]
        for (var e : ultimas.entrySet()) {
            Map<String, int[]> campos = new HashMap<>();
            jdbc.query("select campo, total, preenchidos from cobertura_campo where carga_id = ?",
                    rs -> { campos.put(rs.getString(1), new int[]{rs.getInt(2), rs.getInt(3)}); }, e.getValue());
            cobertura.put(e.getKey(), campos);
        }

        Map<Integer, List<Map<String, Object>>> camposPorPonto = new LinkedHashMap<>();
        jdbc.query("select ponto_numero, arquivo, campo from ponto_campo order by ponto_numero, posicao", rs -> {
            String arquivo = rs.getString(2), campo = rs.getString(3);
            Map<String, Object> c = new LinkedHashMap<>();
            c.put("arquivo", arquivo);
            c.put("rotuloArquivo", Layout.valueOf(arquivo).rotulo());
            c.put("campo", campo);
            Map<String, int[]> doArquivo = cobertura.get(arquivo);
            int[] v = doArquivo == null ? null : doArquivo.get(campo);
            if (doArquivo == null) {
                c.put("situacao", "NAO_CARREGADO");
            } else if (v == null) {
                c.put("situacao", "AUSENTE");
            } else {
                c.put("total", v[0]);
                c.put("preenchidos", v[1]);
                c.put("percentual", v[0] == 0 ? 0 : Math.round(v[1] * 1000.0 / v[0]) / 10.0);
                c.put("situacao", v[1] == 0 ? "VAZIO" : "PREENCHIDO");
            }
            camposPorPonto.computeIfAbsent(rs.getInt(1), k -> new ArrayList<>()).add(c);
        });

        // tipo do parceiro nao vem na base: sem especializado classificado (pela Vivo), a situacao aguarda definicao (docs/15, secao 11)
        boolean classificados = Boolean.TRUE.equals(jdbc.queryForObject(
                "select exists (select 1 from parceiro where tipo = 'ESPECIALIZADO' and tipo_origem <> 'PRELIMINAR')", Boolean.class));
        List<Map<String, Object>> pontos = new ArrayList<>();
        jdbc.query("select numero, frente, nome, faltas, depende_de, slug from ponto where ativo order by posicao", rs -> {
            int n = rs.getInt(1);
            List<Map<String, Object>> campos = camposPorPonto.getOrDefault(n, List.of());
            long ok = campos.stream().filter(c -> "PREENCHIDO".equals(c.get("situacao"))).count();
            boolean dependeTipo = List.of((String[]) rs.getArray(5).getArray()).contains("PARCEIRO_TIPO");
            Map<String, Object> p = new LinkedHashMap<>();
            p.put("numero", n);
            p.put("slug", rs.getString(6));
            p.put("frente", rs.getInt(2));
            p.put("nome", rs.getString(3));
            p.put("situacao", dependeTipo && !classificados ? "AGUARDA_VIVO"
                    : ok == campos.size() ? "COMPLETO" : ok == 0 ? "NAO_ESTA_NA_BASE" : "PARCIAL");
            if (dependeTipo && !classificados) p.put("aguarda", "Aguarda definição da Vivo: a classificação dos parceiros em regulares e especializados.");
            p.put("campos", campos);
            p.put("faltas", List.of((String[]) rs.getArray(4).getArray()));
            pontos.add(p);
        });
        Map<String, Object> r = new LinkedHashMap<>();
        r.put("pontos", pontos);
        r.put("arquivosCarregados", ultimas.keySet());
        r.put("fonte", "cobertura_campo, ponto_campo");
        return r;
    }

    /**
     * Valores distintos de um campo na ultima carga, com a marca de quem esta fora do de-para. Campo com dado pessoal
     * ou com valores demais (identificador, data, texto livre) devolve so a contagem.
     */
    public Map<String, Object> campo(String arquivo, String campo) {
        Layout layout;
        try { layout = Layout.valueOf(arquivo); } catch (Exception e) { throw new IllegalArgumentException("Arquivo desconhecido"); }
        if (!layout.colunas().contains(campo)) throw new IllegalArgumentException("Campo fora do layout do arquivo");
        Long cargaId = ultimas().get(layout.name());

        Map<String, Object> r = new LinkedHashMap<>();
        r.put("arquivo", layout.name());
        r.put("rotuloArquivo", layout.rotulo());
        r.put("campo", campo);
        if (cargaId == null) { r.put("situacao", "NAO_CARREGADO"); return r; }
        jdbc.query("select total, preenchidos from cobertura_campo where carga_id = ? and campo = ?", rs -> {
            r.put("total", rs.getInt(1));
            r.put("preenchidos", rs.getInt(2));
        }, cargaId, campo);

        if (layout.pessoal(campo)) { r.put("nota", "Dado pessoal: a aplicação mostra só o preenchimento."); return r; }
        boolean gravado = Boolean.TRUE.equals(jdbc.queryForObject(
                "select exists (select 1 from information_schema.columns where table_name = ? and column_name = ?)",
                Boolean.class, layout.tabelaRaw(), campo));
        if (!gravado) { r.put("nota", "Coluna não gravada pela aplicação."); return r; }

        String col = "\"" + campo.replace("\"", "") + "\"";
        Long distintos = jdbc.queryForObject("select count(distinct " + col + ") from " + layout.tabelaRaw() + " where carga_id = ?",
                Long.class, cargaId);
        r.put("distintos", distintos);
        if (distintos != null && distintos > MAX_DISTINTOS) {
            r.put("nota", "Muitos valores distintos (" + distintos + "): campo de identificação, data ou texto livre.");
            return r;
        }
        Set<String> dePara = dePara(layout, campo);
        List<Map<String, Object>> valores = new ArrayList<>();
        jdbc.query("select " + col + " v, count(*) n from " + layout.tabelaRaw() + " where carga_id = ? group by 1 order by 2 desc",
                rs -> {
                    Map<String, Object> v = new LinkedHashMap<>();
                    String valor = rs.getString(1);
                    v.put("valor", valor);
                    v.put("linhas", rs.getLong(2));
                    if (dePara != null && Normalizador.naoAplicavel(valor) != null) v.put("noDePara", dePara.contains(Normalizador.chave(valor)));
                    valores.add(v);
                }, cargaId);
        r.put("valores", valores);
        if (dePara != null) r.put("dePara", tabelaDePara(layout, campo));
        return r;
    }

    private static String tabelaDePara(Layout layout, String campo) {
        if (layout == Layout.ORDEM && (campo.startsWith("STATUS_COLETA_VIS") || campo.equals("STATUS_ULTIMA_VISITA")))
            return "de_para_resultado_visita";
        if (layout == Layout.AURA && campo.equals("status")) return "de_para_status_aura";
        if (layout == Layout.CERCA && campo.equals("Última Ocorrência")) return "de_para_ocorrencia";
        return null;
    }

    private Set<String> dePara(Layout layout, String campo) {
        String t = tabelaDePara(layout, campo);
        return t == null ? null : new HashSet<>(jdbc.queryForList("select texto_origem from " + t, String.class));
    }
}
