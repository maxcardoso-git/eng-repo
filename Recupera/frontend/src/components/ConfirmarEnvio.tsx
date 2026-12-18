import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type MetaPonto, type PreviaEnvio, type ResultadoEnvio } from '../api/client'
import { Janela } from './Janela'
import { fmtInt } from '../util/formato'

const msg = (e: unknown) => (e instanceof Error ? e.message : String(e))
const ordens = (n: number) => (n === 1 ? '1 ordem' : `${fmtInt(n)} ordens`)

/**
 * Confirmar envio (docs/15, secao 5.8): janela sobre a origem (gatilho, lista ou ordem). Cinco blocos: o que vai, para
 * onde, como piloto, como se mede e o texto que acompanha. Confirmar grava a acao e cria a tarefa no destino simulado.
 * Nada sai do portal (CLAUDE.md, regra 2).
 */
const DESTINOS: [string, string][] = [['AURA', 'Aura'], ['TORRE', 'Torre'], ['SAP', 'SAP'], ['MOTOR', 'Motor de alocação'],
  ['GESTAO_PARCEIROS', 'Gestão de parceiros']]

/** grupo: envio que nao e situacao. comportamento: as ordens em aberto do comportamento, com o destino escolhido aqui
 *  (docs/15, secao 5.3); sugestao: gatilho sugerido pela IA ja aprovado, com o destino sugerido (secao 9.4). */
export function ConfirmarEnvio({ situacao, query, ordem, origem, grupo, destinoInicial, aoFechar }:
  { situacao: MetaPonto; query: string; ordem?: string; origem?: 'LISTA' | 'ORDEM' | 'GATILHO'
    grupo?: { comportamento?: string; sugestao?: number }; destinoInicial?: string; aoFechar: () => void }) {
  const [piloto, setPiloto] = useState(true)
  const [destino, setDestino] = useState<string | undefined>(grupo?.comportamento ? 'TORRE' : destinoInicial)
  const [previa, setPrevia] = useState<PreviaEnvio | null>(null)
  const [texto, setTexto] = useState('')
  const [editado, setEditado] = useState(false)
  const [erro, setErro] = useState<string | null>(null)
  const [enviando, setEnviando] = useState(false)
  const [preparando, setPreparando] = useState(false)
  const [resultado, setResultado] = useState<ResultadoEnvio | null>(null)
  const pedido = { situacao: situacao.numero, ordens: ordem ? [ordem] : undefined, piloto, origem: ordem ? 'ORDEM' as const : origem ?? 'LISTA',
    comportamento: grupo?.comportamento, sugestao: grupo?.sugestao, destino }

  useEffect(() => {
    let vivo = true
    setErro(null)
    api.previaEnvio(query, pedido)
      .then(p => { if (!vivo) return; setPrevia(p); if (!editado) setTexto(p.texto) })
      .catch(e => { if (vivo) setErro(msg(e)) })
    return () => { vivo = false }
  }, [piloto, situacao.numero, query, ordem, destino])

  async function comAgente() {
    setPreparando(true); setErro(null)
    try { const r = await api.rascunhoEnvio(query, pedido); setTexto(r.texto); setEditado(true) }
    catch (e) { setErro(msg(e)) } finally { setPreparando(false) }
  }

  async function confirmar() {
    setEnviando(true); setErro(null)
    try { setResultado(await api.enviar(query, { ...pedido, texto })) }
    catch (e) { setErro(msg(e)) } finally { setEnviando(false) }
  }

  if (resultado) {
    const r = resultado
    return (
      <Janela titulo={`Enviado à ${r.destinoRotulo} (simulado)`} sub={`${r.situacao} · ${r.rotulo}, nada foi gravado em sistema da Vivo`} larga aoFechar={aoFechar}
              pe={<><Link className="btn" to={`/acoes?acao=${r.acao}`} data-foco>Ver em Ações registradas</Link>
                <button className="btn btn-o" onClick={aoFechar}>Fechar</button></>}>
        <div className="ce-blocos">
          <div><span className="ce-rot">Protocolo</span><b className="ce-big">{r.protocolo}</b></div>
          <div><span className="ce-rot">Recebem a ação</span><b className="ce-big">{fmtInt(r.recebem)}</b>
            <p>A tarefa está em Destinos (simulado), aba {r.destinoRotulo}.</p></div>
          {r.piloto && <div><span className="ce-rot">Grupo de controle</span><b className="ce-big">{fmtInt(r.controle)}</b><p>Ficam como hoje, para comparação.</p></div>}
          {r.fora > 0 && <div><span className="ce-rot">Ficaram de fora</span><b className="ce-big">{fmtInt(r.fora)}</b><p>Já estavam em ação aberta desta situação.</p></div>}
        </div>
      </Janela>
    )
  }

  const p = previa
  return (
    <Janela titulo={`Confirmar envio à ${p?.destinoRotulo ?? situacao.destinoRotulo ?? ''}`}
            sub={`${situacao.nome} · envio simulado, nada é gravado em sistema da Vivo`} larga aoFechar={aoFechar}
            pe={<>
              <button className="btn" onClick={confirmar} disabled={!p || enviando || p.enviar === 0}>{enviando ? 'Enviando…' : 'Confirmar envio (simulado)'}</button>
              <button className="btn btn-o" onClick={aoFechar}>Cancelar</button>
              <span className="nota">Depois de confirmar, a ação aparece em Ações registradas com o protocolo.</span>
            </>}>
      {erro && <p className="aviso" role="alert">{erro}</p>}
      {p && p.fora > 0 && <p className="aviso aviso-g" role="note">
        {p.fora === p.quantidade ? (p.fora === 1 ? 'Esta ordem já está' : `As ${fmtInt(p.fora)} ordens já estão`)
          : `${ordens(p.fora)} de ${fmtInt(p.quantidade)} ficam de fora: já estão`} em ação aberta para esta situação.</p>}
      <div className="ce-blocos">
        <div>
          <span className="ce-rot">O que vai</span>
          <b>{p ? `${ordens(p.enviar)}, ${p.acompanha}` : '…'}</b>
          <p>Sem telefone, e-mail ou endereço.</p>
        </div>
        <div>
          <span className="ce-rot">Para onde</span>
          {grupo?.comportamento
            ? <select value={destino} onChange={e => setDestino(e.target.value)} aria-label="Destino">
                {DESTINOS.map(([c, r]) => <option key={c} value={c}>{r}</option>)}
              </select>
            : <b>{p?.destinoRotulo ?? situacao.destinoRotulo}</b>}
          <p>A tarefa aparece em Destinos (simulado), aba {p?.destinoRotulo ?? situacao.destinoRotulo}.</p>
        </div>
        <div>
          <span className="ce-rot">Como piloto</span>
          {!p ? <b>…</b> : p.avulsa ? <><b>Ordem avulsa</b><p>Vai sem grupo de controle.</p></>
            : <>
              <b>{p.piloto ? `${fmtInt(p.recebem)} recebem · ${fmtInt(p.controle)} ficam como controle` : `Todas as ${fmtInt(p.recebem)} recebem`}</b>
              {p.podePiloto && <label className="check-linha">
                <input type="checkbox" checked={piloto} onChange={e => setPiloto(e.target.checked)} />
                <span>Divisão por sorteio, metade e metade. Pode ser desligada.</span>
              </label>}
            </>}
        </div>
        <div>
          <span className="ce-rot">Como se mede</span>
          <b>{p?.medida ?? '…'}</b>
          <p>A cada nova carga, em Ações registradas.</p>
        </div>
      </div>
      <div className="ce-texto">
        <div className="ce-texto-cab">
          <span className="ce-rot">Texto que acompanha · {editado ? 'editado' : p?.textoOrigem.toLowerCase() ?? 'rascunho'}</span>
          <span className="nota">Opcional. Edite antes de confirmar.</span>
          <button className="btn btn-o btn-p" disabled={!p || preparando} onClick={comAgente}>{preparando ? 'Preparando' : 'Preparar com o agente'}</button>
        </div>
        <label className="sr" htmlFor="texto-envio">Texto que acompanha</label>
        <textarea id="texto-envio" className="texto-lote" rows={8} value={texto} onChange={e => { setTexto(e.target.value); setEditado(true) }} />
      </div>
    </Janela>
  )
}
