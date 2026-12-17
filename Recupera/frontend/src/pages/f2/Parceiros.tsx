import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { api, type CelulaScore, type DimensaoP9, type LinhaScore } from '../../api/client'
import { BarraFiltros } from '../../components/BarraFiltros'
import { Cabecalho } from '../../components/Cabecalho'
import { Aguardando, Carregando, Erro, Origem, SemBase, Vazio } from '../../components/Estados'
import { AvisoObservado, Parametros, QuadroDePonto } from '../../components/Ponto'
import { useBase } from '../../contexto/Base'
import { useDados } from '../../hooks/useDados'
import { CHAVES, semChaves, useFiltros } from '../../hooks/useFiltros'
import { CHAVES_F2, useOpcoes } from '../../hooks/useOpcoes'
import { fmtDec, fmtInt, fmtPct } from '../../util/formato'
import { EscolhaPeriodo } from '../ponto/EscolhaPeriodo'

const DIMS: { chave: DimensaoP9; rotulo: string; base: string }[] = [
  { chave: 'FORA', rotulo: 'Fora do raio', base: 'visitas' },
  { chave: 'SEM_COORDENADAS', rotulo: 'Sem coordenadas', base: 'visitas' },
  { chave: 'ISC', rotulo: 'Insucesso seguido de coleta', base: 'insucessos' },
]
const rotuloDim = (d: DimensaoP9) => DIMS.find(x => x.chave === d)?.rotulo.toLowerCase() ?? d

const TEXTO_FALTA_P8: Record<string, string> = {
  'Custo da visita': 'Com o custo, realocar mais cedo passa a ser comparado também em reais.',
  'Regra vigente de realocação': 'Com a regra, a análise separa a realocação prevista da que foi feita fora dela.',
  'Tipo do parceiro': 'Hoje vem do de-para em Parâmetros. Com o tipo informado pela Vivo, a separação entre realocação e transição deixa de depender dele.',
}

/** Abas da tela: o scorecard (ponto 9) e a realocacao (ponto 8). A aba vive na URL (?aba=realocacao), os filtros seguem. */
function Abas({ aba }: { aba: 'scorecard' | 'realocacao' | 'troca' }) {
  const [sp, setSp] = useSearchParams()
  const ir = (a: string) => {
    const n = new URLSearchParams(sp)
    n.delete('grupo')
    if (a === 'scorecard') n.delete('aba'); else n.set('aba', a)
    setSp(n)
  }
  return (
    <div className="abas abas-dp abas-tela" role="tablist" aria-label="Análises de parceiros">
      <button role="tab" aria-selected={aba === 'scorecard'} className={aba === 'scorecard' ? 'active' : ''} onClick={() => ir('scorecard')}>
        Fora do padrão
      </button>
      <button role="tab" aria-selected={aba === 'realocacao'} className={aba === 'realocacao' ? 'active' : ''} onClick={() => ir('realocacao')}>
        Realocação
      </button>
      <button role="tab" aria-selected={aba === 'troca'} className={aba === 'troca' ? 'active' : ''} onClick={() => ir('troca')}>
        Troca de parceiro
      </button>
    </div>
  )
}

export function ParceirosF2() {
  const [sp] = useSearchParams()
  return sp.get('aba') === 'realocacao' ? <RealocacaoF2 /> : sp.get('aba') === 'troca' ? <TrocaF2 /> : <ScorecardF2 />
}

type LinhaTroca = { parceiro: string; visitas: number; taxa: number; fora: number; semCoordenadas: number; isc: number; comAmostra: boolean }
type QuadroTroca = { regioes: { regiao: string; parceiros: LinhaTroca[] }[]; minimo: number; texto: string; aviso: string; regra: string
  campos: string[]; fonte: string }

/** Sugestao de parceiro na troca (docs/15, secao 5.11): por regiao, a coleta por visita de cada parceiro, pela cerca. */
function TrocaF2() {
  const { dados: d, erro } = useDados<QuadroTroca>(() => api.trocaParceiro(), 'troca')
  return (
    <>
      <Abas aba="troca" />
      {erro && <Erro mensagem={erro} />}
      {!d && !erro && <Carregando linhas={4} rotulo="Calculando a coleta por visita" />}
      {d && <section className="secao">
        <h2>Coleta por visita, por região e parceiro</h2>
        <p className="nota">{d.aviso}</p>
        {d.regioes.map(r => (
          <div key={r.regiao} style={{ marginTop: 18 }}>
            <h3>{r.regiao}</h3>
            <table className="t">
              <thead><tr><th>Parceiro</th><th className="n">Coleta por visita</th><th className="n">Visitas</th><th className="n">Fora do raio</th>
                <th className="n">Sem coordenadas</th><th className="n">Insucesso seguido de coleta</th></tr></thead>
              <tbody>{r.parceiros.map(p => (
                <tr key={p.parceiro} className={p.comAmostra ? '' : 'apagado'}>
                  <td>{p.parceiro}{!p.comAmostra && <span className="nota-cel">abaixo da amostra mínima</span>}</td>
                  <td className="n">{fmtPct(p.taxa)}</td><td className="n">{fmtInt(p.visitas)}</td><td className="n">{fmtInt(p.fora)}</td>
                  <td className="n">{fmtInt(p.semCoordenadas)}</td><td className="n">{fmtInt(p.isc)}</td>
                </tr>))}</tbody>
            </table>
          </div>
        ))}
        <p className="nota" style={{ marginTop: 14 }}>{d.texto}</p>
        <Origem campos={d.campos} regra={d.regra} fonte={d.fonte} />
      </section>}
    </>
  )
}

/**
 * T10, aba Realocacao (ponto 8): coleta e visitas ate a coleta pela visita em que o parceiro mudou, e por cluster. As
 * contas sao as da analise do ponto 8; clicar no cluster filtra a tela.
 */
function RealocacaoF2() {
  const { query, limpar } = useFiltros()
  const { estado } = useBase()
  const opcoes = useOpcoes()
  const consulta = semChaves(query)
  const { dados: d, erro, carregando } = useDados(() => api.analisePonto(8, consulta), `8?${consulta}`)

  if (estado?.vazia) return <SemBase />
  if (erro && !d) return <Erro mensagem={erro} />
  const q = consulta ? `?${consulta}` : ''

  return (
    <>
      <BarraFiltros chaves={CHAVES_F2.filter(c => c !== 'perfil')} opcoes={opcoes}
                    dica="Nesta aba, Parceiro é o parceiro inicial da ordem. Clique num cluster para filtrar." />
      <Cabecalho trilha={<><Link to={`/f2${q}`}>Painel</Link><span aria-hidden="true">/</span><b>Parceiros</b></>}
                 sobre="Frente 2 · Ponto 08 · Parceiros" titulo="Troca de parceiro mais cedo"
                 texto="Nas ordens com duas ou mais visitas na janela regular, a coleta pela visita em que o parceiro mudou. Mudar para parceiro especializado é transição (ponto 14), não realocação.">
        {d?.cartao && <div className="cab-numero"><b>{fmtInt(d.cartao.valor)}</b><span>{d.cartao.unidade} {d.cartao.rotulo}</span></div>}
        <Link className="btn btn-o" to={`/ponto/8${q}`}>Análise do ponto 08</Link>
      </Cabecalho>
      <Abas aba="realocacao" />
      {!d && <Carregando linhas={8} rotulo="Carregando a realocação" />}
      {d && carregando && <div className="recarregando" aria-live="polite">Atualizando com os filtros</div>}
      {d && (d.quadros ?? []).every(qd => qd.linhas.every(l => !Number(l.valores.ordens))) && (
        <Vazio acao={<button className="btn btn-o" onClick={() => limpar()}>Limpar os filtros</button>} />
      )}
      {d && (d.quadros ?? []).some(qd => qd.linhas.some(l => Number(l.valores.ordens) > 0)) && (
        <>
          <section className="secao">
            {d.cartao && <p className="ponto-nota">{d.cartao.nota}</p>}
            <AvisoObservado />
            <div className="quadros">
              {(d.quadros ?? []).map(qd => <QuadroDePonto key={qd.id} q={qd} chavesValidas={CHAVES} />)}
            </div>
            <div className="acoes-linha">
              <Link className="btn" to={`/ponto/8/lista${q}`}>Ver lista do ponto 08{d.lista != null ? ` (${fmtInt(d.lista)})` : ''}</Link>
              <span className="sub">Ordens na janela regular com duas ou mais visitas sem sucesso do mesmo parceiro, abaixo da mediana do cluster.</span>
            </div>
            <Origem campos={d.campos} regra={d.regra} fonte={d.fonte} />
          </section>
          <section className="secao g2">
            <div>
              <h3>Parâmetros usados</h3>
              <Parametros itens={d.parametros} />
            </div>
            <div className="faltas">
              {d.ponto.faltas.map(f => <Aguardando key={f} titulo={f} pergunta="não está na base recebida"
                                                    texto={TEXTO_FALTA_P8[f] ?? 'Com este dado, a análise mede o que hoje fica de fora.'} />)}
            </div>
          </section>
        </>
      )}
    </>
  )
}

/**
 * T10 | Frente 2, Parceiros (docs/12, ponto 9). Scorecard por parceiro e cluster no periodo: fora do raio, sem coordenadas e
 * insucesso seguido de coleta, contra a mediana do cluster. Clique no numero abre as ocorrencias por tras (T5 do ponto 9).
 * Aqui o filtro Parceiro e a transportadora da ocorrencia da cerca.
 */
function ScorecardF2() {
  const { query, limpar } = useFiltros()
  const { estado } = useBase()
  const nav = useNavigate()
  const opcoes = useOpcoes()
  const consulta = semChaves(query, ['grupo'])
  const { dados: d, erro, carregando } = useDados(() => api.parceiros(consulta), consulta)

  if (estado?.vazia) return <SemBase />
  if (erro && !d) return <Erro mensagem={erro} />
  if (!d) return <Carregando linhas={8} rotulo="Carregando o scorecard" />

  const abrir = (l: { parceiro: string; cluster: string }, dim: DimensaoP9) => {
    const p = new URLSearchParams(consulta)
    p.delete('parceiro'); p.delete('cluster')
    p.set('parceiro', l.parceiro); p.set('cluster', l.cluster); p.set('grupo', dim)
    nav(`/ponto/9/lista?${p.toString()}`)
  }
  const linhas = [...d.linhas].sort((a, b) => a.cluster.localeCompare(b.cluster) || a.parceiro.localeCompare(b.parceiro))
  const q = semChaves(query) ? `?${semChaves(query)}` : ''

  return (
    <>
      <BarraFiltros chaves={CHAVES_F2.filter(c => c !== 'perfil')} opcoes={opcoes}
                    dica="Nesta tela, Parceiro é a transportadora que registrou a ocorrência na cerca. Clique num número para ver as ocorrências." />
      <Cabecalho trilha={<><Link to={`/f2${q}`}>Painel</Link><span aria-hidden="true">/</span><b>Parceiros</b></>}
                 sobre="Frente 2 · Ponto 09 · Parceiros" titulo="Parceiro fora do padrão"
                 texto={`Cerca eletrônica por parceiro e cluster, ${d.periodo.rotulo}. Destaque: mais de ${d.limiar} pontos acima da mediana do cluster, com base de ${d.amostraMinima} ou mais.`}>
        <div className="cab-numero"><b>{fmtInt(d.destaques.length)}</b><span>{d.destaques.length === 1 ? 'destaque' : 'destaques'} no período</span></div>
        <Link className="btn btn-o" to={`/ponto/9${query ? `?${query}` : ''}`}>Análise do ponto 09</Link>
      </Cabecalho>

      <Abas aba="scorecard" />
      {carregando && <div className="recarregando" aria-live="polite">Atualizando com os filtros</div>}
      <section className="secao" style={{ marginTop: 28 }}>
        <EscolhaPeriodo />
      </section>

      {linhas.length === 0 && <Vazio acao={<button className="btn btn-o" onClick={() => limpar()}>Limpar os filtros</button>} />}
      {linhas.length > 0 && (
        <>
          <section className="secao">
            <h2>Destaques</h2>
            <p className="sub">Cada linha é um parceiro, num cluster, numa medida. Ver as ocorrências abre a lista com os filtros desta linha.</p>
            {d.destaques.length === 0 && <p className="nota">Nenhum parceiro passa do limiar neste recorte e período.</p>}
            <ul className="destaques">
              {d.destaques.map(x => (
                <li key={`${x.parceiro}|${x.cluster}|${x.dimensao}`}>
                  <div className="destaque-dif"><b>+{fmtDec(x.diferenca, 1)}</b><span>p.p.</span></div>
                  <div>
                    <b>{x.parceiro}</b> em {x.cluster}
                    <p>{rotuloDim(x.dimensao)}: {fmtPct(x.valor)} contra {fmtPct(x.mediana)} de mediana do cluster, sobre {fmtInt(x.base)} {x.dimensao === 'ISC' ? 'insucessos' : 'visitas'}.</p>
                  </div>
                  <button className="btn btn-o btn-p" onClick={() => abrir(x, x.dimensao)}>Ver ocorrências</button>
                </li>
              ))}
            </ul>
            <AvisoObservado />
          </section>

          <section className="secao">
            <h2>Scorecard</h2>
            <p className="sub">Valor do parceiro e, abaixo, a mediana do cluster. Em rosa, o que passa do limiar. Base abaixo de {d.amostraMinima}: em cinza, sem destaque.</p>
            <div className="tabela-rolo" style={{ marginTop: 16 }}>
              <table className="t score">
                <thead>
                  <tr>
                    <th>Cluster</th><th>Parceiro</th><th className="n">Visitas</th><th className="n">Insucessos</th>
                    {DIMS.map(x => <th key={x.chave} className="n">{x.rotulo}</th>)}
                  </tr>
                </thead>
                <tbody>
                  {linhas.map((l, i) => (
                    <tr key={`${l.cluster}|${l.parceiro}`} className={i > 0 && linhas[i - 1].cluster !== l.cluster ? 'novo-grupo' : undefined}>
                      <td className="score-cluster">{i === 0 || linhas[i - 1].cluster !== l.cluster ? l.cluster : ''}</td>
                      <td>{l.parceiro}</td>
                      <td className="n">{fmtInt(l.visitas)}</td>
                      <td className="n">{fmtInt(l.insucessos)}</td>
                      {DIMS.map(x => <Celula key={x.chave} c={l[x.chave]} minimo={d.amostraMinima} dim={x.rotulo} l={l} abrir={() => abrir(l, x.chave)} />)}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Origem campos={d.campos} regra={d.regra} fonte={d.fonte} />
          </section>

          <section className="secao g2">
            <div>
              <h3>Parâmetros usados</h3>
              <Parametros itens={d.parametros} />
            </div>
          </section>
        </>
      )}
    </>
  )
}

function Celula({ c, minimo, dim, l, abrir }: { c: CelulaScore; minimo: number; dim: string; l: LinhaScore; abrir: () => void }) {
  const pequena = c.base < minimo
  return (
    <td className={`n score-c${c.destaque ? ' destaque' : ''}${pequena ? ' pequena' : ''}`}>
      {c.ocorrencias > 0
        ? <button onClick={abrir} aria-label={`${l.parceiro} em ${l.cluster}, ${dim}: ${fmtPct(c.valor)}. Ver as ${c.ocorrencias} ocorrências`}>
            {fmtPct(c.valor)}
          </button>
        : <span>{fmtPct(c.valor)}</span>}
      <small>{c.mediana != null ? `med. ${fmtPct(c.mediana)}` : 'sem mediana'}</small>
    </td>
  )
}
