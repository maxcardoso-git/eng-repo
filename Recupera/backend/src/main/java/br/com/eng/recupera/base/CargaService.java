package br.com.eng.recupera.base;

import br.com.eng.recupera.agregacao.AgregacaoService;
import br.com.eng.recupera.agregacao.RecalculoService;
import br.com.eng.recupera.importacao.CargaRepository;
import br.com.eng.recupera.importacao.Importador;
import br.com.eng.recupera.importacao.Layout;
import br.com.eng.recupera.importacao.Planilha;
import br.com.eng.recupera.importacao.Progresso;
import br.com.eng.recupera.importacao.RelatorioCarga;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;

import java.io.IOException;
import java.io.InputStream;
import java.io.UncheckedIOException;
import java.nio.file.Path;
import java.time.LocalDate;
import java.util.EnumMap;
import java.util.List;
import java.util.Map;

/**
 * Uma carga de arquivo, do jeito que a tela Dados pede (docs/12, T2): confere ordem, tipo de base e cabecalho antes de
 * gravar; grava tudo numa transacao (falhou, nada do arquivo fica); calcula data de corte, cobertura, de-para e
 * agregacoes no fim.
 */
@Service
public class CargaService {
    private static final Logger log = LoggerFactory.getLogger(CargaService.class);
    private final Map<Layout, Importador> importadores = new EnumMap<>(Layout.class);
    private final TransactionTemplate tx;
    private final CargaRepository cargas;
    private final BaseService base;
    private final CoberturaService cobertura;
    private final RecalculoService recalculo;
    private final AgregacaoService agregacao;
    private final CargaBaseService cargasBase;

    public CargaService(List<Importador> importadores, PlatformTransactionManager tm, CargaRepository cargas, BaseService base,
                        CoberturaService cobertura, RecalculoService recalculo, AgregacaoService agregacao, CargaBaseService cargasBase) {
        importadores.forEach(i -> this.importadores.put(i.layout(), i));
        this.tx = new TransactionTemplate(tm);
        this.cargas = cargas; this.base = base; this.cobertura = cobertura; this.recalculo = recalculo; this.agregacao = agregacao;
        this.cargasBase = cargasBase;
    }

    /** Recusa a carga antes de comecar: fora de ordem, tipo de base diferente das cargas guardadas ou cabecalho divergente. */
    public void validar(Layout layout, boolean sintetica, List<String> cabecalho) {
        cargasBase.validar(layout, sintetica);
        var d = layout.conferir(cabecalho);
        if (!d.vazia())
            throw new RecusaCarga(HttpStatus.UNPROCESSABLE_ENTITY, "O cabeçalho do arquivo não confere com o layout de "
                    + layout.rotulo() + ". A carga não começou.", d.faltando(), d.sobrando());
    }

    /**
     * Grava o arquivo. `arquivoEmDisco` permite abrir XLSX sem copiar para a memoria; pode ser null para CSV.
     * A base por ordem abre uma carga nova (docs/15, secao 7) e substitui a base anterior; `dadosAte` e a data de
     * referencia informada no envio (nula: a maior data encontrada no arquivo). Os outros arquivos entram na carga em uso.
     * @return id da carga do arquivo
     */
    public long executar(Layout layout, String nomeArquivo, Path arquivoEmDisco, InputStream in, boolean sintetica,
                         LocalDate dadosAte, String usuario, Progresso progresso) {
        return executar(layout, nomeArquivo, arquivoEmDisco, in, sintetica, dadosAte, usuario, progresso, true);
    }

    /**
     * Igual ao anterior; com `recalcular` falso o arquivo so e gravado. Serve para quem envia os quatro arquivos de uma
     * vez (base ficticia): o recalculo, as agregacoes e a fotografia da carga rodam uma vez, no ultimo arquivo.
     */
    public long executar(Layout layout, String nomeArquivo, Path arquivoEmDisco, InputStream in, boolean sintetica,
                         LocalDate dadosAte, String usuario, Progresso progresso, boolean recalcular) {
        Importador importador = importadores.get(layout);
        Long id = tx.execute(status -> {
            cargasBase.validar(layout, sintetica);
            long baseId = layout == Layout.ORDEM ? cargasBase.abrir(sintetica, usuario) : cargasBase.anexar(layout);
            long cargaId = cargas.abrir(nomeArquivo, layout.tipoCarga(), sintetica, null, usuario);
            cargas.definirCargaBase(cargaId, baseId);
            var relatorio = new RelatorioCarga();
            Importador.Resultado res;
            try (Planilha p = arquivoEmDisco != null ? Planilha.abrir(nomeArquivo, arquivoEmDisco, in) : Planilha.abrir(nomeArquivo, in)) {
                validar(layout, sintetica, p.cabecalho());
                res = importador.importar(cargaId, p, relatorio, progresso);
            } catch (IOException e) {
                throw new UncheckedIOException(e);
            }
            if (res.linhas() == 0) throw new RecusaCarga(HttpStatus.UNPROCESSABLE_ENTITY, "O arquivo não tem linhas depois do cabeçalho.");

            if (layout == Layout.ORDEM) {
                LocalDate doArquivo = base.calcularDataCorte();
                cargasBase.confirmar(baseId, dadosAte != null ? dadosAte : doArquivo);
                cargasBase.avisoData(baseId, dadosAte, doArquivo);
            }
            LocalDate corte = cargasBase.dadosAte(baseId);
            cargas.definirDataCorte(cargaId, corte);
            cobertura.gravar(cargaId, layout, res.linhas(), res.preenchidos());

            if (recalcular) {
                progresso.fase("RECALCULANDO");
                recalculo.recalcular(corte);
            }
            recalculo.foraDeCatalogo(cargaId, layout, relatorio);
            cargas.fechar(cargaId, res.linhas(), relatorio.rejeitadas(), res.duplicados(), res.datasCorrigidas(), res.semOrdem(), relatorio);

            if (recalcular) {
                progresso.fase("AGREGANDO");
                agregacao.refresh();
                progresso.fase("FOTOGRAFANDO");
                cargasBase.fotografar(baseId);
            }
            return cargaId;
        });
        log.info("carga {} ({}) concluida por {}", id, layout, usuario);
        return id;
    }
}
