import { describe, expect, it } from "vitest";
import { consolidar, filtrar, inicioDoPeriodo, seriePortfolio, SEM_FILTRO, vigenteEm } from "../painel/consolidar";
import { indice, mesAno, pct, reais, reaisCheio, reaisDoEixo, ticks } from "../painel/formato";
import type { LimiaresPainel, LinhaDeBase, MedicaoPainel, ProjetoPainel } from "../tipos";

const LIM: LimiaresPainel = { idc_atencao: 0.95, idc_bloqueio: 0.9, idp_atencao: 0.95, idp_bloqueio: 0.9, va_minimo_idc: 0.15, periodos_sustentado: 3 };

function med(data_corte: string, vp: number, va: number, cr: number, ont: number): MedicaoPainel {
  const ent = ont / (va / cr);
  return {
    id: Math.random(),
    data_corte,
    vp,
    va,
    cr,
    ont,
    fonte: "CTL-001 v1",
    formula_ent: "DESEMPENHO_ATUAL",
    justificativa_ent: "desempenho estável",
    ept_bottom_up: null,
    observacao: null,
    registrado_por: "Ana",
    registrado_em: "2026-12-01T00:00:00Z",
    retifica: 0,
    base: null,
    va_entregas: null,
    indicadores: {
      vc: va - cr,
      vpr: va - vp,
      idc: va / cr,
      idp: va / vp,
      pct_va: va / ont,
      pct_vp: vp / ont,
      maturidade: va / ont >= 0.15 ? "gatilho válido" : "indicativo",
      ent,
      ent_formula: "ONT / IDC",
      ept: ent - cr,
      vnt: ont - ent,
      idpt: (ont - va) / (ont - cr),
    },
  };
}

function projeto(slug: string, medicoes: MedicaoPainel[], extra: Partial<ProjetoPainel> = {}): ProjetoPainel {
  return {
    slug,
    nome: slug,
    gerente: "Ana Souza",
    solicitantes: [],
    portao: null,
    decisao_pendente: false,
    ritos: 0,
    pedidos_fora_da_base: 0,
    pendencias: { abertas: 0, vencidas: 0 },
    farol: { custo: "sem_dado", prazo: "sem_dado", governanca: "verde", geral: "sem_dado" },
    idc_abaixo_do_bloqueio: 0,
    limiares: LIM,
    calibracao: null,
    declaracao_limiares: "Limiares: defaults do framework",
    cadencia_dias: 30,
    papeis: [],
    quorum_ccb: null,
    linha_de_base: null,
    linhas_de_base: [],
    marcos: [],
    entregas: { itens: [], valor_total: 0, va_reconhecido: 0, cobertura: null, estrita: false, aceitas: 0, verificadas_sem_aceite: 0 },
    riscos: {
      itens: [],
      matriz: [],
      altos_sem_resposta: [],
      sem_dono: [],
      materializados: [],
      reserva: { contingencia: null, consumida: 0, gerenciamento_usada: 0, saldo: null, consumo: null, avanco: null, folga_pp: null, esgotada: false, limite_pp: 0.15 },
      movimentos: [],
    },
    reserva_serie: [],
    medicoes,
    ...extra,
  };
}

const PORTAL = projeto("portal", [med("2026-09-30", 400_000, 352_000, 400_000, 2_000_000), med("2026-11-30", 800_000, 680_000, 790_000, 2_000_000)], {
  decisao_pendente: true,
  solicitantes: ["Paula Reis"],
});
const CRM = projeto("crm", [med("2026-11-30", 540_000, 532_000, 520_000, 900_000)], { gerente: "Rafael Moura", portao: { gate: "G0", escolha: "prosseguir", data: null } });
const SEM = projeto("sem", []);

describe("formato pt-BR", () => {
  it("escreve reais compactos e cheios, índices e meses", () => {
    expect(reais(2_323_529)).toBe("R$ 2,3 mi");
    expect(reais(-323_529)).toBe("−R$ 324 mil");
    expect(reais(120_000, true)).toBe("+R$ 120 mil");
    expect(reais(null)).toBe("—");
    expect(reaisCheio(1_234_567)).toBe("R$ 1.234.567");
    expect(indice(0.8608)).toBe("0,86");
    expect(pct(0.34)).toBe("34%");
    expect(mesAno("2026-11-30")).toBe("nov/26");
  });

  it("marca o eixo em passos redondos que cobrem o intervalo", () => {
    expect(ticks(0, 2_000_000, 4)).toEqual([0, 500_000, 1_000_000, 1_500_000, 2_000_000]);
    const t = ticks(0.83, 1.07, 4);
    expect(t[0]).toBeLessThanOrEqual(0.83);
    expect(t.at(-1)).toBeGreaterThanOrEqual(1.07);
  });
});

describe("filtros e consolidação do portfólio", () => {
  it("período relativo a hoje", () => {
    expect(inicioDoPeriodo("2026-12-12", "3m")).toBe("2026-09-12");
    expect(inicioDoPeriodo("2026-12-12", "tudo")).toBeNull();
  });

  it("farol pela última medição do período, comparando o índice do motor com os limiares", () => {
    const [p] = filtrar([PORTAL], { ...SEM_FILTRO, ate: "2026-10-01" }, LIM);
    expect(p.ultima?.data_corte).toBe("2026-09-30");
    expect(p.farolDoPeriodo.custo).toBe("vermelho"); // 0,88
    const [hoje] = filtrar([PORTAL], SEM_FILTRO, LIM);
    expect(hoje.farolDoPeriodo.geral).toBe("vermelho");
  });

  it("todos os filtros juntos escopam o mesmo recorte", () => {
    const todos = [PORTAL, CRM, SEM];
    expect(filtrar(todos, { ...SEM_FILTRO, farois: ["verde"] }, LIM).map((p) => p.slug)).toEqual(["crm"]);
    expect(filtrar(todos, { ...SEM_FILTRO, gerente: "Rafael Moura" }, LIM).map((p) => p.slug)).toEqual(["crm"]);
    expect(filtrar(todos, { ...SEM_FILTRO, solicitante: "Paula Reis" }, LIM).map((p) => p.slug)).toEqual(["portal"]);
    expect(filtrar(todos, { ...SEM_FILTRO, fases: ["pendente"] }, LIM).map((p) => p.slug)).toEqual(["portal"]);
    expect(filtrar(todos, { ...SEM_FILTRO, fases: ["G0"] }, LIM).map((p) => p.slug)).toEqual(["crm"]);
    expect(filtrar(todos, { ...SEM_FILTRO, farois: ["sem_dado"] }, LIM).map((p) => p.slug)).toEqual(["sem"]);
  });

  it("consolida como o PMI: índices das somas, não média dos índices", () => {
    const c = consolidar(filtrar([PORTAL, CRM, SEM], SEM_FILTRO, LIM));
    expect(c.projetos).toBe(3);
    expect(c.medidos).toBe(2);
    expect(c.idc).toBeCloseTo((680_000 + 532_000) / (790_000 + 520_000), 6);
    expect(c.idp).toBeCloseTo((680_000 + 532_000) / (800_000 + 540_000), 6);
    expect(c.farois.vermelho).toBe(1);
    expect(c.farois.verde).toBe(1);
    expect(c.decisoesPendentes).toBe(1);
  });

  it("linha do tempo do portfólio: em cada data, a última medição de cada projeto até ela", () => {
    const s = seriePortfolio(filtrar([PORTAL, CRM], SEM_FILTRO, LIM));
    expect(s.map((x) => x.data)).toEqual(["2026-09-30", "2026-11-30"]);
    expect(s[0].idc).toBeCloseTo(352_000 / 400_000, 6); // o CRM ainda não tinha medido
  });
});

describe("linha de base", () => {
  const versao = (n: number, desde: string, ont: number): LinhaDeBase => ({
    versao: n,
    ont,
    contingencia: null,
    vigente_desde: desde,
    fonte: `CUS-001 v${n}`,
    decisao: n > 1 ? "GOV-001 v1" : null,
    motivo: "linha de base aprovada",
    registrado_por: "Ana",
    registrado_em: "2026-12-01T00:00:00Z",
  });

  it("vale a versão de maior número entre as que já começaram na data", () => {
    const linhas = [versao(1, "2026-08-01", 2_000_000), versao(2, "2026-11-01", 2_350_000)];
    expect(vigenteEm(linhas, "2026-07-31")).toBeNull();
    expect(vigenteEm(linhas, "2026-10-31")?.versao).toBe(1);
    expect(vigenteEm(linhas, "2026-11-01")?.ont).toBe(2_350_000);
    expect(vigenteEm([], "2026-11-01")).toBeNull();
  });
});

describe("eixo em reais", () => {
  it("compacto quando dá; mais casas quando o compacto repetiria o rótulo", () => {
    expect([0, 500_000, 1_000_000].map(reaisDoEixo([0, 500_000, 1_000_000]))).toEqual(["R$ 0", "R$ 500 mil", "R$ 1 mi"]);
    const estreito = [1_500_000, 1_525_000, 1_550_000, 1_575_000, 1_600_000];
    const rotulos = estreito.map(reaisDoEixo(estreito));
    expect(new Set(rotulos).size).toBe(5);
    expect(rotulos[1]).toBe("R$ 1,525 mi");
  });
});
