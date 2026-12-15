import { useEffect } from 'react'
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useSessao } from '../contexto/Sessao'
import { useBase } from '../contexto/Base'
import { semChaves, useFiltros } from '../hooks/useFiltros'
import { fmtData, fmtDia, fmtInt } from '../util/formato'

export type ItemNav = { rotulo: string; para: string }

/** Telas de cada frente (docs/05). Os links das frentes levam os filtros da URL junto. */
export const FRENTES: { n: 1 | 2 | 3; curto: string; nome: string; raiz: string; telas: ItemNav[] }[] = [
  { n: 1, curto: 'Comunicações', nome: 'Auditoria das comunicações', raiz: '/f1',
    telas: [{ rotulo: 'Painel', para: '/f1' }, { rotulo: 'Rupturas', para: '/f1/rupturas' }, { rotulo: 'Agente', para: '/f1/agente' }] },
  { n: 2, curto: 'Churn', nome: 'Clusterização do churn',  raiz: '/f2',
    telas: [{ rotulo: 'Painel', para: '/f2' }, { rotulo: 'Parceiros', para: '/f2/parceiros' }, { rotulo: 'Agente', para: '/f2/agente' }] },
  { n: 3, curto: 'Funeral', nome: 'Funeral das ordens', raiz: '/f3',
    telas: [{ rotulo: 'Painel', para: '/f3' }, { rotulo: 'Régua reversa', para: '/f3/regua' }, { rotulo: 'Curva', para: '/f3/curva' }, { rotulo: 'Agente', para: '/f3/agente' }] },
]

/** Telas de apoio, agrupadas como as frentes para o topo caber: a base e o que muda o calculo; os lotes e o que veio deles. */
export const APOIO: { curto: string; nome: string; telas: ItemNav[] }[] = [
  { curto: 'Base', nome: 'Base e parâmetros',
    telas: [{ rotulo: 'Dados', para: '/dados' }, { rotulo: 'Cobertura', para: '/cobertura' }, { rotulo: 'Parâmetros', para: '/parametros' }] },
  { curto: 'Lotes', nome: 'Lotes e medida',
    telas: [{ rotulo: 'Integrações', para: '/integracoes' }, { rotulo: 'Medida', para: '/medida' }] },
]

/**
 * Moldura de todas as telas internas (docs/12, secao 3): topo escuro com marca, navegacao, etiqueta "Base fictícia",
 * usuario e "Sair"; linha de contexto com a data de corte e a ultima carga; e, dentro de uma frente, as telas dela.
 */
export function Shell() {
  const { usuario, sair } = useSessao()
  const { estado, ficticia } = useBase()
  const { query } = useFiltros()
  const loc = useLocation()
  const nav = useNavigate()
  // /ponto/:n pertence a frente do ponto (1 a 5, 6 a 10, 11 a 15); a ordem aberta de uma lista (?ponto=n) tambem
  const ponto = /^\/ponto\/(\d+)/.exec(loc.pathname)?.[1]
    ?? (loc.pathname.startsWith('/ordem/') ? new URLSearchParams(loc.search).get('ponto') : null)
  const frente = ponto && Number(ponto) >= 1 ? FRENTES[Math.min(2, Math.floor((Number(ponto) - 1) / 5))]
    : FRENTES.find(f => loc.pathname === f.raiz || loc.pathname.startsWith(f.raiz + '/'))
  const apoio = frente ? undefined
    : APOIO.find(g => g.telas.some(t => loc.pathname === t.para || loc.pathname.startsWith(t.para + '/')))
  // grupo e periodo so valem dentro de um ponto: a navegacao entre telas leva os outros filtros
  const fora = semChaves(query)
  const q = fora ? `?${fora}` : ''

  // Nova tela comeca do topo; mudar so o filtro (a query) nao mexe na rolagem.
  useEffect(() => { window.scrollTo(0, 0) }, [loc.pathname])
  // No celular o menu rola de lado: o item ativo vem para a vista.
  useEffect(() => {
    document.querySelector('.topo-nav a.active')?.scrollIntoView({ block: 'nearest', inline: 'nearest' })
  }, [frente, apoio])

  return (
    <div className="app">
      <a className="pular" href="#conteudo">Pular para o conteúdo</a>
      <header className="topo">
        <Link to="/" className="marca" aria-label="Recupera+, página inicial">
          <img src={`${import.meta.env.BASE_URL}eng-logo-full-light.svg`} alt="Eng" />
          <span className="marca-sep" aria-hidden="true" />
          <span className="marca-nome">Recupera<b>+</b></span>
        </Link>
        <nav className="topo-nav" aria-label="Principal">
          <NavLink to="/" end>Início</NavLink>
          {FRENTES.map(f => (
            <NavLink key={f.n} to={`${f.raiz}${q}`} className={() => (frente?.n === f.n ? 'active' : '')}>
              <span className="topo-n">{f.n}</span>{f.curto}
            </NavLink>
          ))}
          <span className="topo-nav-sep" aria-hidden="true" />
          {APOIO.map(g => (
            <NavLink key={g.curto} to={g.telas[0].para} className={() => (apoio === g ? 'active' : '')}>{g.curto}</NavLink>
          ))}
        </nav>
        <div className="topo-dir">
          {ficticia && <span className="etiqueta-ficticia" title="Dados gerados para demonstração. Não são da operação da Vivo.">Base fictícia</span>}
          <span className="topo-usuario" title={usuario?.login}>{usuario?.nome}</span>
          <button className="topo-sair" onClick={async () => { await sair(); nav('/entrar') }}>Sair</button>
        </div>
      </header>

      <div className="contexto">
        <div className="contexto-esq">
          {frente ? (
            <>
              <span className="contexto-frente">Frente {frente.n} <i aria-hidden="true">/</i> {frente.nome}</span>
              <nav className="abas" aria-label={`Telas da frente ${frente.n}`}>
                {frente.telas.map(t => <NavLink key={t.para} to={`${t.para}${q}`} end>{t.rotulo}</NavLink>)}
              </nav>
            </>
          ) : apoio ? (
            <>
              <span className="contexto-frente">{apoio.nome}</span>
              <nav className="abas" aria-label={`Telas de ${apoio.curto}`}>
                {apoio.telas.map(t => <NavLink key={t.para} to={t.para}>{t.rotulo}</NavLink>)}
              </nav>
            </>
          ) : <span className="contexto-frente">Logística reversa <i aria-hidden="true">/</i> HGU e decodificador</span>}
        </div>
        <dl className="contexto-meta">
          {estado && !estado.vazia ? (
            <>
              <div><dt>Data de corte</dt><dd>{fmtDia(estado.dataCorte)}</dd></div>
              <div><dt>Última carga</dt><dd>{fmtData(estado.ultimaCargaEm)}</dd></div>
              <div><dt>Ordens</dt><dd>{fmtInt(estado.ordens)}</dd></div>
            </>
          ) : estado ? <div><dt>Base</dt><dd>nenhuma carregada</dd></div> : null}
        </dl>
      </div>

      <main id="conteudo" className="conteudo" key={loc.pathname}>
        <Outlet />
      </main>

      <footer className="rodape">
        <span>Recupera+ · Engineering do Brasil para a Logística Reversa da Vivo</span>
        <span>A ferramenta analisa e prepara listas. Quem executa é a operação, pelo canal de hoje.</span>
      </footer>
    </div>
  )
}
