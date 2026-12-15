import { useFiltros, type Chave } from '../hooks/useFiltros'
import type { Serie } from '../api/client'
import { fmtInt, fmtPct } from '../util/formato'

/**
 * Lista de barras horizontais (o grafico mais usado nas telas). Clique filtra pela chave da serie e vira chip; clicar de
 * novo remove. Nao navega. `destaque` pinta de rosa os valores que merecem atencao (ex.: acima da media do recorte).
 * Rotulo, percentual e "x de y" ficam escritos ao lado: a cor nunca e a unica pista.
 */
export function BarraClicavel({ chave, serie, maximo, destaque, limite = 8, rotuloSerie = 'ordens' }:
  { chave: Chave; serie: Serie[]; maximo?: number; destaque?: (s: Serie) => boolean; limite?: number; rotuloSerie?: string }) {
  const { setFiltro, estaAtivo } = useFiltros()
  const itens = serie.slice(0, limite)
  const max = maximo ?? Math.max(1, ...itens.map(s => s.percentual))
  if (itens.length === 0) return <p className="sub">Nenhuma ordem neste recorte.</p>
  return (
    <div className="barras">
      {itens.map(s => {
        const rotulo = s.rotulo ?? 'sem valor'
        const ativo = estaAtivo(chave, rotulo)
        return (
          <button key={rotulo} className={`barra${destaque?.(s) ? ' destaque' : ''}`} aria-pressed={ativo}
                  onClick={() => setFiltro(chave, rotulo)}
                  aria-label={`${rotulo}: ${fmtPct(s.percentual)}, ${fmtInt(s.valor)} de ${fmtInt(s.ordens)} ${rotuloSerie}. ${ativo ? 'Remover filtro' : 'Filtrar'}`}>
            <span className="barra-t">{rotulo}</span>
            <span className="barra-trilho" aria-hidden="true"><i style={{ width: `${Math.min(100, (s.percentual / max) * 100)}%` }} /></span>
            <span className="barra-v">{fmtPct(s.percentual)}</span>
            <span className="barra-m">{fmtInt(s.valor)} de {fmtInt(s.ordens)}</span>
          </button>
        )
      })}
    </div>
  )
}
