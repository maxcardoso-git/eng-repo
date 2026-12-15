import { describe, expect, it } from "vitest";
import { corpoDaResposta } from "../componentes/CartaoPergunta";
import { completarRascunho } from "../componentes/Composer";
import { corpoDaEntrada, entradaDoRascunho } from "../componentes/FormEntrada";
import { corpoDoPedido, pedidoDoRascunho } from "../componentes/FormPedido";
import type { ArquivoEnviado, Proposta } from "../tipos";
import { campo } from "./apoio";

describe("resposta à pergunta", () => {
  it("número vira número, vazio não vai, fonte vai por arquivo_id", () => {
    const campos = [
      campo({ nome: "valor", tipo: "numero" }),
      campo({ nome: "base", tipo: "texto" }),
      campo({ nome: "observacao", tipo: "texto_longo" }),
      campo({ nome: "fontes", tipo: "fontes" }),
    ];
    const arquivo = { id: "a1", nome_arquivo: "aditivo.pdf" } as ArquivoEnviado;
    expect(
      corpoDaResposta(campos, {
        valor: "56.400,00",
        base: "análoga",
        observacao: "",
        fontes: [{ arquivo, precedencia: "Contrato", origem: "enviado por Mariana Costa pela web" }],
      }),
    ).toEqual({
      valor: 56400,
      base: "análoga",
      fontes: [
        { arquivo_id: "a1", nome: "aditivo.pdf", precedencia: "Contrato", origem: "enviado por Mariana Costa pela web" },
      ],
    });
  });
});

const RASCUNHO_ENTRADA = {
  projeto: "portal-de-fornecedores",
  nome_projeto: "Portal de Fornecedores",
  gp: "Ana Souza",
  pedido: "Assumir o portal.",
  solicitante: "Jorge Prado",
  fontes: [{ arquivo_id: "a1", nome: "Contrato 045/2026", precedencia: "Contrato", origem: "web", data_documento: null }],
  fontes_ilegiveis: [
    { arquivo_id: "a2", nome: "ata.png", precedencia: null, origem: "web", motivo: "imagem", sustenta: null },
  ],
  fontes_declaradas: [],
  marco_proposto: null,
  revisor_independente: null,
  prazo_lacunas: "2026-12-04",
  classificacao: "Confidencial — cliente",
};

describe("entrada", () => {
  it("o rascunho volta ao corpo com as fontes por arquivo e opcionais em null", () => {
    const f = entradaDoRascunho(RASCUNHO_ENTRADA);
    f.ilegiveis[0] = { ...f.ilegiveis[0]!, precedencia: "Ata assinada", sustenta: "a passagem de bastão" };
    const corpo = corpoDaEntrada(f);
    expect(corpo.fontes).toEqual([
      { arquivo_id: "a1", nome: "Contrato 045/2026", precedencia: "Contrato", origem: "web", data_documento: null },
    ]);
    expect(corpo.fontes_ilegiveis).toEqual([
      { arquivo_id: "a2", nome: "ata.png", precedencia: "Ata assinada", origem: "web", sustenta: "a passagem de bastão", dono: null },
    ]);
    expect(corpo.revisor_independente).toBeNull();
    expect(corpo.marco_proposto).toBeNull();
    expect(corpo.prazo_lacunas).toBe("2026-12-04");
  });

  it("o formulário sem triagem leva o texto e os arquivos que a pessoa já deu", () => {
    const vazio: Proposta = {
      gatilho: null,
      rito: "entrada",
      motivo: "",
      entrada: { ...RASCUNHO_ENTRADA, pedido: null, fontes: [], fontes_ilegiveis: [] },
      faltando: [],
    };
    const arquivos = [
      { id: "a1", nome_arquivo: "contrato.pdf", legivel: true, motivo: null },
      { id: "a2", nome_arquivo: "scan.png", legivel: false, motivo: "imagem sem texto" },
    ] as ArquivoEnviado[];
    const p = completarRascunho(vazio, "  Assumir o portal. ", arquivos, "Mariana Costa");
    expect(p.entrada?.pedido).toBe("Assumir o portal.");
    expect(p.entrada?.fontes).toEqual([
      { arquivo_id: "a1", nome: "contrato.pdf", precedencia: null, origem: "enviado por Mariana Costa pela web", data_documento: null },
    ]);
    expect((p.entrada?.fontes_ilegiveis as { motivo: string }[])[0]?.motivo).toBe("imagem sem texto");
  });
});

describe("pedido fora da base", () => {
  const rascunho = {
    projeto: "portal-cliente",
    pedido: "Incluir exportação.",
    solicitante: "Paula Reis",
    contexto: {
      gp: "Ana Souza",
      alcada: null,
      eap: "PLA-001 v1",
      registro_riscos: "RIS-001 v1",
      linha_de_base_custos: "CUS-001 v1",
      fonte_medicao: "CTR-001 v1",
      medicao: { vp: null, va: null, cr: null, ont: null },
      serie_idc: [],
      vp_restante_periodo: null,
      comprometido_periodo: null,
      contingencia_disponivel_com_dono: 0,
      classificacao: "Confidencial — cliente",
    },
    estimativa: null,
  };

  it("número que não se lê volta como problema, não como zero", () => {
    const f = { ...pedidoDoRascunho(rascunho), alcada: "CCB", vp: "1.000.000", va: "abc", serie_idc: "0,9; x" };
    const { problemas } = corpoDoPedido("portal-cliente", f);
    expect(problemas).toContain('VA: "abc" não é um número');
    expect(problemas.some((p) => p.startsWith("série do IDC"))).toBe(true);
  });

  it("monta o contexto com números e deixa a estimativa para o rito perguntar", () => {
    const f = {
      ...pedidoDoRascunho(rascunho),
      alcada: "CCB — ata 3",
      vp: "1.200.000,00",
      va: "1.100.000,00",
      cr: "1.250.000,00",
      ont: "4.800.000,00",
      serie_idc: "0,95; 0,91; 0,88",
      vp_restante_periodo: "300.000,00",
      comprometido_periodo: "120.000,00",
      contingencia: "",
    };
    const { corpo, problemas } = corpoDoPedido("portal-cliente", f);
    expect(problemas).toEqual([]);
    expect(corpo.estimativa).toBeNull();
    expect(corpo.contexto).toMatchObject({
      alcada: "CCB — ata 3",
      eap: "PLA-001 v1",
      medicao: { vp: 1200000, va: 1100000, cr: 1250000, ont: 4800000 },
      serie_idc: [0.95, 0.91, 0.88],
      contingencia_disponivel_com_dono: 0,
      plano_de_recuperacao: null,
    });
  });

  it("estimativa parcial vai como está, para o rito apontar o que falta", () => {
    const f = { ...pedidoDoRascunho(rascunho), est_valor: "56.400,00" };
    expect(corpoDoPedido("portal-cliente", f).corpo.estimativa).toEqual({ valor: 56400, base: "", quem: "" });
  });
});
