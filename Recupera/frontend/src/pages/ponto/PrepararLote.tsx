import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type MetaPonto, type PreviaLote, type RascunhoAgente, type ResultadoLote, type SituacaoLote } from '../../api/client'
import { Janela } from '../../components/Janela'
import { fmtInt } from '../../util/formato'

const ROTULO_SIMULADO = 'Integração simulada. Nenhum sistema da Vivo foi acionado.'
export const SITUACAO: Record<SituacaoLote, string> = { ACEITO: 'Aceito', ACEITO_PARCIAL: 'Aceito em parte', RECUSADO: 'Recusado' }
const msg = (e: unknown) => (e instanceof Error ? e.message : String(e))
const ordens = (n: number) => (n === 1 ? '1 ordem' : `${fmtInt(n)} ordens`)

/**
 * T12 | Preparar e registrar o lote (docs/12), janela sobre a lista do ponto. Passos na mesma janela: selecao, piloto,
 * texto, revisao e "Disparar (simulado)". O disparo grava o lote e chama o sistema simulado do destino, dentro da
 * aplicacao; a janela mostra a resposta. Nenhum sistema da Vivo e acionado (CLAUDE.md, regras 2 e 8).
 */
export function PrepararLote({ ponto, query, marcadas, total, aoFechar }:
  { ponto: MetaPonto; query: string; marcadas: string[]; total: number; aoFechar: () => void }) {
  const [todas, setTodas] = useState(marcadas.length === 0)
  const [piloto, setPiloto] = useState(ponto.piloto)
  const [previa, setPrevia] = useState<PreviaLote | null>(null)
  const [texto, setTexto] = useState('')
  const [editado, setEditado] = useState(false)
  const [erro, setErro] = useState<string | null>(null)
  const [enviando, setEnviando] = useState(false)
  const [resultado, setResultado] = useState<ResultadoLote | null>(null)
  const [doAgente, setDoAgente] = useState<RascunhoAgente | null>(null)
  const [preparando, setPreparando] = useState(false)
  const num = String(ponto.numero).padStart(2, '0')

  useEffect(() => {
    let vivo = true
    setErro(null)
    api.previaLote(ponto.numero, query, { todas, piloto: false, ordens: todas ? undefined : marcadas })
      .then(p => { if (!vivo) return; setPrevia(p); if (!editado) { setTexto(p.texto); setDoAgente(null) } })
      .catch(e => { if (vivo) setErro(msg(e)) })
    return () => { vivo = false }
    // o rascunho acompanha a selecao; texto editado pelo usuario nao e sobrescrito
  }, [todas, ponto.numero, query])

  const quantidade = previa?.quantidade ?? (todas ? total : marcadas.length)
  const acao = Math.ceil(quantidade / 2)
  const controle = quantidade - acao
  const pequena = piloto && previa ? controle < previa.amostraMinima : false

  /** Passo 3: o agente refaz o rascunho com os numeros do ponto e os campos de origem. O usuario ainda edita. */
  async function prepararComAgente() {
    setPreparando(true); setErro(null)
    try {
      const r = await api.rascunhoLote(ponto.numero, query, { todas, piloto: false, ordens: todas ? undefined : marcadas })
      setDoAgente(r); setTexto(r.texto); setEditado(false)
    } catch (e) {
      setErro(msg(e))
    } finally {
      setPreparando(false)
    }
  }

  async function disparar() {
    setEnviando(true); setErro(null)
    try {
      setResultado(await api.registrarLote(ponto.numero, query, { todas, piloto, texto, ordens: todas ? undefined : marcadas }))
    } catch (e) {
      setErro(msg(e))
    } finally {
      setEnviando(false)
    }
  }

  if (resultado) {
    const r = resultado
    return (
      <Janela titulo="Lote registrado" sub={`Ponto ${num}, ${ponto.nome}. Destino: ${r.sistemaRotulo}.`} larga aoFechar={aoFechar}
              pe={<button className="btn" onClick={aoFechar} data-foco>Fechar</button>}>
        <p className="aviso aviso-g" role="note">{ROTULO_SIMULADO}</p>
        <div className={`lote-resposta sit-${r.situacao.toLowerCase()}`} role="status">
          <div className="lote-resposta-cab">
            <span className="etiqueta">{SITUACAO[r.situacao]}</span>
            <span className="mono">{r.protocolo}</span>
          </div>
          <p className="lote-resposta-msg">{r.mensagem}</p>
          <dl className="lote-numeros">
            <div><dt>Enviadas</dt><dd>{fmtInt(r.enviadas)}</dd></div>
            <div><dt>Aceitas</dt><dd>{fmtInt(r.aceitas)}</dd></div>
            <div><dt>Recusadas</dt><dd>{fmtInt(r.recusadas)}</dd></div>
            {r.piloto && <div><dt>Em controle, não enviadas</dt><dd>{fmtInt(r.grupoControle ?? 0)}</dd></div>}
          </dl>
          {Object.keys(r.motivos).length > 0 && (
            <ul className="lote-motivos">
              {Object.entries(r.motivos).map(([m, n]) => <li key={m}><b>{fmtInt(n)}</b> {m}</li>)}
            </ul>
          )}
          {r.piloto && <p className="nota">Piloto: {ordens(r.grupoAcao ?? 0)} no grupo de ação e {ordens(r.grupoControle ?? 0)} no de controle,
            sorteadas com a semente <span className="mono">{r.semente}</span>, gravada no lote.</p>}
        </div>
        <div className="acoes-linha" style={{ marginTop: 18 }}>
          <Link className="btn btn-o" to={`/integracoes/${r.integracao}`}>Ver na caixa de saída</Link>
          <a className="btn btn-o" href={r.csv} download>Baixar o CSV do lote</a>
        </div>
      </Janela>
    )
  }

  return (
    <Janela titulo="Preparar o lote" sub={`Ponto ${num}, ${ponto.nome}. Destino: ${ponto.destinoRotulo ?? ''}.`} larga aoFechar={aoFechar}
            pe={<>
              <button className="btn btn-o" onClick={aoFechar}>Cancelar</button>
              <button className="btn" onClick={disparar} disabled={!previa || enviando || quantidade === 0 || (piloto && quantidade < 2) || !texto.trim()}>
                {enviando ? 'Disparando…' : 'Disparar (simulado)'}
              </button>
            </>}>
      <p className="aviso aviso-g" role="note">{ROTULO_SIMULADO}</p>
      {erro && <p className="aviso" role="alert" style={{ marginTop: 12 }}>{erro}</p>}

      <ol className="passos">
        <li>
          <h3>Seleção</h3>
          <fieldset className="escolha">
            <legend className="sr">Quais ordens entram no lote</legend>
            <div className="escolha-ops">
              <label><input type="radio" name="selecao" checked={!todas} disabled={marcadas.length === 0} onChange={() => setTodas(false)} />
                <span>{marcadas.length === 0 ? 'Nenhuma ordem marcada' : `As ${ordens(marcadas.length)} marcadas`}</span></label>
              <label><input type="radio" name="selecao" checked={todas} onChange={() => setTodas(true)} />
                <span>Todas as {ordens(total)} do filtro</span></label>
            </div>
          </fieldset>
          <p className="nota">Recorte: {previa?.filtros ?? '…'}</p>
        </li>

        <li>
          <h3>Piloto <span className="passo-op">opcional</span></h3>
          <label className="check-linha">
            <input type="checkbox" checked={piloto} onChange={e => setPiloto(e.target.checked)} />
            <span>Dividir em grupo de ação e grupo de controle</span>
          </label>
          <p className="nota">
            Metade cada, por sorteio com a semente gravada no lote. Só o grupo de ação vai ao sistema; o grupo de controle fica
            registrado para a tela Medida comparar o desfecho dos dois depois da próxima carga.
            {ponto.piloto && ' Este ponto foi indicado para piloto.'}
          </p>
          {pequena && <p className="aviso" style={{ marginTop: 8 }}>Cada grupo fica com menos de {previa?.amostraMinima} ordens: a comparação vai aparecer como amostra pequena.</p>}
        </li>

        <li>
          <h3>{previa?.tipoTexto ?? 'Texto'}</h3>
          <div className="texto-lote-cab">
            <span className="etiqueta etiqueta-g">{editado ? 'Editado por você' : doAgente?.textoOrigem ?? previa?.textoOrigem ?? 'Rascunho montado por regra'}</span>
            {(editado || doAgente) && previa && texto !== previa.texto && (
              <button className="lnk" onClick={() => { setTexto(previa.texto); setEditado(false); setDoAgente(null) }}>Voltar ao rascunho</button>
            )}
            <button className="btn btn-o btn-p" disabled={!previa || preparando} onClick={prepararComAgente}>
              {preparando ? 'Preparando' : doAgente ? 'Preparar de novo' : 'Preparar com o agente'}
            </button>
          </div>
          <label className="sr" htmlFor="texto-lote">{previa?.tipoTexto ?? 'Texto do lote'}</label>
          <textarea id="texto-lote" className="texto-lote" rows={7} value={texto}
                    onChange={e => { setTexto(e.target.value); setEditado(true) }} />
          <p className="nota">Texto para a área de destino, nunca mensagem ao cliente. A Aura usa os modelos de mensagem da Vivo.</p>
        </li>

        <li>
          <h3>Revisar</h3>
          <dl className="revisar">
            <div><dt>Destino</dt><dd>{previa?.destinoRotulo ?? ponto.destinoRotulo} <span className="etiqueta etiqueta-g">simulado</span></dd></div>
            <div><dt>Quantidade</dt><dd>{ordens(quantidade)}{piloto && quantidade >= 2 && `: ${fmtInt(acao)} no grupo de ação, ${fmtInt(controle)} no de controle`}</dd></div>
            <div><dt>Parâmetros</dt><dd>
              {previa?.parametros.length
                ? previa.parametros.map(p => (
                  <span key={p.chave} className="param-chip">
                    <span className="mono">{p.chave}</span> {p.valor ?? p.valorTexto}{p.unidade ? ` ${p.unidade}` : ''}
                    {' '}<em className={p.origem === 'INFORMADO_VIVO' ? '' : 'preliminar'}>{p.origem === 'INFORMADO_VIVO' ? 'informado pela Vivo' : 'preliminar'}</em>
                  </span>))
                : 'Nenhum parâmetro neste ponto.'}
            </dd></div>
          </dl>
        </li>
      </ol>
    </Janela>
  )
}
