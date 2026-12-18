package br.com.eng.recupera.base;

import br.com.eng.recupera.filtro.FiltroParams;
import br.com.eng.recupera.importacao.Layout;
import br.com.eng.recupera.ponto.AnalisePonto;
import br.com.eng.recupera.ponto.PontoService;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.util.LinkedMultiValueMap;

import java.sql.Date;
import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Cargas da base (docs/15, secao 7). Uma carga e o conjunto dos quatro arquivos, com a data de referencia ("Dados ate").
 * A base por ordem abre a carga e substitui a base anterior nas tabelas de trabalho; eventos, Aura e cerca entram na carga
 * aberta. De cada carga fica a fotografia por ordem (carga_ordem): coleta, fase, comportamento e situacoes. E com ela que
 * se montam a evolucao e a medicao das acoes, que sobrevivem as cargas.
 */
@Service
public class CargaBaseService {
    private static final Logger log = LoggerFactory.getLogger(CargaBaseService.class);
    private static final DateTimeFormatter BR = DateTimeFormatter.ofPattern("dd/MM/yyyy");

    /** Tabelas de trabalho, das dependentes para a ordem. Acoes, cargas, parametros, de-para e usuarios ficam. */
    static final List<String> TABELAS_DA_BASE = List.of(
            "ordem_estado", "contato_aura", "ocorrencia_toolbox", "evento_despacho", "evento", "tentativa", "ordem_opl",
            "ordem_contato", "comunicacao", "ordem", "ordem_mapeamento", "cobertura_campo",
            "raw_bi", "raw_evento", "raw_coleta", "raw_ordem_opl", "raw_aura", "raw_cerca", "perfil_tentativa", "perfil");

    private final JdbcTemplate jdbc;
    private final PontoService pontos;

    public CargaBaseService(JdbcTemplate jdbc, PontoService pontos) { this.jdbc = jdbc; this.pontos = pontos; }

    /** Os quatro arquivos de uma carga completa (docs/17, item 2.1), na ordem do envio. */
    public static final List<Layout> QUATRO = List.of(Layout.ORDEM, Layout.EVENTOS, Layout.AURA, Layout.CERCA);

    /** Condicao SQL de carga completa sobre o alias b de carga_base. */
    public static final String COMPLETA = "b.arquivos @> '{ORDEM,EVENTOS,AURA,CERCA}'::text[]";

    /** Os arquivos que faltam, pelo nome da tela ("Eventos", "Cerca eletrônica"). Vazia: carga completa. */
    public static List<String> faltam(List<?> arquivos) {
        var l = new ArrayList<String>();
        for (Layout x : QUATRO) if (arquivos == null || !arquivos.contains(x.name())) l.add(x.rotulo());
        return l;
    }

    private static String emLista(List<String> l) {
        if (l.size() <= 1) return String.join("", l);
        return String.join(", ", l.subList(0, l.size() - 1)) + " e " + l.get(l.size() - 1);
    }

    /**
     * Docs/17, item 2.2: a proxima carga so abre com a anterior completa, ou com a confirmacao de quem envia. A carga
     * incompleta fica guardada, fora da medicao das acoes e do resumo da carga.
     */
    public void exigirAnteriorCompleta() {
        var a = atual();
        if (a == null) return;
        var falta = faltam(a.get("arquivos") instanceof java.sql.Array arr ? toList(arr) : List.of());
        if (falta.isEmpty()) return;
        throw new RecusaCarga(HttpStatus.CONFLICT, "A carga com dados até " + BR.format(((Date) a.get("dados_ate")).toLocalDate())
                + " está incompleta: " + (falta.size() == 1 ? "falta " : "faltam ") + emLista(falta) + ". Envie o que falta antes de abrir"
                + " a próxima carga, ou confirme abrir mesmo assim: a carga incompleta fica fora da medição das ações e do resumo da carga.");
    }

    /** Docs/17, item 2.3: guarda o aviso quando a data informada nao bate com a maior data do arquivo. */
    public void avisoData(long id, LocalDate informada, LocalDate doArquivo) {
        String aviso = informada == null || doArquivo == null || informada.isEqual(doArquivo) ? null
                : "A data informada (" + BR.format(informada) + ") não bate com a data mais recente encontrada no arquivo ("
                + BR.format(doArquivo) + "). Confira se os dados vão mesmo até a data informada.";
        jdbc.update("update carga_base set aviso_data = ? where id = ?", aviso, id);
        if (aviso != null) log.warn("carga {}: data informada {} e maior data do arquivo {}", id, informada, doArquivo);
    }

    /** A carga em uso (a de maior data de referencia), ou null sem carga. */
    public Map<String, Object> atual() {
        var l = jdbc.queryForList("select * from carga_base order by dados_ate desc, id desc limit 1");
        return l.isEmpty() ? null : l.get(0);
    }

    public Long atualId() {
        var a = atual();
        return a == null ? null : ((Number) a.get("id")).longValue();
    }

    /** FICTICIA, REAL ou null: o tipo das cargas guardadas (nunca se misturam). */
    public String tipo() {
        var l = jdbc.queryForList("select distinct tipo from carga_base", String.class);
        return l.isEmpty() ? null : l.contains(BaseService.REAL) ? BaseService.REAL : BaseService.FICTICIA;
    }

    /** Recusa antes de comecar: fictícia e real nao se misturam; eventos, Aura e cerca precisam da base por ordem da carga. */
    public void validar(Layout layout, boolean sintetica) {
        String tipo = tipo();
        if (tipo != null && BaseService.FICTICIA.equals(tipo) != sintetica)
            throw new RecusaCarga(HttpStatus.CONFLICT, BaseService.FICTICIA.equals(tipo)
                    ? "Já existem cargas da base fictícia. Para enviar a base real, apague antes as cargas fictícias (Administração, Apagar a base)."
                    : "Já existem cargas da base real. Para carregar a fictícia, apague antes as cargas reais (Administração, Apagar a base).");
        if (layout != Layout.ORDEM && atual() == null)
            throw new RecusaCarga(HttpStatus.CONFLICT, "Carregue a base por ordem antes de " + layout.rotulo().toLowerCase() + ".");
    }

    /**
     * Abre a carga da base por ordem: registra a carga e esvazia as tabelas de trabalho (a base anterior fica na fotografia).
     * A data de referencia definitiva vem em {@link #confirmar}, depois de ler o arquivo.
     */
    public long abrir(boolean sintetica, String usuario) {
        for (String t : TABELAS_DA_BASE) jdbc.update("delete from " + t);
        Long id = jdbc.queryForObject("insert into carga_base (dados_ate, tipo, usuario, arquivos) values (current_date, ?, ?, '{ORDEM}') returning id",
                Long.class, sintetica ? BaseService.FICTICIA : BaseService.REAL, usuario);
        return id;
    }

    /**
     * Data de referencia da carga aberta. Anterior a ultima carga: recusa (a serie vai para frente). Igual: a carga nova
     * substitui a anterior da mesma data.
     */
    public void confirmar(long id, LocalDate dadosAte) {
        if (dadosAte == null) throw new RecusaCarga(HttpStatus.UNPROCESSABLE_ENTITY,
                "Não encontrei nenhuma data nos arquivos para servir de referência. Informe a data dos dados.");
        var anterior = jdbc.queryForList("select id, dados_ate from carga_base where id <> ? order by dados_ate desc, id desc limit 1", id);
        if (!anterior.isEmpty()) {
            LocalDate ultima = ((Date) anterior.get(0).get("dados_ate")).toLocalDate();
            if (dadosAte.isBefore(ultima))
                throw new RecusaCarga(HttpStatus.CONFLICT, "Os dados vão até " + BR.format(dadosAte) + ", antes da última carga ("
                        + BR.format(ultima) + "). As cargas entram em ordem de data.");
            if (dadosAte.isEqual(ultima)) {
                long velha = ((Number) anterior.get(0).get("id")).longValue();
                jdbc.update("delete from carga_base where id = ?", velha);
                log.info("carga {} substitui a carga {} de {}", id, velha, dadosAte);
            }
        }
        jdbc.update("update carga_base set dados_ate = ?, atualizada_em = now() where id = ?", dadosAte, id);
    }

    /** Eventos, Aura ou cerca entram na carga em uso. */
    public long anexar(Layout layout) {
        Long id = atualId();
        if (id == null) throw new RecusaCarga(HttpStatus.CONFLICT, "Carregue a base por ordem antes de " + layout.rotulo().toLowerCase() + ".");
        jdbc.update("update carga_base set arquivos = array(select distinct unnest(arquivos || ?::text)), atualizada_em = now() where id = ?",
                layout.name(), id);
        return id;
    }

    public LocalDate dadosAte(long id) {
        return jdbc.queryForObject("select dados_ate from carga_base where id = ?", LocalDate.class, id);
    }

    /**
     * Fotografia da carga: por ordem, coleta, fase, comportamento e as situacoes em que a ordem esta (sem filtro), e as
     * contagens da carga. Refeita depois de cada arquivo da carga e de cada mudanca de regra; cargas anteriores nao mudam.
     */
    public void fotografar(long id) {
        LocalDate corte = dadosAte(id);
        var ctx = new AnalisePonto.Contexto(FiltroParams.de(new LinkedMultiValueMap<>()), new LinkedMultiValueMap<>(), corte);
        Map<String, List<Integer>> gatilhos = new HashMap<>();
        for (int n : pontos.ativos()) {
            AnalisePonto p = pontos.analise(n);
            if (p == null) continue;
            for (String ordem : pontos.ordensDaLista(p, ctx)) gatilhos.computeIfAbsent(ordem, k -> new ArrayList<>()).add(n);
        }
        jdbc.update("delete from carga_ordem where carga_base_id = ?", id);
        jdbc.update("""
            insert into carga_ordem (carga_base_id, ordem, coletado, data_coleta, fase, comportamento, parceiro)
            select ?, ordem_id_bi, coletado, data_coleta, faixa_idade, comportamento, parceiro from ordem""", id);
        jdbc.batchUpdate("update carga_ordem set gatilhos = ?::int[] where carga_base_id = ? and ordem = ?",
                gatilhos.entrySet().stream().map(e -> new Object[]{
                        "{" + String.join(",", e.getValue().stream().map(String::valueOf).toList()) + "}", id, e.getKey()}).toList());
        jdbc.update("""
            update carga_base b set ordens = x.n, em_aberto = x.a, coletadas = x.c, atualizada_em = now()
            from (select count(*) n, count(*) filter (where not coletado) a, count(*) filter (where coletado) c
                  from carga_ordem where carga_base_id = ?) x where b.id = ?""", id, id);
        log.info("fotografia da carga {} ({}): {} ordens em situação", id, corte, gatilhos.size());
    }

    /** Tabela "Cargas da base" (Acoes registradas e Administracao): da mais recente para a mais antiga. */
    public List<Map<String, Object>> listar() {
        var r = new ArrayList<Map<String, Object>>();
        for (var c : jdbc.queryForList("""
            select b.id, b.dados_ate, b.tipo, b.usuario, b.criada_em, b.atualizada_em, b.ordens, b.em_aberto, b.coletadas, b.arquivos,
                   b.aviso_data, case when %s then (select count(*) from acao_lote a where a.ponto_numero is not null
                   and a.data_corte < b.dados_ate) else 0 end acoes_medidas
            from carga_base b order by b.dados_ate desc, b.id desc""".formatted(COMPLETA))) {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("id", c.get("id"));
            m.put("dadosAte", c.get("dados_ate"));
            m.put("tipo", c.get("tipo"));
            m.put("usuario", c.get("usuario"));
            m.put("enviadaEm", c.get("criada_em"));
            m.put("atualizadaEm", c.get("atualizada_em"));
            m.put("ordens", c.get("ordens"));
            m.put("emAberto", c.get("em_aberto"));
            m.put("coletadas", c.get("coletadas"));
            List<Object> arquivos = c.get("arquivos") instanceof java.sql.Array a ? toList(a) : List.of();
            m.put("arquivos", arquivos);
            var falta = faltam(arquivos);
            m.put("completa", falta.isEmpty());
            m.put("faltam", falta);
            m.put("avisoData", c.get("aviso_data"));
            m.put("acoesMedidas", c.get("acoes_medidas"));
            r.add(m);
        }
        return r;
    }

    private static List<Object> toList(java.sql.Array a) {
        try { return List.of((Object[]) a.getArray()); } catch (Exception e) { return List.of(); }
    }

}
