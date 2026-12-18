import { useState } from 'react'
import { numeroDe } from '../../util/situacao'
import { enviarA } from '../Tema'
import { Link, useParams } from 'react-router-dom'
import { ConfirmarEnvio } from '../../components/ConfirmarEnvio'
import { api } from '../../api/client'
import { BarraFiltros } from '../../components/BarraFiltros'
import { Cabecalho } from '../../components/Cabecalho'
import { Aguardando, Carregando, Erro, Origem, SemBase } from '../../components/Estados'
import { AvisoObservado, Parametros, QuadroDePonto } from '../../components/Ponto'
import { useBase } from '../../contexto/Base'
import { useDados } from '../../hooks/useDados'
import { CHAVES, semChaves, useFiltros, type Chave } from '../../hooks/useFiltros'
import { CHAVES_F2, CHAVES_F3, GRUPOS_DO_PONTO, useOpcoes } from '../../hooks/useOpcoes'
import { CHAVES_F1 } from '../f1/opcoes'
import { fmtData, fmtInt } from '../../util/formato'
import { EscolhaPeriodo } from './EscolhaPeriodo'
import { EmConstrucao } from '../EmConstrucao'

export const CHAVES_DA_FRENTE: Record<number, Chave[]> = { 1: CHAVES_F1, 2: CHAVES_F2, 3: CHAVES_F3 }
const PAINEL: Record<number, string> = { 1: '/f1', 2: '/f2', 3: '/f3' }

/**
 * T13 | Analise de um ponto (docs/12). Uma tela para os quinze: a pergunta, o quadro comparativo (clique filtra), a acao
 * recomendada com "Ver lista", como medimos e o que falta. Comparacao de base vem com o aviso fixo de que nao prova causa.
 */
export function AnalisePonto() {
  const prm = useParams()
  const n = numeroDe(prm.slug ?? prm.n)
  const { query } = useFiltros()
  const { estado } = useBase()
  const opcoes = useOpcoes({ grupo: GRUPOS_DO_PONTO[n] ?? [] })
  const { dados: d, erro, carregando } = useDados(() => api.analisePonto(n, query), `${n}?${query}`)
  const [enviar, setEnviar] = useState(false)

  if (estado?.vazia) return <SemBase />
  if (erro && !d) return <Erro mensagem={erro} />
  if (!d) return <Carregando linhas={8} rotulo="Carregando a análise" />

  const p = d.ponto
  if (!d.pronto) {
    return <EmConstrucao sobre="Análise da situação" nome={p.nome} tela="T13, seção 5" texto={p.pergunta} />
  }

  // grupo entra na barra nos pontos que o entendem: muda o quadro (15) ou a lista e a contagem de "Ver lista" (9)
  const usaGrupo = n in GRUPOS_DO_PONTO || (d.quadros ?? []).some(q => q.linhas.some(l => l.filtroChave === 'grupo'))
  // chave que um quadro filtra (perfil no ponto 4) entra na barra, para o chip aparecer e o clique valer
  const dosQuadros = (d.quadros ?? []).flatMap(q => q.linhas.map(l => l.filtroChave))
    .filter((k): k is Chave => !!k && k !== 'grupo' && (CHAVES as readonly string[]).includes(k) && !CHAVES_DA_FRENTE[p.frente].includes(k as Chave))
  const chaves = [...CHAVES_DA_FRENTE[p.frente], ...new Set(dosQuadros), ...(usaGrupo ? (['grupo'] as Chave[]) : [])]
  const q = query ? `?${query}` : ''
  const painel = `${PAINEL[p.frente]}${semChaves(query) ? `?${semChaves(query)}` : ''}`

  return (
    <>
      <BarraFiltros chaves={chaves} opcoes={opcoes}
                    dica="Clique num grupo do quadro para filtrar. Os filtros seguem para a lista e para cada ordem." />
      <Cabecalho trilha={<><Link to={painel}>{['Auditoria das comunicações', 'Clusterização', 'Funeral das ordens'][p.frente - 1]}</Link><span aria-hidden="true">/</span><b>Análise da situação</b></>}
                 sobre="Análise da situação" titulo={p.nome} texto={`“${p.pergunta}”`}>
        {d.cartao && (
          <div className="cab-numero">
            <b>{fmtInt(d.cartao.valor)}</b>
            <span>{d.cartao.unidade} {d.cartao.rotulo}</span>
          </div>
        )}
        <Link className="btn" to={`/ponto/${n}/lista${q}`}>Ver ordens{d.lista != null ? ` (${fmtInt(d.lista)})` : ''}</Link>
        {p.destinoRotulo && d.lista ? <button className="btn btn-o" onClick={() => setEnviar(true)}>{enviarA(p.destinoRotulo)}</button> : null}
        <Link className="btn btn-o" to={`/f${p.frente}/agente`} state={{ pergunta: `Explique a situação "${p.nome}".` }}>Perguntar ao agente</Link>
      </Cabecalho>
      <p className="nota">Comparação observada na base. Indica onde olhar; não prova causa.</p>
      {enviar && <ConfirmarEnvio situacao={p} query={query} origem="GATILHO" aoFechar={() => setEnviar(false)} />}

      {carregando && <div className="recarregando" aria-live="polite">Atualizando com os filtros</div>}

      <section className="secao ponto-bloco">
        <div className="ponto-rot">O que os dados mostram</div>
        <div>
          {d.cartao && <p className="ponto-nota">{d.cartao.nota}</p>}
          {n === 9 && <EscolhaPeriodo />}
          {d.observado && !d.aguardando && <AvisoObservado />}
          {d.aguardando && <div style={{ marginTop: 16 }}><Aguardando titulo={d.aguardando.titulo} pergunta={d.aguardando.pergunta} texto={d.aguardando.texto} /></div>}
          <div className="quadros">
            {(d.quadros ?? []).map(qd => <QuadroDePonto key={qd.id} q={qd} chavesValidas={CHAVES} />)}
          </div>
          <Origem campos={d.campos} regra={d.regra} fonte={d.fonte} />
        </div>
      </section>

      <section className="secao ponto-bloco">
        <div className="ponto-rot">O que isso sugere</div>
        <div className="g2">
          <div>
            <p className="ponto-recomenda">{p.recomendacao}</p>
            {p.atencao && <p className="nota">{p.atencao}</p>}
            {p.destinoRotulo && <p className="sub" style={{ marginTop: 12 }}>Destino do lote: <b>{p.destinoRotulo}</b>. Integração simulada.</p>}
            <div className="acoes-linha">
              <Link className="btn" to={`/ponto/${n}/lista${q}`}>Ver ordens</Link>
              <span className="sub">A lista leva os filtros atuais e explica por que cada ordem está nela.</span>
            </div>
          </div>
          <div>
            <h3>Como medimos</h3>
            <p className="sub">{p.medida}</p>
            {d.lotes.length === 0
              ? <p className="nota">Nenhum lote registrado para este ponto ainda.</p>
              : (
                <table className="t" style={{ marginTop: 14 }}>
                  <thead><tr><th>Lote</th><th>Registrado</th><th className="n">Ordens</th><th>Situação</th></tr></thead>
                  <tbody>
                    {d.lotes.map(l => (
                      <tr key={l.id}>
                        <td className="mono"><Link className="lnk" to={`/acoes?acao=${l.id}`}>{l.protocolo ?? l.id}</Link></td>
                        <td>{fmtData(l.criada_em)}</td><td className="n">{fmtInt(l.qtd_ordens)}</td>
                        <td>{l.situacao
                          ? <span className="sit-lote">{l.situacao}</span>
                          : 'registrado'}{l.piloto ? <span className="nota-cel">piloto</span> : null}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
          </div>
        </div>
      </section>

      <section className="secao ponto-bloco">
        <div className="ponto-rot">O que falta</div>
        <div className="g2">
          <div className="faltas">
            {p.faltas.length === 0 && <p className="sub">Nada pendente nos dados recebidos.</p>}
            {p.faltas.map(f => <Aguardando key={f} titulo={f} pergunta="não está na base recebida"
                                           texto="Com este dado, o ponto mede o que hoje fica de fora." />)}
          </div>
          <div>
            <h3>Parâmetros usados</h3>
            <p className="sub">Valores preliminares até a Vivo validar. Mudam o quadro e a lista. Ficam em <Link className="lnk" to="/administracao/regras">Regras e parâmetros</Link>.</p>
            <Parametros itens={d.parametros} />
          </div>
        </div>
      </section>
    </>
  )
}
