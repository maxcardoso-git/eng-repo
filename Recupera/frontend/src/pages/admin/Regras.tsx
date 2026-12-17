import { Fragment, useEffect, useRef, useState, type ReactNode } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { api, type Comportamento, type EfeitoRegra, type MudancaRegra, type Regra, type Regras as DadosRegras,
  type SituacaoRegra, type Tarefa } from '../../api/client'
import { Cabecalho } from '../../components/Cabecalho'
import { Carregando, Erro } from '../../components/Estados'
import { useBase } from '../../contexto/Base'
import { fmtData, fmtDia, fmtInt } from '../../util/formato'
import { msg, PainelTarefa, TrilhaAdmin, useTarefa } from './comum'
import { SecaoDePara } from './DePara'

const SITUACAO: Record<SituacaoRegra, string> = { PRELIMINAR: 'Preliminar', INFORMADO_VIVO: 'Informado pela Vivo', AGUARDA_VIVO: 'Aguarda a Vivo' }
const NOME_TEMA: Record<string, string> = { GERAL: 'Vale para tudo' }
const VIS1: Record<string, string> = {
  COLETA: 'Coleta', AUSENCIA: 'Ausência', ENDERECO: 'Endereço', RECUSA: 'Recusa', OUTRO: 'Outro', SEM_VISITA: 'Ainda sem visita',
}
const AURA1: Record<string, string> = { AGENDADO: 'Agendou', NAO_AGENDADO: 'Não agendou' }
const CLASSE: Record<string, string> = { PRELIMINAR: 'a classificar', REGULAR: 'Regular', ESPECIALIZADO: 'Especializado' }

export function Situacao({ s }: { s: SituacaoRegra }) {
  return <span className={`marca-sit marca-${s.toLowerCase()}`}>{SITUACAO[s] ?? s}</span>
}

/** A regra em frase, com o valor em caixa dentro dela (faixas: uma caixa por faixa). */
function Frase({ frase, valores }: { frase: string; valores: string[] }) {
  const [antes, depois] = frase.split('{valor}')
  return <>{antes}{valores.map((v, i) => <span key={i} className="regra-v">{v}</span>)}{depois ?? ''}</>
}
const valoresDe = (r: Regra) => (r.chave === 'P3_FAIXAS_DIAS' ? r.valorTela.split('; ') : [r.valorTela])

/** "3,9" vira ["0 a 3", "4 a 9", "10 ou mais"]; texto fora do formato volta null. */
function faixasDe(t: string) {
  const n = t.replace(/\s/g, '').split(',').filter(Boolean).map(Number)
  if (!n.length || n.some((x, i) => !Number.isInteger(x) || x < 0 || (i > 0 && x <= n[i - 1]))) return null
  return [...n.map((x, i) => `${i === 0 ? 0 : n[i - 1] + 1} a ${x}`), `${n[n.length - 1] + 1} ou mais`]
}

/**
 * Regras e parametros (docs/15, secao 3.5): o lugar unico das decisoes, por tema, em frase, com o valor editavel dentro
 * da frase. Mudar um valor mostra o efeito antes de salvar (quantas ordens entram e saem do que a regra alimenta), exige
 * motivo, fica no historico e recalcula as telas. Chegando de outra tela pela marca "preliminar" (?regra=CHAVE&volta=...),
 * abre ja na regra e, ao salvar ou cancelar, volta para a tela de origem.
 */
export function Regras() {
  const [sp] = useSearchParams()
  const nav = useNavigate()
  const alvo = sp.get('regra')
  const volta = sp.get('volta')
  const { estado } = useBase()
  const [d, setD] = useState<DadosRegras | null>(null)
  const [erro, setErro] = useState<string | null>(null)
  const [versao, setVersao] = useState(0)
  const [editando, setEditando] = useState<string | null>(alvo)
  const voltarAoTerminar = useRef(false)
  const [tarefa, setTarefa] = useTarefa(t => {
    setVersao(v => v + 1)
    if (voltarAoTerminar.current && t.situacao === 'CONCLUIDA' && volta) nav(volta)
    voltarAoTerminar.current = false
  })

  useEffect(() => {
    let vivo = true
    api.regras().then(r => { if (vivo) { setD(r); setErro(null) } }).catch(e => { if (vivo) setErro(msg(e)) })
    return () => { vivo = false }
  }, [versao, estado?.dataCorte])

  // chegando pela marca "preliminar": a regra vem para a vista
  useEffect(() => {
    if (d && alvo) document.getElementById(`regra-${alvo}`)?.scrollIntoView({ block: 'center' })
  }, [d, alvo])

  const ocupado = tarefa?.situacao === 'EM_ANDAMENTO'
  const fechar = () => { setEditando(null); if (volta) nav(volta) }
  const salvo = (t: { tarefa: Tarefa | null }) => {
    setEditando(null)
    setVersao(v => v + 1)
    if (t.tarefa) { voltarAoTerminar.current = !!volta; setTarefa(t.tarefa) }
    else if (volta) nav(volta)
  }

  return (
    <>
      <Cabecalho trilha={<TrilhaAdmin tela="Regras e parâmetros" />} titulo="As regras por trás de cada gatilho"
                 texto="Cada número que a ferramenta usa para decidir o que entra numa lista está aqui, em frase. Mudar um valor recalcula as telas. Os valores ainda não confirmados pela Vivo aparecem como preliminares.">
        {d && <span>{fmtInt(d.contagens.regras)} regras · {fmtInt(d.contagens.preliminares)} preliminares · {fmtInt(d.contagens.aguardam)} {d.contagens.aguardam === 1 ? 'aguarda' : 'aguardam'} a Vivo</span>}
      </Cabecalho>
      {tarefa && <PainelTarefa tarefa={tarefa} aoFechar={tarefa.situacao !== 'EM_ANDAMENTO' ? () => setTarefa(null) : undefined} />}
      {erro && <Erro mensagem={erro} />}
      {!d && !erro && <Carregando linhas={8} rotulo="Lendo as regras" />}

      {d && d.temas.filter(t => t.regras.length > 0).map(t => (
        <section key={t.tema} className="secao regras" aria-labelledby={`t-${t.tema}`}>
          <h2 id={`t-${t.tema}`}>{NOME_TEMA[t.tema] ?? t.nome}</h2>
          <div className="regras-grade" role="table" aria-labelledby={`t-${t.tema}`}>
            <div className="regras-cab" role="row">
              <span role="columnheader">Regra</span><span role="columnheader">Situação</span><span role="columnheader">Onde é usada</span>
              <span role="columnheader"><span className="sr">Editar</span></span>
            </div>
            {t.regras.map(r => (
              <Fragment key={r.chave}>
                <div className={`regra-linha${editando === r.chave ? ' on' : ''}`} id={`regra-${r.chave}`} role="row">
                  <span role="cell" className="regra-frase"><Frase frase={r.frase} valores={valoresDe(r)} /></span>
                  <span role="cell"><Situacao s={r.situacao} />{r.nota && <span className="nota-cel">{r.nota}</span>}</span>
                  <span role="cell" className="regra-uso">{r.usadoEm}</span>
                  <span role="cell" className="regra-acao">
                    <button className="lnk" aria-expanded={editando === r.chave} disabled={ocupado}
                            onClick={() => (editando === r.chave ? fechar() : setEditando(r.chave))}>
                      {editando === r.chave ? 'Editando ↓' : 'Editar'}
                    </button>
                  </span>
                </div>
                {editando === r.chave && <EditarRegra r={r} dadosAte={d.dadosAte} aoCancelar={fechar} aoSalvar={salvo} />}
              </Fragment>
            ))}
          </div>
        </section>
      ))}

      {d && (
        <section className="secao regras" aria-labelledby="t-comp">
          <h2 id="t-comp">Comportamentos do cliente</h2>
          <p className="sub" style={{ marginBottom: 12 }}>Cada ordem entra no primeiro comportamento cuja regra ela cumpre, na ordem abaixo: a primeira visita
            (tentativa 1 da base por ordem) e a primeira resposta à Aura (o último registro do primeiro dia de disparo).</p>
          <div className="regras-grade comp" role="table" aria-labelledby="t-comp">
            <div className="regras-cab" role="row">
              <span role="columnheader">Comportamento</span><span role="columnheader">Primeira visita</span>
              <span role="columnheader">Primeira resposta à Aura</span><span role="columnheader" className="n">Ordens</span>
              <span role="columnheader"><span className="sr">Editar</span></span>
            </div>
            {d.comportamentos.map(c => (
              <Fragment key={c.codigo}>
                <div className={`regra-linha${editando === `C:${c.codigo}` ? ' on' : ''}`} id={`regra-C-${c.codigo}`} role="row">
                  <span role="cell"><b>{c.nome}</b>{c.regra && <span className="nota-cel">{c.regra}</span>}</span>
                  <span role="cell">{c.vis1 ? VIS1[c.vis1] ?? c.vis1 : 'qualquer'}{c.canais && <span className="nota-cel">canal: {lista(c.canais).join(', ')}</span>}</span>
                  <span role="cell">{c.aura1 ? AURA1[c.aura1] ?? c.aura1 : 'qualquer'}</span>
                  <span role="cell" className="n mono">{fmtInt(c.ordens)}</span>
                  <span role="cell" className="regra-acao">
                    {c.codigo !== 'OUTRO' && (
                      <button className="lnk" aria-expanded={editando === `C:${c.codigo}`} disabled={ocupado}
                              onClick={() => setEditando(editando === `C:${c.codigo}` ? null : `C:${c.codigo}`)}>
                        {editando === `C:${c.codigo}` ? 'Editando ↓' : 'Editar'}
                      </button>
                    )}
                  </span>
                </div>
                {editando === `C:${c.codigo}` && <EditarComportamento c={c} dadosAte={d.dadosAte} aoCancelar={() => setEditando(null)} aoSalvar={salvo} />}
              </Fragment>
            ))}
          </div>
        </section>
      )}

      {d && (
        <div className="regras-pe">
          <section className="secao" aria-labelledby="t-parc">
            <h2 id="t-parc" className="regras-h">Classificação dos parceiros</h2>
            <Parceiros parceiros={d.parceiros} ocupado={ocupado} aoSalvar={async motivo => {
              setVersao(v => v + 1)
              try { setTarefa(await api.recalcular(motivo)) } catch (e) { setErro(msg(e)) }
            }} />
            <p className="nota" style={{ marginTop: 12 }}>Regular ou especializado. Quem informa é a Vivo; a ferramenta não classifica pelo nome.</p>
          </section>
          <section className="secao" aria-labelledby="t-hist">
            <div className="regras-h-linha">
              <h2 id="t-hist" className="regras-h">Histórico de alterações</h2>
              <a className="lnk" href={api.historicoRegrasCsvUrl}>Exportar (CSV)</a>
            </div>
            {d.historico.length === 0
              ? <><p className="nota">Nenhuma alteração ainda.</p>
                  <p className="nota">Cada mudança aparece aqui com a regra, o valor anterior, o valor novo, o motivo, quem mudou e quando. O histórico
                    nunca se apaga, nem ao apagar a base.</p></>
              : (
                <ol className="historico">
                  {d.historico.map(h => (
                    <li key={h.id}>
                      <b>{h.regra ?? h.chave}</b>
                      <span className="historico-de">{h.valor_antes ?? 'sem valor'} <i aria-hidden="true">→</i> {h.valor_depois ?? 'sem valor'}</span>
                      {h.motivo && <span className="historico-motivo">{h.motivo}</span>}
                      <span className="nota-cel">{h.alterado_por}, {fmtData(h.alterado_em)}</span>
                    </li>
                  ))}
                </ol>
              )}
          </section>
        </div>
      )}

      {d && <SecaoDePara versao={versao} aoAlterar={async motivo => {
        setVersao(v => v + 1)
        try { setTarefa(await api.recalcular(motivo)) } catch (e) { setErro(msg(e)) }
      }} />}
    </>
  )
}

const lista = (pg: string | null) => (pg ? pg.replace(/^\{|\}$/g, '').split(',').map(s => s.replace(/^"|"$/g, '')).filter(Boolean) : [])

/**
 * Efeito antes de salvar: a cada mudanca (com uma pausa curta), pede ao servidor o efeito, que aplica numa transacao
 * desfeita no fim. Resposta antiga que chega depois de uma nova e descartada.
 */
function useEfeito(m: MudancaRegra | null) {
  const [efeito, setEfeito] = useState<EfeitoRegra | null>(null)
  const [erro, setErro] = useState<string | null>(null)
  const [calculando, setCalculando] = useState(false)
  const chave = m ? JSON.stringify(m) : ''
  useEffect(() => {
    setEfeito(null); setErro(null)
    if (!m) { setCalculando(false); return }
    let vivo = true
    setCalculando(true)
    const t = setTimeout(() => {
      api.efeitoRegra(m).then(e => { if (vivo) setEfeito(e) }).catch(e => { if (vivo) setErro(msg(e)) })
        .finally(() => { if (vivo) setCalculando(false) })
    }, 650)
    return () => { vivo = false; clearTimeout(t) }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [chave])
  return { efeito, erro, calculando }
}

function PainelEdicao({ novo, efeito, motivo, setMotivo, pronto, salvar, cancelar, salvando, erro }:
  { novo: ReactNode; efeito: ReactNode; motivo: string; setMotivo: (s: string) => void; pronto: boolean; salvar: () => void
    cancelar: () => void; salvando: boolean; erro: string | null }) {
  return (
    <div className="regra-painel" role="region" aria-label="Editar a regra">
      <div className="regra-painel-cols">
        <div><span className="regra-painel-rot">Novo valor</span>{novo}</div>
        <div className="regra-efeito">{efeito}</div>
        <div>
          <label className="regra-painel-rot" htmlFor="motivo-regra">Motivo da mudança</label>
          <textarea id="motivo-regra" rows={3} maxLength={300} value={motivo} placeholder="Obrigatório. Fica no histórico."
                    onChange={e => setMotivo(e.target.value)} />
        </div>
      </div>
      {erro && <p className="regra-painel-erro" role="alert">{erro}</p>}
      <div className="regra-painel-pe">
        <button className="btn btn-claro" onClick={salvar} disabled={!pronto || salvando}>{salvando ? 'Salvando…' : 'Salvar e recalcular'}</button>
        <button className="btn btn-escuro" onClick={cancelar}>Cancelar</button>
        <span>A mudança vale para todas as telas e fica registrada com quem, quando e de quanto para quanto.</span>
      </div>
    </div>
  )
}

function Efeito({ m, efeito, erro, calculando, dadosAte }:
  { m: MudancaRegra | null; efeito: EfeitoRegra | null; erro: string | null; calculando: boolean; dadosAte: string | null }) {
  const rot = <span className="regra-painel-rot">Efeito antes de salvar{dadosAte ? ` · dados até ${fmtDia(dadosAte)}` : ''}</span>
  if (!m) return <>{rot}<p className="regra-efeito-nota">Mude o valor ou a situação para ver o efeito.</p></>
  if (calculando) return <>{rot}<p className="regra-efeito-nota" aria-busy="true">Calculando o efeito na base em uso…</p></>
  if (erro) return <>{rot}<p className="regra-efeito-nota" role="alert">{erro}</p></>
  if (!efeito) return rot
  if (efeito.semBase) return <>{rot}<p className="regra-efeito-nota">Sem base carregada: nenhuma lista para medir.</p></>
  if (efeito.semEfeito) return <>{rot}<p className="regra-efeito-nota">Nenhuma ordem entra ou sai das listas que esta regra alimenta.</p></>
  return (
    <>
      {rot}
      <ul className="regra-medidas">
        {efeito.medidas.map(x => (
          <li key={`${x.grupo}:${x.nome}`}>
            <span className="regra-num"><s>{fmtInt(x.antes)}</s> <i aria-hidden="true">→</i> <b>{fmtInt(x.depois)}</b></span>
            <span>{x.grupo}: {x.nome.charAt(0).toLowerCase() + x.nome.slice(1)}</span>
            <span className="regra-es">{x.entram > 0 && `entram ${fmtInt(x.entram)}`}{x.entram > 0 && x.saem > 0 && ', '}{x.saem > 0 && `saem ${fmtInt(x.saem)}`}</span>
          </li>
        ))}
      </ul>
    </>
  )
}

function EditarRegra({ r, dadosAte, aoCancelar, aoSalvar }:
  { r: Regra; dadosAte: string | null; aoCancelar: () => void; aoSalvar: (t: { tarefa: Tarefa | null }) => void }) {
  const faixas = r.chave === 'P3_FAIXAS_DIAS'
  const numerico = r.valor != null
  const [valor, setValor] = useState(numerico ? r.valor! : r.valorTexto ?? '')
  const [situacao, setSituacao] = useState<SituacaoRegra>(r.situacao)
  const [motivo, setMotivo] = useState('')
  const [salvando, setSalvando] = useState(false)
  const [erro, setErro] = useState<string | null>(null)

  const piloto = r.chave === 'PILOTO_DIVISAO'
  const n = Number(valor)
  const invalido = !r.editavel ? null
    : numerico ? (valor.trim() === '' || !Number.isInteger(n) || n < 0 || n > 1000 ? 'Use um número inteiro de 0 a 1000.'
      : piloto && (n < 1 || n > 99) ? 'Use de 1% a 99%.' : null)
    : faixas && !faixasDe(valor) ? 'Informe os limites crescentes separados por vírgula, como 3,9.' : null
  const mudouValor = r.editavel && (numerico ? String(n) !== r.valor : valor.replace(/\s/g, '') !== (r.valorTexto ?? ''))
  const mudou = mudouValor || situacao !== r.situacao
  const m: MudancaRegra | null = !mudou || invalido ? null : {
    tipo: 'PARAMETRO', chave: r.chave, situacao,
    valor: r.editavel && numerico ? n : null, valorTexto: r.editavel && !numerico ? valor.replace(/\s/g, '') : null,
  }
  const { efeito, erro: erroEfeito, calculando } = useEfeito(m)

  async function salvar() {
    if (!m) return
    setSalvando(true); setErro(null)
    try { aoSalvar(await api.salvarRegra({ ...m, motivo: motivo.trim() })) } catch (e) { setErro(msg(e)); setSalvando(false) }
  }

  const novo = (
    <>
      {r.editavel ? (
        <div className="regra-novo">
          <s>de {r.valorTela}</s> <span>para</span>
          {numerico
            ? <input className="regra-entrada" inputMode="numeric" value={valor} autoFocus aria-label="Novo valor"
                     onChange={e => setValor(e.target.value)} size={4} />
            : <input className="regra-entrada larga" value={valor} autoFocus aria-label="Limites das faixas, separados por vírgula"
                     onChange={e => setValor(e.target.value)} />}
          {r.unidade && <span>{r.unidade}</span>}
        </div>
      ) : <p className="regra-efeito-nota">Fixa nesta versão. Só a situação pode mudar.</p>}
      {faixas && !invalido && <p className="regra-efeito-nota">{faixasDe(valor)?.join('; ')} dias</p>}
      {invalido && <p className="regra-efeito-nota" role="alert">{invalido}</p>}
      <label className="regra-painel-rot" htmlFor={`sit-${r.chave}`} style={{ marginTop: 18 }}>Situação</label>
      <select id={`sit-${r.chave}`} className="select select-escuro" value={situacao} onChange={e => setSituacao(e.target.value as SituacaoRegra)}>
        {(Object.keys(SITUACAO) as SituacaoRegra[]).map(s => <option key={s} value={s}>{SITUACAO[s]}</option>)}
      </select>
    </>
  )

  return <PainelEdicao novo={novo} efeito={<Efeito m={m} efeito={efeito} erro={erroEfeito} calculando={calculando} dadosAte={dadosAte} />}
                       motivo={motivo} setMotivo={setMotivo} pronto={!!m && !calculando && motivo.trim().length >= 3}
                       salvar={salvar} cancelar={aoCancelar} salvando={salvando} erro={erro} />
}

function EditarComportamento({ c, dadosAte, aoCancelar, aoSalvar }:
  { c: Comportamento; dadosAte: string | null; aoCancelar: () => void; aoSalvar: (t: { tarefa: Tarefa | null }) => void }) {
  const [nome, setNome] = useState(c.nome)
  const [vis1, setVis1] = useState(c.vis1 ?? '')
  const [aura1, setAura1] = useState(c.aura1 ?? '')
  const [canais, setCanais] = useState(lista(c.canais).join(', '))
  const [motivo, setMotivo] = useState('')
  const [salvando, setSalvando] = useState(false)
  const [erro, setErro] = useState<string | null>(null)

  const listaCanais = canais.split(',').map(s => s.trim().toUpperCase()).filter(Boolean)
  const mudou = nome.trim() !== c.nome || vis1 !== (c.vis1 ?? '') || aura1 !== (c.aura1 ?? '') || listaCanais.join(',') !== lista(c.canais).join(',')
  const m: MudancaRegra | null = !mudou || !nome.trim() ? null
    : { tipo: 'COMPORTAMENTO', chave: c.codigo, nome: nome.trim(), vis1, aura1, canais: listaCanais }
  const { efeito, erro: erroEfeito, calculando } = useEfeito(m)

  async function salvar() {
    if (!m) return
    setSalvando(true); setErro(null)
    try { aoSalvar(await api.salvarRegra({ ...m, motivo: motivo.trim() })) } catch (e) { setErro(msg(e)); setSalvando(false) }
  }

  const novo = (
    <div className="regra-campos">
      <label>Nome<input className="regra-entrada larga" value={nome} maxLength={80} onChange={e => setNome(e.target.value)} /></label>
      <label>Primeira visita
        <select className="select select-escuro" value={vis1} onChange={e => setVis1(e.target.value)}>
          <option value="">qualquer</option>
          {Object.entries(VIS1).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select>
      </label>
      <label>Primeira resposta à Aura
        <select className="select select-escuro" value={aura1} onChange={e => setAura1(e.target.value)}>
          <option value="">qualquer</option>
          {Object.entries(AURA1).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select>
      </label>
      <label>Canal da desconexão (vírgula entre canais; vazio = qualquer)
        <input className="regra-entrada larga" value={canais} onChange={e => setCanais(e.target.value)} />
      </label>
    </div>
  )

  return <PainelEdicao novo={novo} efeito={<Efeito m={m} efeito={efeito} erro={erroEfeito} calculando={calculando} dadosAte={dadosAte} />}
                       motivo={motivo} setMotivo={setMotivo} pronto={!!m && !calculando && motivo.trim().length >= 3}
                       salvar={salvar} cancelar={aoCancelar} salvando={salvando} erro={erro} />
}

function Parceiros({ parceiros, ocupado, aoSalvar }:
  { parceiros: DadosRegras['parceiros']; ocupado: boolean; aoSalvar: (motivo: string) => void }) {
  const [mudando, setMudando] = useState<{ nome: string; classe: string } | null>(null)
  const [motivo, setMotivo] = useState('')
  const [erro, setErro] = useState<string | null>(null)
  const [salvando, setSalvando] = useState(false)
  const classeDe = (p: DadosRegras['parceiros'][number]) => (p.origem === 'PRELIMINAR' ? 'PRELIMINAR' : p.tipo)

  async function salvar() {
    if (!mudando) return
    const p = parceiros.find(x => x.nome === mudando.nome)!
    setSalvando(true); setErro(null)
    try {
      await api.alterarDePara('parceiro', {
        chave: p.nome, tipo: mudando.classe === 'PRELIMINAR' ? p.tipo : mudando.classe,
        origem: mudando.classe === 'PRELIMINAR' ? 'PRELIMINAR' : 'INFORMADO_VIVO', transportadora: p.transportadora, justificativa: motivo.trim(),
      })
      setMudando(null); setMotivo('')
      aoSalvar(motivo.trim())
    } catch (e) { setErro(msg(e)) } finally { setSalvando(false) }
  }

  if (parceiros.length === 0) return <p className="nota">Nenhum parceiro na base carregada.</p>
  return (
    <ul className="parceiros-lista">
      {parceiros.map(p => {
        const atual = classeDe(p)
        const aberto = mudando?.nome === p.nome
        return (
          <li key={p.nome}>
            <div className="parceiro-linha">
              <span><b>{p.nome}</b><span className="nota-cel">{fmtInt(p.ordens)} ordens com este parceiro final</span></span>
              <select className="select" aria-label={`Classificação de ${p.nome}`} disabled={ocupado || (!!mudando && !aberto)}
                      value={aberto ? mudando!.classe : atual}
                      onChange={e => { setErro(null); setMudando(e.target.value === atual ? null : { nome: p.nome, classe: e.target.value }) }}>
                {['PRELIMINAR', 'REGULAR', 'ESPECIALIZADO', ...(CLASSE[atual] ? [] : [atual])].map(k => <option key={k} value={k}>{CLASSE[k] ?? k.toLowerCase()}</option>)}
              </select>
            </div>
            {aberto && (
              <div className="parceiro-motivo">
                <label htmlFor={`motivo-${p.nome}`}>Motivo: de {CLASSE[atual] ?? atual} para {CLASSE[mudando!.classe] ?? mudando!.classe}</label>
                <input id={`motivo-${p.nome}`} value={motivo} maxLength={300} autoFocus placeholder="Obrigatório. Fica no histórico."
                       onChange={e => setMotivo(e.target.value)} />
                <div>
                  <button className="btn btn-p" onClick={salvar} disabled={salvando || motivo.trim().length < 3}>{salvando ? 'Salvando…' : 'Salvar e recalcular'}</button>
                  <button className="btn btn-o btn-p" onClick={() => { setMudando(null); setMotivo(''); setErro(null) }}>Cancelar</button>
                </div>
                {erro && <p className="aviso" role="alert">{erro}</p>}
              </div>
            )}
          </li>
        )
      })}
    </ul>
  )
}
