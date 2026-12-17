package br.com.eng.recupera.ponto;

import java.math.BigDecimal;
import java.sql.Date;
import java.sql.Timestamp;
import java.time.LocalDate;
import java.time.ZoneId;
import java.time.format.DateTimeFormatter;
import java.util.Locale;
import java.util.Map;

/** Numeros e datas no formato da interface (pt-BR), para o motivo de cada ordem e as notas dos cartoes. */
public final class Texto {
    private Texto() {}

    private static final DateTimeFormatter DIA = DateTimeFormatter.ofPattern("dd/MM/yyyy");
    private static final DateTimeFormatter MES = DateTimeFormatter.ofPattern("MMM/yyyy", Locale.forLanguageTag("pt-BR"));
    private static final ZoneId SP = ZoneId.of("America/Sao_Paulo");

    public static String pct(Object v) {
        if (v == null) return "sem dado";
        double d = ((Number) v).doubleValue();
        return String.format(Locale.forLanguageTag("pt-BR"), "%.1f%%", d);
    }

    /** Decimal com uma casa ("1,8"); "sem dado" quando nulo. */
    public static String dec(Double v) {
        if (v == null) return "sem dado";
        return String.format(Locale.forLanguageTag("pt-BR"), "%.1f", v);
    }

    public static String inteiro(Object v) {
        if (v == null) return "0";
        return String.format(Locale.forLanguageTag("pt-BR"), "%,d", ((Number) v).longValue());
    }

    public static String dia(Object v) {
        if (v == null) return "sem data";
        if (v instanceof Date d) return d.toLocalDate().format(DIA);
        if (v instanceof LocalDate d) return d.format(DIA);
        if (v instanceof Timestamp t) return t.toInstant().atZone(SP).toLocalDate().format(DIA);
        return v.toString();
    }

    /** Unidade no singular quando o numero e 1: "1 perfil", "78 perfis". */
    public static String plural(long n, String um, String varios) { return n == 1 ? um : varios; }

    public static String mes(LocalDate d) { return d == null ? "" : d.format(MES).replace(".", ""); }

    static int n(Map<String, Object> l, String k) { Object v = l.get(k); return v == null ? 0 : ((Number) v).intValue(); }

    static BigDecimal dec(Map<String, Object> l, String k) {
        Object v = l.get(k);
        return v == null ? null : v instanceof BigDecimal b ? b : BigDecimal.valueOf(((Number) v).doubleValue());
    }

    static String ordinal(int k) { return k >= 6 ? "6ª visita ou depois" : k + "ª visita"; }

    static String motivo(String m) {
        if (m == null) return "outro insucesso";
        return switch (m) {
            case "NENHUM" -> "sem visita";
            case "AUSENCIA" -> "cliente ausente";
            case "ENDERECO" -> "endereço";
            case "RECUSA" -> "recusa";
            default -> "outro insucesso";
        };
    }

    /**
     * O potencial observado da ordem com a conta por extenso (docs/15, secao 5.9). Nunca "probabilidade", "score" ou "chance".
     */
    public static String potencial(Map<String, Object> l, int minimo) {
        Object fonte = l.get("potencial_fonte");
        if (fonte == null) return "Sem potencial: a ordem já foi coletada.";
        if ("SEM_VISITA".equals(fonte)) return "Sem visita: o potencial observado vale a partir da primeira visita.";
        int k = n(l, "potencial_tentativa");
        String tentativa = switch (k) { case 2 -> "segunda"; case 3 -> "terceira"; default -> "quarta"; } + " visita";
        String conta = "De " + inteiro(l.get("potencial_base")) + " " + plural(n(l, "potencial_base"), "ordem", "ordens")
                + " com este comportamento que " + (n(l, "potencial_base") == 1 ? "chegou" : "chegaram") + " à " + tentativa + ", "
                + inteiro(l.get("potencial_coletadas")) + " " + (n(l, "potencial_coletadas") == 1 ? "foi coletada" : "foram coletadas") + ".";
        if (!"COMPORTAMENTO".equals(fonte)) return "Amostra pequena: menos de " + minimo + " ordens para comparar. " + conta;
        return conta + (k >= 4 ? " A quarta em diante junta várias tentativas e não se compara às outras." : "");
    }
}
