package br.com.eng.recupera.lote;

import br.com.eng.recupera.base.BaseService;
import br.com.eng.recupera.base.RecusaCarga;
import br.com.eng.recupera.ponto.AnalisePonto;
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

import java.security.SecureRandom;
import java.time.Instant;
import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.util.*;
import java.util.regex.Pattern;

/**
 * T12 | Preparar e registrar o lote (docs/12, secoes 4 e 6). O lote grava `acao_lote` e `acao_lote_ordem` e chama o
 * sistema simulado do destino do ponto, dentro da propria aplicacao. Nenhum sistema da Vivo e acionado (CLAUDE.md, regra 2).
 * Piloto: metade das ordens em grupo de acao e metade em controle, por sorteio com a semente gravada. So o grupo de acao
 * vai ao sistema; o controle fica registrado para a tela Medida comparar depois.
 */
@Service
public class LoteService {
    public static final String ROTULO_SIMULADO = "Integração simulada. Nenhum sistema da Vivo foi acionado.";
    private static final int MAX_ORDENS = 50_000;
    private static final Pattern ID_ORDEM = Pattern.compile("[A-Za-z0-9._-]{1,40}");
    private static final DateTimeFormatter DIA = DateTimeFormatter.ofPattern("dd/MM/yyyy");
    private static final Map<String, String> GRUPOS = Map.ofEntries(
            Map.entry("DIVERGENCIA", "com divergência"), Map.entry("INCOMPLETO", "histórico incompleto"),
            Map.entry("COMPLETO", "histórico completo"), Map.entry("CONTATO", "sem contato registrado"),
            Map.entry("VISITAS", "menos visitas que a referência"), Map.entry("PARCEIROS", "menos parceiros que a referência"),
            Map.entry("ERRO_DESPACHO", "erro de despacho sem redespacho"), Map.entry("FORA", "fora do raio"),
            Map.entry("SEM_COORDENADAS", "sem coordenadas"), Map.entry("ISC", "insucesso seguido de coleta"));
    private static final Map<String, String> PERIODOS = Map.of("mes", "mês da data de corte", "3m", "últimos 3 meses",
            "12m", "últimos 12 meses");

    private final NamedParameterJdbcTemplate jdbc;
    private final PontoService pontos;
    private final PontoRepository repo;
    private final BaseService base;
    private final ObjectMapper json;
    private final Map<String, SistemaSimulado> sistemas = new HashMap<>();

    public LoteService(NamedParameterJdbcTemplate jdbc, PontoService pontos, PontoRepository repo, BaseService base,
                       ObjectMapper json, List<SistemaSimulado> lista) {
        this.jdbc = jdbc; this.pontos = pontos; this.repo = repo; this.base = base; this.json = json;
        lista.forEach(s -> sistemas.put(s.codigo(), s));
    }

    /** ordens: as marcadas na lista. todas: todas as ordens da lista com os filtros atuais (ordens e ignorado). */
    public record Pedido(List<String> ordens, boolean todas, boolean piloto, String texto) {}

    private AnalisePonto analise(int n) {
        if (repo.ponto(n) == null) throw new RecusaCarga(HttpStatus.NOT_FOUND, "Ponto " + n + " não existe. Os pontos vão de 1 a 15.");
        AnalisePonto p = pontos.analise(n);
        if (p == null) throw new RecusaCarga(HttpStatus.NOT_FOUND, "A lista do ponto " + n + " ainda está em construção.");
        return p;
    }

    private SistemaSimulado sistema(Map<String, Object> ponto) {
        return sistemas.get((String) ponto.get("destino"));
    }

    /** As ordens do pedido: todas da lista ou as marcadas, sem repeticao, validadas. */
    private List<String> ordensDoPedido(AnalisePonto p, AnalisePonto.Contexto c, Pedido pedido) {
        List<String> ordens;
        if (pedido.todas()) ordens = pontos.ordensDaLista(p, c);
        else {
            if (pedido.ordens() == null || pedido.ordens().isEmpty()) throw new IllegalArgumentException("Marque ao menos uma ordem ou escolha todas as do filtro.");
            ordens = new ArrayList<>(new LinkedHashSet<>(pedido.ordens()));
            for (String o : ordens) if (o == null || !ID_ORDEM.matcher(o).matches()) throw new IllegalArgumentException("Identificador de ordem inválido.");
        }
        if (ordens.isEmpty()) throw new IllegalArgumentException("A lista está vazia com os filtros atuais.");
        if (ordens.size() > MAX_ORDENS) throw new IllegalArgumentException("Lote acima de " + MAX_ORDENS + " ordens. Divida em lotes menores.");
        return ordens;
    }

    /** O que a janela mostra antes do disparo: destino, quantidade, parametros e o rascunho montado por regra. */
    public Map<String, Object> previa(int n, AnalisePonto.Contexto c, Pedido pedido) {
        AnalisePonto p = analise(n);
        if (c.corte() == null) throw new RecusaCarga(HttpStatus.CONFLICT, "Nenhuma base carregada.");
        var ponto = repo.ponto(n);
        var s = sistema(ponto);
        long quantidade = pedido.todas() ? pontos.contar(p, c) : ordensDoPedido(p, c, pedido).size();
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("ponto", ponto);
        m.put("destino", s.codigo());
        m.put("destinoRotulo", ponto.get("destinoRotulo"));
        m.put("tipoTexto", s.tipoTexto());
        m.put("quantidade", quantidade);
        m.put("texto", rascunho(ponto, p, c, quantidade));
        m.put("textoOrigem", "Rascunho montado por regra");
        m.put("parametros", repo.parametros(n));
        m.put("amostraMinima", repo.parametro("AMOSTRA_MINIMA", 30));
        m.put("filtros", descreverFiltros(c));
        m.put("rotulo", ROTULO_SIMULADO);
        return m;
    }

    /**
     * Texto que acompanha o lote, por destino (docs/12, T12 passo 3, modo sem modelo). Nunca e mensagem ao cliente: a Aura
     * usa os modelos de mensagem da Vivo (CLAUDE.md, regra 9). O usuario edita antes de disparar.
     */
    String rascunho(Map<String, Object> ponto, AnalisePonto p, AnalisePonto.Contexto c, long quantidade) {
        String cab = "Ponto " + String.format("%02d", (Integer) ponto.get("numero")) + ", " + ponto.get("nome") + ". "
                + (quantidade == 1 ? "1 ordem" : quantidade + " ordens") + ", recorte: " + descreverFiltros(c) + ".";
        String corpo = " Recomendação: " + ponto.get("recomendacao") + " Critério da lista: " + p.regra(c)
                + " Segue a lista com o motivo de cada ordem. Base por ordem com data de corte " + c.corte().format(DIA) + ".";
        return switch ((String) ponto.get("destino")) {
            case "AURA" -> "Pedido de jornada para a Aura. " + cab + corpo
                    + " A mensagem ao cliente usa os modelos da Vivo; este texto não vai ao cliente.";
            case "MOTOR" -> "Pedido ao motor de alocação. " + cab + corpo;
            case "SAP" -> "Registro de evidência para o SAP, sem baixa. " + cab + corpo
                    + " A ferramenta não decide nem sugere baixa; a decisão é da Vivo, com a Contabilidade.";
            case "GESTAO_PARCEIROS" -> "Relato para a gestão de parceiros. " + cab + corpo;
            default -> "Chamado para a Torre. " + cab + corpo;
        };
    }

    /** Filtros em texto para o rascunho e para a caixa de saida: "cluster (RJ) RIO DE JANEIRO; grupo com divergência". */
    String descreverFiltros(AnalisePonto.Contexto c) {
        var partes = new ArrayList<String>();
        c.filtros().comoMapa().forEach((k, v) -> { if (v != null && !v.isEmpty()) partes.add(rotuloChave(k) + " " + String.join(", ", v)); });
        String g = c.param("grupo");
        if (g != null && !g.isBlank()) partes.add("grupo " + GRUPOS.getOrDefault(g, g));
        String per = c.param("periodo");
        if (per != null && !per.isBlank()) partes.add("período " + PERIODOS.getOrDefault(per, per));
        return partes.isEmpty() ? "base inteira" : String.join("; ", partes);
    }

    private static String rotuloChave(String k) {
        return switch (k) {
            case "tipoMaterial" -> "tipo de material";
            case "situacaoCliente" -> "situação do cliente";
            case "faixaIdade" -> "faixa de idade";
            case "uf" -> "UF";
            default -> k;
        };
    }

    /** Fatos da base sobre cada ordem no momento do lote: id interno, coleta, visitas e contatos. */
    private record Fato(long id, boolean coletada, Integer visitas, Integer contatos) {}

    private Map<String, Fato> fatos(List<String> ordens) {
        Map<String, Fato> r = new HashMap<>();
        jdbc.query("""
            select o.id, o.ordem_id_bi, o.coletado, o.qtde_tot_visita, o.qtde_contato_cliente
            from ordem o where o.ordem_id_bi = any(string_to_array(:ordens, ','))""",
                new MapSqlParameterSource("ordens", String.join(",", ordens)), rs -> {
                    r.put(rs.getString("ordem_id_bi"), new Fato(rs.getLong("id"), rs.getBoolean("coletado"),
                            (Integer) rs.getObject("qtde_tot_visita"), (Integer) rs.getObject("qtde_contato_cliente")));
                });
        return r;
    }

    /**
     * "Lote aberto": lote do mesmo ponto, com a ordem aceita, registrado depois da ultima carga da base por ordem. A carga
     * seguinte traz o desfecho e fecha o lote (decisao provisoria, docs/06).
     */
    private Set<String> emLoteAberto(int n, List<String> ordens) {
        return new HashSet<>(jdbc.queryForList("""
            select distinct o.ordem_id_bi from acao_lote l
              join acao_lote_ordem lo on lo.acao_lote_id = l.id join ordem o on o.id = lo.ordem_id
            where l.ponto_numero = :n and lo.aceita
              and l.criada_em > coalesce((select max(concluida_em) from carga where tipo = 'BI'), '-infinity'::timestamptz)
              and o.ordem_id_bi = any(string_to_array(:ordens, ','))""",
                new MapSqlParameterSource("n", n).addValue("ordens", String.join(",", ordens)), String.class));
    }

    @Transactional
    public Map<String, Object> registrar(int n, AnalisePonto.Contexto c, String query, Pedido pedido, String usuario) {
        AnalisePonto p = analise(n);
        LocalDate corte = c.corte();
        if (corte == null) throw new RecusaCarga(HttpStatus.CONFLICT, "Nenhuma base carregada.");
        var ponto = repo.ponto(n);
        var s = sistema(ponto);
        List<String> ordens = ordensDoPedido(p, c, pedido);
        var fatos = fatos(ordens);
        var desconhecidas = ordens.stream().filter(o -> !fatos.containsKey(o)).toList();
        if (!desconhecidas.isEmpty())
            throw new IllegalArgumentException((desconhecidas.size() == 1 ? "1 ordem não está" : desconhecidas.size() + " ordens não estão")
                    + " na base carregada. Recarregue a lista e prepare o lote de novo.");
        String texto = pedido.texto() == null ? "" : pedido.texto().strip();
        if (texto.length() > 20_000) throw new IllegalArgumentException("O texto passa de 20 mil caracteres.");

        // piloto: sorteio com semente gravada sobre a lista em ordem fixa, para poder refazer o sorteio depois
        Long semente = null;
        Map<String, String> grupo = new HashMap<>();
        List<String> enviar = ordens;
        if (pedido.piloto()) {
            if (ordens.size() < 2) throw new IllegalArgumentException("O piloto precisa de ao menos 2 ordens, uma em cada grupo.");
            semente = new SecureRandom().nextLong();
            var sorteio = new ArrayList<>(ordens);
            Collections.sort(sorteio);
            Collections.shuffle(sorteio, new Random(semente));
            int acao = (sorteio.size() + 1) / 2;
            for (int i = 0; i < sorteio.size(); i++) grupo.put(sorteio.get(i), i < acao ? "ACAO" : "CONTROLE");
            enviar = ordens.stream().filter(o -> "ACAO".equals(grupo.get(o))).toList();
        }

        Map<String, Object> parametros = new LinkedHashMap<>();
        for (var pr : repo.parametros(n)) parametros.put((String) pr.get("chave"), pr.get("valor") != null ? pr.get("valor") : pr.get("valorTexto"));

        var kh = new GeneratedKeyHolder();
        jdbc.update("""
            insert into acao_lote (frente, acao, filtros, qtd_ordens, usuario, ponto_numero, simulado, texto, semente, piloto,
                                   parametros, data_corte)
            values (:frente, :acao, :filtros, :qtd, :usuario, :ponto, true, :texto, :semente, :piloto, cast(:parametros as jsonb), :corte)""",
                new MapSqlParameterSource().addValue("frente", ponto.get("frente")).addValue("acao", acao(n))
                        .addValue("filtros", query == null ? "" : query).addValue("qtd", ordens.size()).addValue("usuario", usuario)
                        .addValue("ponto", n).addValue("texto", texto).addValue("semente", semente).addValue("piloto", pedido.piloto())
                        .addValue("parametros", escrever(parametros)).addValue("corte", corte), kh, new String[]{"id"});
        long lote = Objects.requireNonNull(kh.getKey()).longValue();

        // resposta do sistema simulado, so para o grupo de acao
        var noRecorte = pedido.todas() ? new HashSet<>(ordens) : pontos.naLista(p, c, enviar);
        var aberto = emLoteAberto(n, enviar);
        var enviadas = enviar.stream().map(o -> new SistemaSimulado.OrdemEnviada(o, noRecorte.contains(o), fatos.get(o).coletada(),
                aberto.contains(o))).toList();
        var resposta = s.receber(new SistemaSimulado.Envio(lote, n, acao(n), enviadas, parametros, texto));
        Map<String, SistemaSimulado.Resultado> porOrdem = new HashMap<>();
        resposta.resultados().forEach(r -> porOrdem.put(r.ordem(), r));

        var linhas = new ArrayList<MapSqlParameterSource>(ordens.size());
        for (String o : ordens) {
            var f = fatos.get(o);
            var r = porOrdem.get(o);
            linhas.add(new MapSqlParameterSource().addValue("lote", lote).addValue("ordem", f.id()).addValue("grupo", grupo.get(o))
                    .addValue("coletado", f.coletada()).addValue("visitas", f.visitas()).addValue("contatos", f.contatos())
                    .addValue("aceita", r == null ? null : r.aceita()).addValue("motivo", r == null ? null : r.motivo()));
        }
        jdbc.batchUpdate("""
            insert into acao_lote_ordem (acao_lote_id, ordem_id, grupo, coletado_no_lote, visitas_no_lote, contatos_no_lote,
                                         aceita, motivo_recusa)
            values (:lote, :ordem, :grupo, :coletado, :visitas, :contatos, :aceita, :motivo)""", linhas.toArray(MapSqlParameterSource[]::new));

        long aceitas = resposta.aceitas();
        String situacao = aceitas == enviar.size() ? "ACEITO" : aceitas == 0 ? "RECUSADO" : "ACEITO_PARCIAL";
        Long seq = jdbc.getJdbcTemplate().queryForObject("select nextval('integracao_protocolo_seq')", Long.class);
        String protocolo = "SIM-" + s.codigo() + "-" + String.format("%06d", seq);
        Map<String, Long> motivos = new TreeMap<>();
        var recusas = new ArrayList<Map<String, Object>>();
        for (var r : resposta.resultados()) if (!r.aceita()) {
            motivos.merge(r.motivo(), 1L, Long::sum);
            recusas.add(Map.of("ordem", r.ordem(), "motivo", r.motivo()));
        }

        Map<String, Object> enviado = new LinkedHashMap<>();
        enviado.put("ponto", n);
        enviado.put("acao", acao(n));
        enviado.put("destino", s.codigo());
        enviado.put("quantidade", enviar.size());
        enviado.put("ordens", enviar);
        enviado.put("parametros", parametros);
        enviado.put("recorte", descreverFiltros(c));
        enviado.put("texto", texto);
        enviado.put("piloto", pedido.piloto());
        Map<String, Object> resp = new LinkedHashMap<>();
        resp.put("protocolo", protocolo);
        resp.put("situacao", situacao);
        resp.put("mensagem", resposta.mensagem());
        resp.put("aceitas", aceitas);
        resp.put("recusadas", enviar.size() - aceitas);
        resp.put("motivos", motivos);
        resp.put("recusas", recusas);
        resp.put("recebidoEm", Instant.now().toString());
        var ki = new GeneratedKeyHolder();
        jdbc.update("""
            insert into integracao_simulada (acao_lote_id, sistema, enviado, resposta, situacao, protocolo)
            values (:lote, :sistema, cast(:enviado as jsonb), cast(:resposta as jsonb), :situacao, :protocolo)""",
                new MapSqlParameterSource().addValue("lote", lote).addValue("sistema", s.codigo()).addValue("enviado", escrever(enviado))
                        .addValue("resposta", escrever(resp)).addValue("situacao", situacao).addValue("protocolo", protocolo),
                ki, new String[]{"id"});

        Map<String, Object> m = new LinkedHashMap<>();
        m.put("lote", lote);
        m.put("integracao", Objects.requireNonNull(ki.getKey()).longValue());
        m.put("sistema", s.codigo());
        m.put("sistemaRotulo", ponto.get("destinoRotulo"));
        m.put("protocolo", protocolo);
        m.put("situacao", situacao);
        m.put("mensagem", resposta.mensagem());
        m.put("ordens", ordens.size());
        m.put("enviadas", enviar.size());
        m.put("aceitas", aceitas);
        m.put("recusadas", enviar.size() - aceitas);
        m.put("motivos", motivos);
        m.put("piloto", pedido.piloto());
        m.put("grupoAcao", pedido.piloto() ? enviar.size() : null);
        m.put("grupoControle", pedido.piloto() ? ordens.size() - enviar.size() : null);
        m.put("semente", semente == null ? null : String.valueOf(semente));
        m.put("csv", "/api/lotes/" + lote + "/csv");
        m.put("rotulo", ROTULO_SIMULADO);
        return m;
    }

    static String acao(int n) { return "PONTO_" + String.format("%02d", n); }

    private String escrever(Object o) {
        try { return json.writeValueAsString(o); } catch (JsonProcessingException e) { throw new IllegalStateException(e); }
    }

    /** Linhas do CSV do lote: uma por ordem, com o grupo do piloto e a resposta do sistema simulado. */
    public List<Map<String, Object>> linhasCsv(long lote) {
        var linhas = jdbc.queryForList("""
            select l.id lote, l.ponto_numero ponto, o.ordem_id_bi ordem, coalesce(lo.grupo, '') grupo,
                   case when lo.grupo = 'CONTROLE' then 'nao' else 'sim' end enviada,
                   case when lo.aceita is null then '' when lo.aceita then 'sim' else 'nao' end aceita,
                   coalesce(lo.motivo_recusa, '') motivo_recusa, o.cluster, o.uf, o.idade_meses,
                   lo.coletado_no_lote, lo.visitas_no_lote, lo.contatos_no_lote,
                   i.sistema, i.protocolo, 'Integração simulada' integracao
            from acao_lote l join acao_lote_ordem lo on lo.acao_lote_id = l.id join ordem o on o.id = lo.ordem_id
              left join integracao_simulada i on i.acao_lote_id = l.id
            where l.id = :id order by lo.grupo nulls first, o.ordem_id_bi""", new MapSqlParameterSource("id", lote));
        if (linhas.isEmpty()) throw new RecusaCarga(HttpStatus.NOT_FOUND, "O lote " + lote + " não existe.");
        return linhas;
    }

    public String prefixoArquivo() { return BaseService.FICTICIA.equals(base.tipoBase()) ? "recupera_base_ficticia_" : "recupera_"; }
}
