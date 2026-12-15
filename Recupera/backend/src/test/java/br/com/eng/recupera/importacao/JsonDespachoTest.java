package br.com.eng.recupera.importacao;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

class JsonDespachoTest {
    // trecho no formato real (aspas simples, True/None), sem dado pessoal
    private static final String BRUTO = "{'results': 'OK', 'error': None, 'payload': {'pedido': {'itens': [{'produtos': [{'descricao': 'RTF8225VW-SV', "
            + "'preco': 0.0, 'numeroDeSerie': '44896D707F51', 'tipoProduto': 'HGU'}], 'frete': {'transportadora': {'id': '98', 'nome': 'EU ENTREGO', "
            + "'nomeServico': 'Coleta Normal', 'prazoDiasUteis': 7, 'motivoDevolucao': 'Inadimplente'}, 'destinatario': {'nome': 'X', 'id': '1'}}}], "
            + "'infosAdicionais': {'cluster': '(BA) SALVADOR', 'portabilidade': True, 'segmentoCliente': '', 'adimplente': False}}}}";

    @Test
    void extraiCamposSemDadoPessoal() {
        JsonDespacho j = JsonDespacho.de(BRUTO);
        assertNotNull(j);
        assertEquals("OK", j.resultado());
        assertEquals("98", j.codigoOpl());
        assertEquals("EU ENTREGO", j.nomeOpl());
        assertEquals("44896D707F51", j.numeroSerie());
        assertEquals("RTF8225VW-SV", j.modelo());
        assertEquals("HGU", j.tipoProduto());
        assertEquals(7, j.prazoDiasUteis());
        assertEquals("Inadimplente", j.motivoDevolucao());
        assertEquals(Boolean.TRUE, j.portabilidade());
        assertEquals(Boolean.FALSE, j.adimplente());
        assertNull(j.segmentoCliente());
    }

    @Test
    void erroDeDespacho() {
        JsonDespacho j = JsonDespacho.de("{'results': 'ERR', 'error': 'Objeto com código de rastreio X já existe', 'payload': None, 'tenant': 'Toutbox'}");
        assertEquals("ERR", j.resultado());
        assertTrue(j.erro().startsWith("Objeto"));
    }

    @Test
    void nuloParaVazio() {
        assertNull(JsonDespacho.de("NULL"));
        assertNull(JsonDespacho.de(null));
    }
}
