const intBR = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 0 })
const pctBR = new Intl.NumberFormat('pt-BR', { minimumFractionDigits: 1, maximumFractionDigits: 1 })

export const fmtInt = (n: number | null | undefined) => (n == null ? '' : intBR.format(n))
export const fmtPct = (n: number | null | undefined) => (n == null ? '' : `${pctBR.format(n)}%`)

/** Decimal com casas fixas (visitas por coleta, medias). */
export const fmtDec = (n: number | null | undefined, casas = 2) =>
  n == null ? '' : n.toLocaleString('pt-BR', { minimumFractionDigits: casas, maximumFractionDigits: casas })

const MESES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez']
/** Mes de safra: "2026-11-01" vira "nov/2026", sem passar por fuso. */
export const fmtMes = (iso: string | null | undefined) => {
  if (!iso) return ''
  const m = /^(\d{4})-(\d{2})/.exec(iso)
  return m ? `${MESES[Number(m[2]) - 1]}/${m[1]}` : iso
}

/** Data e hora (instante da carga). */
export const fmtData = (iso: string | null | undefined) => {
  if (!iso) return ''
  const d = new Date(iso)
  return isNaN(d.getTime()) ? iso : d.toLocaleString('pt-BR', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' })
}

/** Data sem hora (data de corte, desconexao): "2026-11-30" vira "30/11/2026" sem passar por fuso. */
export const fmtDia = (iso: string | null | undefined) => {
  if (!iso) return ''
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso)
  return m ? `${m[3]}/${m[2]}/${m[1]}` : iso
}

/** Tamanho de arquivo legivel. */
export const fmtBytes = (n: number) => {
  if (n < 1024) return `${n} B`
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(0)} KB`
  return `${(n / 1024 / 1024).toLocaleString('pt-BR', { maximumFractionDigits: 1 })} MB`
}

/** "3,9" vira "0 a 3, 4 a 9, 10 ou mais" (limites superiores das faixas, como P3_FAIXAS_DIAS). Texto fora do formato volta igual. */
export function faixas(limites: string, unidade?: string | null) {
  const n = limites.split(',').map(x => x.trim()).filter(Boolean).map(Number)
  if (n.length === 0 || n.some(x => !Number.isInteger(x) || x < 0)) return limites
  const partes = n.map((x, i) => `${i === 0 ? 0 : n[i - 1] + 1} a ${x}`)
  return `${partes.join(', ')}, ${n[n.length - 1] + 1} ou mais${unidade ? ` ${unidade}` : ''}`
}
