import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import type { IndicadorResposta, Quadro, QuadroLinha, Serie, TipoColuna } from '../../api/client'
import { BarraClicavel } from '../../components/BarraClicavel'
import { Carregando, Erro, Origem } from '../../components/Estados'
import { AvisoObservado, QuadroDePonto } from '../../components/Ponto'
import { CHAVES, useFiltros, type Chave } from '../../hooks/useFiltros'
import { useIndicador } from '../../hooks/useIndicador'
import { fmtDec, fmtInt, fmtPct } from '../../util/formato'

/**
 * Indicadores F1-02 a F1-07 (docs/04), abaixo do F1-01 no painel da Frente 1 (T3). Cada bloco: o numero que responde a
 * pergunta, a tabela do indicador e um corte que filtra a tela (clique vira chip). Campos, regra e fonte no rodape.
 */

/** Chave da serie na API para a chave de filtro da URL. Series sem filtro correspondente ficam fixas. */
const FILTRO_DA_SERIE: Record<string, Chave> = {
  cluster: 'cluster', regional: 'regional', uf: 'uf', safra: 'safra', tipo_material: 'tipoMaterial', situacao_cliente: 'situacaoCliente',
  parceiro: 'parceiro',
}

const fmtPp = (v: number | null | undefined) => (v == null ? 'sem dado' : `${v > 0 ? '+' : ''}${fmtDec(v, 1)} p.p.`)

type Col = { chave: string; rotulo: string; tipo: TipoColuna }

/** Monta um quadro (o mesmo componente da analise dos pontos) a partir das linhas do indicador. */
function quadro<L>(id: string, titulo: string, nota: string | null, linhas: L[], chave: (l: L) => string, rotulo: (l: L) => string,
                   colunas: Col[], barra: string, destaque: (l: L) => boolean = () => false): Quadro {
  return {
    id, titulo, nota, colunas, barra, barraRotulo: colunas.find(c => c.chave === barra)?.rotulo ?? null,
    linhas: linhas.map((l): QuadroLinha => ({
      chave: chave(l), rotulo: rotulo(l), filtroChave: null, filtroValor: null, destaque: destaque(l), amostraPequena: false,
      valores: Object.fromEntries(colunas.map(c => [c.chave, (l as Record<string, number | string | null>)[c.chave] ?? null])),
    })),
  }
}

/** Barras de uma serie sem filtro correspondente (empresa agendadora, origem da desconexao): so leitura. */
function SerieFixa({ serie, limite = 8 }: { serie: Serie[]; limite?: number }) {
  const itens = serie.slice(0, limite)
  const max = Math.max(1, ...itens.map(s => s.percentual))
  return (
    <div className="barras">
      {itens.map(s => (
        <div key={s.rotulo} className="barra barra-fixa">
          <span className="barra-t">{s.rotulo}</span>
          <span className="barra-trilho" aria-hidden="true"><i style={{ width: `${(s.percentual / max) * 100}%` }} /></span>
          <span className="barra-v">{fmtPct(s.percentual)}</span>
          <span className="barra-m">{fmtInt(s.valor)} de {fmtInt(s.ordens)}</span>
        </div>
      ))}
    </div>
  )
}

/** Um corte do indicador: clicavel quando a serie e uma chave de filtro. */
function Corte({ d, serie, titulo, texto }: { d: IndicadorResposta<unknown, unknown>; serie: string; titulo: string; texto: string }) {
  const s = d.series[serie] ?? []
  const chave = FILTRO_DA_SERIE[serie]
  return (
    <div className="ind-corte">
      <h4>{titulo}</h4>
      <p className="sub">{texto}{chave ? ' Clique para filtrar a tela.' : ''}</p>
      {chave && (CHAVES as readonly string[]).includes(chave) ? <BarraClicavel chave={chave} serie={s} limite={8} /> : <SerieFixa serie={s} />}
    </div>
  )
}

function Bloco({ id, d, carregando, erro, numero, legenda, children, lado }:
  { id: string; d: IndicadorResposta<unknown, unknown> | null; carregando: boolean; erro: string | null; numero?: ReactNode
    legenda?: ReactNode; children?: ReactNode; lado?: ReactNode }) {
  return (
    <section className="secao ind" id={id} aria-labelledby={`${id}-t`}>
      <div className="ind-cab">
        <div>
          <div className="ind-cod">
            <span className="mono">{d?.codigo ?? id.toUpperCase()}</span>
            {d?.estado === 'preliminar' && <span className="etiqueta etiqueta-prel">preliminar</span>}
          </div>
          <h2 id={`${id}-t`}>{d?.nome ?? 'Carregando'}</h2>
        </div>
        {d && numero != null && <div className="ind-numero"><b>{numero}</b>{legenda && <span>{legenda}</span>}</div>}
      </div>
      {!d && carregando && <Carregando linhas={4} rotulo={`Carregando ${id}`} />}
      {erro && <Erro mensagem={erro} />}
      {d && (
        <>
          <div className="g-lado ind-corpo">
            <div>{children}</div>
            <div>{lado}</div>
          </div>
          <Origem campos={d.campos} regra={d.regra ?? undefined} fonte={d.fonte} />
        </>
      )}
    </section>
  )
}

// ---------------------------------------------------------------- F1-02
type V02 = { visitadas: number; comContato: number; percentual: number; taxa1ComContato: number | null; taxa1SemContato: number | null }
type L02 = { contatos: number; rotulo: string; ordens: number; parte: number | null; coletadas: number; taxa: number | null; coletadasNa1: number
  taxa1: number | null }

function F1_02() {
  const { dados: d, carregando, erro } = useIndicador<V02, L02>(1, '02')
  const v = d?.valor
  const dif = v?.taxa1ComContato != null && v?.taxa1SemContato != null ? Math.round((v.taxa1ComContato - v.taxa1SemContato) * 10) / 10 : null
  return (
    <Bloco id="f1-02" d={d} carregando={carregando} erro={erro} numero={v && fmtPct(v.percentual)}
           legenda={v && <>das {fmtInt(v.visitadas)} ordens visitadas tiveram contato antes da 1ª visita</>}
           lado={d && <>
             <div className="ind-destaque">
               <b>{fmtPp(dif)}</b>
               <span>de coleta na 1ª visita com contato antes ({fmtPct(v?.taxa1ComContato)}) contra sem contato ({fmtPct(v?.taxa1SemContato)})</span>
             </div>
             <Corte d={d} serie="empresa_agendadora" titulo="Por empresa agendadora" texto="Parte das visitadas com contato antes." />
             <Corte d={d} serie="cluster" titulo="Por cluster" texto="Parte das visitadas com contato antes." />
           </>}>
      {d && <QuadroDePonto chavesValidas={CHAVES} q={quadro('f1-02-dist', 'Contatos antes da 1ª visita', 'Um contato por dia com jornada no log ou disparo da Aura. Contato no dia da visita não conta como antes.',
        d.linhas, l => String(l.contatos), l => l.rotulo,
        [{ chave: 'ordens', rotulo: 'Ordens', tipo: 'int' }, { chave: 'parte', rotulo: 'Das visitadas', tipo: 'pct' },
          { chave: 'taxa1', rotulo: 'Coleta na 1ª visita', tipo: 'pct' }, { chave: 'taxa', rotulo: 'Coleta', tipo: 'pct' }], 'taxa1')} />}
      {d && <AvisoObservado />}
    </Bloco>
  )
}

// ---------------------------------------------------------------- F1-03
type Etapa = { etapa: string; rotulo: string; jornadas: number; parte: number | null }
type V03 = { jornadas: number; ordens: number; comDesfecho: number; agendadas: number; conversao: number; conversaoComDesfecho: number | null
  etapas: Etapa[] }
type L03 = { jornada: string; jornadas: number; agendadas: number; naoResponsivo: number; naoAgendadas: number; semDesfecho: number; outros: number
  conversao: number | null }
const TOM_ETAPA: Record<string, string> = { AGENDADO: 'j-a', NAO_RESPONSIVO: 'j-d', NAO_AGENDADO: 'j-b', UPLOAD: 'j-e', OUTRO: 'j-c' }

function F1_03() {
  const { dados: d, carregando, erro } = useIndicador<V03, L03>(1, '03')
  const v = d?.valor
  const etapas = (v?.etapas ?? []).filter(e => e.jornadas > 0)
  return (
    <Bloco id="f1-03" d={d} carregando={carregando} erro={erro} numero={v && fmtPct(v.conversao)}
           legenda={v && <>das {fmtInt(v.jornadas)} jornadas viraram agendamento, em {fmtInt(v.ordens)} ordens</>}
           lado={d && <>
             <Corte d={d} serie="situacao_cliente" titulo="Por situação do cliente" texto="Conversão das jornadas em agendamento." />
             <Corte d={d} serie="cluster" titulo="Por cluster" texto="Conversão das jornadas em agendamento." />
           </>}>
      {d && <>
        <h3 className="ind-sub">Desfecho das jornadas</h3>
        <div className="jornada-faixa" role="img" aria-label={etapas.map(e => `${e.rotulo}: ${fmtInt(e.jornadas)}`).join('; ')}>
          {etapas.map(e => <i key={e.etapa} className={TOM_ETAPA[e.etapa]} style={{ flexGrow: e.jornadas }} title={`${e.rotulo}: ${fmtPct(e.parte)}`} />)}
        </div>
        <ul className="ind-legenda">
          {etapas.map(e => (
            <li key={e.etapa}><i className={TOM_ETAPA[e.etapa]} aria-hidden="true" /><span>{e.rotulo}</span><b>{fmtInt(e.jornadas)}</b><small>{fmtPct(e.parte)}</small></li>
          ))}
        </ul>
        <QuadroDePonto chavesValidas={CHAVES} q={quadro('f1-03-jornadas', 'Por jornada', 'Cada evento de jornada do log, pelo nome do evento.',
          d.linhas, l => l.jornada, l => l.jornada,
          [{ chave: 'jornadas', rotulo: 'Jornadas', tipo: 'int' }, { chave: 'agendadas', rotulo: 'Agendadas', tipo: 'int' },
            { chave: 'naoResponsivo', rotulo: 'Não responsivo', tipo: 'int' }, { chave: 'semDesfecho', rotulo: 'Sem desfecho', tipo: 'int' },
            { chave: 'conversao', rotulo: 'Conversão', tipo: 'pct' }], 'conversao')} />
        <p className="nota">O status de cada jornada é lido pelo texto; o catálogo completo de status segue pendente com a Vivo.</p>
      </>}
    </Bloco>
  )
}

// ---------------------------------------------------------------- F1-04
type V04 = { ordens: number; comContato: number; medianaDias: number | null; ate3Dias: number; percentualAte3: number | null }
type L04 = { faixa: string; rotulo: string; ordens: number; parte: number | null; coletadas: number; taxa: number | null }

function F1_04() {
  const { dados: d, carregando, erro } = useIndicador<V04, L04>(1, '04')
  const v = d?.valor
  return (
    <Bloco id="f1-04" d={d} carregando={carregando} erro={erro}
           numero={v && (v.medianaDias == null ? 'sem dado' : `${fmtInt(v.medianaDias)} ${v.medianaDias === 1 ? 'dia' : 'dias'}`)}
           legenda={v && <>mediana da desconexão ao primeiro contato; {fmtPct(v.percentualAte3)} em até 3 dias</>}
           lado={d && <>
             <Corte d={d} serie="cluster" titulo="Por cluster" texto="Parte das ordens com contato em que ele veio em até 3 dias." />
             <Corte d={d} serie="origem_desconexao" titulo="Por origem da desconexão" texto="Parte com contato em até 3 dias." />
           </>}>
      {d && <QuadroDePonto chavesValidas={CHAVES} q={quadro('f1-04-faixas', 'Dias até o primeiro contato', 'Coleta de cada faixa. Sem contato registrado: nenhuma jornada no log nem disparo da Aura.',
        d.linhas, l => l.faixa, l => l.rotulo,
        [{ chave: 'ordens', rotulo: 'Ordens', tipo: 'int' }, { chave: 'parte', rotulo: 'Do recorte', tipo: 'pct' },
          { chave: 'taxa', rotulo: 'Coleta', tipo: 'pct' }], 'taxa', l => l.faixa === 'antes')} />}
      {d && <AvisoObservado />}
    </Bloco>
  )
}

// ---------------------------------------------------------------- F1-05
type Parc05 = { parceiro: string; agendadas: number; taxa1Agendada: number | null; surpresa: number; taxa1Surpresa: number | null; diferenca: number | null }
type V05 = { visitadas: number; agendadas: number; surpresa: number; taxa1Agendada: number | null; taxa1Surpresa: number | null
  diferenca: number | null; porParceiro: Parc05[] }
type L05 = { modalidade: string; rotulo: string; ordens: number; parte: number | null; taxa1: number | null; taxa: number | null
  visitasPorColeta: number | null }

function F1_05() {
  const { dados: d, carregando, erro } = useIndicador<V05, L05>(1, '05')
  const v = d?.valor
  return (
    <Bloco id="f1-05" d={d} carregando={carregando} erro={erro} numero={v && fmtPp(v.diferenca)}
           legenda={v && <>de coleta na 1ª visita: agendada ({fmtPct(v.taxa1Agendada)}) contra sem agendamento ({fmtPct(v.taxa1Surpresa)})</>}
           lado={d && v && <>
             <div className="ind-corte">
               <h4>Por parceiro da 1ª visita</h4>
               <p className="sub">Coleta na 1ª visita de cada modalidade.</p>
               <div className="tabela-rolo">
                 <table className="t">
                   <thead><tr><th>Parceiro</th><th className="n">Agendada</th><th className="n">Sem agendamento</th><th className="n">Diferença</th></tr></thead>
                   <tbody>
                     {v.porParceiro.map(p => (
                       <tr key={p.parceiro}><td>{p.parceiro}</td><td className="n">{fmtPct(p.taxa1Agendada)}</td>
                         <td className="n">{fmtPct(p.taxa1Surpresa)}</td><td className="n">{fmtPp(p.diferenca)}</td></tr>
                     ))}
                   </tbody>
                 </table>
               </div>
             </div>
             <Corte d={d} serie="cluster" titulo="Por cluster" texto="Coleta na 1ª visita, todas as modalidades." />
           </>}>
      {d && <QuadroDePonto chavesValidas={CHAVES} q={quadro('f1-05-modalidade', 'Por modalidade da visita', 'Visita sem agendamento é modalidade prevista, não erro.',
        d.linhas, l => l.modalidade, l => l.rotulo,
        [{ chave: 'ordens', rotulo: 'Ordens', tipo: 'int' }, { chave: 'taxa1', rotulo: 'Coleta na 1ª visita', tipo: 'pct' },
          { chave: 'taxa', rotulo: 'Coleta', tipo: 'pct' }, { chave: 'visitasPorColeta', rotulo: 'Visitas por coleta', tipo: 'dec' }], 'taxa1')} />}
      {d && <AvisoObservado />}
    </Bloco>
  )
}

// ---------------------------------------------------------------- F1-06
type V06 = { ordens: number; agendaveis: number; semAgendamento: number; percentual: number; abertas: number; idadeMedianaMeses: number | null }
type L06 = { faixa: string; rotulo: string; ordens: number; parte: number | null }

function F1_06() {
  const { dados: d, carregando, erro } = useIndicador<V06, L06>(1, '06')
  const { query } = useFiltros()
  const v = d?.valor
  return (
    <Bloco id="f1-06" d={d} carregando={carregando} erro={erro} numero={v && fmtInt(v.abertas)}
           legenda={v && <>sem coleta, entre {fmtInt(v.semAgendamento)} agendáveis sem agendamento ({fmtPct(v.percentual)} das {fmtInt(v.agendaveis)} agendáveis)</>}
           lado={d && <>
             <Corte d={d} serie="cluster" titulo="Por cluster" texto="Agendáveis sem agendamento e sem coleta, sobre as agendáveis." />
             <Corte d={d} serie="parceiro_ult_agendamento" titulo="Por parceiro do último agendamento" texto="A mesma conta, pelo parceiro do último agendamento." />
           </>}>
      {d && v && <>
        <QuadroDePonto chavesValidas={CHAVES} q={quadro('f1-06-idade', 'Idade das que seguem sem coleta',
          `Meses desde a desconexão até a data de corte. Mediana: ${v.idadeMedianaMeses == null ? 'sem dado' : `${fmtInt(v.idadeMedianaMeses)} meses`}.`,
          d.linhas, l => l.faixa, l => l.rotulo,
          [{ chave: 'ordens', rotulo: 'Ordens', tipo: 'int' }, { chave: 'parte', rotulo: 'Das sem coleta', tipo: 'pct' }], 'ordens')} />
        <div className="acoes-linha">
          <Link className="btn" to={`/f1/lista/agendaveis-sem-agendamento${query ? `?${query}` : ''}`}>Ver lista ({fmtInt(v.abertas)})</Link>
          <span className="sub">A lista leva os filtros atuais.</span>
        </div>
      </>}
    </Bloco>
  )
}

// ---------------------------------------------------------------- F1-07
type V07 = { ordens: number; devolucoes: number; devolucoesAlternativas: number; participacaoAlternativa: number; escolheramAlternativo: number
  conversaoAlternativa: number | null }
type L07 = { canal: string; rotulo: string; escolheram: number; devolveram: number; conversao: number | null; participacao: number | null }
const TOM_CANAL: Record<string, string> = { PAP: 'j-a', LOJA: 'j-d', CORREIOS: 'j-b' }

function F1_07() {
  const { dados: d, carregando, erro } = useIndicador<V07, L07>(1, '07')
  const v = d?.valor
  return (
    <Bloco id="f1-07" d={d} carregando={carregando} erro={erro} numero={v && fmtPct(v.participacaoAlternativa)}
           legenda={v && <>das {fmtInt(v.devolucoes)} devoluções vieram por loja ou Correios</>}
           lado={d && <>
             <Corte d={d} serie="situacao_cliente" titulo="Por situação do cliente" texto="Parte das devoluções por loja ou Correios." />
             <Corte d={d} serie="cluster" titulo="Por cluster" texto="Parte das devoluções por loja ou Correios." />
           </>}>
      {d && <>
        <h3 className="ind-sub">Participação na devolução</h3>
        <div className="jornada-faixa" role="img" aria-label={d.linhas.map(l => `${l.rotulo}: ${fmtPct(l.participacao)}`).join('; ')}>
          {d.linhas.filter(l => l.devolveram > 0).map(l => <i key={l.canal} className={TOM_CANAL[l.canal]} style={{ flexGrow: l.devolveram }} />)}
        </div>
        <ul className="ind-legenda">
          {d.linhas.map(l => (
            <li key={l.canal}><i className={TOM_CANAL[l.canal]} aria-hidden="true" /><span>{l.rotulo}</span><b>{fmtInt(l.devolveram)}</b><small>{fmtPct(l.participacao)}</small></li>
          ))}
        </ul>
        <QuadroDePonto chavesValidas={CHAVES} q={quadro('f1-07-canal', 'Conversão de cada canal', 'Das ordens que ficaram em cada canal, quantas devolveram.',
          d.linhas, l => l.canal, l => l.rotulo,
          [{ chave: 'escolheram', rotulo: 'Ordens no canal', tipo: 'int' }, { chave: 'devolveram', rotulo: 'Devolveram', tipo: 'int' },
            { chave: 'conversao', rotulo: 'Conversão', tipo: 'pct' }], 'conversao')} />
      </>}
    </Bloco>
  )
}

export const SUMARIO = [
  { id: 'f1-01', rotulo: 'F1-01 Sem contato' }, { id: 'f1-02', rotulo: 'F1-02 Contatos antes da visita' },
  { id: 'f1-03', rotulo: 'F1-03 Agendamento por jornada' }, { id: 'f1-04', rotulo: 'F1-04 Tempo até o contato' },
  { id: 'f1-05', rotulo: 'F1-05 Agendada e surpresa' }, { id: 'f1-06', rotulo: 'F1-06 Agendáveis sem agendamento' },
  { id: 'f1-07', rotulo: 'F1-07 Canal alternativo' },
]

export function IndicadoresF1() {
  return <><F1_02 /><F1_03 /><F1_04 /><F1_05 /><F1_06 /><F1_07 /></>
}
