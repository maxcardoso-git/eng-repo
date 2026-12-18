import { useEffect, useMemo, useState } from 'react'
import { slugDe } from '../util/situacao'
import { enviarA } from './Tema'
import { Link, Navigate, useLocation, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { api, type ColunaPropria, type LinhaOrdem, type ListaOrdens as DadosLista } from '../api/client'
import { BarraFiltros } from '../components/BarraFiltros'
import { Aguardando, Carregando, DeOndeVem, Erro, SemBase, Vazio } from '../components/Estados'
import { useBase } from '../contexto/Base'
import { rotuloValor, useFiltros, type Filtros } from '../hooks/useFiltros'
import { fmtDia, fmtInt, fmtPct } from '../util/formato'
import { ConfirmarEnvio } from '../components/ConfirmarEnvio'

const POR_PAGINA = 25
/** Chaves do recorte da lista (docs/15, secao 5.6): ficam na URL, fora dos filtros. */
export const CHAVES_RECORTE = ['situacao', 'quadro', 'linha', 'aberto', 'ordenar', 'direcao'] as const
const msg = (e: unknown) => (e instanceof Error ? e.message : String(e))

/** Onde a lista leva a ordem, para a trilha da tela da ordem voltar ao mesmo lugar. */
export type DeOndeVeio = { lista: string; titulo: string; tema: string; temaDestino: string }

/** O que os filtros da barra dizem, em frase: "todo o período · todas as regiões, parceiros e tipos". */
export function filtrosEmFrase(f: Filtros) {
  const partes: string[] = []
  if (f.de?.length || f.ate?.length) {
    const de = f.de?.[0] ? rotuloValor('de', f.de[0]) : 'o início'
    const ate = f.ate?.[0] ? rotuloValor('ate', f.ate[0]) : 'a última carga'
    partes.push(`desconexão de ${de} a ${ate}`)
  } else partes.push('todo o período')
  const outros = (['cluster', 'parceiro', 'situacaoCliente'] as const).filter(k => f[k]?.length)
  if (outros.length === 0) partes.push('todas as regiões, parceiros e tipos')
  else outros.forEach(k => partes.push(f[k]!.map(v => rotuloValor(k, v)).join(', ')))
  if (f.faixaIdade?.length) partes.push(f.faixaIdade.map(v => rotuloValor('faixaIdade', v)).join(', '))
  return partes.join(' · ')
}

/** /ponto/:n/lista dos links antigos vira a lista unica, com a situacao no recorte. */
export function ListaDoPonto() {
  const { n = '' } = useParams()
  const { search } = useLocation()
  const p = new URLSearchParams(search)
  p.set('situacao', slugDe(n))
  return <Navigate to={`/ordens?${p.toString()}`} replace />
}

/** /ponto/:n dos links antigos vira /situacao/nome (sem numero no endereco). */
export function PontoAntigo() {
  const { n = '' } = useParams()
  const { search } = useLocation()
  return <Navigate to={`/situacao/${slugDe(n)}${search}`} replace />
}

/**
 * Lista de ordens (docs/15, secao 5.6; esboco telas/v4/06). A mesma tela para todos os cliques: a situacao de um gatilho,
 * um grupo da Visao geral ou as ordens dos filtros. Ordenacao por qualquer coluna (no servidor), paginacao, CSV com as
 * mesmas linhas, e clique na linha abre a ordem.
 */
export function ListaOrdens() {
  const [params, setParams] = useSearchParams()
  const { query, filtros, limpar } = useFiltros()
  const { estado, ficticia } = useBase()
  const nav = useNavigate()
  const local = useLocation()
  const [pagina, setPagina] = useState(0)
  const [r, setR] = useState<DadosLista | null>(null)
  const [erro, setErro] = useState<string | null>(null)
  const [lote, setLote] = useState(false)

  const recorte = useMemo(() => {
    const p = new URLSearchParams(query)
    for (const k of CHAVES_RECORTE) { const v = params.get(k); if (v) p.set(k, v) }
    return p.toString()
  }, [query, params])

  useEffect(() => { setPagina(0) }, [recorte])
  useEffect(() => {
    let vivo = true
    setErro(null)
    api.ordens(`${recorte}${recorte ? '&' : ''}pagina=${pagina}&limite=${POR_PAGINA}`)
      .then(d => { if (vivo) setR(d) })
      .catch(e => { if (vivo) { setErro(msg(e)); setR(null) } })
    return () => { vivo = false }
  }, [recorte, pagina, estado?.ultimaCargaEm])

  if (estado?.vazia) return <SemBase />
  if (erro && !r) return <Erro mensagem={erro} titulo="Não foi possível abrir a lista" />
  if (!r) return <Carregando linhas={10} rotulo="Carregando a lista de ordens" />

  const ordenar = params.get('ordenar')
  const direcao = params.get('direcao') === 'desc' ? 'desc' : 'asc'
  const ordenarPor = (chave: string) => {
    const p = new URLSearchParams(params)
    if (ordenar === chave) p.set('direcao', direcao === 'asc' ? 'desc' : 'asc')
    else { p.set('ordenar', chave); p.set('direcao', chave === 'potencial' || chave === 'fase' ? 'desc' : 'asc') }
    setParams(p)
  }
  const voltarOrdemPadrao = () => { const p = new URLSearchParams(params); p.delete('ordenar'); p.delete('direcao'); setParams(p) }

  const q = query ? `?${query}` : ''
  const sit = r.situacao
  const frente = sit?.frente ?? 1
  const de = r.total === 0 ? 0 : pagina * POR_PAGINA + 1
  const ate = Math.min(r.total, (pagina + 1) * POR_PAGINA)
  const veio: DeOndeVeio = { lista: local.pathname + local.search, titulo: r.titulo, tema: r.origem.tema, temaDestino: r.origem.destino }
  const abrirOrdem = (o: string) => nav(`/ordem/${encodeURIComponent(o)}${q}`, { state: veio })
  const perguntar = () => {
    const p = new URLSearchParams(query)
    p.set('pergunta', sit ? `Resuma a situação "${sit.nome}" com os filtros atuais` : `Resuma a lista "${r.titulo}" com os filtros atuais`)
    nav(`/f${frente}/agente?${p.toString()}`)
  }
  const temOrdenacao = (chave: string) => ordenar === chave ? (direcao === 'desc' ? ' ▾' : ' ▴') : ''
  const Th = ({ chave, children, n }: { chave: string; children: string; n?: boolean }) => (
    <th className={n ? 'n' : undefined} aria-sort={ordenar === chave ? (direcao === 'desc' ? 'descending' : 'ascending') : 'none'}>
      <button className="th-ordem" onClick={() => ordenarPor(chave)}>{children}{temOrdenacao(chave)}</button>
    </th>
  )

  return (
    <>
      <nav className="trilha" aria-label="Caminho">
        <Link to={`${r.origem.destino}${q}`}>{r.origem.tema}</Link><span aria-hidden="true">/</span>
        {r.origem.bloco && <><span>{r.origem.bloco}</span><span aria-hidden="true">/</span></>}
        <b>Lista de ordens</b>
      </nav>
      <header className="lo-cab">
        <h1>{r.titulo}</h1>
        <p className="lo-sub">
          {fmtInt(r.total)} {r.total === 1 ? 'ordem' : 'ordens'}{r.recorte.aberto === '1' || sit ? ' em aberto' : ''} · {filtrosEmFrase(filtros)}
        </p>
        {sit?.acao && <p className="lo-acao">Ação sugerida: {sit.acao}{sit.destinoRotulo ? `. Destino: ${sit.destinoRotulo}.` : '.'}</p>}
        <div className="lo-botoes">
          {sit && !r.aguarda && r.total > 0 && (
            <button className="btn" onClick={() => setLote(true)}>
              {enviarA(sit.destinoRotulo)}
            </button>
          )}
          <a className="btn btn-o" href={api.csvOrdens(recorte)} download>Exportar{ficticia ? ' (base fictícia)' : ''}</a>
          <button className="btn btn-o" onClick={perguntar}>Perguntar ao agente</button>
        </div>
      </header>

      <BarraFiltros chaves={[]} opcoes={{}} />

      {r.aguarda ? (
        <div style={{ marginTop: 28 }}>
          <Aguardando titulo="Classificação dos parceiros" pergunta="docs/06, dúvidas de 17/12/2026"
                      texto={`${r.aguarda} A classificação é feita em Administração, Regras e parâmetros, quando a Vivo informar.`} />
        </div>
      ) : (
        <>
          <div className="lo-resumo">
            {r.resumo.map(x => <div key={x.rotulo}><b>{fmtInt(x.valor)}</b><span>{x.rotulo}</span></div>)}
          </div>

          {erro && <div style={{ marginTop: 16 }}><Erro mensagem={erro} /></div>}
          {r.total === 0 ? (
            <Vazio acao={<button className="btn btn-o" onClick={() => limpar()}>Limpar os filtros</button>} />
          ) : (
            <div className="tab-rolagem">
              <table className="lo-tab">
                <thead>
                  <tr>
                    <Th chave="ordem">Ordem</Th>
                    <Th chave="desconexao">Desconexão</Th>
                    <Th chave="cidade">Cidade</Th>
                    <Th chave="parceiro">Parceiro atual</Th>
                    <Th chave="tipo">Tipo</Th>
                    {r.colunas.map(c => <Th key={c.chave} chave={c.chave} n={c.tipo === 'n'}>{c.rotulo}</Th>)}
                    <Th chave="fase">Fase</Th>
                    <Th chave="potencial" n>Potencial</Th>
                    <th>Por que está aqui</th>
                    <th aria-hidden="true" />
                  </tr>
                </thead>
                <tbody>
                  {r.linhas.map(l => (
                    <tr key={l.ordem} tabIndex={0} onClick={() => abrirOrdem(l.ordem)} onKeyDown={e => { if (e.key === 'Enter') abrirOrdem(l.ordem) }}>
                      <td className="lo-ordem">{l.ordem}</td>
                      <td>{fmtDia(l.desconexao)}</td>
                      <td>{l.cidade}{l.uf ? `, ${l.uf}` : ''}</td>
                      <td>{l.parceiroAtual}</td>
                      <td>{l.tipo}</td>
                      {r.colunas.map(c => <td key={c.chave} className={c.tipo === 'n' ? 'n' : undefined}><Celula c={c} v={l.extras[c.chave]} /></td>)}
                      <td>{l.fase}</td>
                      <td className="n"><Potencial l={l} /></td>
                      <td className="lo-motivo">{l.motivo}</td>
                      <td className="vg-seta" aria-hidden="true">→</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {r.total > 0 && (
            <div className="paginas">
              <span>
                Mostrando {fmtInt(de)} a {fmtInt(ate)} de {fmtInt(r.total)}
                {ordenar ? <> · ordenada pela coluna escolhida · <button className="lnk" onClick={voltarOrdemPadrao}>voltar à ordem da lista</button></>
                  : <> · {r.ordenacaoPadrao} · a lista também ordena pelo potencial</>}
              </span>
              <span style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                <span className="lo-dica">Clique numa ordem para ver o histórico completo</span>
                <button className="btn btn-o btn-p" disabled={pagina === 0} onClick={() => setPagina(x => x - 1)}>Anterior</button>
                <button className="btn btn-o btn-p" disabled={ate >= r.total} onClick={() => setPagina(x => x + 1)}>Próxima</button>
              </span>
            </div>
          )}
        </>
      )}
      <DeOndeVem campos={r.campos} regra={r.regra} fonte={r.fonte} />

      {lote && sit && <ConfirmarEnvio situacao={sit} query={query} origem="LISTA" aoFechar={() => setLote(false)} />}
    </>
  )
}

function Celula({ c, v }: { c: ColunaPropria; v: unknown }) {
  if (c.tipo === 'simnao') return v == null ? <span className="nao">Não</span> : <>Sim</>
  if (v == null) return null
  if (c.tipo === 'data') return <>{fmtDia(String(v))}</>
  if (c.tipo === 'n') return <>{fmtInt(Number(v))}</>
  return <>{String(v)}</>
}

/** Potencial observado (docs/15, secao 5.9): percentual, "sem visita" ou "amostra pequena". Coletada: vazio. */
export function Potencial({ l }: { l: Pick<LinhaOrdem, 'coletado' | 'potencial' | 'potencialFonte'> }) {
  if (l.coletado) return null
  if (l.potencialFonte === 'SEM_VISITA') return <span className="apagado">sem visita</span>
  if (l.potencialFonte === 'AMOSTRA_PEQUENA') return <span className="apagado">amostra pequena</span>
  return <>{fmtPct(l.potencial)}</>
}
