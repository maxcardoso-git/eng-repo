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

const MINUSCULAS = new Set(['de', 'do', 'da', 'dos', 'das', 'e', 'capital', 'interior'])
const SIGLAS = new Set(['PAP', 'CD', 'SAP', 'OPL', 'HGU', 'IPTV'])
const ACENTOS: Record<string, string> = {
  SAO: 'São', JOAO: 'João', UBERLANDIA: 'Uberlândia', BELEM: 'Belém', BRASILIA: 'Brasília', GOIANIA: 'Goiânia', VITORIA: 'Vitória',
  MACEIO: 'Maceió', CUIABA: 'Cuiabá', FLORIANOPOLIS: 'Florianópolis', RIBEIRAO: 'Ribeirão', NITEROI: 'Niterói', JUNDIAI: 'Jundiaí',
  TAUBATE: 'Taubaté', MARINGA: 'Maringá', PARANA: 'Paraná', CEARA: 'Ceará', PIAUI: 'Piauí', MARANHAO: 'Maranhão', AMAPA: 'Amapá',
}

/**
 * Nome proprio para a tela, a partir do texto em maiusculas da base (o mesmo de Rotulos.nome no backend): "MOTTU" vira
 * "Mottu", "(SP) SAO PAULO CAPITAL" vira "São Paulo capital", "CORREIOS PAP" vira "Correios PAP"; sigla sem vogal fica.
 */
export function nomeProprio(s: string | null | undefined) {
  if (!s) return s ?? ''
  const partes: string[] = []
  for (const w of s.trim().replace(/^\([A-Z]{2}\)\s*/, '').split(/\s+/)) {
    const up = w.toUpperCase()
    const low = w.toLocaleLowerCase('pt-BR')
    const sigla = SIGLAS.has(up) || (w.length <= 4 && up === w && !/[AEIOUÁÉÍÓÚÃÕÂÊÔ]/.test(up))
    if (sigla) partes.push(up)
    else if (partes.length && MINUSCULAS.has(low)) partes.push(low)
    else if (ACENTOS[up]) partes.push(ACENTOS[up])
    else partes.push(low.charAt(0).toUpperCase() + low.slice(1))
  }
  return partes.join(' ')
}

/** "a, b e c". */
export function juntar(l: string[]) {
  return l.length <= 1 ? l.join('') : `${l.slice(0, -1).join(', ')} e ${l[l.length - 1]}`
}
