import { Link } from 'react-router-dom'
import { slugDe } from '../../util/situacao'
import { api } from '../../api/client'
import { BarraFiltros } from '../../components/BarraFiltros'
import { Cabecalho } from '../../components/Cabecalho'
import { Carregando, Erro, Origem, SemBase, Vazio } from '../../components/Estados'
import { CartoesDePonto } from '../../components/Ponto'
import { useBase } from '../../contexto/Base'
import { useDados } from '../../hooks/useDados'
import { semChaves, useFiltros } from '../../hooks/useFiltros'
import { CHAVES_F3, useOpcoes } from '../../hooks/useOpcoes'
import { fmtInt, fmtMes, fmtPct } from '../../util/formato'

/**
 * T11 | Frente 3, Painel (docs/12). Ordens abertas por faixa de idade, contadas contra a data de corte (clique filtra; a
 * faixa de 25 meses ou mais abre o ponto 15), o fechamento do mes (ponto 11) e os cartoes dos pontos 11 a 15.
 */
export function PainelF3() {
  const { query, limpar, setFiltro, estaAtivo } = useFiltros()
  const { estado } = useBase()
  const opcoes = useOpcoes()
  const consulta = semChaves(query)
  const { dados: d, erro, carregando } = useDados(() => api.painelF3(consulta), consulta)

  if (estado?.vazia) return <SemBase />
  const q = consulta ? `?${consulta}` : ''
  const totalAbertas = d?.faixas.reduce((s, f) => s + f.abertas, 0) ?? 0
  const fe = d?.fechamento
  const maxSafra = Math.max(1, ...(fe?.safras ?? []).map(s => s.taxa ?? 0))

  return (
    <>
      <BarraFiltros chaves={CHAVES_F3} opcoes={opcoes}
                    dica="Clique numa faixa de idade para filtrar a tela. O checklist das ordens com 25 meses ou mais abre pelo botão abaixo das faixas." />
      <Cabecalho sobre="Frente 3 · Painel" titulo="Funeral das ordens"
                 texto="Provar que tudo foi tentado antes da baixa, e avisar a tempo quando não foi. A idade conta da desconexão até a data de corte da base.">
        {d && <div className="cab-numero"><b>{fmtInt(d.abertas)}</b><span>ordens sem coleta no recorte</span></div>}
      </Cabecalho>

      {!d && carregando && <Carregando linhas={8} rotulo="Carregando o painel da frente 3" />}
      {erro && <Erro mensagem={erro} />}
      {d && d.faixas.every(f => f.ordens === 0) && <Vazio acao={<button className="btn btn-o" onClick={() => limpar()}>Limpar os filtros</button>} />}
      {d && fe && d.faixas.some(f => f.ordens > 0) && (
        <>
          <section className="secao">
            <h2>Ordens abertas por idade</h2>
            <p className="sub">Cada faixa é uma fase da vida da ordem. A largura é a parte das abertas; o número é quantas ainda esperam coleta.</p>
            <div className="faixas" role="group" aria-label="Faixas de idade">
              {d.faixas.map(f => {
                const ativo = estaAtivo('faixaIdade', f.faixa)
                const larg = totalAbertas ? Math.max(8, (f.abertas / totalAbertas) * 100) : 25
                return (
                  <button key={f.faixa} className={`faixa${f.faixa === '25+' ? ' faixa-fim' : ''}`} aria-pressed={ativo}
                          style={{ flexGrow: larg }} onClick={() => setFiltro('faixaIdade', f.faixa)}
                          aria-label={`${f.rotulo}, fase ${f.fase}: ${fmtInt(f.abertas)} abertas de ${fmtInt(f.ordens)}. ${ativo ? 'Remover filtro' : 'Filtrar'}`}>
                    <span className="faixa-fase">{f.fase}</span>
                    <b>{fmtInt(f.abertas)}</b>
                    <span className="faixa-rot">{f.rotulo}</span>
                    <span className="faixa-m">{fmtPct(f.parte)} das abertas</span>
                    <span className="faixa-m">{fmtInt(f.ordens)} ordens no total</span>
                  </button>
                )
              })}
            </div>
            <div className="faixas-pe">
              <span className="sub">As fases são as da régua de idade da página inicial: regular, backlog, bloqueio e encerramento.</span>
              <Link className="btn btn-p" to={`/ponto/15/lista${q}`}>Checklist das ordens com 25 meses ou mais</Link>
            </div>
            <Origem campos={d.faixasCampos} regra={d.faixasRegra} />
          </section>

          <section className="secao g-lado fechamento">
            <div>
              <h2>Fechamento do mês</h2>
              <p className="sub">Das ordens desconectadas em {fmtMes(fe.mes)}, o mês da data de corte: quantas já foram coletadas e quantas seguem abertas.</p>
              <dl className="fechamento-nums">
                <div><dt>Desconectadas em {fmtMes(fe.mes)}</dt><dd>{fmtInt(fe.desconectadas)}</dd></div>
                <div><dt>Já coletadas</dt><dd>{fmtInt(fe.coletadas)}</dd></div>
                <div className="alerta"><dt>Abertas, podem virar backlog</dt><dd>{fmtInt(fe.abertas)}</dd></div>
              </dl>
              <div className="acoes-linha">
                <Link className="btn" to={`/ponto/11/lista${q}`}>Ver as {fmtInt(fe.abertas)} abertas</Link>
                <Link className="lnk" to={`/situacao/${slugDe(11)}${q}`}>O que distingue as que fecham no mês</Link>
              </div>
            </div>
            <div>
              <h3>Safras anteriores: fecharam no mês da desconexão</h3>
              <p className="sub">Coleta no mesmo mês da desconexão, nas últimas safras encerradas.</p>
              <div className="barras" style={{ marginTop: 14 }}>
                {fe.safras.map(s => (
                  <div key={s.safra} className="barra barra-fixa">
                    <span className="barra-t">{fmtMes(s.safra)}</span>
                    <span className="barra-trilho" aria-hidden="true"><i style={{ width: `${((s.taxa ?? 0) / maxSafra) * 100}%` }} /></span>
                    <span className="barra-v">{fmtPct(s.taxa)}</span>
                    <span className="barra-m">{fmtInt(s.fecharam)} de {fmtInt(s.ordens)}</span>
                  </div>
                ))}
              </div>
              <Origem campos={fe.campos} regra={fe.regra} />
            </div>
          </section>

          <section className="secao">
            <div className="secao-cab">
              <div>
                <h2>Pontos da frente</h2>
                <p className="sub">Cada ponto abre a sua análise e a sua lista, com os filtros acima.</p>
              </div>
            </div>
            <CartoesDePonto pontos={d.pontos} />
          </section>
        </>
      )}
    </>
  )
}
