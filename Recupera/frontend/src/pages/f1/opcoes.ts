import { useEffect, useState } from 'react'
import { api, type IndicadorResposta } from '../../api/client'
import type { OpcoesFiltro } from '../../components/BarraFiltros'
import { useBase } from '../../contexto/Base'
import type { Chave } from '../../hooks/useFiltros'

/** Chaves de filtro da Frente 1 (docs/05). */
export const CHAVES_F1: Chave[] = ['safra', 'cluster', 'regional', 'uf', 'tipoMaterial', 'parceiro', 'situacaoCliente']

/** Opcoes de cada caixa a partir das series do F1-01. Safras do mais recente ao mais antigo. */
export function opcoesF1(d: IndicadorResposta | null): OpcoesFiltro {
  const de = (s: string) => (d?.series[s] ?? []).map(x => x.rotulo).filter(Boolean)
  return {
    safra: de('safra').sort().reverse(),
    cluster: de('cluster'),
    regional: de('regional'),
    uf: de('uf').sort(),
    tipoMaterial: de('tipo_material'),
    parceiro: de('parceiro'),
    situacaoCliente: de('situacao_cliente'),
  }
}

let cache: { carga: string | null; opcoes: OpcoesFiltro } | null = null

/**
 * Opcoes das caixas tiradas da base inteira (F1-01 sem filtro), nao do recorte: com um cluster escolhido, a caixa
 * Cluster continua oferecendo os outros. Lido uma vez por carga.
 */
export function useOpcoesF1(): OpcoesFiltro {
  const { estado } = useBase()
  const carga = estado?.ultimaCargaEm ?? null
  const [opcoes, setOpcoes] = useState<OpcoesFiltro>(() => (cache && cache.carga === carga ? cache.opcoes : {}))

  useEffect(() => {
    if (cache && cache.carga === carga) { setOpcoes(cache.opcoes); return }
    let vivo = true
    api.indicador(1, '01', '').then(d => {
      cache = { carga, opcoes: opcoesF1(d) }
      if (vivo) setOpcoes(cache.opcoes)
    }).catch(() => { /* sem opcoes: as caixas ficam desabilitadas e os chips continuam removiveis */ })
    return () => { vivo = false }
  }, [carga])

  return opcoes
}
