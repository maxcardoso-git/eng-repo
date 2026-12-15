package br.com.eng.recupera.painel;

import br.com.eng.recupera.base.BaseService;
import br.com.eng.recupera.base.RecusaCarga;
import br.com.eng.recupera.filtro.FiltroParams;
import br.com.eng.recupera.ponto.AnalisePonto;
import br.com.eng.recupera.ponto.Ponto15;
import br.com.eng.recupera.ponto.PontoRepository;
import br.com.eng.recupera.ponto.PontoService;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.springframework.web.bind.annotation.*;

import java.sql.Date;
import java.sql.Timestamp;
import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneId;
import java.util.*;

/**
 * Ordem (T6): linha do tempo com a fonte de cada item (base por ordem, eventos, Aura, cerca), perfil e potencial, pontos em
 * que aparece e o historico para o encerramento. Dado pessoal fica de fora: sem telefone, e-mail, endereco ou coordenada.
 * Da Aura, so se o telefone e valido e se ha e-mail; do domicilio, so o tipo e a cidade.
 */
@RestController
public class OrdemController {
    private static final ZoneId SP = ZoneId.of("America/Sao_Paulo");
    private final NamedParameterJdbcTemplate jdbc;
    private final BaseService base;
    private final PontoService pontos;
    private final PontoRepository repo;
    private final Ponto15 p15;

    public OrdemController(NamedParameterJdbcTemplate jdbc, BaseService base, PontoService pontos, PontoRepository repo, Ponto15 p15) {
        this.jdbc = jdbc; this.base = base; this.pontos = pontos; this.repo = repo; this.p15 = p15;
    }

    private static Map<String, Object> item(Object quando, String tipo, String titulo, String detalhe, String fonte, boolean alerta) {
        Map<String, Object> m = new LinkedHashMap<>();
        Instant inst = null;
        boolean temHora = false;
        if (quando instanceof Timestamp t) {
            inst = t.toInstant();
            temHora = !inst.atZone(SP).toLocalTime().equals(java.time.LocalTime.MIDNIGHT);   // so a data: sem hora
        }
        else if (quando instanceof Date d) inst = d.toLocalDate().atStartOfDay(SP).toInstant();
        else if (quando instanceof LocalDate d) inst = d.atStartOfDay(SP).toInstant();
        m.put("quando", inst);
        m.put("data", inst == null ? null : inst.atZone(SP).toLocalDate());
        m.put("hora", temHora ? inst.atZone(SP).toLocalTime().withNano(0).toString().substring(0, 5) : null);
        m.put("tipo", tipo);
        m.put("titulo", titulo);
        m.put("detalhe", detalhe);
        m.put("fonte", fonte);
        m.put("alerta", alerta);
        return m;
    }

    private static String rotuloResultado(String motivo, String resultado) {
        if (resultado == null) return "sem resultado registrado";
        return resultado.charAt(0) + resultado.substring(1).toLowerCase();
    }

    @GetMapping("/api/ordens/{id}")
    public Map<String, Object> ordem(@PathVariable String id, @RequestParam MultiValueMap<String, String> q,
                                     @RequestParam(required = false) Integer ponto) {
        var linhas = jdbc.queryForList("""
            select o.*, pi.nome_normalizado parceiro_inicial, pf.nome_normalizado parceiro_final, pc.nome_normalizado parceiro_coleta,
                   pe.nome perfil_nome, array_to_string(o.p15_itens, ',') p15_itens_txt
            from ordem o
            left join parceiro pi on pi.id = o.parceiro_inicial_id
            left join parceiro pf on pf.id = o.parceiro_final_id
            left join parceiro pc on pc.id = o.parceiro_coleta_id
            left join perfil pe on pe.codigo = o.perfil
            where o.ordem_id_bi = :id""", Map.of("id", id));
        if (linhas.isEmpty()) throw new RecusaCarga(HttpStatus.NOT_FOUND, "A ordem " + id + " não está na base carregada.");
        var o = linhas.get(0);
        long oid = ((Number) o.get("id")).longValue();
        var p = Map.of("oid", oid);

        Map<String, Object> cab = new LinkedHashMap<>();
        cab.put("ordem", o.get("ordem_id_bi"));
        for (String[] k : new String[][]{{"cluster", "cluster"}, {"regional", "regional"}, {"uf", "uf"}, {"cidade", "cidade"},
                {"situacaoCliente", "situacao_cliente"}, {"situacaoAgendamento", "situacao_agendamento"}, {"tipoDomicilio", "tipo_domicilio"},
                {"tipoMaterial", "tipo_material"}, {"equipamentos", "qtde_equip"}, {"dataDesconexao", "data_desconexao"},
                {"idadeMeses", "idade_meses"}, {"faixaIdade", "faixa_idade"}, {"fase", "fase_derivada"}, {"coletado", "coletado"},
                {"dataColeta", "data_coleta"}, {"canalRetencao", "canal_retencao"}, {"statusRetencao", "status_retencao"},
                {"visitas", "qtde_tot_visita"}, {"contatos", "qtde_contato_cliente"}, {"disparosAura", "contatos_aura"},
                {"parceiroInicial", "parceiro_inicial"}, {"parceiroAtual", "parceiro_final"}, {"parceiroColeta", "parceiro_coleta"},
                {"parceirosDistintos", "parceiros_distintos"}, {"devolvidoSegundoAura", "devolvido_segundo_aura"}})
            cab.put(k[0], o.get(k[1]));

        // linha do tempo
        var t = new ArrayList<Map<String, Object>>();
        String bo = "Base por ordem";
        t.add(item(o.get("data_desconexao"), "DESCONEXAO", "Desconexão", "Tipo de material " + Objects.toString(o.get("tipo_material"), "não informado")
                + ", " + Objects.toString(o.get("qtde_equip"), "0") + " equipamento(s).", bo, false));
        if (o.get("data_envio_motor") != null) t.add(item(o.get("data_envio_motor"), "MOTOR", "Enviada ao motor de alocação", null, bo, false));
        if (o.get("data_despacho") != null) t.add(item(o.get("data_despacho"), "DESPACHO", "Despacho",
                o.get("parceiro_inicial") == null ? null : "Parceiro inicial: " + o.get("parceiro_inicial") + ".", bo, false));
        jdbc.query("""
            select t.numero, t.data, t.resultado, t.motivo, t.sucesso, p.nome_normalizado parceiro
            from tentativa t left join parceiro p on p.id = t.parceiro_id where t.ordem_id = :oid and t.fonte = 'BI' order by t.numero""", p, rs -> {
            int nn = rs.getInt("numero");
            String titulo = (nn >= 4 ? "Última visita (acima da 3ª)" : nn + "ª visita") + (rs.getString("parceiro") == null ? "" : ", " + rs.getString("parceiro"));
            t.add(item(rs.getDate("data"), "VISITA", titulo, rotuloResultado(rs.getString("motivo"), rs.getString("resultado")) + ".",
                    bo, !rs.getBoolean("sucesso")));
        });
        if (o.get("data_retencao_agendamento") != null && o.get("canal_retencao") != null && !"PAP".equals(o.get("canal_retencao")))
            t.add(item(o.get("data_retencao_agendamento"), "RETENCAO", "Escolheu " + ("LOJA".equals(o.get("canal_retencao")) ? "loja" : "Correios"),
                    "DATA_RETENCAO_AGENDAMENTO, leitura a confirmar. Situação: " + Objects.toString(o.get("status_retencao"), "não informada") + ".", bo, false));
        if (Boolean.TRUE.equals(o.get("coletado")))
            t.add(item(o.get("data_coleta"), "COLETA", "Coleta", o.get("parceiro_coleta") == null ? null : "Parceiro: " + o.get("parceiro_coleta") + ".", bo, false));
        if (o.get("data_devolucao_cd") != null) t.add(item(o.get("data_devolucao_cd"), "CD", "Devolução ao CD", null, bo, false));

        jdbc.query("""
            select e.data_evento, e.evento, e.status, e.categoria, e.erro_sistema, d.resultado, d.erro, d.nome_opl
            from evento e left join evento_despacho d on d.evento_id = e.id
            where e.ordem_id = :oid and e.duplicado_de is null order by e.data_evento""", p, rs -> {
            boolean erro = rs.getBoolean("erro_sistema") || "ERR".equals(rs.getString("resultado"));
            String det = rs.getString("status");
            if (erro && rs.getString("erro") != null) det = (det == null ? "" : det + ". ") + "Erro: " + rs.getString("erro");
            t.add(item(rs.getTimestamp("data_evento"), erro ? "ERRO" : Objects.toString(rs.getString("categoria"), "OUTRO"),
                    rs.getString("evento"), det, "Eventos", erro));
        });
        jdbc.query("""
            select disparo_em, status, status_normalizado, telefone_valido, tem_email, data_selecionada
            from contato_aura where ordem_id = :oid order by disparo_em""", p, rs -> {
            var det = new ArrayList<String>();
            det.add(Boolean.TRUE.equals(rs.getObject("telefone_valido")) ? "telefone válido" : "telefone inválido ou ausente");
            det.add(rs.getBoolean("tem_email") ? "e-mail disponível" : "sem e-mail");
            if (rs.getDate("data_selecionada") != null) det.add("data escolhida " + rs.getDate("data_selecionada").toLocalDate().format(java.time.format.DateTimeFormatter.ofPattern("dd/MM/yyyy")));
            t.add(item(rs.getTimestamp("disparo_em"), "JORNADA", "Jornada Aura: " + Objects.toString(rs.getString("status"), "sem status"),
                    String.join(", ", det) + ".", "Aura", "JA_DEVOLVIDO".equals(rs.getString("status_normalizado")) && !Boolean.TRUE.equals(o.get("coletado"))));
        });
        jdbc.query("""
            select t.ocorrido_em, t.ocorrencia, t.posicao, t.distancia_m, t.raio_m, t.insucesso,
                   coalesce(p.nome_normalizado, t.transportadora) parceiro
            from ocorrencia_toolbox t left join parceiro p on p.id = t.parceiro_id where t.ordem_id = :oid order by t.ocorrido_em""", p, rs -> {
            String pos = switch (Objects.toString(rs.getString("posicao"), "")) {
                case "DENTRO" -> "dentro do raio";
                case "FORA" -> "fora do raio" + (rs.getObject("distancia_m") == null ? "" : " (" + Math.round(rs.getDouble("distancia_m"))
                        + " m; raio " + rs.getInt("raio_m") + " m)");
                case "SEM_COORDENADAS" -> "sem coordenadas";
                default -> "posição não informada";
            };
            t.add(item(rs.getTimestamp("ocorrido_em"), "OCORRENCIA", "Cerca: " + Objects.toString(rs.getString("ocorrencia"), "ocorrência")
                    + (rs.getString("parceiro") == null ? "" : ", " + rs.getString("parceiro")), "Visita " + pos + ".", "Cerca",
                    !"DENTRO".equals(rs.getString("posicao"))));
        });
        t.sort(Comparator.comparing((Map<String, Object> m) -> (Instant) m.get("quando"), Comparator.nullsLast(Comparator.naturalOrder())));

        // perfil e potencial
        Map<String, Object> perfil = new LinkedHashMap<>();
        perfil.put("codigo", o.get("perfil"));
        perfil.put("nome", o.get("perfil_nome"));
        perfil.put("potencial", o.get("potencial"));
        perfil.put("tentativa", o.get("potencial_tentativa"));
        perfil.put("base", o.get("potencial_base"));
        perfil.put("coletadas", o.get("potencial_coletadas"));
        perfil.put("fonte", o.get("potencial_fonte"));
        perfil.put("variaveis", List.of(
                Map.of("rotulo", "Situação do cliente", "valor", Objects.toString(o.get("situacao_cliente"), "não informada"), "campo", "SITUACAO_CLIENTE"),
                Map.of("rotulo", "Agendamento", "valor", Objects.toString(o.get("situacao_agendamento"), "não informado"), "campo", "SITUACAO_AGENDAMENTO"),
                Map.of("rotulo", "Tipo de domicílio", "valor", Objects.toString(o.get("tipo_domicilio"), "INDEFINIDO"), "campo", "COMPLEMENTO e BLOCO"),
                Map.of("rotulo", "Capital ou interior", "valor", Objects.toString(o.get("regiao"), "não informado"), "campo", "CLUSTER"),
                Map.of("rotulo", "Resultado da última visita", "valor", ultimo((String) o.get("ultimo_insucesso")), "campo", "STATUS_COLETA_VIS1 a VIS_M3"),
                Map.of("rotulo", "Visitas feitas", "valor", Objects.toString(o.get("qtde_tot_visita"), "0"), "campo", "QTDE_TOT_VISITA")));

        var semFiltro = new AnalisePonto.Contexto(FiltroParams.de(new LinkedMultiValueMap<>()), new LinkedMultiValueMap<>(), base.dataCorte());
        Map<String, Object> r = new LinkedHashMap<>();
        r.put("ordem", cab);
        r.put("linha", t);
        r.put("perfil", perfil);
        r.put("pontos", pontos.pontosDaOrdem(oid, semFiltro));

        // historico para o encerramento (ponto 15)
        if (o.get("p15_grupo") != null || "historico".equals(q.getFirst("visao"))) {
            int nv = repo.parametro("REGUA_N_VISITAS", 3), np = repo.parametro("REGUA_N_PARCEIROS", 2);
            Set<String> abertos = new HashSet<>();
            String itensTxt = (String) o.get("p15_itens_txt");
            if (itensTxt != null && !itensTxt.isBlank()) abertos.addAll(Arrays.asList(itensTxt.split(",")));
            boolean naFaixa = o.get("p15_grupo") != null;
            var itens = new ArrayList<Map<String, Object>>();
            boolean teveContato = o.get("primeiro_contato_em") != null || ((Number) o.get("qtde_contato_cliente")).intValue() > 0;
            itens.add(itemChecklist("CONTATO", "Teve contato", naFaixa ? !abertos.contains("CONTATO") : teveContato,
                    "Contatos registrados: " + o.get("qtde_contato_cliente") + "; disparos da Aura: " + o.get("contatos_aura") + "."));
            itens.add(itemChecklist("VISITAS", nv + " ou mais visitas", ((Number) o.get("qtde_tot_visita")).intValue() >= nv,
                    "Visitas feitas: " + o.get("qtde_tot_visita") + "."));
            itens.add(itemChecklist("PARCEIROS", np + " ou mais parceiros", ((Number) o.get("parceiros_distintos")).intValue() >= np,
                    "Parceiros distintos: " + o.get("parceiros_distintos") + "."));
            itens.add(itemChecklist("ERRO_DESPACHO", "Nenhum erro de despacho sem redespacho", !Boolean.TRUE.equals(o.get("erro_despacho_pendente")),
                    Boolean.TRUE.equals(o.get("erro_despacho_pendente")) ? "Há erro de despacho sem despacho aceito depois." : "Sem erro pendente."));
            var div = new ArrayList<String>();
            if (Boolean.TRUE.equals(o.get("devolvido_segundo_aura")) && !Boolean.TRUE.equals(o.get("coletado")))
                div.add("A Aura registra \"Cliente já devolveu\" e a base por ordem não tem coleta.");
            Map<String, Object> h = new LinkedHashMap<>();
            h.put("naFaixa", naFaixa);
            h.put("grupo", o.get("p15_grupo"));
            h.put("grupoRotulo", o.get("p15_grupo") == null ? null : Ponto15.rotuloGrupo((String) o.get("p15_grupo")));
            h.put("idadeEncerramento", repo.parametro("IDADE_ENCERRAMENTO_MESES", 25));
            h.put("itens", itens);
            h.put("divergencias", div);
            h.put("regra", p15.regra(semFiltro));
            r.put("historico", h);
        }

        if (ponto != null && pontos.pronto(ponto)) {
            var ctx = new AnalisePonto.Contexto(FiltroParams.de(q), q, base.dataCorte());
            Map<String, Object> nav = new LinkedHashMap<>();
            nav.put("ponto", ponto);
            nav.put("nome", repo.ponto(ponto).get("nome"));
            nav.put("posicao", pontos.posicao(pontos.analise(ponto), ctx, id));
            r.put("navegacao", nav);
        }
        r.put("campos", List.of("ORDEM DESCONEXÃO", "DATA_DESCONEXAO", "DATA_DESPACHO", "DATA_VIS1 a DATA_VIS_M3", "EMPRESA_VIS1 a EMPRESA_VIS_M3",
                "STATUS_COLETA_VIS1 a STATUS_COLETA_VIS_M3", "DATA_COLETA", "DATA_DEVOLUCAO_CD", "Eventos: EVENTO, STATUS, DATA_INPUT",
                "Aura: Data de envio, status, telefone válido, email", "Cerca: Última Ocorrência, Status, Distância (metros)"));
        r.put("fonte", "ordem, tentativa, evento, evento_despacho, contato_aura, ocorrencia_toolbox");
        r.putAll(pontos.rodape(semFiltro));
        return r;
    }

    private static String ultimo(String m) {
        if (m == null) return "não informado";
        return switch (m) { case "NENHUM" -> "sem visita"; case "AUSENCIA" -> "cliente ausente"; case "ENDERECO" -> "endereço";
            case "RECUSA" -> "recusa"; default -> "outro insucesso"; };
    }

    private static Map<String, Object> itemChecklist(String chave, String rotulo, boolean ok, String detalhe) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("chave", chave);
        m.put("rotulo", rotulo);
        m.put("ok", ok);
        m.put("detalhe", detalhe);
        return m;
    }
}
