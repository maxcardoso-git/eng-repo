import { useState } from 'react'
import { Link } from 'react-router-dom'
import type { Parametro, Quadro, QuadroLinha, ResumoPonto, TipoColuna } from '../api/client'
import { semChaves, useFiltros, type Chave } from '../hooks/useFiltros'
import { fmtDec, fmtInt, fmtPct } from '../util/formato'

/** Pecas comuns das telas de ponto (T5, T13) e dos cartoes nos paineis (T3, T8, T11). */

export const AVISO_OBSERVADO = 'Comparação observada na base. Indica onde olhar; não prova causa.'

export function fmtValor(v: number | string | null | undefined, tipo: TipoColuna) {
  if (v == null || v === '') return ''
  if (typeof v === 'string') return v
  switch (tipo) {
    case 'int': return fmtInt(v)
    case 'pct': return fmtPct(v)
    case 'dec': return fmtDec(v)
    case 'pp': return `${v > 0 ? '+' : ''}${fmtDec(v, 1)} p.p.`
    default: return String(v)
  }
}

/** Cartao de um ponto no painel da frente: o numero, o que ele conta, e os dois caminhos (analise e lista). */
export function CartaoDePonto({ p }: { p: ResumoPonto }) {
  const { query } = useFiltros()
  const q = semChaves(query)
  const sufixo = q ? `?${q}` : ''
  const num = String(p.numero).padStart(2, '0')
  if (!p.pronto || !p.cartao) {
    return (
      <article className="cartao cartao-quieto">
        <div className="cartao-n">Ponto {num}</div>
        <h3>{p.nome}</h3>
        <div className="cartao-v cartao-v-quieto">Em construção</div>
        <p className="cartao-nota">A análise deste ponto entra numa próxima entrega.</p>
      </article>
    )
  }
  return (
    <article className="cartao">
      <div className="cartao-n">Ponto {num}</div>
      <h3>{p.nome}</h3>
      <div className="cartao-v">{fmtInt(p.cartao.valor)} <span>{p.cartao.unidade}</span></div>
      <p className="cartao-rot">{p.cartao.rotulo}</p>
      <p className="cartao-nota">{p.cartao.nota}</p>
      <div className="cartao-acoes">
        <Link className="btn btn-p" to={`/ponto/${p.numero}${sufixo}`}>Abrir análise</Link>
        <Link className="lnk" to={`/ponto/${p.numero}/lista${sufixo}`}>Ver lista{p.lista != null ? ` (${fmtInt(p.lista)})` : ''}</Link>
      </div>
    </article>
  )
}

export function CartoesDePonto({ pontos }: { pontos: ResumoPonto[] }) {
  return <div className="cartoes">{pontos.map(p => <CartaoDePonto key={p.numero} p={p} />)}</div>
}

/**
 * Quadro comparativo de um ponto: barra da coluna principal e a tabela com as demais. Linha com filtro filtra a tela
 * inteira (setFiltro) e vira chip; nao navega. Destaque em rosa, com a palavra escrita; amostra pequena aparece como tal.
 * Quadro longo (perfis do ponto 10) mostra as primeiras linhas e abre o resto num botao; linha em destaque ou filtrada
 * aparece sempre, para o filtro escolhido nunca ficar escondido.
 */
const LINHAS_VISIVEIS = 12

export function QuadroDePonto({ q, chavesValidas }: { q: Quadro; chavesValidas: readonly string[] }) {
  const { setFiltro, estaAtivo } = useFiltros()
  const barra = q.barra ? q.colunas.find(c => c.chave === q.barra) : undefined
  const max = barra ? Math.max(1, ...q.linhas.map(l => Number(l.valores[barra.chave] ?? 0))) : 1
  const clicavel = (l: QuadroLinha) => !!l.filtroChave && !!l.filtroValor && chavesValidas.includes(l.filtroChave)
  const ativo = (l: QuadroLinha) => clicavel(l) && estaAtivo(l.filtroChave as Chave, l.filtroValor as string)
  const filtrar = (l: QuadroLinha) => { if (clicavel(l)) setFiltro(l.filtroChave as Chave, l.filtroValor as string) }
  const outras = q.colunas.filter(c => c.chave !== q.barra)
  const [todas, setTodas] = useState(false)
  const longo = q.linhas.length > LINHAS_VISIVEIS + 3
  const linhas = todas || !longo ? q.linhas : q.linhas.filter((l, i) => i < LINHAS_VISIVEIS || l.destaque || ativo(l))
  const ocultas = q.linhas.length - linhas.length

  return (
    <div className="quadro">
      <div className="quadro-cab">
        <h3>{q.titulo}</h3>
        {q.nota && <p className="sub">{q.nota}</p>}
      </div>
      <div className="tabela-rolo">
        <table className="t quadro-t">
          <thead>
            <tr>
              <th>Grupo</th>
              {barra && <th className="quadro-barra-th">{q.barraRotulo ?? barra.rotulo}</th>}
              {outras.map(c => <th key={c.chave} className={c.tipo === 'texto' ? undefined : 'n'}>{c.rotulo}</th>)}
            </tr>
          </thead>
          <tbody>
            {linhas.map(l => {
              const v = barra ? Number(l.valores[barra.chave] ?? 0) : 0
              const pode = clicavel(l)
              return (
                <tr key={l.chave} className={`${l.destaque ? 'destaque' : ''}${ativo(l) ? ' sel' : ''}${l.amostraPequena ? ' pequena' : ''}`}>
                  <td className="quadro-rot">
                    {pode
                      ? <button className="quadro-filtro" aria-pressed={ativo(l)} onClick={() => filtrar(l)}
                                title={ativo(l) ? 'Remover o filtro' : 'Filtrar a tela por este grupo'}>{l.rotulo}</button>
                      : <span>{l.rotulo}</span>}
                    {l.destaque && <span className="marca-destaque">destaque</span>}
                    {l.amostraPequena && <span className="marca-pequena">amostra pequena</span>}
                  </td>
                  {barra && (
                    <td><div className="quadro-barra">
                      <span className="barra-trilho" aria-hidden="true"><i style={{ width: `${Math.min(100, (v / max) * 100)}%` }} /></span>
                      <span className="quadro-barra-v">{fmtValor(l.valores[barra.chave], barra.tipo)}</span>
                    </div></td>
                  )}
                  {outras.map(c => (
                    <td key={c.chave} className={c.tipo === 'texto' ? undefined : 'n'}>{fmtValor(l.valores[c.chave], c.tipo)}</td>
                  ))}
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
      {longo && (
        <button className="quadro-mais" aria-expanded={todas} onClick={() => setTodas(!todas)}>
          {todas ? `Mostrar só as primeiras ${LINHAS_VISIVEIS}` : `Mostrar todas as ${fmtInt(q.linhas.length)} linhas (${fmtInt(ocultas)} ocultas)`}
        </button>
      )}
      {q.linhas.length === 0 && <p className="sub">Nenhuma ordem neste recorte.</p>}
    </div>
  )
}

/** Parametros usados, com valor e origem. O que nao veio da Vivo leva o rotulo "preliminar" (CLAUDE.md, regra 10). */
export function Parametros({ itens }: { itens: Parametro[] }) {
  if (!itens.length) return null
  return (
    <dl className="params">
      {itens.map(p => (
        <div key={p.chave}>
          <dt><code>{p.chave}</code>{p.origem === 'INFORMADO_VIVO' ? <span className="etiqueta etiqueta-g">informado pela Vivo</span>
            : <span className="etiqueta etiqueta-pink">preliminar</span>}</dt>
          <dd>
            <b>{p.valor != null ? fmtInt(p.valor) : p.valorTexto}{p.unidade ? ` ${p.unidade}` : ''}</b>
            <span>{p.descricao}{p.origemNota ? `. ${p.origemNota}` : ''}</span>
          </dd>
        </div>
      ))}
    </dl>
  )
}

export function AvisoObservado({ texto = AVISO_OBSERVADO }: { texto?: string }) {
  return <p className="aviso aviso-g observado" role="note">{texto}</p>
}
