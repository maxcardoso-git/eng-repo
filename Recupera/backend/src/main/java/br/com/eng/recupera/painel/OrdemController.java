package br.com.eng.recupera.painel;

import br.com.eng.recupera.base.BaseService;
import br.com.eng.recupera.base.RecusaCarga;
import br.com.eng.recupera.filtro.FiltroParams;
import br.com.eng.recupera.ponto.AnalisePonto;
import br.com.eng.recupera.ponto.Ponto15;
import br.com.eng.recupera.ponto.PontoRepository;
import br.com.eng.recupera.ponto.PontoService;
import br.com.eng.recupera.exportacao.Csv;
import br.com.eng.recupera.ponto.Texto;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.springframework.web.bind.annotation.*;

import java.nio.charset.StandardCharsets;
import java.sql.Date;
import java.sql.Timestamp;
import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneId;
import java.time.temporal.ChronoUnit;
import java.util.*;

/**
 * Ordem (docs/15, secao 5.7): etiquetas, linha do tempo unica com a fonte de cada item (base por ordem, eventos, Aura,
 * cerca), leitura da ordem, acao sugerida por gatilho, acoes registradas e o historico para o encerramento. Dado pessoal fica de fora: sem telefone, e-mail, endereco ou coordenada.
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
    private final TrocaParceiro troca;

    public OrdemController(NamedParameterJdbcTemplate jdbc, BaseService base, PontoService pontos, PontoRepository repo, Ponto15 p15,
                           TrocaParceiro troca) {
        this.troca = troca;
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

    @GetMapping("/api/ordens/{id}")
    public Map<String, Object> ordem(@PathVariable String id, @RequestParam MultiValueMap<String, String> q,
                                     @RequestParam(required = false) Integer ponto) {
        var linhas = jdbc.queryForList("""
            select o.*, pi.nome_normalizado parceiro_inicial, pf.nome_normalizado parceiro_final, pc.nome_normalizado parceiro_coleta,
                   pe.nome perfil_nome, co.nome comportamento_nome, array_to_string(o.p15_itens, ',') p15_itens_txt
            from ordem o
            left join parceiro pi on pi.id = o.parceiro_inicial_id
            left join parceiro pf on pf.id = o.parceiro_final_id
            left join parceiro pc on pc.id = o.parceiro_coleta_id
            left join perfil pe on pe.codigo = o.perfil
            left join comportamento co on co.codigo = o.comportamento
            where o.ordem_id_bi = :id""", Map.of("id", id));
        if (linhas.isEmpty()) throw new RecusaCarga(HttpStatus.NOT_FOUND, "A ordem " + id + " não está na base carregada.");
        var o = linhas.get(0);
        long oid = ((Number) o.get("id")).longValue();
        var p = Map.of("oid", oid);
        LocalDate corte = base.dataCorte();

        Map<String, Object> cab = new LinkedHashMap<>();
        cab.put("ordem", o.get("ordem_id_bi"));
        for (String[] k : new String[][]{{"cluster", "cluster"}, {"regional", "regional"}, {"uf", "uf"},
                {"situacaoCliente", "situacao_cliente"}, {"situacaoAgendamento", "situacao_agendamento"}, {"tipoDomicilio", "tipo_domicilio"},
                {"tipoMaterial", "tipo_material"}, {"equipamentos", "qtde_equip"}, {"dataDesconexao", "data_desconexao"},
                {"idadeMeses", "idade_meses"}, {"faixaIdade", "faixa_idade"}, {"fase", "fase_derivada"}, {"coletado", "coletado"},
                {"dataColeta", "data_coleta"}, {"canalRetencao", "canal_retencao"}, {"statusRetencao", "status_retencao"},
                {"visitas", "qtde_tot_visita"}, {"contatos", "qtde_contato_cliente"}, {"disparosAura", "contatos_aura"},
                {"parceirosDistintos", "parceiros_distintos"}, {"devolvidoSegundoAura", "devolvido_segundo_aura"}})
            cab.put(k[0], o.get(k[1]));
        cab.put("cidade", Rotulos.nome((String) o.get("cidade")));
        cab.put("tipo", Rotulos.tipo((String) o.get("situacao_cliente")));
        cab.put("faseNome", Rotulos.fase((String) o.get("faixa_idade")));
        cab.put("domicilio", domicilio((String) o.get("tipo_domicilio")));
        cab.put("equipamento", Rotulos.EQUIPAMENTO.get(n(o.get("qtde_iptv")) > 0 ? "HGU_IPTV" : "HGU"));
        cab.put("parceiroInicial", Rotulos.nome((String) o.get("parceiro_inicial")));
        cab.put("parceiroAtual", Rotulos.nome((String) o.get("parceiro_final")));
        cab.put("parceiroColeta", Rotulos.nome((String) o.get("parceiro_coleta")));

        var t = linhaDoTempo(o, oid, corte);

        var semFiltro = new AnalisePonto.Contexto(FiltroParams.de(new LinkedMultiValueMap<>()), new LinkedMultiValueMap<>(), corte);
        Map<String, Object> r = new LinkedHashMap<>();
        r.put("ordem", cab);
        r.put("linha", t);
        r.put("leitura", leitura(o, oid));
        var situacoes = pontos.pontosDaOrdem(oid, semFiltro);
        r.put("acoes", sugeridas(situacoes));
        // sugestao de parceiro na troca (docs/15, secao 5.11): so para a ordem no gatilho "Mesmo parceiro sem sucesso"
        if (situacoes.stream().anyMatch(s -> ((Number) s.get("numero")).intValue() == 8)) {
            var sug = troca.sugestao((String) o.get("cluster"), (String) o.get("parceiro_final"));
            if (sug != null) {
                sug.put("aviso", TrocaParceiro.TEXTO);
                sug.put("semClassificacao", TrocaParceiro.SEM_CLASSIFICACAO);
                @SuppressWarnings("unchecked") var l = (Map<String, Object>) r.get("leitura");
                l.put("troca", sug);
            }
        }
        r.put("registradas", registradas(id));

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

    /**
     * Linha do tempo unica (docs/15, secao 5.7): desconexao, despachos, contatos e visitas, juntando as tres bases. A visita da
     * base por ordem, o evento de visita e a ocorrencia da cerca do mesmo dia viram uma linha so, com a distancia ao endereco;
     * o disparo da Aura absorve o evento de jornada do mesmo dia. Ordem em aberto termina com os dias sem registro.
     */
    private List<Map<String, Object>> linhaDoTempo(Map<String, Object> o, long oid, LocalDate corte) {
        var p = Map.of("oid", oid);
        var t = new ArrayList<Map<String, Object>>();
        String bo = "Base por ordem";
        String canal = (String) o.get("canal_retencao");
        LocalDate escolha = data(o.get("data_retencao_agendamento"));
        boolean escolheuCanal = escolha != null && ("LOJA".equals(canal) || "CORREIOS".equals(canal));

        t.add(item(o.get("data_desconexao"), "DESCONEXAO", "Cliente " + ("INADIMPLENTE".equals(o.get("situacao_cliente")) ? "inadimplente"
                : "ADIMPLENTE".equals(o.get("situacao_cliente")) ? "adimplente" : "sem tipo informado")
                + ("AGENDADO".equals(o.get("situacao_agendamento")) ? ", com agendamento" : ", sem agendamento"), null, bo, false));

        // despachos: eventos; sem evento, a data da base por ordem
        String[] anterior = {null};
        int[] despachos = {0};
        jdbc.query("""
            select e.data_evento, e.evento, e.status, e.erro_sistema, d.resultado, d.erro, d.nome_opl
            from evento e left join evento_despacho d on d.evento_id = e.id
            where e.ordem_id = :oid and e.duplicado_de is null and e.categoria = 'DESPACHO' order by e.data_evento, e.id""", p, rs -> {
            boolean erro = rs.getBoolean("erro_sistema") || "ERR".equals(rs.getString("resultado"));
            String par = Rotulos.nome(parceiroDoDespacho(rs.getString("evento"), rs.getString("nome_opl")));
            String titulo = erro ? "Erro no despacho" + (par == null ? "" : " para " + par)
                    : anterior[0] == null ? "Enviada para " + artigo(par)
                    : anterior[0].equals(par) ? "Despachada de novo para " + artigo(par) : "Trocada para " + par;
            String det = erro && rs.getString("erro") != null ? "erro: " + rs.getString("erro").toLowerCase()
                    : rs.getString("status") == null ? null : rs.getString("status").toLowerCase();
            t.add(item(rs.getTimestamp("data_evento"), "DESPACHO", titulo, det, "Eventos", erro));
            if (!erro && par != null) anterior[0] = par;
            despachos[0]++;
        });
        if (despachos[0] == 0 && o.get("data_despacho") != null) t.add(item(o.get("data_despacho"), "DESPACHO",
                o.get("parceiro_inicial") == null ? "Despachada" : "Enviada para " + artigo(Rotulos.nome((String) o.get("parceiro_inicial"))),
                null, bo, false));

        // contatos: disparos da Aura (com a escolha de loja ou Correios do mesmo dia); jornada sem disparo no dia entra sozinha
        Set<LocalDate> diasAura = new HashSet<>();
        boolean[] escolhaNaAura = {false};
        jdbc.query("select disparo_em, status_normalizado, telefone_valido from contato_aura where ordem_id = :oid order by disparo_em", p, rs -> {
            LocalDate dia = rs.getTimestamp("disparo_em").toInstant().atZone(SP).toLocalDate();
            diasAura.add(dia);
            String st = rs.getString("status_normalizado");
            String titulo;
            if ("AGENDOU".equals(st) && escolheuCanal && dia.equals(escolha)) {
                titulo = "Aura: cliente respondeu e escolheu devolver " + ("LOJA".equals(canal) ? "na loja" : "nos Correios");
                escolhaNaAura[0] = true;
            } else if ("AGENDOU".equals(st)) titulo = "Aura: cliente respondeu e agendou a coleta";
            else if ("JA_DEVOLVIDO".equals(st)) titulo = "Aura: cliente diz que já devolveu";
            else titulo = "Aura: cliente não respondeu";
            String det = Boolean.FALSE.equals(rs.getObject("telefone_valido")) ? "telefone inválido" : null;
            t.add(item(rs.getTimestamp("disparo_em"), "CONTATO", titulo, det, "Aura", "JA_DEVOLVIDO".equals(st) && !Boolean.TRUE.equals(o.get("coletado"))));
        });
        jdbc.query("""
            select data_evento, status from evento where ordem_id = :oid and duplicado_de is null and categoria = 'JORNADA'
            order by data_evento""", p, rs -> {
            LocalDate dia = rs.getTimestamp("data_evento").toInstant().atZone(SP).toLocalDate();
            if (diasAura.contains(dia)) return;
            t.add(item(rs.getTimestamp("data_evento"), "CONTATO", "Jornada Aura: " + Objects.toString(rs.getString("status"), "sem status").toLowerCase(),
                    null, "Eventos", false));
        });
        if (escolheuCanal && !escolhaNaAura[0]) t.add(item(escolha, "CONTATO",
                "Escolheu devolver " + ("LOJA".equals(canal) ? "na loja" : "nos Correios"), null, bo, false));

        // visitas: cerca do dia (distancia e raio), base por ordem e evento de visita, uma linha por dia
        Map<LocalDate, Map<String, Object>> cerca = new LinkedHashMap<>();
        jdbc.query("""
            select t.ocorrido_em, t.ocorrencia, t.posicao, t.distancia_m, t.raio_m, coalesce(p.nome_normalizado, t.transportadora) parceiro
            from ocorrencia_toolbox t left join parceiro p on p.id = t.parceiro_id where t.ordem_id = :oid order by t.ocorrido_em""", p, rs -> {
            Map<String, Object> c = new HashMap<>();
            c.put("quando", rs.getTimestamp("ocorrido_em"));
            c.put("ocorrencia", rs.getString("ocorrencia"));
            c.put("posicao", rs.getString("posicao"));
            c.put("distancia", rs.getObject("distancia_m") == null ? null : rs.getDouble("distancia_m"));
            c.put("raio", rs.getObject("raio_m") == null ? null : rs.getInt("raio_m"));
            c.put("parceiro", rs.getString("parceiro"));
            cerca.putIfAbsent(rs.getTimestamp("ocorrido_em").toInstant().atZone(SP).toLocalDate(), c);
        });
        Set<LocalDate> diasVisita = new HashSet<>();
        boolean[] raioDito = {false};
        jdbc.query("""
            select t.data, t.resultado, p.nome_normalizado parceiro
            from tentativa t left join parceiro p on p.id = t.parceiro_id where t.ordem_id = :oid and t.fonte = 'BI' and t.data is not null
            order by t.numero""", p, rs -> {
            LocalDate dia = rs.getDate("data").toLocalDate();
            diasVisita.add(dia);
            var c = cerca.remove(dia);
            String par = rs.getString("parceiro") != null ? rs.getString("parceiro") : c == null ? null : (String) c.get("parceiro");
            t.add(visita(c == null ? rs.getDate("data") : c.get("quando"), par, resultadoVisita(rs.getString("resultado")), c, raioDito,
                    c == null ? bo : "Base por ordem e cerca"));
        });
        for (var e : cerca.entrySet()) {
            diasVisita.add(e.getKey());
            var c = e.getValue();
            t.add(visita(c.get("quando"), (String) c.get("parceiro"), resultadoVisita((String) c.get("ocorrencia")), c, raioDito, "Cerca"));
        }
        jdbc.query("""
            select data_evento, status from evento where ordem_id = :oid and duplicado_de is null and categoria = 'VISITA'
            order by data_evento""", p, rs -> {
            LocalDate dia = rs.getTimestamp("data_evento").toInstant().atZone(SP).toLocalDate();
            if (!diasVisita.add(dia)) return;
            t.add(visita(rs.getTimestamp("data_evento"), null, resultadoVisita(rs.getString("status")), null, raioDito, "Eventos"));
        });

        if (Boolean.TRUE.equals(o.get("coletado")))
            t.add(item(o.get("data_coleta"), "COLETA", "Equipamento coletado" + (o.get("parceiro_coleta") == null ? ""
                    : " pela " + Rotulos.nome((String) o.get("parceiro_coleta"))), null, bo, false));
        if (o.get("data_devolucao_cd") != null) t.add(item(o.get("data_devolucao_cd"), "COLETA", "Devolvido ao CD", null, bo, false));
        t.sort(Comparator.comparing((Map<String, Object> m) -> (Instant) m.get("quando"), Comparator.nullsLast(Comparator.naturalOrder())));

        // dias sem registro, para a ordem em aberto
        if (!Boolean.TRUE.equals(o.get("coletado")) && corte != null && !t.isEmpty()) {
            LocalDate ultimo = (LocalDate) t.get(t.size() - 1).get("data");
            if (ultimo != null && ultimo.isBefore(corte)) {
                long dias = ChronoUnit.DAYS.between(ultimo, corte);
                boolean auraDepois = diasAura.stream().anyMatch(d -> escolha != null && d.isAfter(escolha));
                String complemento = escolheuCanal && !auraDepois
                        ? "Sem devolução " + ("LOJA".equals(canal) ? "na loja" : "nos Correios") + " e sem novo disparo da Aura."
                        : "Sem coleta registrada.";
                Map<String, Object> fim = item(null, "SEM_REGISTRO", dias + (dias == 1 ? " dia" : " dias") + " sem nenhum registro.",
                        complemento, null, true);
                fim.put("dias", dias);
                t.add(fim);
            }
        }
        return t;
    }

    private static Map<String, Object> visita(Object quando, String parceiro, String resultado, Map<String, Object> c, boolean[] raioDito,
                                              String fonte) {
        String det = null;
        boolean fora = false;
        if (c != null) {
            String pos = (String) c.get("posicao");
            Integer raio = (Integer) c.get("raio");
            Double dist = (Double) c.get("distancia");
            if ("SEM_COORDENADAS".equals(pos)) det = "sem coordenadas na cerca";
            else if (pos != null) {
                fora = "FORA".equals(pos);
                String deRaio = raio != null && (fora || !raioDito[0]) ? " de " + raio + " m" : "";
                if (raio != null && !fora) raioDito[0] = true;
                det = (dist == null ? "" : "a " + Texto.inteiro(Math.round(dist)) + " m do endereço · ") + (fora ? "fora" : "dentro") + " do raio" + deRaio;
            }
        }
        Map<String, Object> m = item(quando, "VISITA", (parceiro == null ? "Visita" : Rotulos.nome(parceiro)) + ": " + resultado, det, fonte, fora);
        m.put("foraDoRaio", fora);
        return m;
    }

    private static String resultadoVisita(String r) {
        if (r == null) return "sem resultado registrado";
        String u = r.toUpperCase(Locale.ROOT);
        if (u.contains("AUSENTE")) return "cliente ausente";
        if (u.contains("ENDERE")) return "endereço insuficiente ou incorreto";
        if (u.contains("RECUSA")) return "cliente recusa entregar";
        if (u.contains("COLETADO")) return "equipamento coletado";
        return r.toLowerCase();
    }

    /** "Despacho para 80 - REINTEGRA" vira "REINTEGRA"; sem o padrao, o nome do OPL do JSON. */
    private static String parceiroDoDespacho(String evento, String nomeOpl) {
        if (evento != null && evento.contains(" - ")) return evento.substring(evento.indexOf(" - ") + 3).trim();
        return nomeOpl;
    }

    private static String artigo(String parceiro) { return parceiro == null ? "o parceiro" : "a " + parceiro; }

    private static String domicilio(String tipo) {
        if (tipo == null) return null;
        return switch (tipo) { case "APARTAMENTO" -> "Apartamento"; case "CASA" -> "Casa"; default -> null; };
    }

    /**
     * Leitura da ordem (docs/15, secao 5.7): comportamento, potencial observado com a conta por extenso, contatos, visitas,
     * parceiros, visitas fora do raio e se ha e-mail (sim ou nao, nunca o e-mail).
     */
    private Map<String, Object> leitura(Map<String, Object> o, long oid) {
        var p = Map.of("oid", oid);
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("comportamento", o.get("comportamento_nome"));
        m.put("comportamentoCodigo", o.get("comportamento"));

        Map<String, Object> pot = new LinkedHashMap<>();
        String fonte = (String) o.get("potencial_fonte");
        Number k = (Number) o.get("potencial_tentativa");
        String tentativa = k == null ? null : switch (k.intValue()) { case 2 -> "segunda visita"; case 3 -> "terceira visita"; default -> "quarta visita em diante"; };
        pot.put("valor", o.get("potencial"));
        pot.put("fonte", fonte);
        pot.put("tentativa", tentativa);
        pot.put("base", o.get("potencial_base"));
        pot.put("coletadas", o.get("potencial_coletadas"));
        if (Boolean.TRUE.equals(o.get("coletado"))) pot.put("texto", null);
        else if ("SEM_VISITA".equals(fonte)) pot.put("texto", "sem visita");
        else if ("AMOSTRA_PEQUENA".equals(fonte)) pot.put("texto", "amostra pequena");
        else if (o.get("potencial") != null) pot.put("texto", Texto.pct(o.get("potencial")) + " · " + tentativa);
        if (o.get("potencial") != null && k != null) {
            String chegou = switch (k.intValue()) { case 2 -> "à segunda visita"; case 3 -> "à terceira visita"; default -> "à quarta visita"; };
            pot.put("conta", "De " + Texto.inteiro(o.get("potencial_base")) + " ordens com este comportamento que chegaram " + chegou + ", "
                    + Texto.inteiro(o.get("potencial_coletadas")) + " foram coletadas. É frequência da base, não previsão."
                    + (k.intValue() >= 4 ? " A linha da quarta em diante junta várias tentativas." : ""));
        } else if ("AMOSTRA_PEQUENA".equals(fonte)) {
            pot.put("conta", "Só " + Texto.inteiro(o.get("potencial_base")) + " ordens deste comportamento chegaram à próxima tentativa: "
                    + "abaixo da amostra mínima (AMOSTRA_MINIMA).");
        }
        m.put("potencial", pot);

        var aura = jdbc.queryForMap("""
            select count(*) disparos, count(*) filter (where status_normalizado = 'DISPARO_VALIDADO') sem_resposta,
                   bool_or(tem_email) email
            from contato_aura where ordem_id = :oid""", p);
        long disparos = n(aura.get("disparos")), semResp = n(aura.get("sem_resposta"));
        m.put("contatos", disparos == 0 ? "nenhum" : disparos + (semResp == 0 ? " · todos com resposta"
                : semResp == disparos ? " · nenhum com resposta" : " · " + porExtenso(semResp, true) + " sem resposta"));

        var vis = jdbc.queryForMap("""
            select count(*) filter (where t.data is not null) visitas, min(t.numero) filter (where t.sucesso) coleta_na
            from tentativa t where t.ordem_id = :oid and t.fonte = 'BI'""", p);
        long visitas = Math.max(n(o.get("qtde_tot_visita")), n(vis.get("visitas")));
        m.put("visitas", visitas == 0 ? "nenhuma" : visitas + (vis.get("coleta_na") == null ? " · nenhuma com coleta"
                : " · coleta na " + n(vis.get("coleta_na")) + "ª"));

        var parceiros = jdbc.queryForList("""
            select nome from (
              select nome, min(quando) primeira from (
                select p.nome_normalizado nome, t.data quando from tentativa t join parceiro p on p.id = t.parceiro_id where t.ordem_id = :oid
                union all
                select coalesce(p.nome_normalizado, t.transportadora), t.ocorrido_em::date from ocorrencia_toolbox t
                  left join parceiro p on p.id = t.parceiro_id where t.ordem_id = :oid) x
              where nome is not null group by nome) y
            order by primeira, nome""", p, String.class);
        var nomes = parceiros.stream().map(Rotulos::nome).distinct().toList();
        m.put("parceiros", nomes.isEmpty() ? "nenhum" : nomes.size() + " · " + juntar(nomes));

        var cer = jdbc.queryForMap("""
            select count(*) filter (where posicao in ('DENTRO','FORA')) medidas, count(*) filter (where posicao = 'FORA') fora
            from ocorrencia_toolbox where ordem_id = :oid""", p);
        m.put("foraDoRaio", n(cer.get("medidas")) == 0 ? "sem registro na cerca" : n(cer.get("fora")) + " de " + n(cer.get("medidas")));
        m.put("email", Boolean.TRUE.equals(aura.get("email")) ? "Sim" : "Não");
        m.put("texto", null);   // leitura escrita pelo modelo: etapa da IA (docs/15, secao 9.2)
        m.put("campos", List.of("comportamento (VIS1 e primeira resposta da Aura)", "QTDE_TOT_VISITA", "STATUS_COLETA_VIS1 a VIS_M3",
                "Aura: status, email (só se existe)", "Cerca: Distância (metros)"));
        return m;
    }

    /** A acao de cada gatilho em que a ordem esta: por extenso, o porque e o destino do botao. */
    private List<Map<String, Object>> sugeridas(List<Map<String, Object>> situacoes) {
        var r = new ArrayList<Map<String, Object>>();
        for (var s : situacoes) {
            var meta = repo.ponto(((Number) s.get("numero")).intValue());
            if (meta == null || !Boolean.TRUE.equals(meta.get("ativo"))) continue;
            Map<String, Object> m = new LinkedHashMap<>(meta);
            m.put("porque", s.get("motivo"));
            r.add(m);
        }
        return r;
    }

    /** Acoes registradas que levaram esta ordem: quando, situacao, grupo (piloto ou controle) e a situacao do envio. */
    private List<Map<String, Object>> registradas(String ordem) {
        return jdbc.queryForList("""
            select l.id, l.criada_em, l.piloto, ao.grupo, pt.nome situacao, l.id integracao, t.destino sistema, ds.nome envio, t.protocolo,
                   t.complemento, t.baixa_em
            from acao_lote_ordem ao join acao_lote l on l.id = ao.acao_lote_id
            left join ponto pt on pt.numero = l.ponto_numero
            left join destino_tarefa t on t.acao_lote_id = l.id left join destino_situacao ds on ds.codigo = t.situacao
            where ao.ordem = :ordem order by l.criada_em desc""", Map.of("ordem", ordem));
    }

    /** Historico da ordem em CSV: a linha do tempo, para anexar como evidencia. Sem dado pessoal. */
    @GetMapping("/api/ordens/{id}/historico.csv")
    public ResponseEntity<String> historicoCsv(@PathVariable String id) {
        var linhas = jdbc.queryForList("""
            select o.*, pi.nome_normalizado parceiro_inicial, pc.nome_normalizado parceiro_coleta
            from ordem o left join parceiro pi on pi.id = o.parceiro_inicial_id left join parceiro pc on pc.id = o.parceiro_coleta_id
            where o.ordem_id_bi = :id""", Map.of("id", id));
        if (linhas.isEmpty()) throw new RecusaCarga(HttpStatus.NOT_FOUND, "A ordem " + id + " não está na base carregada.");
        var o = linhas.get(0);
        var out = new ArrayList<Map<String, Object>>();
        for (var i : linhaDoTempo(o, ((Number) o.get("id")).longValue(), base.dataCorte())) {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("ordem", id);
            m.put("data", i.get("data"));
            m.put("hora", i.get("hora"));
            m.put("tipo", i.get("tipo"));
            m.put("o_que_aconteceu", i.get("titulo"));
            m.put("detalhe", i.get("detalhe"));
            m.put("fonte", i.get("fonte"));
            out.add(m);
        }
        String nome = pontos.prefixoArquivo() + "historico_" + id.replaceAll("[^A-Za-z0-9-]", "") + "_" + base.dataCorte() + ".csv";
        return ResponseEntity.ok().header(HttpHeaders.CONTENT_DISPOSITION, "attachment; filename=\"" + nome + "\"")
                .contentType(new MediaType("text", "csv", StandardCharsets.UTF_8)).body(Csv.de(out));
    }

    private static String porExtenso(long n, boolean masculino) {
        String[] m = {"zero", masculino ? "um" : "uma", masculino ? "dois" : "duas", "três", "quatro", "cinco", "seis", "sete", "oito", "nove", "dez"};
        return n >= 0 && n <= 10 ? m[(int) n] : Long.toString(n);
    }

    private static String juntar(List<String> l) {
        if (l.size() <= 1) return String.join("", l);
        return String.join(", ", l.subList(0, l.size() - 1)) + " e " + l.get(l.size() - 1);
    }

    private static LocalDate data(Object o) {
        if (o instanceof Date d) return d.toLocalDate();
        if (o instanceof LocalDate d) return d;
        return null;
    }

    private static long n(Object o) { return o == null ? 0 : ((Number) o).longValue(); }

    private static Map<String, Object> itemChecklist(String chave, String rotulo, boolean ok, String detalhe) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("chave", chave);
        m.put("rotulo", rotulo);
        m.put("ok", ok);
        m.put("detalhe", detalhe);
        return m;
    }
}
