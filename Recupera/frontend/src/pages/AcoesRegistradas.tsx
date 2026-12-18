import { useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api, type AcaoDetalhe, type AcoesRegistradas as Dados, type GrupoLeitura } from '../api/client'
import { Carregando, Erro } from '../components/Estados'
import { Janela } from '../components/Janela'
import { useBase } from '../contexto/Base'
import { useDados } from '../hooks/useDados'
import { fmtDia, fmtInt } from '../util/formato'

const pct = (v: number | null | undefined) => (v == null ? 'sem base' : `${v.toLocaleString('pt-BR', { minimumFractionDigits: 1, maximumFractionDigits: 1 })}%`)
const leitura = (g?: GrupoLeitura) => (g ? `${fmtInt(g.coletadas)} de ${fmtInt(g.abertas)} · ${pct(g.pct)}` : 'aguardando carga')

/**
 * Acoes registradas (docs/15, secao 5.5): o que foi enviado e o que aconteceu depois. A evolucao vem das cargas: a cada
 * carga posterior ao envio, quantas ordens de cada grupo estao coletadas. Os dois numeros e a diferenca, sem adjetivo.
 */
export function AcoesRegistradas() {
  const { estado } = useBase()
  const [sp, setSp] = useSearchParams()
  const [versao, setVersao] = useState(0)
  const { dados: d, erro } = useDados<Dados>(() => api.acoesRegistradas(), `${estado?.dataCorte}|${estado?.ultimaCargaEm}|${versao}`)
  const aberta = Number(sp.get('acao')) || null
  const abrir = (id: number) => setSp(aberta === id ? {} : { acao: String(id) }, { replace: true })

  return (
    <>
      <header className="ar-cab">
        <div className="ar-traco" />
        <p className="ar-sobre">Ações registradas{estado?.dataCorte ? ` · posição em ${fmtDia(estado.dataCorte)}` : ''}</p>
        <h1>O que foi enviado, e o que aconteceu depois</h1>
        <p className="sub">Cada gatilho enviado fica registrado aqui, com as ordens do piloto e as do grupo de controle. A cada nova carga da
          base, a ferramenta confere quantas de cada grupo foram coletadas. Os filtros do topo não se aplicam: cada ação guarda as suas ordens.</p>
      </header>
      {erro && <Erro mensagem={erro} />}
      {!d && !erro && <Carregando linhas={6} rotulo="Lendo as ações" />}
      {d && <>
        <div className="ar-faixa">
          <div><span className="ce-rot">Ações enviadas</span><b>{fmtInt(d.faixa.acoes)}</b><p>envio simulado, nada gravado em sistema da Vivo</p></div>
          <div><span className="ce-rot">Ordens em piloto</span><b>{fmtInt(d.faixa.piloto)}</b><p>receberam a ação</p></div>
          <div><span className="ce-rot">Ordens em controle</span><b>{fmtInt(d.faixa.controle)}</b><p>seguem como hoje, para comparação</p></div>
          <div><span className="ce-rot">Cargas desde o primeiro envio</span><b>{fmtInt(d.faixa.cargasDesde ?? 0)}</b>
            <p>{d.faixa.cargasDesde ? 'cada uma é uma leitura das ações' : 'o resultado começa a aparecer na próxima carga'}</p></div>
        </div>

        <section className="secao">
          <h2>Ações</h2>
          {d.acoes.length === 0
            ? <p className="nota">Nenhuma ação enviada ainda. O envio sai de um gatilho, de uma lista ou de uma ordem.</p>
            : <table className="t ar-tab">
              <thead><tr><th>Gatilho</th><th>Enviada em</th><th>Destino</th><th>Ordens</th><th>Situação</th><th aria-label="Abrir" /></tr></thead>
              <tbody>
                {d.acoes.map(a => [
                  <tr key={a.id} className={`ar-linha${aberta === a.id ? ' aberta' : ''}`} onClick={() => abrir(a.id)}>
                    <td><b>{a.situacao}</b><span className="nota-cel">{a.tema} · lote {a.protocolo ?? a.id}</span></td>
                    <td>{fmtDia(a.enviadaEm)}</td>
                    <td><span className="etiqueta">{a.destinoRotulo ?? '?'}</span></td>
                    <td>{a.piloto ? `${fmtInt(a.recebem)} piloto · ${fmtInt(a.controle)} controle` : `${fmtInt(a.recebem)} sem controle`}</td>
                    <td><span className={`ar-estado e-${a.estado.toLowerCase()}`}>{a.estadoNome}</span></td>
                    <td className="ar-seta">{aberta === a.id ? '↑' : '↓'}</td>
                  </tr>,
                  aberta === a.id && <tr key={`${a.id}-d`} className="ar-det-linha"><td colSpan={6}><Detalhe id={a.id} aoMudar={() => setVersao(v => v + 1)} /></td></tr>,
                ])}
              </tbody>
            </table>}
        </section>

        <section className="secao">
          <h2>Cargas da base</h2>
          <p className="sub">Cada carga fica guardada com a sua data. É o que permite medir as ações e ver a evolução.</p>
          <table className="t">
            <thead><tr><th>Dados até</th><th className="n">Ordens na base</th><th className="n">Em aberto</th><th className="n">Coletadas</th><th>Ações medidas nesta carga</th></tr></thead>
            <tbody>
              {d.cargas.map(c => (
                <tr key={c.id}>
                  <td><b>{fmtDia(c.dadosAte)}</b></td><td className="n">{fmtInt(c.ordens)}</td><td className="n">{fmtInt(c.emAberto)}</td>
                  <td className="n">{fmtInt(c.coletadas)}</td>
                  <td>{c.completa === false ? 'incompleta, fora da medição' : c.acoesMedidas ? fmtInt(c.acoesMedidas) : c.pontoDePartida ? 'ponto de partida' : '0'}</td>
                </tr>
              ))}
              <tr className="apagado"><td colSpan={5}>próxima carga</td></tr>
            </tbody>
          </table>
        </section>
      </>}
    </>
  )
}

function Detalhe({ id, aoMudar }: { id: number; aoMudar: () => void }) {
  const nav = useNavigate()
  const [versao, setVersao] = useState(0)
  const [encerrar, setEncerrar] = useState(false)
  const { dados: a, erro } = useDados<AcaoDetalhe>(() => api.acaoRegistrada(id), `${id}|${versao}`)
  if (erro) return <Erro mensagem={erro} />
  if (!a) return <Carregando linhas={3} rotulo="Lendo a ação" />
  const pontos = [{ rot: 'envio', piloto: 0, controle: a.piloto ? 0 : undefined },
    ...a.curva.map(c => ({ rot: fmtDia(c.dadosAte), piloto: c.piloto?.pct ?? undefined, controle: c.controle?.pct ?? undefined }))]
  const naoEnc = (a.ultima?.piloto?.naoEncontradas ?? 0) + (a.ultima?.controle?.naoEncontradas ?? 0)
  const t = a.tarefa

  return (
    <div className="ar-det">
      <div>
        <h3>Coletadas desde o envio{a.piloto ? ': piloto contra controle' : ''}</h3>
        <p className="sub">Uma leitura a cada carga da base, entre as ordens em aberto no envio.</p>
        {a.curva.length === 0
          ? <p className="ar-aguarda">Aguardando a próxima carga.</p>
          : <div className="ar-graf">
            <div className="ar-leg"><span className="l-p">Piloto ({fmtInt(a.recebem)} ordens)</span>{a.piloto && <span className="l-c">Controle ({fmtInt(a.controle)} ordens)</span>}</div>
            <ResponsiveContainer width="100%" height={240}>
              <LineChart data={pontos} margin={{ top: 10, right: 16, bottom: 0, left: -10 }}>
                <CartesianGrid stroke="#2B2B2B" vertical={false} />
                <XAxis dataKey="rot" stroke="#9B9B9B" tick={{ fontSize: 12 }} />
                <YAxis stroke="#9B9B9B" tick={{ fontSize: 12 }} unit="%" />
                <Tooltip formatter={(v: number) => pct(v)} contentStyle={{ background: '#090909', border: '1px solid #5E5E5E', borderRadius: 0 }} />
                <Line dataKey="piloto" name="Piloto" stroke="#FCFCFC" strokeWidth={2} dot isAnimationActive={false} />
                {a.piloto && <Line dataKey="controle" name="Controle" stroke="#9B9B9B" strokeWidth={2} dot isAnimationActive={false} />}
              </LineChart>
            </ResponsiveContainer>
          </div>}
        {naoEnc > 0 && <p className="nota">{ordens(naoEnc)} da ação não estão na última carga: contam como não encontradas, fora das coletadas.</p>}
        {a.texto && <details className="ar-texto"><summary>Texto que acompanhou o envio</summary><p>{a.texto}</p></details>}
      </div>
      <div>
        <h3>Esta ação</h3>
        <dl className="ar-dl">
          <div><dt>O que foi sugerido</dt><dd>{a.sugerido}</dd></div>
          <div><dt>Destino</dt><dd>{a.destinoRotulo} (simulado)</dd></div>
          <div><dt>Como se mede</dt><dd>{a.medida}</dd></div>
          <div><dt>Tarefa no destino</dt><dd>{t.nome ?? 'sem tarefa'}{t.complemento ? `, ${t.complemento}` : ''}</dd></div>
          <div><dt>Coletadas no piloto</dt><dd>{leitura(a.ultima?.piloto)}</dd></div>
          {a.piloto && <div><dt>Coletadas no controle</dt><dd>{leitura(a.ultima?.controle)}</dd></div>}
          {a.piloto && a.diferenca != null && <div><dt>Diferença</dt><dd>{a.diferenca.toLocaleString('pt-BR', { minimumFractionDigits: 1 })} p.p.</dd></div>}
          {a.encerradaEm && <div><dt>Medição encerrada</dt><dd>{fmtDia(a.encerradaEm)}{a.encerradaPor ? `, ${a.encerradaPor}` : ''}</dd></div>}
        </dl>
        <div className="ar-botoes">
          <button className="btn btn-o btn-claro" onClick={() => nav(`/ordens?acao=${a.id}&grupo=piloto`)}>Ver ordens do piloto</button>
          {a.piloto && <button className="btn btn-o btn-claro" onClick={() => nav(`/ordens?acao=${a.id}&grupo=controle`)}>Ver ordens do controle</button>}
          <a className="btn btn-o btn-claro" href={api.csvAcao(a.id)} download>Exportar</a>
          {!a.encerradaEm && <button className="btn btn-o btn-claro" onClick={() => setEncerrar(true)}>Encerrar medição</button>}
          <button className="btn btn-o btn-claro" onClick={() => nav(`/f${temaFrente(a.tema)}/agente`, { state: { pergunta: `Como está a ação ${a.protocolo ?? a.id} (${a.situacao})?` } })}>Perguntar ao agente</button>
        </div>
      </div>
      {encerrar && <Janela titulo="Encerrar a medição?" sub={a.situacao} aoFechar={() => setEncerrar(false)}
                           pe={<><button className="btn" onClick={async () => { await api.encerrarAcao(a.id); setEncerrar(false); setVersao(v => v + 1); aoMudar() }}>Encerrar medição</button>
                             <button className="btn btn-o" onClick={() => setEncerrar(false)}>Cancelar</button></>}>
        <p>A ação para de ser lida nas próximas cargas e as suas ordens podem entrar de novo num envio desta situação. O que já foi medido fica.</p>
      </Janela>}
    </div>
  )
}

const ordens = (n: number) => (n === 1 ? '1 ordem' : `${fmtInt(n)} ordens`)
const temaFrente = (tema: string) => (tema.startsWith('Auditoria') ? 1 : tema.startsWith('Cluster') ? 2 : 3)
