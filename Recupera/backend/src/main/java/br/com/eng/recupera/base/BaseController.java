package br.com.eng.recupera.base;

import br.com.eng.recupera.exportacao.Csv;
import br.com.eng.recupera.importacao.CargaRepository;
import br.com.eng.recupera.importacao.Layout;
import br.com.eng.recupera.importacao.Planilha;
import org.springframework.core.io.ClassPathResource;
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
import java.util.List;
import java.util.Map;

/**
 * Tela Dados (docs/12, T2) e estado da base para todas as telas.
 * GET    /api/base                 tipo, data de corte, ultima carga de cada arquivo
 * POST   /api/base/carga/{tipo}    multipart "arquivo" + "sintetica" (ordem, eventos, aura, cerca). Devolve a tarefa
 * POST   /api/base/ficticia        carrega os quatro arquivos da base ficticia empacotada
 * GET    /api/base/tarefa[/{id}]   andamento da carga
 * GET    /api/base/apagar          o que sera apagado (contagens)
 * DELETE /api/base?confirmacao=APAGAR
 * GET    /api/base/lotes.csv       lotes registrados, antes de apagar
 * GET    /api/cargas/{id}          relatorio de qualidade de uma carga
 */
@RestController
@RequestMapping("/api")
public class BaseController {
    /** Os quatro arquivos de scripts/base_ficticia, empacotados em classpath:base_ficticia (ver pom.xml). */
    static final Map<Layout, String> FICTICIA = Map.of(Layout.ORDEM, "base_por_ordem.csv", Layout.EVENTOS, "eventos.csv",
            Layout.AURA, "aura.csv", Layout.CERCA, "cerca.csv");

    private final BaseService base;
    private final CargaService carga;
    private final CargaTarefas tarefas;
    private final CargaRepository cargas;

    public BaseController(BaseService base, CargaService carga, CargaTarefas tarefas, CargaRepository cargas) {
        this.base = base; this.carga = carga; this.tarefas = tarefas; this.cargas = cargas;
    }

    @GetMapping("/base")
    public Map<String, Object> estado() {
        Map<String, Object> m = base.estado();
        var t = tarefas.ultima();
        m.put("tarefa", t == null ? null : t.json());
        m.put("ficticiaDisponivel", ficticiaDisponivel());
        return m;
    }

    @PostMapping(value = "/base/carga/{tipo}", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    public ResponseEntity<Map<String, Object>> carregar(@PathVariable String tipo, @RequestParam("arquivo") MultipartFile arquivo,
                                                        @RequestParam("sintetica") boolean sintetica, Principal quem) throws IOException {
        Layout layout = Layout.de(tipo);
        if (tarefas.emAndamento()) throw new RecusaCarga(HttpStatus.CONFLICT, "Já existe uma carga em andamento. Aguarde terminar.");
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
                    tarefa.cargaConcluida(carga.executar(layout, nome, xlsx ? tmp : null, in, sintetica, quem.getName(), tarefa));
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

    @PostMapping("/base/ficticia")
    public ResponseEntity<Map<String, Object>> carregarFicticia(Principal quem) {
        if (!ficticiaDisponivel()) throw new RecusaCarga(HttpStatus.NOT_FOUND, "A base fictícia não está empacotada nesta instalação.");
        if (base.tipoBase() != null || base.temOrdens())
            throw new RecusaCarga(HttpStatus.CONFLICT, "Já existe uma base carregada. Apague a base atual antes de carregar a fictícia.");
        var t = tarefas.iniciar("Carga da base fictícia", quem.getName(), tarefa -> {
            for (Layout l : Layout.values()) {
                var r = new ClassPathResource("base_ficticia/" + FICTICIA.get(l));
                try (var in = new CargaTarefas.Contador(r.getInputStream(), r.contentLength())) {
                    tarefa.arquivo(FICTICIA.get(l), l.rotulo(), in);
                    tarefa.cargaConcluida(carga.executar(l, FICTICIA.get(l), null, in, true, quem.getName(), tarefa));
                }
                if (l == Layout.ORDEM) base.marcarParceirosFicticios();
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
    public Map<String, Object> apagar(@RequestParam(required = false) String confirmacao, Principal quem) {
        if (!"APAGAR".equals(confirmacao)) throw new IllegalArgumentException("Para apagar, digite APAGAR.");
        if (tarefas.emAndamento()) throw new RecusaCarga(HttpStatus.CONFLICT, "Há uma carga em andamento. Aguarde terminar antes de apagar.");
        return base.apagar(quem.getName());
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
