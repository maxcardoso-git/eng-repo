import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type AtalhosAgente, type RespostaAgente } from '../api/client'
import { useBase } from '../contexto/Base'
import { rotuloValor, type Chave } from '../hooks/useFiltros'
import { fmtDia, fmtInt } from '../util/formato'
import { Janela } from './Janela'

const msg = (e: unknown) => (e instanceof Error ? e.message : String(e))

/**
 * Agente ciente da tela (docs/15, secao 9.1): painel lateral, sem trocar de tela. A cada pergunta, a tela informa qual
 * tela esta aberta, os filtros e a carga em uso; o painel mostra isso em "O agente esta vendo". Toda resposta termina com
 * a origem.
 */
export function PainelAgente({ frente, tela, query, filtros, aoFechar }:
  { frente: 1 | 2 | 3; tela: string; query: string; filtros: Record<string, string[]>; aoFechar: () => void }) {
  const { estado } = useBase()
  const [pergunta, setPergunta] = useState('')
  const [respostas, setRespostas] = useState<RespostaAgente[]>([])
  const [atalhos, setAtalhos] = useState<AtalhosAgente | null>(null)
  const [erro, setErro] = useState<string | null>(null)
  const [enviando, setEnviando] = useState(false)

  useEffect(() => { api.atalhosAgente(frente, query).then(setAtalhos).catch(() => setAtalhos(null)) }, [frente, query])

  async function perguntar(p: string) {
    if (!p.trim()) return
    setEnviando(true); setErro(null)
    try { const r = await api.agente(frente, p, query, tela); setRespostas(rs => [r, ...rs]); setPergunta('') }
    catch (e) { setErro(msg(e)) } finally { setEnviando(false) }
  }
  const chips = Object.entries(filtros).flatMap(([k, vs]) => vs.map(v => rotuloValor(k as Chave, v)))

  return (
    <Janela titulo="Agente" sub="Explica os números e prepara rascunhos. Não envia, não decide baixa." gaveta aoFechar={aoFechar}>
      <div className="ag-vendo">
        <span className="ce-rot">O agente está vendo</span>
        <p><b>{tela}</b></p>
        <p>{chips.length ? chips.join(' · ') : 'Sem filtro: base inteira'}</p>
        <p>Carga com dados até {estado?.dataCorte ? fmtDia(estado.dataCorte) : 'nenhuma'}{estado?.tipo === 'FICTICIA' ? ', base fictícia' : ''}</p>
      </div>
      <form className="ag-form" onSubmit={e => { e.preventDefault(); perguntar(pergunta) }}>
        <label className="sr" htmlFor="ag-pergunta">Pergunta</label>
        <textarea id="ag-pergunta" rows={3} value={pergunta} maxLength={500} onChange={e => setPergunta(e.target.value)}
                  placeholder="Pergunte sobre o que está na tela" />
        <button className="btn" disabled={enviando || !pergunta.trim()}>{enviando ? 'Pensando…' : 'Perguntar'}</button>
      </form>
      {erro && <p className="aviso" role="alert">{erro}</p>}
      {atalhos && atalhos.atalhos.length > 0 && (
        <ul className="ag-atalhos">
          {atalhos.atalhos.slice(0, respostas.length ? 3 : 5).map(a => <li key={a.pergunta}><button className="lnk" onClick={() => perguntar(a.pergunta)}>{a.pergunta}</button></li>)}
        </ul>
      )}
      {respostas.map((r, i) => (
        <article key={i} className="ag-resposta">
          <p className="ag-p">{r.pergunta}</p>
          <p className="ag-r">{r.resposta}</p>
          {r.aviso && <p className="nota">{r.aviso}</p>}
          {r.tabela && <>
            <table className="t ag-tab">
              <thead><tr>{r.tabela.colunas.map((c, j) => <th key={c} className={j ? 'n' : ''}>{c}</th>)}</tr></thead>
              <tbody>{r.tabela.linhas.map((l, j) => <tr key={j}>{l.map((v, x) => <td key={x} className={x ? 'n' : ''}>{v}</td>)}</tr>)}</tbody>
            </table>
            <div className="acoes-linha">
              <Link className="btn btn-o btn-p" to={r.tabela.mostrar} onClick={aoFechar}>Mostrar na tela</Link>
              {r.tabela.abrir && <Link className="btn btn-o btn-p" to={r.tabela.abrir} onClick={aoFechar}>Abrir as ordens</Link>}
              {r.tabela.exportar != null && <a className="btn btn-o btn-p" href={api.csvOrdens(r.tabela.exportar)} download>Exportar</a>}
            </div>
          </>}
          {r.links.length > 0 && <p>{r.links.map(l => <Link key={l.para} className="lnk" to={l.para} onClick={aoFechar}>{l.rotulo}</Link>)}</p>}
          <p className="nota">Origem: {r.fontes.join(', ') || 'base por ordem'}{estado?.dataCorte ? `, dados até ${fmtDia(estado.dataCorte)}` : ''}{estado?.tipo === 'FICTICIA' ? ', base fictícia' : ''}; {r.tabela?.ordens != null ? `${fmtInt(r.tabela.ordens)} ordens; ` : ''}{r.todaBase ? 'base inteira' : chips.length ? `filtro ${chips.join(', ')}` : 'sem filtro'};
            {r.ordens.length ? ` ${r.ordens.length} ordens citadas;` : ''} campos {r.campos.join(', ')}. {r.rotuloModo}.</p>
        </article>
      ))}
    </Janela>
  )
}
