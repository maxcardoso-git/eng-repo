import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api, type AcaoLinha, type Destinos as Dados } from '../../api/client'
import { Cabecalho } from '../../components/Cabecalho'
import { Carregando, Erro } from '../../components/Estados'
import { useDados } from '../../hooks/useDados'
import { fmtDia, fmtInt } from '../../util/formato'
import { TrilhaAdmin } from './comum'

const msg = (e: unknown) => (e instanceof Error ? e.message : String(e))

/**
 * Destinos (simulado) (docs/15, secao 8): a caixa de entrada de cada area, dentro do portal. Quem demonstra faz o papel da
 * area e da baixa na tarefa. A baixa nao altera a base: quem diz se houve coleta e a proxima carga. Integracao simulada.
 */
export function Destinos() {
  const [sp, setSp] = useSearchParams()
  const destino = sp.get('destino') ?? 'AURA'
  const aberta = Number(sp.get('tarefa')) || null
  const [versao, setVersao] = useState(0)
  const { dados: d, erro } = useDados<Dados>(() => api.destinos(destino), `${destino}|${versao}`)

  return (
    <>
      <Cabecalho trilha={<TrilhaAdmin tela="Destinos (simulado)" />} titulo="O que cada área recebeu do portal"
                 texto="A caixa de entrada de cada destino, dentro do próprio portal. Quem demonstra faz o papel da área e dá baixa na tarefa. Integração simulada: nada sai daqui para sistema da Vivo." />
      {erro && <Erro mensagem={erro} />}
      {!d && !erro && <Carregando linhas={4} rotulo="Lendo as tarefas" />}
      {d && <>
        <nav className="ds-abas" aria-label="Destinos">
          {d.abas.map(a => (
            <button key={a.codigo} className={a.codigo === d.destino ? 'ativa' : ''} onClick={() => setSp({ destino: a.codigo })}>
              {a.rotulo} <span className="rosa">{fmtInt(a.tarefas)}</span>
            </button>
          ))}
        </nav>
        {d.tarefas.length === 0
          ? <p className="nota" style={{ marginTop: 20 }}>Nenhuma tarefa recebida neste destino.</p>
          : <table className="t ar-tab">
            <thead><tr><th>Protocolo</th><th>Recebida em</th><th>Tarefa</th><th className="n">Ordens</th><th>Enviada por</th><th>Situação</th><th aria-label="Abrir" /></tr></thead>
            <tbody>
              {d.tarefas.map(t => [
                <tr key={t.id} className={`ar-linha${aberta === t.id ? ' aberta' : ''}`}
                    onClick={() => setSp(aberta === t.id ? { destino } : { destino, tarefa: String(t.id) }, { replace: true })}>
                  <td className="mono">{t.protocolo}</td>
                  <td>{fmtDia(t.tarefa.recebidaEm ?? t.enviadaEm)}</td>
                  <td><b>{t.situacao}</b><span className="nota-cel">Ação pedida: {primeiraMinuscula(t.sugerido ?? '')}</span></td>
                  <td className="n">{fmtInt(t.recebem)}</td>
                  <td>{t.usuario}</td>
                  <td><span className="ar-estado">{t.tarefa.nome}</span></td>
                  <td className="ar-seta">{aberta === t.id ? '↑' : '↓'}</td>
                </tr>,
                aberta === t.id && <tr key={`${t.id}-d`} className="ar-det-linha"><td colSpan={7}><Baixa t={t} aoSalvar={() => setVersao(v => v + 1)} /></td></tr>,
              ])}
            </tbody>
          </table>}
        <p className="nota" style={{ marginTop: 16 }}>{d.rotulo}.</p>
      </>}
    </>
  )
}

function Baixa({ t, aoSalvar }: { t: AcaoLinha; aoSalvar: () => void }) {
  const [aceito, setAceito] = useState<boolean>(t.tarefa.aceito ?? true)
  const [executado, setExecutado] = useState<boolean>(t.tarefa.executado ?? true)
  const [comp, setComp] = useState(t.tarefa.complemento ?? '')
  const [erro, setErro] = useState<string | null>(null)
  const [salvando, setSalvando] = useState(false)

  async function salvar(a: boolean, e: boolean) {
    setSalvando(true); setErro(null)
    try { await api.baixaTarefa(t.tarefa.id!, { aceito: a, executado: a && e, complemento: comp }); aoSalvar() }
    catch (x) { setErro(msg(x)) } finally { setSalvando(false) }
  }
  const simNao = (v: boolean, set: (b: boolean) => void, desligado = false) => (
    <div className="ds-simnao">
      <button className={v ? 'on' : ''} disabled={desligado} onClick={() => set(true)}>Sim</button>
      <button className={!v ? 'on' : ''} disabled={desligado} onClick={() => set(false)}>Não</button>
    </div>
  )

  return (
    <div className="ar-det">
      <div>
        <h3>Dar baixa nesta tarefa</h3>
        <p className="sub">O que a área respondeu. A baixa aparece em Ações registradas e na tela de cada ordem.</p>
        {erro && <p className="aviso" role="alert">{erro}</p>}
        <dl className="ar-dl ds-form">
          <div><dt>Recebido</dt><dd>Sim, em {fmtDia(t.tarefa.recebidaEm ?? t.enviadaEm)}</dd></div>
          <div><dt>Aceito</dt><dd>{simNao(aceito, setAceito)}</dd></div>
          <div><dt>Executado</dt><dd>{simNao(aceito && executado, setExecutado, !aceito)}</dd></div>
          <div><dt>Complemento</dt><dd><textarea value={comp} onChange={e => setComp(e.target.value)} placeholder="Texto livre, opcional" rows={3} /></dd></div>
          {t.tarefa.baixaEm && <div><dt>Última baixa</dt><dd>{fmtDia(t.tarefa.baixaEm)}{t.tarefa.baixaPor ? `, ${t.tarefa.baixaPor}` : ''}</dd></div>}
        </dl>
        <div className="ar-botoes">
          <button className="btn btn-claro-p" disabled={salvando} onClick={() => salvar(true, true)}>Recebido e executado</button>
          <button className="btn btn-o btn-claro" disabled={salvando} onClick={() => salvar(aceito, executado)}>Salvar baixa</button>
          <Link className="btn btn-o btn-claro" to={`/ordens?acao=${t.id}&grupo=piloto`}>Ver as {fmtInt(t.recebem)} ordens</Link>
        </div>
        {t.texto && <details className="ar-texto"><summary>Texto que acompanhou o envio</summary><p>{t.texto}</p></details>}
      </div>
      <div>
        <h3>O que esta baixa faz</h3>
        <dl className="ar-dl">
          <div><dt>Registra</dt><dd>que a área recebeu e fez</dd></div>
          <div><dt>Não altera</dt><dd>a base de ordens</dd></div>
          <div><dt>Quem diz se houve coleta</dt><dd>a próxima carga da base</dd></div>
          {t.piloto && <div><dt>Grupo de controle</dt><dd>{fmtInt(t.controle)} ordens, não vieram para cá</dd></div>}
        </dl>
        <p className="nota">+ O portal não inventa resposta do cliente, visita nem devolução.</p>
      </div>
    </div>
  )
}

const primeiraMinuscula = (s: string) => (s ? s[0].toLowerCase() + s.slice(1) : s)
