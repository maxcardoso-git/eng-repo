import { useEffect, useRef, useState, type DragEvent } from 'react'
import { Link } from 'react-router-dom'
import { api, ApiErro, type Carga, type CargaBase, type EstadoBase, type PosicoesFicticia, type Tarefa } from '../../api/client'
import { Cabecalho } from '../../components/Cabecalho'
import { Carregando, Erro } from '../../components/Estados'
import { useBase } from '../../contexto/Base'
import { fmtBytes, fmtData, fmtDia, fmtInt, juntar } from '../../util/formato'
import { msg, Num, PainelTarefa, Relatorio, TrilhaAdmin, useTarefa } from './comum'

const DESCRICAO: Record<string, string> = {
  ordem: 'Uma linha por ordem de desconexão. Abre uma carga nova, com a data de referência.',
  eventos: 'Log de eventos da jornada (RETORNOS_IOP). Uma linha por evento. Linhas idênticas são descartadas.',
  aura: 'Disparos e respostas da Aura, por ordem. Linhas idênticas são descartadas.',
  cerca: 'Ocorrências da cerca eletrônica da Toolbox, pedido reversa.',
}

/**
 * Carregar base (docs/15, secoes 3.3, 7 e 10): os quatro arquivos, com a data de referencia ("Dados ate") informada no
 * envio da base por ordem, e as datas da base ficticia em sequencia. Cada arquivo e conferido contra o layout antes de
 * gravar e deixa um relatorio de qualidade.
 */
export function Carregar() {
  const { estado, erro } = useBase()
  const [ficticia, setFicticia] = useState<PosicoesFicticia | null>(null)
  const [versao, setVersao] = useState(0)
  const [tarefa, setTarefa] = useTarefa(() => setVersao(v => v + 1))
  const [relatorio, setRelatorio] = useState<Carga | null>(null)
  const [falha, setFalha] = useState<string | null>(null)

  useEffect(() => { api.ficticia().then(setFicticia).catch(() => setFicticia(null)) }, [versao])

  if (erro) return <Erro mensagem={erro} />
  if (!estado) return <Carregando linhas={6} rotulo="Carregando o estado da base" />

  const ocupado = tarefa?.situacao === 'EM_ANDAMENTO'
  const carregadas = estado.arquivos.filter(a => a.carga)
  const ultima = estado.historico?.[0] ?? null

  const carregarFicticia = async (pedido: { data?: string; todas?: boolean }) => {
    setFalha(null)
    try { setTarefa(await api.carregarFicticia(pedido)) } catch (e) { setFalha(msg(e)) }
  }

  return (
    <>
      <Cabecalho trilha={<TrilhaAdmin tela="Carregar base" />} titulo="Carregar uma base"
                 texto="Cada arquivo é conferido contra o layout antes de gravar e deixa um relatório de qualidade. A base por ordem abre uma carga nova, guardada com a sua data; as anteriores ficam para a evolução e a medição das ações.">
        {ultima && <span>Carga em uso: <b className="mono">dados até {fmtDia(ultima.dadosAte)}</b>{!ultima.completa && <>, <b>incompleta</b></>}</span>}
      </Cabecalho>

      {ultima && !ultima.completa && (
        <div className="aviso" role="status" style={{ marginTop: 24 }}>
          A carga com dados até <b className="mono">{fmtDia(ultima.dadosAte)}</b> está <b>incompleta</b>: {ultima.faltam.length === 1 ? 'falta' : 'faltam'}{' '}
          {juntar(ultima.faltam)}. Até receber os quatro arquivos, ela fica fora da medição das ações e do resumo da carga.
        </div>
      )}
      {ultima?.avisoData && <div className="aviso" role="status" style={{ marginTop: 12 }}>{ultima.avisoData}</div>}

      {tarefa && <PainelTarefa tarefa={tarefa} aoFechar={tarefa.situacao !== 'EM_ANDAMENTO' ? () => setTarefa(null) : undefined} />}
      {falha && <div className="aviso" role="alert" style={{ marginTop: 24 }}>{falha}</div>}

      {ficticia?.disponivel && (
        <section className="secao" aria-labelledby="t-ficticia">
          <div className="secao-cab">
            <div>
              <h2 id="t-ficticia">Base fictícia em sequência</h2>
              <p className="sub">A mesma base fictícia como estaria em cada data. Carregue uma data de cada vez, da mais antiga para a mais
                recente, para mostrar a evolução e a medição das ações. Dados gerados, no layout das bases da Vivo.</p>
            </div>
            {!ficticia.bloqueada && ficticia.proxima && (
              <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
                <button className="btn" onClick={() => carregarFicticia({ data: ficticia.proxima! })} disabled={ocupado}>
                  Carregar dados até {fmtDia(ficticia.proxima)}
                </button>
                {ficticia.posicoes.filter(p => !p.carregada && p.pode).length > 1 && (
                  <button className="btn btn-o" onClick={() => carregarFicticia({ todas: true })} disabled={ocupado}>Carregar todas as que faltam</button>
                )}
              </div>
            )}
          </div>
          {ficticia.bloqueada
            ? <div className="aviso aviso-g">Há cargas da base real. Para carregar a fictícia, <Link className="lnk" to="/administracao/apagar">apague antes as cargas reais</Link>.</div>
            : (
              <ol className="posicoes">
                {ficticia.posicoes.map(p => (
                  <li key={p.data} className={p.carregada ? 'feita' : p.data === ficticia.proxima ? 'proxima' : !p.pode ? 'fora' : ''}>
                    <b className="mono">{fmtDia(p.data)}</b>
                    <span>{p.carregada ? 'carregada' : p.data === ficticia.proxima ? 'próxima' : !p.pode ? 'anterior à última carga' : 'a carregar'}</span>
                  </li>
                ))}
              </ol>
            )}
        </section>
      )}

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
            <Envio key={a.tipo} n={i + 1} arquivo={a} ocupado={ocupado} baseTipo={estado.tipo} ultima={ultima?.dadosAte ?? null}
                   incompleta={ultima && !ultima.completa ? ultima : null}
                   aoIniciar={t => { setFalha(null); setTarefa(t) }} />
          ))}
        </div>
      </section>

      {carregadas.length > 0 && (
        <section className="secao" aria-labelledby="t-atual">
          <div className="secao-cab">
            <div>
              <h2 id="t-atual">Arquivos da carga em uso</h2>
              <p className="sub">Dados até <b className="mono">{fmtDia(estado.dataCorte)}</b>. Idades e prazos contam até esta data.
                As cargas anteriores estão em <Link className="lnk" to="/administracao/cargas">Cargas da base</Link>.</p>
            </div>
          </div>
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
        </section>
      )}

      {relatorio && <Relatorio carga={relatorio} aoFechar={() => setRelatorio(null)} />}
    </>
  )
}

type Recusa = { mensagem: string; faltando?: string[]; sobrando?: string[] }

function Envio({ n, arquivo: a, ocupado, baseTipo, ultima, incompleta, aoIniciar }:
  { n: number; arquivo: EstadoBase['arquivos'][number]; ocupado: boolean; baseTipo: EstadoBase['tipo']; ultima: string | null
    incompleta: CargaBase | null; aoIniciar: (t: Tarefa) => void }) {
  const [arquivo, setArquivo] = useState<File | null>(null)
  const [sintetica, setSintetica] = useState<boolean | null>(null)
  const [dadosAte, setDadosAte] = useState('')
  const [enviado, setEnviado] = useState<number | null>(null)
  const [recusa, setRecusa] = useState<Recusa | null>(null)
  const [alvo, setAlvo] = useState(false)
  const entrada = useRef<HTMLInputElement>(null)
  const bloqueado = !a.habilitado
  const ordem = a.tipo === 'ordem'
  const anterior = ordem && dadosAte && ultima && dadosAte < ultima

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
    // docs/17, item 2.2: a proxima carga so abre com a anterior completa, ou com confirmacao
    const confirmada = ordem && incompleta != null && window.confirm(`A carga com dados até ${fmtDia(incompleta.dadosAte)} está incompleta `
      + `(${incompleta.faltam.length === 1 ? 'falta' : 'faltam'} ${juntar(incompleta.faltam)}). Abrir a próxima carga mesmo assim? `
      + 'A carga incompleta fica fora da medição das ações e do resumo da carga.')
    if (ordem && incompleta != null && !confirmada) return
    setEnviado(0); setRecusa(null)
    try {
      const t = await api.carregar(a.tipo, arquivo, sintetica, setEnviado, ordem && dadosAte ? dadosAte : undefined, confirmada)
      setArquivo(null); setSintetica(null); setDadosAte('')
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
    ? <>Na carga em uso desde <b>{fmtData(a.carga.concluidaEm)}</b>, {fmtInt(a.carga.linhasLidas)} linhas.</>
    : bloqueado ? <>Carregue a base por ordem antes.</> : <>Ainda não carregado nesta carga.</>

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

      {ordem && (
        <div className="campo" style={{ marginBottom: 0 }}>
          <label htmlFor="dados-ate">Dados até (data de referência)</label>
          <input id="dados-ate" type="date" value={dadosAte} onChange={e => setDadosAte(e.target.value)} disabled={ocupado || enviado !== null} />
          <span className="sub" style={{ fontSize: 12 }}>
            {anterior ? <span style={{ color: 'var(--pink)' }}>Anterior à última carga ({fmtDia(ultima)}). A carga será recusada.</span>
              : dadosAte && dadosAte === ultima ? 'Mesma data da última carga: a carga em uso será substituída.'
              : 'Em branco: a maior data encontrada no arquivo.'}
          </span>
        </div>
      )}

      <fieldset className="escolha" disabled={bloqueado || ocupado || enviado !== null}>
        <legend>Esta base é fictícia?</legend>
        <div className="escolha-ops">
          <label><input type="radio" name={`ficticia-${a.tipo}`} checked={sintetica === true} onChange={() => setSintetica(true)} /><span>Sim, fictícia</span></label>
          <label><input type="radio" name={`ficticia-${a.tipo}`} checked={sintetica === false} onChange={() => setSintetica(false)} /><span>Não, da Vivo</span></label>
        </div>
        {baseTipo && sintetica !== null && (sintetica ? 'FICTICIA' : 'REAL') !== baseTipo && (
          <span className="sub" style={{ marginTop: 4, color: 'var(--pink)' }}>Fictícia e real não se misturam. Apague as cargas atuais antes.</span>
        )}
      </fieldset>

      {enviado !== null && <div className="progresso" aria-label={`Enviando ${enviado}%`}><i style={{ width: `${enviado}%` }} /></div>}
      <button className="btn" onClick={enviar} disabled={!arquivo || sintetica === null || ocupado || enviado !== null || bloqueado || !!anterior}>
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
