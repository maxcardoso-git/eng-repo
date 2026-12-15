package br.com.eng.recupera.importacao;

import java.text.Normalizer;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.Locale;

/** Regras de limpeza do dicionario (docs/02-dicionario-campos.md, secao D). Puro, sem estado, testavel. */
public final class Normalizador {
    private Normalizador() {}

    private static final DateTimeFormatter[] DATAS = {
            DateTimeFormatter.ISO_LOCAL_DATE,                 // 2026-06-23
            DateTimeFormatter.ofPattern("dd/MM/yyyy"),        // 23/06/2026
            DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss.SSS"),
            DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss"),
            DateTimeFormatter.ofPattern("yyyy-MM-dd'T'HH:mm:ss"),
    };

    /** "NULL", vazio e espacos viram null. */
    public static String texto(String v) {
        if (v == null) return null;
        String t = v.strip();
        if (t.isEmpty() || t.equalsIgnoreCase("NULL")) return null;
        return t;
    }

    /** Maiusculas, sem acento, espacos unicos. Para status, macroetapa, tipo_ordem, resultado de visita. */
    public static String chave(String v) {
        String t = texto(v);
        if (t == null) return null;
        String semAcento = Normalizer.normalize(t, Normalizer.Form.NFD).replaceAll("\\p{M}", "");
        return semAcento.toUpperCase(Locale.ROOT).replaceAll("\\s+", " ").trim();
    }

    public static Integer inteiro(String v) {
        String t = texto(v);
        if (t == null) return null;
        try { return (int) Double.parseDouble(t.replace(",", ".")); } catch (NumberFormatException e) { return null; }
    }

    /** Aceita ISO, dd/MM/yyyy, timestamp e serial do Excel (ex.: 46052 = 2026-01-30). */
    public static LocalDate data(String v) {
        String t = texto(v);
        if (t == null) return null;
        if (t.matches("\\d{5}(\\.0+)?")) return LocalDate.of(1899, 12, 30).plusDays((long) Double.parseDouble(t));
        for (var f : DATAS) {
            try {
                if (t.length() > 10) return LocalDateTime.parse(t, f).toLocalDate();
                return LocalDate.parse(t, f);
            } catch (Exception ignored) {}
        }
        return null;
    }

    public static LocalDateTime dataHora(String v) {
        String t = texto(v);
        if (t == null) return null;
        for (var f : DATAS) {
            try {
                if (t.length() > 10) return LocalDateTime.parse(t, f);
                return LocalDate.parse(t, f).atStartOfDay();
            } catch (Exception ignored) {}
        }
        return null;
    }

    /** Regra 1 do dicionario: evento anterior a desconexao com dia e mes invertidos. Devolve a data corrigida ou null. */
    public static LocalDate corrigirDiaMes(LocalDate evento, LocalDate desconexao, LocalDate input) {
        if (evento == null || desconexao == null) return null;
        if (!evento.isBefore(desconexao)) return null;
        int dia = evento.getDayOfMonth(), mes = evento.getMonthValue();
        if (dia > 12) return null;
        LocalDate invertida;
        try { invertida = LocalDate.of(evento.getYear(), dia, mes); } catch (Exception e) { return null; }
        if (invertida.isBefore(desconexao)) return null;
        if (input != null && invertida.isAfter(input.plusDays(1))) return null;
        return invertida;
    }

    public static Boolean simNao(String v) {
        String t = chave(v);
        if (t == null) return null;
        return switch (t) { case "SIM", "S", "TRUE", "1" -> true; case "NAO", "N", "FALSE", "0" -> false; default -> null; };
    }

    /** Proxy de tipo de domicilio a partir de COMPLEMENTO e BLOCO. */
    public static String tipoDomicilio(String complemento, String bloco) {
        String c = chave(complemento), b = chave(bloco);
        if (b != null) return "APARTAMENTO";
        if (c == null) return "INDEFINIDO";
        if (c.matches(".*\\b(AP|APT|APTO|APARTAMENTO|BL|BLOCO|AND|ANDAR|TORRE|COND)\\b.*")) return "APARTAMENTO";
        if (c.matches(".*\\b(CS|CASA|FUNDOS|SOBRADO)\\b.*")) return "CASA";
        return "INDEFINIDO";
    }

    /** LAT/LONG como inteiro sem ponto decimal (-129933302 -> -12.9933302). Zero vira null. */
    public static Double coordenada(String v) {
        String t = texto(v);
        if (t == null) return null;
        try {
            double d = Double.parseDouble(t.replace(",", "."));
            if (d == 0) return null;
            if (Math.abs(d) > 1000) d = d / 1e7;
            return d;
        } catch (NumberFormatException e) { return null; }
    }

    /** Categoria do evento a partir de MACROETAPA e EVENTO (docs/03, tabela evento). */
    public static String categoria(String macroetapa, String evento) {
        String m = chave(macroetapa), e = chave(evento);
        if (m == null && e == null) return "OUTRO";
        if ((m != null && m.startsWith("AGENDAMENTO")) || (e != null && e.startsWith("JORNADA"))) return "JORNADA";
        if (m != null && m.startsWith("REAGENDAMENTO")) return "REAGENDAMENTO";
        if (m != null && m.startsWith("ALOCACAO")) return "DESPACHO";
        if (m != null && m.startsWith("COLETA")) return "VISITA";
        if (e != null && e.startsWith("DESPACHO")) return "DESPACHO";
        if (e != null && e.contains("VISITA")) return "VISITA";
        return "OUTRO";
    }

    public static boolean erroSistema(String status, String resultadoJson) {
        String s = chave(status);
        boolean porStatus = s != null && (s.contains("NAO PODE SER REALIZADO") || s.contains("ERRO INTERNO") || s.startsWith("ERRO"));
        return porStatus || "ERR".equalsIgnoreCase(resultadoJson);
    }

    // ---------- Bases Aura e Cerca (docs/08) ----------

    /** "N/A", vazio e "NULL" viram null; o resto, sem espacos nas pontas. */
    public static String naoAplicavel(String v) {
        String t = texto(v);
        return (t == null || t.equalsIgnoreCase("N/A")) ? null : t;
    }

    /**
     * Numero com virgula decimal, como a Toolbox exporta ("-23,4518464000", "1022,64").
     * Nao confundir com {@link #coordenada(String)}, que trata o inteiro sem ponto decimal da aba de coletas (dividir por 1e7).
     */
    public static Double decimalVirgula(String v) {
        String t = naoAplicavel(v);
        if (t == null) return null;
        // com virgula, o ponto e separador de milhar; sem virgula, o ponto ja e o decimal
        String n = t.contains(",") ? t.replace(".", "").replace(",", ".") : t;
        try { return Double.parseDouble(n); } catch (NumberFormatException e) { return null; }
    }

    private static final DateTimeFormatter HORA = DateTimeFormatter.ofPattern("H:mm[:ss]");
    private static final DateTimeFormatter DATA_HORA_CURTA = DateTimeFormatter.ofPattern("yyyy-MM-dd H:mm");
    private static final DateTimeFormatter DATA_HORA_BR = DateTimeFormatter.ofPattern("dd/MM/yyyy H:mm[:ss]");

    /** "15/11/2026" + "06:49:10". Hora ausente ou ilegivel vira meia-noite. */
    public static LocalDateTime dataHoraSeparada(String data, String hora) {
        LocalDate d = data(data);
        if (d == null) return null;
        String h = texto(hora);
        if (h == null) return d.atStartOfDay();
        try { return d.atTime(java.time.LocalTime.parse(h, HORA)); } catch (Exception e) { return d.atStartOfDay(); }
    }

    /** Datas da Aura: "2026-10-01 00:00:00", "2026-09-28 12:19", "2026-10-01", "qui 01/10/2026", serial do Excel, "N/A". */
    public static LocalDateTime dataHoraAura(String v) {
        String t = naoAplicavel(v);
        if (t == null) return null;
        if (t.matches("\\d{5}(\\.\\d+)?")) {   // serial do Excel, com fracao do dia
            double serial = Double.parseDouble(t);
            long dias = (long) serial;
            long segundos = Math.round((serial - dias) * 86400);
            return LocalDate.of(1899, 12, 30).plusDays(dias).atStartOfDay().plusSeconds(segundos);
        }
        String semDia = t.replaceFirst("^[\\p{L}]{3}\\.?\\s+", "");   // "qui 01/10/2026" -> "01/10/2026"
        LocalDateTime dh = dataHora(semDia);
        if (dh != null) return dh;
        for (var f : new DateTimeFormatter[]{DATA_HORA_CURTA, DATA_HORA_BR}) {
            try { return LocalDateTime.parse(semDia, f); } catch (Exception ignored) {}
        }
        return null;
    }

    /** Status da cerca. Texto desconhecido lanca excecao com o texto recebido: nunca silencioso. */
    public static String posicaoToolbox(String status) {
        String s = chave(status);
        if (s == null) throw new IllegalArgumentException("Status da cerca vazio");
        return switch (s) {
            case "DENTRO DO RAIO" -> "DENTRO";
            case "FORA DO RAIO" -> "FORA";
            case "SEM COORDENADAS" -> "SEM_COORDENADAS";
            default -> throw new IllegalArgumentException("Status da cerca fora do catalogo: " + s);
        };
    }

    /** Resultado de visita que conta como sucesso (docs/04, regras transversais). */
    public static boolean sucesso(String resultado) {
        String r = chave(resultado);
        return r != null && (r.equals("COLETADO") || r.contains("MATERIAL COLETADO") || r.contains("ENTREGUE NA LOJA"));
    }
}
