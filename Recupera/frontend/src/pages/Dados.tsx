import { useEffect, useRef, useState, type DragEvent } from 'react'
import { api, ApiErro, type Carga, type EstadoBase, type Tarefa } from '../api/client'
import { useBase } from '../contexto/Base'
import { Cabecalho } from '../components/Cabecalho'
import { Carregando, Erro } from '../components/Estados'
import { Janela } from '../components/Janela'
import { fmtBytes, fmtData, fmtDia, fmtInt } from '../util/formato'

const FASES: { chave: Tarefa['fase']; rotulo: string }[] = [
  { chave: 'PREPARANDO', rotulo: 'Preparando' },
  { chave: 'LENDO', rotulo: 'Lendo o arquivo' },
  { chave: 'GRAVANDO', rotulo: 'Gravando' },
  { chave: 'RECALCULANDO', rotulo: 'Recalculando' },
  { chave: 'AGREGANDO', rotulo: 'Agregando' },
  { chave: 'CONCLUIDA', rotulo: 'Concluída' },
]

const DESCRICAO: Record<string, string> = {
  ordem: 'Uma linha por ordem de desconexão. É a base de todas as análises.',
  eventos: 'Log de eventos da jornada (RETORNOS_IOP). Uma linha por evento.',
  aura: 'Disparos e respostas da Aura, por ordem.',
  cerca: 'Ocorrências da cerca eletrônica da Toolbox, pedido reversa.',
}

const ROTULO_CONTAGEM: Record<string, string> = {
  ordens: 'Ordens', tentativas: 'Tentativas de visita', eventos: 'Eventos', contatosAura: 'Contatos da Aura',
  ocorrenciasCerca: 'Ocorrências da cerca', cargas: 'Cargas', lotes: 'Lotes registrados', integracoes: 'Integrações simuladas',
}

const msg = (e: unknown) => (e instanceof Error ? e.message : String(e))

/** T2 | Dados (docs/12): base atual, carga dos quatro arquivos em ordem e limpeza total com confirmacao. */
export function Dados() {
  const { estado, erro, recarregar } = useBase()
  const [tarefa, setTarefa] = useState<Tarefa | null>(null)
  const [relatorio, setRelatorio] = useState<Carga | null>(null)
  const [apagar, setApagar] = useState(false)
  const [aviso, setAviso] = useState<string | null>(null)
  const [falha, setFalha] = useState<string | null>(null)

  // Retoma o acompanhamento se a pagina abriu com uma carga em andamento.
  useEffect(() => {
    if (estado?.tarefa?.situacao === 'EM_ANDAMENTO') setTarefa(t => t ?? estado.tarefa)
  }, [estado?.tarefa])

  // Acompanha a carga ate terminar; ao fim, relê o estado da base (topo, linha de contexto e esta tela).
  useEffect(() => {
    if (!tarefa || tarefa.situacao !== 'EM_ANDAMENTO') return
    const t = setTimeout(async () => {
      try {
        const n = await api.tarefa(tarefa.id)
        setTarefa(n)
        if (n.situacao !== 'EM_ANDAMENTO') await recarregar()
      } catch (e) {
        setTarefa({ ...tarefa, situacao: 'FALHOU', erro: msg(e) })
      }
    }, 700)
    return () => clearTimeout(t)
  }, [tarefa, recarregar])

  if (erro) return <Erro mensagem={erro} />
  if (!estado) return <Carregando linhas={6} rotulo="Carregando o estado da base" />

  const ocupado = tarefa?.situacao === 'EM_ANDAMENTO'
  const carregadas = estado.arquivos.filter(a => a.carga)

  const carregarFicticia = async () => {
    setFalha(null); setAviso(null)
    try { setTarefa(await api.carregarFicticia()) } catch (e) { setFalha(msg(e)) }
  }

  return (
    <>
      <Cabecalho sobre="Dados" titulo="Carregar e apagar a base"
                 texto="É aqui que a base fictícia dá lugar à base da Vivo. Cada arquivo é conferido contra o layout antes de gravar, e cada carga deixa um relatório de qualidade.">
        {!estado.vazia && <span className={`etiqueta${estado.tipo === 'FICTICIA' ? ' etiqueta-pink' : ''}`}>{estado.tipo === 'FICTICIA' ? 'Base fictícia' : 'Base da Vivo'}</span>}
      </Cabecalho>

      {aviso && <div className="aviso aviso-g" role="status" style={{ marginTop: 24 }}>{aviso}</div>}
      {tarefa && <PainelTarefa tarefa={tarefa} aoFechar={tarefa.situacao !== 'EM_ANDAMENTO' ? () => setTarefa(null) : undefined} />}

      <section className="secao" aria-labelledby="t-atual">
        <div className="secao-cab">
          <div>
            <h2 id="t-atual">Base atual</h2>
            {estado.vazia
              ? <p className="sub">Nenhuma base carregada. Comece pela base por ordem, ou carregue a base fictícia para conhecer as telas.</p>
              : <p className="sub">Data de corte <b className="mono">{fmtDia(estado.dataCorte)}</b>, a maior data encontrada na base por ordem. Idades e prazos contam até ela.</p>}
          </div>
          {estado.vazia && estado.ficticiaDisponivel && (
            <button className="btn" onClick={carregarFicticia} disabled={ocupado}>Carregar a base fictícia</button>
          )}
        </div>
        {falha && <div className="aviso" role="alert" style={{ marginBottom: 16 }}>{falha}</div>}
        {carregadas.length > 0 && (
          <div className="tabela-rolo">
            <table className="t">
              <thead>
                <tr>
                  <th>Arquivo</th><th>Carregado em</th><th className="n">Lidas</th><th className="n">Rejeitadas</th><th className="n">Duplicadas</th>
                  <th className="n">Datas corrigidas</th><th className="n">Sem ordem</th><th className="n">Fora de catálogo</th><th className="acoes" />
                </tr>
              </thead>
              <tbody>
                {carregadas.map(({ tipo, rotulo, carga }) => carga && (
                  <tr key={tipo}>
                    <td><b>{rotulo}</b><br /><span className="mono" style={{ color: 'var(--g600)', fontSize: 11.5 }}>{carga.arquivo}</span></td>
                    <td className="mono">{fmtData(carga.concluidaEm)}</td>
                    <Num v={carga.linhasLidas} /><Num v={carga.linhasRejeitadas} /><Num v={carga.duplicados} />
                    <Num v={carga.datasCorrigidas} /><Num v={carga.linhasSemOrdem} /><Num v={carga.foraCatalogo} />
                    <td className="acoes"><button className="lnk" onClick={() => setRelatorio(carga)}>Ver relatório</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="secao" aria-labelledby="t-carregar">
        <div className="secao-cab">
          <div>
            <h2 id="t-carregar">Carregar arquivos</h2>
            <p className="sub">Nesta ordem: a base por ordem primeiro, depois eventos, Aura e cerca. Aceita CSV (ponto e vírgula, UTF-8) e XLSX.
              Arquivo XLSB precisa ser convertido antes com <code>scripts/converter_xlsb.py</code>.</p>
          </div>
        </div>
        <div className="envios">
          {estado.arquivos.map((a, i) => (
            <Envio key={a.tipo} n={i + 1} arquivo={a} ocupado={ocupado} baseTipo={estado.tipo}
                   aoIniciar={t => { setAviso(null); setTarefa(t) }} />
          ))}
        </div>
      </section>

      {!estado.vazia && (
        <section className="secao" aria-labelledby="t-apagar">
          <div className="perigo">
            <div>
              <h2 id="t-apagar">Apagar toda a base</h2>
              <p className="sub">Apaga ordens, eventos, contatos, ocorrências, cargas, lotes e tudo o que foi calculado a partir deles, numa transação só.
                Ficam usuários, parâmetros, de-para e a lista de pontos. A limpeza fica registrada.</p>
            </div>
            <button className="btn btn-perigo" onClick={() => setApagar(true)} disabled={ocupado}>Apagar toda a base</button>
          </div>
        </section>
      )}

      {relatorio && <Relatorio carga={relatorio} aoFechar={() => setRelatorio(null)} />}
      {apagar && (
        <ApagarBase aoFechar={() => setApagar(false)}
                    aoApagar={async ordens => { setApagar(false); setTarefa(null); await recarregar(); setAviso(`Base apagada: ${fmtInt(ordens)} ordens e tudo o que estava ligado a elas. A limpeza ficou registrada com usuário, data e contagens.`) }} />
      )}
    </>
  )
}

function Num({ v }: { v: number }) {
  return <td className={`n${v ? '' : ' zero'}`}>{fmtInt(v)}</td>
}

function PainelTarefa({ tarefa, aoFechar }: { tarefa: Tarefa; aoFechar?: () => void }) {
  const atual = FASES.findIndex(f => f.chave === tarefa.fase)
  const lendo = tarefa.fase === 'LENDO' && tarefa.percentual != null
  const titulo = tarefa.situacao === 'FALHOU' ? 'A carga não terminou' : tarefa.situacao === 'CONCLUIDA' ? 'Carga concluída' : 'Carregando'
  return (
    <div className="tarefa" role="status" aria-live="polite" style={{ marginTop: 28 }}>
      <div className="tarefa-cab">
        <b>{titulo}{tarefa.rotulo ? `: ${tarefa.rotulo}` : ''}</b>
        <span>{tarefa.arquivo ?? tarefa.descricao}{tarefa.linhas > 0 ? ` · ${fmtInt(tarefa.linhas)} linhas` : ''}</span>
      </div>
      {tarefa.situacao === 'FALHOU' ? (
        <div className="aviso" role="alert">{tarefa.erro ?? 'Erro interno. O registro técnico está no log da aplicação.'} Nada desta carga foi gravado.</div>
      ) : (
        <>
          <ol className="fases">
            {FASES.map((f, i) => (
              <li key={f.chave} className={tarefa.situacao === 'CONCLUIDA' || i < atual ? 'feita' : i === atual ? 'atual' : ''}>{f.rotulo}</li>
            ))}
          </ol>
          {tarefa.situacao === 'EM_ANDAMENTO' && (
            <div className={`progresso${lendo ? '' : ' indeterminado'}`} aria-hidden="true"><i style={{ width: `${tarefa.percentual ?? 0}%` }} /></div>
          )}
        </>
      )}
      {aoFechar && <div><button className="lnk" onClick={aoFechar}>Fechar este aviso</button></div>}
    </div>
  )
}

type Recusa = { mensagem: string; faltando?: string[]; sobrando?: string[] }

function Envio({ n, arquivo: a, ocupado, baseTipo, aoIniciar }:
  { n: number; arquivo: EstadoBase['arquivos'][number]; ocupado: boolean; baseTipo: EstadoBase['tipo']; aoIniciar: (t: Tarefa) => void }) {
  const [arquivo, setArquivo] = useState<File | null>(null)
  const [sintetica, setSintetica] = useState<boolean | null>(null)
  const [enviado, setEnviado] = useState<number | null>(null)
  const [recusa, setRecusa] = useState<Recusa | null>(null)
  const [alvo, setAlvo] = useState(false)
  const entrada = useRef<HTMLInputElement>(null)
  const bloqueado = !a.habilitado

  const escolher = (f?: File | null) => {
    setRecusa(null)
    if (!f) return
    if (/\.xlsb$/i.test(f.name)) {
      setArquivo(null)
      setRecusa({ mensagem: 'Arquivo XLSB não é lido aqui. Converta antes com scripts/converter_xlsb.py e envie o CSV gerado.' })
      return
    }
    setArquivo(f)
  }
  const soltar = (e: DragEvent) => { e.preventDefault(); setAlvo(false); if (!bloqueado && !ocupado) escolher(e.dataTransfer.files?.[0]) }

  const enviar = async () => {
    if (!arquivo || sintetica === null) return
    setEnviado(0); setRecusa(null)
    try {
      const t = await api.carregar(a.tipo, arquivo, sintetica, setEnviado)
      setArquivo(null); setSintetica(null)
      if (entrada.current) entrada.current.value = ''
      aoIniciar(t)
    } catch (e) {
      const c = e instanceof ApiErro ? e.corpo : undefined
      setRecusa({ mensagem: msg(e), faltando: c?.faltando as string[] | undefined, sobrando: c?.sobrando as string[] | undefined })
    } finally {
      setEnviado(null)
    }
  }

  const situacao = a.carga
    ? <>Carregado em <b>{fmtData(a.carga.concluidaEm)}</b>, {fmtInt(a.carga.linhasLidas)} linhas.</>
    : bloqueado ? <>Carregue a base por ordem antes.</> : <>Ainda não carregado.</>

  return (
    <div className={`envio${bloqueado ? ' bloqueado' : ''}`}>
      <div className="envio-n"><span>{n}</span>{a.carga && <span className="etiqueta etiqueta-g">Carregado</span>}</div>
      <h3>{a.rotulo}</h3>
      <p className="envio-sit">{situacao}<br />{DESCRICAO[a.tipo]}</p>

      <label className={`soltar${alvo ? ' sobre-alvo' : ''}`}
             onDragOver={e => { e.preventDefault(); if (!bloqueado) setAlvo(true) }} onDragLeave={() => setAlvo(false)} onDrop={soltar}>
        <input ref={entrada} type="file" accept=".csv,.txt,.xlsx" disabled={bloqueado || ocupado || enviado !== null}
               onChange={e => escolher(e.target.files?.[0])} aria-label={`Arquivo: ${a.rotulo}`} />
        {arquivo
          ? <><span className="arquivo">{arquivo.name}</span><span>{fmtBytes(arquivo.size)} · trocar</span></>
          : <><b>Escolher arquivo</b><span>ou arraste para cá</span></>}
      </label>

      <fieldset className="escolha" disabled={bloqueado || ocupado || enviado !== null}>
        <legend>Esta base é fictícia?</legend>
        <div className="escolha-ops">
          <label><input type="radio" name={`ficticia-${a.tipo}`} checked={sintetica === true} onChange={() => setSintetica(true)} /><span>Sim, fictícia</span></label>
          <label><input type="radio" name={`ficticia-${a.tipo}`} checked={sintetica === false} onChange={() => setSintetica(false)} /><span>Não, da Vivo</span></label>
        </div>
        {baseTipo && sintetica !== null && (sintetica ? 'FICTICIA' : 'REAL') !== baseTipo && (
          <span className="sub" style={{ marginTop: 4, color: 'var(--pink)' }}>A base atual é de outro tipo. Apague a base antes.</span>
        )}
      </fieldset>

      {enviado !== null && <div className="progresso" aria-label={`Enviando ${enviado}%`}><i style={{ width: `${enviado}%` }} /></div>}
      <button className="btn" onClick={enviar} disabled={!arquivo || sintetica === null || ocupado || enviado !== null || bloqueado}>
        {enviado !== null ? `Enviando ${enviado}%` : 'Carregar'}
      </button>

      {recusa && (
        <div className="recusa" role="alert">
          <b>Carga recusada</b>
          {recusa.mensagem}
          {!!recusa.faltando?.length && <><span className="rot">Faltando no arquivo</span><ul>{recusa.faltando.map(c => <li key={c}><code>{c}</code></li>)}</ul></>}
          {!!recusa.sobrando?.length && <><span className="rot">Sobrando no arquivo</span><ul>{recusa.sobrando.map(c => <li key={c}><code>{c}</code></li>)}</ul></>}
        </div>
      )}
    </div>
  )
}

function Relatorio({ carga, aoFechar }: { carga: Carga; aoFechar: () => void }) {
  const r = carga.relatorio ?? {}
  const motivos = Object.entries(r.rejeitadasPorMotivo ?? {}).sort((a, b) => b[1] - a[1])
  const fora = Object.entries(r.foraDeCatalogo ?? {})
  const ignoradas = r.colunasIgnoradas ?? []
  const limpo = !motivos.length && !fora.length && !ignoradas.length
  const resumo: [string, number][] = [
    ['Linhas lidas', carga.linhasLidas], ['Rejeitadas', carga.linhasRejeitadas], ['Duplicadas', carga.duplicados],
    ['Datas corrigidas', carga.datasCorrigidas], ['Sem ordem correspondente', carga.linhasSemOrdem], ['Textos fora de catálogo', carga.foraCatalogo],
  ]
  return (
    <Janela titulo={`Relatório da carga: ${carga.rotulo}`} sub={<><span className="mono">{carga.arquivo}</span>, carregado em {fmtData(carga.concluidaEm)}{carga.usuario ? ` por ${carga.usuario}` : ''}.</>}
            aoFechar={aoFechar} larga pe={<button className="btn" onClick={aoFechar} data-foco>Fechar</button>}>
      <div className="contagens">
        {resumo.map(([k, v]) => <div key={k}><span>{k}</span><b>{fmtInt(v)}</b></div>)}
      </div>
      {limpo && <p className="nota">Nenhuma linha rejeitada, nenhum texto fora do catálogo e nenhuma coluna ignorada.</p>}
      {motivos.length > 0 && (
        <div className="secao" style={{ marginTop: 28 }}>
          <h3>Linhas rejeitadas, por motivo</h3>
          <table className="t" style={{ marginTop: 10 }}>
            <thead><tr><th>Motivo</th><th className="n">Linhas</th></tr></thead>
            <tbody>{motivos.map(([m, q]) => <tr key={m}><td>{m}</td><td className="n">{fmtInt(q)}</td></tr>)}</tbody>
          </table>
        </div>
      )}
      {fora.length > 0 && (
        <div className="secao" style={{ marginTop: 28 }}>
          <h3>Textos fora do catálogo</h3>
          <p className="sub">Valores que o de-para não reconhece. Entram nas contagens como "outro" até serem classificados.</p>
          {fora.map(([campo, textos]) => (
            <table key={campo} className="t" style={{ marginTop: 12 }}>
              <thead><tr><th><code>{campo}</code></th><th className="n">Linhas</th></tr></thead>
              <tbody>{Object.entries(textos).sort((a, b) => b[1] - a[1]).map(([t, q]) => <tr key={t}><td>{t}</td><td className="n">{fmtInt(q)}</td></tr>)}</tbody>
            </table>
          ))}
        </div>
      )}
      {ignoradas.length > 0 && (
        <div className="secao" style={{ marginTop: 28 }}>
          <h3>Colunas lidas e não gravadas</h3>
          <p className="sub">{ignoradas.map(c => <code key={c} className="campo-cod">{c}</code>)}</p>
        </div>
      )}
    </Janela>
  )
}

function ApagarBase({ aoFechar, aoApagar }: { aoFechar: () => void; aoApagar: (ordens: number) => void }) {
  const [previa, setPrevia] = useState<{ tipo: string; contagens: Record<string, number> } | null>(null)
  const [texto, setTexto] = useState('')
  const [erro, setErro] = useState<string | null>(null)
  const [indo, setIndo] = useState(false)

  useEffect(() => { api.previaApagar().then(setPrevia).catch(e => setErro(msg(e))) }, [])

  const confirmar = async () => {
    setIndo(true); setErro(null)
    try {
      const r = await api.apagar()
      aoApagar(r.apagado?.ordens ?? 0)
    } catch (e) {
      setErro(`${msg(e)} Nada foi apagado.`)
      setIndo(false)
    }
  }
  const lotes = previa?.contagens.lotes ?? 0

  return (
    <Janela titulo="Apagar toda a base" sub={previa ? `Base ${previa.tipo === 'FICTICIA' ? 'fictícia' : 'da Vivo'}. Isto não pode ser desfeito.` : 'Isto não pode ser desfeito.'}
            aoFechar={aoFechar}
            pe={<>
              <button className="btn btn-o" onClick={aoFechar}>Cancelar</button>
              <button className="btn btn-perigo" onClick={confirmar} disabled={texto !== 'APAGAR' || indo || !previa}>{indo ? 'Apagando' : 'Apagar toda a base'}</button>
            </>}>
      {!previa && !erro && <Carregando linhas={4} />}
      {previa && (
        <>
          <p className="sub" style={{ marginTop: 0, marginBottom: 12 }}>Será apagado:</p>
          <div className="contagens">
            {Object.entries(previa.contagens).map(([k, v]) => <div key={k}><span>{ROTULO_CONTAGEM[k] ?? k}</span><b>{fmtInt(v)}</b></div>)}
          </div>
          <div className="aviso aviso-g" style={{ marginTop: 18 }}>
            Os lotes registrados somem junto.{' '}
            {lotes > 0 ? <a className="lnk" href={api.lotesCsvUrl}>Exportar os {fmtInt(lotes)} lotes registrados (CSV)</a> : 'Não há lote registrado nesta base.'}
          </div>
          <div className="campo confirmar" style={{ marginTop: 20, marginBottom: 0 }}>
            <label htmlFor="confirmar-apagar">Para confirmar, digite APAGAR</label>
            <input id="confirmar-apagar" autoFocus value={texto} onChange={e => setTexto(e.target.value.toUpperCase())} autoComplete="off" spellCheck={false}
                   onKeyDown={e => { if (e.key === 'Enter' && texto === 'APAGAR' && !indo) confirmar() }} />
          </div>
        </>
      )}
      {erro && <div className="aviso" role="alert" style={{ marginTop: 16 }}>{erro}</div>}
    </Janela>
  )
}
