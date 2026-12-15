import { describe, expect, it } from "vitest";
import { paraApi } from "../busca/consulta";

describe("consulta da busca", () => {
  it("leva o endereço para a API: listas repetem o parâmetro, vazio não vai", () => {
    const p = new URLSearchParams(paraApi(new URLSearchParams("q=migra%C3%A7%C3%A3o&farol=vermelho,amarelo&fase=pendente&tema=&ordem=nome")));
    expect(p.get("q")).toBe("migração");
    expect(p.getAll("farol")).toEqual(["vermelho", "amarelo"]);
    expect(p.getAll("fase")).toEqual(["pendente"]);
    expect(p.has("tema")).toBe(false);
    expect(p.get("ordem")).toBe("nome");
  });

  it("papel sem pessoa não vai; com pessoa, vai", () => {
    expect(new URLSearchParams(paraApi(new URLSearchParams("papel=gerente"))).has("papel")).toBe(false);
    const p = new URLSearchParams(paraApi(new URLSearchParams("pessoa=J%C3%BAlia&papel=gerente")));
    expect(p.get("papel")).toBe("gerente");
  });

  it("orçamento em pt-BR vira número; o que não é número fica de fora", () => {
    const p = new URLSearchParams(paraApi(new URLSearchParams("ont_min=1.000.000&ont_max=abc")));
    expect(p.get("ont_min")).toBe("1000000");
    expect(p.has("ont_max")).toBe(false);
  });
});
