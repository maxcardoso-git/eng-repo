import { Fragment } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api, type LinhaQuadro, type QuadroVisao, type ResumoCarga } from '../api/client'
import { BarraFiltros } from '../components/BarraFiltros'
import { Carregando, DeOndeVem, Erro, SemBase } from '../components/Estados'
import { useBase } from '../contexto/Base'
import { useDados } from '../hooks/useDados'
import { useFiltros } from '../hooks/useFiltros'
import { fmtDia, fmtInt, fmtPct } from '../util/formato'

const FASES = ['Recuperação interna', 'Backlog com parceiros especializados', 'Bloqueio e controle', 'Baixa definitiva']

/** Junta a query dos filtros com o recorte da lista de ordens. */
export function comRecorte(query: string, recorte: Record<string, string>) {
  const p = new URLSearchParams(query)
  for (const [k, v] of Object.entries(recorte)) p.set(k, v)
  return p.toString()
}

/** Texto com **negrito** marcado pela API (resumo da carga). */
function ComNegrito({ texto }: { texto: string }) {
  return <>{texto.split('**').map((t, i) => (i % 2 ? <b key={i}>{t}</b> : <Fragment key={i}>{t}</Fragment>))}</>
}

/** Barra das quatro fases de uma linha, na escala do maior "em aberto" do quadro. */
export function BarraFases({ fases, escala }: { fases: number[]; escala: number }) {
  const total = fases.reduce((a, b) => a + b, 0)
  return (
    <span className="bfases" aria-label={fases.map((n, i) => `${FASES[i]}: ${fmtInt(n)}`).join('; ')}>
      <span className="bfases-in" style={{ width: `${escala ? (total / escala) * 100 : 0}%` }}>
        {fases.map((n, i) => n > 0 && <span key={i} className={`bf bf${i}`} style={{ flexGrow: n }} />)}
      </span>
    </span>
  )
}

/**
 * Visao geral (docs/15, secao 5.1; esboco telas/v4/01). Quantas ordens estao em aberto e como se distribuem: faixa de topo,
 * resumo da carga, fases do fluxo de baixa (clique filtra a tela inteira pela fase), sete quadros (clique na linha abre a
 * lista das em aberto do grupo) e as cinco situacoes com mais ordens.
 */
export function VisaoGeral() {
  const { query, setFiltro, estaAtivo } = useFiltros()
  const { estado, ficticia } = useBase()
  const nav = useNavigate()
  const { dados: d, erro } = useDados(() => api.visaoGeral(query), `${query}|${estado?.ultimaCargaEm ?? ''}`)

  if (estado?.vazia) return <SemBase />
  if (erro && !d) return <Erro mensagem={erro} />
  if (!d) return <Carregando linhas={8} rotulo="Carregando a visão geral" />
  if (d.vazia) return <SemBase />

  const abrir = (recorte: Record<string, string>) => nav(`/ordens?${comRecorte(query, recorte)}`)
  const totalFases = d.fases.reduce((a, f) => a + f.abertas, 0)

  return (
    <>
      <section className="vg-hero" aria-label="Ordens em aberto">
        <div className="vg-hero-txt">
          <div className="vg-kicker">Logística reversa · posição em {fmtDia(d.dataCorte)}</div>
          <div className="vg-grande">{fmtInt(d.abertas)}</div>
          <div className="vg-legenda">ordens ainda sem equipamento devolvido</div>
        </div>
        <dl className="vg-lado">
          <div><dd>{fmtInt(d.ordens)}</dd><dt>desconexões na base</dt></div>
          <div><dd>{fmtInt(d.coletadas)}</dd><dt>já coletadas · {fmtPct(d.taxaColeta)}</dt></div>
        </dl>
      </section>

      <div className="vg-recorte"><BarraFiltros chaves={[]} opcoes={{}} /></div>

      {d.resumoCarga && <Resumo r={d.resumoCarga} query={query} />}

      <section className="secao">
        <div className="vg-titulo">
          <h2>Em que fase do fluxo de baixa elas estão</h2>
          <span>Clique numa fase para ver a tela inteira só com ela</span>
        </div>
        <div className="vg-fases">
          {d.fases.map((f, i) => {
            const ativa = estaAtivo('faixaIdade', f.faixa)
            return (
              <button key={f.faixa} className={`vg-fase${ativa ? ' ativa' : ''}`} style={{ flexGrow: Math.max(f.abertas, totalFases * 0.06) }}
                      aria-pressed={ativa} onClick={() => setFiltro('faixaIdade', f.faixa)}>
                <span className={`vg-fase-barra bf${i}`} />
                <span className="vg-fase-n">{fmtInt(f.abertas)}</span>
                <span className="vg-fase-nome">{f.nome}</span>
                <span className="vg-fase-meses">{f.meses}</span>
              </button>
            )
          })}
        </div>
        <DeOndeVem campos={['DATA_DESCONEXAO', 'COLETADO']} regra={d.fasesRegra} fonte="ordem" />
      </section>

      <section className="secao">
        <div className="vg-titulo">
          <h2>Como as ordens em aberto se distribuem</h2>
          <span>Clique numa linha para abrir as ordens daquele grupo</span>
        </div>
        <div className="vg-legenda-fases">
          {FASES.map((f, i) => <span key={f}><i className={`bf${i}`} />{f}</span>)}
        </div>
        <div className="vg-quadros">
          {d.quadros.map(q => <QuadroDistribuicao key={q.codigo} q={q} abrir={abrir} />)}
          <div className="vg-quadro vg-acao">
            <h3>O que pede ação agora</h3>
            <ul>
              {d.situacoes.map(s => (
                <li key={s.numero}>
                  <Link to={`/ordens?${comRecorte(query, { situacao: s.slug })}`}>
                    <span>{s.nome}</span><b>{fmtInt(s.ordens)}</b>
                  </Link>
                </li>
              ))}
              <li className="vg-todas"><Link to={`/situacoes${query ? `?${query}` : ''}`}><span>Ver todas as situações</span><i aria-hidden="true">→</i></Link></li>
            </ul>
          </div>
        </div>
        <DeOndeVem campos={d.campos} fonte={d.fonte}
                   regra="Cada quadro agrupa as ordens da base pelos filtros da barra: na base, percentual com COLETADO = SIM e as em aberto divididas por fase. O último resultado da visita conta só as em aberto; sem resultado, ainda não visitada." />
      </section>
      {ficticia && <p className="vg-nota">Base fictícia, no layout das bases da Vivo.</p>}
    </>
  )
}

function Resumo({ r, query }: { r: ResumoCarga; query: string }) {
  return (
    <section className="vg-resumo" aria-label="Resumo da carga">
      <div className="vg-resumo-sobre">
        <b>Resumo da carga</b>
        <span>{r.origem && r.origem !== 'regra' ? `escrito pelo ${r.origem} sobre os números calculados` : 'calculado a partir das cargas'} · compara com a carga de {fmtDia(r.anterior)}{r.baseInteira ? ' · base inteira, sem os filtros' : ''}</span>
      </div>
      <ul>
        {r.linhas.map((l, i) => (
          <li key={i}>
            <Link to={l.link ?? `/ordens?${comRecorte(r.baseInteira ? '' : query, l.destino)}`}>
              <span><ComNegrito texto={l.texto} /></span><i aria-hidden="true">→</i>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  )
}

function QuadroDistribuicao({ q, abrir }: { q: QuadroVisao; abrir: (r: Record<string, string>) => void }) {
  const escala = Math.max(1, ...q.linhas.map(l => l.abertas))
  const recorte = (l: LinhaQuadro) => ({ quadro: q.codigo, linha: l.valor ?? '', aberto: '1' })
  return (
    <div className="vg-quadro">
      <h3>{q.titulo}</h3>
      <table className="vg-tab">
        <thead>
          <tr>
            <th>{q.coluna}</th>
            <th className="n">{q.soAbertas ? '' : 'Na base'}</th>
            <th>{q.soAbertas ? '' : 'Já coletadas'}</th>
            <th colSpan={2}>Em aberto, por fase</th>
            <th aria-hidden="true" />
          </tr>
        </thead>
        <tbody>
          {q.linhas.map(l => (
            <tr key={l.valor ?? '-'} tabIndex={0} onClick={() => abrir(recorte(l))}
                onKeyDown={e => { if (e.key === 'Enter') abrir(recorte(l)) }}>
              <td><b>{l.rotulo}</b>{l.sub && <span>{l.sub}</span>}</td>
              <td className="n">{q.soAbertas ? '' : fmtInt(l.ordens)}</td>
              <td className="vg-taxa">{!q.soAbertas && <><span>{fmtPct(l.taxaColeta)}</span><i><em style={{ width: `${l.taxaColeta ?? 0}%` }} /></i></>}</td>
              <td className="n vg-abertas">{fmtInt(l.abertas)}</td>
              <td className="vg-barra"><BarraFases fases={l.fases} escala={escala} /></td>
              <td className="vg-seta" aria-hidden="true">→</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
