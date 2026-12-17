import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type Inicio as DadosInicio, type NumeroFrente } from '../api/client'
import { useBase } from '../contexto/Base'
import { Carregando, Erro, Origem, SemBase } from '../components/Estados'
import { ReguaIdade } from '../components/Regua'
import { FRENTES } from '../components/Shell'
import { fmtData, fmtDia, fmtInt, fmtPct } from '../util/formato'

const FRASES: Record<1 | 2 | 3, string> = {
  1: 'O que a Vivo fez para falar com o cliente antes de cada visita.',
  2: 'Quem não devolve o equipamento, agrupado por comportamento, com uma ação por grupo.',
  3: 'Provar que tudo foi tentado antes da baixa, e avisar a tempo quando não foi.',
}

const ATALHOS = [
  { para: '/administracao/cobertura', nome: 'Cobertura dos dados', texto: 'Quanto de cada campo veio preenchido, situação a situação.', pronto: true },
  { para: '/integracoes', nome: 'Integrações simuladas', texto: 'Envios e protocolos simulados, sem tocar sistema da Vivo.', pronto: true },
  { para: '/medida', nome: 'Medida', texto: 'Grupo de ação contra grupo de controle, depois de cada lote com piloto.', pronto: true },
  { para: '/administracao/regras', nome: 'Regras e parâmetros', texto: 'Valores e textos que mudam o resultado, com a origem de cada um.', pronto: true },
]

/** T1 | Pagina inicial (docs/12): a regua de idade, as tres frentes, o estado da base e os atalhos. */
export function Inicio() {
  const { estado, ficticia } = useBase()
  const [dados, setDados] = useState<DadosInicio | null>(null)
  const [erro, setErro] = useState<string | null>(null)

  useEffect(() => {
    let vivo = true
    setErro(null)
    api.inicio().then(d => { if (vivo) setDados(d) }).catch(e => { if (vivo) setErro(e instanceof Error ? e.message : String(e)) })
    return () => { vivo = false }
  }, [estado?.ultimaCargaEm])

  if (erro) return <Erro mensagem={erro} />
  if (!dados || !estado) return <Carregando linhas={7} rotulo="Carregando a página inicial" />
  if (dados.vazia) return <SemBase />

  const numeros: Record<1 | 2 | 3, NumeroFrente[]> = { 1: dados.frente1, 2: dados.frente2, 3: dados.frente3 }

  return (
    <>
      <section className="inicio-hero">
        <div>
          <div className="sobre">
            Data de corte {fmtDia(dados.dataCorte)}
            {ficticia && <span className="etiqueta etiqueta-pink">Base fictícia</span>}
          </div>
          <h1>{fmtInt(dados.abertas)} ordens <em>ainda sem coleta</em></h1>
          <p className="lead">
            De {fmtInt(dados.ordens)} ordens de desconexão na base por ordem, {fmtInt(dados.coletadas)} tiveram o equipamento coletado.
            A régua mostra há quanto tempo as outras esperam.
          </p>
        </div>
        <dl className="inicio-numeros">
          <div><dt>Ordens na base</dt><dd>{fmtInt(dados.ordens)}</dd></div>
          <div><dt>Taxa de coleta</dt><dd>{fmtPct(dados.taxaColeta)}</dd></div>
        </dl>
      </section>

      <section className="painel-regua" aria-labelledby="t-regua">
        <div className="secao-cab">
          <div>
            <h2 id="t-regua">Idade das ordens sem coleta</h2>
            <p className="sub">Uma coluna por mês desde a desconexão, contado até a data de corte. A partir de 25 meses, numa faixa só.</p>
          </div>
        </div>
        <ReguaIdade idade={dados.idade} />
        <Origem campos={dados.campos} regra={dados.idadeRegra} fonte="ordem" />
      </section>

      <section className="secao" aria-labelledby="t-frentes">
        <div className="secao-cab"><h2 id="t-frentes">As três frentes</h2></div>
        <div className="frentes">
          {FRENTES.map(f => (
            <article key={f.n} className="frente">
              <span className="frente-n">Frente {f.n}</span>
              <h3>{f.nome}</h3>
              <p>{FRASES[f.n]}</p>
              <dl className="frente-nums">
                {numeros[f.n].map(n => (
                  <div key={n.rotulo} className="frente-num" title={`${n.regra} Campos: ${n.campos.join(', ')}.`}>
                    <dt>{n.rotulo}<span>{fmtInt(n.valor)} de {fmtInt(n.total)}</span></dt>
                    <dd>{fmtPct(n.percentual)}</dd>
                  </div>
                ))}
              </dl>
              <Link className="btn" to={f.raiz}>Abrir o painel</Link>
            </article>
          ))}
        </div>
        <details className="origem-det">
          <summary>Regra e campos de cada número</summary>
          <div className="tabela-rolo">
            <table className="t">
              <thead><tr><th>Frente</th><th>Número</th><th>Regra</th><th>Campos</th></tr></thead>
              <tbody>
                {FRENTES.flatMap(f => numeros[f.n].map(n => (
                  <tr key={`${f.n}:${n.rotulo}`}>
                    <td className="mono">{f.n}</td><td>{n.rotulo}</td><td>{n.regra}</td>
                    <td>{n.campos.map(c => <code key={c} className="campo-cod">{c}</code>)}</td>
                  </tr>
                )))}
              </tbody>
            </table>
          </div>
          <p className="nota">Fonte: {dados.fonte}.</p>
        </details>
      </section>

      <section className="secao g-lado">
        <div aria-labelledby="t-base">
          <div className="secao-cab">
            <div>
              <h2 id="t-base">Estado da base</h2>
              <p className="sub">{ficticia ? 'Base fictícia' : 'Base da Vivo'}, data de corte {fmtDia(estado.dataCorte)}.</p>
            </div>
            <Link className="btn btn-o" to="/administracao/cargas">Cargas da base</Link>
          </div>
          <div className="tabela-rolo">
            <table className="t">
              <thead><tr><th>Arquivo</th><th>Carregado em</th><th className="n">Linhas lidas</th><th className="n">Rejeitadas</th></tr></thead>
              <tbody>
                {estado.arquivos.map(a => (
                  <tr key={a.tipo}>
                    <td>{a.rotulo}</td>
                    <td className="mono">{a.carga ? fmtData(a.carga.concluidaEm) : <span className="zero">não carregado</span>}</td>
                    <td className="n">{a.carga ? fmtInt(a.carga.linhasLidas) : ''}</td>
                    <td className={`n${a.carga?.linhasRejeitadas ? '' : ' zero'}`}>{a.carga ? fmtInt(a.carga.linhasRejeitadas) : ''}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
        <nav aria-labelledby="t-atalhos">
          <div className="secao-cab"><h2 id="t-atalhos">Atalhos</h2></div>
          <div className="atalhos">
            {ATALHOS.map(a => (
              <Link key={a.para} className="atalho" to={a.para}>
                <b>{a.nome}</b>
                <span>{a.texto}</span>
                {!a.pronto && <em className="etiqueta etiqueta-g">Em construção</em>}
              </Link>
            ))}
          </div>
        </nav>
      </section>
    </>
  )
}
