import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import { useSessao } from '../contexto/Sessao'
import { semChaves, useFiltros } from '../hooks/useFiltros'
import { FiltrosTopo } from './FiltrosTopo'
import { PainelAgente } from './PainelAgente'

export type ItemNav = { rotulo: string; para: string }

/**
 * Telas que cada tema ainda tem do portal anterior. A tela do tema de cada uma, com gatilhos e a aba de indicadores
 * (docs/15, secoes 5.2 a 5.4 e 5.10), substitui estas abas quando for construida.
 */
export const FRENTES: { n: 1 | 2 | 3; nome: string; raiz: string; telas: ItemNav[] }[] = [
  { n: 1, nome: 'Auditoria das comunicações', raiz: '/f1',
    telas: [{ rotulo: 'Painel', para: '/f1' }, { rotulo: 'Rupturas', para: '/f1/rupturas' }] },
  { n: 2, nome: 'Clusterização', raiz: '/f2',
    telas: [{ rotulo: 'Painel', para: '/f2' }, { rotulo: 'Parceiros', para: '/f2/parceiros' }] },
  { n: 3, nome: 'Funeral das ordens', raiz: '/f3',
    telas: [{ rotulo: 'Painel', para: '/f3' }, { rotulo: 'Régua reversa', para: '/f3/regua' }, { rotulo: 'Curva', para: '/f3/curva' }] },
]

/** Menu do topo (docs/15, secao 3.1): as cinco telas, na ordem dos temas da Vivo. */
const MENU: { rotulo: string; para: string; dono: (caminho: string, frente: number | null) => boolean }[] = [
  { rotulo: 'Visão geral', para: '/', dono: (c, f) => f === null && (c === '/' || c === '/ordens' || c === '/situacoes' || c.startsWith('/ordem/')) },
  { rotulo: 'Auditoria das comunicações', para: '/f1', dono: (_, f) => f === 1 },
  { rotulo: 'Clusterização', para: '/f2', dono: (_, f) => f === 2 },
  { rotulo: 'Funeral das ordens', para: '/f3', dono: (_, f) => f === 3 },
  { rotulo: 'Ações registradas', para: '/acoes', dono: c => c.startsWith('/acoes') },
]

/**
 * Moldura de todas as telas internas (docs/15, secoes 2 e 3): topo com marca, menu, Buscar ordem, Agente e o circulo do
 * usuario; logo abaixo a barra de filtros, que vale para tudo o que a tela mostra; e o rodape.
 */
export function Shell() {
  const { query, filtros } = useFiltros()
  const [agenteAberto, setAgenteAberto] = useState(false)
  const loc = useLocation()
  const caminho = loc.pathname
  // /ponto/:n pertence ao tema do ponto (1 a 5, 6 a 10, 11 a 15); a lista de uma situacao pelo numero e a ordem aberta de
  // uma lista de tema (estado da navegacao) tambem
  const busca = new URLSearchParams(loc.search)
  const sit = caminho === '/ordens' ? busca.get('situacao') : null
  const ponto = /^\/ponto\/(\d+)/.exec(caminho)?.[1] ?? (caminho.startsWith('/ordem/') ? busca.get('ponto') : null)
    ?? (sit && /^\d+$/.test(sit) ? sit : null)
  const veioDe = (loc.state as { temaDestino?: string } | null)?.temaDestino
  const frente = ponto && Number(ponto) >= 1 ? FRENTES[Math.min(2, Math.floor((Number(ponto) - 1) / 5))]
    : FRENTES.find(f => caminho === f.raiz || caminho.startsWith(f.raiz + '/') || (caminho.startsWith('/ordem') && veioDe === f.raiz))
  // grupo e periodo do scorecard so valem dentro de uma situacao: a navegacao entre telas leva os outros filtros
  const fora = semChaves(query)
  const q = fora ? `?${fora}` : ''

  // Nova tela comeca do topo; mudar so o filtro (a query) nao mexe na rolagem.
  useEffect(() => { window.scrollTo(0, 0) }, [caminho])
  // No celular o menu rola de lado: o item ativo vem para a vista.
  useEffect(() => {
    document.querySelector('.topo-nav a.active')?.scrollIntoView({ block: 'nearest', inline: 'nearest' })
  }, [frente, caminho])

  const tela = caminho === '/' ? 'Visão geral' : caminho.startsWith('/ordens') ? 'Lista de ordens' : caminho.startsWith('/ordem/') ? `Ordem ${decodeURIComponent(caminho.slice(7))}`
    : caminho.startsWith('/acoes') ? 'Ações registradas' : caminho.startsWith('/ponto/') ? 'Análise da situação' : caminho.startsWith('/administracao') ? 'Administração'
      : frente ? `${frente.nome}${new URLSearchParams(loc.search).get('aba') ? `, aba ${new URLSearchParams(loc.search).get('aba')}` : ''}` : document.title

  return (
    <div className="app">
      <a className="pular" href="#conteudo">Pular para o conteúdo</a>
      <header className="topo">
        <Link to={`/${q}`} className="marca" aria-label="Recupera+, visão geral">
          <img src={`${import.meta.env.BASE_URL}eng-logo-full-light.svg`} alt="Eng" />
          <span className="marca-sep" aria-hidden="true" />
          <span className="marca-nome">Recupera<b>+</b></span>
        </Link>
        <nav className="topo-nav" aria-label="Principal">
          {MENU.map(m => (
            <NavLink key={m.para} to={`${m.para}${q}`} className={() => (m.dono(caminho, frente?.n ?? null) ? 'active' : '')}>
              {m.rotulo}
            </NavLink>
          ))}
        </nav>
        <div className="topo-dir">
          <BuscarOrdem consulta={q} />
          <button className={`topo-agente${agenteAberto ? ' on' : ''}`} onClick={() => setAgenteAberto(true)}>
            <i aria-hidden="true" />Agente
          </button>
          <MenuUsuario />
        </div>
      </header>

      {agenteAberto && <PainelAgente frente={(frente?.n ?? 1) as 1 | 2 | 3} tela={tela} query={query} filtros={filtros as Record<string, string[]>} aoFechar={() => setAgenteAberto(false)} />}
      <FiltrosTopo />

      {frente && !caminho.endsWith('/agente') && (
        <div className="contexto">
          <nav className="abas" aria-label={`Telas de ${frente.nome}`}>
            {frente.telas.map(t => <NavLink key={t.para} to={`${t.para}${q}`} end>{t.rotulo}</NavLink>)}
          </nav>
        </div>
      )}

      <main id="conteudo" className="conteudo" key={caminho}>
        <Outlet />
      </main>

      <footer className="rodape">
        <span>A ferramenta analisa e prepara listas. Quem executa é a operação, pelo canal de hoje.</span>
        <span>Recupera+ · Engineering do Brasil para a Logística Reversa da Vivo</span>
      </footer>
    </div>
  )
}

/** Buscar ordem (docs/15, secao 3.1): o numero exato leva direto a tela da ordem, com os filtros junto. */
function BuscarOrdem({ consulta }: { consulta: string }) {
  const [numero, setNumero] = useState('')
  const [erro, setErro] = useState<string | null>(null)
  const [buscando, setBuscando] = useState(false)
  const nav = useNavigate()

  async function buscar(e: FormEvent) {
    e.preventDefault()
    const n = numero.trim()
    if (!n) return
    setBuscando(true); setErro(null)
    try {
      const r = await api.buscarOrdem(n)
      setNumero('')
      nav(`/ordem/${encodeURIComponent(r.ordem)}${consulta}`)
    } catch (x) {
      setErro(x instanceof Error ? x.message : String(x))
    } finally { setBuscando(false) }
  }

  return (
    <form className="topo-busca" role="search" onSubmit={buscar}>
      <label className="sr" htmlFor="buscar-ordem">Buscar ordem pelo número</label>
      <input id="buscar-ordem" value={numero} placeholder="Buscar ordem" autoComplete="off" spellCheck={false} maxLength={60}
             aria-invalid={!!erro} aria-describedby={erro ? 'buscar-ordem-erro' : undefined}
             onChange={e => { setNumero(e.target.value); setErro(null) }} />
      <button type="submit" aria-label="Buscar" disabled={buscando}>→</button>
      {erro && <span className="topo-busca-erro" id="buscar-ordem-erro" role="alert">{erro}</span>}
    </form>
  )
}

/** Circulo do usuario (docs/15, secao 3.1): Administracao, Mapa do portal e Sair. */
function MenuUsuario() {
  const { usuario, sair } = useSessao()
  const [aberto, setAberto] = useState(false)
  const raiz = useRef<HTMLDivElement>(null)
  const nav = useNavigate()
  const loc = useLocation()
  const iniciais = (usuario?.nome || usuario?.login || '?').split(/\s+/).filter(Boolean).slice(0, 2).map(p => p[0]).join('').toUpperCase()

  useEffect(() => { setAberto(false) }, [loc.pathname])
  useEffect(() => {
    if (!aberto) return
    const fora = (e: MouseEvent) => { if (!raiz.current?.contains(e.target as Node)) setAberto(false) }
    const tecla = (e: KeyboardEvent) => { if (e.key === 'Escape') setAberto(false) }
    document.addEventListener('mousedown', fora)
    document.addEventListener('keydown', tecla)
    return () => { document.removeEventListener('mousedown', fora); document.removeEventListener('keydown', tecla) }
  }, [aberto])

  return (
    <div className="usuario" ref={raiz}>
      <button className={`usuario-b${aberto || loc.pathname.startsWith('/administracao') ? ' on' : ''}`} aria-expanded={aberto}
              aria-haspopup="menu" aria-label={`Menu de ${usuario?.nome ?? 'usuário'}`} onClick={() => setAberto(a => !a)}>
        {iniciais}
      </button>
      {aberto && (
        <div className="usuario-menu" role="menu">
          <div className="usuario-quem"><b>{usuario?.nome}</b><span>{usuario?.login}</span></div>
          <NavLink role="menuitem" to="/administracao">Administração</NavLink>
          <NavLink role="menuitem" to="/mapa">Mapa do portal</NavLink>
          <button role="menuitem" onClick={async () => { await sair(); nav('/entrar') }}>Sair</button>
        </div>
      )}
    </div>
  )
}
