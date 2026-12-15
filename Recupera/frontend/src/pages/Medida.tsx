import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api, ApiErro, type GrupoMedida, type LoteMedida, type Medida as MedidaDados } from '../api/client'
import { Cabecalho } from '../components/Cabecalho'
import { Carregando, Erro, Origem, SemBase, Vazio } from '../components/Estados'
import { useBase } from '../contexto/Base'
import { useDados } from '../hooks/useDados'
import { fmtData, fmtDec, fmtDia, fmtInt, fmtPct } from '../util/formato'

const fmtPp = (v: number | null | undefined) => (v == null ? 'sem dado' : `${v > 0 ? '+' : ''}${fmtDec(v, 1)} p.p.`)

function Grupo({ rotulo, g, max, forte }: { rotulo: string; g: GrupoMedida; max: number; forte: boolean }) {
  return (
    <div className={`md-grupo${forte ? ' forte' : ''}`}>
      <span className="md-grupo-rot">{rotulo}</span>
      <span className="barra-trilho" aria-hidden="true"><i style={{ width: `${((g.taxa ?? 0) / max) * 100}%` }} /></span>
      <b>{g.taxa == null ? 'sem dado' : fmtPct(g.taxa)}</b>
      <small>{fmtInt(g.coletadas)} de {fmtInt(g.abertas)} sem coleta no lote · {fmtDec(g.visitasPorOrdem, 2)} visitas e {fmtDec(g.contatosPorOrdem, 2)} contatos
        por ordem</small>
    </div>
  )
}

function Lote({ l, simulavel, minimo, rotuloSimulado, aoMudar }:
  { l: LoteMedida; simulavel: boolean; minimo: number; rotuloSimulado: string; aoMudar: (l: LoteMedida) => void }) {
  const [enviando, setEnviando] = useState(false)
  const [erro, setErro] = useState<string | null>(null)
  const c = l.comparacao
  const max = Math.max(1, c?.acao.taxa ?? 0, c?.controle.taxa ?? 0)
  const num = String(l.ponto).padStart(2, '0')

  const agir = async (f: (n: number) => Promise<LoteMedida>) => {
    setEnviando(true); setErro(null)
    try { aoMudar(await f(l.lote)) } catch (e) { setErro(e instanceof ApiErro ? e.message : 'Não foi possível concluir.') } finally { setEnviando(false) }
  }

  return (
    <li className={`md-lote${l.situacao === 'SIMULADO' ? ' simulado' : ''}`}>
      <div className="md-id">
        <div className="md-num">Lote <span className="mono">{l.lote}</span></div>
        <h3><Link className="lnk-titulo" to={`/ponto/${l.ponto}`}>Ponto {num}, {l.pontoNome}</Link></h3>
        <dl className="md-fatos">
          <div><dt>Registrado</dt><dd>{fmtData(l.criadaEm)}{l.usuario ? `, por ${l.usuario}` : ''}</dd></div>
          <div><dt>Grupos</dt><dd>{fmtInt(l.acao)} em ação · {fmtInt(l.controle)} em controle</dd></div>
          <div><dt>Base no lote</dt><dd>data de corte {fmtDia(l.dataCorte)}</dd></div>
          {l.protocolo && <div><dt>Destino</dt><dd>{l.destino} · {l.integracao
            ? <Link className="lnk mono" to={`/integracoes/${l.integracao}`}>{l.protocolo}</Link> : <span className="mono">{l.protocolo}</span>}</dd></div>}
        </dl>
        {l.medidaPonto && <p className="nota">Como o ponto mede: {l.medidaPonto}</p>}
      </div>

      <div className="md-res">
        {l.situacao === 'AGUARDANDO' && (
          <div className="md-espera">
            <span className="md-espera-k">Aguardando a próxima carga</span>
            <p>O desfecho dos dois grupos aparece quando uma nova base por ordem for carregada em Dados. A comparação usa as coletas, as visitas e
              os contatos registrados desde o lote.</p>
            {simulavel && (
              <div className="acoes-linha">
                <button className="btn btn-o" onClick={() => agir(api.simularMedida)} disabled={enviando}>
                  {enviando ? 'Simulando' : 'Simular a próxima carga'}
                </button>
                <span className="sub">Só com a base fictícia. Aplica um desfecho fictício às ordens do lote, para mostrar a tela funcionando.</span>
              </div>
            )}
          </div>
        )}
        {c && (
          <>
            <div className="md-res-cab">
              {c.simulado
                ? <span className="md-carimbo" title="Desfecho fictício, só para mostrar a tela funcionando">{rotuloSimulado}</span>
                : <span className="md-carga">Carga de {fmtData(l.cargaEm)}</span>}
              <div className={`md-dif${c.diferenca != null && c.diferenca > 0 ? ' alto' : ''}`}>
                <b>{fmtPp(c.diferenca)}</b><span>coleta do grupo de ação contra o controle</span>
              </div>
            </div>
            <Grupo rotulo="Grupo de ação" g={c.acao} max={max} forte={(c.acao.taxa ?? 0) >= (c.controle.taxa ?? 0)} />
            <Grupo rotulo="Grupo de controle" g={c.controle} max={max} forte={(c.controle.taxa ?? 0) > (c.acao.taxa ?? 0)} />
            {c.amostraPequena && <p className="nota">Um dos grupos tem menos de {fmtInt(minimo)} ordens sem coleta no lote: a diferença é frágil.</p>}
            {c.simulado && (
              <p className="nota">{rotuloSimulado} em {fmtData(l.simuladoEm)}. Não é resultado: não vai para relatório nem para exportação.{' '}
                {simulavel && <button className="lnk lnk-botao" onClick={() => agir(api.desfazerSimulacao)} disabled={enviando}>Desfazer a simulação</button>}
              </p>
            )}
          </>
        )}
        {erro && <p className="aviso" role="alert" style={{ marginTop: 12 }}>{erro}</p>}
      </div>
    </li>
  )
}

/**
 * T15 | Medida (docs/12). Uma linha por lote com piloto: o grupo de acao contra o de controle, sorteados no registro do
 * lote. Depois da carga seguinte da base por ordem, o desfecho de cada grupo; antes dela, "Aguardando a proxima carga".
 * Com a base ficticia, "Simular a proxima carga" mostra a tela funcionando, com o rotulo "Desfecho simulado". O botao nao
 * existe com base real.
 */
export function Medida() {
  const { estado } = useBase()
  const { dados, erro } = useDados(() => api.medida(), 'medida')
  const [trocados, setTrocados] = useState<Record<number, LoteMedida>>({})

  if (estado?.vazia) return <SemBase />
  if (erro && !dados) return <Erro mensagem={erro} />
  const d: MedidaDados | null = dados
  const lotes = (d?.lotes ?? []).map(l => trocados[l.lote] ?? l)
  const comResultado = lotes.filter(l => l.situacao !== 'AGUARDANDO').length

  return (
    <>
      <Cabecalho sobre="Lotes · Medida" titulo="O que mudou depois do lote"
                 texto="Cada lote com piloto separa as ordens em dois grupos por sorteio: só o grupo de ação vai ao sistema. A carga seguinte da base por ordem mostra o desfecho de cada grupo.">
        {d && <div className="cab-numero"><b>{fmtInt(lotes.length)}</b><span>{lotes.length === 1 ? 'lote com piloto' : 'lotes com piloto'}, {fmtInt(comResultado)} com desfecho</span></div>}
      </Cabecalho>

      {!d && <Carregando linhas={6} rotulo="Carregando a medida" />}
      {d && lotes.length === 0 && (
        <Vazio titulo="Nenhum lote com piloto ainda"
               texto={'Na lista de um ponto, prepare um lote e marque "Dividir em grupo de ação e grupo de controle". O lote aparece aqui para a comparação.'}
               acao={<Link className="btn" to="/f3">Ir para os pontos da frente 3</Link>} />
      )}
      {d && lotes.length > 0 && (
        <section className="secao">
          <div className="md-meta">
            <span>Última carga da base por ordem: <b>{fmtData(d.ultimaCargaEm)}</b></span>
            <span>Data de corte: <b>{fmtDia(d.dataCorte)}</b></span>
            {d.semPiloto > 0 && <span>{fmtInt(d.semPiloto)} {d.semPiloto === 1 ? 'lote sem piloto fica' : 'lotes sem piloto ficam'} de fora: sem grupo de controle, não há
              comparação. Estão em <Link className="lnk" to="/integracoes">Integrações</Link>.</span>}
          </div>
          <ul className="md-lotes">
            {lotes.map(l => (
              <Lote key={l.lote} l={l} simulavel={d.simulavel} minimo={d.amostraMinima} rotuloSimulado={d.rotuloSimulado}
                    aoMudar={n => setTrocados(t => ({ ...t, [n.lote]: n }))} />
            ))}
          </ul>
          <Origem campos={d.campos} regra={d.regra} fonte={d.fonte} />
        </section>
      )}
    </>
  )
}
