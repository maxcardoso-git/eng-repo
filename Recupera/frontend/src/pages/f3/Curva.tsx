import { Link } from 'react-router-dom'
import { slugDe } from '../../util/situacao'
import { api } from '../../api/client'
import { BarraFiltros } from '../../components/BarraFiltros'
import { Cabecalho } from '../../components/Cabecalho'
import { Aguardando, Carregando, Erro, Origem, SemBase, Vazio } from '../../components/Estados'
import { AvisoObservado, Parametros } from '../../components/Ponto'
import { useBase } from '../../contexto/Base'
import { useDados } from '../../hooks/useDados'
import { semChaves, useFiltros } from '../../hooks/useFiltros'
import { CHAVES_F3, useOpcoes } from '../../hooks/useOpcoes'
import { fmtInt, fmtPct } from '../../util/formato'
import { Colunas } from './Regua'

const TEXTO_FALTA: Record<string, string> = {
  'O tipo do parceiro': 'Hoje a classificação de cada parceiro vem do de-para em Parâmetros. Com o tipo informado pela Vivo, a transição deixa de depender dela.',
  'Critério de elegibilidade': 'Com o critério, a análise separa as ordens que podiam ir ao especializado das que foram antes da hora.',
  'Custo do especializado': 'Com o custo, a comparação entre completar o regular e passar ao especializado vira valor em reais.',
}

/**
 * T11 | Frente 3, Curva (ponto 14, docs/12). A coleta por numero da tentativa no regular e, depois da transicao ao
 * parceiro especializado, a coleta pelo numero de tentativas que a ordem teve no regular antes. Mesma escala nos dois
 * paineis. Sem o tipo do parceiro no de-para, o bloco cinza entra no lugar da analise.
 */
export function CurvaF3() {
  const { query, limpar } = useFiltros()
  const { estado } = useBase()
  const opcoes = useOpcoes()
  const consulta = semChaves(query)
  const { dados: d, erro, carregando } = useDados(() => api.curva(consulta), consulta)

  if (estado?.vazia) return <SemBase />
  if (erro && !d) return <Erro mensagem={erro} />

  const q = consulta ? `?${consulta}` : ''
  const tr = d?.transicao ?? []
  const rg = d?.regular ?? []
  const max = Math.max(1, ...tr.map(t => t.taxa ?? 0), ...rg.map(r => r.taxa ?? 0))
  const sem = tr.filter(t => t.semEsgotar)
  const semOrdens = sem.reduce((s, t) => s + t.ordens, 0)
  const semColetadas = sem.reduce((s, t) => s + t.coletadas, 0)
  const esg = tr.filter(t => !t.semEsgotar)
  const esgOrdens = esg.reduce((s, t) => s + t.ordens, 0)
  const esgColetadas = esg.reduce((s, t) => s + t.coletadas, 0)
  const taxa = (c: number, o: number) => (o === 0 ? null : Math.round((c * 1000) / o) / 10)

  return (
    <>
      <BarraFiltros chaves={CHAVES_F3} opcoes={opcoes}
                    dica="Os filtros valem para as ordens. O tipo de cada parceiro (regular ou especializado) vem do de-para em Parâmetros." />
      <Cabecalho sobre="Frente 3 · Curva · Ponto 14" titulo="Backlog caro sem esgotar o regular"
                 texto="Quanto cada visita do regular ainda coleta e quanto o especializado coleta depois, conforme a bagagem de tentativas com que a ordem chegou a ele.">
        {d?.lista != null && <div className="cab-numero"><b>{fmtInt(d.lista)}</b><span>{d.lista === 1 ? 'ordem' : 'ordens'} no último mês da janela com menos de {d.nVisitas} tentativas</span></div>}
        <Link className="btn" to={`/ponto/14/lista${q}`}>Ver lista{d?.lista != null ? ` (${fmtInt(d.lista)})` : ''}</Link>
      </Cabecalho>

      {!d && <Carregando linhas={8} rotulo="Carregando a curva" />}
      {d && carregando && <div className="recarregando" aria-live="polite">Atualizando com os filtros</div>}

      {d && d.dePara === false && (
        <section className="secao g-lado">
          <div>
            <h2>Do regular ao especializado</h2>
            <p className="sub">A análise precisa saber quais parceiros atuam como especializados.</p>
            {d.aguardando && <div style={{ marginTop: 18 }}><Aguardando titulo={d.aguardando.titulo} pergunta={d.aguardando.pergunta} texto={d.aguardando.texto} /></div>}
            <div className="acoes-linha"><Link className="btn btn-o" to="/administracao/regras#t-parc">Abrir a classificação dos parceiros</Link></div>
          </div>
          <div>
            <h3>Lista do ponto</h3>
            <p className="sub">A lista não depende do tipo: ordens abertas, em visita, no último mês da janela regular ({d.janela} meses) com menos de{' '}
              {d.nVisitas} tentativas.</p>
            <div className="acoes-linha"><Link className="btn" to={`/ponto/14/lista${q}`}>Ver lista ({fmtInt(d.lista)})</Link></div>
          </div>
        </section>
      )}

      {d && d.dePara && (d.totalTransicoes ?? 0) === 0 && rg.every(r => r.visitas === 0) && (
        <Vazio acao={<button className="btn btn-o" onClick={() => limpar()}>Limpar os filtros</button>} />
      )}

      {d && d.dePara && ((d.totalTransicoes ?? 0) > 0 || rg.some(r => r.visitas > 0)) && (
        <>
          <section className="secao">
            <div className="kpis">
              <Link className="kpi kpi-link kpi-alerta" to={`/ponto/14/lista${q}`}>
                <span className="kpi-l">Na lista</span>
                <span className="kpi-v">{fmtInt(d.lista)}</span>
                <span className="kpi-s">no último mês da janela regular, com menos de {d.nVisitas} tentativas. Ver lista</span>
              </Link>
              <div className="kpi">
                <span className="kpi-l">Passaram ao especializado</span>
                <span className="kpi-v">{fmtInt(d.totalTransicoes)}</span>
                <span className="kpi-s">ordens do recorte com visita de {(d.especializados ?? []).join(' ou ')}</span>
              </div>
              <div className="kpi">
                <span className="kpi-l">Sem esgotar o regular</span>
                <span className="kpi-v">{fmtPct(taxa(semOrdens, d.totalTransicoes ?? 0))}</span>
                <span className="kpi-s">{fmtInt(semOrdens)} chegaram com menos de {d.nVisitas} tentativas no regular</span>
              </div>
              <div className="kpi">
                <span className="kpi-l">Coleta no especializado</span>
                <span className="kpi-v">{fmtPct(taxa(semColetadas, semOrdens))}</span>
                <span className="kpi-s">das que chegaram sem esgotar, contra {fmtPct(taxa(esgColetadas, esgOrdens))} das que tiveram {d.nVisitas} ou mais</span>
              </div>
            </div>
          </section>

          <section className="secao">
            <div className="secao-cab">
              <div>
                <h2>Do regular ao especializado</h2>
                <p className="sub">Os dois painéis estão na mesma escala. À esquerda, a coleta em cada visita do regular. À direita, a coleta depois
                  da transição, pelas tentativas que a ordem teve no regular antes. Em rosa, as que chegaram sem esgotar o regular.</p>
              </div>
              {d.origemTipo === 'FICTICIA' && <span className="etiqueta etiqueta-prel" title="RL e TOTAL EXPRESS como especializados, do de-para da base fictícia">tipo do parceiro fictício</span>}
            </div>
            <div className="cv">
              <div className="cv-painel">
                <div className="cv-k">No regular</div>
                <h3>Coleta em cada visita</h3>
                <Colunas max={max} itens={rg.map(r => ({ chave: `r${r.k}`, rotulo: `${r.rotulo} visita`, taxa: r.taxa, pequena: r.amostraPequena,
                  base: `${fmtInt(r.visitas)} visitas` }))} />
              </div>
              <div className="cv-passagem" aria-hidden="true"><span>transição</span></div>
              <div className="cv-painel">
                <div className="cv-k">No especializado</div>
                <h3>Coleta depois, por tentativas no regular antes</h3>
                <Colunas max={max} itens={tr.map(t => ({ chave: `t${t.antes}`, rotulo: t.rotulo, taxa: t.taxa, rosa: t.semEsgotar && t.ordens > 0,
                  pequena: t.amostraPequena, base: `${fmtInt(t.ordens)} ${t.ordens === 1 ? 'ordem' : 'ordens'}` }))} />
              </div>
            </div>
            <table className="sr">
              <caption>Coleta depois da transição, por tentativas no regular antes</caption>
              <thead><tr><th>Tentativas no regular</th><th>Ordens</th><th>Coletadas depois</th><th>Coleta</th></tr></thead>
              <tbody>{tr.map(t => <tr key={t.antes}><td>{t.rotuloLongo}</td><td>{t.ordens}</td><td>{t.coletadas}</td><td>{fmtPct(t.taxa)}</td></tr>)}</tbody>
            </table>
            <p className="nota">O regular para na 3ª visita: da 4ª em diante, a base só traz a última visita e não diz o parceiro das do meio. A coleta
              depois da transição inclui ordens ainda na fase especializada.</p>
            <AvisoObservado />
            <div className="acoes-linha">
              <Link className="btn" to={`/ponto/14/lista${q}`}>Ver lista ({fmtInt(d.lista)})</Link>
              <Link className="lnk" to={`/situacao/${slugDe(14)}${q}`}>Análise da situação</Link>
            </div>
            <Origem campos={d.campos ?? []} regra={d.regra} fonte={d.fonte} />
          </section>

          <section className="secao g-lado">
            <div>
              <h2>Por parceiro especializado</h2>
              <p className="sub">O parceiro da primeira visita especializada: quantas recebeu, quantas chegaram sem esgotar o regular e quanto coletou.</p>
              <div className="tabela-rolo">
                <table className="t" style={{ marginTop: 14 }}>
                  <thead><tr><th>Parceiro</th><th className="n">Ordens recebidas</th><th className="n">Sem esgotar o regular</th><th className="n">Coleta depois</th></tr></thead>
                  <tbody>
                    {(d.porParceiro ?? []).map(p => (
                      <tr key={p.parceiro} className={p.amostraPequena ? 'pequena' : undefined}>
                        <td>{p.parceiro}{p.amostraPequena && <span className="marca-pequena">amostra pequena</span>}</td>
                        <td className="n">{fmtInt(p.ordens)}</td><td className="n">{fmtPct(p.semEsgotar)}</td><td className="n">{fmtPct(p.taxa)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="sub" style={{ marginTop: 12 }}>A classificação do tipo fica em <Link className="lnk" to="/administracao/regras#t-parc">Regras e parâmetros</Link>.</p>
            </div>
            <div>
              <h3>Parâmetros usados</h3>
              <p className="sub">Valores preliminares até a Vivo validar. Mudam a curva e a lista.</p>
              <Parametros itens={d.parametros ?? []} />
            </div>
          </section>
        </>
      )}

      {d && d.faltas && d.faltas.length > 0 && (
        <section className="secao g3">
          {d.faltas.filter(f => !(d.dePara === false && f === 'O tipo do parceiro')).map(f => (
            <Aguardando key={f} titulo={f} pergunta="não está na base recebida" texto={TEXTO_FALTA[f] ?? 'Com este dado, a análise mede o que hoje fica de fora.'} />
          ))}
        </section>
      )}
    </>
  )
}
