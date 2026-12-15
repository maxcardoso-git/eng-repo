import { rotuloValor, useFiltros } from '../../hooks/useFiltros'
import { PERIODOS } from '../../hooks/useOpcoes'

/** Janela do scorecard do ponto 9. Vive na URL (periodo) e aparece como chip; sem valor, valem os ultimos 3 meses. */
export function EscolhaPeriodo() {
  const { filtros, setFiltro } = useFiltros()
  const atual = filtros.periodo?.[0] ?? '3m'
  return (
    <fieldset className="escolha escolha-periodo">
      <legend>Período do scorecard</legend>
      <div className="escolha-ops" style={{ gridTemplateColumns: `repeat(${PERIODOS.length}, 1fr)` }}>
        {PERIODOS.map(p => (
          <label key={p}>
            <input type="radio" name="periodo" checked={atual === p} onChange={() => setFiltro('periodo', p, 'fixar')} />
            <span>{rotuloValor('periodo', p)}</span>
          </label>
        ))}
      </div>
    </fieldset>
  )
}
