package br.com.eng.recupera.lote;

import br.com.eng.recupera.base.RecusaCarga;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.web.bind.annotation.*;

import java.util.*;

/**
 * T14 | Caixa de saida das integracoes simuladas (docs/12, secao 6). Uma linha por envio; "Abrir" mostra o que foi
 * enviado e a resposta. Nenhum sistema da Vivo e acionado: os destinos sao classes dentro da aplicacao.
 */
@RestController
@RequestMapping("/api/integracoes")
public class IntegracaoController {
    private static final int ORDENS_NA_TELA = 200;
    private final NamedParameterJdbcTemplate jdbc;
    private final ObjectMapper json;
    private final List<Map<String, Object>> sistemas;

    public IntegracaoController(NamedParameterJdbcTemplate jdbc, ObjectMapper json, List<SistemaSimulado> sistemas) {
        this.jdbc = jdbc;
        this.json = json;
        this.sistemas = sistemas.stream().sorted(Comparator.comparing(SistemaSimulado::rotulo))
                .map(s -> Map.<String, Object>of("codigo", s.codigo(), "rotulo", s.rotulo())).toList();
    }

    @GetMapping
    public Map<String, Object> listar(@RequestParam(required = false) List<String> sistema,
                                      @RequestParam(required = false) List<Integer> ponto) {
        var w = new ArrayList<String>();
        var p = new MapSqlParameterSource();
        if (sistema != null && !sistema.isEmpty()) { w.add("i.sistema in (:sistema)"); p.addValue("sistema", sistema); }
        if (ponto != null && !ponto.isEmpty()) { w.add("l.ponto_numero in (:ponto)"); p.addValue("ponto", ponto); }
        var linhas = jdbc.queryForList("""
            select i.id, i.criado_em, i.sistema, i.situacao, i.protocolo, l.id lote, l.ponto_numero ponto, pt.nome ponto_nome,
                   pt.destino_rotulo sistema_rotulo, l.usuario, l.piloto, l.qtd_ordens ordens,
                   (i.resposta->>'aceitas')::int aceitas, (i.resposta->>'recusadas')::int recusadas,
                   jsonb_array_length(i.enviado->'ordens') enviadas
            from integracao_simulada i join acao_lote l on l.id = i.acao_lote_id left join ponto pt on pt.numero = l.ponto_numero
            """ + (w.isEmpty() ? "" : " where " + String.join(" and ", w)) + " order by i.criado_em desc, i.id desc limit 500", p);
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("linhas", linhas);
        m.put("sistemas", sistemas);
        m.put("pontos", jdbc.queryForList("select numero, nome from ponto order by numero", Map.of()));
        m.put("rotulo", LoteService.ROTULO_SIMULADO);
        m.put("fonte", "integracao_simulada, acao_lote");
        return m;
    }

    @GetMapping("/{id}")
    public Map<String, Object> abrir(@PathVariable long id) throws Exception {
        var r = jdbc.queryForList("""
            select i.id, i.criado_em, i.sistema, i.situacao, i.protocolo, i.enviado::text enviado, i.resposta::text resposta,
                   l.id lote, l.ponto_numero ponto, pt.nome ponto_nome, pt.destino_rotulo sistema_rotulo, l.usuario, l.filtros,
                   l.piloto, l.semente::text semente, l.qtd_ordens ordens, l.data_corte, l.texto
            from integracao_simulada i join acao_lote l on l.id = i.acao_lote_id left join ponto pt on pt.numero = l.ponto_numero
            where i.id = :id""", new MapSqlParameterSource("id", id));
        if (r.isEmpty()) throw new RecusaCarga(HttpStatus.NOT_FOUND, "A integração " + id + " não existe.");
        Map<String, Object> m = new LinkedHashMap<>(r.get(0));
        // as listas completas de ordens e recusas ficam no CSV do lote; a tela recebe a contagem e as primeiras linhas
        var enviado = (ObjectNode) json.readTree((String) m.get("enviado"));
        enviado.remove("ordens");
        var resposta = (ObjectNode) json.readTree((String) m.get("resposta"));
        resposta.remove("recusas");
        m.put("enviado", enviado);
        m.put("resposta", resposta);
        long lote = ((Number) m.get("lote")).longValue();
        var grupos = jdbc.queryForList("""
            select coalesce(grupo, 'SEM_PILOTO') grupo, count(*) n, count(*) filter (where aceita) aceitas,
                   count(*) filter (where not aceita) recusadas
            from acao_lote_ordem where acao_lote_id = :lote group by 1 order by 1""", new MapSqlParameterSource("lote", lote));
        m.put("grupos", grupos);
        m.put("ordensLista", jdbc.queryForList("""
            select o.ordem_id_bi ordem, lo.grupo, lo.aceita, lo.motivo_recusa motivo
            from acao_lote_ordem lo join ordem o on o.id = lo.ordem_id
            where lo.acao_lote_id = :lote order by lo.aceita nulls last, lo.grupo nulls first, o.ordem_id_bi limit :lim""",
                new MapSqlParameterSource("lote", lote).addValue("lim", ORDENS_NA_TELA)));
        m.put("csv", "/api/lotes/" + lote + "/csv");
        m.put("rotulo", LoteService.ROTULO_SIMULADO);
        m.put("fonte", "integracao_simulada, acao_lote, acao_lote_ordem");
        return m;
    }
}
