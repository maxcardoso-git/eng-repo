package br.com.eng.recupera.painel;

import java.util.Map;

/**
 * Recortes das telas de tema para a Lista de ordens (docs/15, secoes 5.2 a 5.4): quadro e linha da URL viram uma condicao
 * sobre "ordem o". Mesma regra do numero mostrado na tela, para a lista abrir com a mesma quantidade.
 */
public final class Recortes {
    private Recortes() {}

    static final String CONTATO = "exists (select 1 from contato_aura a where a.ordem_id = o.id)";
    static final String AGENDOU = "exists (select 1 from contato_aura a where a.ordem_id = o.id and a.status_cliente = 'AGENDADO')";
    static final String VISITA = "exists (select 1 from tentativa t where t.ordem_id = o.id and t.numero = 1 and t.fonte = 'BI')";
    static final String ANTES = "coalesce((select min(a.disparo_em)::date from contato_aura a where a.ordem_id = o.id)"
            + " < (select t.data::date from tentativa t where t.ordem_id = o.id and t.numero = 1 and t.fonte = 'BI'), false)";
    /** Passo seguinte ao insucesso da primeira visita, sobre as colunas p1, p2 e tem2 (tentativas 1 e 2). */
    static final String PASSO = """
        case when canal_retencao in ('LOJA', 'CORREIOS') then 'LOJA_CORREIOS'
             when tem2 and p2 is distinct from p1 then 'OUTRO_PARCEIRO' when tem2 then 'MESMO_PARCEIRO'
             when coalesce(canal_retencao, 'PAP') = 'PAP' then 'SEM_NOVA' else 'OUTRO' end""";

    /** {tema, destino, bloco, titulo, condicao}. Nulo se o quadro nao e de tema. */
    public static String[] de(String quadro, String linha) {
        if (quadro == null || linha == null) return null;
        String agendada = "o.situacao_agendamento = 'AGENDADO'", surpresa = "coalesce(o.situacao_agendamento, '') <> 'AGENDADO'";
        Map<String, String[]> m = switch (quadro) {
            case "etapa" -> Map.of(
                    "SEM_CONTATO", new String[]{"Sem nenhum contato", "not " + CONTATO},
                    "NAO_AGENDOU", new String[]{"Contatadas que não agendaram", CONTATO + " and not " + AGENDOU},
                    "SEM_VISITA", new String[]{"Ainda sem visita", "not " + VISITA},
                    "EM_ABERTO", new String[]{"Em aberto", "not o.coletado"});
            case "contato" -> Map.of(
                    "AGENDADA_COM", new String[]{"Agendada, com contato antes da visita", VISITA + " and " + agendada + " and " + ANTES},
                    "AGENDADA_SEM", new String[]{"Agendada, sem contato antes da visita", VISITA + " and " + agendada + " and not " + ANTES},
                    "SURPRESA_COM", new String[]{"Surpresa, com contato antes da visita", VISITA + " and " + surpresa + " and " + ANTES},
                    "SURPRESA_SEM", new String[]{"Surpresa, sem contato antes da visita", VISITA + " and " + surpresa + " and not " + ANTES});
            case "mudafase" -> Map.of(
                    "6", new String[]{"Saem da recuperação interna nos próximos 30 dias", "not o.coletado and o.idade_meses = 6"},
                    "12", new String[]{"Saem do backlog nos próximos 30 dias", "not o.coletado and o.idade_meses = 12"},
                    "24", new String[]{"Chegam à baixa definitiva nos próximos 30 dias", "not o.coletado and o.idade_meses = 24"});
            default -> Map.of();
        };
        var r = m.get(linha);
        if (r == null) return null;
        String tema = "mudafase".equals(quadro) ? "Funeral das ordens" : "Auditoria das comunicações";
        String destino = "mudafase".equals(quadro) ? "/f3" : "/f1";
        String bloco = switch (quadro) {
            case "etapa" -> "Por onde as ordens passaram";
            case "contato" -> "O contato chegou antes da visita?";
            default -> "Fases";
        };
        return new String[]{tema, destino, bloco, r[0], r[1]};
    }
}
