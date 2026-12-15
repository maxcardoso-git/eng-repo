import { describe, expect, it } from "vitest";
import { dataCurta, idDaRef, numero, numeros, ouNulo } from "../util";

describe("numero", () => {
  it("lê o jeito brasileiro e o ponto decimal", () => {
    expect(numero("1.200.000,50")).toBe(1200000.5);
    expect(numero("R$ 56.400")).toBe(56400); // ponto com grupos de três é milhar
    expect(numero("1.200.000")).toBe(1200000);
    expect(numero("0.88")).toBe(0.88);
    expect(numero("1.5")).toBe(1.5);
    expect(numero("R$ 56.400,00")).toBe(56400);
    expect(numero("0,88")).toBe(0.88);
    expect(numero("1200")).toBe(1200);
  });
  it("vazio é null, não zero; lixo é NaN", () => {
    expect(numero("")).toBeNull();
    expect(numero("  ")).toBeNull();
    expect(numero("abc")).toBeNaN();
  });
  it("série separada por ponto e vírgula ou linha", () => {
    expect(numeros("0,95; 0,91\n0,88;")).toEqual([0.95, 0.91, 0.88]);
    expect(numeros("0,9; x").some(Number.isNaN)).toBe(true);
  });
});

describe("textos", () => {
  it("referência, data e opcional", () => {
    expect(idDaRef("INI-001 v2")).toBe("INI-001");
    expect(dataCurta("2026-07-15")).toBe("15/07/2026");
    expect(ouNulo("  ")).toBeNull();
    expect(ouNulo(" Ana ")).toBe("Ana");
  });
});

import { detalhe } from "../telas/TelaAuditoria";

describe("detalhe da auditoria", () => {
  it("encurta hash e mantém o resto", () => {
    expect(detalhe({ arquivo_id: "2b3d5d5645c64e3c8589fae3ebedb93e", legivel: true, gatilho: "Incidente" })).toBe(
      "arquivo_id: 2b3d5d5645… · legivel: true · gatilho: Incidente",
    );
  });
});
