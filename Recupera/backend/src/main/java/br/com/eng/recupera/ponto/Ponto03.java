package br.com.eng.recupera.ponto;

import br.com.eng.recupera.filtro.FiltroSql;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

import static br.com.eng.recupera.ponto.Quadro.pct;

/**
 * Ponto 3 | Nasceu sem agendamento: dias entre a desconexao e o primeiro contato (disparo da Aura ou evento de jornada),
 * nas faixas de P3_FAIXAS_DIAS, com a coleta de cada faixa. A populacao padrao da analise sao os inadimplentes (a
 * desconexao involuntaria nunca nasce agendada); todas as ordens aparecem no quadro ao lado, para nenhum filtro ficar
 * escondido. A base nao traz o canal da desconexao (URA, App, call center, loja).
 */
@Component
public class Ponto03 implements AnalisePonto {
    private final NamedParameterJdbcTemplate jdbc;
    private final PontoRepository pontos;

    public Ponto03(NamedParameterJdbcTemplate jdbc, PontoRepository pontos) { this.jdbc = jdbc; this.pontos = pontos; }

    @Override public int numero() { return 3; }

    @Override public String fonte() { return "ordem (primeiro_contato_em: contato_aura, evento)"; }

    /** Limites superiores das faixas ("3,9": 0 a 3, 4 a 9, 10 ou mais). Texto fora do formato volta ao padrao. */
    List<Integer> limites() {
        var v = jdbc.queryForList("select valor_texto from parametro where chave = 'P3_FAIXAS_DIAS' and escopo = 'GLOBAL'",
                new MapSqlParameterSource(), String.class);
        var r = new ArrayList<Integer>();
        try {
            if (!v.isEmpty() && v.get(0) != null) for (String s : v.get(0).split(",")) r.add(Integer.parseInt(s.strip()));
        } catch (NumberFormatException e) { r.clear(); }
        if (r.isEmpty()) r.addAll(List.of(3, 9));
        return r;
    }

    /** Rotulos das faixas na ordem: "0 a 3 dias", "4 a 9 dias", "10 dias ou mais". */
    List<String> rotulos(List<Integer> lim) {
        var r = new ArrayList<String>();
        int de = 0;
        for (int l : lim) { r.add(de == l ? l + (l == 1 ? " dia" : " dias") : de + " a " + l + " dias"); de = l + 1; }
        r.add(de + " dias ou mais");
        return r;
    }

    /** Faixa da ordem (0, 1, 2...) pelos dias ate o primeiro contato; -1 sem contato registrado. Limites sao inteiros. */
    String faixa(List<Integer> lim) {
        var sb = new StringBuilder("case when o.primeiro_contato_em is null then -1");
        for (int i = 0; i < lim.size(); i++) sb.append(" when o.primeiro_contato_em::date - o.data_desconexao <= ").append(lim.get(i)).append(" then ").append(i);
        return sb.append(" else ").append(lim.size()).append(" end").toString();
    }

    /** Sem nenhum contato registrado, como no F1-01: QTDE_CONTATO_CLIENTE zero, sem disparo da Aura e sem evento de jornada. */
    static final String SEM_CONTATO = """
        coalesce(o.qtde_contato_cliente, 0) = 0 and o.contatos_aura = 0
        and not exists (select 1 from evento e where e.ordem_id = o.id and e.categoria = 'JORNADA' and e.duplicado_de is null)""";

    @Override
    public String regra(Contexto c) {
        var r = rotulos(limites());
        return "Dias entre DATA_DESCONEXAO e o primeiro contato (data de envio da Aura ou evento de jornada), em faixas de P3_FAIXAS_DIAS: "
                + String.join(", ", r) + ". Lista: sem agendamento (SITUACAO_AGENDAMENTO diferente de AGENDADO), sem nenhum contato"
                + " registrado e sem coleta, das que estão há menos tempo sem contato para as mais antigas.";
    }

    /** Por faixa: ordens, coletadas, coletadas na 1a visita, que responderam a Aura. inad: so inadimplentes. */
    public List<Map<String, Object>> porFaixa(Contexto c, boolean inad) {
        var f = FiltroSql.completo(c.filtros(), "o");
        if (inad) f.condicao("o.situacao_cliente = 'INADIMPLENTE'");
        return jdbc.queryForList("""
            select %s k, count(*) n, count(*) filter (where o.coletado) col, count(*) filter (where o.coletada_na = 1) col1,
                   count(*) filter (where exists (select 1 from contato_aura a join de_para_status_aura d on d.texto_origem = a.status_chave
                                                  where a.ordem_id = o.id and d.respondeu)) resp
            from ordem o where %s group by 1 order by 1""".formatted(faixa(limites()), f.where()), f.params());
    }

    static long l(Map<String, Object> m, String k) { return Ponto12.l(m, k); }

    @Override
    public Cartao cartao(Contexto c, long tamanhoLista) {
        var lim = limites();
        var r = porFaixa(c, true);
        var primeira = Ponto12.de(r, "k", 0);
        var ultima = Ponto12.de(r, "k", lim.size());
        var rot = rotulos(lim);
        String nota = "Inadimplentes: coleta de " + Texto.pct(pct(l(primeira, "col"), l(primeira, "n"))) + " com o primeiro contato em "
                + rot.get(0) + ", contra " + Texto.pct(pct(l(ultima, "col"), l(ultima, "n"))) + " em " + rot.get(lim.size()) + ".";
        return new Cartao(tamanhoLista, Texto.plural(tamanhoLista, "ordem", "ordens"), "sem agendamento, sem nenhum contato e sem coleta", nota);
    }

    private Quadro quadro(String id, String titulo, String nota, List<Map<String, Object>> r, List<Integer> lim, int minimo) {
        var rot = rotulos(lim);
        long total = r.stream().mapToLong(m -> l(m, "n")).sum();
        var q = Quadro.de(id, titulo).nota(nota)
                .coluna("ordens", "Ordens", "int").coluna("parte", "Do grupo", "pct").coluna("respondeu", "Respondeu à Aura", "pct")
                .coluna("taxa1", "Coleta na 1ª visita", "pct").coluna("taxa", "Coleta", "pct").barra("taxa", "Coleta");
        for (int k = 0; k <= lim.size(); k++) {
            var m = Ponto12.de(r, "k", k);
            long n = l(m, "n");
            q.linha("f" + k, "Primeiro contato em " + rot.get(k), null, null, k == lim.size() && n > 0, n > 0 && n < minimo,
                    "ordens", n, "parte", pct(n, total), "respondeu", pct(l(m, "resp"), n), "taxa1", pct(l(m, "col1"), n),
                    "taxa", pct(l(m, "col"), n));
        }
        var s = Ponto12.de(r, "k", -1);
        long n = l(s, "n");
        q.linha("sem", "Sem contato registrado", null, null, false, n > 0 && n < minimo, "ordens", n, "parte", pct(n, total),
                "respondeu", null, "taxa1", pct(l(s, "col1"), n), "taxa", pct(l(s, "col"), n));
        return q.criar();
    }

    @Override
    public List<Quadro> quadros(Contexto c) {
        int minimo = pontos.parametro("AMOSTRA_MINIMA", 30);
        var lim = limites();
        return List.of(
                quadro("inadimplentes", "Inadimplentes: coleta pelos dias até o primeiro contato",
                        "População padrão: a desconexão involuntária nunca nasce agendada. Em destaque, a faixa mais tardia.",
                        porFaixa(c, true), lim, minimo),
                quadro("todas", "Todas as ordens do recorte",
                        "Entre os adimplentes, a base não separa URA e App de call center e loja: o canal da desconexão não veio.",
                        porFaixa(c, false), lim, minimo));
    }

    @Override
    public ListaSql lista(Contexto c) {
        var f = FiltroSql.completo(c.filtros(), "o").condicao("not o.coletado")
                .condicao("coalesce(o.situacao_agendamento, '') <> 'AGENDADO'").condicao(SEM_CONTATO.replace('\n', ' '));
        f.params().addValue("p_corte", c.corte());
        return new ListaSql("", f.where(), f.params(), "o.data_desconexao desc, o.potencial desc nulls last",
                "cast(:p_corte as date) - o.data_desconexao p3_dias");
    }

    @Override
    public String motivo(Map<String, Object> l, Contexto c) {
        int d = Texto.n(l, "p3_dias");
        var lim = limites();
        int ultimo = lim.get(lim.size() - 1);
        return "Desconectada há " + d + (d == 1 ? " dia" : " dias") + ", sem agendamento e sem nenhum contato registrado (base por ordem,"
                + " Aura e log de eventos). " + (d > ultimo ? "Já passou da última faixa de P3_FAIXAS_DIAS (" + ultimo + " dias)."
                : "Ainda não passou de " + ultimo + " dias desde a desconexão (limite de P3_FAIXAS_DIAS).");
    }
}
