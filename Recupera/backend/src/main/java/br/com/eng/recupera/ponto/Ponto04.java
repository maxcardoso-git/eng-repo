package br.com.eng.recupera.ponto;

import br.com.eng.recupera.filtro.FiltroSql;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Map;

import static br.com.eng.recupera.ponto.Jornada.*;

/**
 * Ponto 4 | Visita antes do contato: nas ordens com visita, a coleta na 1a visita e as visitas por coleta com e sem
 * contato antes, separadas para agendadas e sem agendamento. Comparacao de base: mostra associacao, nao prova causa.
 */
@Component
public class Ponto04 implements AnalisePonto {
    private final NamedParameterJdbcTemplate jdbc;
    private final PontoRepository pontos;

    public Ponto04(NamedParameterJdbcTemplate jdbc, PontoRepository pontos) { this.jdbc = jdbc; this.pontos = pontos; }

    @Override public int numero() { return 4; }

    @Override public String fonte() { return "ordem (tentativa, contato_aura, evento)"; }

    @Override
    public String regra(Contexto c) {
        return "Ordens com visita. Contato antes: primeiro disparo da Aura ou evento de jornada em dia anterior a DATA_VIS1. Coleta na"
                + " 1ª visita: a visita que coletou foi a primeira. Visitas por coleta: QTDE_TOT_VISITA somada sobre as coletadas. Lista:"
                + " agendadas com a 1ª visita antes do primeiro contato, ainda sem coleta.";
    }

    private FiltroSql filtro(Contexto c) { return FiltroSql.completo(c.filtros(), "o"); }

    public Map<String, Numeros> grupos(Contexto c) { return Jornada.numeros(jdbc, filtro(c), null); }

    /** Diferenca de coleta na 1a visita (com contato menos sem), em pontos percentuais; nulo sem amostra dos dois lados. */
    public static Double diferenca(Numeros com, Numeros sem) {
        if (com.ordens() == 0 || sem.ordens() == 0) return null;
        return Math.round((com.taxa1() - sem.taxa1()) * 10) / 10.0;
    }

    @Override
    public Cartao cartao(Contexto c, long tamanhoLista) {
        var g = grupos(c);
        Numeros com = de(g, AGENDADA_COM), sem = de(g, AGENDADA_SEM);
        String nota = com.ordens() == 0 || sem.ordens() == 0 ? "Sem agendadas dos dois lados no recorte para comparar."
                : "Coleta na 1ª visita das agendadas: " + Texto.pct(com.taxa1()) + " com contato antes, " + Texto.pct(sem.taxa1())
                + " sem. Visitas por coleta: " + Texto.dec(com.visitasPorColeta()) + " contra " + Texto.dec(sem.visitasPorColeta()) + ".";
        return new Cartao(tamanhoLista, Texto.plural(tamanhoLista, "ordem", "ordens"),
                "agendadas com a 1ª visita antes do primeiro contato, ainda sem coleta", nota);
    }

    @Override
    public List<Quadro> quadros(Contexto c) {
        int minimo = pontos.parametro("AMOSTRA_MINIMA", 30);
        var g = grupos(c);
        var q = Quadro.de("contato", "Coleta na 1ª visita, com e sem contato antes")
                .nota("Ordens com visita. Em destaque, o lado de cada modalidade com a maior coleta na 1ª visita, quando a diferença"
                        + " passa de 5 pontos.")
                .coluna("ordens", "Ordens", "int").coluna("taxa1", "Coleta na 1ª visita", "pct").coluna("taxa", "Coleta total", "pct")
                .coluna("vpc", "Visitas por coleta", "dec").barra("taxa1", "Coleta na 1ª visita");
        for (String[] par : List.of(new String[]{AGENDADA_COM, AGENDADA_SEM}, new String[]{SURPRESA_COM, SURPRESA_SEM})) {
            Numeros com = de(g, par[0]), sem = de(g, par[1]);
            Double dif = diferenca(com, sem);
            for (String grupo : par) {
                Numeros n = de(g, grupo);
                boolean maior = grupo.equals(par[0]) ? dif != null && dif >= 5 : dif != null && dif <= -5;
                q.linha(grupo, rotulo(grupo), "grupo", grupo, maior && com.ordens() >= minimo && sem.ordens() >= minimo,
                        n.ordens() > 0 && n.ordens() < minimo,
                        "ordens", n.ordens(), "taxa1", n.taxa1(), "taxa", n.taxa(), "vpc", n.visitasPorColeta());
            }
        }
        return List.of(q.criar(), corte(c, "o.cluster", "cluster", "Por cluster", minimo),
                corte(c, "o.perfil", "perfil", "Por perfil", minimo));
    }

    /** Diferenca de coleta na 1a visita por cluster ou perfil, separada para agendadas e sem agendamento. */
    public Quadro corte(Contexto c, String coluna, String filtro, String titulo, int minimo) {
        var m = Jornada.numeros(jdbc, filtro(c), coluna);
        var valores = m.keySet().stream().map(k -> k.substring(0, k.lastIndexOf('|'))).distinct().toList();
        var q = Quadro.de(filtro, titulo)
                .nota("Diferença de coleta na 1ª visita, com contato antes menos sem, em pontos percentuais. Destaque: 10 pontos ou"
                        + " mais nas agendadas, com amostra dos dois lados.")
                .coluna("visitadas", "Com visita", "int").coluna("agCom", "Agendada, com contato", "pct")
                .coluna("agSem", "Agendada, sem contato", "pct").coluna("agDif", "Diferença, agendada", "pp")
                .coluna("suCom", "Sem agend., com contato", "pct").coluna("suSem", "Sem agend., sem contato", "pct")
                .coluna("suDif", "Diferença, sem agend.", "pp");
        record Linha(String valor, long vis, Numeros agCom, Numeros agSem, Numeros suCom, Numeros suSem) {}
        var linhas = new ArrayList<Linha>();
        for (String v : valores) {
            long vis = COM_VISITA.stream().mapToLong(x -> de(m, v + "|" + x).ordens()).sum();
            linhas.add(new Linha(v, vis, de(m, v + "|" + AGENDADA_COM), de(m, v + "|" + AGENDADA_SEM),
                    de(m, v + "|" + SURPRESA_COM), de(m, v + "|" + SURPRESA_SEM)));
        }
        linhas.sort(Comparator.comparingLong(Linha::vis).reversed().thenComparing(Linha::valor));
        for (var l : linhas) {
            Double ag = diferenca(l.agCom(), l.agSem()), su = diferenca(l.suCom(), l.suSem());
            boolean amostra = l.agCom().ordens() >= minimo && l.agSem().ordens() >= minimo;
            q.linha(l.valor(), l.valor(), filtro, l.valor(), amostra && ag != null && ag >= 10, !amostra,
                    "visitadas", l.vis(), "agCom", l.agCom().taxa1(), "agSem", l.agSem().taxa1(), "agDif", ag,
                    "suCom", l.suCom().taxa1(), "suSem", l.suSem().taxa1(), "suDif", su);
        }
        return q.criar();
    }

    @Override
    public ListaSql lista(Contexto c) {
        var f = filtro(c).condicao("not o.coletado");
        String grupo = c.param("grupo");
        if (grupo != null && COM_VISITA.contains(grupo)) {
            f.condicao(SQL + " = :p_grupo");
            f.params().addValue("p_grupo", grupo);
        } else {
            // padrao (docs/12, ponto 4): agendada, com a 1a visita antes do primeiro contato (que existe)
            f.condicao(SQL + " = '" + AGENDADA_SEM + "'").condicao("o.primeiro_contato_em is not null");
        }
        return new ListaSql("", f.where(), f.params(), "o.potencial desc nulls last, o.data_desconexao desc",
                SQL + " p4_grupo, o.primeiro_contato_em, " + DATA_VIS1);
    }

    @Override
    public String motivo(Map<String, Object> l, Contexto c) {
        String g = (String) l.get("p4_grupo");
        String vis1 = Texto.dia(l.get("data_vis1"));
        boolean semContato = l.get("primeiro_contato_em") == null;
        int visitas = Texto.n(l, "visitas");
        String modalidade = surpresa(g) ? "Sem agendamento" : "Agendada";
        String contato = SURPRESA_COM.equals(g) || AGENDADA_COM.equals(g)
                ? "contato em " + Texto.dia(l.get("primeiro_contato_em")) + ", antes da 1ª visita (" + vis1 + ")"
                : "1ª visita em " + vis1 + Ponto01.depois(semContato, Texto.dia(l.get("primeiro_contato_em")), vis1).replace(";", ",").stripTrailing();
        return modalidade + ": " + contato + (contato.endsWith(".") ? " " : ". ") + visitas + " " + Texto.plural(visitas, "visita", "visitas") + ", sem coleta.";
    }
}
