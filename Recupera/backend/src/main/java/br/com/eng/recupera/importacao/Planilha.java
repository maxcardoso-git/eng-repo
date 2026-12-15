package br.com.eng.recupera.importacao;

import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.CSVParser;
import org.apache.commons.csv.CSVRecord;
import org.dhatim.fastexcel.reader.Cell;
import org.dhatim.fastexcel.reader.ReadableWorkbook;
import org.dhatim.fastexcel.reader.Row;

import java.io.BufferedInputStream;
import java.io.BufferedReader;
import java.io.Closeable;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.ByteBuffer;
import java.nio.charset.CharacterCodingException;
import java.nio.charset.Charset;
import java.nio.charset.CodingErrorAction;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.stream.Stream;

/**
 * Arquivo tabular lido em fluxo: cabecalho e linhas, sem carregar tudo na memoria. CSV (';' ou ',', UTF-8 com ou sem BOM,
 * ou Windows-1252 quando o UTF-8 nao fecha) e XLSX (primeira aba). Arquivo .xlsb nao e lido: converter antes com
 * scripts/converter_xlsb.py.
 */
public abstract class Planilha implements Closeable, Iterable<Planilha.Linha> {

    public interface Linha {
        /** Valor da coluna pelo nome do cabecalho; null quando a coluna nao existe ou a celula esta vazia. */
        String get(String coluna);
    }

    public abstract List<String> cabecalho();

    public static Planilha abrir(String nomeArquivo, InputStream in) throws IOException {
        return ehXlsx(nomeArquivo) ? new Xlsx(new ReadableWorkbook(in)) : new Csv(in);
    }

    /** XLSX aberto pelo arquivo em disco (sem copiar para a memoria); CSV lido em fluxo de `in`. */
    public static Planilha abrir(String nomeArquivo, java.nio.file.Path arquivo, InputStream in) throws IOException {
        return ehXlsx(nomeArquivo) ? new Xlsx(new ReadableWorkbook(arquivo.toFile())) : new Csv(in);
    }

    /** Recusa o formato antes de abrir. Devolve true para XLSX, false para CSV. */
    public static boolean ehXlsx(String nomeArquivo) throws FormatoNaoSuportado {
        String n = nomeArquivo == null ? "" : nomeArquivo.toLowerCase();
        if (n.endsWith(".xlsb")) throw new FormatoNaoSuportado("Arquivo .xlsb não é lido. Converta antes com scripts/converter_xlsb.py.");
        if (n.endsWith(".xls")) throw new FormatoNaoSuportado("Arquivo .xls não é lido. Salve como .xlsx ou como CSV.");
        if (n.endsWith(".xlsx")) return true;
        if (n.endsWith(".csv") || n.endsWith(".txt") || n.isEmpty()) return false;
        throw new FormatoNaoSuportado("Formato não aceito. Envie CSV (ponto e vírgula, UTF-8) ou XLSX.");
    }

    public static Planilha csv(InputStream in) throws IOException { return new Csv(in); }

    public static class FormatoNaoSuportado extends IOException {
        public FormatoNaoSuportado(String m) { super(m); }
    }

    // ---------- CSV ----------
    private static final class Csv extends Planilha {
        private final CSVParser parser;
        private final List<String> cabecalho;

        Csv(InputStream in) throws IOException {
            var buf = new BufferedInputStream(in, 1 << 16);
            Charset cs = detectar(buf);
            var reader = new BufferedReader(new InputStreamReader(buf, cs), 1 << 16);
            reader.mark(1 << 16);
            String primeira = reader.readLine();
            reader.reset();
            if (primeira != null && primeira.startsWith("﻿")) reader.skip(1);   // BOM
            char sep = primeira != null && primeira.chars().filter(c -> c == ';').count() >= primeira.chars().filter(c -> c == ',').count() ? ';' : ',';
            CSVFormat fmt = CSVFormat.DEFAULT.builder().setDelimiter(sep).setHeader().setSkipHeaderRecord(true)
                    .setIgnoreSurroundingSpaces(true).setTrim(true).setAllowMissingColumnNames(true).build();
            this.parser = fmt.parse(reader);
            this.cabecalho = parser.getHeaderNames().stream().filter(h -> h != null && !h.isBlank()).toList();
        }

        /** UTF-8 quando os primeiros 64 KB decodificam sem erro; senao, Windows-1252 (CSV salvo pelo Excel). */
        private static Charset detectar(BufferedInputStream in) throws IOException {
            in.mark(1 << 16);
            byte[] amostra = in.readNBytes((1 << 16) - 8);
            in.reset();
            try {
                StandardCharsets.UTF_8.newDecoder().onMalformedInput(CodingErrorAction.REPORT)
                        .onUnmappableCharacter(CodingErrorAction.REPORT).decode(ByteBuffer.wrap(amostra, 0, cortar(amostra)));
                return StandardCharsets.UTF_8;
            } catch (CharacterCodingException e) {
                return Charset.forName("windows-1252");
            }
        }

        /** Evita acusar erro por um caractere multibyte cortado no fim da amostra. */
        private static int cortar(byte[] b) {
            int n = b.length;
            int volta = 0;
            while (n > 0 && volta < 4 && (b[n - 1] & 0xC0) == 0x80) { n--; volta++; }
            if (n > 0 && (b[n - 1] & 0x80) != 0 && volta < 4) n--;
            return Math.max(n, 0);
        }

        @Override public List<String> cabecalho() { return cabecalho; }

        @Override public Iterator<Linha> iterator() {
            Iterator<CSVRecord> it = parser.iterator();
            return new Iterator<>() {
                public boolean hasNext() { return it.hasNext(); }
                public Linha next() {
                    CSVRecord r = it.next();
                    return c -> r.isMapped(c) && r.isSet(c) ? r.get(c) : null;
                }
            };
        }

        @Override public void close() throws IOException { parser.close(); }
    }

    // ---------- XLSX (primeira aba, em fluxo) ----------
    private static final class Xlsx extends Planilha {
        private final ReadableWorkbook wb;
        private final Stream<Row> linhas;
        private final Iterator<Row> it;
        private final List<String> cabecalho = new ArrayList<>();
        private final Map<String, Integer> indice = new HashMap<>();

        Xlsx(ReadableWorkbook wb) throws IOException {
            this.wb = wb;
            this.linhas = wb.getFirstSheet().openStream();
            this.it = linhas.iterator();
            if (it.hasNext()) {
                Row h = it.next();
                for (int i = 0; i < h.getCellCount(); i++) {
                    String nome = texto(h.getCell(i));
                    if (nome == null || nome.isBlank()) continue;
                    cabecalho.add(nome.strip());
                    indice.putIfAbsent(nome.strip(), i);
                }
            }
        }

        private static String texto(Cell c) {
            if (c == null) return null;
            String t = c.getRawValue();   // datas chegam como serial do Excel; o Normalizador converte
            return t == null || t.isEmpty() ? null : t;
        }

        @Override public List<String> cabecalho() { return cabecalho; }

        @Override public Iterator<Linha> iterator() {
            return new Iterator<>() {
                public boolean hasNext() { return it.hasNext(); }
                public Linha next() {
                    Row r = it.next();
                    return c -> {
                        Integer i = indice.get(c);
                        return i == null || i >= r.getCellCount() ? null : texto(r.getCell(i));
                    };
                }
            };
        }

        @Override public void close() throws IOException { linhas.close(); wb.close(); }
    }
}
