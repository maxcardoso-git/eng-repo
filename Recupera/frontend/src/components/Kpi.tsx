import type { ReactNode } from 'react'

/**
 * Numero de cabecalho. `aguardando` mostra o numero da pergunta no lugar do valor (CLAUDE.md, regra 4);
 * `emConstrucao` marca o indicador que ainda nao tem consulta. Nenhum dos dois inventa valor.
 */
export function Kpi({ rotulo, valor, nota, aguardando, emConstrucao }:
  { rotulo: string; valor?: ReactNode; nota: ReactNode; aguardando?: string; emConstrucao?: string }) {
  if (aguardando || emConstrucao) {
    return (
      <div className="kpi kpi-quieto">
        <div className="kpi-l">{rotulo}</div>
        <div className="kpi-v">{aguardando ? <>Aguardando definição <span className="mono">{aguardando}</span></> : <>Em construção <span className="mono">{emConstrucao}</span></>}</div>
        <div className="kpi-s">{nota}</div>
      </div>
    )
  }
  return (
    <div className="kpi">
      <div className="kpi-l">{rotulo}</div>
      <div className="kpi-v">{valor}</div>
      <div className="kpi-s">{nota}</div>
    </div>
  )
}
