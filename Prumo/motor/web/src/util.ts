/** Número digitado do jeito brasileiro ("1.200.000,50", "R$ 56.400") ou com ponto decimal
 * ("0.88"). Sem vírgula, ponto seguido de grupos de três dígitos é milhar: "56.400" é 56 mil.
 * Vazio volta null: o campo ficou em branco, não é zero. */
export function numero(texto: string): number | null {
  const t = texto.replace(/R\$|\s/g, "");
  if (!t) return null;
  const milhar = /^-?\d{1,3}(\.\d{3})+$/.test(t);
  const normal = t.includes(",") || milhar ? t.replace(/\./g, "").replace(",", ".") : t;
  const n = Number(normal);
  return Number.isFinite(n) ? n : Number.NaN;
}

/** Lista de números separada por ponto e vírgula ou quebra de linha ("0,88; 0,87"). */
export function numeros(texto: string): number[] {
  return texto
    .split(/[;\n]/)
    .map((x) => numero(x))
    .filter((x): x is number => x !== null);
}

export function dataCurta(iso: string): string {
  const [a, m, d] = iso.slice(0, 10).split("-");
  return d && m && a ? `${d}/${m}/${a}` : iso;
}

export function quando(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" });
}

export function hojeIso(): string {
  const d = new Date();
  const p = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

export const NOME_DO_RITO: Record<string, string> = {
  entrada: "Rito de entrada",
  pedido: "Pedido fora da base",
  controle: "Ciclo de controle (G3)",
  encerramento: "Encerramento (G4)",
};

export const NOME_DO_ESTADO: Record<string, string> = {
  executando: "o escritório está trabalhando",
  aguardando: "aguardando resposta",
  parado_por_falha: "parado por falha",
  concluido: "decidido",
  encerrado: "encerrado",
};

/** Só o id de uma referência do catálogo: "INI-001 v2" → "INI-001". */
export function idDaRef(ref: string): string {
  return ref.split(" ")[0] ?? ref;
}

export const NOME_DO_TEMA: Record<string, string> = {
  "01-iniciacao": "Iniciação",
  "02-qualificacao": "Qualificação",
  "03-planejamento": "Planejamento",
  "04-custos": "Custos",
  "05-riscos": "Riscos",
  "06-execucao-e-aceites": "Execução e aceites",
  "07-controle-e-status": "Controle e status",
  "08-governanca-e-decisoes": "Governança e decisões",
  "09-aquisicoes": "Aquisições",
  "10-encerramento": "Encerramento",
  "11-diagnosticos": "Diagnósticos",
  "99-fontes-externas": "Fontes externas",
};

/** Texto de um campo vindo do rascunho: o que não é texto vira vazio. */
export function texto(v: unknown): string {
  return typeof v === "string" ? v : typeof v === "number" ? String(v) : "";
}

/** Campo opcional: em branco vai como null, não como texto vazio. */
export function ouNulo(v: string): string | null {
  const t = v.trim();
  return t ? t : null;
}

export function vencida(prazo: string): boolean {
  return prazo < hojeIso();
}

/** Iniciais para o selo de uma pessoa: "Mariana Costa" → "MC"; "Ana" → "A". */
export function iniciais(nome: string): string {
  const partes = nome.trim().split(/\s+/).filter(Boolean);
  if (!partes.length) return "?";
  const ultima = partes.length > 1 ? partes[partes.length - 1] : "";
  return (partes[0][0] + (ultima[0] ?? "")).toUpperCase();
}
