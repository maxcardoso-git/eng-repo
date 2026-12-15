import { useMemo, useRef, useState, type KeyboardEvent } from 'react'
import { fmtInt, fmtPct } from '../util/formato'

export type FaixaIdade = { meses: number; ordens: number; coletadas: number; abertas: number }

/**
 * Fases da ordem pela idade em meses desde a desconexao (docs/04). Na interface a ultima se chama "Encerramento":
 * a ferramenta nunca sugere baixa de ativo (docs/06, duvidas do desenvolvimento).
 */
export const FASES = [
  { nome: 'Regular', de: 0, ate: 6 },
  { nome: 'Backlog', de: 7, ate: 12 },
  { nome: 'Bloqueio', de: 13, ate: 24 },
  { nome: 'Encerramento', de: 25, ate: 25 },
] as const

const MAIORES = new Set([0, 6, 12, 18, 24, 25])
const rotuloMes = (m: number) => (m >= 25 ? '25+' : String(m))
const rotuloIdade = (m: number) => (m >= 25 ? '25 meses ou mais' : m === 0 ? 'Menos de 1 mês' : m === 1 ? '1 mês' : `${m} meses`)

/** Passo "redondo" (1, 2 ou 5 vezes potencia de 10) para quatro a seis linhas de grade, com o topo logo acima do maximo. */
function passo(max: number) {
  const bruto = Math.max(1, max) / 5
  const p = 10 ** Math.floor(Math.log10(bruto))
  return [1, 2, 5, 10].map(m => m * p).find(s => s >= bruto) ?? p * 10
}

/**
 * Regua de idade das ordens sem coleta: uma coluna por mes (0 a 24) e a faixa 25+, sobre o eixo com as fases.
 * Uma serie so (ordens em aberto), sem legenda; rotulo direto no mes 0 e no 25+. Dica por coluna ao passar o mouse
 * ou com o foco (setas movem entre colunas). "Ver como tabela" mostra os mesmos numeros.
 */
export function ReguaIdade({ idade }: { idade: FaixaIdade[] }) {
  const [ativo, setAtivo] = useState<number | null>(null)
  const [foco, setFoco] = useState(0)
  const [tabela, setTabela] = useState(false)
  const cols = useRef<(HTMLDivElement | null)[]>([])

  const dados = useMemo(() => {
    const porMes = new Map(idade.map(f => [Math.min(25, f.meses), f]))
    return Array.from({ length: 26 }, (_, m) => porMes.get(m) ?? { meses: m, ordens: 0, coletadas: 0, abertas: 0 })
  }, [idade])
  const max = Math.max(1, ...dados.map(d => d.abertas))
  const s = passo(max)
  const topo = Math.ceil(max / s) * s
  const grade = Array.from({ length: Math.round(topo / s) + 1 }, (_, i) => i * s)
  const totalAbertas = dados.reduce((a, d) => a + d.abertas, 0)
  const fases = FASES.map(f => ({ ...f, abertas: dados.filter(d => d.meses >= f.de && d.meses <= f.ate).reduce((a, d) => a + d.abertas, 0) }))

  const mover = (e: KeyboardEvent, i: number) => {
    const alvo = e.key === 'ArrowRight' ? i + 1 : e.key === 'ArrowLeft' ? i - 1 : e.key === 'Home' ? 0 : e.key === 'End' ? 25 : null
    if (alvo === null) return
    e.preventDefault()
    const n = Math.max(0, Math.min(25, alvo))
    setFoco(n); setAtivo(n); cols.current[n]?.focus()
  }
  // Centro da coluna em % da largura (25 colunas de 1 parte e a ultima de 2): a dica fica dentro do grafico.
  const centro = (m: number) => Math.min(92, Math.max(8, ((m < 25 ? m + 0.5 : 26) / 27) * 100))
  const d = ativo === null ? null : dados[ativo]

  return (
    <div>
      <div className="regua">
        <div className="regua-plot" role="group" aria-label={`Ordens sem coleta por idade, em meses. ${fmtInt(totalAbertas)} no total.`}
             onMouseLeave={() => setAtivo(null)}>
          <div className="regua-grade" aria-hidden="true">
            {grade.map(v => <div key={v} style={{ top: `${(1 - v / topo) * 100}%` }}><span>{fmtInt(v)}</span></div>)}
          </div>
          {dados.map((f, i) => {
            const h = (f.abertas / topo) * 100
            const enfase = f.meses === 25
            return (
              <div key={f.meses} ref={el => { cols.current[i] = el }}
                   className={`regua-col${f.meses === 25 ? ' ultima' : ''}${enfase ? ' enfase' : ''}`}
                   style={{ ['--i' as string]: i }}
                   tabIndex={i === foco ? 0 : -1} role="img"
                   aria-label={`${rotuloIdade(f.meses)}: ${fmtInt(f.abertas)} sem coleta de ${fmtInt(f.ordens)} ordens`}
                   onMouseEnter={() => setAtivo(i)} onFocus={() => { setAtivo(i); setFoco(i) }} onBlur={() => setAtivo(null)}
                   onKeyDown={e => mover(e, i)}>
                <i style={{ height: `${h}%` }} />
                {(f.meses === 0 || f.meses === 25) && (
                  <span className="regua-rot" style={{ bottom: `calc(${h}% + 6px)` }} aria-hidden="true">{fmtInt(f.abertas)}</span>
                )}
              </div>
            )
          })}
          {d && (
            <div className="regua-dica" style={{ left: `${centro(d.meses)}%`, bottom: `calc(${(d.abertas / topo) * 100}% + 12px)` }} role="status">
              <b>{rotuloIdade(d.meses)}</b>
              <span className="forte">{fmtInt(d.abertas)} sem coleta</span>
              <span>{fmtInt(d.coletadas)} coletadas de {fmtInt(d.ordens)}</span>
              <span>{d.ordens ? fmtPct((d.abertas / d.ordens) * 100) : ''} em aberto</span>
            </div>
          )}
        </div>
        <div className="regua-eixo" aria-hidden="true">
          {dados.map(f => (
            <div key={f.meses} className={MAIORES.has(f.meses) ? 'maior' : ''}>
              {MAIORES.has(f.meses) && <span>{rotuloMes(f.meses)}</span>}
            </div>
          ))}
        </div>
        <div className="regua-fases">
          {fases.map(f => (
            <div key={f.nome} className="regua-fase">
              <b>{f.nome}</b>
              <span>{fmtInt(f.abertas)} · {fmtPct(totalAbertas ? (f.abertas / totalAbertas) * 100 : 0)}</span>
            </div>
          ))}
        </div>
      </div>
      <div style={{ display: 'flex', justifyContent: 'space-between', gap: 16, marginTop: 14, flexWrap: 'wrap' }}>
        <span className="sub" style={{ marginTop: 0 }}>Meses completos desde a desconexão. Passe o mouse ou use as setas para ver cada mês.</span>
        <button className="lnk" onClick={() => setTabela(t => !t)} aria-expanded={tabela}>{tabela ? 'Ocultar a tabela' : 'Ver como tabela'}</button>
      </div>
      {tabela && (
        <div className="regua-tabela">
          <table className="t">
            <thead><tr><th>Idade</th><th>Fase</th><th className="n">Ordens</th><th className="n">Coletadas</th><th className="n">Sem coleta</th></tr></thead>
            <tbody>
              {dados.map(f => (
                <tr key={f.meses}>
                  <td>{rotuloIdade(f.meses)}</td>
                  <td>{FASES.find(x => f.meses >= x.de && f.meses <= x.ate)?.nome}</td>
                  <td className="n">{fmtInt(f.ordens)}</td><td className="n">{fmtInt(f.coletadas)}</td><td className="n">{fmtInt(f.abertas)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

/** A mesma regua, sem dado, na tela de entrada: 26 tracos que crescem ao abrir, as fases embaixo. */
export function ReguaDecorativa() {
  return (
    <figure className="entrar-regua" style={{ margin: 0 }}>
      <div className="entrar-regua-ticks" aria-hidden="true">
        {Array.from({ length: 26 }, (_, m) => (
          <i key={m} className={m === 25 ? 'fim' : MAIORES.has(m) ? 'maior' : ''} style={{ ['--i' as string]: m }} />
        ))}
      </div>
      <div className="entrar-regua-num" aria-hidden="true">
        {Array.from({ length: 26 }, (_, m) => <span key={m}>{MAIORES.has(m) ? rotuloMes(m) : ''}</span>)}
      </div>
      <div className="entrar-regua-fases" aria-hidden="true">
        {FASES.map(f => <span key={f.nome}>{f.nome}</span>)}
      </div>
      <figcaption className="entrar-regua-leg">Idade da ordem, em meses desde a desconexão.</figcaption>
    </figure>
  )
}
