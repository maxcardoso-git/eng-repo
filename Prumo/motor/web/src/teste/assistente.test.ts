import { describe, expect, it } from "vitest";
import { lerEventos } from "../api";
import { aplicar, historico, pergunta, resposta, type MensagemConversa } from "../assistente/conversa";
import type { GraficoAssistente } from "../tipos";

const GRAFICO: GraficoAssistente = {
  id: "g1",
  tipo: "vnt_portfolio",
  titulo: "VNT por projeto",
  projeto: null,
  fontes: [["Painel", "/painel"]],
  dados: { itens: [{ projeto: "crm", nome: "CRM", vnt: 20000 }] },
};

describe("streaming do assistente", () => {
  it("separa eventos completos e guarda o que chegou pela metade", () => {
    const { eventos, resto } = lerEventos('data: {"tipo":"texto","texto":"Olá"}\n\ndata: {"tipo":"tex');
    expect(eventos).toEqual([{ tipo: "texto", texto: "Olá" }]);
    expect(resto).toBe('data: {"tipo":"tex');
    expect(lerEventos(resto + 'to","texto":" mundo"}\n\n').eventos).toEqual([{ tipo: "texto", texto: " mundo" }]);
  });
});

describe("a resposta, evento a evento", () => {
  it("texto aos pedaços, gráfico no meio, fontes no fim", () => {
    let m = resposta("r1");
    m = aplicar(m, { tipo: "consulta", ferramenta: "portfolio", rotulo: "Lendo o painel do portfólio" });
    expect(m.estado).toBe("consultando");
    m = aplicar(m, { tipo: "grafico", grafico: GRAFICO });
    m = aplicar(m, { tipo: "texto", texto: "A VNT " });
    m = aplicar(m, { tipo: "texto", texto: "somada é −R$ 377 mil." });
    expect(m.blocos).toEqual([
      { tipo: "grafico", grafico: GRAFICO },
      { tipo: "texto", texto: "A VNT somada é −R$ 377 mil." },
    ]);
    expect(m.estado).toBe("escrevendo");
    m = aplicar(m, { tipo: "fim", fontes: [{ rotulo: "Painel", link: "/painel" }], sem_fonte: [] });
    expect(m.estado).toBe("pronto");
    expect(m.texto).toBe("A VNT somada é −R$ 377 mil.");
    expect(m.consultas).toEqual(["Lendo o painel do portfólio"]);
  });

  it("texto depois do gráfico abre outro bloco", () => {
    let m = aplicar(resposta("r"), { tipo: "texto", texto: "Antes." });
    m = aplicar(m, { tipo: "grafico", grafico: GRAFICO });
    m = aplicar(m, { tipo: "texto", texto: "Depois." });
    expect(m.blocos.map((b) => b.tipo)).toEqual(["texto", "grafico", "texto"]);
  });

  it("erro fica na resposta", () => {
    const m = aplicar(resposta("r"), { tipo: "erro", mensagem: "a IA não respondeu agora" });
    expect(m.estado).toBe("erro");
    expect(m.erro).toBe("a IA não respondeu agora");
  });
});

describe("histórico que volta para a API", () => {
  const pronta = (id: string, texto: string): MensagemConversa => ({ ...resposta(id), texto, estado: "pronto" });

  it("só as trocas que terminaram, e a pergunta nova no fim", () => {
    const msgs = [
      pergunta("1", "Como está o CRM?"),
      pronta("2", "No verde."),
      pergunta("3", "E o ERP?"),
      { ...resposta("4"), estado: "erro" as const },
      pergunta("5", "E o portal?"),
      { ...resposta("6"), estado: "parado" as const, texto: "Meio" },
    ];
    expect(historico(msgs, "E os riscos?")).toEqual([
      { papel: "usuario", texto: "Como está o CRM?" },
      { papel: "assistente", texto: "No verde." },
      { papel: "usuario", texto: "E os riscos?" },
    ]);
  });

  it("guarda só as últimas dez trocas", () => {
    const msgs = Array.from({ length: 12 }, (_, k) => [pergunta(`p${k}`, `pergunta ${k}`), pronta(`r${k}`, `resposta ${k}`)]).flat();
    const h = historico(msgs, "nova");
    expect(h).toHaveLength(21);
    expect(h[0]).toEqual({ papel: "usuario", texto: "pergunta 2" });
  });
});
