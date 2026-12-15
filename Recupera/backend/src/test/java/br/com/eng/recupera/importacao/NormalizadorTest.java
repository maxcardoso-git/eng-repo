package br.com.eng.recupera.importacao;

import org.junit.jupiter.api.Test;

import java.time.LocalDate;

import static org.junit.jupiter.api.Assertions.*;

/** Um teste por regra de qualidade do dicionario (docs/02, secao D). */
class NormalizadorTest {

    @Test
    void nullComoTextoViraNulo() {
        assertNull(Normalizador.texto("NULL"));
        assertNull(Normalizador.texto("  "));
        assertEquals("x", Normalizador.texto(" x "));
    }

    @Test
    void chaveNormalizaAcentoCaixaEEspaco() {
        assertEquals("NAO AGENDADO - CONTATO NAO RESPONSIVO", Normalizador.chave("NÃO AGENDADO - CONTATO NÃO RESPONSIVO"));
        assertEquals("AGENDAMENTO", Normalizador.chave("Agendamento"));
        assertEquals("CLIENTE AUSENTE", Normalizador.chave("cliente   ausente"));
    }

    @Test
    void dataAceitaIsoBarraTimestampESerialExcel() {
        assertEquals(LocalDate.of(2026, 6, 23), Normalizador.data("2026-06-23"));
        assertEquals(LocalDate.of(2026, 6, 23), Normalizador.data("23/06/2026"));
        assertEquals(LocalDate.of(2026, 6, 30), Normalizador.data("2026-06-30 14:18:56.000"));
        assertEquals(LocalDate.of(2026, 1, 30), Normalizador.data("46052"));
        assertEquals(LocalDate.of(2026, 1, 30), Normalizador.data("46052.0"));
    }

    @Test
    void inversaoDiaMesCorrigidaQuandoEventoAntesDaDesconexao() {
        LocalDate desconexao = LocalDate.of(2026, 6, 23);
        // evento registrado como 07/01 (7 de janeiro) com input em 01/07: dia e mes trocados
        assertEquals(LocalDate.of(2026, 7, 1), Normalizador.corrigirDiaMes(LocalDate.of(2026, 1, 7), desconexao, LocalDate.of(2026, 7, 1)));
        // evento depois da desconexao: nada a corrigir
        assertNull(Normalizador.corrigirDiaMes(LocalDate.of(2026, 6, 30), desconexao, LocalDate.of(2026, 6, 30)));
        // dia > 12 nao pode ser mes: nao corrige
        assertNull(Normalizador.corrigirDiaMes(LocalDate.of(2026, 1, 25), desconexao, null));
    }

    @Test
    void coordenadaSemPontoDecimalEZero() {
        assertEquals(-12.9933302, Normalizador.coordenada("-129933302"), 1e-7);
        assertNull(Normalizador.coordenada("0"));
        assertNull(Normalizador.coordenada("NULL"));
    }

    @Test
    void tipoDomicilioPorComplementoEBloco() {
        assertEquals("APARTAMENTO", Normalizador.tipoDomicilio("AP 206 AND 2", null));
        assertEquals("APARTAMENTO", Normalizador.tipoDomicilio(null, "BLOCO 2"));
        assertEquals("CASA", Normalizador.tipoDomicilio("CS  CASA A", null));
        assertEquals("INDEFINIDO", Normalizador.tipoDomicilio("NULL", "NULL"));
    }

    @Test
    void categoriaEErroDeSistema() {
        assertEquals("JORNADA", Normalizador.categoria("AGENDAMENTO", "JORNADA AURA"));
        assertEquals("DESPACHO", Normalizador.categoria("Alocacao/Despacho", "Despacho para 81 - RL"));
        assertEquals("VISITA", Normalizador.categoria("Coleta", "Visita Realizada"));
        assertEquals("REAGENDAMENTO", Normalizador.categoria("REAGENDAMENTO", "ATUALIZAÇÃO DE AGENDA"));
        assertTrue(Normalizador.erroSistema("DESPACHO NAO PODE SER REALIZADO, ORDEM JA FOI DESPACHADA ANTERIORMENTE PARA O OPL", null));
        assertTrue(Normalizador.erroSistema("ERRO INTERNO NO PROCESSAMENTO", null));
        assertTrue(Normalizador.erroSistema("DESPACHO ACEITO", "ERR"));
        assertFalse(Normalizador.erroSistema("DESPACHO ACEITO, AGUARDANDO PROGRAMACAO DE VISITA", "OK"));
    }

    @Test
    void sucessoDaVisita() {
        assertTrue(Normalizador.sucesso("Coletado"));
        assertTrue(Normalizador.sucesso("Material coletado pelo técnico"));
        assertTrue(Normalizador.sucesso("Equipamento Entregue na Loja"));
        assertFalse(Normalizador.sucesso("Cliente Ausente"));
    }
}
