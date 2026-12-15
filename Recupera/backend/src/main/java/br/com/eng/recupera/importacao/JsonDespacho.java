package br.com.eng.recupera.importacao;

import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Extrai campos do RETORNO_IOP_COMPLETO. O conteudo nao e JSON valido (aspas simples, None, True), por isso
 * usa expressoes regulares sobre chaves conhecidas em vez de um parser. Nunca extrai telefone, e-mail, nome ou endereco.
 */
public record JsonDespacho(String resultado, String erro, String codigoOpl, String nomeOpl, String numeroSerie,
                           String modelo, String tipoProduto, Integer prazoDiasUteis, String motivoDevolucao,
                           Boolean portabilidade, Boolean adimplente, String segmentoCliente, String centroDistribuicao) {

    private static final Pattern CHAVE_TEXTO = Pattern.compile("'(%s)':\\s*'([^']*)'");
    private static final Pattern CHAVE_BOOL = Pattern.compile("'(%s)':\\s*(True|False|None)");
    private static final Pattern CHAVE_NUM = Pattern.compile("'(%s)':\\s*(\\d+)");

    public static JsonDespacho de(String bruto) {
        if (bruto == null || bruto.isBlank() || bruto.equalsIgnoreCase("NULL")) return null;
        // o bloco transportadora vem antes do destinatario; limitamos a busca de id/nome ao primeiro 'transportadora'
        int t = bruto.indexOf("'transportadora'");
        String trecho = t >= 0 ? bruto.substring(t, Math.min(bruto.length(), t + 800)) : bruto;
        return new JsonDespacho(
                texto(bruto, "results"), textoOuNone(bruto, "error"),
                texto(trecho, "id"), texto(trecho, "nome"),
                texto(bruto, "numeroDeSerie"), texto(bruto, "descricao"), texto(bruto, "tipoProduto"),
                numero(trecho, "prazoDiasUteis"), texto(trecho, "motivoDevolucao"),
                bool(bruto, "portabilidade"), bool(bruto, "adimplente"),
                vazioComoNull(texto(bruto, "segmentoCliente")), texto(bruto, "codigoCentroDistribuicao"));
    }

    private static String texto(String s, String chave) {
        Matcher m = Pattern.compile(String.format(CHAVE_TEXTO.pattern(), Pattern.quote(chave))).matcher(s);
        return m.find() ? m.group(2) : null;
    }
    private static String textoOuNone(String s, String chave) {
        String v = texto(s, chave);
        return v != null ? v : null;
    }
    private static Boolean bool(String s, String chave) {
        Matcher m = Pattern.compile(String.format(CHAVE_BOOL.pattern(), Pattern.quote(chave))).matcher(s);
        if (!m.find()) return null;
        return switch (m.group(2)) { case "True" -> true; case "False" -> false; default -> null; };
    }
    private static Integer numero(String s, String chave) {
        Matcher m = Pattern.compile(String.format(CHAVE_NUM.pattern(), Pattern.quote(chave))).matcher(s);
        return m.find() ? Integer.valueOf(m.group(2)) : null;
    }
    private static String vazioComoNull(String v) { return v == null || v.isBlank() ? null : v; }
}
