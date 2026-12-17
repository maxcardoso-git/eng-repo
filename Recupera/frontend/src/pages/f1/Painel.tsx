import { Link } from 'react-router-dom'
import { api, type NumeroPainel } from '../../api/client'
import { BarraFiltros } from '../../components/BarraFiltros'
import { BarraClicavel } from '../../components/BarraClicavel'
import { Cabecalho } from '../../components/Cabecalho'
import { Aguardando, Carregando, Erro, Origem, SemBase, Vazio } from '../../components/Estados'
import { Kpi } from '../../components/Kpi'
import { CartoesDePonto } from '../../components/Ponto'
import { useBase } from '../../contexto/Base'
import { useDados } from '../../hooks/useDados'
import { useIndicador } from '../../hooks/useIndicador'
import { useFiltros } from '../../hooks/useFiltros'
import { fmtInt, fmtPct } from '../../util/formato'
import { CHAVES_F1, useOpcoesF1 } from './opcoes'
import { IndicadoresF1, SUMARIO } from './Indicadores'

const fmtNumero = (n: NumeroPainel) => (n.unidade === 'pct' ? fmtPct(n.valor) : fmtInt(n.valor))

const REGRA_01 = 'Sem contato: QTDE_CONTATO_CLIENTE igual a zero, nenhum evento de jornada no log e nenhum disparo da Aura.'

/**
 * T3 | Frente 1, Painel (docs/12). Quatro numeros do recorte, os cartoes dos pontos 1 a 5 (respeitam os filtros) e, abaixo,
 * os indicadores da frente (doc 04), a comecar pelo F1-01 de ponta a ponta.
 */
export function PainelF1() {
  const { query, limpar } = useFiltros()
  const { estado } = useBase()
  const ind01 = useIndicador(1, '01')
  const d = ind01.dados
  const opcoes = useOpcoesF1()
  const { dados: painel } = useDados(() => api.painelF1(query), query)

  if (estado?.vazia) return <SemBase />

  const safras = [...(d?.series.safra ?? [])].sort((a, b) => b.rotulo.localeCompare(a.rotulo))
  const origem = d && <Origem campos={d.campos} regra={REGRA_01} fonte={d.fonte} />

  return (
    <>
      <BarraFiltros chaves={CHAVES_F1} opcoes={opcoes}
                    dica="Clique em qualquer barra para filtrar a tela inteira. Os filtros seguem para a lista e para o agente." />
      <Cabecalho sobre="Frente 1 · Painel" titulo="Auditoria das comunicações"
                 texto="O que a Vivo fez para falar com o cliente antes de cada visita, lido da base por ordem, do log de eventos e da Aura.">
        <Link className="btn btn-o" to={`/f1/rupturas${query ? `?${query}` : ''}`}>Rupturas</Link>
      </Cabecalho>

      {ind01.carregando && !d && <Carregando linhas={6} rotulo="Carregando o indicador F1-01" />}
      {ind01.erro && <Erro mensagem={`Indicador F1-01: ${ind01.erro}`} />}
      {d && d.valor.ordens === 0 && <Vazio acao={<button className="btn btn-o" onClick={() => limpar()}>Limpar os filtros</button>} />}
      {d && d.valor.ordens > 0 && (
        <>
          {painel && (
            <>
              <section className="secao" style={{ marginTop: 32 }} aria-label="Números do recorte">
                <div className="kpis">
                  {painel.numeros.map(n => <Kpi key={n.rotulo} rotulo={n.rotulo} valor={fmtNumero(n)} nota={n.regra} />)}
                </div>
              </section>
              <section className="secao">
                <div className="secao-cab">
                  <div>
                    <h2>Pontos da frente</h2>
                    <p className="sub">Cada ponto abre a sua análise e a sua lista, com os filtros acima. Os pontos 1 e 4 também estão lado a lado em{' '}
                      <Link className="lnk" to={`/f1/rupturas${query ? `?${query}` : ''}`}>Rupturas</Link>.</p>
                  </div>
                </div>
                <CartoesDePonto pontos={painel.pontos} />
              </section>
            </>
          )}

          <section className="secao" aria-label="Indicadores da frente">
            <div className="secao-cab">
              <div>
                <h2>Indicadores da frente</h2>
                <p className="sub">Os sete indicadores principais do doc 04, com os filtros acima. Cada um cita os campos de origem e a regra.</p>
              </div>
            </div>
            <nav className="ind-sumario" aria-label="Indicadores da frente 1">
              {SUMARIO.map(x => <a key={x.id} href={`#${x.id}`}>{x.rotulo}</a>)}
            </nav>
          </section>

          <section className="secao ind" id="f1-01" aria-label="F1-01 Ordens sem contato registrado">
            <div className="ind-cab">
              <div>
                <div className="ind-cod"><span className="mono">F1-01</span></div>
                <h2>Ordens sem contato registrado</h2>
              </div>
            </div>
            <div className="kpis">
              <Kpi rotulo="Ordens sem contato registrado" valor={fmtPct(d.valor.percentual)}
                   nota={<>{fmtInt(d.valor.semContato)} ordens sem nenhum contato na base por ordem, no log de eventos ou na Aura.</>} />
              <Kpi rotulo="Sem contato, entre as não coletadas" valor={fmtPct(d.valor.percentualSobreNaoColetadas)}
                   nota={<>Sobre {fmtInt(d.valor.naoColetadas)} ordens ainda sem coleta no recorte.</>} />
            </div>
          </section>

          <section className="secao g2">
            <div>
              <h2>Sem contato, por cluster</h2>
              <p className="sub" style={{ marginBottom: 16 }}>Percentual das ordens do cluster sem nenhum contato. Em rosa, os clusters 30% acima do recorte.</p>
              <BarraClicavel chave="cluster" serie={d.series.cluster ?? []} destaque={s => s.percentual > d.valor.percentual * 1.3} />
              {origem}
            </div>
            <div>
              <h2>Por situação do cliente e tipo de material</h2>
              <p className="sub" style={{ marginBottom: 16 }}>Os mesmos números, por dois cortes.</p>
              <BarraClicavel chave="situacaoCliente" serie={d.series.situacao_cliente ?? []} />
              <div style={{ height: 20 }} />
              <BarraClicavel chave="tipoMaterial" serie={d.series.tipo_material ?? []} />
              <div style={{ height: 24 }} />
              <Aguardando titulo="Entrega e leitura por canal" pergunta="(1) (2) (3)"
                          texto="Hoje o funil para na jornada. Com o registro por mensagem, esta seção passa a mostrar SMS, WhatsApp, URA e voz, com entregue, lida e respondida." />
            </div>
          </section>

          <section className="secao g2">
            <div>
              <h2>Sem contato, por safra</h2>
              <p className="sub" style={{ marginBottom: 16 }}>Mês da desconexão, das mais recentes para as mais antigas.</p>
              <BarraClicavel chave="safra" serie={safras} limite={12} />
              {safras.length > 12 && <p className="nota">Mostrando as 12 safras mais recentes de {safras.length}. As demais estão no filtro Safra.</p>}
            </div>
            <div>
              <h2>Por regional</h2>
              <p className="sub" style={{ marginBottom: 16 }}>Percentual das ordens da regional sem nenhum contato.</p>
              <BarraClicavel chave="regional" serie={d.series.regional ?? []} />
            </div>
          </section>

          <IndicadoresF1 />
        </>
      )}
    </>
  )
}
