package br.com.eng.recupera.parametro;

import br.com.eng.recupera.agregacao.AgregacaoService;
import br.com.eng.recupera.agregacao.RecalculoService;
import br.com.eng.recupera.base.BaseService;
import br.com.eng.recupera.base.CargaBaseService;
import br.com.eng.recupera.base.CargaTarefas;
import br.com.eng.recupera.base.RecusaCarga;
import br.com.eng.recupera.filtro.FiltroParams;
import br.com.eng.recupera.ponto.AnalisePonto;
import br.com.eng.recupera.ponto.PontoRepository;
import br.com.eng.recupera.ponto.PontoService;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;
import org.springframework.util.LinkedMultiValueMap;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.regex.Pattern;

/**
 * Regras e parametros (docs/15, secao 3.5): o lugar unico das decisoes, por tema, em frase. Toda mudanca mostra o efeito
 * antes de salvar (quantas ordens entram e saem de cada lista que a regra alimenta), exige motivo, fica no historico (que
 * nunca se apaga) e recalcula a base e a fotografia da carga em uso.
 *
 * O efeito e calculado de verdade: numa transacao que aplica o valor novo, recalcula, mede as listas e e desfeita no fim.
 */
@Service
public class RegraService {
    private static final Pattern FAIXAS = Pattern.compile("\\d{1,3}(,\\d{1,3}){0,5}");
    static final List<String> SITUACOES = List.of("PRELIMINAR", "INFORMADO_VIVO", "AGUARDA_VIVO");
    static final List<String> TEMAS = List.of("AUDITORIA", "CLUSTERIZACAO", "FUNERAL", "GERAL");
    static final Map<String, String> NOME_TEMA = Map.of("AUDITORIA", "Auditoria das comunicações", "CLUSTERIZACAO", "Clusterização",
            "FUNERAL", "Funeral das ordens", "GERAL", "Geral");
    static final List<String> VIS1 = List.of("COLETA", "AUSENCIA", "ENDERECO", "RECUSA", "OUTRO", "SEM_VISITA");
    static final Map<String, String> FASES = new LinkedHashMap<>();
    static {
        FASES.put("0-6", "Recuperação interna");
        FASES.put("7-12", "Backlog com parceiros especializados");
        FASES.put("13-24", "Bloqueio e controle");
        FASES.put("25+", "Baixa definitiva");
    }
    static final Map<String, String> GRUPOS_BAIXA = Map.of("COMPLETO", "Histórico completo", "INCOMPLETO", "Histórico incompleto",
            "DIVERGENCIA", "Com divergência");

    private final JdbcTemplate jdbc;
    private final PontoService pontos;
    private final PontoRepository repo;
    private final RecalculoService recalculo;
    private final AgregacaoService agregacao;
    private final BaseService base;
    private final CargaBaseService cargasBase;
    private final CargaTarefas tarefas;
    private final TransactionTemplate tx;

    public RegraService(JdbcTemplate jdbc, PontoService pontos, PontoRepository repo, RecalculoService recalculo, AgregacaoService agregacao,
                        BaseService base, CargaBaseService cargasBase, CargaTarefas tarefas, PlatformTransactionManager tm) {
        this.jdbc = jdbc; this.pontos = pontos; this.repo = repo; this.recalculo = recalculo; this.agregacao = agregacao; this.base = base;
        this.cargasBase = cargasBase; this.tarefas = tarefas; this.tx = new TransactionTemplate(tm);
    }

    // ---------- leitura ----------

    public Map<String, Object> listar() {
        var regras = jdbc.queryForList("""
            select chave, valor, valor_texto, unidade, usado_em, origem, origem_nota, tema, frase, posicao, editavel, alterado_por, alterado_em
            from parametro where escopo = 'GLOBAL' and tema is not null order by posicao""");
        var temas = new ArrayList<Map<String, Object>>();
        for (String t : TEMAS) {
            var lista = new ArrayList<Map<String, Object>>();
            for (var r : regras) if (t.equals(r.get("tema"))) lista.add(regra(r));
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("tema", t);
            m.put("nome", NOME_TEMA.get(t));
            m.put("regras", lista);
            temas.add(m);
        }
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("temas", temas);
        m.put("contagens", contagens());
        m.put("comportamentos", jdbc.queryForList("""
            select c.codigo, c.posicao, c.nome, c.vis1, c.aura1, c.canais::text canais, c.com_insucesso, c.regra, c.alterado_por, c.alterado_em,
                   (select count(*) from ordem o where o.comportamento = c.codigo) ordens
            from comportamento c order by c.posicao"""));
        m.put("parceiros", jdbc.queryForList("""
            select p.nome_normalizado nome, p.tipo, p.tipo_origem origem, p.transportadora_toolbox transportadora, p.alterado_por, p.alterado_em,
                   (select count(*) from ordem o where o.parceiro_final_id = p.id) ordens
            from parceiro p
            where exists (select 1 from ordem o where o.parceiro_final_id = p.id or o.parceiro_inicial_id = p.id)
               or exists (select 1 from tentativa t where t.parceiro_id = p.id)
            order by p.nome_normalizado"""));
        m.put("historico", historico(50));
        m.put("dadosAte", base.dataCorte());
        return m;
    }

    /** Para a tela inicial da Administracao: regras, preliminares e quantas aguardam a Vivo. */
    public Map<String, Object> contagens() {
        return jdbc.queryForMap("""
            select count(*) regras, count(*) filter (where origem = 'PRELIMINAR') preliminares,
                   count(*) filter (where origem = 'AGUARDA_VIVO') aguardam
            from parametro where escopo = 'GLOBAL' and tema is not null""");
    }

    static Map<String, Object> regra(Map<String, Object> r) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("chave", r.get("chave"));
        m.put("frase", r.get("frase"));
        m.put("valor", r.get("valor") instanceof BigDecimal b ? b.stripTrailingZeros().toPlainString() : null);
        m.put("valorTexto", r.get("valor_texto"));
        m.put("valorTela", valorTela(r));
        m.put("unidade", r.get("unidade"));
        m.put("usadoEm", r.get("usado_em"));
        m.put("situacao", r.get("origem"));
        m.put("nota", r.get("origem_nota"));
        m.put("editavel", r.get("editavel"));
        m.put("alteradoPor", r.get("alterado_por"));
        m.put("alteradoEm", r.get("alterado_em"));
        return m;
    }

    /** O valor como aparece dentro da frase: faixas "3,9" viram "0 a 3; 4 a 9; 10 ou mais". */
    static String valorTela(Map<String, Object> r) {
        if (r.get("valor") instanceof BigDecimal b) return b.stripTrailingZeros().toPlainString();
        String t = (String) r.get("valor_texto");
        if (t == null) return "";
        if ("P3_FAIXAS_DIAS".equals(r.get("chave")) && FAIXAS.matcher(t).matches()) return faixas(t);
        return t;
    }

    static String faixas(String t) {
        var partes = new ArrayList<String>();
        int de = 0;
        for (String p : t.split(",")) {
            int ate = Integer.parseInt(p);
            partes.add(de + " a " + ate);
            de = ate + 1;
        }
        partes.add(de + " ou mais");
        return String.join("; ", partes);
    }

    public List<Map<String, Object>> historico(int limite) {
        return jdbc.queryForList("""
            select id, tipo, chave, regra, valor_antes, valor_depois, motivo, alterado_por, alterado_em
            from parametro_historico order by alterado_em desc, id desc""" + (limite > 0 ? " limit " + limite : ""));
    }

    // ---------- mudanca ----------

    /**
     * Uma mudanca. PARAMETRO: chave, valor ou valorTexto, situacao. COMPORTAMENTO: chave (codigo), nome, vis1, aura1, canais.
     * motivo: obrigatorio para salvar (o efeito pode ser calculado sem ele).
     */
    public record Mudanca(String tipo, String chave, BigDecimal valor, String valorTexto, String situacao, String nome, String vis1,
                          String aura1, List<String> canais, String motivo) {}

    /** O que a mudanca faz, ja validado: o SQL a aplicar e as linhas do historico. */
    private record Aplicacao(String sql, Object[] args, String regra, String antes, String depois, String tipo, String chave,
                             boolean recalcula) {}

    private Aplicacao preparar(Mudanca m, String usuario) {
        if (m == null || m.chave() == null) throw new IllegalArgumentException("Informe a regra.");
        String tipo = m.tipo() == null ? "PARAMETRO" : m.tipo();
        return switch (tipo) {
            case "PARAMETRO" -> parametro(m, usuario);
            case "COMPORTAMENTO" -> comportamento(m, usuario);
            default -> throw new IllegalArgumentException("Tipo de regra desconhecido.");
        };
    }

    private Aplicacao parametro(Mudanca m, String usuario) {
        var l = jdbc.queryForList("select * from parametro where chave = ? and escopo = 'GLOBAL'", m.chave());
        if (l.isEmpty()) throw new RecusaCarga(HttpStatus.NOT_FOUND, "A regra " + m.chave() + " não existe.");
        var r = l.get(0);
        String situacao = m.situacao() == null ? (String) r.get("origem") : m.situacao();
        if (!SITUACOES.contains(situacao)) throw new IllegalArgumentException("Situação inválida.");
        boolean numerico = r.get("valor") != null;
        BigDecimal valor = (BigDecimal) r.get("valor");
        String texto = (String) r.get("valor_texto");
        boolean editavel = Boolean.TRUE.equals(r.get("editavel"));
        if (editavel && numerico && m.valor() != null) {
            if (m.valor().signum() < 0 || m.valor().compareTo(BigDecimal.valueOf(1000)) > 0)
                throw new IllegalArgumentException("O valor precisa estar entre 0 e 1000.");
            if ("PILOTO_DIVISAO".equals(m.chave()) && (m.valor().compareTo(BigDecimal.ONE) < 0 || m.valor().compareTo(BigDecimal.valueOf(99)) > 0))
                throw new IllegalArgumentException("A parte que recebe a ação precisa estar entre 1% e 99%.");
            valor = m.valor().stripTrailingZeros();
        } else if (editavel && !numerico && m.valorTexto() != null) {
            String t = m.valorTexto().replace(" ", "");
            if (!FAIXAS.matcher(t).matches()) throw new IllegalArgumentException("Informe os limites separados por vírgula, como 3,9.");
            int anterior = -1;
            for (String p : t.split(",")) {
                int v = Integer.parseInt(p);
                if (v <= anterior) throw new IllegalArgumentException("Os limites precisam ser crescentes, como 3,9.");
                anterior = v;
            }
            texto = t;
        } else if (!editavel && (m.valor() != null || m.valorTexto() != null)) {
            throw new IllegalArgumentException("Esta regra é fixa nesta versão. Só a situação pode mudar.");
        }
        Map<String, Object> depois = new LinkedHashMap<>(r);
        depois.put("valor", valor);
        depois.put("valor_texto", texto);
        String vAntes = valorTela(r) + " (" + rotulo((String) r.get("origem")) + ")";
        String vDepois = valorTela(depois) + " (" + rotulo(situacao) + ")";
        if (vAntes.equals(vDepois)) throw new IllegalArgumentException("Nada mudou: o valor e a situação são os mesmos.");
        boolean muda = !String.valueOf(r.get("valor")).equals(String.valueOf(valor)) || !String.valueOf(r.get("valor_texto")).equals(String.valueOf(texto));
        String frase = String.valueOf(r.get("frase")).replace("{valor}", valorTela(r));
        return new Aplicacao("""
            update parametro set valor = ?, valor_texto = ?, origem = ?, alterado_por = ?, alterado_em = now()
            where chave = ? and escopo = 'GLOBAL'""", new Object[]{valor, texto, situacao, usuario, m.chave()},
                frase, vAntes, vDepois, "PARAMETRO", m.chave(), muda);
    }

    private Aplicacao comportamento(Mudanca m, String usuario) {
        var l = jdbc.queryForList("select codigo, nome, vis1, aura1, canais::text canais, regra from comportamento where codigo = ?", m.chave());
        if (l.isEmpty()) throw new RecusaCarga(HttpStatus.NOT_FOUND, "O comportamento " + m.chave() + " não existe.");
        var r = l.get(0);
        String nome = m.nome() == null || m.nome().isBlank() ? (String) r.get("nome") : m.nome().strip();
        if (nome.length() > 80) throw new IllegalArgumentException("O nome passa de 80 caracteres.");
        String vis1 = m.vis1() == null ? (String) r.get("vis1") : m.vis1().isBlank() ? null : m.vis1();
        if (vis1 != null && !VIS1.contains(vis1)) throw new IllegalArgumentException("Resultado da primeira visita inválido.");
        String aura1 = m.aura1() == null ? (String) r.get("aura1") : m.aura1().isBlank() ? null : m.aura1();
        if (aura1 != null && !List.of("AGENDADO", "NAO_AGENDADO").contains(aura1)) throw new IllegalArgumentException("Primeira resposta à Aura inválida.");
        String canais = m.canais() == null ? (String) r.get("canais")
                : m.canais().isEmpty() ? null : "{" + String.join(",", m.canais().stream().map(String::strip).toList()) + "}";
        if (canais != null && !canais.matches("\\{[A-Z ,]{1,80}}")) throw new IllegalArgumentException("Canais inválidos.");
        String antes = descricao((String) r.get("nome"), (String) r.get("vis1"), (String) r.get("aura1"), (String) r.get("canais"));
        String depois = descricao(nome, vis1, aura1, canais);
        if (antes.equals(depois)) throw new IllegalArgumentException("Nada mudou.");
        boolean muda = !String.valueOf(r.get("vis1")).equals(String.valueOf(vis1)) || !String.valueOf(r.get("aura1")).equals(String.valueOf(aura1))
                || !String.valueOf(r.get("canais")).equals(String.valueOf(canais));
        return new Aplicacao("update comportamento set nome = ?, vis1 = ?, aura1 = ?, canais = cast(? as text[]), alterado_por = ?, alterado_em = now() where codigo = ?",
                new Object[]{nome, vis1, aura1, canais, usuario, m.chave()}, "Comportamento: " + r.get("nome"), antes, depois,
                "COMPORTAMENTO", m.chave(), muda);
    }

    static String descricao(String nome, String vis1, String aura1, String canais) {
        return nome + " [primeira visita: " + (vis1 == null ? "qualquer" : vis1) + "; primeira resposta à Aura: "
                + (aura1 == null ? "qualquer" : aura1) + "; canal: " + (canais == null ? "qualquer" : canais) + "]";
    }

    static String rotulo(String situacao) {
        return switch (situacao == null ? "" : situacao) {
            case "INFORMADO_VIVO" -> "informado pela Vivo";
            case "AGUARDA_VIVO" -> "aguarda a Vivo";
            default -> "preliminar";
        };
    }

    // ---------- efeito antes de salvar ----------

    /**
     * Calcula o efeito da mudanca sem gravar: mede as listas, aplica numa transacao, recalcula, mede de novo e desfaz.
     * Devolve so o que muda: situacoes, grupos da baixa definitiva, fases e comportamentos.
     */
    public Map<String, Object> efeito(Mudanca m) {
        if (tarefas.emAndamento()) throw new RecusaCarga(HttpStatus.CONFLICT, "Há uma carga ou recálculo em andamento. Aguarde terminar.");
        var ap = preparar(m, "efeito");
        LocalDate corte = base.dataCorte();
        Map<String, Object> r = new LinkedHashMap<>();
        r.put("regra", ap.regra());
        r.put("antes", ap.antes());
        r.put("depois", ap.depois());
        if (corte == null || !ap.recalcula()) {
            r.put("medidas", List.of());
            r.put("semBase", corte == null);
            r.put("semEfeito", !ap.recalcula());
            return r;
        }
        var antes = medir(corte);
        var depois = tx.execute(s -> {
            jdbc.update(ap.sql(), ap.args());
            recalculo.recalcular(corte);
            if (RecalculoController.PARAMETROS_AGREGADOS.contains(ap.chave())) agregacao.refresh();
            var d = medir(corte);
            s.setRollbackOnly();
            return d;
        });
        var medidas = new ArrayList<Map<String, Object>>();
        for (var e : antes.entrySet()) {
            Set<String> a = e.getValue().ordens(), d = depois.get(e.getKey()).ordens();
            long entram = d.stream().filter(o -> !a.contains(o)).count(), saem = a.stream().filter(o -> !d.contains(o)).count();
            if (entram == 0 && saem == 0) continue;
            Map<String, Object> x = new LinkedHashMap<>();
            x.put("grupo", e.getValue().grupo());
            x.put("nome", e.getValue().nome());
            x.put("antes", a.size());
            x.put("depois", d.size());
            x.put("entram", entram);
            x.put("saem", saem);
            medidas.add(x);
        }
        r.put("medidas", medidas);
        r.put("semBase", false);
        r.put("semEfeito", medidas.isEmpty());
        r.put("dadosAte", corte);
        return r;
    }

    record Medida(String grupo, String nome, Set<String> ordens) {}

    /** As listas que as regras alimentam, sem filtro, na base em uso. */
    Map<String, Medida> medir(LocalDate corte) {
        Map<String, Medida> m = new LinkedHashMap<>();
        var ctx = new AnalisePonto.Contexto(FiltroParams.de(new LinkedMultiValueMap<>()), new LinkedMultiValueMap<>(), corte);
        // situacao que depende da classificacao dos parceiros aguarda a Vivo enquanto nao houver especializado informado
        // (docs/15, secao 11): nao tem lista, entao nao entra no efeito
        boolean classificados = Boolean.TRUE.equals(jdbc.queryForObject(
                "select exists (select 1 from parceiro where tipo = 'ESPECIALIZADO' and tipo_origem <> 'PRELIMINAR')", Boolean.class));
        for (int n : pontos.ativos()) {
            var p = pontos.analise(n);
            if (p == null) continue;
            var meta = repo.ponto(n);
            if (!classificados && meta.get("dependeDe") instanceof List<?> d && d.contains("PARCEIRO_TIPO")) continue;
            m.put("S" + n, new Medida("Situação", (String) meta.get("nome"), new HashSet<>(pontos.ordensDaLista(p, ctx))));
        }
        for (var g : List.of("COMPLETO", "INCOMPLETO", "DIVERGENCIA"))
            m.put("B" + g, new Medida("Baixa definitiva", GRUPOS_BAIXA.get(g),
                    new HashSet<>(jdbc.queryForList("select ordem_id_bi from ordem where p15_grupo = ?", String.class, g))));
        for (var f : FASES.entrySet())
            m.put("F" + f.getKey(), new Medida("Fase (em aberto)", f.getValue(), new HashSet<>(jdbc.queryForList(
                    "select ordem_id_bi from ordem where not coletado and faixa_idade = ?", String.class, f.getKey()))));
        for (var c : jdbc.queryForList("select codigo, nome from comportamento order by posicao"))
            m.put("C" + c.get("codigo"), new Medida("Comportamento", (String) c.get("nome"), new HashSet<>(jdbc.queryForList(
                    "select ordem_id_bi from ordem where comportamento = ?", String.class, c.get("codigo")))));
        return m;
    }

    // ---------- salvar ----------

    /** Grava a mudanca com o motivo, registra no historico e recalcula a base (tarefa, com andamento na tela). */
    public Map<String, Object> salvar(Mudanca m, String usuario) {
        String motivo = m == null || m.motivo() == null ? "" : m.motivo().strip();
        if (motivo.length() < 3) throw new IllegalArgumentException("Informe o motivo da mudança.");
        if (motivo.length() > 300) throw new IllegalArgumentException("O motivo passa de 300 caracteres.");
        if (tarefas.emAndamento()) throw new RecusaCarga(HttpStatus.CONFLICT, "Há uma carga ou recálculo em andamento. Aguarde terminar.");
        var ap = preparar(m, usuario);
        tx.executeWithoutResult(s -> {
            jdbc.update(ap.sql(), ap.args());
            registrar(ap.tipo(), ap.chave(), ap.regra(), ap.antes(), ap.depois(), motivo, usuario);
        });
        Map<String, Object> r = new LinkedHashMap<>();
        r.put("regra", ap.regra());
        r.put("tarefa", ap.recalcula() ? recalcular(usuario, motivo) : null);
        return r;
    }

    /** Grava a mudanca com o motivo, sem recalcular (o recalculo fica com quem chamou). Para testes e uso interno. */
    public void gravar(Mudanca m, String usuario) {
        String motivo = m == null || m.motivo() == null ? "" : m.motivo().strip();
        if (motivo.length() < 3) throw new IllegalArgumentException("Informe o motivo da mudança.");
        var ap = preparar(m, usuario);
        tx.executeWithoutResult(s -> {
            jdbc.update(ap.sql(), ap.args());
            registrar(ap.tipo(), ap.chave(), ap.regra(), ap.antes(), ap.depois(), motivo, usuario);
        });
    }

    public void registrar(String tipo, String chave, String regra, String antes, String depois, String motivo, String usuario) {
        jdbc.update("""
            insert into parametro_historico (tipo, chave, escopo, regra, valor_antes, valor_depois, motivo, alterado_por)
            values (?, ?, 'GLOBAL', ?, ?, ?, ?, ?)""", tipo, chave, regra, antes, depois, motivo, usuario);
    }

    /** Recalcula a base em uso e refaz a fotografia dela; as cargas anteriores nao mudam. Null sem base. */
    public Map<String, Object> recalcular(String usuario, String motivo) {
        Long id = cargasBase.atualId();
        if (id == null) return null;
        var t = tarefas.iniciar("Recálculo da base", usuario, tarefa -> {
            Long rid = jdbc.queryForObject("insert into recalculo (usuario, motivo) values (?, ?) returning id", Long.class, usuario,
                    motivo == null ? null : motivo.substring(0, Math.min(200, motivo.length())));
            tarefa.fase("RECALCULANDO");
            tx.executeWithoutResult(s -> {
                recalculo.recalcular(cargasBase.dadosAte(id));
                tarefa.fase("AGREGANDO");
                agregacao.refresh();
                tarefa.fase("FOTOGRAFANDO");
                cargasBase.fotografar(id);
            });
            jdbc.update("update recalculo set concluido_em = now() where id = ?", rid);
        });
        return t.json();
    }
}
