/** Números do painel em pt-BR e as escalas dos gráficos. Tudo puro, para testar. */

const MENOS = "−"; // sinal de menos tipográfico, não hífen

const inteiro = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 0 });
const umaCasa = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 1 });
const duasCasas = new Intl.NumberFormat("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

/** R$ 2,3 mi · R$ 680 mil · R$ 950 — com sinal tipográfico quando negativo. */
export function reais(v: number | null | undefined, comSinal = false): string {
  if (v === null || v === undefined || Number.isNaN(v)) return "—";
  const a = Math.abs(v);
  const corpo = a >= 1e6 ? `R$ ${umaCasa.format(a / 1e6)} mi` : a >= 1e3 ? `R$ ${inteiro.format(a / 1e3)} mil` : `R$ ${inteiro.format(a)}`;
  if (v < 0) return `${MENOS}${corpo}`;
  return comSinal && v > 0 ? `+${corpo}` : corpo;
}

/** Rótulos do eixo em reais: o compacto ("R$ 1,5 mi"), com mais casas quando o compacto repetiria
 * o mesmo rótulo em marcas vizinhas (faixa estreita: 1,55 · 1,575 · 1,6 mi). */
export function reaisDoEixo(marcas: number[]): (v: number) => string {
  for (const casas of [1, 2, 3]) {
    const mi = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: casas });
    const f = (v: number) => {
      const a = Math.abs(v);
      const corpo = a >= 1e6 ? `R$ ${mi.format(a / 1e6)} mi` : a >= 1e3 ? `R$ ${new Intl.NumberFormat("pt-BR", { maximumFractionDigits: casas - 1 }).format(a / 1e3)} mil` : `R$ ${inteiro.format(a)}`;
      return v < 0 ? `${MENOS}${corpo}` : corpo;
    };
    const exato = marcas.every((v) => {
      const a = Math.abs(v);
      const escalaDoRotulo = a >= 1e6 ? 1e6 : a >= 1e3 ? 1e3 : 1;
      const decimais = a >= 1e6 ? casas : a >= 1e3 ? casas - 1 : 0;
      const n = (a / escalaDoRotulo) * 10 ** decimais;
      return Math.abs(n - Math.round(n)) < 1e-6;
    });
    if (exato && new Set(marcas.map(f)).size === marcas.length) return f;
  }
  return reaisCheio;
}

/** R$ 1.234.567 — o valor inteiro, para tabelas e tooltips. */
export function reaisCheio(v: number | null | undefined): string {
  if (v === null || v === undefined || Number.isNaN(v)) return "—";
  return `${v < 0 ? MENOS : ""}R$ ${inteiro.format(Math.abs(v))}`;
}

/** 1.234.567 — o valor inteiro sem o símbolo, para tabelas que declaram R$ no cabeçalho. */
export function numeroCheio(v: number | null | undefined, comSinal = false): string {
  if (v === null || v === undefined || Number.isNaN(v)) return "—";
  const corpo = `${v < 0 ? MENOS : ""}${inteiro.format(Math.abs(v))}`;
  return comSinal && v > 0 ? `+${corpo}` : corpo;
}

/** 0,86 — índice de desempenho. */
export function indice(v: number | null | undefined): string {
  return v === null || v === undefined || Number.isNaN(v) ? "—" : duasCasas.format(v);
}

/** 34% — fração como percentual. */
export function pct(v: number | null | undefined): string {
  return v === null || v === undefined || Number.isNaN(v) ? "—" : `${inteiro.format(v * 100)}%`;
}

const MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];

/** "2026-11-30" → "nov/26". */
export function mesAno(iso: string): string {
  const [a, m] = iso.split("-");
  return `${MESES[Number(m) - 1]}/${a.slice(2)}`;
}

/** "2026-11-30" → "30/11/2026". */
export function dataBr(iso: string): string {
  const [a, m, d] = iso.slice(0, 10).split("-");
  return `${d}/${m}/${a}`;
}

export function diaDoAno(iso: string): number {
  return Date.UTC(Number(iso.slice(0, 4)), Number(iso.slice(5, 7)) - 1, Number(iso.slice(8, 10))) / 86_400_000;
}

/** Escala linear do domínio para a faixa (em pixels). */
export function escala(dominio: [number, number], faixa: [number, number]): (v: number) => number {
  const [d0, d1] = dominio;
  const [f0, f1] = faixa;
  const k = d1 === d0 ? 0 : (f1 - f0) / (d1 - d0);
  return (v) => (d1 === d0 ? (f0 + f1) / 2 : f0 + (v - d0) * k);
}

/** Marcas redondas do eixo (1, 2, 2,5 ou 5 × 10ⁿ), cobrindo o intervalo. */
export function ticks(min: number, max: number, alvo = 5): number[] {
  if (min === max) {
    const folga = Math.abs(min) * 0.1 || 1;
    return ticks(min - folga, max + folga, alvo);
  }
  const bruto = (max - min) / Math.max(1, alvo);
  const potencia = 10 ** Math.floor(Math.log10(bruto));
  const passo = ([1, 2, 2.5, 5, 10].find((m) => m * potencia >= bruto) ?? 10) * potencia;
  const ini = Math.floor(min / passo) * passo;
  const fim = Math.ceil(max / passo) * passo;
  const saida: number[] = [];
  for (let v = ini; v <= fim + passo / 2; v += passo) saida.push(Number(v.toFixed(10)));
  return saida;
}
