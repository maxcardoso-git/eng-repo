import { fmtPct } from '../util/formato'

/** Preenchimento de 0 a 100%. Abaixo de `limiar` o traco fica rosa; o percentual vem sempre escrito ao lado. */
export function Medidor({ percentual, limiar = 50, rotulo }: { percentual: number; limiar?: number; rotulo?: string }) {
  const p = Math.max(0, Math.min(100, percentual))
  return (
    <span className={`medidor${p < limiar ? ' baixo' : ''}`} role="meter" aria-valuemin={0} aria-valuemax={100} aria-valuenow={p}
          aria-label={rotulo ?? 'Preenchimento'}>
      <span className="medidor-trilho" aria-hidden="true"><i style={{ width: `${p}%` }} /></span>
      <span className="medidor-v">{fmtPct(percentual)}</span>
    </span>
  )
}
