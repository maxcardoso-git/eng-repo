import { useState } from 'react'
import { slugDe } from '../../util/situacao'
import { Link } from 'react-router-dom'
import { api, type PerfilRegua, type VisitaCurva } from '../../api/client'
import { BarraFiltros } from '../../components/BarraFiltros'
import { Cabecalho } from '../../components/Cabecalho'
import { Aguardando, Carregando, Erro, Origem, SemBase, Vazio } from '../../components/Estados'
import { AvisoObservado, Parametros } from '../../components/Ponto'
import { useBase } from '../../contexto/Base'
import { useDados } from '../../hooks/useDados'
import { semChaves, useFiltros } from '../../hooks/useFiltros'
import { CHAVES_F3, useOpcoes } from '../../hooks/useOpcoes'
import { fmtInt, fmtPct } from '../../util/formato'

const ESCALA = ['0', '1', '2', '3', '4 ou mais']
const PERFIS_VISIVEIS = 10

/** Link para a lista do ponto com os filtros da tela e, se houver, o grupo. */
function listaDe(consulta: string, n: number, grupo?: string) {
  const p = new URLSearchParams(consulta)
  if (grupo) p.set('grupo', grupo)
  const s = p.toString()
  return `/ponto/${n}/lista${s ? `?${s}` : ''}`
}

/**
 * A regua de um perfil: cinco casas (0 a 4 ou mais tentativas). O numero e quantas ordens abertas da regua tem aquelas
 * tentativas; a barra cinza e como as ordens de referencia do perfil se distribuem. O traco rosa e a referencia: as casas
 * antes dele estao na lista.
 */
function LinhaRegua({ p }: { p: PerfilRegua }) {
  const ref = p.referenciaUsada
  const maxRef = Math.max(1, ...p.distribuicao)
  const descricao = ESCALA.map((e, i) => `${e} tentativa${i === 1 ? '' : 's'}: ${fmtInt(p.abertas[i])} abertas`).join('; ')
  return (
    <li className="rg-l">
      <div className="rg-nome">
        <b>{p.nome}</b>
        <span>{p.codigo} · {fmtInt(p.referencia)} {p.referencia === 1 ? 'ordem' : 'ordens'} de referência</span>
        {!p.doPerfil && <span className="marca-pequena">amostra pequena, vale a mediana geral</span>}
      </div>
      <div className="rg-regua" role="img"
           aria-label={`${p.nome}. Referência: ${ref == null ? 'sem dado' : `${ref} tentativas`}. ${descricao}.`}>
        {ESCALA.map((e, i) => {
          const n = p.abertas[i]
          const abaixo = ref != null && i < ref && n > 0
          return (
            <span key={e} className={`rg-c${abaixo ? ' abaixo' : ''}${n === 0 ? ' vazio' : ''}`} data-k={i === 4 ? '4+' : e}
                  title={`${e} tentativa${i === 1 ? '' : 's'}: ${fmtInt(n)} abertas na régua; ${fmtInt(p.distribuicao[i])} ordens de referência`}>
              <i className="rg-ref" style={{ height: `${(p.distribuicao[i] / maxRef) * 24}px` }} aria-hidden="true" />
              <b>{n === 0 ? '·' : fmtInt(n)}</b>
            </span>
          )
        })}
        {ref != null && ref > 0 && ref <= 4 && <span className="rg-marca" style={{ left: `${(ref / 5) * 100}%` }} aria-hidden="true" />}
      </div>
      <div className="rg-fim">
        <b className={p.abaixo > 0 ? 'rosa' : undefined}>{fmtInt(p.abaixo)}</b>
        <span>referência {ref ?? 'sem dado'}{p.doPerfil ? '' : ' (geral)'}</span>
      </div>
    </li>
  )
}

/** Coleta por numero da tentativa em colunas, todas na mesma escala; o valor fica escrito em cada coluna. */
export function Colunas({ itens, max, tom }: { itens: { chave: string; rotulo: string; taxa: number | null; base: string; rosa?: boolean; pequena?: boolean }[]
  max: number; tom?: string }) {
  return (
    <div className={`cv-grafico${tom ? ` ${tom}` : ''}`}>
      <div className="cv-plot" role="img" aria-label={itens.map(i => `${i.rotulo}: ${i.taxa == null ? 'sem dado' : fmtPct(i.taxa)}, ${i.base}`).join('; ')}>
        {itens.map(i => (
          <div key={i.chave} className={`cv-col${i.rosa ? ' rosa' : ''}${i.pequena ? ' pequena' : ''}`} title={`${i.rotulo}: ${i.taxa == null ? 'sem dado' : fmtPct(i.taxa)} (${i.base})`}>
            <b>{i.taxa == null ? '' : fmtPct(i.taxa)}</b>
            <i style={{ height: `${i.taxa == null ? 0 : Math.max(2, (i.taxa / max) * 100)}%` }} />
          </div>
        ))}
      </div>
      <div className="cv-eixo" aria-hidden="true">
        {itens.map(i => <span key={i.chave}>{i.rotulo}<small>{i.base}</small></span>)}
      </div>
    </div>
  )
}

function CurvaTentativas({ curva, minimo }: { curva: VisitaCurva[]; minimo: number }) {
  const max = Math.max(1, ...curva.map(c => c.taxa ?? 0))
  return (
    <>
      <Colunas max={max} itens={curva.map(c => ({ chave: String(c.k), rotulo: c.rotulo, taxa: c.taxa, pequena: c.amostraPequena,
        base: `${fmtInt(c.visitas)} visitas` }))} />
      {curva.some(c => c.amostraPequena) && <p className="nota">Coluna em cinza claro: menos de {fmtInt(minimo)} visitas, amostra pequena.</p>}
    </>
  )
}

/**
 * T11 | Frente 3, Regua reversa (ponto 12, docs/12). Cada ordem aberta da regua contra o que ordens parecidas receberam
 * na janela regular, perfil por perfil, e a coleta por numero da tentativa. A lista abre pelos numeros do topo.
 */
export function ReguaF3() {
  const { query, limpar } = useFiltros()
  const { estado } = useBase()
  const opcoes = useOpcoes()
  const consulta = semChaves(query)
  const { dados: d, erro, carregando } = useDados(() => api.regua(consulta), consulta)
  const [todos, setTodos] = useState(false)

  if (estado?.vazia) return <SemBase />
  if (erro && !d) return <Erro mensagem={erro} />

  const q = consulta ? `?${consulta}` : ''
  const perfis = d?.perfis ?? []
  const visiveis = todos ? perfis : perfis.slice(0, PERFIS_VISIVEIS)

  return (
    <>
      <BarraFiltros chaves={CHAVES_F3} opcoes={opcoes}
                    dica="Os filtros valem para as ordens abertas. A referência de cada comportamento vem da base inteira, para a mesma ordem ter a mesma referência com qualquer filtro." />
      <Cabecalho sobre="Frente 3 · Régua reversa · Ponto 12" titulo="Quem parou de ser tentado cedo"
                 texto={d ? `Ordens abertas com ${d.x} a ${d.janela} meses, ainda na janela regular, contra o que ordens parecidas receberam nela. Não existe regra única de três tentativas: a referência é a mediana do comportamento.`
                   : 'Ordens abertas ainda na janela regular, contra o que ordens parecidas receberam nela.'}>
        {d?.lista != null && <div className="cab-numero"><b>{fmtInt(d.lista)}</b><span>{d.lista === 1 ? 'ordem' : 'ordens'} com menos tentativas que a referência</span></div>}
        <Link className="btn" to={`/ponto/12/lista${q}`}>Ver lista{d?.lista != null ? ` (${fmtInt(d.lista)})` : ''}</Link>
      </Cabecalho>

      {!d && <Carregando linhas={8} rotulo="Carregando a régua" />}
      {d && carregando && <div className="recarregando" aria-live="polite">Atualizando com os filtros</div>}
      {d && d.abertasRegua === 0 && (
        <Vazio titulo="Nenhuma ordem aberta na régua neste recorte"
               texto={`A régua olha as ordens em visita com ${d.x} a ${d.janela} meses. Tire um filtro (a faixa de idade, por exemplo) ou mude REGUA_X_MESES em Parâmetros.`}
               acao={<button className="btn btn-o" onClick={() => limpar()}>Limpar os filtros</button>} />
      )}
      {d && d.perfis && (d.abertasRegua ?? 0) > 0 && (
        <>
          <section className="secao">
            <div className="kpis">
              <Link className="kpi kpi-link kpi-alerta" to={listaDe(consulta, 12)}>
                <span className="kpi-l">Na lista</span>
                <span className="kpi-v">{fmtInt(d.lista)}</span>
                <span className="kpi-s">abaixo da referência do comportamento. Ver lista</span>
              </Link>
              <Link className="kpi kpi-link" to={listaDe(consulta, 12, 'ULTIMO_MES')}>
                <span className="kpi-l">No último mês da janela</span>
                <span className="kpi-v">{fmtInt(d.ultimoMes)}</span>
                <span className="kpi-s">da lista, com {d.janela} meses: deixam o regular em até um mês</span>
              </Link>
              <Link className="kpi kpi-link" to={listaDe(consulta, 12, 'SEM_TENTATIVA')}>
                <span className="kpi-l">Sem nenhuma tentativa</span>
                <span className="kpi-v">{fmtInt(d.semTentativa)}</span>
                <span className="kpi-s">da lista, em visita e nunca visitadas</span>
              </Link>
              <div className="kpi">
                <span className="kpi-l">Abertas na régua</span>
                <span className="kpi-v">{fmtInt(d.abertasRegua)}</span>
                <span className="kpi-s">em visita (canal PAP), com {d.x} a {d.janela} meses, no recorte</span>
              </div>
            </div>
          </section>

          <section className="secao">
            <div className="secao-cab">
              <div>
                <h2>Tentativas feitas contra a referência do comportamento</h2>
                <p className="sub">Uma régua por comportamento do cliente. O número em cada casa é quantas
                  ordens abertas têm aquelas tentativas; o traço rosa é a mediana de quem passou pela janela regular sem coleta. As casas antes
                  dele estão na lista.</p>
              </div>
            </div>
            <div className="rg-legenda" aria-hidden="true">
              <span><i className="rg-leg-abaixo" />Abaixo da referência, na lista</span>
              <span><i className="rg-leg-ref" />Ordens de referência, distribuição</span>
              <span><i className="rg-leg-marca" />Referência do comportamento (mediana)</span>
            </div>
            <div className="rg-cab" aria-hidden="true">
              <span>Perfil</span>
              <span className="rg-escala">{ESCALA.map(e => <span key={e}>{e}</span>)}</span>
              <span>Na lista</span>
            </div>
            <ul className="rg">
              {visiveis.map(p => <LinhaRegua key={p.codigo} p={p} />)}
            </ul>
            {perfis.length > PERFIS_VISIVEIS && (
              <button className="quadro-mais" aria-expanded={todos} onClick={() => setTodos(!todos)}>
                {todos ? `Mostrar só os ${PERFIS_VISIVEIS} primeiros` : `Mostrar todos os ${fmtInt(perfis.length)} perfis`}
              </button>
            )}
            <p className="nota">Mediana geral, para perfis com menos de {fmtInt(d.amostraMinima)} ordens de referência: {d.geral?.mediana ?? 'sem dado'} tentativas
              ({fmtInt(d.geral?.ordens)} ordens). A base traz as três primeiras visitas e a última: visitas do meio sem data só contam quando a última
              cai dentro da janela.</p>
            <div className="acoes-linha">
              <Link className="btn" to={listaDe(consulta, 12)}>Ver lista ({fmtInt(d.lista)})</Link>
              <Link className="lnk" to={`/situacao/${slugDe(12)}${q}`}>Análise da situação</Link>
            </div>
            <Origem campos={d.campos ?? []} regra={d.regra} fonte={d.fonte} />
          </section>

          <section className="secao g-lado">
            <div>
              <h2>Coleta por número da tentativa</h2>
              <p className="sub">Cada visita conta uma vez: das ordens do recorte que tiveram a visita, quantas coletaram nela. É o que a próxima
                tentativa ainda rende.</p>
              <CurvaTentativas curva={d.curva ?? []} minimo={d.amostraMinima} />
              <AvisoObservado />
            </div>
            <div>
              <h3>Parâmetros usados</h3>
              <p className="sub">Valores preliminares até a Vivo validar. Mudar <code>REGUA_X_MESES</code> muda a lista. Ficam em{' '}
                <Link className="lnk" to="/administracao/regras">Regras e parâmetros</Link>.</p>
              <Parametros itens={d.parametros ?? []} />
              {d.atencao && <p className="nota">{d.atencao}</p>}
            </div>
          </section>

          <section className="secao g2">
            {(d.faltas ?? []).map(f => (
              <Aguardando key={f} titulo={f} pergunta="não está na base recebida"
                          texto="Com a regra de cada fluxo, a referência deixa de ser a mediana do comportamento e passa a ser o número de tentativas previsto." />
            ))}
          </section>
        </>
      )}
    </>
  )
}
