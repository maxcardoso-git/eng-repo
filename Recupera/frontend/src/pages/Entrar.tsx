import { useState, type FormEvent } from 'react'
import { Navigate, useNavigate, useSearchParams } from 'react-router-dom'
import { useSessao } from '../contexto/Sessao'
import { ReguaDecorativa } from '../components/Regua'

/** So volta para caminho interno: nada de URL externa vinda da query. */
function destino(v: string | null) {
  if (!v || !v.startsWith('/') || v.startsWith('//') || v.startsWith('/entrar')) return '/'
  return v
}

/** T0 | Entrar (docs/12). Usuario e senha; sem sessao, toda rota interna vem para ca e volta depois. */
export function Entrar() {
  const { usuario, entrar } = useSessao()
  const [params] = useSearchParams()
  const volta = destino(params.get('volta'))
  const nav = useNavigate()
  const [login, setLogin] = useState('')
  const [senha, setSenha] = useState('')
  const [erro, setErro] = useState<string | null>(null)
  const [enviando, setEnviando] = useState(false)

  if (usuario) return <Navigate to={volta} replace />

  const enviar = async (e: FormEvent) => {
    e.preventDefault()
    if (!login.trim() || !senha) { setErro('Informe usuário e senha.'); return }
    setEnviando(true); setErro(null)
    try {
      await entrar(login.trim(), senha)
      nav(volta, { replace: true })
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Não foi possível entrar.')
      setSenha('')
    } finally {
      setEnviando(false)
    }
  }

  return (
    <div className="entrar">
      <section className="entrar-hero">
        <img src={`${import.meta.env.BASE_URL}eng-logo-full-light.svg`} alt="Eng" />
        <div className="entrar-marca">
          <h1>Recupera<b>+</b></h1>
          <p>Logística reversa de HGU e decodificador. Comunicação antes da visita, churn de quem não devolve e encerramento das ordens, sobre a mesma base.</p>
        </div>
        <ReguaDecorativa />
      </section>
      <main className="entrar-form">
        <form onSubmit={enviar} noValidate>
          <div className="sobre">Acesso</div>
          <h2>Entrar</h2>
          <p className="sub">Use o usuário criado para a sua equipe.</p>
          {erro && <div className="aviso entrar-erro" role="alert">{erro}</div>}
          <div className="campo">
            <label htmlFor="login">Usuário</label>
            <input id="login" type="text" autoComplete="username" autoCapitalize="none" spellCheck={false} autoFocus
                   value={login} onChange={e => setLogin(e.target.value)} />
          </div>
          <div className="campo">
            <label htmlFor="senha">Senha</label>
            <input id="senha" type="password" autoComplete="current-password" value={senha} onChange={e => setSenha(e.target.value)} />
          </div>
          <button className="btn" type="submit" disabled={enviando}>{enviando ? 'Entrando' : 'Entrar'}</button>
          <p className="entrar-pe">A sessão termina depois de 60 minutos sem uso. Cinco tentativas erradas bloqueiam o usuário por 15 minutos.</p>
        </form>
      </main>
    </div>
  )
}
