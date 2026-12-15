package br.com.eng.recupera.ponto;

import br.com.eng.recupera.base.BaseService;
import br.com.eng.recupera.filtro.FiltroParams;
import org.springframework.util.MultiValueMap;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.*;

import static br.com.eng.recupera.ponto.Ponto12.de;
import static br.com.eng.recupera.ponto.Ponto12.l;
import static br.com.eng.recupera.ponto.Quadro.pct;

/**
 * T11 | Frente 3, Regua e Curva (docs/12). Regua (ponto 12): tentativas das ordens abertas contra a referencia do perfil, e
 * coleta por numero da tentativa. Curva (ponto 14): coleta por tentativa no regular e coleta depois da transicao ao
 * especializado, pelas tentativas anteriores. As contas sao as mesmas da analise dos pontos, para os numeros baterem.
 */
@RestController
public class ReguaController {
    private final PontoService pontos;
    private final PontoRepository repo;
    private final BaseService base;
    private final Ponto12 p12;
    private final Ponto14 p14;

    public ReguaController(PontoService pontos, PontoRepository repo, BaseService base, Ponto12 p12, Ponto14 p14) {
        this.pontos = pontos;
        this.repo = repo;
        this.base = base;
        this.p12 = p12;
        this.p14 = p14;
    }

    private AnalisePonto.Contexto contexto(MultiValueMap<String, String> q) {
        return new AnalisePonto.Contexto(FiltroParams.de(q), q, base.dataCorte());
    }

    private List<Map<String, Object>> curva(List<Map<String, Object>> linhas, int ate, int minimo, boolean ultimaAberta) {
        var r = new ArrayList<Map<String, Object>>();
        for (int k = 1; k <= ate; k++) {
            var m = de(linhas, "k", k);
            long v = l(m, "visitas"), c = l(m, "coletas");
            Map<String, Object> x = new LinkedHashMap<>();
            x.put("k", k);
            x.put("rotulo", ultimaAberta && k == ate ? k + "ª ou depois" : k + "ª");
            x.put("visitas", v);
            x.put("coletas", c);
            x.put("taxa", pct(c, v));
            x.put("amostraPequena", v > 0 && v < minimo);
            r.add(x);
        }
        return r;
    }

    @GetMapping("/api/f3/regua")
    public Map<String, Object> regua(@RequestParam MultiValueMap<String, String> q) {
        var c = contexto(q);
        int minimo = repo.parametro("AMOSTRA_MINIMA", 30);
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("x", p12.x());
        m.put("janela", p12.janela());
        m.put("amostraMinima", minimo);
        if (c.corte() == null) { m.putAll(pontos.rodape(c)); return m; }

        // abertas da regua por perfil e tentativas feitas (0 a 4 ou mais)
        Map<String, long[]> abertas = new HashMap<>();
        Map<String, long[]> marcas = new HashMap<>();   // abaixo da referencia, no ultimo mes
        long semTentativa = 0;
        for (var a : p12.abertas(c)) {
            String pf = (String) a.get("pf");
            int v = ((Number) a.get("v")).intValue();
            abertas.computeIfAbsent(pf, k -> new long[5])[v] += l(a, "n");
            marcas.computeIfAbsent(pf, k -> new long[2])[0] += l(a, "abaixo");
            if (v == 0) semTentativa += l(a, "abaixo");
        }
        long totalAbertas = abertas.values().stream().flatMapToLong(Arrays::stream).sum();

        var perfis = new ArrayList<Map<String, Object>>();
        Map<String, Object> geral = null;
        for (var r : p12.referencia()) {
            if (geral == null) {
                geral = new LinkedHashMap<>();
                geral.put("ordens", l(r, "n_geral"));
                geral.put("mediana", r.get("mediana_geral"));
            }
            String pf = (String) r.get("pf");
            long n = l(r, "n");
            long[] ab = abertas.getOrDefault(pf, new long[5]);
            long nAb = Arrays.stream(ab).sum();
            if (n == 0 && nAb == 0) continue;
            Map<String, Object> x = new LinkedHashMap<>();
            x.put("codigo", pf);
            x.put("nome", r.get("nome"));
            x.put("referencia", n);
            x.put("mediana", r.get("mediana"));
            x.put("referenciaUsada", r.get("referencia"));
            x.put("doPerfil", r.get("do_perfil"));
            x.put("distribuicao", List.of(l(r, "d0"), l(r, "d1"), l(r, "d2"), l(r, "d3"), l(r, "d4")));
            x.put("abertas", Arrays.stream(ab).boxed().toList());
            x.put("totalAbertas", nAb);
            x.put("abaixo", marcas.getOrDefault(pf, new long[2])[0]);
            perfis.add(x);
        }
        perfis.sort(Comparator.comparingLong((Map<String, Object> x) -> (Long) x.get("abaixo")).reversed()
                .thenComparing(Comparator.comparingLong((Map<String, Object> x) -> (Long) x.get("totalAbertas")).reversed())
                .thenComparing(Comparator.comparingLong((Map<String, Object> x) -> (Long) x.get("referencia")).reversed()));
        m.put("perfis", perfis);
        m.put("geral", geral);

        long lista = 0, ultimo = 0;
        for (var d : p12.distancia(c)) {
            if (((Number) d.get("d")).intValue() < 0) { lista += l(d, "n"); ultimo += l(d, "ultimo"); }
        }
        m.put("abertasRegua", totalAbertas);
        m.put("lista", lista);
        m.put("ultimoMes", ultimo);
        m.put("semTentativa", semTentativa);
        m.put("curva", curva(p12.curva(c), 6, minimo, true));
        m.put("regra", p12.regra(c));
        m.put("campos", repo.campos(12));
        m.put("fonte", p12.fonte());
        m.put("parametros", repo.parametros(12));
        m.put("faltas", repo.ponto(12).get("faltas"));
        m.put("atencao", repo.ponto(12).get("atencao"));
        m.putAll(pontos.rodape(c));
        return m;
    }

    @GetMapping("/api/f3/curva")
    public Map<String, Object> curva(@RequestParam MultiValueMap<String, String> q) {
        var c = contexto(q);
        int minimo = repo.parametro("AMOSTRA_MINIMA", 30);
        int n = p14.n();
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("nVisitas", n);
        m.put("janela", p14.janela());
        m.put("amostraMinima", minimo);
        if (c.corte() == null) { m.putAll(pontos.rodape(c)); return m; }

        boolean dePara = p14.comDePara();
        m.put("dePara", dePara);
        m.put("origemTipo", p14.origemTipo());
        m.put("especializados", p14.especializados().stream().map(e -> e.get("nome")).toList());
        m.put("aguardando", p14.aguardando(c));
        m.put("lista", pontos.contar(p14, c));
        if (dePara) {
            m.put("regular", curva(p14.regular(c), 3, minimo, false));
            var tr = p14.transicao(c);
            long total = tr.stream().mapToLong(x -> l(x, "ordens")).sum();
            var linhas = new ArrayList<Map<String, Object>>();
            for (int k = 0; k <= 3; k++) {
                var t = de(tr, "antes", k);
                long o = l(t, "ordens"), col = l(t, "coletadas");
                Map<String, Object> x = new LinkedHashMap<>();
                x.put("antes", k);
                x.put("rotulo", k == 3 ? "3 ou mais" : String.valueOf(k));
                x.put("rotuloLongo", Ponto14.rotuloAntes(k));
                x.put("ordens", o);
                x.put("coletadas", col);
                x.put("taxa", pct(col, o));
                x.put("parte", pct(o, total));
                x.put("semEsgotar", k < n);
                x.put("amostraPequena", o > 0 && o < minimo);
                linhas.add(x);
            }
            m.put("transicao", linhas);
            m.put("totalTransicoes", total);
            var pp = new ArrayList<Map<String, Object>>();
            for (var p : p14.porParceiro(c)) {
                long o = l(p, "ordens");
                Map<String, Object> x = new LinkedHashMap<>();
                x.put("parceiro", p.get("parceiro"));
                x.put("ordens", o);
                x.put("semEsgotar", pct(l(p, "poucas"), o));
                x.put("taxa", pct(l(p, "coletadas"), o));
                x.put("amostraPequena", o < minimo);
                pp.add(x);
            }
            m.put("porParceiro", pp);
        }
        m.put("regra", p14.regra(c));
        m.put("campos", repo.campos(14));
        m.put("fonte", p14.fonte());
        m.put("parametros", repo.parametros(14));
        m.put("faltas", repo.ponto(14).get("faltas"));
        m.putAll(pontos.rodape(c));
        return m;
    }
}
