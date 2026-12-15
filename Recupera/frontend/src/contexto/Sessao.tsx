import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react'
import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { api, type Usuario } from '../api/client'

type Sessao = {
  /** undefined enquanto confere a sessao; null sem sessao. */
  usuario: Usuario | null | undefined
  entrar: (login: string, senha: string) => Promise<void>
  sair: () => Promise<void>
}

const Ctx = createContext<Sessao | null>(null)

export function SessaoProvider({ children }: { children: ReactNode }) {
  const [usuario, setUsuario] = useState<Usuario | null | undefined>(undefined)

  useEffect(() => {
    api.sessao().then(setUsuario).catch(() => setUsuario(null))
    const expirou = () => setUsuario(null)
    window.addEventListener('recupera:sessao-expirada', expirou)
    return () => window.removeEventListener('recupera:sessao-expirada', expirou)
  }, [])

  const entrar = useCallback(async (login: string, senha: string) => {
    setUsuario(await api.entrar(login, senha))
  }, [])

  const sair = useCallback(async () => {
    try { await api.sair() } finally { setUsuario(null) }
  }, [])

  return <Ctx.Provider value={{ usuario, entrar, sair }}>{children}</Ctx.Provider>
}

export function useSessao() {
  const s = useContext(Ctx)
  if (!s) throw new Error('useSessao fora do SessaoProvider')
  return s
}

/** Rotas internas: sem sessao, vai para /entrar e volta depois para onde estava (com os filtros). */
export function RequerSessao() {
  const { usuario } = useSessao()
  const loc = useLocation()
  if (usuario === undefined) return <div className="abrindo" aria-busy="true" aria-label="Conferindo a sessão" />
  if (usuario === null) return <Navigate to={`/entrar?volta=${encodeURIComponent(loc.pathname + loc.search)}`} replace />
  return <Outlet />
}
