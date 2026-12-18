package br.com.eng.recupera.agente;

import br.com.eng.recupera.base.BaseService;
import br.com.eng.recupera.base.RecusaCarga;
import br.com.eng.recupera.filtro.FiltroParams;
import br.com.eng.recupera.filtro.FiltroSql;
import br.com.eng.recupera.indicador.IndicadorResposta;
import br.com.eng.recupera.indicador.f1.F1Ind01OrdensSemContato;
import br.com.eng.recupera.lote.AcaoRegistradaService;
import br.com.eng.recupera.lote.EnvioService;
import br.com.eng.recupera.painel.OrdemController;
import br.com.eng.recupera.painel.PainelController;
import br.com.eng.recupera.painel.Rotulos;
import br.com.eng.recupera.painel.TemaController;
import br.com.eng.recupera.painel.VisaoGeralController;
import br.com.eng.recupera.ponto.*;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;

import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.text.Normalizer;
import java.util.*;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import static br.com.eng.recupera.ponto.Texto.*;

/**
 * Agente (docs/12, secao 7 e T7). Responde com as mesmas consultas das telas: cada pergunta cai em uma intencao, a
 * intencao chama o servico da tela correspondente e o texto e montado com o resultado. O modelo nunca escreve SQL e nunca
 * recebe cadastro: so recebe o texto ja montado (agregados, datas e identificadores de ordem) para reescrever.
 *
 * Modo sem modelo (obrigatorio): sem recupera.agente.provedor, a resposta e a montada por regra, com o rotulo
 * "Resposta montada por regra". Com provedor "ollama" (modelo local) ou "gemini", o modelo reescreve; se falhar ou
 * demorar, volta a regra. A escolha fica em ProvedorModelo.
 *
 * O agente nao dispara, nao altera ordem, nao decide baixa e nao escreve mensagem final (CLAUDE.md, regras 2, 8 e 9).
 */
@Service
public class AgenteService {
    private static final Logger log = LoggerFactory.getLogger(AgenteService.class);

    public static final String ROTULO_REGRA = "Resposta montada por regra";

    private static final String SISTEMA = """
        Você é o agente do Recupera+, ferramenta de análise da logística reversa da Vivo.
        Responda em português do Brasil, em um ou dois parágrafos curtos, sem traço longo.
        Use somente os números, datas e identificadores do bloco "Resultado das consultas". Não calcule número novo,
        não estime e não invente. Mantenha os nomes de campo como vieram.
        Você não dispara, não altera ordem, não decide baixa e não escreve mensagem final ao cliente: explica e prepara rascunho.
        Comparação entre grupos é observada na base e não prova causa; diga isso quando comparar.
        """;

    private final NamedParameterJdbcTemplate jdbc;
    private final BaseService base;
    private final PontoService pontos;
    private final PontoRepository repo;
    private final PainelController painel;
    private final OrdemController ordem;
    private final RupturasController rupturas;
    private final EnvioService lotes;
    private final F1Ind01OrdensSemContato ind01;
    private final ModeloDeTexto modelo;
    private final int limiteSegundos;
    private final TemaController temas;
    private final AcaoRegistradaService acoes;

    public AgenteService(NamedParameterJdbcTemplate jdbc, BaseService base, PontoService pontos, PontoRepository repo,
                         PainelController painel, OrdemController ordem, RupturasController rupturas, EnvioService lotes,
                         F1Ind01OrdensSemContato ind01, ProvedorModelo provedor, TemaController temas, AcaoRegistradaService acoes,
                         @Value("${recupera.agente.limite-segundos:90}") int limiteSegundos) {
        this.jdbc = jdbc; this.base = base; this.pontos = pontos; this.repo = repo; this.painel = painel; this.ordem = ordem;
        this.rupturas = rupturas; this.lotes = lotes; this.ind01 = ind01; this.limiteSegundos = limiteSegundos;
        this.temas = temas; this.acoes = acoes;
        this.modelo = provedor.ativo();
    }

    /** O que a tela informa ao agente (docs/15, 9.1): tela, bloco aberto. Definido pelo controller a cada pergunta. */
    static final ThreadLocal<String> TELA = new ThreadLocal<>();

    public boolean comModelo() { return modelo != null; }

    /** Rotulo da resposta escrita pelo modelo: diz qual modelo, para a Vivo saber de onde veio o texto. */
    private String rotuloModelo() { return "Resposta do " + modelo.descricao() + ", sobre as mesmas consultas das telas"; }

    /** Motivo da falha para o log: so a classe, o codigo HTTP ou o status do provedor, nunca o texto enviado. */
    static String motivo(Throwable e) {
        Throwable c = e instanceof java.util.concurrent.ExecutionException && e.getCause() != null ? e.getCause() : e;
        return c instanceof ModeloDeTexto.FalhaModelo ? c.getMessage() : c.getClass().getSimpleName();
    }

    // ------------------------------------------------------------------------------------------------ contexto

    /** Filtros da URL, ou nenhum quando a pergunta diz "em toda a base". */
    record Consulta(MultiValueMap<String, String> q, AnalisePonto.Contexto c, boolean todaBase) {
        Consulta com(String chave, String valor) {
            var q2 = new LinkedMultiValueMap<String, String>(q);
            q2.set(chave, valor);
            return new Consulta(q2, new AnalisePonto.Contexto(FiltroParams.de(q2), q2, c.corte()), todaBase);
        }

        Consulta semFiltros() {
            var q2 = new LinkedMultiValueMap<String, String>();
            return new Consulta(q2, new AnalisePonto.Contexto(FiltroParams.de(q2), q2, c.corte()), todaBase);
        }

        boolean filtrada() { return !c.filtros().comoMapa().isEmpty(); }
    }

    private Consulta consulta(MultiValueMap<String, String> q, boolean todaBase) {
        var q2 = todaBase || q == null ? new LinkedMultiValueMap<String, String>() : new LinkedMultiValueMap<>(q);
        return new Consulta(q2, new AnalisePonto.Contexto(FiltroParams.de(q2), q2, base.dataCorte()), todaBase);
    }

    /** Uma resposta em construcao: o texto, os campos e fontes citados, os links para as telas e as ordens citadas. */
    static final class Resposta {
        final String intencao;
        final StringBuilder texto = new StringBuilder();
        final Set<String> campos = new LinkedHashSet<>();
        final Set<String> fontes = new LinkedHashSet<>();
        final List<Map<String, String>> links = new ArrayList<>();
        final List<String> ordens = new ArrayList<>();
        Map<String, Object> aguardando;
        Map<String, Object> tabela;
        String aviso;
        boolean modeloPode = true;

        Resposta(String intencao) { this.intencao = intencao; }

        Resposta frase(String s) {
            if (s == null || s.isBlank()) return this;
            if (!texto.isEmpty() && texto.charAt(texto.length() - 1) != '\n') texto.append(' ');
            texto.append(s.strip());
            return this;
        }

        /** Quebra de paragrafo: a tela mostra um paragrafo por bloco (achado, detalhe, regra). */
        Resposta paragrafo() {
            if (!texto.isEmpty() && texto.charAt(texto.length() - 1) != '\n') texto.append("\n\n");
            return this;
        }
    }

    private static String enc(String s) { return URLEncoder.encode(s, StandardCharsets.UTF_8); }

    /** Link para uma tela, levando os filtros da pergunta (CLAUDE.md, regra 3). */
    private static Map<String, String> link(String rotulo, String path, Consulta k, String... extras) {
        var partes = new ArrayList<String>();
        k.c().filtros().comoMapa().forEach((ch, vs) -> vs.forEach(v -> partes.add(enc(ch) + "=" + enc(v))));
        for (int i = 0; i + 1 < extras.length; i += 2) partes.add(enc(extras[i]) + "=" + enc(extras[i + 1]));
        Map<String, String> m = new LinkedHashMap<>();
        m.put("rotulo", rotulo);
        m.put("para", path + (partes.isEmpty() ? "" : "?" + String.join("&", partes)));
        return m;
    }

    private static String recorte(Consulta k) {
        if (k.todaBase()) return " em toda a base";
        return k.filtrada() ? " no recorte filtrado" : " na base inteira";
    }

    /** O recorte no inicio da frase: "Na base inteira, 307 ordens...". */
    private static String abre(Consulta k) {
        if (k.todaBase()) return "Em toda a base, ";
        return k.filtrada() ? "No recorte filtrado, " : "Na base inteira, ";
    }

    /** "a, b e c". */
    private static String lista(List<String> l) {
        if (l.size() <= 1) return String.join("", l);
        return String.join(", ", l.subList(0, l.size() - 1)) + " e " + l.get(l.size() - 1);
    }

    private static String nn(int n) { return String.format("%02d", n); }

    static String normalizar(String s) {
        return Normalizer.normalize(s, Normalizer.Form.NFD).replaceAll("\\p{M}", "").toLowerCase(Locale.ROOT)
                .replaceAll("\\s+", " ").strip();
    }

    private static String minuscula(String s) { return s == null || s.isEmpty() ? "" : Character.toLowerCase(s.charAt(0)) + s.substring(1); }

    private static String semPonto(String s) { return s == null ? "" : s.strip().replaceAll("[.]$", ""); }

    private static long n(Map<String, Object> m, String k) { Object v = m.get(k); return v == null ? 0 : ((Number) v).longValue(); }

    private static Double d(Map<String, Object> m, String k) { Object v = m.get(k); return v == null ? null : ((Number) v).doubleValue(); }

    private static String pp(Double v) { return v == null ? "sem dado" : (v > 0 ? "+" : "") + dec(v) + " p.p."; }

    // ------------------------------------------------------------------------------------------------ roteamento

    private static final Pattern TODA_BASE = Pattern.compile("\\b(em toda a base|na base toda|na base inteira|em toda base|sem filtro)");

    /**
     * Pedido de acao (docs/17, item 1.4): imperativo ("envie", "baixe") ou pedido com verbo ("pode enviar", "quero que dê
     * baixa"). A palavra solta no nome de uma fase ou de um fluxo ("fluxo de baixa", "ações enviadas") nao conta.
     */
    private static final Pattern RECUSA = Pattern.compile("\\b(dispare|disparem|envie|enviem|mande|mandem|altere|alterem|apague|apaguem|"
            + "exclua|excluam|cancele|cancelem|baixe|baixem|aprove|aprovem|decida|decidam|faca a baixa|facam a baixa)\\b"
            + "|\\b(pode|podem|poderia|consegue|conseguiria|quero que|queria que|preciso que|favor|vamos|voce pode|agente pode)\\s+"
            + "(\\w+\\s+)?(disparar|dispare|enviar|envie|mandar|mande|alterar|altere|mudar|mude|apagar|excluir|cancelar|baixar|baixe|"
            + "dar baixa|dar a baixa|de baixa|de a baixa|fazer a baixa|faca a baixa|decidir|aprovar)\\b"
            + "|\\b(mensagem final|escreva a mensagem|escreve a mensagem|mensagem para o cliente|mensagem ao cliente)\\b");

    /** "Dê baixa" com acento: sem acento, "de baixa" e o nome do fluxo. Lida no texto original. */
    private static final Pattern RECUSA_ACENTO = Pattern.compile("(?iU)(^|[^\\p{L}])(dê|dêem|deem) (a )?baixa");

    /** Perguntas que dependem de campo ainda nao recebido (docs/06): bloco "Aguardando definicao", sem numero inventado. */
    record Pendente(int frente, Pattern padrao, List<Integer> perguntas, String titulo, String texto) {}

    static final List<Pendente> PENDENTES = List.of(
            new Pendente(1, Pattern.compile("\\b(qual canal|por canal|canais|sms|whatsapp|ura|mensagem lida|mensagens lidas|leitura|"
                    + "mensagem entregue|mensagens entregues|respondeu a mensagem|retorno do cliente)\\b"), List.of(1, 2, 3),
                    "Perguntas por canal",
                    "\"Qual canal entrega mais?\" só responde com o registro por mensagem: canal, entrega, leitura e retorno do cliente."),
            new Pendente(2, Pattern.compile("\\b(custo|custa|valor do equipamento|valor recuperado|quanto vale|reincid\\w*|devolveu antes|"
                    + "mesmo cliente)\\b"), List.of(5, 7, 8),
                    "Perguntas por custo, valor e cliente",
                    "\"Quanto vale recuperar este comportamento?\" depende do custo por visita, do valor do equipamento e do identificador de cliente."),
            new Pendente(3, Pattern.compile("\\b(baixad\\w*|baixa no sap|baixa contabil|teto de 10)\\b"), List.of(10),
                    "Perguntas sobre a baixa no SAP",
                    "\"Quantas ordens já foram baixadas?\" depende da fase da ordem e do status, data e motivo da baixa no SAP, por serial."));

    private static final Pattern PONTO = Pattern.compile("\\bponto (\\d{1,2})\\b");
    private static final Pattern DIAS = Pattern.compile("\\b(\\d{1,3}) dias\\b");
    private static final Pattern ID = Pattern.compile("(?<![A-Za-z0-9])([A-Za-z0-9][A-Za-z0-9._-]{5,39})(?![A-Za-z0-9])");
    private static final Pattern CODIGO_PERFIL = Pattern.compile("\\b([a-z]{2}(?:-[a-z]{2,3}){4})\\b");
    private static final Pattern HISTORICO = Pattern.compile("\\b(falta|faltam|historico|encerramento|encerrar|checklist|esgot\\w*)\\b");
    private static final Pattern PERFIL = Pattern.compile("\\b(potencial|abordagem|abordagens|funcion\\w*|melhor)\\b");
    private static final Pattern PARCEIROS = Pattern.compile("\\b(padrao|destaque|destaques|cerca|raio|fora|pior|piores)\\b");
    private static final Pattern RUPTURAS = Pattern.compile("\\b(ruptura|rupturas|rompe|contato antes)\\b");

    record Tema(Pattern padrao, int ponto) {}

    private static final List<Tema> TEMAS = List.of(
            new Tema(Pattern.compile("\\b(visita antes do contato|contato depois da visita|contato so depois)\\b"), 4),
            new Tema(Pattern.compile("\\b(fora do caminho|despachad\\w* sem)\\b"), 1),
            new Tema(Pattern.compile("\\b(ausencia|ausencias|ausente|ausentes)\\b"), 6),
            new Tema(Pattern.compile("\\b(esforco|proporcional)\\b"), 10),
            new Tema(Pattern.compile("\\b(backlog caro|especializad\\w*|transicao|curva)\\b"), 14),
            new Tema(Pattern.compile("\\b(backlog|fechamento)\\b"), 11),
            new Tema(Pattern.compile("\\b(checklist|esgotamento|encerramento)\\b"), 15),
            new Tema(Pattern.compile("\\b(regua|mediana|tentad\\w* cedo|poucas tentativas|menos tentativas)\\b"), 12),
            new Tema(Pattern.compile("\\b(e-mail|email|telefone invalido|telefones invalidos)\\b"), 2),
            new Tema(Pattern.compile("\\b(nasceu sem agendamento|nasceram sem agendamento|primeiro contato|primeira abordagem|dias ate o contato)\\b"), 3),
            new Tema(Pattern.compile("\\b(portaria|predio|apartamento|apartamentos)\\b"), 7),
            new Tema(Pattern.compile("\\b(troca de parceiro|trocar de parceiro|realoca\\w*)\\b"), 8),
            new Tema(Pattern.compile("\\b(erro de sistema|travad\\w*|redespach\\w*|erro de despacho)\\b"), 13));

    private static Integer numeroPonto(String p) {
        Matcher m = PONTO.matcher(p);
        return m.find() ? Integer.parseInt(m.group(1)) : null;
    }

    /** Identificadores citados na pergunta que existem na base (exato ou em maiusculas). */
    record Citadas(List<String> candidatas, Map<String, Long> achadas) {}

    private Citadas ordensCitadas(String original) {
        var cand = new ArrayList<String>();
        Matcher m = ID.matcher(original);
        while (m.find()) {
            String t = m.group(1);
            if (t.chars().filter(Character::isDigit).count() >= 4) cand.add(t);
        }
        if (cand.isEmpty()) return new Citadas(cand, Map.of());
        var busca = new LinkedHashSet<String>();
        for (String t : cand) { busca.add(t); busca.add(t.toUpperCase(Locale.ROOT)); }
        Map<String, Long> achadas = new LinkedHashMap<>();
        jdbc.query("select ordem_id_bi, id from ordem where ordem_id_bi = any(string_to_array(:ids, ','))",
                Map.of("ids", String.join(",", busca)), rs -> { achadas.put(rs.getString(1), rs.getLong(2)); });
        // na ordem em que aparecem na pergunta
        Map<String, Long> ordenadas = new LinkedHashMap<>();
        for (String t : cand) {
            String u = t.toUpperCase(Locale.ROOT);
            if (achadas.containsKey(t)) ordenadas.put(t, achadas.get(t));
            else if (achadas.containsKey(u)) ordenadas.put(u, achadas.get(u));
        }
        return new Citadas(cand, ordenadas);
    }

    public Map<String, Object> perguntar(int frente, String pergunta, MultiValueMap<String, String> q) {
        frente(frente);
        String original = pergunta == null ? "" : pergunta.strip();
        if (original.isEmpty()) throw new IllegalArgumentException("Escreva uma pergunta.");
        if (original.length() > 500) throw new IllegalArgumentException("A pergunta passa de 500 caracteres. Divida em perguntas menores.");
        String p = normalizar(original);
        boolean todaBase = TODA_BASE.matcher(p).find();
        var k = consulta(q, todaBase);

        String telaPedida = TELA.get();
        Resposta r0 = k.c().corte() == null ? semBase(k) : rotearFixo(original, p, k);
        if (r0 == null) {
            // docs/17, item 1: com modelo, ele escolhe a consulta no catalogo; as palavras-chave ficam de reserva
            Resposta doModelo = null;
            if (modelo != null) {
                try {
                    String sistema = sistemaEscolha();
                    String escolha = CompletableFuture.supplyAsync(() -> modelo.responder(sistema, pedidoEscolha(original, k, telaPedida)))
                            .get(limiteSegundos, TimeUnit.SECONDS);
                    doModelo = consultaLivre(escolha, k);
                } catch (Exception e) {
                    log.warn("Agente: o {} não escolheu a consulta ({}).", modelo.descricao(), motivo(e));
                }
            }
            if (doModelo != null && !"SEM_CONSULTA_MODELO".equals(doModelo.intencao)) r0 = doModelo;
            else {
                r0 = rotearPalavras(frente, p, k);
                if ("SEM_CONSULTA".equals(r0.intencao) && doModelo != null) r0 = doModelo;
            }
        }
        final Resposta r = r0;

        String texto = r.texto.toString();
        String modo = "REGRA";
        if (modelo != null && r.modeloPode) {
            try {
                String doModelo = CompletableFuture.supplyAsync(() -> { TELA.set(telaPedida); try { return chamarModelo(original, r, k); } finally { TELA.remove(); } })
                        .get(limiteSegundos, TimeUnit.SECONDS);
                if (doModelo != null && !doModelo.isBlank()) { texto = limpar(doModelo); modo = "MODELO"; }
            } catch (Exception e) {
                // so o motivo seguro: a mensagem do erro poderia repetir o texto enviado
                log.warn("Agente: o {} não respondeu ({}). Resposta por regra.", modelo.descricao(), motivo(e));
                r.aviso = "O " + modelo.descricao() + (e instanceof java.util.concurrent.TimeoutException
                        ? " não respondeu a tempo." : " não respondeu.") + " Esta resposta foi montada por regra.";
            }
        }

        Map<String, Object> m = new LinkedHashMap<>();
        m.put("pergunta", original);
        m.put("resposta", texto);
        m.put("modo", modo);
        m.put("rotuloModo", "MODELO".equals(modo) ? rotuloModelo() : ROTULO_REGRA);
        m.put("intencao", r.intencao);
        m.put("campos", new ArrayList<>(r.campos));
        m.put("fontes", new ArrayList<>(r.fontes));
        m.put("links", r.links);
        m.put("ordens", r.ordens);
        m.put("aguardando", r.aguardando);
        m.put("tabela", r.tabela);
        m.put("aviso", r.aviso);
        m.put("todaBase", todaBase);
        m.putAll(pontos.rodape(k.c()));
        return m;
    }

    private static void frente(int frente) {
        if (frente < 1 || frente > 3) throw new RecusaCarga(HttpStatus.NOT_FOUND, "A frente vai de 1 a 3.");
    }

    Resposta rotear(int frente, String original, String p, Consulta k) {
        var r = rotearFixo(original, p, k);
        return r != null ? r : rotearPalavras(frente, p, k);
    }

    /** O que vem antes de qualquer escolha: pedido de acao, campo pendente e ordem citada. Nulo: segue para o catalogo. */
    private Resposta rotearFixo(String original, String p, Consulta k) {
        if (RECUSA.matcher(p).find() || RECUSA_ACENTO.matcher(original).find()) return recusa(k);
        for (var pend : PENDENTES) if (pend.padrao().matcher(p).find()) return aguardando(pend);

        var citadas = ordensCitadas(original);
        if (!citadas.achadas().isEmpty()) {
            var e = citadas.achadas().entrySet().iterator().next();
            if (HISTORICO.matcher(p).find()) return historico(e.getKey(), k);
            return porQue(e.getKey(), e.getValue(), numeroSituacao(p), k);
        }
        if (!citadas.candidatas().isEmpty() && p.contains("ordem")) return ordemFora(citadas.candidatas().get(0));
        return null;
    }

    /** Reserva sem modelo (ou quando ele falha): palavras-chave levam as mesmas consultas do catalogo. */
    private Resposta rotearPalavras(int frente, String p, Consulta k) {
        if (p.contains("loja") && p.contains("devolv")) return ponto5(p, k);
        if (p.matches(".*\\b(acoes|acao|piloto|controle|enviadas|enviada)\\b.*")) return executar(Map.<String, Object>of("consulta", "acoes"), k);
        if ((p.contains("perfil") || p.contains("comportamento")) && PERFIL.matcher(p).find()) return comportamento(k);
        if (p.contains("comportamento")) return executar(Map.<String, Object>of("consulta", "comportamentos", "detalhe",
                p.matches(".*\\b(passo|depois|seguinte|mais ordens|mais em aberto)\\b.*") ? "mais_abertas" : "todos"), k);
        if (p.contains("parceir") && PARCEIROS.matcher(p).find()) return parceiros(p, k);
        Integer n = numeroSituacao(p);
        if (n != null) return resumoPonto(n, k);
        if (RUPTURAS.matcher(p).find()) return rupturas(k);
        for (var t : TEMAS) if (t.padrao().matcher(p).find()) return resumoPonto(t.ponto(), k);
        if (p.contains("sem contato")) return semContato(p, k);
        String dim = p.matches(".*\\b(involuntari\\w*|voluntari\\w*|tipo de desconexao)\\b.*") ? "tipo"
                : p.matches(".*\\b(surpresa|surpresas|agendad\\w*|agendamento)\\b.*") ? "agendamento"
                : p.matches(".*\\b(fase|fases|fluxo de baixa)\\b.*") ? "fase"
                : p.matches(".*\\b(regiao|regioes|cluster|clusters)\\b.*") ? "regiao"
                : p.matches(".*\\bparceir\\w*.*") ? "parceiro"
                : p.matches(".*\\b(ano|anos)\\b.*") ? "ano"
                : p.matches(".*\\b(equipamento|equipamentos|iptv|hgu)\\b.*") ? "equipamento"
                : p.matches(".*\\b(ultimo resultado|resultado da visita)\\b.*") ? "resultado" : null;
        if (dim != null) {
            Matcher m = Pattern.compile("\\b(\\d{1,2}|dois|duas|tres|quatro|cinco)\\b").matcher(p);
            int lim = 10;
            if (m.find()) lim = switch (m.group(1)) {
                case "dois", "duas" -> 2; case "tres" -> 3; case "quatro" -> 4; case "cinco" -> 5; default -> Integer.parseInt(m.group(1));
            };
            return executar(Map.<String, Object>of("consulta", "agrupar", "dimensao", dim, "ordenar", "abertas", "limite", lim), k);
        }
        if (p.contains("quantas ordens") || p.contains("quantas sao") || p.contains("tamanho do recorte")) return total(k);
        return naoEntendi(frente);
    }

    // ------------------------------------------------------------------------------------------------ intencoes

    private Resposta semBase(Consulta k) {
        var r = new Resposta("SEM_BASE");
        r.modeloPode = false;
        r.frase("Nenhuma base carregada. Carregue a base por ordem na tela Dados e pergunte de novo.");
        r.links.add(link("Abrir Dados", "/dados", k.semFiltros()));
        return r;
    }

    private Resposta recusa(Consulta k) {
        var r = new Resposta("RECUSA");
        r.modeloPode = false;
        r.frase("O agente não dispara, não altera ordem, não dá baixa e não decide. Ele explica os números e prepara rascunho.");
        r.frase("Para levar uma lista à operação, abra a situação e use \"Enviar à ...\": o envio é simulado e fica em Ações"
                + " registradas, para a Vivo executar. A mensagem ao cliente usa os modelos da Vivo. Regras mudam em Regras e parâmetros.");
        r.links.add(link("Ver ações registradas", "/acoes", k.semFiltros()));
        return r;
    }

    private Resposta aguardando(Pendente pend) {
        var r = new Resposta("AGUARDANDO");
        r.modeloPode = false;
        var nums = pend.perguntas().stream().map(String::valueOf).toList();
        r.frase(pend.texto() + " Esse campo ainda não veio da Vivo (" + plural(nums.size(), "pergunta ", "perguntas ") + lista(nums)
                + "). A coluna já existe no modelo, vazia; até a resposta, o agente não estima esse número.");
        r.aguardando = aguardandoMapa(pend);
        return r;
    }

    private static Map<String, Object> aguardandoMapa(Pendente pend) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("perguntas", pend.perguntas());
        m.put("titulo", pend.titulo());
        m.put("texto", pend.texto());
        return m;
    }

    private Resposta ordemFora(String id) {
        var r = new Resposta("ORDEM_FORA_DA_BASE");
        r.modeloPode = false;
        r.frase("A ordem " + id + " não está na base carregada. Confira o identificador como aparece em ORDEM DESCONEXÃO.");
        r.campos.add("ORDEM DESCONEXÃO");
        r.fontes.add("ordem");
        return r;
    }

    private Resposta naoEntendi(int frente) {
        var r = new Resposta("SEM_CONSULTA");
        r.modeloPode = false;
        r.frase(modelo == null ? "Leitura automática indisponível agora. As perguntas sugeridas continuam respondendo com as consultas das telas."
                : "Leitura automática indisponível agora: o modelo não respondeu. As perguntas sugeridas continuam respondendo com as consultas das telas.");
        return r;
    }

    /** Aceite 1: bate com a lista do ponto 5. */
    private Resposta ponto5(String p, Consulta k) {
        var r = new Resposta("PONTO_5");
        var a = pontos.analise(5);
        int x = repo.parametro("P5_X_DIAS", 10);
        r.campos.addAll(repo.campos(5));
        r.fontes.add(a.fonte());
        r.links.add(verOrdens(5, k));
        r.links.add(analise(5, k));
        if (a instanceof Ponto05 p5) {
            long[] cob = p5.cobertura(k.c());
            if (cob[0] > 0 && cob[1] == 0) {
                r.frase(abre(k) + inteiro(cob[0]) + " ordens escolheram a loja, mas nenhuma tem DATA_RETENCAO_AGENDAMENTO na base"
                        + " recebida. Sem a data da escolha, não dá para contar os dias até a devolução.");
                return r;
            }
        }
        long n = pontos.contar(a, k.c());
        r.frase(abre(k) + inteiro(n) + " " + plural(n, "ordem escolheu", "ordens escolheram") + " a loja, " + plural(n, "passou", "passaram")
                + " de " + x + " dias da escolha e não " + plural(n, "devolveu", "devolveram") + ".");
        if (n > 0 && a instanceof Ponto05 p5) {
            var at = p5.atraso(k.c());
            r.frase("Dessas, " + inteiro(at.get(1)) + " não receberam novo disparo da Aura depois dos " + x + " dias.");
        }
        r.paragrafo().frase("Os dias contam da escolha até a data de corte da base, " + dia(k.c().corte()) + ". Prazo: parâmetro P5_X_DIAS, "
                + x + " dias, preliminar.");
        Matcher m = DIAS.matcher(p);
        if (m.find() && Integer.parseInt(m.group(1)) != x)
            r.aviso = "A pergunta fala em " + m.group(1) + " dias; a lista usa P5_X_DIAS, hoje " + x
                    + ". Para outro prazo, mude o parâmetro na tela Parâmetros.";
        return r;
    }

    /** Aceite 2: o motivo da ordem na lista, o mesmo da coluna "Por que está aqui" (T5). */
    private Resposta porQue(String id, long oid, Integer n, Consulta k) {
        var r = new Resposta("POR_QUE");
        r.ordens.add(id);
        var lista = pontos.pontosDaOrdem(oid, k.c());
        boolean fora = false;
        if (lista.isEmpty() && k.filtrada()) {
            var sem = pontos.pontosDaOrdem(oid, k.semFiltros().c());
            fora = !sem.isEmpty();
            lista = sem;
        }
        String filtro = k.filtrada() ? " com os filtros atuais" : "";
        if (n != null) {
            var meta = repo.ponto(n);
            if (meta == null) { r.modeloPode = false; r.frase("Situação não encontrada."); return r; }
            int numero = n;
            var achou = lista.stream().filter(x -> ((Number) x.get("numero")).intValue() == numero).findFirst();
            String nome = "situação \"" + meta.get("nome") + "\"";
            if (achou.isPresent() && !fora)
                r.frase("A ordem " + id + " está na " + nome + ", porque: " + achou.get().get("motivo"));
            else if (achou.isPresent())
                r.frase("Com os filtros atuais, a ordem " + id + " fica fora do recorte. Sem filtros, ela está na " + nome
                        + ", porque: " + achou.get().get("motivo"));
            else if (!pontos.pronto(n))
                r.frase("A lista da " + nome + " ainda está em construção.");
            else {
                r.frase("A ordem " + id + " não está na " + nome + filtro + ". Critério da lista: " + pontos.analise(n).regra(k.c()));
                var outros = lista.stream().map(x -> "\"" + x.get("nome") + "\"").toList();
                if (!outros.isEmpty()) r.frase("Ela aparece " + (fora ? "sem filtros " : "") + "em " + lista(outros) + ".");
            }
            r.campos.addAll(repo.campos(n));
            if (pontos.pronto(n)) r.fontes.add(pontos.analise(n).fonte());
            r.links.add(link("Abrir a ordem", "/ordem/" + enc(id), k, "ponto", String.valueOf(n)));
            r.links.add(verOrdens(n, k));
            return r;
        }
        if (lista.isEmpty()) r.frase("A ordem " + id + " não aparece em nenhuma situação" + filtro + ".");
        else {
            r.frase("A ordem " + id + (fora ? " fica fora do recorte com os filtros atuais; sem filtros, ela" : "") + " aparece em "
                    + lista.size() + " " + plural(lista.size(), "lista", "listas") + ".");
            for (var x : lista) {
                int num = ((Number) x.get("numero")).intValue();
                r.paragrafo().frase("\"" + x.get("nome") + "\": " + x.get("motivo"));
                r.campos.addAll(repo.campos(num));
                r.fontes.add(pontos.analise(num).fonte());
            }
        }
        r.links.add(link("Abrir a ordem", "/ordem/" + enc(id), k.semFiltros()));
        return r;
    }

    /** Aceite 5: o checklist do ponto 15, o mesmo do bloco "Histórico para o encerramento" (T6). */
    @SuppressWarnings("unchecked")
    private Resposta historico(String id, Consulta k) {
        var r = new Resposta("HISTORICO");
        r.ordens.add(id);
        var q = new LinkedMultiValueMap<String, String>();
        q.add("visao", "historico");
        var o = ordem.ordem(id, q, null);
        var cab = (Map<String, Object>) o.get("ordem");
        var h = (Map<String, Object>) o.get("historico");
        r.campos.addAll(repo.campos(15));
        r.fontes.add(pontos.analise(15).fonte());
        r.links.add(link("Abrir a ordem", "/ordem/" + enc(id), k.semFiltros(), "visao", "historico"));
        if (Boolean.TRUE.equals(cab.get("coletado"))) {
            r.frase("A ordem " + id + " foi coletada em " + dia(cab.get("dataColeta"))
                    + ". Ordem coletada não entra no checklist de encerramento.");
            return r;
        }
        int nv = repo.parametro("REGUA_N_VISITAS", 3), np = repo.parametro("REGUA_N_PARCEIROS", 2);
        long idade = n(cab, "idadeMeses");
        boolean naFaixa = Boolean.TRUE.equals(h.get("naFaixa"));
        if (naFaixa)
            r.frase("A ordem " + id + " tem " + idade + " meses sem coleta e está no checklist da baixa definitiva como "
                    + minuscula((String) h.get("grupoRotulo")) + ".");
        else
            r.frase("A ordem " + id + " tem " + idade + " meses sem coleta; entra na faixa de encerramento com "
                    + h.get("idadeEncerramento") + " meses. Pelo histórico de hoje:");
        var itens = (List<Map<String, Object>>) h.get("itens");
        var faltam = new ArrayList<String>();
        for (var i : itens) {
            if (Boolean.TRUE.equals(i.get("ok"))) continue;
            String o1 = switch ((String) i.get("chave")) {
                case "CONTATO" -> "contato com o cliente";
                case "VISITAS" -> nv + " visitas";
                case "PARCEIROS" -> np + " parceiros";
                case "ERRO_DESPACHO" -> "redespacho depois do erro de despacho";
                default -> minuscula((String) i.get("rotulo"));
            };
            faltam.add(o1 + " (" + minuscula(semPonto((String) i.get("detalhe"))) + ")");
        }
        if (faltam.isEmpty())
            r.frase("Nada falta: teve contato, " + nv + " ou mais visitas, " + np + " ou mais parceiros e nenhum erro de despacho pendente.");
        else r.frase("Falta: " + String.join("; ", faltam) + ".");
        for (String dv : (List<String>) h.get("divergencias")) r.frase("Divergência: " + minuscula(dv));
        r.paragrafo().frase("A ferramenta reúne a evidência; a decisão de encerrar é da Vivo.");
        r.links.add(verOrdens(15, k));
        return r;
    }

    /** O comportamento de maior potencial observado entre as ordens em aberto (docs/15, secoes 5.3 e 5.9). */
    private Resposta comportamento(Consulta k) {
        var r = new Resposta("COMPORTAMENTO");
        var f = FiltroSql.completo(k.c().filtros(), "o");
        var l = jdbc.queryForList("""
            select c.nome, count(*) filter (where not o.coletado) abertas, count(*) filter (where not o.coletado and o.potencial is not null) com_pot,
                   round(avg(o.potencial) filter (where not o.coletado), 1) pot
            from ordem o left join parceiro pf on pf.id = o.parceiro_final_id join comportamento c on c.codigo = o.comportamento
            where %s group by c.nome
            having count(*) filter (where not o.coletado and o.potencial is not null) > 0 order by 4 desc nulls last""".formatted(f.where()), f.params());
        r.campos.addAll(List.of("comportamento (VIS1 e primeira resposta da Aura)", "QTDE_TOT_VISITA", "COLETADO"));
        r.fontes.add("ordem, comportamento");
        if (l.isEmpty()) { r.frase("Nenhum comportamento tem ordens em aberto com potencial observado" + recorte(k) + "."); return r; }
        var x = l.get(0);
        r.frase("O comportamento com maior potencial observado entre as ordens em aberto" + recorte(k) + " é \"" + x.get("nome") + "\": "
                + pct(x.get("pot")) + " em média, em " + inteiro(x.get("com_pot")) + " ordens em aberto com potencial calculado.");
        var outros = new ArrayList<String>();
        for (int i = 1; i < Math.min(3, l.size()); i++) outros.add("\"" + l.get(i).get("nome") + "\" (" + pct(l.get(i).get("pot")) + ")");
        if (!outros.isEmpty()) r.frase("Em seguida: " + lista(outros) + ".");
        r.paragrafo().frase("Potencial observado é a frequência de coleta na próxima visita entre ordens do mesmo comportamento, na base;"
                + " não é previsão. O que foi feito depois em cada comportamento está na tela de Clusterização.");
        r.links.add(link("Abrir a Clusterização", "/f2", k));
        return r;
    }

    /** Aceite 4: os destaques do scorecard (T10), no periodo da pergunta. */
    @SuppressWarnings("unchecked")
    private Resposta parceiros(String p, Consulta k) {
        var r = new Resposta("PARCEIROS");
        String per;
        if (p.matches(".*\\b(12 meses|ano|anual)\\b.*")) per = "12m";
        else if (p.matches(".*\\b(3 meses|trimestre|tres meses)\\b.*")) per = "3m";
        else if (p.matches(".*\\bmes\\b.*")) per = "mes";
        else per = Optional.ofNullable(k.q().getFirst("periodo")).orElse("3m");
        var k2 = k.com("periodo", per);
        var s = painel.parceiros(k2.q());
        r.campos.addAll((List<String>) s.get("campos"));
        r.fontes.add((String) s.get("fonte"));
        r.links.add(link("Ver parceiros", "/f2", k, "aba", "parceiros", "periodo", per));
        r.links.add(link("Ver as ordens", "/ordens", k, "situacao", slug(9), "periodo", per));
        var periodo = (Ponto09.Periodo) s.get("periodo");
        if (periodo == null) { r.frase("Sem base carregada para o scorecard."); return r; }
        String quando = "mes".equals(per) ? "em " + periodo.rotulo() : periodo.rotulo();
        var dest = (List<Ponto09.Destaque>) s.get("destaques");
        int limiar = repo.parametro("P9_LIMIAR_PP", 10);
        Object minimo = s.get("amostraMinima");
        if (dest.isEmpty()) {
            r.frase(abre(k) + "nenhum parceiro fora do padrão " + quando + ": nenhum fica mais de " + limiar
                    + " pontos acima da mediana do cluster com " + minimo + " visitas ou mais.");
            return r;
        }
        r.frase(abre(k) + dest.size() + " " + plural(dest.size(), "destaque", "destaques") + " " + quando
                + ", por parceiro e cluster, mais de " + limiar + " pontos acima da mediana do cluster:");
        var partes = new ArrayList<String>();
        for (var x : dest.subList(0, Math.min(5, dest.size())))
            partes.add(x.parceiro() + " em " + x.cluster() + ", " + minuscula(Ponto09.rotuloDimensao(x.dimensao())) + " " + pct(x.valor())
                    + " contra " + pct(x.mediana()) + " de mediana (" + inteiro(x.base()) + ("ISC".equals(x.dimensao()) ? " insucessos)" : " visitas)"));
        r.frase(String.join("; ", partes) + ".");
        if (dest.size() > 5) r.frase("Mais " + (dest.size() - 5) + " na tela de parceiros.");
        r.paragrafo().frase("A cerca mostra a evidência de campo; a conversa com o parceiro é da gestão de parceiros.");
        return r;
    }

    /** Resumo de um ponto: o numero do cartao, a nota, os destaques do primeiro quadro, a regra e a recomendacao. */
    private Resposta resumoPonto(int n, Consulta k) {
        var r = new Resposta("RESUMO_PONTO");
        var meta = repo.ponto(n);
        if (meta == null) { r.modeloPode = false; r.frase("Situação não encontrada."); return r; }
        String nome = "Situação \"" + meta.get("nome") + "\"";
        r.campos.addAll(repo.campos(n));
        r.links.add(analise(n, k));
        if (!pontos.pronto(n)) {
            r.modeloPode = false;
            r.frase(nome + ", ainda está em construção. Ele vai responder: " + minuscula(semPonto((String) meta.get("pergunta"))) + ".");
            return r;
        }
        var a = pontos.analise(n);
        long lista = pontos.contar(a, k.c());
        var cartao = a.cartao(k.c(), lista);
        r.frase(nome + "," + recorte(k) + ": " + inteiro(cartao.valor()) + " " + cartao.unidade() + " " + cartao.rotulo() + ".");
        r.frase(cartao.nota());
        var falta = a.aguardando(k.c());
        if (falta != null) r.frase(falta.titulo() + " " + falta.pergunta() + ": " + minuscula(falta.texto()));
        if (!(cartao.valor() instanceof Number v && v.longValue() == lista))
            r.frase("Lista: " + inteiro(lista) + " " + plural(lista, "ordem", "ordens") + ".");
        r.paragrafo();
        for (var quadro : a.quadros(k.c())) {
            var dest = quadro.linhas().stream().filter(Quadro.Linha::destaque).map(Quadro.Linha::rotulo).limit(3).toList();
            if (dest.isEmpty()) continue;
            r.frase("Em destaque no quadro \"" + quadro.titulo() + "\": " + String.join(", ", dest) + ".");
            break;
        }
        r.frase("Regra: " + a.regra(k.c()));
        if (meta.get("recomendacao") != null) r.paragrafo().frase("Recomendação: " + meta.get("recomendacao"));
        r.fontes.add(a.fonte());
        r.links.add(verOrdens(n, k));
        return r;
    }

    /** Onde a jornada se rompe (T4): os cinco grupos, o contato antes da 1a visita e as listas dos pontos 1 e 4. */
    @SuppressWarnings("unchecked")
    private Resposta rupturas(Consulta k) {
        var r = new Resposta("RUPTURAS");
        var m = rupturas.rupturas(k.q());
        r.frase(inteiro(m.get("total")) + " ordens" + recorte(k) + ", por agendamento e contato antes da 1ª visita:");
        var partes = new ArrayList<String>();
        for (var g : (List<Map<String, Object>>) m.get("grupos")) {
            var nums = (Map<String, Object>) g.get("numeros");
            if (nums == null) nums = g;
            partes.add(minuscula((String) g.get("rotulo")) + ", " + inteiro(nums.get("ordens")) + " (" + pct(g.get("parte")) + "), coleta "
                    + pct(nums.get("taxa")));
        }
        r.frase(String.join("; ", partes) + ".");
        r.paragrafo();
        for (var c : (List<Map<String, Object>>) m.get("contato")) {
            var com = (Map<String, Object>) c.get("com");
            var sem = (Map<String, Object>) c.get("sem");
            r.frase(c.get("rotulo") + ": coleta na 1ª visita " + pct(com.get("taxa1")) + " com contato antes, " + pct(sem.get("taxa1"))
                    + " sem (" + pp(d(c, "diferenca")) + ").");
        }
        var listas = (Map<String, Object>) m.get("listas");
        r.paragrafo().frase("Sem agendamento e sem contato, ainda sem coleta: " + inteiro(listas.get("p1"))
                + ". Agendadas com contato só depois da visita: " + inteiro(listas.get("p4")) + ".");
        r.frase("É comparação observada na base, não prova causa.");
        r.campos.addAll((List<String>) m.get("campos"));
        r.fontes.add((String) m.get("fonte"));
        r.links.add(link("Ver rupturas", "/f1/rupturas", k));
        r.links.add(verOrdens(1, k));
        return r;
    }

    /** Indicador F1-01, com o corte que a pergunta pedir (parceiro, UF, regional ou cluster). */
    private Resposta semContato(String p, Consulta k) {
        var r = new Resposta("F1_01");
        IndicadorResposta ir = ind01.calcular(k.c().filtros());
        var v = ir.valor();
        r.frase(abre(k) + "indicador F1-01, " + minuscula(ir.nome()) + ": " + inteiro(v.get("semContato")) + " de "
                + inteiro(v.get("ordens")) + " ordens (" + pct(v.get("percentual")) + "). Entre as não coletadas, "
                + pct(v.get("percentualSobreNaoColetadas")) + ".");
        String chave = p.contains("parceir") ? "parceiro" : p.matches(".*\\buf\\b.*") ? "uf" : p.contains("regional") ? "regional" : "cluster";
        var serie = ir.series().getOrDefault(chave, List.of());
        if (!serie.isEmpty()) {
            var partes = serie.stream().limit(3).map(s -> s.rotulo() + ", " + inteiro(s.valor()) + " (" + pct(s.percentual()) + ")").toList();
            r.frase("Mais ordens sem contato por " + chave + ": " + String.join("; ", partes) + ".");
        }
        r.campos.addAll(ir.campos());
        r.fontes.add(ir.fonte());
        r.links.add(link("Abrir a Auditoria", "/f1", k));
        return r;
    }

    private Resposta total(Consulta k) {
        var r = new Resposta("RECORTE");
        var f = FiltroSql.completo(k.c().filtros(), "a");
        var t = jdbc.queryForMap("select coalesce(sum(ordens), 0) o, coalesce(sum(coletadas), 0) c from agg_ordem a where " + f.where(),
                f.params());
        long o = n(t, "o"), c = n(t, "c");
        r.frase((k.todaBase() ? "A base inteira" : k.filtrada() ? "O recorte filtrado" : "A base inteira") + " tem " + inteiro(o) + " "
                + plural(o, "ordem", "ordens") + ", " + inteiro(c) + " " + plural(c, "coletada", "coletadas") + " (" + pct(Quadro.pct(c, o))
                + "). Data de corte: " + dia(k.c().corte()) + ".");
        r.campos.addAll(List.of("ORDEM DESCONEXÃO", "COLETADO"));
        r.fontes.add("agg_ordem (ordem)");
        return r;
    }

    // ------------------------------------------------------------------------------------------------ atalhos

    private record Atalho(String pergunta, String sobre) {}

    /** Atalhos de pergunta por frente, com identificadores de ordem tirados das listas no filtro atual. */
    public Map<String, Object> atalhos(int frente, MultiValueMap<String, String> q) {
        frente(frente);
        var k = consulta(q, false);
        var l = new ArrayList<Atalho>();
        boolean temBase = k.c().corte() != null;
        int x = repo.parametro("P5_X_DIAS", 10);
        switch (frente) {
            case 1 -> {
                l.add(new Atalho("Quantas ordens escolheram loja e não devolveram em " + x + " dias?", nomeSit(5)));
                l.add(new Atalho("Compare agendada e surpresa, com e sem contato antes da visita", "Contato antes da visita"));
                String o = temBase ? primeira(5, k) : null;
                if (o != null) l.add(new Atalho("Por que a ordem " + o + " está em \"" + nomeSit(5) + "\"?", nomeSit(5)));
                l.add(new Atalho("Resuma a situação \"" + nomeSit(1) + "\"", nomeSit(1)));
                l.add(new Atalho("Entre as ordens em aberto, quais as três regiões com mais ordens e a taxa de coleta de cada uma?", "Regiões"));
            }
            case 2 -> {
                l.add(new Atalho("Qual comportamento tem o maior potencial observado?", "Comportamentos"));
                l.add(new Atalho("Quais parceiros estão fora do padrão neste mês?", nomeSit(9)));
                String o = temBase ? primeira(6, k) : null;
                if (o != null) l.add(new Atalho("Por que a ordem " + o + " está em \"" + nomeSit(6) + "\"?", nomeSit(6)));
                l.add(new Atalho("Quais os cinco parceiros com mais ordens em aberto e a taxa de coleta de cada um?", "Parceiros"));
            }
            default -> {
                String o = temBase ? primeira(15, k.com("grupo", "INCOMPLETO")) : null;
                if (o != null) l.add(new Atalho("O que falta no histórico da ordem " + o + " para o encerramento?", nomeSit(15)));
                l.add(new Atalho("Resuma a situação \"" + nomeSit(15) + "\"", nomeSit(15)));
                l.add(new Atalho("Quantas ordens vão virar backlog no fechamento?", nomeSit(11)));
                l.add(new Atalho("Quantas ordens tem o recorte?", "Recorte"));
            }
        }
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("frente", frente);
        m.put("atalhos", l.stream().map(a -> Map.of("pergunta", a.pergunta(), "sobre", a.sobre())).toList());
        m.put("aguardando", PENDENTES.stream().filter(pd -> pd.frente() == frente).findFirst().map(AgenteService::aguardandoMapa).orElse(null));
        m.put("modo", modelo == null ? "REGRA" : "MODELO");
        m.put("rotuloModo", modelo == null ? ROTULO_REGRA : rotuloModelo());
        if (temBase) {
            var f = FiltroSql.completo(k.c().filtros(), "a");
            m.put("ordens", jdbc.queryForObject("select coalesce(sum(ordens), 0) from agg_ordem a where " + f.where(), f.params(), Long.class));
        }
        m.putAll(pontos.rodape(k.c()));
        return m;
    }

    private String primeira(int n, Consulta k) {
        var a = pontos.analise(n);
        if (a == null) return null;
        var l = pontos.linhas(a, k.c(), 0, 1);
        return l.isEmpty() ? null : (String) l.get(0).get("ordem");
    }

    // ------------------------------------------------------------------------------------------------ lote

    /**
     * "Preparar com o agente" (T12, passo 3): o rascunho do lote com os numeros do ponto e os campos de origem. Nunca e
     * mensagem ao cliente; o usuario edita antes de registrar.
     */
    public Map<String, Object> rascunhoLote(MultiValueMap<String, String> q, EnvioService.Pedido pedido) {
        int n = pedido.situacao() == null ? 0 : pedido.situacao();
        var k = consulta(q, false);
        var previa = lotes.previa(k.c(), pedido);
        var a = pontos.analise(n);
        var cartao = a.cartao(k.c(), pontos.contar(a, k.c()));
        var campos = repo.campos(n);
        String regra = previa.get("texto") + " Números do recorte: " + inteiro(cartao.valor()) + " " + cartao.unidade() + " "
                + cartao.rotulo() + "." + (cartao.nota() == null ? "" : " " + cartao.nota()) + " Campos de origem: "
                + String.join(", ", campos) + ". Rascunho preparado pelo agente; revise antes de registrar.";
        String texto = regra, origem = "Rascunho do agente, montado por regra", modo = "REGRA";
        if (modelo != null) {
            try {
                String tipo = "texto que acompanha o envio", destino = String.valueOf(previa.get("destinoRotulo"));
                String instrucao = "Reescreva o texto abaixo como " + tipo + " para " + destino + ", em até seis frases,"
                        + " mantendo todos os números, a data de corte e a lista de campos. Não escreva mensagem ao cliente.\n\n"
                        + regra;
                String doModelo = CompletableFuture.supplyAsync(() -> modelo.responder(SISTEMA, instrucao))
                        .get(limiteSegundos, TimeUnit.SECONDS);
                if (doModelo != null && !doModelo.isBlank()) {
                    texto = limpar(doModelo);
                    origem = "Rascunho do agente, " + modelo.descricao();
                    modo = "MODELO";
                }
            } catch (Exception e) {
                log.warn("Agente: o {} não respondeu ao rascunho ({}). Rascunho por regra.", modelo.descricao(), motivo(e));
            }
        }
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("texto", texto);
        m.put("textoOrigem", origem);
        m.put("modo", modo);
        m.put("campos", campos);
        m.put("quantidade", previa.get("quantidade"));
        return m;
    }

    // ------------------------------------------------------------------------------------------------ situacoes

    private String slug(int n) { var m = repo.ponto(n); return m == null ? String.valueOf(n) : String.valueOf(m.get("slug")); }

    private String nomeSit(int n) { var m = repo.ponto(n); return m == null ? "" : String.valueOf(m.get("nome")); }

    private Map<String, String> analise(int n, Consulta k) { return link("Abrir a análise", "/situacao/" + slug(n), k); }

    private Map<String, String> verOrdens(int n, Consulta k) { return link("Ver as ordens", "/ordens", k, "situacao", slug(n)); }

    /** A situacao citada pelo numero antigo ou pelo nome (docs/15, secao 6). */
    private Integer numeroSituacao(String p) {
        Integer n = numeroPonto(p);
        if (n != null) return n;
        for (int i = 1; i <= 15; i++) {
            String nome = nomeSit(i);
            if (!nome.isEmpty() && p.contains(normalizar(nome))) return i;
        }
        return null;
    }

    // ------------------------------------------------------------------------------------------------ consulta livre

    /** Catalogo de consultas para o modelo escolher (docs/17, item 1). Os nomes das situacoes e dos comportamentos vem da base. */
    private String sistemaEscolha() {
        var sb = new StringBuilder("""
            Você escolhe a consulta que responde à pergunta, na ferramenta Recupera+ (logística reversa da Vivo).
            As consultas são as mesmas das telas: o número que sair delas é o número que a tela mostra.
            Responda só com um objeto JSON, sem texto em volta. Opções:
            {"consulta":"agrupar","dimensao":D,"ordenar":O,"limite":N}
              Tabela por grupo com ordens na base, coletadas, percentual coletado e em aberto (os quadros da Visão geral).
              D: regiao (região, o cluster), parceiro (parceiro atual da ordem), tipo (tipo de desconexão: involuntária ou voluntária),
                 agendamento (visita agendada ou surpresa), fase (fase do fluxo de baixa, pela idade da ordem em meses),
                 resultado (último resultado da visita, só ordens em aberto), ano (ano da desconexão), equipamento (só HGU ou HGU e IPTV),
                 comportamento (comportamento do cliente), uf.
              O: abertas (mais ordens em aberto), ordens (mais ordens na base), coleta_maior, coleta_menor.
              N: de 1 a 20; sem número na pergunta, 10. Fase, ano, equipamento, tipo e agendamento trazem sempre todos os grupos.
            {"consulta":"comportamentos","detalhe":X}
              Comportamentos do cliente (tela de Clusterização): ordens, coletadas e em aberto por comportamento.
              X: "todos" (a lista); "mais_abertas" (o comportamento com mais ordens em aberto e o que foi feito depois dele: os quatro
              passos seguintes, com coleta e visitas e contatos por coleta, e o potencial da segunda visita em diante); "potencial" (o
              comportamento de maior potencial entre as ordens em aberto); ou o código de um comportamento da lista abaixo.
            {"consulta":"acoes"}: as ações enviadas (Ações registradas): piloto e controle, coletadas em cada grupo a cada carga e a diferença.
            {"consulta":"situacao","id":N}: uma situação (gatilho) da lista abaixo: quantas ordens, regra e recomendação.
            {"consulta":"situacoes"}: todas as situações, com a quantidade de ordens de cada uma.
            {"consulta":"contato_antes"}: onde a jornada se rompe: agendada ou surpresa, com ou sem contato antes da 1ª visita, e a coleta de cada grupo.
            {"consulta":"parceiros_fora","periodo":P}: parceiros fora do padrão no scorecard. P: mes, 3m ou 12m.
            {"consulta":"sem_contato","por":C}: ordens sem contato com o cliente. C: parceiro, uf, regional ou cluster.
            {"consulta":"total"}: quantas ordens, coletadas e em aberto no recorte.
            {"consulta":"nenhuma","motivo":"o que não dá para calcular com essas consultas e por quê, em uma frase"}
            Pergunta de distribuição (quantas por região, parceiro, tipo, agendamento, fase, ano, equipamento): agrupar.
            "Fluxo de baixa" é o nome das fases, não um pedido de baixa. Nunca invente consulta fora dessas.
            """);
        sb.append("Situações:");
        for (int i = 1; i <= 15; i++) {
            String nome = nomeSit(i);
            if (!nome.isEmpty()) sb.append(' ').append(i).append(": ").append(nome).append(';');
        }
        sb.append("\nComportamentos:");
        jdbc.query("select codigo, nome from comportamento order by posicao", Map.of(),
                rs -> { sb.append(' ').append(rs.getString(1)).append(": ").append(rs.getString(2)).append(';'); });
        return sb.toString();
    }

    private String pedidoEscolha(String pergunta, Consulta k, String tela) {
        return "Pergunta: " + pergunta + "\n" + (tela == null || tela.isBlank() ? "" : "Tela aberta: " + tela.strip() + "\n")
                + "Filtros aplicados: " + (k.filtrada() ? k.c().filtros().comoMapa().toString() : "nenhum");
    }

    /** Dimensao de agrupamento: expressao sobre "o", nome da coluna, quadro da lista de ordens e campo de origem. */
    private record Dim(String expr, String rotulo, String quadro, String campo) {}

    private static final Map<String, Dim> DIMENSOES = new LinkedHashMap<>();
    static {
        DIMENSOES.put("regiao", new Dim(VisaoGeralController.expressao("regiao"), "Região", "regiao", "CLUSTER"));
        DIMENSOES.put("parceiro", new Dim(VisaoGeralController.expressao("parceiro"), "Parceiro", "parceiro", "PARCEIRO_FINAL"));
        DIMENSOES.put("tipo", new Dim(VisaoGeralController.expressao("tipo"), "Tipo de desconexão", "tipo", "SITUACAO_CLIENTE"));
        DIMENSOES.put("agendamento", new Dim(VisaoGeralController.expressao("agendamento"), "Agendada ou surpresa", "agendamento",
                "SITUACAO_AGENDAMENTO"));
        DIMENSOES.put("resultado", new Dim(VisaoGeralController.expressao("resultado"), "Último resultado da visita", "resultado",
                "STATUS_ULTIMA_VISITA"));
        DIMENSOES.put("ano", new Dim(VisaoGeralController.expressao("ano"), "Ano da desconexão", "ano", "DATA_DESCONEXAO"));
        DIMENSOES.put("equipamento", new Dim(VisaoGeralController.expressao("equipamento"), "Equipamento", "equipamento", "QTDE_IPTV"));
        DIMENSOES.put("fase", new Dim("o.faixa_idade", "Fase do fluxo de baixa", null, "DATA_DESCONEXAO (meses até a data de referência)"));
        DIMENSOES.put("comportamento", new Dim("o.comportamento", "Comportamento", "comportamento",
                "comportamento (VIS1 e primeira resposta da Aura)"));
        DIMENSOES.put("uf", new Dim("o.uf", "UF", null, "UF"));
    }

    /** O nome do grupo como a tela mostra. */
    private String rotuloGrupo(String dim, String v) {
        return switch (dim) {
            case "fase" -> v == null ? "Sem fase" : Rotulos.fase(v) + " (" + Rotulos.FASE_MESES.getOrDefault(v, v) + ")";
            case "comportamento" -> v == null ? "Não informado" : jdbc.queryForList("select nome from comportamento where codigo = :c",
                    Map.of("c", v), String.class).stream().findFirst().orElse(v);
            case "uf" -> v == null ? "Não informado" : v;
            default -> VisaoGeralController.rotuloLinha(dim, v);
        };
    }

    /** Le a escolha do modelo e executa. Nulo: resposta que nao deu para ler. */
    @SuppressWarnings("unchecked")
    Resposta consultaLivre(String escolha, Consulta k) {
        if (escolha == null) return null;
        int a = escolha.indexOf('{'), b = escolha.lastIndexOf('}');
        if (a < 0 || b <= a) return null;
        Map<String, Object> j;
        try { j = new com.fasterxml.jackson.databind.ObjectMapper().readValue(escolha.substring(a, b + 1), Map.class); }
        catch (Exception e) { return null; }
        return executar(j, k);
    }

    /** Executa uma consulta do catalogo. Nulo: consulta desconhecida. */
    private Resposta executar(Map<String, Object> j, Consulta k) {
        String c = String.valueOf(j.get("consulta"));
        switch (c) {
            case "total" -> { return total(k); }
            case "agrupar" -> { return agrupar(j, k); }
            case "comportamentos" -> { return comportamentos(String.valueOf(j.getOrDefault("detalhe", "todos")), k); }
            case "acoes" -> { return acoesRegistradas(k); }
            case "contato_antes" -> { return rupturas(k); }
            case "situacao" -> {
                Integer n = j.get("id") instanceof Number x ? x.intValue() : null;
                return n == null || n < 1 || n > 15 ? null : resumoPonto(n, k);
            }
            case "parceiros_fora" -> {
                String per = String.valueOf(j.get("periodo"));
                return parceiros("mes".equals(per) ? "no mes" : "12m".equals(per) ? "em 12 meses" : "em 3 meses", k);
            }
            case "sem_contato" -> {
                String por = String.valueOf(j.get("por"));
                return semContato(switch (por) { case "parceiro" -> "por parceiro"; case "uf" -> "por uf"; case "regional" -> "por regional";
                    default -> "por cluster"; }, k);
            }
            case "nenhuma" -> {
                var r = new Resposta("SEM_CONSULTA_MODELO");
                r.modeloPode = false;
                String motivo = j.get("motivo") == null ? "a pergunta pede um dado que não está nas bases recebidas." : String.valueOf(j.get("motivo")).strip();
                r.frase("Não consigo calcular isso com as consultas da ferramenta: " + minuscula(motivo));
                return r;
            }
            case "situacoes" -> {
                var r = new Resposta("SITUACOES");
                var linhas = new ArrayList<List<String>>();
                for (var x : pontos.situacoes(k.c())) {
                    if (x.get("ordens") == null) continue;
                    linhas.add(List.of(String.valueOf(x.get("nome")), inteiro(x.get("ordens")), String.valueOf(x.get("destino"))));
                    r.frase("\"" + x.get("nome") + "\": " + inteiro(x.get("ordens")) + " ordens.");
                }
                r.tabela = tabela(List.of("Situação", "Ordens", "Destino"), linhas, null, k, "/situacoes");
                r.fontes.add("ordem");
                r.campos.add("as regras de cada situação, em Regras e parâmetros");
                return r;
            }
            default -> { return null; }
        }
    }

    /** Os quadros da Visao geral (docs/17, item 1.1): ordens na base, coletadas, percentual e em aberto, por grupo. */
    private Resposta agrupar(Map<String, Object> j, Consulta k) {
        String dim = String.valueOf(j.get("dimensao"));
        var d = DIMENSOES.get(dim);
        if (d == null) return null;
        boolean todos = Set.of("fase", "ano", "equipamento", "tipo", "agendamento").contains(dim);
        boolean soAbertas = "resultado".equals(dim);
        String criterio = String.valueOf(j.get("ordenar"));
        String ord = switch (dim) {
            case "fase" -> "case grupo when '0-6' then 1 when '7-12' then 2 when '13-24' then 3 when '25+' then 4 else 5 end";
            case "ano" -> "grupo desc";
            case "equipamento" -> "grupo";
            default -> switch (criterio) {
                case "ordens" -> "ordens desc, grupo";
                case "coleta_maior" -> "100.0 * coletadas / nullif(ordens, 0) desc nulls last, ordens desc";
                case "coleta_menor" -> "100.0 * coletadas / nullif(ordens, 0) nulls last, ordens desc";
                default -> "abertas desc, grupo";
            };
        };
        int lim = todos ? 50 : j.get("limite") instanceof Number nn ? Math.max(1, Math.min(20, nn.intValue())) : 10;
        var f = FiltroSql.completo(k.c().filtros(), "o");
        String onde = f.where() + (soAbertas ? " and not o.coletado" : "");
        var rows = jdbc.queryForList("""
            select * from (select %s grupo, count(*) ordens, count(*) filter (where o.coletado) coletadas,
                                  count(*) filter (where not o.coletado) abertas
                           from ordem o left join parceiro pf on pf.id = o.parceiro_final_id where %s group by 1) x
            order by %s limit %d""".formatted(d.expr(), onde, ord, lim), f.params());
        var tot = jdbc.queryForMap("select count(*) n, count(*) filter (where o.coletado) col, count(*) filter (where not o.coletado) ab,"
                + " count(distinct " + d.expr() + ") grupos from ordem o left join parceiro pf on pf.id = o.parceiro_final_id where " + onde,
                f.params());
        long grupos = n(tot, "grupos");
        var r = new Resposta("CONSULTA_" + dim.toUpperCase(Locale.ROOT));
        String porQue = d.rotulo().toLowerCase(Locale.ROOT);
        if (soAbertas) r.frase(abre(k) + inteiro(tot.get("ab")) + " ordens em aberto, por " + porQue + ":");
        else {
            r.frase(abre(k) + inteiro(tot.get("n")) + " ordens na base, " + inteiro(tot.get("col")) + " coletadas ("
                    + pct(Quadro.pct(n(tot, "col"), n(tot, "n"))) + ") e " + inteiro(tot.get("ab")) + " em aberto.");
            String quais = rows.size() < grupos ? ", os " + rows.size() + " com " + switch (criterio) {
                case "ordens" -> "mais ordens na base";
                case "coleta_maior" -> "maior percentual coletado";
                case "coleta_menor" -> "menor percentual coletado";
                default -> "mais ordens em aberto";
            } + " (de " + grupos + ")" : "";
            r.frase("Por " + porQue + quais + ":");
        }
        var linhas = new ArrayList<List<String>>();
        for (var x : rows) {
            String g = rotuloGrupo(dim, x.get("grupo") == null ? null : String.valueOf(x.get("grupo")));
            long o = ((Number) x.get("ordens")).longValue(), col = ((Number) x.get("coletadas")).longValue();
            if (soAbertas) {
                linhas.add(List.of(g, inteiro(x.get("abertas"))));
                r.paragrafo().frase(g + ": " + inteiro(x.get("abertas")) + " em aberto.");
                continue;
            }
            String taxa = pct(Quadro.pct(col, o));
            linhas.add(List.of(g, inteiro(o), inteiro(col), taxa, inteiro(x.get("abertas"))));
            r.paragrafo().frase(g + ": " + inteiro(o) + " ordens na base, " + inteiro(col) + " coletadas (" + taxa + "), "
                    + inteiro(x.get("abertas")) + " em aberto.");
        }
        String[] extras = null;
        if (rows.size() == 1 && rows.get(0).get("grupo") != null) {
            String v = String.valueOf(rows.get(0).get("grupo"));
            if (d.quadro() != null) extras = new String[]{"quadro", d.quadro(), "linha", v};
            else if ("fase".equals(dim)) extras = new String[]{"faixaIdade", v};
        }
        r.tabela = tabela(soAbertas ? List.of(d.rotulo(), "Em aberto") : List.of(d.rotulo(), "Ordens na base", "Coletadas", "% coletadas", "Em aberto"),
                linhas, extras, k, "comportamento".equals(dim) ? "/f2" : "fase".equals(dim) ? "/f3" : "/");
        r.tabela.put("ordens", tot.get("n"));
        r.fontes.add("ordem (os quadros da Visão geral)");
        r.campos.addAll(List.of("COLETADO", d.campo()));
        return r;
    }

    private static final List<String> VISITA = List.of("", "", "segunda visita", "terceira visita", "quarta visita em diante");

    /** Comportamentos (docs/17, item 1.2): a lista, ou o que foi feito depois em um deles, com o potencial. */
    @SuppressWarnings("unchecked")
    private Resposta comportamentos(String detalhe, Consulta k) {
        if ("potencial".equals(detalhe)) return comportamento(k);
        var f = FiltroSql.completo(k.c().filtros(), "o");
        var lista = new ArrayList<>(temas.comportamentos(f));
        var r = new Resposta("COMPORTAMENTOS");
        r.fontes.add("ordem, comportamento (tela de Clusterização)");
        r.campos.addAll(List.of("comportamento (VIS1 e primeira resposta da Aura)", "COLETADO"));
        r.links.add(link("Abrir a Clusterização", "/f2", k));
        if (lista.isEmpty()) { r.frase("Nenhuma ordem com comportamento" + recorte(k) + "."); return r; }
        lista.sort(Comparator.comparingLong((Map<String, Object> x) -> n(x, "abertas")).reversed());
        Map<String, Object> alvo = null;
        if ("mais_abertas".equals(detalhe)) alvo = lista.get(0);
        else if (!"todos".equals(detalhe) && detalhe != null) {
            String dn = normalizar(detalhe);
            alvo = lista.stream().filter(x -> String.valueOf(x.get("codigo")).equalsIgnoreCase(detalhe)
                    || normalizar(String.valueOf(x.get("nome"))).equals(dn)).findFirst().orElse(null);
        }
        if (alvo == null) {
            long tot = lista.stream().mapToLong(x -> n(x, "ordens")).sum(), ab = lista.stream().mapToLong(x -> n(x, "abertas")).sum();
            r.frase(abre(k) + inteiro(tot) + " ordens, " + inteiro(ab) + " em aberto, por comportamento do cliente:");
            var linhas = new ArrayList<List<String>>();
            for (var x : lista) {
                linhas.add(List.of(String.valueOf(x.get("nome")), inteiro(x.get("ordens")), pct(x.get("coletadas")), inteiro(x.get("abertas"))));
                r.paragrafo().frase("\"" + x.get("nome") + "\": " + inteiro(x.get("ordens")) + " ordens, " + pct(x.get("coletadas"))
                        + " coletadas, " + inteiro(x.get("abertas")) + " em aberto.");
            }
            r.tabela = tabela(List.of("Comportamento", "Ordens na base", "% coletadas", "Em aberto"), linhas, null, k, "/f2");
            r.tabela.put("ordens", tot);
            return r;
        }
        String codigo = String.valueOf(alvo.get("codigo"));
        var det = temas.comportamento(codigo, k.q());
        boolean maior = alvo == lista.get(0);
        r.frase(abre(k) + (maior ? "o comportamento com mais ordens em aberto é" : "o comportamento") + " \"" + alvo.get("nome") + "\": "
                + inteiro(alvo.get("abertas")) + " em aberto, de " + inteiro(alvo.get("ordens")) + " ordens na base (" + pct(alvo.get("coletadas"))
                + " coletadas).");
        if (maior && lista.size() > 1) {
            var seg = new ArrayList<String>();
            for (int i = 1; i < Math.min(3, lista.size()); i++)
                seg.add("\"" + lista.get(i).get("nome") + "\" (" + inteiro(lista.get(i).get("abertas")) + " em aberto)");
            r.frase("Em seguida: " + lista(seg) + ".");
        }
        r.paragrafo().frase("O que foi feito depois, neste comportamento:");
        var linhas = new ArrayList<List<String>>();
        for (var x : (List<Map<String, Object>>) det.get("passos")) {
            boolean semMedida = "SEM_NOVA".equals(x.get("passo"));
            linhas.add(List.of(String.valueOf(x.get("nome")), inteiro(x.get("ordens")), semMedida ? "sem medida" : pct(x.get("coletadas")),
                    x.get("visitasPorColeta") == null ? "sem dado" : dec(d(x, "visitasPorColeta")),
                    x.get("contatosPorColeta") == null ? "sem dado" : dec(d(x, "contatosPorColeta"))));
            r.paragrafo().frase(x.get("nome") + ": " + inteiro(x.get("ordens")) + " ordens" + (semMedida ? "."
                    : ", " + pct(x.get("coletadas")) + " coletadas, " + (x.get("visitasPorColeta") == null ? "sem coleta para medir visitas"
                    : dec(d(x, "visitasPorColeta")) + " visitas e " + dec(d(x, "contatosPorColeta")) + " contatos por coleta") + "."));
        }
        if (det.get("conclusao") != null) r.paragrafo().frase((String) det.get("conclusao"));
        var pot = (List<Map<String, Object>>) det.get("potencial");
        if (!pot.isEmpty()) {
            var partes = new ArrayList<String>();
            for (var x : pot) {
                int t = (int) n(x, "tentativa");
                partes.add((t < VISITA.size() ? VISITA.get(t) : t + "ª visita") + ", " + inteiro(x.get("chegaram")) + " chegaram e "
                        + inteiro(x.get("coletadas")) + " coletaram (" + pct(x.get("coletaram")) + ")");
            }
            r.paragrafo().frase("Potencial, entre as ordens deste comportamento que chegaram a cada visita: " + String.join("; ", partes) + ".");
        }
        r.paragrafo().frase((String) det.get("aviso"));
        r.campos.addAll((List<String>) det.get("campos"));
        r.tabela = tabela(List.of("Passo seguinte", "Ordens", "% coletadas", "Visitas por coleta", "Contatos por coleta"), linhas,
                new String[]{"quadro", "comportamento", "linha", codigo}, k, "/f2");
        r.tabela.put("ordens", alvo.get("ordens"));
        r.links.add(link("Ver as ordens", "/ordens", k, "quadro", "comportamento", "linha", codigo, "aberto", "1"));
        return r;
    }

    /** Acoes registradas (docs/17, item 1.3): piloto e controle, coletadas em cada grupo por carga, e a diferenca. */
    @SuppressWarnings("unchecked")
    private Resposta acoesRegistradas(Consulta k) {
        var r = new Resposta("ACOES");
        r.fontes.add("acao_lote, acao_lote_ordem, carga_ordem (Ações registradas)");
        r.campos.addAll(List.of("ORDEM DESCONEXÃO", "COLETADO, em cada carga"));
        r.links.add(link("Ver ações registradas", "/acoes", k.semFiltros()));
        var lista = new ArrayList<>((List<Map<String, Object>>) acoes.painel().get("acoes"));
        if (lista.isEmpty()) {
            r.frase("Nenhuma ação enviada até agora. Uma ação sai de uma situação, em \"Enviar à ...\", e passa a ser medida na carga seguinte.");
            return r;
        }
        Collections.reverse(lista);
        long piloto = lista.stream().mapToLong(x -> n(x, "recebem")).sum(), controle = lista.stream().mapToLong(x -> n(x, "controle")).sum();
        r.frase(lista.size() + " " + plural(lista.size(), "ação enviada", "ações enviadas") + ", " + inteiro(piloto) + " ordens no piloto e "
                + inteiro(controle) + " no controle. A medida é entre as ordens em aberto no envio: quantas foram coletadas em cada carga seguinte.");
        var linhas = new ArrayList<List<String>>();
        for (var a : lista) {
            var det = acoes.detalhe(n(a, "id"));
            String nome = String.valueOf(a.get("situacao"));
            r.paragrafo().frase("\"" + nome + "\", enviada com dados até " + dia(a.get("dataCorte"))
                    + (a.get("protocolo") == null ? "" : " (" + a.get("protocolo") + ")") + ": " + inteiro(a.get("recebem")) + " ordens no piloto, "
                    + inteiro(a.get("controle")) + " no controle.");
            var curva = (List<Map<String, Object>>) det.get("curva");
            if (curva.isEmpty()) { r.frase("Ainda sem carga completa depois do envio: a medição começa na próxima."); continue; }
            var partes = new ArrayList<String>();
            for (var ponto : curva) {
                var p = (Map<String, Object>) ponto.get("piloto");
                var c = (Map<String, Object>) ponto.get("controle");
                Double dif = p != null && c != null && p.get("pct") != null && c.get("pct") != null
                        ? Math.round((d(p, "pct") - d(c, "pct")) * 10) / 10.0 : null;
                linhas.add(List.of(nome, dia(ponto.get("dadosAte")), grupo(p), grupo(c), dif == null ? "sem dado" : pp(dif)));
                partes.add(dia(ponto.get("dadosAte")) + ", piloto " + grupo(p) + " e controle " + grupo(c) + (dif == null ? "" : " (" + pp(dif) + ")"));
            }
            r.frase("Coletadas por carga: " + String.join("; ", partes) + ".");
            if (det.get("diferenca") != null) r.frase("Na última carga, a diferença entre piloto e controle é de " + pp(d(det, "diferenca")) + ".");
        }
        r.paragrafo().frase("A diferença é observada entre os dois grupos, sorteados no envio; cargas incompletas não entram na medição.");
        r.tabela = tabela(List.of("Ação", "Carga", "Piloto, coletadas", "Controle, coletadas", "Diferença"), linhas, null, k.semFiltros(), "/acoes");
        r.tabela.remove("abrir");
        r.tabela.remove("exportar");
        return r;
    }

    private static String grupo(Map<String, Object> g) {
        if (g == null) return "sem grupo";
        return inteiro(g.get("coletadas")) + " de " + inteiro(g.get("abertas")) + " (" + pct(g.get("pct")) + ")";
    }

    /** Tabela da resposta, com os tres botoes: mostrar na tela, abrir as ordens (em aberto) e exportar. */
    private Map<String, Object> tabela(List<String> colunas, List<List<String>> linhas, String[] extras, Consulta k, String tela) {
        Map<String, Object> t = new LinkedHashMap<>();
        t.put("colunas", colunas);
        t.put("linhas", linhas);
        t.put("mostrar", link("Mostrar na tela", tela, k).get("para"));
        var ex = new ArrayList<String>(extras == null ? List.of() : Arrays.asList(extras));
        ex.add("aberto");
        ex.add("1");
        var abrir = link("Abrir as ordens", "/ordens", k, ex.toArray(String[]::new));
        t.put("abrir", abrir.get("para"));
        String para = abrir.get("para");
        t.put("exportar", para.contains("?") ? para.substring(para.indexOf('?') + 1) : "");
        return t;
    }

    // ------------------------------------------------------------------------------------------------ modelo

    private String chamarModelo(String pergunta, Resposta r, Consulta k) {
        String filtros = k.todaBase() ? "nenhum (a pergunta pede toda a base)"
                : k.filtrada() ? k.c().filtros().comoMapa().toString() : "nenhum";
        String tela = TELA.get();
        String contexto = (tela == null || tela.isBlank() ? "" : "Tela aberta: " + tela.strip().substring(0, Math.min(200, tela.strip().length())) + "\n") + "Filtros: " + filtros + "\nData de corte: " + dia(k.c().corte()) + "\nResultado das consultas:\n" + r.texto
                + "\nCampos de origem: " + String.join(", ", r.campos) + "\nFonte: " + String.join(", ", r.fontes);
        return modelo.responder(SISTEMA, "Pergunta: " + pergunta + "\n\n" + contexto + "\n\nResponda à pergunta com esses dados.");
    }

    /** Sem traco longo na interface (CLAUDE.md, regra 7). */
    static String limpar(String s) {
        return s.strip().replace(" — ", ", ").replace("—", ", ").replace(" – ", ", ").replace("–", "-");
    }
}
