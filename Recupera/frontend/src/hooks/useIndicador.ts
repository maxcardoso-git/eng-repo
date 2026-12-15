import { useEffect, useState } from 'react'
import { api, ApiErro, type IndicadorResposta } from '../api/client'
import { useFiltros } from './useFiltros'

/** Carrega um indicador com os filtros da URL. Refaz quando a URL muda. 501 vira estado "nao implementado". */
export function useIndicador<V = Record<string, number>, L = Record<string, unknown>>(frente: 1 | 2 | 3, codigo: string) {
  const { query } = useFiltros()
  const [dados, setDados] = useState<IndicadorResposta<V, L> | null>(null)
  const [erro, setErro] = useState<string | null>(null)
  const [naoImplementado, setNaoImplementado] = useState(false)
  const [carregando, setCarregando] = useState(true)

  useEffect(() => {
    let vivo = true
    setCarregando(true); setErro(null); setNaoImplementado(false)
    api.indicador<V, L>(frente, codigo, query)
      .then(d => { if (vivo) setDados(d) })
      .catch((e: unknown) => {
        if (!vivo) return
        if (e instanceof ApiErro && e.status === 501) setNaoImplementado(true)
        else setErro(e instanceof Error ? e.message : String(e))
      })
      .finally(() => { if (vivo) setCarregando(false) })
    return () => { vivo = false }
  }, [frente, codigo, query])

  return { dados, erro, naoImplementado, carregando }
}
