import { describe, expect, it } from "vitest";
import { diffLinhas, linhasDoPatch, recortar } from "../admin/diff";
import { dispor, duracao } from "../admin/disposicao";
import type { CaminhoDoRito, GrafoDoRito } from "../tipos";

describe("diff de linhas", () => {
  it("marca o que saiu, o que entrou e o que ficou", () => {
    const d = diffLinhas("a\nb\nc\nd", "a\nB\nc\nd\ne");
    expect(d.filter((l) => l.tipo === "menos").map((l) => l.texto)).toEqual(["b"]);
    expect(d.filter((l) => l.tipo === "mais").map((l) => l.texto)).toEqual(["B", "e"]);
    expect(d.filter((l) => l.tipo === "igual").map((l) => l.texto)).toEqual(["a", "c", "d"]);
  });

  it("recorta o que não mudou, deixando contexto em volta", () => {
    const antes = Array.from({ length: 40 }, (_, i) => `linha ${i}`).join("\n");
    const depois = antes.replace("linha 20", "linha vinte");
    const r = recortar(diffLinhas(antes, depois), 2);
    expect(r[0]).toEqual({ tipo: "trecho", texto: "… 18 linhas iguais" });
    expect(r.filter((l) => l.tipo !== "trecho")).toHaveLength(6);
    expect(r.at(-1)).toEqual({ tipo: "trecho", texto: "… 17 linhas iguais" });
  });

  it("lê o patch do servidor sem os cabeçalhos do git", () => {
    const patch = "diff --git a/x b/x\n--- a/x\n+++ b/x\n@@ -1,2 +1,2 @@\n a\n-b\n+B\n";
    expect(linhasDoPatch(patch).map((l) => l.tipo)).toEqual(["trecho", "igual", "menos", "mais"]);
  });
});

const GRAFO: GrafoDoRito = {
  tipo: "pedido",
  nome: "Pedido fora da base",
  nos: [
    { id: "__start__", tipo: "inicio" },
    { id: "ler_pedido", tipo: "ia", agentes: ["prumo-orquestrador"], autores: [], resumo: "" },
    { id: "decidir", tipo: "pausa", agentes: [], autores: [], resumo: "" },
    { id: "registrar_decisao", tipo: "codigo", agentes: [], autores: [], resumo: "" },
    { id: "__end__", tipo: "fim" },
  ],
  arestas: [
    { origem: "__start__", destino: "ler_pedido", condicional: false },
    { origem: "ler_pedido", destino: "decidir", condicional: false },
    { origem: "decidir", destino: "decidir", condicional: true },
    { origem: "decidir", destino: "registrar_decisao", condicional: true },
    { origem: "registrar_decisao", destino: "__end__", condicional: false },
  ],
};

describe("disposição do grafo", () => {
  it("põe os passos de cima para baixo e desenha o laço à parte", () => {
    const { nos, arestas } = dispor(GRAFO);
    const y = Object.fromEntries(nos.map((n) => [n.id, n.position.y]));
    expect(y.__start__).toBeLessThan(y.ler_pedido);
    expect(y.ler_pedido).toBeLessThan(y.decidir);
    expect(y.decidir).toBeLessThan(y.registrar_decisao);
    expect(arestas.find((a) => a.source === "decidir" && a.target === "decidir")?.type).toBe("laco");
    expect(arestas.find((a) => a.source === "ler_pedido")?.type).toBe("rota");
    expect(arestas.find((a) => a.target === "registrar_decisao")?.className).toContain("ligacao-condicional");
    expect(nos.every((n) => n.data.situacao === null)).toBe(true);
  });

  it("acende o caminho de um rito real: passou, está aqui, ainda não chegou", () => {
    const caminho: CaminhoDoRito = {
      rito: "r1",
      tipo: "pedido",
      projeto: "p",
      estado: "aguardando",
      visitas: [{ no: "ler_pedido", inicio: "2026-12-12T10:00:00Z", fim: "2026-12-12T10:00:18Z", segundos: 18 }],
      atual: ["decidir"],
      chamadas: { ler_pedido: { agente: "prumo-orquestrador", modelo: "m", tentativas: 2, recusas: 1 } },
    };
    const { nos, arestas } = dispor(GRAFO, caminho);
    const s = Object.fromEntries(nos.map((n) => [n.id, n.data]));
    expect(s.ler_pedido.situacao).toBe("visitado");
    expect(s.ler_pedido.segundos).toBe(18);
    expect(s.ler_pedido.tentativas).toBe(2);
    expect(s.decidir.situacao).toBe("atual");
    expect(s.registrar_decisao.situacao).toBe("fora");
    expect(arestas.find((a) => a.source === "ler_pedido" && a.target === "decidir")?.className).toContain("ligacao-percorrida");
  });

  it("escreve a duração como gente lê", () => {
    expect(duracao(null)).toBe("");
    expect(duracao(18.4)).toBe("18 s");
    expect(duracao(150)).toBe("3 min");
    expect(duracao(3 * 3600 + 5 * 60)).toBe("3 h 05");
  });
});
