package br.com.eng.recupera.agente;

import br.com.eng.recupera.base.BaseService;
import br.com.eng.recupera.base.RecusaCarga;
import br.com.eng.recupera.filtro.FiltroParams;
import br.com.eng.recupera.filtro.FiltroSql;
import br.com.eng.recupera.indicador.IndicadorResposta;
import br.com.eng.recupera.indicador.f1.F1Ind01OrdensSemContato;
import br.com.eng.recupera.lote.EnvioService;
import br.com.eng.recupera.painel.OrdemController;
import br.com.eng.recupera.painel.PainelController;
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

    public AgenteService(NamedParameterJdbcTemplate jdbc, BaseService base, PontoService pontos, PontoRepository repo,
                         PainelController painel, OrdemController ordem, RupturasController rupturas, EnvioService lotes,
                         F1Ind01OrdensSemContato ind01, ProvedorModelo provedor,
                         @Value("${recupera.agente.limite-segundos:90}") int limiteSegundos) {
        this.jdbc = jdbc; this.base = base; this.pontos = pontos; this.repo = repo; this.painel = painel; this.ordem = ordem;
        this.rupturas = rupturas; this.lotes = lotes; this.ind01 = ind01; this.limiteSegundos = limiteSegundos;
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

    /** Verbos de acao: o agente nao executa nenhum deles. */
    private static final Pattern RECUSA = Pattern.compile("\\b(dispare|disparar|dispara|envie|enviar|mande|mandar|altere|alterar|mude|"
            + "mudar|apague|apagar|exclua|excluir|cancele|cancelar|baixe|baixar|dar baixa|de baixa|da baixa|decida|decidir|aprove|"
            + "aprovar|mensagem final|mensagem para o cliente|mensagem ao cliente)\\b");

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
                    "\"Quanto vale recuperar este perfil?\" depende do custo por visita, do valor do equipamento e do identificador de cliente."),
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
    private static final Pattern RUPTURAS = Pattern.compile("\\b(ruptura|rupturas|rompe|surpresa|surpresas|agendada e|agendadas e)\\b");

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
        Resposta r0 = k.c().corte() == null ? semBase(k) : rotear(frente, original, p, k);
        if ("SEM_CONSULTA".equals(r0.intencao) && modelo != null) {
            try {
                String escolha = CompletableFuture.supplyAsync(() -> modelo.responder(SISTEMA_ESCOLHA, pedidoEscolha(original, k, telaPedida)))
                        .get(limiteSegundos, TimeUnit.SECONDS);
                var livre = consultaLivre(escolha, k);
                if (livre != null) r0 = livre;
            } catch (Exception e) {
                log.warn("Agente: o {} não escolheu a consulta ({}).", modelo.descricao(), motivo(e));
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
        if (RECUSA.matcher(p).find()) return recusa(k);
        for (var pend : PENDENTES) if (pend.padrao().matcher(p).find()) return aguardando(pend);

        var citadas = ordensCitadas(original);
        if (!citadas.achadas().isEmpty()) {
            var e = citadas.achadas().entrySet().iterator().next();
            if (HISTORICO.matcher(p).find()) return historico(e.getKey(), k);
            return porQue(e.getKey(), e.getValue(), numeroSituacao(p), k);
        }
        if (!citadas.candidatas().isEmpty() && p.contains("ordem")) return ordemFora(citadas.candidatas().get(0));

        if (p.contains("loja") && p.contains("devolv")) return ponto5(p, k);
        if ((p.contains("perfil") || p.contains("comportamento")) && PERFIL.matcher(p).find()) return comportamento(k);
        if (p.contains("parceir") && PARCEIROS.matcher(p).find()) return parceiros(p, k);
        Integer n = numeroSituacao(p);
        if (n != null) return resumoPonto(n, k);
        if (RUPTURAS.matcher(p).find()) return rupturas(k);
        for (var t : TEMAS) if (t.padrao().matcher(p).find()) return resumoPonto(t.ponto(), k);
        if (p.contains("sem contato")) return semContato(p, k);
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
        r.links.add(link("Ver parceiros", "/f2/parceiros", k, "periodo", per));
        r.links.add(link("Ver lista do ponto 09", "/ponto/9/lista", k, "periodo", per));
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
        r.links.add(link("Ver painel da frente 1", "/f1", k));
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

    private static final String SISTEMA_ESCOLHA = """
        Você escolhe a consulta que responde à pergunta, para a ferramenta Recupera+ (logística reversa da Vivo).
        Responda só com um objeto JSON, sem texto em volta. Opções:
        {"consulta":"agrupar","dimensao":D,"ordenar":O,"limite":N}
          D: regiao, parceiro, tipo (tipo de desconexão), agendamento, resultado (último resultado da visita), ano (da desconexão),
             equipamento, comportamento, fase, uf
          O: abertas (mais ordens em aberto), ordens (mais ordens), coleta_maior, coleta_menor. N: de 1 a 20.
          A tabela traz, por grupo: ordens em aberto, ordens, e percentual coletado.
        {"consulta":"total"}: quantas ordens, coletadas e em aberto no recorte.
        {"consulta":"situacoes"}: as situações (gatilhos) com a quantidade de ordens de cada uma.
        {"consulta":"nenhuma","motivo":"o que não dá para calcular com essas consultas e por quê, em uma frase"}
        Nunca invente consulta fora dessas.""";

    private String pedidoEscolha(String pergunta, Consulta k, String tela) {
        return "Pergunta: " + pergunta + "\n" + (tela == null || tela.isBlank() ? "" : "Tela aberta: " + tela.strip() + "\n")
                + "Filtros aplicados: " + (k.filtrada() ? k.c().filtros().comoMapa().toString() : "nenhum");
    }

    private static final Map<String, String[]> DIMENSOES = new LinkedHashMap<>();
    static {
        DIMENSOES.put("regiao", new String[]{"o.cluster", "Região", "regiao"});
        DIMENSOES.put("parceiro", new String[]{"o.parceiro", "Parceiro", "parceiro"});
        DIMENSOES.put("tipo", new String[]{"o.situacao_cliente", "Tipo de desconexão", "tipo"});
        DIMENSOES.put("agendamento", new String[]{"o.situacao_agendamento", "Agendamento", "agendamento"});
        DIMENSOES.put("resultado", new String[]{"coalesce(o.status_ultima_visita, 'NAO VISITADO')", "Último resultado da visita", "resultado"});
        DIMENSOES.put("ano", new String[]{"extract(year from o.data_desconexao)::int::text", "Ano da desconexão", "ano"});
        DIMENSOES.put("equipamento", new String[]{"case when coalesce(o.qtde_iptv, 0) > 0 then 'HGU_IPTV' else 'HGU' end", "Equipamento", "equipamento"});
        DIMENSOES.put("comportamento", new String[]{"o.comportamento", "Comportamento", "comportamento"});
        DIMENSOES.put("fase", new String[]{"o.faixa_idade", "Fase", null});
        DIMENSOES.put("uf", new String[]{"o.uf", "UF", null});
    }

    private String rotuloGrupo(String dim, String v) {
        if (v == null) return "não informado";
        return switch (dim) {
            case "tipo" -> br.com.eng.recupera.painel.Rotulos.tipo(v);
            case "fase" -> br.com.eng.recupera.painel.Rotulos.fase(v);
            case "comportamento" -> jdbc.queryForList("select nome from comportamento where codigo = :c", Map.of("c", v), String.class)
                    .stream().findFirst().orElse(v);
            case "ano", "uf" -> v;
            default -> br.com.eng.recupera.painel.Rotulos.nome(v);
        };
    }

    /** Executa a consulta escolhida pelo modelo. Nulo: resposta que nao deu para ler. */
    @SuppressWarnings("unchecked")
    Resposta consultaLivre(String escolha, Consulta k) {
        if (escolha == null) return null;
        int a = escolha.indexOf('{'), b = escolha.lastIndexOf('}');
        if (a < 0 || b <= a) return null;
        Map<String, Object> j;
        try { j = new com.fasterxml.jackson.databind.ObjectMapper().readValue(escolha.substring(a, b + 1), Map.class); }
        catch (Exception e) { return null; }
        String c = String.valueOf(j.get("consulta"));
        switch (c) {
            case "total" -> { return total(k); }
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
                long soma = 0;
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
            case "agrupar" -> {
                String dim = String.valueOf(j.get("dimensao"));
                var d = DIMENSOES.get(dim);
                if (d == null) return null;
                String ord = switch (String.valueOf(j.get("ordenar"))) {
                    case "ordens" -> "ordens desc";
                    case "coleta_maior" -> "100.0 * coletadas / ordens desc, ordens desc";
                    case "coleta_menor" -> "100.0 * coletadas / ordens, ordens desc";
                    default -> "abertas desc";
                };
                int lim = j.get("limite") instanceof Number nn ? Math.max(1, Math.min(20, nn.intValue())) : 10;
                var f = FiltroSql.completo(k.c().filtros(), "o");
                var rows = jdbc.queryForList("""
                    select * from (select %s grupo, count(*) ordens, count(*) filter (where o.coletado) coletadas,
                                          count(*) filter (where not o.coletado) abertas
                                   from ordem o left join parceiro pf on pf.id = o.parceiro_final_id where %s group by 1) x
                    order by %s limit %d""".formatted(d[0], f.where(), ord, lim), f.params());
                var tot = jdbc.queryForMap("select count(*) n, count(*) filter (where not o.coletado) ab from ordem o left join parceiro pf"
                        + " on pf.id = o.parceiro_final_id where " + f.where(), f.params());
                var r = new Resposta("CONSULTA_" + dim.toUpperCase(Locale.ROOT));
                r.frase(abre(k) + inteiro(tot.get("n")) + " ordens, " + inteiro(tot.get("ab")) + " em aberto. Por " + d[1].toLowerCase(Locale.ROOT) + ":");
                var linhas = new ArrayList<List<String>>();
                for (var x : rows) {
                    String g = rotuloGrupo(dim, x.get("grupo") == null ? null : String.valueOf(x.get("grupo")));
                    long n = ((Number) x.get("ordens")).longValue(), col = ((Number) x.get("coletadas")).longValue();
                    String taxa = pct(n == 0 ? null : Math.round(col * 1000.0 / n) / 10.0);
                    linhas.add(List.of(g, inteiro(x.get("abertas")), inteiro(n), taxa));
                    r.paragrafo().frase(g + ": " + inteiro(x.get("abertas")) + " em aberto, " + inteiro(n) + " ordens, " + taxa + " coletadas.");
                }
                String unica = rows.size() == 1 && d[2] != null && rows.get(0).get("grupo") != null ? String.valueOf(rows.get(0).get("grupo")) : null;
                r.tabela = tabela(List.of(d[1], "Em aberto", "Ordens", "Coletadas"), linhas, unica == null ? null : new String[]{d[2], unica}, k, "/");
                r.tabela.put("ordens", tot.get("n"));
                r.fontes.add("ordem");
                r.campos.addAll(List.of("COLETADO", switch (dim) {
                    case "regiao" -> "CLUSTER"; case "parceiro" -> "PARCEIRO_FINAL"; case "tipo" -> "SITUACAO_CLIENTE";
                    case "agendamento" -> "SITUACAO_AGENDAMENTO"; case "resultado" -> "STATUS_ULTIMA_VISITA"; case "ano", "fase" -> "DATA_DESCONEXAO";
                    case "equipamento" -> "QTDE_IPTV"; case "uf" -> "UF"; default -> "comportamento (VIS1 e primeira resposta da Aura)";
                }));
                return r;
            }
            default -> { return null; }
        }
    }

    /** Tabela da resposta, com os tres botoes: mostrar na tela, abrir as ordens (em aberto) e exportar. */
    private Map<String, Object> tabela(List<String> colunas, List<List<String>> linhas, String[] recorteUnico, Consulta k, String tela) {
        Map<String, Object> t = new LinkedHashMap<>();
        t.put("colunas", colunas);
        t.put("linhas", linhas);
        t.put("mostrar", link("Mostrar na tela", tela, k).get("para"));
        var abrir = recorteUnico == null ? link("Abrir as ordens", "/ordens", k, "aberto", "1")
                : link("Abrir as ordens", "/ordens", k, "quadro", recorteUnico[0], "linha", recorteUnico[1], "aberto", "1");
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
