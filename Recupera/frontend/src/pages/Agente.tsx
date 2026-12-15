import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api, type RespostaAgente } from '../api/client'
import { BarraFiltros } from '../components/BarraFiltros'
import { Cabecalho } from '../components/Cabecalho'
import { Aguardando, Carregando, SemBase } from '../components/Estados'
import { useBase } from '../contexto/Base'
import { useDados } from '../hooks/useDados'
import { ROTULOS, rotuloValor, useFiltros } from '../hooks/useFiltros'
import { useOpcoes } from '../hooks/useOpcoes'
import { fmtDia, fmtInt } from '../util/formato'
import { CHAVES_DA_FRENTE } from './ponto/Analise'

const TEXTO = {
  1: { sobre: 'Frente 1 · Agente', titulo: 'Pergunte à auditoria',
       texto: 'Linguagem natural sobre o recorte carregado. Cada resposta mostra os campos e as fontes usadas.',
       placeholder: 'Sua pergunta sobre o recorte filtrado' },
  2: { sobre: 'Frente 2 · Agente', titulo: 'Pergunte aos perfis',
       texto: 'O mesmo mecanismo da frente 1, apontado para perfis, abordagens e parceiros.',
       placeholder: 'Sua pergunta sobre os perfis do recorte' },
  3: { sobre: 'Frente 3 · Agente', titulo: 'Pergunte sobre o funeral',
       texto: 'Histórico das ordens sem coleta, checklist de esgotamento e o que vira backlog no fechamento.',
       placeholder: 'Sua pergunta sobre as ordens sem coleta' },
} as const

type Troca = { id: number; pergunta: string; recorte: string; resposta?: RespostaAgente; erro?: string }

const numeros = (l: number[]) => l.map(n => `(${n})`).join(' ')

function TrocaVista({ x }: { x: Troca }) {
  const r = x.resposta
  return (
    <article className="troca">
      <div className="msg msg-voce">
        <div className="msg-k">Você</div>
        <p>{x.pergunta}</p>
      </div>
      <div className="msg msg-agente">
        <div className="msg-k">Agente Recupera+</div>
        {!r && !x.erro && <p className="msg-espera">Consultando a base</p>}
        {x.erro && <p className="aviso">{x.erro}</p>}
        {r && (r.aguardando
          ? <Aguardando titulo={r.aguardando.titulo} pergunta={numeros(r.aguardando.perguntas)} texto={r.resposta} />
          : <div className="msg-texto">{r.resposta.split(/\n{2,}/).map((t, i) => <p key={i}>{t}</p>)}</div>)}
        {r?.aviso && <p className="aviso" style={{ marginTop: 12 }}>{r.aviso}</p>}
        {r && r.campos.length > 0 && (
          <ul className="msg-campos" aria-label="Campos de origem">
            {r.campos.map(c => <li key={c}><code>{c}</code></li>)}
          </ul>
        )}
        {r && r.links.length > 0 && (
          <div className="msg-links">{r.links.map(l => <Link key={l.para} className="lnk" to={l.para}>{l.rotulo}</Link>)}</div>
        )}
        {r && (
          <div className="msg-carimbo">
            <span>{r.rotuloModo}</span>
            <span>{x.recorte}</span>
            {r.dataCorte && <span>corte {fmtDia(r.dataCorte)}</span>}
            {r.fontes.length > 0 && <span>fonte: {r.fontes.join('; ')}</span>}
          </div>
        )}
      </div>
    </article>
  )
}

/**
 * T7 | Agente (docs/12, secao 7). Pergunta em linguagem natural sobre o recorte da URL; a resposta vem das mesmas
 * consultas das telas e cita campos e fonte. Sem modelo configurado, a resposta e montada por regra e diz isso.
 * Cada resposta guarda o recorte em que foi feita: mudar o filtro nao reescreve o que ja foi respondido.
 * ?pergunta= (vindo de "Perguntar ao agente" na lista) pergunta uma vez e sai da URL.
 */
export function Agente({ frente }: { frente: 1 | 2 | 3 }) {
  const { query, ativos } = useFiltros()
  const [sp, setSp] = useSearchParams()
  const { estado } = useBase()
  const opcoes = useOpcoes()
  const t = TEXTO[frente]
  const { dados: at } = useDados(() => api.atalhosAgente(frente, query), `${frente}|${query}`)
  const [trocas, setTrocas] = useState<Troca[]>([])
  const [texto, setTexto] = useState('')
  const [pendente, setPendente] = useState(false)
  const seq = useRef(0)
  const veioDaUrl = useRef(false)
  const fim = useRef<HTMLFormElement>(null)

  const recorte = ativos.length ? ativos.map(a => `${ROTULOS[a.chave]}: ${rotuloValor(a.chave, a.valor)}`).join(' · ') : 'Base inteira'

  async function perguntar(p: string) {
    const pergunta = p.trim()
    if (!pergunta || pendente) return
    const id = ++seq.current
    setTrocas(l => [...l, { id, pergunta, recorte }])
    setTexto('')
    setPendente(true)
    try {
      const r = await api.agente(frente, pergunta, query)
      setTrocas(l => l.map(x => x.id === id ? { ...x, resposta: r, recorte: r.todaBase ? 'Toda a base, filtros ignorados' : x.recorte } : x))
    } catch (e) {
      setTrocas(l => l.map(x => x.id === id ? { ...x, erro: e instanceof Error ? e.message : 'O agente não respondeu.' } : x))
    } finally {
      setPendente(false)
    }
  }

  useEffect(() => {
    const p = sp.get('pergunta')
    if (!p || veioDaUrl.current) return
    veioDaUrl.current = true
    const n = new URLSearchParams(sp)
    n.delete('pergunta')
    setSp(n, { replace: true })
    perguntar(p)
    // so na chegada a tela
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  useEffect(() => {
    if (!trocas.length) return
    const reduz = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
    fim.current?.scrollIntoView({ behavior: reduz ? 'auto' : 'smooth', block: 'nearest' })
  }, [trocas])

  if (estado?.vazia) return <SemBase />

  const enviar = (e: FormEvent) => { e.preventDefault(); perguntar(texto) }

  return (
    <>
      <BarraFiltros chaves={CHAVES_DA_FRENTE[frente]} opcoes={opcoes}
                    dica={'O agente responde dentro dos filtros ativos. Para sair deles, a pergunta diz "em toda a base".'} />
      <Cabecalho sobre={t.sobre} titulo={t.titulo} texto={t.texto}>
        <div className="cab-numero">
          <b>{at?.ordens != null ? fmtInt(at.ordens) : '·'}</b>
          <span>{ativos.length ? 'ordens no recorte filtrado' : 'ordens na base inteira'}</span>
        </div>
      </Cabecalho>

      <section className="secao agente">
        <div className="conversa">
          <div aria-live="polite">
            {trocas.length === 0 && (
              <p className="conversa-vazia">
                Pergunte sobre o recorte filtrado ou escolha uma sugestão. Cada resposta diz como foi montada, cita os campos de
                origem e leva à tela de onde o número saiu.
              </p>
            )}
            {trocas.map(x => <TrocaVista key={x.id} x={x} />)}
          </div>
          <form className="pergunta" onSubmit={enviar} ref={fim}>
            <label className="sr" htmlFor="pergunta-agente">Pergunta ao agente</label>
            <input id="pergunta-agente" value={texto} onChange={e => setTexto(e.target.value)} maxLength={500}
                   placeholder={t.placeholder} autoComplete="off" />
            <button className="btn" disabled={!texto.trim() || pendente}>{pendente ? 'Consultando' : 'Perguntar'}</button>
          </form>
          <p className="nota">O agente não dispara, não altera ordem e não decide. Ele explica os números e prepara rascunho.</p>
          {trocas.length > 0 && !pendente && (
            <button className="lnk" style={{ marginTop: 14 }} onClick={() => setTrocas([])}>Limpar a conversa</button>
          )}
        </div>

        <aside className="agente-lado" aria-label="Sugestões">
          <div>
            <h2 className="lado-k">Sugestões com o filtro atual</h2>
            {!at && <Carregando linhas={4} rotulo="Carregando as sugestões" />}
            {at && (
              <ul className="sugestoes">
                {at.atalhos.map(a => (
                  <li key={a.pergunta}>
                    <button disabled={pendente} onClick={() => perguntar(a.pergunta)}>
                      <span>{a.pergunta}</span><small>{a.sobre}</small>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>
          {at && (
            <div className="modo-agente">
              <span className="etiqueta etiqueta-g">{at.rotuloModo}</span>
              <p>
                {at.modo === 'REGRA'
                  ? 'Sem modelo configurado, cada resposta é um texto fixo preenchido com as consultas das telas.'
                  : 'O modelo local reescreve o resultado das consultas das telas. Ele recebe só números e identificadores de ordem.'}
              </p>
            </div>
          )}
          {at?.aguardando && (
            <Aguardando titulo={at.aguardando.titulo} pergunta={numeros(at.aguardando.perguntas)} texto={at.aguardando.texto} />
          )}
        </aside>
      </section>
    </>
  )
}
