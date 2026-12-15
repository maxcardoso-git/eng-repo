package br.com.eng.recupera.ponto;

import br.com.eng.recupera.filtro.FiltroSql;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Map;

import static br.com.eng.recupera.ponto.Jornada.*;
import static br.com.eng.recupera.ponto.Quadro.pct;

/**
 * Ponto 1 | Despachado fora do caminho esperado: ordens por jornada percorrida antes da 1a visita e a coleta de cada
 * jornada. A visita sem agendamento e modalidade prevista; o grupo sem agendamento e sem contato e candidato a ruptura,
 * nao ruptura confirmada (falta a jornada prevista por perfil).
 */
@Component
public class Ponto01 implements AnalisePonto {
    private final NamedParameterJdbcTemplate jdbc;
    private final PontoRepository pontos;

    public Ponto01(NamedParameterJdbcTemplate jdbc, PontoRepository pontos) { this.jdbc = jdbc; this.pontos = pontos; }

    @Override public int numero() { return 1; }

    @Override public String fonte() { return "ordem (tentativa, contato_aura, evento)"; }

    @Override
    public String regra(Contexto c) {
        return "Grupo pela SITUACAO_AGENDAMENTO e pelo contato antes da 1ª visita (primeiro disparo da Aura ou evento de jornada em dia"
                + " anterior a DATA_VIS1). Coleta: COLETADO = SIM. Lista: sem agendamento e sem contato antes, ainda sem coleta.";
    }

    private FiltroSql filtro(Contexto c) { return FiltroSql.completo(c.filtros(), "o"); }

    /** Os cinco grupos do recorte, na ordem de GRUPOS. A soma das ordens e o recorte inteiro. */
    public Map<String, Numeros> grupos(Contexto c) { return Jornada.numeros(jdbc, filtro(c), null); }

    @Override
    public Cartao cartao(Contexto c, long tamanhoLista) {
        var g = grupos(c);
        Numeros d = de(g, SURPRESA_SEM), a = de(g, AGENDADA_COM);
        String nota = d.ordens() == 0 ? "Nenhuma ordem sem agendamento e sem contato antes da visita no recorte."
                : "Coleta de " + Texto.pct(d.taxa()) + " nesse grupo, contra " + Texto.pct(a.taxa())
                + " nas agendadas com contato antes. Visita sem agendamento é modalidade prevista.";
        return new Cartao(tamanhoLista, Texto.plural(tamanhoLista, "ordem", "ordens"),
                "sem agendamento e sem contato antes da 1ª visita, ainda sem coleta", nota);
    }

    @Override
    public List<Quadro> quadros(Contexto c) {
        int minimo = pontos.parametro("AMOSTRA_MINIMA", 30);
        var g = grupos(c);
        long total = g.values().stream().mapToLong(Numeros::ordens).sum();
        var q = Quadro.de("jornada", "Jornada percorrida antes da 1ª visita")
                .nota("Os grupos somam as " + Texto.inteiro(total) + " ordens do recorte. Visita sem agendamento é modalidade prevista;"
                        + " sem agendamento e sem contato é candidato a ruptura, não ruptura confirmada.")
                .coluna("ordens", "Ordens", "int").coluna("parte", "Do recorte", "pct").coluna("coletadas", "Coletadas", "int")
                .coluna("taxa", "Coleta", "pct").barra("taxa", "Coleta");
        for (String grupo : GRUPOS) {
            Numeros n = de(g, grupo);
            q.linha(grupo, rotulo(grupo), "grupo", grupo, SURPRESA_SEM.equals(grupo) && n.ordens() > 0, n.ordens() > 0 && n.ordens() < minimo,
                    "ordens", n.ordens(), "parte", pct(n.ordens(), total), "coletadas", n.coletadas(), "taxa", n.taxa());
        }
        return List.of(q.criar(), corte(c, "o.cluster", "cluster", "Por cluster", minimo),
                corte(c, "o.parceiro", "parceiro", "Por parceiro inicial", minimo));
    }

    /**
     * Corte por cluster ou parceiro: quanto das ordens com visita foi sem agendamento e sem contato antes, e a coleta
     * desse grupo contra a das agendadas com contato. Destaque: parte do grupo 5 pontos acima da do recorte.
     */
    public Quadro corte(Contexto c, String coluna, String filtro, String titulo, int minimo) {
        var m = Jornada.numeros(jdbc, filtro(c), coluna);
        var valores = m.keySet().stream().map(k -> k.substring(0, k.lastIndexOf('|'))).distinct().toList();
        long visTotal = 0, dTotal = 0;
        for (var e : m.entrySet()) {
            String g = e.getKey().substring(e.getKey().lastIndexOf('|') + 1);
            if (COM_VISITA.contains(g)) visTotal += e.getValue().ordens();
            if (SURPRESA_SEM.equals(g)) dTotal += e.getValue().ordens();
        }
        Double parteGeral = pct(dTotal, visTotal);
        var q = Quadro.de(filtro, titulo)
                .nota("Ordens com visita. Destaque: parte sem agendamento e sem contato 5 pontos acima da do recorte ("
                        + (parteGeral == null ? "sem dado" : Texto.pct(parteGeral)) + ").")
                .coluna("visitadas", "Com visita", "int").coluna("d", "Sem agend. e sem contato", "int").coluna("parte", "Parte", "pct")
                .coluna("taxaD", "Coleta, sem agend. e sem contato", "pct").coluna("taxaA", "Coleta, agendada com contato", "pct")
                .barra("parte", "Sem agendamento e sem contato");
        record Linha(String valor, long vis, Numeros d, Numeros a) {}
        var linhas = new ArrayList<Linha>();
        for (String v : valores) {
            long vis = COM_VISITA.stream().mapToLong(g -> de(m, v + "|" + g).ordens()).sum();
            linhas.add(new Linha(v, vis, de(m, v + "|" + SURPRESA_SEM), de(m, v + "|" + AGENDADA_COM)));
        }
        linhas.sort(Comparator.comparingLong(Linha::vis).reversed().thenComparing(Linha::valor));
        for (var l : linhas) {
            Double parte = pct(l.d().ordens(), l.vis());
            boolean destaque = l.vis() >= minimo && parte != null && parteGeral != null && parte - parteGeral >= 5;
            q.linha(l.valor(), l.valor(), filtro, l.valor(), destaque, l.vis() < minimo,
                    "visitadas", l.vis(), "d", l.d().ordens(), "parte", parte, "taxaD", l.d().taxa(), "taxaA", l.a().taxa());
        }
        return q.criar();
    }

    @Override
    public ListaSql lista(Contexto c) {
        var f = filtro(c).condicao("not o.coletado");
        String grupo = c.param("grupo");
        f.condicao(SQL + " = :p_grupo");
        f.params().addValue("p_grupo", grupo != null && GRUPOS.contains(grupo) ? grupo : SURPRESA_SEM);
        return new ListaSql("", f.where(), f.params(), "o.potencial desc nulls last, o.data_desconexao desc",
                SQL + " p1_grupo, o.primeiro_contato_em, " + DATA_VIS1);
    }

    /** O contato que veio depois da visita, ou no mesmo dia (a base nao traz a hora da visita, entao nao conta como antes). */
    static String depois(boolean semContato, String contato, String vis1) {
        if (semContato) return "; nenhum contato registrado. ";
        if (contato.equals(vis1)) return "; primeiro contato no mesmo dia, que não conta como antes. ";
        return "; primeiro contato só em " + contato + ". ";
    }

    @Override
    public String motivo(Map<String, Object> l, Contexto c) {
        String g = (String) l.get("p1_grupo");
        String vis1 = Texto.dia(l.get("data_vis1")), contato = Texto.dia(l.get("primeiro_contato_em"));
        boolean semContato = l.get("primeiro_contato_em") == null;
        int visitas = Texto.n(l, "visitas");
        String esforco = visitas + " " + Texto.plural(visitas, "visita", "visitas") + ", sem coleta.";
        if (SEM_VISITA.equals(g)) {
            int ct = Texto.n(l, "contatos");
            return "Nenhuma visita registrada. " + ct + " " + Texto.plural(ct, "contato", "contatos") + " na base por ordem, sem coleta.";
        }
        String jornada = switch (g == null ? "" : g) {
            case AGENDADA_COM -> "Agendada. Contato em " + contato + ", antes da 1ª visita (" + vis1 + "). ";
            case AGENDADA_SEM -> "Agendada, sem contato antes da 1ª visita (" + vis1 + ")" + depois(semContato, contato, vis1);
            case SURPRESA_COM -> "Sem agendamento. Contato em " + contato + ", antes da 1ª visita (" + vis1 + "). ";
            default -> "Sem agendamento e sem contato antes da 1ª visita (" + vis1 + ")" + depois(semContato, contato, vis1);
        };
        return jornada + esforco;
    }
}
