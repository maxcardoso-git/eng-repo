import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api, type DePara, type LinhaDePara, type ListaParametros, type ParametroLinha, type SituacaoRecalculo, type Tarefa,
  type TipoDePara } from '../api/client'
import { Cabecalho } from '../components/Cabecalho'
import { Carregando, Erro } from '../components/Estados'
import { Janela } from '../components/Janela'
import { useBase } from '../contexto/Base'
import { faixas, fmtData, fmtDec, fmtInt } from '../util/formato'

const msg = (e: unknown) => (e instanceof Error ? e.message : String(e))
const ORIGEM: Record<string, string> = { PRELIMINAR: 'preliminar', INFORMADO_VIVO: 'informado pela Vivo', FICTICIO: 'base fictícia' }
const ABAS: { tipo: TipoDePara; rotulo: string }[] = [
  { tipo: 'resultado', rotulo: 'Resultado da visita' }, { tipo: 'aura', rotulo: 'Status da Aura' },
  { tipo: 'ocorrencia', rotulo: 'Ocorrência da cerca' }, { tipo: 'parceiro', rotulo: 'Parceiro' },
]
const VALOR: Record<string, string> = {
  COLETA: 'Coleta', AUSENCIA: 'Ausência', ENDERECO: 'Endereço', RECUSA: 'Recusa', OUTRO: 'Outro', ENTREGUE_CD: 'Entregue no CD',
  DISPARO_VALIDADO: 'Disparo validado', AGENDOU: 'Agendou', JA_DEVOLVIDO: 'Já devolveu', PRECISA_AJUDA: 'Precisa de ajuda',
  REGULAR: 'Regular', ESPECIALIZADO: 'Especializado', LOJA: 'Loja', CORREIOS: 'Correios', INTERNO: 'Interno',
}
const fmtValor = (v: number) => (Number.isInteger(v) ? fmtInt(v) : fmtDec(v, 2))
const valorParam = (p: ParametroLinha) => (p.valor != null ? `${fmtValor(p.valor)}${p.unidade ? ` ${p.unidade}` : ''}`
  : p.valor_texto ? faixas(p.valor_texto, p.unidade) : '')

function Origem({ origem, nota }: { origem?: string; nota?: string | null }) {
  return (
    <span className="origem-cel">
      <span className={`etiqueta ${origem === 'INFORMADO_VIVO' ? 'etiqueta-g' : 'etiqueta-prel'}`}>{ORIGEM[origem ?? ''] ?? origem}</span>
      {nota && <span className="nota-cel">{nota}</span>}
    </span>
  )
}

/**
 * Aviso de recalculo: o resultado das telas so muda depois de recalcular. Mostra quando ha alteracao pendente e acompanha
 * a tarefa ate o fim (mesma fila das cargas).
 */
function Recalculo({ situacao, aoConcluir }: { situacao: SituacaoRecalculo; aoConcluir: () => void }) {
  const [tarefa, setTarefa] = useState<Tarefa | null>(situacao.tarefa?.situacao === 'EM_ANDAMENTO' ? situacao.tarefa : null)
  const [erro, setErro] = useState<string | null>(null)
  const { recarregar } = useBase()

  useEffect(() => {
    if (!tarefa || tarefa.situacao !== 'EM_ANDAMENTO') return
    const t = setTimeout(async () => {
      try {
        const n = await api.tarefa(tarefa.id)
        setTarefa(n)
        if (n.situacao === 'CONCLUIDA') { aoConcluir(); recarregar() }
        if (n.situacao === 'FALHOU') setErro(n.erro ?? 'O recálculo não terminou.')
      } catch (e) { setErro(msg(e)) }
    }, 1200)
    return () => clearTimeout(t)
  }, [tarefa, aoConcluir, recarregar])

  async function recalcular() {
    setErro(null)
    try { setTarefa(await api.recalcular('Parâmetros e de-para')) } catch (e) { setErro(msg(e)) }
  }

  if (tarefa?.situacao === 'EM_ANDAMENTO') {
    return (
      <div className="tarefa" role="status" aria-live="polite">
        <div className="tarefa-cab"><b>Recalculando a base</b><span>{tarefa.fase === 'AGREGANDO' ? 'atualizando os quadros' : 'aplicando de-para e parâmetros'}</span></div>
        <div className="progresso indeterminado" aria-hidden="true"><i /></div>
      </div>
    )
  }
  if (!situacao.pendente && !erro) {
    return <p className="nota recalc-ok">Telas em dia com os parâmetros e de-para. Último cálculo em {fmtData(situacao.ultimoCalculo)}.</p>
  }
  return (
    <div className="aviso recalc" role="status">
      <span>
        {erro ?? <>Há alteração de {fmtData(situacao.ultimaAlteracao)}, depois do último cálculo ({fmtData(situacao.ultimoCalculo)}).
          As telas ainda mostram o resultado anterior.</>}
      </span>
      <button className="btn" onClick={recalcular}>Recalcular agora</button>
    </div>
  )
}

/** Edicao de parametro em dois passos: o valor e a origem, depois a confirmacao (docs/12, T17). */
function JanelaParametro({ p, aoFechar, aoSalvar }: { p: ParametroLinha; aoFechar: () => void; aoSalvar: (l: ListaParametros) => void }) {
  const numerico = p.valor != null
  const [valor, setValor] = useState(numerico ? String(p.valor) : p.valor_texto ?? '')
  const [origem, setOrigem] = useState(p.origem)
  const [nota, setNota] = useState('')
  const [confirmar, setConfirmar] = useState(false)
  const [erro, setErro] = useState<string | null>(null)
  const [salvando, setSalvando] = useState(false)
  const novo = numerico ? `${valor}${p.unidade ? ` ${p.unidade}` : ''}` : valor

  async function salvar() {
    setSalvando(true); setErro(null)
    try {
      const corpo = numerico ? { valor: Number(valor.replace(',', '.')), origem, nota } : { valorTexto: valor, origem, nota }
      aoSalvar(await api.alterarParametro(p.chave, corpo))
    } catch (e) { setErro(msg(e)); setConfirmar(false) } finally { setSalvando(false) }
  }

  return (
    <Janela titulo={confirmar ? 'Confirmar a alteração' : 'Editar o parâmetro'} sub={<span className="mono">{p.chave}</span>} aoFechar={aoFechar}
            pe={confirmar
              ? <><button className="btn btn-o" onClick={() => setConfirmar(false)}>Voltar</button>
                  <button className="btn" onClick={salvar} disabled={salvando} data-foco>{salvando ? 'Salvando…' : 'Confirmar alteração'}</button></>
              : <><button className="btn btn-o" onClick={aoFechar}>Cancelar</button>
                  <button className="btn" onClick={() => setConfirmar(true)} disabled={!valor.trim()}>Revisar</button></>}>
      {erro && <p className="aviso" role="alert" style={{ marginBottom: 14 }}>{erro}</p>}
      {confirmar ? (
        <div className="confirmar-param">
          <p>Mudar <b className="mono">{p.chave}</b> de <b>{valorParam(p)}</b> ({ORIGEM[p.origem]}) para <b>{numerico ? novo : faixas(valor, p.unidade)}</b> ({ORIGEM[origem]})?</p>
          <p className="nota">Usado em {p.usado_em ?? 'nenhum ponto'}. A alteração fica registrada com o seu usuário. {p.recalcula
            ? 'Este parâmetro entra nos quadros agregados: as telas mudam depois de recalcular, o que esta tela oferece logo em seguida.'
            : 'As telas usam o novo valor na próxima consulta.'}</p>
        </div>
      ) : (
        <>
          <p className="sub" style={{ marginBottom: 16 }}>{p.descricao}</p>
          <div className="campo">
            <label htmlFor="param-valor">{numerico ? `Valor${p.unidade ? ` (${p.unidade})` : ''}` : 'Limites das faixas, separados por vírgula'}</label>
            <input id="param-valor" inputMode={numerico ? 'decimal' : 'text'} value={valor} onChange={e => setValor(e.target.value)}
                   aria-describedby={numerico ? undefined : 'param-faixas'} />
            {!numerico && <span id="param-faixas" className="nota-cel">Faixas: {faixas(valor, p.unidade)}</span>}
          </div>
          <div className="campo">
            <label htmlFor="param-origem">Origem</label>
            <select id="param-origem" className="select" value={origem} onChange={e => setOrigem(e.target.value as ParametroLinha['origem'])}>
              <option value="PRELIMINAR">Preliminar</option>
              <option value="INFORMADO_VIVO">Informado pela Vivo</option>
            </select>
          </div>
          <div className="campo">
            <label htmlFor="param-nota">Nota da origem (opcional)</label>
            <input id="param-nota" value={nota} maxLength={200} placeholder={origem === 'INFORMADO_VIVO' ? 'Ex.: informado pela Vivo em 15/12' : ''}
                   onChange={e => setNota(e.target.value)} />
          </div>
        </>
      )}
    </Janela>
  )
}

/** Edicao de uma linha de de-para (ou classificacao de um texto da fila). */
function JanelaDePara({ d, linha, nova, aoFechar, aoSalvar }:
  { d: DePara; linha: LinhaDePara; nova: boolean; aoFechar: () => void; aoSalvar: (r: DePara) => void }) {
  const [v, setV] = useState<LinhaDePara>({
    ...linha,
    motivo: linha.motivo ?? d.opcoes.motivo?.[0], status: linha.status ?? d.opcoes.status?.[0], tipo: linha.tipo ?? 'REGULAR',
    origem: linha.origem && linha.origem !== 'FICTICIO' ? linha.origem : 'PRELIMINAR',
  })
  const [erro, setErro] = useState<string | null>(null)
  const [salvando, setSalvando] = useState(false)
  const set = (k: keyof LinhaDePara, x: unknown) => setV(a => ({ ...a, [k]: x }))
  const lista = (k: string) => d.opcoes[k] ?? []

  async function salvar() {
    setSalvando(true); setErro(null)
    try {
      aoSalvar(await api.alterarDePara(d.tipo, {
        chave: v.chave, origem: v.origem ?? 'PRELIMINAR', motivo: v.motivo, sucesso: v.sucesso, status: v.status, respondeu: v.respondeu,
        agendou: v.agendou, insucesso: v.insucesso, tipo: v.tipo, transportadora: v.transportadora ?? null,
      }))
    } catch (e) { setErro(msg(e)) } finally { setSalvando(false) }
  }

  const select = (k: 'motivo' | 'status' | 'tipo', rotulo: string) => (
    <div className="campo">
      <label htmlFor={`dp-${k}`}>{rotulo}</label>
      <select id={`dp-${k}`} className="select" value={v[k] ?? ''} onChange={e => set(k, e.target.value)}>
        {lista(k).map(o => <option key={o} value={o}>{VALOR[o] ?? o}</option>)}
      </select>
    </div>
  )
  const check = (k: 'sucesso' | 'respondeu' | 'agendou' | 'insucesso', rotulo: string) => (
    <label className="check-linha"><input type="checkbox" checked={!!v[k]} onChange={e => set(k, e.target.checked)} /><span>{rotulo}</span></label>
  )

  return (
    <Janela titulo={nova ? 'Classificar o texto' : 'Editar o de-para'} sub={`${d.rotulo}. Campo da Vivo: ${d.campo}.`} aoFechar={aoFechar}
            pe={<><button className="btn btn-o" onClick={aoFechar}>Cancelar</button>
              <button className="btn" onClick={salvar} disabled={salvando}>{salvando ? 'Salvando…' : 'Salvar'}</button></>}>
      {erro && <p className="aviso" role="alert" style={{ marginBottom: 14 }}>{erro}</p>}
      <p className="dp-texto"><span className="mono">{v.chave}</span><span className="nota-cel">{fmtInt(v.uso)} {v.uso === 1 ? 'registro' : 'registros'} na base</span></p>
      {d.tipo === 'resultado' && <>{select('motivo', 'Motivo normalizado')}{check('sucesso', 'Conta como coleta')}</>}
      {d.tipo === 'aura' && <>{select('status', 'Status normalizado')}{check('respondeu', 'O cliente respondeu a jornada')}
        {check('agendou', 'Conta como agendamento')}</>}
      {d.tipo === 'ocorrencia' && <>{select('motivo', 'Motivo normalizado')}{check('insucesso', 'Conta como insucesso')}</>}
      {d.tipo === 'parceiro' && <>{select('tipo', 'Tipo do parceiro')}
        <div className="campo">
          <label htmlFor="dp-transp">Transportadora na cerca (Toolbox)</label>
          <input id="dp-transp" value={v.transportadora ?? ''} maxLength={120} onChange={e => set('transportadora', e.target.value)} />
        </div></>}
      <div className="campo" style={{ marginTop: 14 }}>
        <label htmlFor="dp-origem">Origem</label>
        <select id="dp-origem" className="select" value={v.origem} onChange={e => set('origem', e.target.value)}>
          <option value="PRELIMINAR">Preliminar</option>
          <option value="INFORMADO_VIVO">Informado pela Vivo</option>
        </select>
      </div>
    </Janela>
  )
}

function SecaoDePara({ versao, aoAlterar }: { versao: number; aoAlterar: () => void }) {
  const [sp, setSp] = useSearchParams()
  const tipo = (ABAS.find(a => a.tipo === sp.get('depara'))?.tipo ?? 'resultado') as TipoDePara
  const [d, setD] = useState<DePara | null>(null)
  const [erro, setErro] = useState<string | null>(null)
  const [editando, setEditando] = useState<{ linha: LinhaDePara; nova: boolean } | null>(null)

  useEffect(() => {
    let vivo = true
    setErro(null)
    api.depara(tipo).then(r => { if (vivo) setD(r) }).catch(e => { if (vivo) setErro(msg(e)) })
    return () => { vivo = false }
  }, [tipo, versao])

  const escolher = (t: TipoDePara) => { const n = new URLSearchParams(sp); n.set('depara', t); setSp(n, { replace: true }) }
  const valorDe = (l: LinhaDePara) => {
    if (tipo === 'resultado') {
      // a marca so aparece quando o sucesso foge do motivo (coleta que nao conta, ou outro motivo que conta)
      const coleta = l.motivo === 'COLETA'
      return <>{VALOR[l.motivo ?? ''] ?? l.motivo}{!!l.sucesso !== coleta &&
        <span className="marca-sim">{l.sucesso ? 'conta como coleta' : 'não conta como coleta'}</span>}</>
    }
    if (tipo === 'aura') return <>{VALOR[l.status ?? ''] ?? l.status}{l.respondeu && <span className="marca-sim">respondeu</span>}{l.agendou && <span className="marca-sim">agendou</span>}</>
    if (tipo === 'ocorrencia') return <>{VALOR[l.motivo ?? ''] ?? l.motivo}{l.insucesso && <span className="marca-sim">insucesso</span>}</>
    return <>{VALOR[l.tipo ?? ''] ?? l.tipo}{l.transportadora && <span className="nota-cel">Toolbox: {l.transportadora}</span>}</>
  }
  const fila = tipo === 'parceiro' ? 'Tipo lido pelo nome, a confirmar' : 'A classificar'

  return (
    <section className="secao">
      <div className="secao-cab">
        <h2>De-para</h2>
        <p className="sub">Como cada texto da Vivo vira valor na análise. Texto fora do de-para entra sem motivo e aparece na fila.</p>
      </div>
      <div className="abas abas-dp" role="tablist" aria-label="Catálogos de de-para">
        {ABAS.map(a => (
          <button key={a.tipo} role="tab" aria-selected={a.tipo === tipo} className={a.tipo === tipo ? 'active' : ''} onClick={() => escolher(a.tipo)}>
            {a.rotulo}
          </button>
        ))}
      </div>
      {erro && <Erro mensagem={erro} />}
      {!d || d.tipo !== tipo ? <Carregando linhas={4} rotulo="Carregando o de-para" /> : (
        <div role="tabpanel" className="dp-painel">
          <p className="nota">Campo da Vivo: <span className="mono">{d.campo}</span>.</p>
          <div className={`dp-fila${d.aClassificar.length === 0 ? ' vazia' : ''}`}>
            <h3>{fila} <span className="contagem">{fmtInt(d.aClassificar.length)}</span></h3>
            {d.aClassificar.length === 0
              ? <p className="nota">Nenhum texto da base fora do de-para.</p>
              : (
                <ul>
                  {d.aClassificar.map(l => (
                    <li key={l.chave}>
                      <span className="mono">{l.chave}</span>
                      <span className="nota-cel">{fmtInt(l.uso)} {l.uso === 1 ? 'registro' : 'registros'}</span>
                      <button className="btn btn-o btn-p" onClick={() => setEditando({ linha: l, nova: tipo !== 'parceiro' })}>Classificar</button>
                    </li>
                  ))}
                </ul>
              )}
          </div>
          <div className="tabela-rolo">
            <table className="t">
              <thead><tr><th>Texto da base</th><th>Vira</th><th className="n">Registros</th><th>Origem</th><th>Alterado</th>
                <th className="acoes"><span className="sr">Editar</span></th></tr></thead>
              <tbody>
                {d.linhas.map(l => (
                  <tr key={l.chave}>
                    <td className="mono">{l.chave}</td>
                    <td className="dp-valor">{valorDe(l)}</td>
                    <td className="n">{fmtInt(l.uso)}</td>
                    <td><Origem origem={l.origem} /></td>
                    <td className="nota-cel">{l.alterado_por ? `${l.alterado_por}, ${fmtData(l.alterado_em)}` : ''}</td>
                    <td className="acoes"><button className="btn btn-o btn-p" onClick={() => setEditando({ linha: l, nova: false })}>Editar</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="nota" style={{ marginTop: 12 }}>Fonte: <span className="mono">{d.fonte}</span>.</p>
        </div>
      )}
      {editando && d && <JanelaDePara d={d} linha={editando.linha} nova={editando.nova} aoFechar={() => setEditando(null)}
                                      aoSalvar={r => { setD(r); setEditando(null); aoAlterar() }} />}
    </section>
  )
}

/**
 * T17 | Parametros e de-para (docs/12): os numeros que mudam o resultado, com valor, origem, quem alterou e quando, e os
 * catalogos que traduzem os textos da Vivo. Editar parametro pede confirmacao. O resultado muda depois de recalcular.
 */
export function Parametros() {
  const [versao, setVersao] = useState(0)
  const [d, setD] = useState<ListaParametros | null>(null)
  const [erro, setErro] = useState<string | null>(null)
  const [editando, setEditando] = useState<ParametroLinha | null>(null)

  useEffect(() => {
    let vivo = true
    api.parametros().then(r => { if (vivo) setD(r) }).catch(e => { if (vivo) setErro(msg(e)) })
    return () => { vivo = false }
  }, [versao])

  if (erro && !d) return <Erro mensagem={erro} />
  if (!d) return <Carregando linhas={8} rotulo="Carregando os parâmetros" />
  const preliminares = d.parametros.filter(p => p.origem !== 'INFORMADO_VIVO').length

  return (
    <>
      <Cabecalho sobre="Parâmetros" titulo="Parâmetros e de-para"
                 texto="Os números que mudam o resultado e os catálogos que traduzem os textos da Vivo. Toda alteração fica registrada com o usuário e a hora.">
        <div className="cab-numero"><b>{fmtInt(preliminares)}</b><span>de {fmtInt(d.parametros.length)} parâmetros ainda preliminares</span></div>
      </Cabecalho>

      <div style={{ marginTop: 24 }}>
        <Recalculo key={versao} situacao={d.recalculo} aoConcluir={() => setVersao(x => x + 1)} />
      </div>

      <section className="secao">
        <div className="secao-cab">
          <h2>Parâmetros</h2>
          <p className="sub">Valores preliminares existem para a tela funcionar. Quando a Vivo informar, a origem muda para "informado pela Vivo".</p>
        </div>
        <div className="tabela-rolo">
          <table className="t">
            <thead><tr><th>Parâmetro</th><th>Valor</th><th>Origem</th><th>Usado em</th><th>Alterado</th>
              <th className="acoes"><span className="sr">Editar</span></th></tr></thead>
            <tbody>
              {d.parametros.map(p => (
                <tr key={p.chave}>
                  <td><span className="mono">{p.chave}</span><span className="nota-cel param-desc">{p.descricao}</span></td>
                  <td><b>{valorParam(p)}</b></td>
                  <td><Origem origem={p.origem} nota={p.origem_nota} /></td>
                  <td>{p.usado_em}</td>
                  <td className="nota-cel">{p.alterado_por ? `${p.alterado_por}, ${fmtData(p.alterado_em)}` : ''}</td>
                  <td className="acoes"><button className="btn btn-o btn-p" onClick={() => setEditando(p)}>Editar</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {d.historico.length > 0 && (
          <details className="historico">
            <summary>Histórico de alterações ({fmtInt(d.historico.length)})</summary>
            <table className="t">
              <thead><tr><th>Quando</th><th>Parâmetro</th><th>Antes</th><th>Depois</th><th>Por</th></tr></thead>
              <tbody>
                {d.historico.map((h, i) => (
                  <tr key={i}><td>{fmtData(h.alterado_em)}</td><td className="mono">{h.chave}</td><td>{h.valor_antes}</td><td>{h.valor_depois}</td><td>{h.alterado_por}</td></tr>
                ))}
              </tbody>
            </table>
          </details>
        )}
        <p className="nota" style={{ marginTop: 12 }}>Fonte: <span className="mono">{d.fonte}</span>.</p>
      </section>

      <SecaoDePara versao={versao} aoAlterar={() => api.parametros().then(setD).catch(() => undefined)} />

      {editando && <JanelaParametro p={editando} aoFechar={() => setEditando(null)} aoSalvar={l => { setD(l); setEditando(null) }} />}
    </>
  )
}
