package br.com.eng.recupera.painel;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Nomes de tela dos valores da base (docs/15, secoes 5.1 e 5.6): fase, tipo de desconexao, agendamento, ultimo resultado
 * da visita e tema. O valor como a Vivo manda continua sendo a chave da URL; so o texto muda.
 */
public final class Rotulos {
    private Rotulos() {}

    public static final Map<String, String> FASE = mapa("0-6", "Recuperação interna", "7-12", "Backlog com parceiros especializados",
            "13-24", "Bloqueio e controle", "25+", "Baixa definitiva");
    public static final Map<String, String> FASE_MESES = mapa("0-6", "0 a 6 meses", "7-12", "7 a 12 meses", "13-24", "13 a 24 meses",
            "25+", "25 meses ou mais");
    public static final Map<String, String> TIPO = mapa("INADIMPLENTE", "Involuntária", "ADIMPLENTE", "Voluntária");
    public static final Map<String, String> TIPO_SUB = mapa("INADIMPLENTE", "cliente inadimplente", "ADIMPLENTE", "cliente adimplente");
    public static final Map<String, String> AGENDAMENTO = mapa("SURPRESA", "Visita surpresa", "AGENDADO", "Visita agendada");
    public static final Map<String, String> AGENDAMENTO_SUB = mapa("SURPRESA", "sem agendamento");
    public static final Map<String, String> RESULTADO = mapa("CLIENTE AUSENTE", "Cliente ausente",
            "DADOS DO ENDERECO INSUFICIENTE/ INCORRETOS", "Endereço insuficiente ou incorreto",
            "CLIENTE RECUSA ENTREGA DE EQUIPAMENTO", "Cliente recusa entregar", "NAO VISITADO", "Ainda não visitada",
            "MATERIAL COLETADO PELO TECNICO", "Coletado pelo técnico");
    public static final Map<String, String> EQUIPAMENTO = mapa("HGU", "Só HGU", "HGU_IPTV", "HGU e IPTV");
    public static final Map<Integer, String> TEMA = Map.of(1, "Auditoria das comunicações", 2, "Clusterização", 3, "Funeral das ordens");

    /** Ultimo resultado como a tela mostra. Sem resultado registrado conta como ainda nao visitada. */
    public static String resultado(String status) {
        if (status == null || status.isBlank()) return RESULTADO.get("NAO VISITADO");
        String r = RESULTADO.get(status);
        return r != null ? r : status.charAt(0) + status.substring(1).toLowerCase();
    }

    public static String tipo(String situacaoCliente) {
        return situacaoCliente == null ? "não informado" : TIPO.getOrDefault(situacaoCliente, situacaoCliente);
    }

    public static String fase(String faixa) { return faixa == null ? "sem fase" : FASE.getOrDefault(faixa, faixa); }

    private static final java.util.Set<String> MINUSCULAS = java.util.Set.of("de", "do", "da", "dos", "das", "e", "capital", "interior");
    private static final java.util.Set<String> SIGLAS = java.util.Set.of("PAP", "CD", "SAP", "OPL", "HGU", "IPTV");
    private static final Map<String, String> ACENTOS = Map.ofEntries(Map.entry("SAO", "São"), Map.entry("JOAO", "João"),
            Map.entry("UBERLANDIA", "Uberlândia"), Map.entry("BELEM", "Belém"), Map.entry("BRASILIA", "Brasília"),
            Map.entry("GOIANIA", "Goiânia"), Map.entry("VITORIA", "Vitória"), Map.entry("MACEIO", "Maceió"), Map.entry("CUIABA", "Cuiabá"),
            Map.entry("FLORIANOPOLIS", "Florianópolis"), Map.entry("RIBEIRAO", "Ribeirão"), Map.entry("NITEROI", "Niterói"),
            Map.entry("JUNDIAI", "Jundiaí"), Map.entry("TAUBATE", "Taubaté"), Map.entry("MARINGA", "Maringá"), Map.entry("PARANA", "Paraná"),
            Map.entry("CEARA", "Ceará"), Map.entry("PIAUI", "Piauí"), Map.entry("MARANHAO", "Maranhão"), Map.entry("AMAPA", "Amapá"));

    /**
     * Nome proprio para a tela, a partir do texto em maiusculas da base: "MOTTU" vira "Mottu", "SAO PAULO" vira "São Paulo",
     * "CORREIOS PAP" vira "Correios PAP"; sigla sem vogal fica como veio ("RL", "CSS"). O cluster perde o prefixo da UF.
     */
    public static String nome(String s) {
        if (s == null || s.isBlank()) return s;
        String t = s.trim().replaceFirst("^\\([A-Z]{2}\\)\\s*", "");
        var partes = new java.util.ArrayList<String>();
        for (String w : t.split("\\s+")) {
            String up = w.toUpperCase(java.util.Locale.ROOT);
            String low = w.toLowerCase(java.util.Locale.forLanguageTag("pt-BR"));
            boolean sigla = SIGLAS.contains(up) || (w.length() <= 4 && up.equals(w) && up.chars().noneMatch(ch -> "AEIOUÁÉÍÓÚÃÕÂÊÔ".indexOf(ch) >= 0));
            if (sigla) partes.add(up);
            else if (!partes.isEmpty() && MINUSCULAS.contains(low)) partes.add(low);
            else if (ACENTOS.containsKey(up)) partes.add(ACENTOS.get(up));
            else partes.add(low.isEmpty() ? low : Character.toUpperCase(low.charAt(0)) + low.substring(1));
        }
        return String.join(" ", partes);
    }

    private static Map<String, String> mapa(String... kv) {
        Map<String, String> m = new LinkedHashMap<>();
        for (int i = 0; i < kv.length; i += 2) m.put(kv[i], kv[i + 1]);
        return java.util.Collections.unmodifiableMap(m);
    }
}
