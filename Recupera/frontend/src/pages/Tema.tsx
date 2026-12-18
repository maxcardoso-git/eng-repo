import { useState } from 'react'
import { slugDe } from '../util/situacao'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { api, type Sugestoes, type ComportamentoDetalhe, type MetaPonto, type Situacao, type Tema as Dados } from '../api/client'
import { BarraFiltros } from '../components/BarraFiltros'
import { ConfirmarEnvio } from '../components/ConfirmarEnvio'
import { Carregando, DeOndeVem, Erro, SemBase } from '../components/Estados'
import { useBase } from '../contexto/Base'
import { useDados } from '../hooks/useDados'
import { useFiltros } from '../hooks/useFiltros'
import { fmtInt } from '../util/formato'

/** "Enviar à Torre", "Enviar ao SAP", "Enviar ao Motor de alocação". */
export const enviarA = (d: string | null | undefined) => !d ? 'Enviar' : /^(SAP|Motor)/.test(d) ? `Enviar ao ${d}` : `Enviar à ${d}`
import { comRecorte } from './VisaoGeral'
import { PainelF1 } from './f1/Painel'
import { PainelF2 } from './f2/Painel'
import { PainelF3 } from './f3/Painel'
import { ParceirosF2 } from './f2/Parceiros'

const pct = (v: number | null | undefined) => (v == null ? '' : `${v.toLocaleString('pt-BR', { minimumFractionDigits: 1, maximumFractionDigits: 1 })}%`)
const dec = (v: number | null | undefined) => (v == null ? '' : v.toLocaleString('pt-BR', { minimumFractionDigits: 1, maximumFractionDigits: 1 }))
const PERGUNTA = { 1: 'A comunicação aconteceu como previsto?', 2: 'Como o cliente se comportou e o que funcionou depois?', 3: 'A ordem passou por tudo antes da baixa?' }
const TITULO = { 1: 'Auditoria das comunicações', 2: 'Como o cliente se comportou na primeira tentativa', 3: 'Funeral das ordens' }

/**
 * Tela do tema (docs/15, secoes 5.2 a 5.4): a aba principal com os blocos do tema e os gatilhos; a aba Indicadores com os
 * da frente, como estavam; em Clusterizacao, a aba Parceiros. Todo numero clicavel abre a Lista de ordens.
 */
export function Tema({ frente }: { frente: 1 | 2 | 3 }) {
  const [sp, setSp] = useSearchParams()
  const aba = sp.get('aba') ?? 'principal'
  const irAba = (a: string) => { const p = new URLSearchParams(sp); if (a === 'principal') p.delete('aba'); else p.set('aba', a); setSp(p) }
  const abas: [string, string][] = [['principal', frente === 2 ? 'Comportamento' : 'Tema'], ...(frente === 2 ? [['parceiros', 'Parceiros'] as [string, string]] : []), ['indicadores', 'Indicadores']]
  return (
    <>
      <nav className="ds-abas tema-abas" aria-label="Abas do tema">
        {abas.map(([k, r]) => <button key={k} className={aba === k ? 'ativa' : ''} onClick={() => irAba(k)}>{r}</button>)}
      </nav>
      {aba === 'indicadores' ? (frente === 1 ? <PainelF1 /> : frente === 2 ? <PainelF2 /> : <PainelF3 />)
        : aba === 'parceiros' && frente === 2 ? <ParceirosF2 />
          : <Principal frente={frente} />}
    </>
  )
}

function Principal({ frente }: { frente: 1 | 2 | 3 }) {
  const { estado } = useBase()
  const { query } = useFiltros()
  const nav = useNavigate()
  const { dados: d, erro } = useDados<Dados>(() => api.tema(frente, query), `${frente}|${query}|${estado?.ultimaCargaEm ?? ''}`)
  if (estado?.vazia) return <SemBase />
  const lista = (r: Record<string, string>) => nav(`/ordens?${comRecorte(query, r)}`)

  return (
    <>
      <BarraFiltros chaves={[]} opcoes={{}} />
      <header className="tema-cab">
        <p className="ar-sobre">{PERGUNTA[frente]}</p>
        <h1>{TITULO[frente]}</h1>
      </header>
      {erro && <Erro mensagem={erro} />}
      {!d && !erro && <Carregando linhas={6} rotulo="Lendo o tema" />}
      {d && <>
        {frente === 1 && <Auditoria d={d} lista={lista} />}
        {frente === 2 && <Clusterizacao d={d} lista={lista} />}
        {frente === 3 && <Funeral d={d} lista={lista} query={query} />}
        <Gatilhos gatilhos={d.gatilhos} aprovadas={d.aprovadas ?? []} query={query} />
        <SugestoesIa frente={frente} query={query} />
        {d.enriquecimento && <section className="secao"><h2>Sugestão de enriquecimento</h2>
          <ul className="tema-enriq">{d.enriquecimento.map(e => <li key={e}>{e}</li>)}</ul></section>}
      </>}
    </>
  )
}

function Num({ v, onClick, destaque }: { v: number | null | undefined; onClick?: () => void; destaque?: boolean }) {
  if (v == null) return null
  return onClick && v > 0 ? <button className={`tema-num${destaque ? ' rosa' : ''}`} onClick={onClick}>{fmtInt(v)}</button> : <span>{fmtInt(v)}</span>
}

function Auditoria({ d, lista }: { d: Dados; lista: (r: Record<string, string>) => void }) {
  const casa = (ag: string, ct: string) => d.contatoAntes!.find(c => c.agendamento === ag && c.contato === ct)!
  const celula = (ag: string, ct: string) => {
    const c = casa(ag, ct)
    return (
      <td className={c.abertas != null ? 'tema-casa destaque' : 'tema-casa'}>
        <button className="tema-num" onClick={() => lista({ quadro: 'contato', linha: c.linha })}>{fmtInt(c.ordens)}</button>
        <span> · {pct(c.primeiraVisita)} na 1ª visita · {pct(c.ateHoje)} até hoje</span>
        {c.abertas != null && <p><button className="tema-num rosa" onClick={() => lista({ quadro: 'contato', linha: c.linha, aberto: '1' })}>{fmtInt(c.abertas)}</button> em aberto. {d.contatoAntesTexto}</p>}
      </td>
    )
  }
  return (
    <>
      <section className="secao">
        <h2>Por onde as ordens passaram</h2>
        <p className="sub">Cinco etapas, com quantas ordens passaram e quantas ficaram para trás. Não é funil: uma ordem pode ter visita sem ter agendado.</p>
        <div className="tema-etapas">
          {d.etapas!.map(e => (
            <div key={e.chave}>
              <span className="ce-rot">{e.nome}</span>
              <b>{fmtInt(e.passaram)}</b>
              <p className="nota">{e.regra}</p>
              {e.linha && <p><Num v={e.ficaram} onClick={() => lista({ quadro: 'etapa', linha: e.linha! })} /> {e.ficaramTexto}</p>}
            </div>
          ))}
        </div>
        <DeOndeVem campos={['DATA_AGENDAMENTO', 'SITUACAO_AGENDAMENTO', 'QTDE_TOT_VISITA', 'COLETADO', 'Aura: data do disparo']} fonte="ordem, contato_aura"
                   regra="Cada etapa conta as ordens que têm o registro dela na base; as que ficaram são as que não têm a etapa seguinte." />
      </section>
      <section className="secao">
        <h2>O contato chegou antes da visita?</h2>
        <p className="sub">Só as ordens com visita. Com contato antes: o primeiro registro da Aura é de um dia anterior ao da primeira visita.
          Em cada casa: ordens, coletadas na primeira visita e coletadas até hoje.</p>
        <table className="t tema-2x2">
          <thead><tr><th /><th>Com contato antes</th><th>Sem contato antes</th></tr></thead>
          <tbody>
            {['Agendada', 'Surpresa'].map(ag => <tr key={ag}><th>{ag}</th>{celula(ag, 'Com contato antes')}{celula(ag, 'Sem contato antes')}</tr>)}
          </tbody>
        </table>
        <DeOndeVem campos={['SITUACAO_AGENDAMENTO', 'DATA_VIS1', 'STATUS_COLETA_VIS1', 'COLETADO', 'Aura: data do disparo']} fonte="ordem, contato_aura"
                   regra="Contato antes: primeiro registro da Aura em dia anterior ao da primeira visita. Comparação observada na base; não prova causa." />
      </section>
    </>
  )
}

function Clusterizacao({ d, lista }: { d: Dados; lista: (r: Record<string, string>) => void }) {
  const [aberto, setAberto] = useState<string | null>(null)
  return (
    <section className="secao">
      <h2>Comportamento</h2>
      <p className="sub">Cada ordem entra em um só, pela primeira resposta à Aura e pelo resultado da primeira visita. Clique num comportamento com
        insucesso na primeira visita para ver o que foi feito depois.</p>
      <table className="t ar-tab">
        <thead><tr><th>Comportamento</th><th>Regra</th><th className="n">Na base</th><th className="n">Coletadas</th><th className="n">Em aberto</th><th /></tr></thead>
        <tbody>
          {d.comportamentos!.map(c => [
            <tr key={c.codigo} className={`ar-linha${aberto === c.codigo ? ' aberta' : ''}`} onClick={() => c.comInsucesso && setAberto(aberto === c.codigo ? null : c.codigo)}>
              <td><b>{c.nome}</b></td><td className="nota-cel">{c.regra}</td>
              <td className="n"><Num v={c.ordens} onClick={() => lista({ quadro: 'comportamento', linha: c.codigo })} /></td>
              <td className="n">{pct(c.coletadas)}</td>
              <td className="n"><Num v={c.abertas} onClick={() => lista({ quadro: 'comportamento', linha: c.codigo, aberto: '1' })} /></td>
              <td className="ar-seta">{c.comInsucesso ? (aberto === c.codigo ? '↑' : '↓') : ''}</td>
            </tr>,
            aberto === c.codigo && <tr key={`${c.codigo}-d`} className="ar-det-linha"><td colSpan={6}><Depois codigo={c.codigo} lista={lista} /></td></tr>,
          ])}
        </tbody>
      </table>
      <p className="nota" style={{ marginTop: 10 }}>Os nomes e as regras ficam em Regras e parâmetros. Com base real, os grupos serão revistos.</p>
      <DeOndeVem campos={['STATUS_COLETA_VIS1', 'Aura: status da primeira resposta', 'COLETADO']} fonte="ordem, contato_aura, comportamento"
                 regra="Cada ordem entra em um comportamento só, pela primeira resposta à Aura e pelo resultado da primeira visita." />
    </section>
  )
}

function Depois({ codigo, lista }: { codigo: string; lista: (r: Record<string, string>) => void }) {
  const { query } = useFiltros()
  const nav = useNavigate()
  const { dados: c, erro } = useDados<ComportamentoDetalhe>(() => api.comportamento(codigo, query), `${codigo}|${query}`)
  const [piloto, setPiloto] = useState(false)
  if (erro) return <Erro mensagem={erro} />
  if (!c) return <Carregando linhas={3} rotulo="Lendo o comportamento" />
  return (
    <div className="ar-det">
      <div>
        <h3>O que foi feito depois</h3>
        <table className="t tema-escuro">
          <thead><tr><th>Passo seguinte</th><th className="n">Ordens</th><th className="n">Coletadas</th><th className="n">Visitas por coleta</th><th className="n">Contatos por coleta</th></tr></thead>
          <tbody>{c.passos.map(p => <tr key={p.passo}><td>{p.nome}</td><td className="n">{fmtInt(p.ordens)}</td><td className="n">{pct(p.coletadas)}</td>
            <td className="n">{dec(p.visitasPorColeta)}</td><td className="n">{dec(p.contatosPorColeta)}</td></tr>)}</tbody>
        </table>
        {c.conclusao && <p className="sub" style={{ marginTop: 12 }}>{c.conclusao}</p>}
        <p className="nota">{c.aviso}</p>
      </div>
      <div>
        <h3>Quem está neste comportamento</h3>
        <dl className="ar-dl">
          <div><dt>Involuntária</dt><dd>{pct(c.quem.involuntaria)}</dd></div>
          <div><dt>Visita surpresa</dt><dd>{pct(c.quem.surpresa)}</dd></div>
          <div><dt>Domicílio</dt><dd>{pct(c.quem.apartamento)} apartamento, {pct(c.quem.casa)} casa, {pct(c.quem.naoInformado)} não informado</dd></div>
          <div><dt>Região</dt><dd>{c.quem.regioes.map(r => `${r.regiao} ${pct(r.pct)}`).join(', ')}</dd></div>
          {c.potencial.map(p => <div key={p.tentativa}><dt>Potencial na {p.tentativa === 2 ? 'segunda visita' : p.tentativa === 3 ? 'terceira visita' : 'quarta visita em diante'}</dt>
            <dd>{pct(p.coletaram)}: {fmtInt(p.coletadas ?? 0)} coletadas de {fmtInt(p.chegaram)} que chegaram nela
              {p.tentativa >= 4 && <span className="nota-cel">Junta várias tentativas; não é comparável às outras duas.</span>}</dd></div>)}
        </dl>
        <div className="ar-botoes">
          {c.abertas > 0 && <button className="btn btn-claro-p" onClick={() => setPiloto(true)}>Enviar em piloto</button>}
          <button className="btn btn-o btn-claro" onClick={() => lista({ quadro: 'comportamento', linha: codigo, aberto: '1' })}>Abrir as {fmtInt(c.abertas)} ordens em aberto</button>
          <button className="btn btn-o btn-claro" onClick={() => nav('/f2/agente', { state: { pergunta: `O que funcionou depois para "${c.nome}"?` } })}>Perguntar ao agente</button>
        </div>
        {piloto && <ConfirmarEnvio situacao={{ numero: 10, nome: `Comportamento "${c.nome}", ordens em aberto`, destinoRotulo: null } as MetaPonto}
                                   query={query} grupo={{ comportamento: codigo }} aoFechar={() => setPiloto(false)} />}
      </div>
    </div>
  )
}

function Funeral({ d, lista, query }: { d: Dados; lista: (r: Record<string, string>) => void; query: string }) {
  const q = query ? `?${query}` : ''
  const sit = (grupo: string) => lista({ situacao: '15', grupo })
  const [envio, setEnvio] = useState<{ grupo: string; destino: string } | null>(null)
  return (
    <>
      <section className="secao">
        <h2>Fases</h2>
        <div className="tema-etapas">
          {d.fases!.map(f => (
            <div key={f.faixa}>
              <span className="ce-rot">{f.nome} · {f.faixa} meses</span>
              <b>{fmtInt(f.abertas)}</b>
              <p className="nota">em aberto</p>
              {f.mudam != null && <p><Num v={f.mudam} onClick={() => lista({ quadro: 'mudafase', linha: f.faixa === '0-6' ? '6' : f.faixa === '7-12' ? '12' : '24' })} /> mudam de fase nos próximos 30 dias</p>}
            </div>
          ))}
        </div>
        <DeOndeVem campos={['DATA_DESCONEXAO', 'COLETADO']} fonte="ordem" regra="Fase pela idade da ordem em meses desde a desconexão; mudam de fase as que completam o limite nos próximos 30 dias." />
      </section>
      <section className="secao">
        <h2>Baixa definitiva: <Num v={d.baixa} onClick={() => lista({ situacao: '15' })} /> ordens em aberto com 25 meses ou mais</h2>
        <div className="g2">
          <div>
            <h3>O que cada ordem comprova</h3>
            <table className="t"><tbody>
              {d.checklist!.map(i => <tr key={i.chave}><td>{i.rotulo}{i.extra && <span className="nota-cel">{i.extra}, preliminar</span>}</td><td className="n">{fmtInt(i.valor)}</td></tr>)}
            </tbody></table>
          </div>
          <div>
            <h3>Três grupos, cada ordem em um só</h3>
            {d.grupos!.map(g => (
              <div key={g.codigo} className="tema-grupo">
                <div><b>{g.nome}</b> <Num v={g.ordens} onClick={() => sit(g.codigo)} /></div>
                <p className="nota">{g.regra}</p>
                {g.faltas.length > 0 && <p className="sub">Falta: {g.faltas.map(f => `${fmtInt(f.ordens)} ${f.rotulo}`).join(', ')}.</p>}
                <div className="acoes-linha">
                  <button className="btn btn-o btn-p" onClick={() => sit(g.codigo)}>{g.codigo === 'INCOMPLETO' ? 'Ver o que falta, ordem a ordem' : 'Ver ordens'}</button>
                  {g.ordens > 0 && g.codigo === 'COMPLETO' && <button className="btn btn-o btn-p" onClick={() => setEnvio({ grupo: g.codigo, destino: 'SAP' })}>Registrar evidência no SAP (simulado)</button>}
                  {g.ordens > 0 && g.codigo === 'INCOMPLETO' && <button className="btn btn-o btn-p" onClick={() => setEnvio({ grupo: g.codigo, destino: 'TORRE' })}>Enviar à Torre (simulado)</button>}
                  <a className="btn btn-o btn-p" href={api.csvOrdens(comRecorte(query, { situacao: '15', grupo: g.codigo }))} download>Exportar lista</a>
                </div>
              </div>
            ))}
          </div>
        </div>
        {d.textos!.map(t => <p key={t} className="nota">{t}</p>)}
        <DeOndeVem campos={['QTDE_TOT_VISITA', 'PARCEIRO_INICIAL', 'PARCEIRO_FINAL', 'Aura: data do disparo', 'erro de despacho (log de eventos)']}
                   fonte="ordem, tentativa, contato_aura, evento" regra="Checklist da baixa definitiva: contato, visitas, parceiros, erro de despacho e divergências. Parâmetros REGUA_N_VISITAS e REGUA_N_PARCEIROS." />
        {envio && <ConfirmarEnvio situacao={{ numero: 15, nome: envio.grupo === 'COMPLETO' ? 'Baixa definitiva, histórico completo' : 'Baixa definitiva, histórico incompleto',
          destinoRotulo: envio.destino === 'SAP' ? 'SAP' : 'Torre' } as MetaPonto} query={comRecorte(query, { grupo: envio.grupo })}
          origem="GATILHO" destinoInicial={envio.destino} aoFechar={() => setEnvio(null)} />}
        <p className="nota"><Link className="lnk" to={`/administracao/regras${q}`}>Regras e parâmetros</Link></p>
      </section>
    </>
  )
}

type Aprovada = { id: number; nome: string; acao: string; destino: string | null; abertas: number }

function Gatilhos({ gatilhos, aprovadas, query }: { gatilhos: Situacao[]; aprovadas: Aprovada[]; query: string }) {
  const [enviar, setEnviar] = useState<Situacao | null>(null)
  const [enviarIa, setEnviarIa] = useState<Aprovada | null>(null)
  const q = query ? `?${query}` : ''
  return (
    <section className="secao">
      <h2>Gatilhos</h2>
      <table className="t sit-tab">
        <thead><tr><th>Situação encontrada</th><th className="n">Ordens</th><th>Ação sugerida</th><th>Destino</th><th /></tr></thead>
        <tbody>
          {gatilhos.map(s => (
            <tr key={s.numero}>
              <td><Link className="sit-nome" to={`/situacao/${slugDe(s.numero)}${q}`}>{s.nome}</Link></td>
              <td className="n">{s.aguarda ? <span className="apagado">aguarda a classificação dos parceiros</span>
                : s.ordens == null ? <span className="apagado">em construção</span>
                  : <Link className="lnk" to={`/ordens?${comRecorte(query, { situacao: s.slug })}`}>{fmtInt(s.contaOrdens ? s.ordens : s.valor ?? s.ordens)}{!s.contaOrdens && s.unidade ? ` ${s.unidade}` : ''}</Link>}</td>
              <td>{s.acao}</td>
              <td>{s.destino}</td>
              <td>{!s.aguarda && s.ordens != null && s.ordens > 0 &&
                <button className="btn btn-o btn-p" onClick={() => setEnviar(s)}>{enviarA(s.destino)}</button>}</td>
            </tr>
          ))}
          {aprovadas.map(a => (
            <tr key={`ia-${a.id}`}>
              <td>{a.nome} <span className="etiqueta">sugerido pela IA</span></td>
              <td className="n"><Link className="lnk" to={`/ordens?${comRecorte(query, { quadro: 'sugestao', linha: String(a.id), aberto: '1' })}`}>{fmtInt(a.abertas)}</Link></td>
              <td>{a.acao}</td>
              <td>{a.destino}</td>
              <td>{a.abertas > 0 && <button className="btn btn-o btn-p" onClick={() => setEnviarIa(a)}>{enviarA(a.destino)}</button>}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <DeOndeVem campos={['as regras de cada situação, em Regras e parâmetros']} fonte="ordem, tentativa, contato_aura, ocorrencia_toolbox"
                 regra="Cada gatilho é uma situação com regra fixa e parâmetros preliminares; o número é de ordens em aberto que atendem a regra hoje." />
      {enviar && <ConfirmarEnvio situacao={{ numero: enviar.numero, nome: enviar.nome, destinoRotulo: enviar.destino } as MetaPonto}
                                 query={query} origem="GATILHO" aoFechar={() => setEnviar(null)} />}
      {enviarIa && <ConfirmarEnvio situacao={{ numero: 10, nome: enviarIa.nome, destinoRotulo: enviarIa.destino } as MetaPonto}
                                   query={query} origem="GATILHO" grupo={{ sugestao: enviarIa.id }} aoFechar={() => setEnviarIa(null)} />}
    </section>
  )
}


/** Sugestoes da IA para avaliar (docs/15, secao 9.4): grupos calculados pela ferramenta; so vira gatilho com aprovacao. */
function SugestoesIa({ frente, query }: { frente: 1 | 2 | 3; query: string }) {
  const [versao, setVersao] = useState(0)
  const { dados: s, erro } = useDados<Sugestoes>(() => api.sugestoes(frente, query), `${frente}|${query}|${versao}`)
  const decidir = async (id: number, d: 'aprovar' | 'descartar') => { await api.decidirSugestao(id, d); setVersao(v => v + 1) }
  if (erro) return null
  return (
    <section className="secao">
      <h2>Sugestões da IA para avaliar</h2>
      <p className="nota">{s?.aviso ?? 'São diferenças observadas na base. Não provam causa.'}</p>
      {!s && <Carregando linhas={2} rotulo="Calculando os grupos" />}
      {s && s.sugestoes.length === 0 && <p className="nota">Nenhum grupo se afasta do conjunto com a amostra mínima.</p>}
      {s && s.sugestoes.length > 0 && (
        <table className="t sit-tab">
          <thead><tr><th>Grupo encontrado</th><th className="n">Em aberto</th><th>Ação possível</th><th>Destino</th><th /></tr></thead>
          <tbody>
            {s.sugestoes.map(g => (
              <tr key={g.id}>
                <td>{g.frase}{g.situacao === 'APROVADA' && <span className="etiqueta" style={{ marginLeft: 8 }}>gatilho, sugerido pela IA</span>}
                  {g.aviso && <span className="nota-cel">{g.aviso}</span>}</td>
                <td className="n"><Link className="lnk" to={`/ordens?${comRecorte(query, { quadro: 'sugestao', linha: String(g.id), aberto: '1' })}`}>{fmtInt(g.abertas)}</Link></td>
                <td>{g.acao}</td>
                <td>{g.destinoRotulo}</td>
                <td className="acoes-linha">
                  {g.situacao === 'PENDENTE' && <>
                    <button className="btn btn-o btn-p" onClick={() => decidir(g.id, 'aprovar')}>Aprovar como gatilho</button>
                    <button className="btn btn-o btn-p" onClick={() => decidir(g.id, 'descartar')}>Descartar</button>
                  </>}
                  <Link className="btn btn-o btn-p" to={`/ordens?${comRecorte(query, { quadro: 'sugestao', linha: String(g.id) })}`}>Ver ordens</Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <DeOndeVem campos={['comportamento', 'CLUSTER', 'PARCEIRO_FINAL', 'SITUACAO_CLIENTE', 'SITUACAO_AGENDAMENTO', 'COMPLEMENTO', 'DATA_DESCONEXAO', 'COLETADO']}
                 fonte="ordem, hipotese_gatilho" regra="Cruzamentos de dois campos, dentro dos filtros, com pelo menos AMOSTRA_MINIMA ordens e coleta 3 p.p. ou mais abaixo da referência. Com a fase, a referência é a própria fase." />
      {s && !s.comModelo && <p className="nota">{'Leitura automática indisponível agora: as frases saem por regra.'}</p>}
    </section>
  )
}
