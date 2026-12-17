import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api, type DePara, type LinhaDePara, type TipoDePara } from '../../api/client'
import { Carregando, Erro } from '../../components/Estados'
import { Janela } from '../../components/Janela'
import { fmtData, fmtInt } from '../../util/formato'
import { msg } from './comum'

const ORIGEM: Record<string, string> = { PRELIMINAR: 'preliminar', INFORMADO_VIVO: 'informado pela Vivo', FICTICIO: 'base fictícia' }
/** A classificacao dos parceiros tem bloco proprio em Regras e parametros; aqui ficam os outros catalogos e a transportadora. */
const ABAS: { tipo: TipoDePara; rotulo: string }[] = [
  { tipo: 'resultado', rotulo: 'Resultado da visita' }, { tipo: 'aura', rotulo: 'Status da Aura' },
  { tipo: 'ocorrencia', rotulo: 'Ocorrência da cerca' }, { tipo: 'parceiro', rotulo: 'Parceiro' },
]
export const VALOR: Record<string, string> = {
  COLETA: 'Coleta', AUSENCIA: 'Ausência', ENDERECO: 'Endereço', RECUSA: 'Recusa', OUTRO: 'Outro', ENTREGUE_CD: 'Entregue no CD',
  DISPARO_VALIDADO: 'Disparo validado', AGENDOU: 'Agendou', JA_DEVOLVIDO: 'Já devolveu', PRECISA_AJUDA: 'Precisa de ajuda',
  REGULAR: 'Regular', ESPECIALIZADO: 'Especializado', LOJA: 'Loja', CORREIOS: 'Correios', INTERNO: 'Interno',
}

function Origem({ origem, nota }: { origem?: string; nota?: string | null }) {
  return (
    <span className="origem-cel">
      <span className={`etiqueta ${origem === 'INFORMADO_VIVO' ? 'etiqueta-g' : 'etiqueta-prel'}`}>{ORIGEM[origem ?? ''] ?? origem}</span>
      {nota && <span className="nota-cel">{nota}</span>}
    </span>
  )
}

function JanelaDePara({ d, linha, nova, aoFechar, aoSalvar }:
  { d: DePara; linha: LinhaDePara; nova: boolean; aoFechar: () => void; aoSalvar: (r: DePara, motivo: string) => void }) {
  const [v, setV] = useState<LinhaDePara>({
    ...linha,
    motivo: linha.motivo ?? d.opcoes.motivo?.[0], status: linha.status ?? d.opcoes.status?.[0], tipo: linha.tipo ?? 'REGULAR',
    origem: linha.origem && linha.origem !== 'FICTICIO' ? linha.origem : 'PRELIMINAR',
  })
  const [erro, setErro] = useState<string | null>(null)
  const [salvando, setSalvando] = useState(false)
  const [justificativa, setJustificativa] = useState('')
  const set = (k: keyof LinhaDePara, x: unknown) => setV(a => ({ ...a, [k]: x }))
  const lista = (k: string) => d.opcoes[k] ?? []

  async function salvar() {
    setSalvando(true); setErro(null)
    try {
      const motivo = justificativa.trim()
      aoSalvar(await api.alterarDePara(d.tipo, {
        chave: v.chave, origem: v.origem ?? 'PRELIMINAR', justificativa, motivo: v.motivo, sucesso: v.sucesso, status: v.status, respondeu: v.respondeu,
        agendou: v.agendou, insucesso: v.insucesso, tipo: v.tipo, transportadora: v.transportadora ?? null,
      }), motivo)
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
              <button className="btn" onClick={salvar} disabled={salvando || justificativa.trim().length < 3}>{salvando ? 'Salvando…' : 'Salvar'}</button></>}>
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
      <div className="campo">
        <label htmlFor="dp-justificativa">Motivo da mudança</label>
        <textarea id="dp-justificativa" rows={2} maxLength={300} value={justificativa} placeholder="Obrigatório. Fica no histórico."
                  onChange={e => setJustificativa(e.target.value)} />
      </div>
      <p className="nota">Vale para as telas depois do recálculo, que começa ao salvar.</p>
    </Janela>
  )
}

/** De-para (docs/12, T17; docs/15, secao 3.5): como cada texto da Vivo vira valor na analise. Mudanca pede motivo. */
export function SecaoDePara({ versao, aoAlterar }: { versao: number; aoAlterar: (motivo: string) => void }) {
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
  const fila = 'A classificar'

  return (
    <section className="secao">
      <div className="secao-cab">
        <div>
          <h2>De-para</h2>
          <p className="sub">Como cada texto da Vivo vira valor na análise. Texto fora do de-para entra sem motivo e aparece na fila.</p>
        </div>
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
                                      aoSalvar={(r, motivo) => { setD(r); setEditando(null); aoAlterar(motivo) }} />}
    </section>
  )
}

