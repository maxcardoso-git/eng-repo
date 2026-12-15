package br.com.eng.recupera.base;

import br.com.eng.recupera.importacao.Progresso;
import jakarta.annotation.PreDestroy;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Component;

import java.io.FilterInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.sql.SQLException;
import java.time.Instant;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * Cargas em segundo plano, uma de cada vez. A tela Dados envia o arquivo, recebe o id da tarefa e acompanha o
 * andamento. Arquivo grande nao prende a requisicao (nem o proxy na frente da aplicacao).
 */
@Component
public class CargaTarefas {
    private static final Logger log = LoggerFactory.getLogger(CargaTarefas.class);
    private final ExecutorService executor = Executors.newSingleThreadExecutor(r -> {
        Thread t = new Thread(r, "recupera-carga");
        t.setDaemon(true);
        return t;
    });
    private final Map<String, Tarefa> tarefas = new LinkedHashMap<>();
    private Tarefa atual;

    public interface Trabalho { void executar(Tarefa tarefa) throws Exception; }

    public synchronized Tarefa iniciar(String descricao, String usuario, Trabalho trabalho) {
        if (emAndamento()) throw new RecusaCarga(HttpStatus.CONFLICT, "Já existe uma carga em andamento. Aguarde terminar.");
        Tarefa t = new Tarefa(UUID.randomUUID().toString(), descricao, usuario);
        tarefas.put(t.id, t);
        while (tarefas.size() > 20) tarefas.remove(tarefas.keySet().iterator().next());
        atual = t;
        executor.submit(() -> {
            try {
                trabalho.executar(t);
                t.concluir();
            } catch (Exception e) {
                t.falhar(e);
            }
        });
        return t;
    }

    public synchronized boolean emAndamento() { return atual != null && atual.situacao.equals("EM_ANDAMENTO"); }

    public synchronized Tarefa consultar(String id) { return tarefas.get(id); }

    public synchronized Tarefa ultima() { return atual; }

    @PreDestroy
    void parar() { executor.shutdownNow(); }

    /** Andamento visivel na tela. Nunca guarda conteudo de linha. */
    public static final class Tarefa implements Progresso {
        final String id;
        final String descricao;
        final String usuario;
        final Instant iniciadaEm = Instant.now();
        volatile Instant concluidaEm;
        volatile String situacao = "EM_ANDAMENTO";   // EM_ANDAMENTO, CONCLUIDA, FALHOU
        volatile String fase = "PREPARANDO";
        volatile String arquivo;
        volatile String rotulo;
        volatile int linhas;
        volatile Contador contador;
        volatile String erro;
        final List<Long> cargas = new ArrayList<>();

        Tarefa(String id, String descricao, String usuario) { this.id = id; this.descricao = descricao; this.usuario = usuario; }

        public String id() { return id; }

        @Override public void fase(String fase) { this.fase = fase; }

        @Override public void linhas(int lidas) { this.linhas = lidas; }

        /** Arquivo da vez (a base ficticia carrega quatro, em sequencia). */
        public void arquivo(String arquivo, String rotulo, Contador contador) {
            this.arquivo = arquivo; this.rotulo = rotulo; this.contador = contador; this.linhas = 0; this.fase = "LENDO";
        }

        public synchronized void cargaConcluida(long cargaId) { cargas.add(cargaId); }

        void concluir() { fase = "CONCLUIDA"; situacao = "CONCLUIDA"; concluidaEm = Instant.now(); }

        void falhar(Exception e) {
            // mensagem do banco pode trazer o valor de uma coluna: so a classe e o SQLState vao para o log
            String tecnico = e.getClass().getSimpleName() + (e instanceof SQLException s ? " " + s.getSQLState() : "")
                    + (e.getCause() instanceof SQLException s ? " " + s.getSQLState() : "");
            log.error("tarefa {} falhou na fase {}: {}", id, fase, tecnico);
            if ((e instanceof RecusaCarga || e instanceof IllegalArgumentException) && e.getMessage() != null) {
                erro = e.getMessage();
            } else if (e instanceof IOException || e instanceof java.io.UncheckedIOException || e instanceof IllegalStateException) {
                // leitor de CSV: "(line 12) EOF reached before encapsulated token finished". Sem conteudo da linha
                erro = "Arquivo ilegível: " + (e.getMessage() == null ? e.getClass().getSimpleName() : e.getMessage())
                        + ". Nada deste arquivo foi gravado.";
            } else {
                erro = "A carga falhou e nada deste arquivo foi gravado. O registro técnico está no log da aplicação.";
            }
            situacao = "FALHOU";
            concluidaEm = Instant.now();
        }

        public synchronized Map<String, Object> json() {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("id", id);
            m.put("descricao", descricao);
            m.put("situacao", situacao);
            m.put("fase", fase);
            m.put("arquivo", arquivo);
            m.put("rotulo", rotulo);
            m.put("linhas", linhas);
            Contador c = contador;
            m.put("percentual", "LENDO".equals(fase) && c != null && c.total > 0 ? Math.min(99, (int) (c.lidos * 100 / c.total)) : null);
            m.put("erro", erro);
            m.put("cargas", List.copyOf(cargas));
            m.put("iniciadaEm", iniciadaEm);
            m.put("concluidaEm", concluidaEm);
            m.put("usuario", usuario);
            return m;
        }
    }

    /** Conta os bytes lidos do arquivo, para o percentual da leitura. */
    public static final class Contador extends FilterInputStream {
        final long total;
        volatile long lidos;

        public Contador(InputStream in, long total) { super(in); this.total = total; }

        @Override public int read() throws IOException {
            int b = super.read();
            if (b >= 0) lidos++;
            return b;
        }

        @Override public int read(byte[] b, int off, int len) throws IOException {
            int n = super.read(b, off, len);
            if (n > 0) lidos += n;
            return n;
        }

        @Override public long skip(long n) throws IOException {
            long s = super.skip(n);
            lidos += s;
            return s;
        }
    }
}
