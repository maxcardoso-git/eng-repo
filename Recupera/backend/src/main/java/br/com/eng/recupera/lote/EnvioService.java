package br.com.eng.recupera.lote;

import br.com.eng.recupera.base.BaseService;
import br.com.eng.recupera.base.RecusaCarga;
import br.com.eng.recupera.filtro.FiltroParams;
import br.com.eng.recupera.painel.Rotulos;
import br.com.eng.recupera.ponto.AnalisePonto;
import br.com.eng.recupera.ponto.Ponto13;
import br.com.eng.recupera.ponto.PontoRepository;
import br.com.eng.recupera.ponto.PontoService;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.jdbc.support.GeneratedKeyHolder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.util.LinkedMultiValueMap;

import java.security.SecureRandom;
import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.util.*;
import java.util.regex.Pattern;

/**
 * Confirmar envio (docs/15, secao 5.8). Grava a acao (acao_lote, acao_lote_ordem) e cria a tarefa no destino simulado
 * (destino_tarefa). Nada sai do portal (CLAUDE.md, regra 2). Piloto: metade recebe a acao, metade fica como controle,
 * por sorteio com semente gravada. Ordem avulsa vai sem controle. Ordem ja em acao aberta da mesma situacao fica de fora.
 */
@Service
public class EnvioService {
    public static final String ROTULO = "Integração simulada";
    public static final String AVISO = "Envio simulado nesta fase. Nada é gravado em sistema da Vivo.";
    private static final int MAX_ORDENS = 50_000;
    private static final Pattern ID_ORDEM = Pattern.compile("[A-Za-z0-9._-]{1,40}");
    private static final DateTimeFormatter DIA = DateTimeFormatter.ofPattern("dd/MM/yyyy");
    private static final DateTimeFormatter MES = DateTimeFormatter.ofPattern("MM/yyyy");

    /** O pedido de cada situacao, no texto que acompanha. Rascunho: o usuario edita antes de confirmar. */
    private static final Map<Integer, String> PEDIDO = Map.ofEntries(
            Map.entry(1, "conferir com os parceiros, por região, por que a visita sai sem agendamento e sem contato antes, e combinar o contato antes da visita."),
            Map.entry(2, "usar o e-mail como canal de contingência para quem não respondeu à Aura, com o modelo de mensagem da Vivo."),
            Map.entry(3, "abordar o cliente agora, oferecendo agendamento da visita, loja ou Correios, enquanto a coleta ainda se sustenta."),
            Map.entry(4, "fazer o contato com o cliente antes da visita agendada."),
            Map.entry(5, "nova abordagem oferecendo coleta em casa ou Correios no lugar da loja, começando pelas ordens que não tiveram novo disparo depois do prazo."),
            Map.entry(6, "na nova jornada, oferecer loja ou Correios no lugar de repetir a visita."),
            Map.entry(7, "oferecer loja ou Correios a quem mora em apartamento e já teve insucesso na visita."),
            Map.entry(8, "realocar estas ordens para outro parceiro a partir da tentativa em que realocar rende mais."),
            Map.entry(9, "tratar com cada parceiro o ponto em destaque, com as ocorrências do período."),
            Map.entry(11, "agir nestas ordens antes do fechamento do mês, começando pelas de maior potencial."),
            Map.entry(12, "completar as tentativas enquanto a ordem está na recuperação interna."),
            Map.entry(13, "redespachar as ordens, por tipo de erro, e corrigir a causa do erro."),
            Map.entry(14, "completar as tentativas no regular antes da transição para o especializado."),
            Map.entry(15, "entregar as evidências a quem decide a baixa. A ferramenta não decide nem sugere baixa."));

    private final NamedParameterJdbcTemplate jdbc;
    private final PontoService pontos;
    private final PontoRepository repo;
    private final BaseService base;
    private final ObjectMapper json;

    public EnvioService(NamedParameterJdbcTemplate jdbc, PontoService pontos, PontoRepository repo, BaseService base, ObjectMapper json) {
        this.jdbc = jdbc; this.pontos = pontos; this.repo = repo; this.base = base; this.json = json;
    }

    /** situacao: numero da situacao. ordens: envio avulso (uma ordem); vazio, a lista inteira. piloto: nulo = ligado. */
    public record Pedido(Integer situacao, List<String> ordens, Boolean piloto, String texto, String origem,
                         String comportamento, Long sugestao, String destino) {
        public Pedido(Integer situacao, List<String> ordens, Boolean piloto, String texto, String origem) {
            this(situacao, ordens, piloto, texto, origem, null, null, null);
        }
    }

    /** Situacao que ancora os envios de grupo (comportamento, sugestao da IA aprovada): a antiga 10, hoje a tela de Clusterizacao. */
    static final int ANCORA_GRUPO = 10;

    record Selecao(int n, AnalisePonto p, Map<String, Object> meta, Destino destino, List<String> lista, List<String> enviar,
                   int fora, boolean avulsa, String comportamento, Long hipotese) {}

    /**
     * Envio de um grupo que nao e situacao (docs/15, secoes 5.3 e 9.4): as ordens em aberto de um comportamento, com o destino
     * escolhido por quem envia, ou de uma sugestao da IA ja aprovada, com o destino sugerido. Respeita os filtros da barra.
     */
    private Selecao selecionarGrupo(Pedido pedido, AnalisePonto.Contexto c) {
        var f = br.com.eng.recupera.filtro.FiltroSql.completo(c.filtros(), "o");
        var prm = f.params();
        String cond;
        Map<String, Object> meta = new LinkedHashMap<>();
        Destino d;
        if (pedido.comportamento() != null) {
            var nome = jdbc.queryForList("select nome from comportamento where codigo = :c", Map.of("c", pedido.comportamento()), String.class);
            if (nome.isEmpty()) throw new RecusaCarga(HttpStatus.NOT_FOUND, "Comportamento não encontrado.");
            d = Destino.de(pedido.destino() == null ? "TORRE" : pedido.destino()).orElseThrow(() -> new IllegalArgumentException("Destino desconhecido."));
            cond = "o.comportamento = :g_comp";
            prm.addValue("g_comp", pedido.comportamento());
            meta.put("nome", "Comportamento \"" + nome.get(0) + "\", ordens em aberto");
            meta.put("frente", 2);
            meta.put("acao", "Ação em piloto para as ordens em aberto do comportamento");
        } else {
            var h = jdbc.queryForList("select * from hipotese_gatilho where id = :id and situacao = 'APROVADA'", Map.of("id", pedido.sugestao()));
            if (h.isEmpty()) throw new RecusaCarga(HttpStatus.CONFLICT, "Só a sugestão aprovada como gatilho pode ser enviada.");
            var x = h.get(0);
            String ea = br.com.eng.recupera.agente.IaService.expressao((String) x.get("campo_a"));
            String eb = br.com.eng.recupera.agente.IaService.expressao((String) x.get("campo_b"));
            if (ea == null || eb == null) throw new IllegalStateException("Campo da sugestão desconhecido.");
            String dd = pedido.destino() != null ? pedido.destino() : (String) x.get("destino");
            d = Destino.de(dd == null ? "TORRE" : dd).orElseThrow(() -> new IllegalArgumentException("Destino desconhecido."));
            cond = ea + " = :g_va and " + eb + " = :g_vb";
            prm.addValue("g_va", x.get("valor_a")).addValue("g_vb", x.get("valor_b"));
            meta.put("nome", x.get("frase") + " (gatilho sugerido pela IA)");
            meta.put("frente", x.get("frente"));
            meta.put("acao", x.get("acao"));
        }
        meta.put("numero", ANCORA_GRUPO);
        meta.put("destino", d.name());
        meta.put("medida", "Coleta depois do envio");
        var lista = jdbc.queryForList("select o.ordem_id_bi from ordem o left join parceiro pf on pf.id = o.parceiro_final_id where not o.coletado and "
                + cond + " and " + f.where() + " order by 1", prm, String.class);
        if (lista.isEmpty()) throw new RecusaCarga(HttpStatus.CONFLICT, "Não há ordens em aberto neste grupo com os filtros atuais.");
        if (lista.size() > MAX_ORDENS) throw new IllegalArgumentException("Lista acima de " + MAX_ORDENS + " ordens. Use filtros para dividir.");
        var aberta = emAcaoAberta(ANCORA_GRUPO, pedido.comportamento(), pedido.sugestao(), lista);
        var enviar = lista.stream().filter(o -> !aberta.contains(o)).toList();
        return new Selecao(ANCORA_GRUPO, null, meta, d, lista, enviar, aberta.size(), false, pedido.comportamento(), pedido.sugestao());
    }

    Selecao selecionar(Pedido pedido, AnalisePonto.Contexto c) {
        if (c.corte() == null) throw new RecusaCarga(HttpStatus.CONFLICT, "Nenhuma base carregada.");
        if (pedido.comportamento() != null || pedido.sugestao() != null) return selecionarGrupo(pedido, c);
        if (pedido.situacao() == null) throw new IllegalArgumentException("Informe a situação.");
        int n = pedido.situacao();
        var meta = repo.ponto(n);
        if (meta == null) throw new RecusaCarga(HttpStatus.NOT_FOUND, "Situação não encontrada.");
        AnalisePonto p = pontos.analise(n);
        if (p == null) throw new RecusaCarga(HttpStatus.NOT_FOUND, "A lista desta situação ainda está em construção.");
        if (!pontos.parceirosClassificados() && PontoService.dependeDoTipoDeParceiro(meta))
            throw new RecusaCarga(HttpStatus.CONFLICT, "Esta situação aguarda a classificação dos parceiros pela Vivo. Sem ela, não há lista para enviar.");
        Destino d = Destino.de(pedido.destino() != null ? pedido.destino() : (String) meta.get("destino"))
                .orElseThrow(() -> new IllegalStateException("Destino desconhecido."));
        boolean avulsa = pedido.ordens() != null && !pedido.ordens().isEmpty();
        List<String> lista;
        if (avulsa) {
            if (pedido.ordens().size() > 1) throw new IllegalArgumentException("O envio avulso leva uma ordem só.");
            String o = pedido.ordens().get(0);
            if (o == null || !ID_ORDEM.matcher(o).matches()) throw new IllegalArgumentException("Identificador de ordem inválido.");
            var semFiltro = new AnalisePonto.Contexto(FiltroParams.de(new LinkedMultiValueMap<>()), new LinkedMultiValueMap<>(), c.corte());
            if (pontos.naLista(p, semFiltro, List.of(o)).isEmpty())
                throw new RecusaCarga(HttpStatus.CONFLICT, "A ordem " + o + " não está nesta situação na carga em uso.");
            lista = List.of(o);
        } else lista = pontos.ordensDaLista(p, c);
        if (lista.isEmpty()) throw new RecusaCarga(HttpStatus.CONFLICT, "A lista está vazia com os filtros atuais.");
        if (lista.size() > MAX_ORDENS) throw new IllegalArgumentException("Lista acima de " + MAX_ORDENS + " ordens. Use filtros para dividir.");
        var aberta = emAcaoAberta(n, null, null, lista);
        var enviar = lista.stream().filter(o -> !aberta.contains(o)).toList();
        return new Selecao(n, p, meta, d, lista, enviar, aberta.size(), avulsa, null, null);
    }

    private Set<String> emAcaoAberta(int n, String comportamento, Long hipotese, List<String> ordens) {
        return new HashSet<>(jdbc.queryForList("""
            select distinct ao.ordem from acao_lote l join acao_lote_ordem ao on ao.acao_lote_id = l.id
            where l.ponto_numero = :n and l.encerrada_em is null and coalesce(l.comportamento, '') = :comp
              and coalesce(l.hipotese_id, 0) = :hip and ao.ordem = any(string_to_array(:ordens, ','))""",
                new MapSqlParameterSource("n", n).addValue("ordens", String.join(",", ordens))
                        .addValue("comp", comportamento == null ? "" : comportamento).addValue("hip", hipotese == null ? 0L : hipotese), String.class));
    }

    private static boolean piloto(Selecao s, Pedido pedido) {
        return !s.avulsa() && s.enviar().size() >= 2 && (pedido.piloto() == null || pedido.piloto());
    }

    static String medida(int n, boolean piloto) {
        return (n == 5 ? "Devolução" : "Coleta") + " depois do envio" + (piloto ? ", piloto contra controle" : "");
    }

    public Map<String, Object> previa(AnalisePonto.Contexto c, Pedido pedido) {
        var s = selecionar(pedido, c);
        int total = s.enviar().size();
        boolean piloto = piloto(s, pedido);
        int recebem = piloto ? (total + 1) / 2 : total;
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("situacao", s.meta());
        m.put("destino", s.destino().name());
        m.put("destinoRotulo", s.destino().rotulo);
        m.put("quantidade", s.lista().size());
        m.put("fora", s.fora());
        m.put("enviar", total);
        m.put("avulsa", s.avulsa());
        m.put("podePiloto", !s.avulsa() && total >= 2);
        m.put("piloto", piloto);
        m.put("recebem", recebem);
        m.put("controle", total - recebem);
        m.put("acompanha", "com " + s.destino().acompanha);
        m.put("medida", medida(s.n(), piloto));
        m.put("medidaSituacao", s.meta().get("medida"));
        m.put("texto", total == 0 ? "" : rascunho(s, c, piloto, recebem, total - recebem));
        m.put("textoOrigem", "Rascunho montado por regra");
        m.put("aviso", AVISO);
        m.put("rotulo", ROTULO);
        return m;
    }

    // ------------------------------------------------------------------------------------------------ texto

    String rascunho(Selecao s, AnalisePonto.Contexto c, boolean piloto, int recebem, int controle) {
        var t = new StringBuilder();
        String nome = minuscula((String) s.meta().get("nome"));
        if (s.avulsa()) t.append("Ordem ").append(s.enviar().get(0)).append(": ").append(nome).append('.');
        else {
            t.append("Lote de ").append(ordens(recebem)).append(": ").append(nome).append('.');
            if (piloto) t.append(" As ").append(recebem).append(" foram sorteadas entre as ").append(s.enviar().size())
                    .append(" da lista; as outras ").append(controle).append(" ficam como grupo de controle, sem ação, para comparação.");
            if (s.p() != null) try {
                var cartao = s.p().cartao(c, s.lista().size());
                if (cartao.nota() != null) t.append(" Na situação (").append(ordens(s.lista().size())).append("): ")
                        .append(minuscula(cartao.nota()));
            } catch (RuntimeException ignorada) { /* o fato da analise e opcional no rascunho */ }
        }
        String bloco = switch (s.destino()) {
            case TORRE, MOTOR -> s.n() == 13 ? errosPorTipo(s.enviar()) : concentracao(s.enviar());
            case GESTAO_PARCEIROS -> scorecard(s.enviar(), c.corte());
            case SAP -> evidencias(s.enviar());
            case AURA -> null;
        };
        if (bloco != null && !bloco.isBlank()) t.append("\n\n").append(bloco);
        t.append("\n\nPedido: ").append(s.p() == null ? minuscula((String) s.meta().get("acao")) + "."
                : PEDIDO.getOrDefault(s.n(), minuscula((String) s.meta().get("acao")) + "."));
        t.append("\n\nOrigem: ").append(switch (s.destino()) {
            case AURA -> "base por ordem e mailing da Aura";
            case GESTAO_PARCEIROS -> "base por ordem e cerca eletrônica";
            default -> "base por ordem e log de eventos";
        }).append(", dados até ").append(c.corte().format(DIA)).append('.');
        if (s.destino() == Destino.AURA) t.append(" A mensagem ao cliente usa os modelos da Vivo; este texto não vai ao cliente.");
        return t.toString();
    }

    private MapSqlParameterSource em(List<String> ordens) {
        return new MapSqlParameterSource("ordens", String.join(",", ordens));
    }

    private String topo(String sql, List<String> ordens, boolean nomeProprio) {
        var partes = new ArrayList<String>();
        for (var r : jdbc.queryForList(sql, em(ordens))) {
            String k = r.get("k") == null ? "sem informação" : (String) r.get("k");
            partes.add((nomeProprio ? Rotulos.nome(k) : k) + " (" + ((Number) r.get("n")).longValue() + ")");
        }
        return String.join(", ", partes);
    }

    private String concentracao(List<String> ordens) {
        String reg = topo("select o.cluster k, count(*) n from ordem o where o.ordem_id_bi = any(string_to_array(:ordens, ',')) group by 1 order by 2 desc, 1 limit 3", ordens, true);
        String par = topo("select o.parceiro k, count(*) n from ordem o where o.ordem_id_bi = any(string_to_array(:ordens, ',')) group by 1 order by 2 desc, 1 limit 3", ordens, true);
        return "Onde se concentra: por região, " + reg + "; por parceiro, " + par + ".";
    }

    private String errosPorTipo(List<String> ordens) {
        String e = topo("select x13.erro k, count(*) n from ordem o " + Ponto13.ERRO
                + " where o.ordem_id_bi = any(string_to_array(:ordens, ',')) group by 1 order by 2 desc, 1 limit 5", ordens, false);
        return e.isEmpty() ? concentracao(ordens) : "Por tipo de erro: " + e + ".";
    }

    private String scorecard(List<String> ordens, LocalDate corte) {
        var linhas = new ArrayList<String>();
        for (var r : jdbc.queryForList("""
            select o.parceiro k, count(distinct o.id) n,
                   count(t.*) filter (where t.posicao = 'FORA') fora, count(t.*) filter (where t.posicao = 'SEM_COORDENADAS') semc
            from ordem o left join ocorrencia_toolbox t on t.ordem_id = o.id and t.ocorrido_em >= :ini
            where o.ordem_id_bi = any(string_to_array(:ordens, ',')) group by 1 order by 2 desc, 1 limit 6""",
                em(ordens).addValue("ini", corte.minusMonths(3)))) {
            linhas.add(Rotulos.nome((String) r.get("k")) + ": " + ordens(((Number) r.get("n")).longValue()) + ", "
                    + r.get("fora") + " visitas fora do raio, " + r.get("semc") + " sem coordenadas");
        }
        return "Scorecard de " + corte.format(MES) + ", com as ocorrências dos últimos 3 meses. " + String.join("; ", linhas) + ".";
    }

    private String evidencias(List<String> ordens) {
        var r = jdbc.queryForMap("""
            select count(*) filter (where p15_grupo = 'COMPLETO') c, count(*) filter (where p15_grupo = 'INCOMPLETO') i,
                   count(*) filter (where p15_grupo = 'DIVERGENCIA') d from ordem where ordem_id_bi = any(string_to_array(:ordens, ','))""", em(ordens));
        return "Histórico completo: " + r.get("c") + "; incompleto: " + r.get("i") + "; com divergência: " + r.get("d")
                + ". Cada ordem vai com a linha do tempo e o que foi feito: contato, visitas, parceiros e erro de despacho.";
    }

    static String ordens(long n) { return n == 1 ? "1 ordem" : n + " ordens"; }

    private static String minuscula(String s) {
        if (s == null || s.isEmpty()) return "";
        if (s.length() > 1 && Character.isUpperCase(s.charAt(1))) return s;
        return Character.toLowerCase(s.charAt(0)) + s.substring(1);
    }

    // ------------------------------------------------------------------------------------------------ registrar

    @Transactional
    public Map<String, Object> registrar(AnalisePonto.Contexto c, String query, Pedido pedido, String usuario) {
        var s = selecionar(pedido, c);
        if (s.enviar().isEmpty())
            throw new RecusaCarga(HttpStatus.CONFLICT, s.fora() == 1 ? "A ordem já está em ação aberta para esta situação."
                    : "As " + s.fora() + " ordens já estão em ação aberta para esta situação.");
        boolean piloto = piloto(s, pedido);
        String texto = pedido.texto() == null ? "" : pedido.texto().strip();
        if (texto.length() > 20_000) throw new IllegalArgumentException("O texto passa de 20 mil caracteres.");
        String origem = s.avulsa() ? "ORDEM" : s.hipotese() != null || "GATILHO".equals(pedido.origem()) ? "GATILHO" : "LISTA";

        Long semente = null;
        Map<String, String> grupo = new HashMap<>();
        if (piloto) {
            semente = new SecureRandom().nextLong();
            var sorteio = new ArrayList<>(s.enviar());
            Collections.sort(sorteio);
            Collections.shuffle(sorteio, new Random(semente));
            int acao = (sorteio.size() + 1) / 2;
            for (int i = 0; i < sorteio.size(); i++) grupo.put(sorteio.get(i), i < acao ? "ACAO" : "CONTROLE");
        }
        Map<String, Object> parametros = new LinkedHashMap<>();
        if (s.p() != null) for (var pr : repo.parametros(s.n())) parametros.put((String) pr.get("chave"), pr.get("valor") != null ? pr.get("valor") : pr.get("valorTexto"));

        var kh = new GeneratedKeyHolder();
        jdbc.update("""
            insert into acao_lote (frente, acao, filtros, qtd_ordens, usuario, ponto_numero, simulado, texto, semente, piloto,
                                   parametros, data_corte, origem, fora_acao_aberta, rotulo, comportamento, hipotese_id)
            values (:frente, :acao, :filtros, :qtd, :usuario, :ponto, true, :texto, :semente, :piloto, cast(:parametros as jsonb),
                    :corte, :origem, :fora, :rotulo, :comp, :hip)""",
                new MapSqlParameterSource().addValue("frente", s.meta().get("frente"))
                        .addValue("acao", s.comportamento() != null ? "COMPORTAMENTO" : s.hipotese() != null ? "SUGESTAO_IA" : "PONTO_" + String.format("%02d", s.n()))
                        .addValue("rotulo", s.p() == null ? s.meta().get("nome") : null).addValue("comp", s.comportamento()).addValue("hip", s.hipotese())
                        .addValue("filtros", query == null ? "" : query).addValue("qtd", s.enviar().size()).addValue("usuario", usuario)
                        .addValue("ponto", s.n()).addValue("texto", texto).addValue("semente", semente).addValue("piloto", piloto)
                        .addValue("parametros", escrever(parametros)).addValue("corte", c.corte()).addValue("origem", origem)
                        .addValue("fora", s.fora()), kh, new String[]{"id"});
        long id = Objects.requireNonNull(kh.getKey()).longValue();

        jdbc.update("""
            insert into acao_lote_ordem (acao_lote_id, ordem, grupo, coletado_no_lote, visitas_no_lote, contatos_no_lote)
            select :id, o.ordem_id_bi, g.grupo, o.coletado, o.qtde_tot_visita, o.qtde_contato_cliente
            from unnest(string_to_array(:ordens, ','), string_to_array(:grupos, ',')) as g(ordem, grupo)
            join ordem o on o.ordem_id_bi = g.ordem""",
                new MapSqlParameterSource("id", id).addValue("ordens", String.join(",", s.enviar()))
                        .addValue("grupos", String.join(",", s.enviar().stream().map(o -> grupo.getOrDefault(o, "")).toList())));
        jdbc.update("update acao_lote_ordem set grupo = null where acao_lote_id = :id and grupo = ''", new MapSqlParameterSource("id", id));

        Long seq = jdbc.getJdbcTemplate().queryForObject("select nextval('integracao_protocolo_seq')", Long.class);
        String sigla = s.destino() == Destino.GESTAO_PARCEIROS ? "PARCEIROS" : s.destino().name();
        String protocolo = "SIM-" + sigla + "-" + String.format("%06d", seq);
        jdbc.update("""
            insert into destino_tarefa (acao_lote_id, destino, protocolo, situacao, recebida_em)
            values (:id, :destino, :protocolo, 'RECEBIDA', now())""",
                new MapSqlParameterSource("id", id).addValue("destino", s.destino().name()).addValue("protocolo", protocolo));

        int recebem = piloto ? (int) grupo.values().stream().filter("ACAO"::equals).count() : s.enviar().size();
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("acao", id);
        m.put("protocolo", protocolo);
        m.put("destino", s.destino().name());
        m.put("destinoRotulo", s.destino().rotulo);
        m.put("situacao", s.meta().get("nome"));
        m.put("recebem", recebem);
        m.put("controle", s.enviar().size() - recebem);
        m.put("fora", s.fora());
        m.put("piloto", piloto);
        m.put("rotulo", ROTULO);
        return m;
    }

    private String escrever(Object o) {
        try { return json.writeValueAsString(o); } catch (JsonProcessingException e) { throw new IllegalStateException(e); }
    }

    public String prefixoArquivo() { return BaseService.FICTICIA.equals(base.tipoBase()) ? "recupera_base_ficticia_" : "recupera_"; }
}
