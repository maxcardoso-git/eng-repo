import type { Farol, LimiaresPainel, LinhaDeBase, MedicaoPainel, ProjetoPainel } from "../tipos";
import { diaDoAno } from "./formato";

export type Fase = "pendente" | "G0" | "GA" | "G4" | "sem";

export interface Filtros {
  de: string | null; // data de corte mínima (ISO)
  ate: string | null; // data de corte máxima (ISO)
  projetos: string[];
  farois: Farol[];
  gerente: string | null;
  solicitante: string | null;
  fases: Fase[];
}

export const SEM_FILTRO: Filtros = { de: null, ate: null, projetos: [], farois: [], gerente: null, solicitante: null, fases: [] };

export type Periodo = "3m" | "6m" | "12m" | "tudo" | "personalizado";

/** Data inicial de um período relativo a hoje ("2026-12-12", "3m" → "2026-09-12"). */
export function inicioDoPeriodo(hoje: string, periodo: Periodo): string | null {
  const meses = { "3m": 3, "6m": 6, "12m": 12 }[periodo as "3m" | "6m" | "12m"];
  if (!meses) return null;
  const [a, m, d] = hoje.split("-").map(Number);
  const data = new Date(Date.UTC(a, m - 1 - meses, d));
  return data.toISOString().slice(0, 10);
}

export const ORDEM_DO_FAROL: Record<Farol, number> = { vermelho: 0, amarelo: 1, verde: 2, indicativo: 3, sem_dado: 4 };

function farolDoIndice(v: number | null, atencao: number, bloqueio: number): Farol {
  if (v === null) return "sem_dado";
  return v >= atencao ? "verde" : v >= bloqueio ? "amarelo" : "vermelho";
}

/** As medições do projeto dentro do período, da mais antiga à mais recente. */
export function noPeriodo(p: ProjetoPainel, f: Pick<Filtros, "de" | "ate">): MedicaoPainel[] {
  return p.medicoes.filter((m) => (!f.de || m.data_corte >= f.de) && (!f.ate || m.data_corte <= f.ate));
}

export interface ProjetoNoPeriodo extends ProjetoPainel {
  serie: MedicaoPainel[];
  ultima: MedicaoPainel | null;
  /** Farol pela última medição do período (o servidor dá o da última de todas). */
  farolDoPeriodo: { custo: Farol; prazo: Farol; geral: Farol };
}

/** O projeto visto pelo período escolhido: série, última medição e farol daquela medição — os
 * índices são os que o motor calculou; aqui só se compara com os limiares. */
export function noRecorte(p: ProjetoPainel, f: Pick<Filtros, "de" | "ate">, padrao: LimiaresPainel): ProjetoNoPeriodo {
  const lim = p.limiares ?? padrao; // calibrados no G1, quando houver
  const serie = noPeriodo(p, f);
  const ultima = serie.at(-1) ?? null;
  const i = ultima?.indicadores;
  let custo = farolDoIndice(i?.idc ?? null, lim.idc_atencao, lim.idc_bloqueio);
  if (i && i.maturidade === "indicativo" && custo !== "sem_dado") custo = "indicativo";
  const prazo = farolDoIndice(i?.idp ?? null, lim.idp_atencao, lim.idp_bloqueio);
  const geral = ORDEM_DO_FAROL[custo] <= ORDEM_DO_FAROL[prazo] ? custo : prazo;
  return { ...p, serie, ultima, farolDoPeriodo: { custo, prazo, geral } };
}

export const NOME_DA_FASE: Record<Fase, string> = { pendente: "Decisão pendente", G0: "G0", GA: "GA", G4: "Encerrado (G4)", sem: "Sem portão" };

export function faseDo(p: ProjetoPainel): Fase[] {
  const fases: Fase[] = [];
  if (p.decisao_pendente) fases.push("pendente");
  if (p.portao?.gate === "G0" || p.portao?.gate === "GA" || p.portao?.gate === "G4") fases.push(p.portao.gate);
  if (!p.portao) fases.push("sem");
  return fases;
}

/** Os filtros, todos juntos: o que sobra é o que todo gráfico, número e tabela mostra. */
export function filtrar(projetos: ProjetoPainel[], f: Filtros, lim: LimiaresPainel): ProjetoNoPeriodo[] {
  return projetos
    .map((p) => noRecorte(p, f, lim))
    .filter((p) => !f.projetos.length || f.projetos.includes(p.slug))
    .filter((p) => !f.farois.length || f.farois.includes(p.farolDoPeriodo.geral))
    .filter((p) => !f.gerente || p.gerente === f.gerente)
    .filter((p) => !f.solicitante || p.solicitantes.includes(f.solicitante))
    .filter((p) => !f.fases.length || faseDo(p).some((x) => f.fases.includes(x)));
}

export interface Consolidado {
  projetos: number;
  medidos: number;
  vp: number;
  va: number;
  cr: number;
  ont: number;
  idc: number | null;
  idp: number | null;
  vnt: number | null;
  farois: Record<Farol, number>;
  pendencias: { abertas: number; vencidas: number };
  decisoesPendentes: number;
}

/** O portfólio na última medição de cada projeto no período: somas e os índices das somas
 * (IDC = ΣVA / ΣCR, IDP = ΣVA / ΣVP), como o PMI consolida. */
export function consolidar(ps: ProjetoNoPeriodo[]): Consolidado {
  const com = ps.filter((p) => p.ultima);
  const soma = (k: "vp" | "va" | "cr" | "ont") => com.reduce((s, p) => s + (p.ultima?.[k] ?? 0), 0);
  const [vp, va, cr, ont] = [soma("vp"), soma("va"), soma("cr"), soma("ont")];
  const vnts = com.map((p) => p.ultima?.indicadores.vnt).filter((v): v is number => v !== null && v !== undefined);
  const farois: Record<Farol, number> = { vermelho: 0, amarelo: 0, verde: 0, indicativo: 0, sem_dado: 0 };
  for (const p of ps) farois[p.farolDoPeriodo.geral]++;
  return {
    projetos: ps.length,
    medidos: com.length,
    vp,
    va,
    cr,
    ont,
    idc: cr > 0 ? va / cr : null,
    idp: vp > 0 ? va / vp : null,
    vnt: vnts.length ? vnts.reduce((a, b) => a + b, 0) : null,
    farois,
    pendencias: {
      abertas: ps.reduce((s, p) => s + p.pendencias.abertas, 0),
      vencidas: ps.reduce((s, p) => s + p.pendencias.vencidas, 0),
    },
    decisoesPendentes: ps.filter((p) => p.decisao_pendente).length,
  };
}

/** Índice do portfólio em cada data de corte: para cada data, a última medição de cada projeto até
 * ela (quem ainda não mediu, não entra). Serve à linha do tempo e ao sparkline. */
export function seriePortfolio(ps: ProjetoNoPeriodo[]): { data: string; idc: number | null; idp: number | null; vnt: number | null }[] {
  const datas = [...new Set(ps.flatMap((p) => p.serie.map((m) => m.data_corte)))].sort();
  return datas.map((data) => {
    const ultimas = ps
      .map((p) => [...p.serie].reverse().find((m) => m.data_corte <= data))
      .filter((m): m is MedicaoPainel => !!m);
    const s = (k: "vp" | "va" | "cr") => ultimas.reduce((a, m) => a + m[k], 0);
    const vnts = ultimas.map((m) => m.indicadores.vnt).filter((v): v is number => v !== null);
    return {
      data,
      idc: s("cr") > 0 ? s("va") / s("cr") : null,
      idp: s("vp") > 0 ? s("va") / s("vp") : null,
      vnt: vnts.length ? vnts.reduce((a, b) => a + b, 0) : null,
    };
  });
}

/** Ordem natural das datas no eixo do tempo. */
export function porData(a: { data_corte: string }, b: { data_corte: string }): number {
  return diaDoAno(a.data_corte) - diaDoAno(b.data_corte);
}

/** A versão da linha de base que valia no dia: a de maior número entre as que já tinham começado. */
export function vigenteEm(linhas: LinhaDeBase[], dia: string): LinhaDeBase | null {
  return linhas.filter((x) => x.vigente_desde <= dia).reduce<LinhaDeBase | null>((a, x) => (!a || x.versao > a.versao ? x : a), null);
}
