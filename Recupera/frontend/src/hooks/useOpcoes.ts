import { useEffect, useState } from 'react'
import { api, type OpcoesTopo } from '../api/client'
import type { OpcoesFiltro } from '../components/BarraFiltros'
import { useBase } from '../contexto/Base'
import { useOpcoesF1 } from '../pages/f1/opcoes'
import type { Chave } from './useFiltros'

/** Chaves de filtro por frente (docs/05 e docs/12). A frente 1 segue em pages/f1/opcoes.ts. */
export const CHAVES_F2: Chave[] = ['safra', 'cluster', 'regional', 'uf', 'tipoMaterial', 'parceiro', 'situacaoCliente', 'faixaIdade', 'perfil']
export const CHAVES_F3: Chave[] = ['safra', 'cluster', 'regional', 'uf', 'tipoMaterial', 'parceiro', 'situacaoCliente', 'faixaIdade']

export const FAIXAS = ['0-6', '7-12', '13-24', '25+']
export const PERIODOS = ['mes', '3m', '12m']

/** Valores de `grupo` que cada ponto entende (grupo do ponto 15, dimensao do ponto 9). */
export const GRUPOS_DO_PONTO: Record<number, string[]> = {
  2: ['TELEFONE_INVALIDO', 'SEM_RESPOSTA'],
  1: ['AGENDADA_COM_CONTATO', 'AGENDADA_SEM_CONTATO', 'SURPRESA_COM_CONTATO', 'SURPRESA_SEM_CONTATO', 'SEM_VISITA'],
  4: ['AGENDADA_COM_CONTATO', 'AGENDADA_SEM_CONTATO', 'SURPRESA_COM_CONTATO', 'SURPRESA_SEM_CONTATO'],
  9: ['FORA', 'SEM_COORDENADAS', 'ISC'],
  12: ['ULTIMO_MES', 'SEM_TENTATIVA'],
  15: ['DIVERGENCIA', 'INCOMPLETO', 'COMPLETO', 'CONTATO', 'VISITAS', 'PARCEIROS', 'ERRO_DESPACHO'],
}

/**
 * Opcoes das caixas: as da base inteira (lidas uma vez por carga) mais as fixas (faixa de idade, periodo).
 * Perfil nao tem lista: entra pelo clique na tabela de perfis e continua removivel pelo chip.
 */
let cacheTopo: { chave: string; opcoes: OpcoesTopo } | null = null

/** Opcoes da barra de filtros do topo (docs/15, secao 3.2): lidas uma vez por carga, da base inteira. */
export function useOpcoesTopo(): OpcoesTopo | null {
  const { estado } = useBase()
  const chave = `${estado?.dataCorte ?? ''}|${estado?.ultimaCargaEm ?? ''}`
  const [opcoes, setOpcoes] = useState<OpcoesTopo | null>(() => (cacheTopo?.chave === chave ? cacheTopo.opcoes : null))
  useEffect(() => {
    if (!estado) return
    if (cacheTopo?.chave === chave) { setOpcoes(cacheTopo.opcoes); return }
    let vivo = true
    api.filtros().then(o => { cacheTopo = { chave, opcoes: o }; if (vivo) setOpcoes(o) })
      .catch(() => { /* sem opcoes: as caixas ficam vazias e os valores da URL continuam visiveis */ })
    return () => { vivo = false }
  }, [chave, estado])
  return opcoes
}

export function useOpcoes(extras: OpcoesFiltro = {}): OpcoesFiltro {
  const base = useOpcoesF1()
  return { ...base, faixaIdade: FAIXAS, periodo: PERIODOS, ...extras }
}
