import { Link } from 'react-router-dom'
import { slugDe } from '../util/situacao'
import { api, type Situacao } from '../api/client'
import { Carregando, Erro, SemBase } from '../components/Estados'
import { useBase } from '../contexto/Base'
import { useDados } from '../hooks/useDados'
import { useFiltros } from '../hooks/useFiltros'
import { fmtInt } from '../util/formato'
import { filtrosEmFrase } from './ListaOrdens'
import { comRecorte } from './VisaoGeral'

/**
 * Todas as situacoes (docs/15, secoes 5.1 e 6), agrupadas por tema, com as mesmas colunas dos gatilhos: situacao
 * encontrada, ordens, acao sugerida e destino. O nome abre a analise da situacao; a quantidade abre a lista.
 */
export function Situacoes() {
  const { query, filtros } = useFiltros()
  const { estado } = useBase()
  const { dados: d, erro } = useDados(() => api.situacoes(query), `${query}|${estado?.ultimaCargaEm ?? ''}`)
  const q = query ? `?${query}` : ''

  if (estado?.vazia) return <SemBase />
  if (erro && !d) return <Erro mensagem={erro} />
  if (!d) return <Carregando linhas={10} rotulo="Carregando as situações" />

  return (
    <>
      <nav className="trilha" aria-label="Caminho">
        <Link to={`/${q}`}>Visão geral</Link><span aria-hidden="true">/</span><b>Todas as situações</b>
      </nav>
      <header className="lo-cab">
        <h1>Todas as situações</h1>
        <p className="lo-sub">{filtrosEmFrase(filtros)}</p>
      </header>
      {d.temas.map(t => (
        <section key={t.frente} className="secao">
          <div className="vg-titulo"><h2>{t.tema}</h2><Link className="lnk" to={`/f${t.frente}${q}`}>Abrir o tema</Link></div>
          <table className="sit-tab">
            <thead>
              <tr><th>Situação encontrada</th><th className="n">Ordens</th><th>Ação sugerida</th><th>Destino</th></tr>
            </thead>
            <tbody>
              {t.situacoes.map(s => (
                <tr key={s.numero}>
                  <td><Link className="sit-nome" to={`/situacao/${slugDe(s.numero)}${q}`}>{s.nome}</Link></td>
                  <td className="n"><Quantidade s={s} query={query} /></td>
                  <td>{s.acao}</td>
                  <td>{s.destino}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      ))}
    </>
  )
}

function Quantidade({ s, query }: { s: Situacao; query: string }) {
  if (s.aguarda) return <span className="apagado">{s.aguarda}</span>
  if (s.ordens == null) return <span className="apagado">em construção</span>
  if (!s.contaOrdens) return <Link to={`/situacao/${slugDe(s.numero)}${query ? `?${query}` : ''}`}>{fmtInt(s.valor ?? 0)} {s.unidade}</Link>
  return <Link to={`/ordens?${comRecorte(query, { situacao: s.slug })}`}>{fmtInt(s.ordens)}</Link>
}
