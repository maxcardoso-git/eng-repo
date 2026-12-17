package br.com.eng.recupera.lote;

import java.util.Arrays;
import java.util.Optional;

/**
 * Destinos simulados (docs/15, secao 8), na ordem das abas. Sao caixas de entrada dentro do proprio portal: nao ha
 * ligacao com sistema nenhum (CLAUDE.md, regra 2). "acompanha": o que vai junto com cada ordem no envio.
 */
public enum Destino {
    AURA("Aura", "o histórico de contatos de cada uma"),
    TORRE("Torre", "o motivo de cada uma"),
    SAP("SAP", "as evidências de cada uma"),
    MOTOR("Motor de alocação", "as tentativas e o parceiro de cada uma"),
    GESTAO_PARCEIROS("Gestão de parceiros", "as ocorrências de cada uma");

    public final String rotulo;
    public final String acompanha;

    Destino(String rotulo, String acompanha) { this.rotulo = rotulo; this.acompanha = acompanha; }

    public static Optional<Destino> de(String codigo) {
        return Arrays.stream(values()).filter(d -> d.name().equals(codigo)).findFirst();
    }
}
