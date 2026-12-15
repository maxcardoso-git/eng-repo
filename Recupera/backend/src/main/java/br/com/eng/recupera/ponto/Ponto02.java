package br.com.eng.recupera.ponto;

import br.com.eng.recupera.filtro.FiltroSql;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Component;

import java.util.List;
import java.util.Map;

import static br.com.eng.recupera.ponto.Quadro.pct;

/**
 * Ponto 2 | E-mail nunca usado: telefone valido e e-mail disponivel na Aura, e conversao das jornadas, por perfil (ponto
 * 10). A base nao registra envio de e-mail: a tela nao afirma que o e-mail "nunca foi usado", mostra que ha e-mail
 * disponivel e nenhum envio registrado. Le so as marcas da Aura (telefone valido, tem e-mail); nunca o telefone nem o
 * e-mail (CLAUDE.md, regra 1). Resposta e agendamento vem do de-para de status da Aura.
 */
@Component
public class Ponto02 implements AnalisePonto {
    private final NamedParameterJdbcTemplate jdbc;
    private final PontoRepository pontos;

    public Ponto02(NamedParameterJdbcTemplate jdbc, PontoRepository pontos) { this.jdbc = jdbc; this.pontos = pontos; }

    @Override public int numero() { return 2; }

    @Override public String fonte() { return "contato_aura (de_para_status_aura), ordem"; }

    public static final String TELEFONE_INVALIDO = "TELEFONE_INVALIDO", SEM_RESPOSTA = "SEM_RESPOSTA";

    /** Marcas da Aura por ordem: disparos, algum telefone valido, algum e-mail, alguma resposta, disparos que agendaram. */
    static final String AURA = """
        left join lateral (
          select count(*) disparos, coalesce(bool_or(a.telefone_valido), false) tel_ok, coalesce(bool_or(a.tem_email), false) email,
                 coalesce(bool_or(d.respondeu), false) respondeu, count(*) filter (where d.agendou) agendou
          from contato_aura a left join de_para_status_aura d on d.texto_origem = a.status_chave
          where a.ordem_id = o.id) au on true""";

    /** Situacao do contato pela Aura: sem disparo, telefone invalido, sem resposta, respondeu. */
    static final String SITUACAO = """
        case when au.disparos = 0 then 'SEM_DISPARO' when not au.tel_ok then 'TELEFONE_INVALIDO'
             when not au.respondeu then 'SEM_RESPOSTA' else 'RESPONDEU' end""";

    @Override
    public String regra(Contexto c) {
        return "Telefone válido e e-mail disponível: marcas dos disparos da Aura (telefone válido, e-mail). Conversão: disparos com"
                + " status que o de-para marca como agendamento, sobre os disparos. Lista: sem coleta, com e-mail disponível na Aura e"
                + " sem nenhum disparo respondido (telefone inválido em todos, ou válido e sem resposta). A base não registra envio de"
                + " e-mail.";
    }

    private FiltroSql filtro(Contexto c) { return FiltroSql.completo(c.filtros(), "o"); }

    /** Ordens do recorte por situacao do contato: quantas, com e-mail, coletadas. */
    public List<Map<String, Object>> porSituacao(Contexto c) {
        var f = filtro(c);
        return jdbc.queryForList("select " + SITUACAO + " s, count(*) n, count(*) filter (where au.email) email,"
                + " count(*) filter (where o.coletado) col from ordem o " + AURA + " where " + f.where() + " group by 1", f.params());
    }

    /** Por perfil do ponto 10: ordens, com disparo, telefone valido, e-mail, disparos e disparos que agendaram. */
    public List<Map<String, Object>> porPerfil(Contexto c) {
        var f = filtro(c);
        return jdbc.queryForList("""
            select o.perfil, coalesce(min(p.nome), o.perfil) nome, count(*) n, count(*) filter (where au.disparos > 0) com_disparo,
                   count(*) filter (where au.tel_ok) tel_ok, count(*) filter (where au.email) email,
                   coalesce(sum(au.disparos), 0) disparos, coalesce(sum(au.agendou), 0) agendou
            from ordem o left join perfil p on p.codigo = o.perfil %s
            where %s group by o.perfil order by count(*) desc, o.perfil""".formatted(AURA, f.where()), f.params());
    }

    static long l(Map<String, Object> m, String k) { return Ponto12.l(m, k); }

    @Override
    public Cartao cartao(Contexto c, long tamanhoLista) {
        var s = porSituacao(c);
        long com = s.stream().filter(m -> !"SEM_DISPARO".equals(m.get("s"))).mapToLong(m -> l(m, "n")).sum();
        long inv = s.stream().filter(m -> TELEFONE_INVALIDO.equals(m.get("s"))).mapToLong(m -> l(m, "n")).sum();
        long email = s.stream().mapToLong(m -> l(m, "email")).sum();
        String nota = com == 0 ? "Nenhuma ordem do recorte tem disparo da Aura."
                : Texto.pct(pct(inv, com)) + " das ordens com disparo da Aura têm telefone inválido e " + Texto.pct(pct(email, com))
                + " têm e-mail. A base não registra envio de e-mail.";
        return new Cartao(tamanhoLista, Texto.plural(tamanhoLista, "ordem", "ordens"),
                "sem coleta, com e-mail disponível e sem resposta na Aura", nota);
    }

    static String rotuloSituacao(String s) {
        return switch (s) {
            case "SEM_DISPARO" -> "Sem disparo da Aura";
            case TELEFONE_INVALIDO -> "Telefone inválido em todos os disparos";
            case SEM_RESPOSTA -> "Telefone válido, sem resposta";
            default -> "Respondeu à Aura";
        };
    }

    @Override
    public List<Quadro> quadros(Contexto c) {
        int minimo = pontos.parametro("AMOSTRA_MINIMA", 30);
        var s = porSituacao(c);
        long total = s.stream().mapToLong(m -> l(m, "n")).sum();
        var q = Quadro.de("contato", "Contato pela Aura e e-mail disponível")
                .nota("Cada ordem em um grupo, pelos disparos da Aura. Em destaque, onde a Aura não efetivou o contato e há e-mail: é a lista.")
                .coluna("ordens", "Ordens", "int").coluna("parte", "Do recorte", "pct").coluna("email", "Com e-mail", "pct")
                .coluna("taxa", "Coleta", "pct").barra("email", "Com e-mail");
        for (String g : List.of("RESPONDEU", SEM_RESPOSTA, TELEFONE_INVALIDO, "SEM_DISPARO")) {
            var m = s.stream().filter(z -> g.equals(z.get("s"))).findFirst().orElse(null);
            long n = l(m, "n");
            boolean lista = (SEM_RESPOSTA.equals(g) || TELEFONE_INVALIDO.equals(g)) && l(m, "email") > 0;
            q.linha(g, rotuloSituacao(g), "grupo", lista ? g : null, lista, n > 0 && n < minimo,
                    "ordens", n, "parte", pct(n, total), "email", pct(l(m, "email"), n), "taxa", pct(l(m, "col"), n));
        }

        var p = Quadro.de("perfis", "Por perfil: qualidade do contato e conversão das jornadas")
                .nota("Perfis do ponto 10. Telefone válido e e-mail sobre as ordens com disparo; conversão sobre os disparos. Clique no perfil"
                        + " para filtrar.")
                .coluna("ordens", "Ordens", "int").coluna("comDisparo", "Com disparo", "int").coluna("telefone", "Telefone válido", "pct")
                .coluna("email", "Com e-mail", "pct").coluna("conversao", "Conversão das jornadas", "pct").barra("conversao", "Conversão das jornadas");
        for (var m : porPerfil(c)) {
            long com = l(m, "com_disparo");
            String perfil = (String) m.get("perfil");
            p.linha(perfil == null ? "SEM" : perfil, (String) m.get("nome"), "perfil", perfil, false, com < minimo,
                    "ordens", l(m, "n"), "comDisparo", com, "telefone", pct(l(m, "tel_ok"), com), "email", pct(l(m, "email"), com),
                    "conversao", pct(l(m, "agendou"), l(m, "disparos")));
        }
        return List.of(q.criar(), p.criar());
    }

    @Override
    public ListaSql lista(Contexto c) {
        var f = filtro(c).condicao("not o.coletado").condicao("au.email").condicao("au.disparos > 0").condicao("not au.respondeu");
        String g = c.param("grupo");
        if (TELEFONE_INVALIDO.equals(g)) f.condicao("not au.tel_ok");
        else if (SEM_RESPOSTA.equals(g)) f.condicao("au.tel_ok");
        return new ListaSql(AURA, f.where(), f.params(), "o.potencial desc nulls last, o.data_desconexao desc",
                "au.disparos p2_disparos, au.tel_ok p2_tel_ok");
    }

    @Override
    public String motivo(Map<String, Object> l, Contexto c) {
        int d = Texto.n(l, "p2_disparos");
        String disparos = d + (d == 1 ? " disparo da Aura" : " disparos da Aura");
        String tel = Boolean.TRUE.equals(l.get("p2_tel_ok")) ? "com telefone válido e nenhuma resposta" : "com telefone inválido em todos";
        return disparos + ", " + tel + ". Há e-mail disponível na Aura e nenhum envio de e-mail registrado na base. Sem coleta.";
    }
}
