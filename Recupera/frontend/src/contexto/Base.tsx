import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react'
import { api, type EstadoBase } from '../api/client'

type Base = {
  estado: EstadoBase | null
  erro: string | null
  ficticia: boolean
  recarregar: () => Promise<EstadoBase | null>
}

const Ctx = createContext<Base | null>(null)

/** Estado da base carregada, lido uma vez e recarregado depois de cada carga ou limpeza. Alimenta topo e telas. */
export function BaseProvider({ children }: { children: ReactNode }) {
  const [estado, setEstado] = useState<EstadoBase | null>(null)
  const [erro, setErro] = useState<string | null>(null)

  const recarregar = useCallback(async () => {
    try {
      const e = await api.base()
      setEstado(e); setErro(null)
      return e
    } catch (e) {
      setErro(e instanceof Error ? e.message : String(e))
      return null
    }
  }, [])

  useEffect(() => { recarregar() }, [recarregar])

  return <Ctx.Provider value={{ estado, erro, ficticia: estado?.tipo === 'FICTICIA', recarregar }}>{children}</Ctx.Provider>
}

export function useBase() {
  const b = useContext(Ctx)
  if (!b) throw new Error('useBase fora do BaseProvider')
  return b
}
