package br.com.eng.recupera.base;

import br.com.eng.recupera.exportacao.Csv;
import br.com.eng.recupera.importacao.CargaRepository;
import br.com.eng.recupera.importacao.Layout;
import br.com.eng.recupera.importacao.Planilha;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.io.ClassPathResource;
import org.springframework.core.io.support.PathMatchingResourcePatternResolver;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.Principal;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeSet;
import java.util.regex.Pattern;

/**
 * Tela Dados (docs/12, T2) e estado da base para todas as telas.
 * GET    /api/base                 tipo, data de corte, ultima carga de cada arquivo
 * POST   /api/base/carga/{tipo}    multipart "arquivo" + "sintetica" [+ "dadosAte"] (ordem, eventos, aura, cerca). Devolve a tarefa
 * GET    /api/base/ficticia        datas da base ficticia empacotadas (docs/15, secao 10) e quais ja estao carregadas
 * POST   /api/base/ficticia        {data} carrega uma data; {todas: true} carrega as que faltam, em ordem de data
 * GET    /api/base/tarefa[/{id}]   andamento da carga
 * GET    /api/base/apagar          o que sera apagado (contagens)
 * DELETE /api/base?confirmacao=APAGAR&escopo=CARGAS|TUDO
 * GET    /api/base/lotes.csv       lotes registrados, antes de apagar
 * GET    /api/cargas/{id}          relatorio de qualidade de uma carga
 */
@RestController
@RequestMapping("/api")
public class BaseController {
    /** Os quatro arquivos de scripts/base_ficticia, empacotados em classpath:base_ficticia (ver pom.xml). */
    static final Map<Layout, String> FICTICIA = Map.of(Layout.ORDEM, "base_por_ordem.csv", Layout.EVENTOS, "eventos.csv",
            Layout.AURA, "aura.csv", Layout.CERCA, "cerca.csv");

    private static final Pattern DATA_PASTA = Pattern.compile("base_ficticia/cargas/(\\d{4}-\\d{2}-\\d{2})/");

    private final BaseService base;
    private final CargaService carga;
    private final CargaTarefas tarefas;
    private final CargaRepository cargas;
    private final CargaBaseService cargasBase;
    /** Data de corte da base ficticia principal (scripts/base_ficticia, gerador com --ref). */
    private final LocalDate corteFicticia;

    public BaseController(BaseService base, CargaService carga, CargaTarefas tarefas, CargaRepository cargas, CargaBaseService cargasBase,
                          @Value("${recupera.ficticia.corte:2026-11-30}") LocalDate corteFicticia) {
        this.base = base; this.carga = carga; this.tarefas = tarefas; this.cargas = cargas; this.cargasBase = cargasBase;
        this.corteFicticia = corteFicticia;
    }

    @GetMapping("/base")
    public Map<String, Object> estado() {
        Map<String, Object> m = base.estado();
        var t = tarefas.ultima();
        m.put("tarefa", t == null ? null : t.json());
        m.put("ficticiaDisponivel", ficticiaDisponivel());
        m.put("historico", cargasBase.listar());
        return m;
    }

    @GetMapping("/cargas-base")
    public List<Map<String, Object>> cargasBase() { return cargasBase.listar(); }

    @PostMapping(value = "/base/carga/{tipo}", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    public ResponseEntity<Map<String, Object>> carregar(@PathVariable String tipo, @RequestParam("arquivo") MultipartFile arquivo,
                                                        @RequestParam("sintetica") boolean sintetica,
                                                        @RequestParam(value = "dadosAte", required = false) LocalDate dadosAte,
                                                        @RequestParam(value = "abrirComIncompleta", defaultValue = "false") boolean abrirComIncompleta,
                                                        Principal quem) throws IOException {
        Layout layout = Layout.de(tipo);
        if (tarefas.emAndamento()) throw new RecusaCarga(HttpStatus.CONFLICT, "Já existe uma carga em andamento. Aguarde terminar.");
        if (layout == Layout.ORDEM && !abrirComIncompleta) cargasBase.exigirAnteriorCompleta();
        String nome = nomeArquivo(arquivo.getOriginalFilename());
        boolean xlsx = Planilha.ehXlsx(nome);
        if (arquivo.isEmpty()) throw new IllegalArgumentException("Arquivo vazio.");

        Path tmp = Files.createTempFile("recupera-carga-", xlsx ? ".xlsx" : ".csv");
        try {
            arquivo.transferTo(tmp);
            try (Planilha p = Planilha.abrir(nome, tmp, Files.newInputStream(tmp))) {
                carga.validar(layout, sintetica, p.cabecalho());
            }
            long total = Files.size(tmp);
            var t = tarefas.iniciar("Carga de " + layout.rotulo(), quem.getName(), tarefa -> {
                try (InputStream in = new CargaTarefas.Contador(Files.newInputStream(tmp), total)) {
                    tarefa.arquivo(nome, layout.rotulo(), xlsx ? null : (CargaTarefas.Contador) in);
                    tarefa.cargaConcluida(carga.executar(layout, nome, xlsx ? tmp : null, in, sintetica,
                            layout == Layout.ORDEM ? dadosAte : null, quem.getName(), tarefa));
                } finally {
                    Files.deleteIfExists(tmp);
                }
            });
            return ResponseEntity.accepted().body(t.json());
        } catch (RuntimeException | IOException e) {
            Files.deleteIfExists(tmp);
            throw e;
        }
    }

    /** Datas da base ficticia empacotadas: as posicoes do gerador (cargas/AAAA-MM-DD) e a base principal. */
    List<LocalDate> datasFicticia() {
        var datas = new TreeSet<LocalDate>();
        if (ficticiaDisponivel()) datas.add(corteFicticia);
        try {
            for (var r : new PathMatchingResourcePatternResolver().getResources("classpath*:base_ficticia/cargas/*/base_por_ordem.csv")) {
                var m = DATA_PASTA.matcher(r.getURL().toString());
                if (m.find()) datas.add(LocalDate.parse(m.group(1)));
            }
        } catch (IOException e) {
            // sem posicoes empacotadas: so a base principal
        }
        return new ArrayList<>(datas);
    }

    @GetMapping("/base/ficticia")
    public Map<String, Object> ficticia() {
        var carregadas = new TreeSet<LocalDate>();
        for (var c : cargasBase.listar()) if (BaseService.FICTICIA.equals(c.get("tipo"))) carregadas.add(((java.sql.Date) c.get("dadosAte")).toLocalDate());
        LocalDate ultima = carregadas.isEmpty() ? null : carregadas.last();
        var posicoes = new ArrayList<Map<String, Object>>();
        LocalDate proxima = null;
        for (LocalDate d : datasFicticia()) {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("data", d);
            m.put("carregada", carregadas.contains(d));
            m.put("pode", ultima == null || !d.isBefore(ultima));
            if (proxima == null && (ultima == null || d.isAfter(ultima))) proxima = d;
            posicoes.add(m);
        }
        Map<String, Object> r = new LinkedHashMap<>();
        r.put("disponivel", !posicoes.isEmpty());
        r.put("posicoes", posicoes);
        r.put("proxima", proxima);
        r.put("bloqueada", BaseService.REAL.equals(base.tipoBase()));
        return r;
    }

    public record PedidoFicticia(LocalDate data, Boolean todas) {}

    @PostMapping("/base/ficticia")
    public ResponseEntity<Map<String, Object>> carregarFicticia(@RequestBody(required = false) PedidoFicticia pedido, Principal quem) {
        var datas = datasFicticia();
        if (datas.isEmpty()) throw new RecusaCarga(HttpStatus.NOT_FOUND, "A base fictícia não está empacotada nesta instalação.");
        if (BaseService.REAL.equals(base.tipoBase()))
            throw new RecusaCarga(HttpStatus.CONFLICT, "Já existem cargas da base real. Para carregar a fictícia, apague antes as cargas reais.");
        LocalDate ultima = base.dataCorte();
        List<LocalDate> fila;
        if (pedido != null && Boolean.TRUE.equals(pedido.todas())) {
            fila = datas.stream().filter(d -> ultima == null || d.isAfter(ultima)).toList();
            if (fila.isEmpty()) throw new RecusaCarga(HttpStatus.CONFLICT, "Todas as cargas da base fictícia já estão carregadas.");
        } else {
            LocalDate d = pedido == null || pedido.data() == null ? datas.get(datas.size() - 1) : pedido.data();
            if (!datas.contains(d)) throw new RecusaCarga(HttpStatus.NOT_FOUND, "Não há carga da base fictícia com dados até " + d + ".");
            fila = List.of(d);
        }
        var t = tarefas.iniciar(fila.size() == 1 ? "Carga da base fictícia" : "Cargas da base fictícia", quem.getName(), tarefa -> {
            for (LocalDate d : fila) {
                String pasta = d.equals(corteFicticia) ? "base_ficticia/" : "base_ficticia/cargas/" + d + "/";
                var layouts = Layout.values();
                for (int i = 0; i < layouts.length; i++) {
                    Layout l = layouts[i];
                    var r = new ClassPathResource(pasta + FICTICIA.get(l));
                    try (var in = new CargaTarefas.Contador(r.getInputStream(), r.contentLength())) {
                        tarefa.arquivo(FICTICIA.get(l) + " (" + d + ")", l.rotulo(), in);
                        tarefa.cargaConcluida(carga.executar(l, FICTICIA.get(l), null, in, true, l == Layout.ORDEM ? d : null,
                                quem.getName(), tarefa, i == layouts.length - 1));
                    }
                }
            }
        });
        return ResponseEntity.accepted().body(t.json());
    }

    @GetMapping("/base/tarefa")
    public ResponseEntity<Map<String, Object>> tarefaAtual() {
        var t = tarefas.ultima();
        return t == null ? ResponseEntity.noContent().build() : ResponseEntity.ok(t.json());
    }

    @GetMapping("/base/tarefa/{id}")
    public ResponseEntity<Map<String, Object>> tarefa(@PathVariable String id) {
        var t = tarefas.consultar(id);
        return t == null ? ResponseEntity.notFound().build() : ResponseEntity.ok(t.json());
    }

    @GetMapping("/base/apagar")
    public Map<String, Object> previaApagar() {
        return Map.of("tipo", String.valueOf(base.tipoBase()), "contagens", base.contagens());
    }

    @DeleteMapping("/base")
    public Map<String, Object> apagar(@RequestParam(required = false) String confirmacao,
                                      @RequestParam(required = false, defaultValue = "CARGAS") String escopo, Principal quem) {
        if (!"APAGAR".equals(confirmacao)) throw new IllegalArgumentException("Para apagar, digite APAGAR.");
        if (tarefas.emAndamento()) throw new RecusaCarga(HttpStatus.CONFLICT, "Há uma carga em andamento. Aguarde terminar antes de apagar.");
        BaseService.Escopo e;
        try { e = BaseService.Escopo.valueOf(escopo.toUpperCase()); }
        catch (IllegalArgumentException x) { throw new IllegalArgumentException("Escolha o que apagar: só as cargas ou tudo."); }
        return base.apagar(quem.getName(), e);
    }

    @GetMapping("/base/lotes.csv")
    public ResponseEntity<String> lotes() {
        List<Map<String, Object>> linhas = base.lotes();
        String prefixo = BaseService.FICTICIA.equals(base.tipoBase()) ? "recupera_base_ficticia_lotes_" : "recupera_lotes_";
        LocalDate corte = base.dataCorte();
        String nome = prefixo + (corte == null ? "sem_data" : corte.toString()) + ".csv";
        return ResponseEntity.ok().header(HttpHeaders.CONTENT_DISPOSITION, "attachment; filename=\"" + nome + "\"")
                .contentType(new MediaType("text", "csv", StandardCharsets.UTF_8)).body(Csv.de(linhas));
    }

    @GetMapping("/cargas/{id}")
    public Map<String, Object> carga(@PathVariable long id) { return BaseService.carga(cargas.consultar(id)); }

    @GetMapping("/cargas/ultima")
    public Map<String, Object> ultima() {
        var c = cargas.ultima();
        return c.isEmpty() ? Map.of() : BaseService.carga(c);
    }

    private static boolean ficticiaDisponivel() {
        return FICTICIA.values().stream().allMatch(f -> new ClassPathResource("base_ficticia/" + f).exists());
    }

    /** So o nome, sem caminho. */
    private static String nomeArquivo(String original) {
        if (original == null || original.isBlank()) return "arquivo.csv";
        String n = original.replace('\\', '/');
        return n.substring(n.lastIndexOf('/') + 1).strip();
    }
}
