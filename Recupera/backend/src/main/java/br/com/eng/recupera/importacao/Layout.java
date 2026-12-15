package br.com.eng.recupera.importacao;

import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;

/**
 * Cabecalho esperado de cada arquivo, como a Vivo entrega (docs/02 e docs/08). A tela Dados confere o cabecalho do
 * arquivo enviado contra esta lista antes de gravar: coluna faltando ou sobrando, a carga nao comeca.
 */
public enum Layout {
    ORDEM("Base por ordem", "BI", List.of(
            "ORDEM DESCONEXÃO", "DATA_DESCONEXAO", "DATA_ENVIO_MOTOR", "DATA_ENVIO", "DATA_COLETA", "DATA_DESPACHO", "DATA_DEVOLUCAO_CD",
            "ANOMES_DEVOLUCAO", "ANOMES_COLETA", "CLUSTER", "SITUACAO_CLIENTE", "ORIGEM_DESCONEXAO", "TIPO_VISITA", "STATUS_RETENCAO",
            "DATA_RETENCAO_AGENDAMENTO", "TIPO_RETENCAO", "CANAL_RETENCAO", "STATUS_COLETA", "STATUS_VISITA", "STATUS_ULTIMA_VISITA",
            "PARCEIRO_INICIAL", "PARCEIRO_FINAL", "PARCEIRO_COLETA", "TMA", "RETIDO_CORREIOS_LOJA", "TIPO_MATERIAL", "STATUS_ATEMPORAL",
            "STATUS_COLETA_PADRAO", "DT_ULT_OCORRENCIA", "SITUACAO_AGENDAMENTO", "STATUS_VISITA_PADRAO", "DT_ULT_OCORRENCIA_VIS",
            "COLETADO", "EMPRESA_AGENDADORA", "QTD_MATERIAL", "TELEFONE_CELULAR", "RUA", "NUMERO", "COMPLEMENTO", "BAIRRO", "BLOCO",
            "CIDADE", "UF", "CEP", "REGIONAL", "ZONA", "VISITADO", "DATA_VISITA", "AGENDA_CUMPRIDA", "DATA_ULT_DESP",
            "SITUACAO_AGENDAMENTO_ULT_DESP", "DATA_VIS1", "EMPRESA_VIS1", "STATUS_COLETA_VIS1", "DATA_VIS2", "EMPRESA_VIS2",
            "STATUS_COLETA_VIS2", "DATA_VIS3", "EMPRESA_VIS3", "STATUS_COLETA_VIS3", "DATA_VIS_M3", "EMPRESA_VIS_M3",
            "STATUS_COLETA_VIS_M3", "AGING_DESCONEXAO_ENVIO_MOTOR", "AGING_ENVIO_MOTOR_DESPACHO", "AGING_DESPACHO_VIS1",
            "AGING_VIS1_VIS2", "AGING_VIS2_VIS3", "AGING_VIS3_ULT_VIS", "AGING_DESPACHO_COLETA", "AGING_DATA_VIS1_COLETA",
            "AGING_COLETA_DEVOLUCAO_CD", "AGING_DESCONEXAO_DESPACHO", "AGING_DESPACHO_VIS2", "AGING_DESPACHO_VIS3", "DETALHE_RETIDO",
            "QTDE_CONTATO_CLIENTE", "STATUS_ALOCACAO", "STATUS_REALOCACAO", "DATA_AGENDADA_DEMANDA", "TIPO_LOGIN",
            "COBERTURA_PAP_DESPACHADO", "QTDE_VISITA", "QTDE_TOT_VISITA", "ORDEM_AGENDAVEL", "QTDE_WIFI6", "QTDE_IPTV", "QTDE_IPTV4",
            "QTDE_HGU", "QTDE_NI", "QTDE_EQUIP", "PRAZO_CUMPRIDO", "SLA_VISITA", "SAFRA", "PARCEIRO_ULT_AGENDAMENTO",
            "DATA_ULT_AGENDAMENTO", "FLAG_AGENDADO_DEMANDA")),

    EVENTOS("Eventos", "EVENTO", List.of(
            "ID", "MACROETAPA", "TIPO_ORDEM", "ORDEM", "DATA_EVENTO", "EVENTO", "STATUS", "AGENTE", "ORIGEM", "ANOMES", "DATA_INPUT",
            "DATA_CADASTRO", "RETORNO_IOP_COMPLETO", "TIPO_DESPACHO", "DATA_CADASTRO_COMPUTED_DATE", "DATA_CADASTRO_DATE")),

    AURA("Aura", "AURA", List.of(
            "telefone recebido", "telefone válido", "status", "Data de envio", "phone", "status_cliente", "nome", "logradouro",
            "numero", "complemento", "bairro", "cidade", "cep", "estado", "opcao_1", "opcao_2", "opcao_3", "opcao_4", "opcao_5",
            "opcao_6", "empresa", "ordem", "veio_silencio", "data_selecionada", "novo_logradouro", "novo_numero",
            "novo_complemento", "novo_bairro", "novo_cidade", "novo_estado", "novo_cep", "ponto_referencia", "inadimplente",
            "email", "email_alterado", "dest_nome", "dest_logradouro", "dest_numero", "dest_bairro", "dest_cidade", "dest_estado",
            "dest_cep", "dest_email", "codigo_postagem", "erro_validacao")),

    CERCA("Cerca eletrônica", "CERCA", List.of(
            "Número Pedido", "Código Rastreio", "Transportadora", "ID Transportadora", "Tipo Pedido", "Pedido Marketplace",
            "Pedido ERP", "Última Ocorrência", "Data Ocorrência", "Hora Ocorrência", "Latitude Ocorrência",
            "Longitude Ocorrência", "Latitude Destino", "Longitude Destino", "Distância (metros)", "Raio Configurado (metros)",
            "Status", "Foi Insucesso", "Endereço Completo", "Data Processamento", "Hora Processamento"));

    private final String rotulo;
    private final String tipoCarga;
    private final List<String> colunas;

    Layout(String rotulo, String tipoCarga, List<String> colunas) {
        this.rotulo = rotulo; this.tipoCarga = tipoCarga; this.colunas = colunas;
    }

    public String rotulo() { return rotulo; }
    /** Valor gravado em carga.tipo. */
    public String tipoCarga() { return tipoCarga; }
    public List<String> colunas() { return colunas; }
    /** Segmento da URL: ordem, eventos, aura, cerca. */
    public String caminho() { return name().toLowerCase(); }

    public String tabelaRaw() {
        return switch (this) { case ORDEM -> "raw_bi"; case EVENTOS -> "raw_evento"; case AURA -> "raw_aura"; case CERCA -> "raw_cerca"; };
    }

    /**
     * Colunas com dado pessoal (ou que podem conter): a aplicacao conta o preenchimento, mas nunca devolve os valores
     * pela API. Inclui o JSON de despacho e as coordenadas da casa do cliente.
     */
    public boolean pessoal(String coluna) {
        return switch (this) {
            case ORDEM -> List.of("TELEFONE_CELULAR", "RUA", "NUMERO", "COMPLEMENTO", "BAIRRO", "BLOCO", "CEP").contains(coluna);
            case EVENTOS -> coluna.equals("RETORNO_IOP_COMPLETO");
            case AURA -> coluna.startsWith("novo_") || coluna.startsWith("dest_") || List.of("telefone recebido", "telefone válido",
                    "phone", "nome", "logradouro", "numero", "complemento", "bairro", "cep", "ponto_referencia", "email").contains(coluna);
            case CERCA -> coluna.startsWith("Latitude") || coluna.startsWith("Longitude") || coluna.equals("Endereço Completo");
        };
    }

    public static Layout de(String tipo) {
        return switch (tipo == null ? "" : tipo.toLowerCase()) {
            case "ordem" -> ORDEM;
            case "eventos" -> EVENTOS;
            case "aura" -> AURA;
            case "cerca" -> CERCA;
            default -> throw new IllegalArgumentException("Tipo de arquivo desconhecido: " + tipo);
        };
    }

    public static Layout doTipoCarga(String tipoCarga) {
        for (Layout l : values()) if (l.tipoCarga.equals(tipoCarga)) return l;
        return null;
    }

    public record Divergencia(List<String> faltando, List<String> sobrando) {
        public boolean vazia() { return faltando.isEmpty() && sobrando.isEmpty(); }
    }

    /** Compara o cabecalho recebido com o layout. A comparacao e exata: e a primeira ferramenta de diagnostico da base real. */
    public Divergencia conferir(List<String> cabecalho) {
        Set<String> recebido = new LinkedHashSet<>(cabecalho);
        List<String> faltando = new ArrayList<>();
        for (String c : colunas) if (!recebido.contains(c)) faltando.add(c);
        List<String> sobrando = new ArrayList<>();
        for (String c : recebido) if (!colunas.contains(c)) sobrando.add(c);
        return new Divergencia(faltando, sobrando);
    }
}
