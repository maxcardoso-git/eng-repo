import { Link, useNavigate } from 'react-router-dom'
import { api, type NumeroPainel } from '../../api/client'
import { BarraFiltros } from '../../components/BarraFiltros'
import { Cabecalho } from '../../components/Cabecalho'
import { Carregando, Erro, Origem, SemBase, Vazio } from '../../components/Estados'
import { Kpi } from '../../components/Kpi'
import { CartoesDePonto } from '../../components/Ponto'
import { useBase } from '../../contexto/Base'
import { useDados } from '../../hooks/useDados'
import { semChaves, useFiltros } from '../../hooks/useFiltros'
import { CHAVES_F2, useOpcoes } from '../../hooks/useOpcoes'
import { fmtDec, fmtInt, fmtPct } from '../../util/formato'

const fmtNumero = (n: NumeroPainel) => (n.unidade === 'pct' ? fmtPct(n.valor) : n.unidade === 'dec' ? fmtDec(n.valor) : fmtInt(n.valor))

/**
 * T8 | Frente 2, Painel (docs/12). Quatro numeros, a tabela de perfis do ponto 10 (clique filtra pelo perfil, "Abrir" vai
 * ao perfil) e os cartoes dos pontos 6 a 10. Aceite: a soma das ordens dos perfis e o total do recorte.
 */
export function PainelF2() {
  const { query, limpar, setFiltro, estaAtivo } = useFiltros()
  const { estado } = useBase()
  const nav = useNavigate()
  const opcoes = useOpcoes()
  const { dados: d, erro, carregando } = useDados(() => api.painelF2(semChaves(query)), semChaves(query))

  if (estado?.vazia) return <SemBase />
  const q = semChaves(query)
  const total = d?.numeros[0]?.valor ?? 0
  const soma = d?.perfis.reduce((s, p) => s + p.ordens, 0) ?? 0
  const maxPot = Math.max(1, ...(d?.perfis ?? []).map(p => p.potencial ?? 0))

  return (
    <>
      <BarraFiltros chaves={CHAVES_F2} opcoes={opcoes}
                    dica="Clique num perfil para filtrar a tela. Abrir leva ao que funcionou naquele perfil." />
      <Cabecalho sobre="Frente 2 · Painel" titulo="Clusterização do churn"
                 texto="Quem não devolve o equipamento, agrupado pelo que a base mostra de cada ordem, e o esforço que cada grupo pede.">
        {d && <span className="mono">{fmtInt(total)} ordens no recorte</span>}
        <Link className="btn btn-o" to={`/f2/parceiros${q ? `?${q}` : ''}`}>Parceiros fora do padrão</Link>
      </Cabecalho>

      {!d && carregando && <Carregando linhas={8} rotulo="Carregando o painel da frente 2" />}
      {erro && <Erro mensagem={erro} />}
      {d && total === 0 && <Vazio acao={<button className="btn btn-o" onClick={() => limpar()}>Limpar os filtros</button>} />}
      {d && total > 0 && (
        <>
          <section className="secao" style={{ marginTop: 32 }} aria-label="Números do recorte">
            <div className="kpis">
              {d.numeros.map(n => <Kpi key={n.rotulo} rotulo={n.rotulo} valor={fmtNumero(n)} nota={n.regra} />)}
            </div>
          </section>

          <section className="secao">
            <div className="secao-cab">
              <div>
                <h2>Perfis e potencial</h2>
                <p className="sub">
                  Cada ordem está em um perfil, pelo estado de hoje. Potencial: das ordens encerradas que passaram pelo perfil, quantas
                  foram coletadas. Perfis com menos de 30 ordens encerradas aparecem como amostra pequena.
                </p>
              </div>
              <span className={`soma${soma === total ? '' : ' soma-erro'}`}>
                {soma === total
                  ? `${d.perfis.filter(p => p.codigo !== 'DEMAIS').length} perfis e os demais somam ${fmtInt(soma)} ordens`
                  : `Perfis somam ${fmtInt(soma)} de ${fmtInt(total)}`}
              </span>
            </div>
            <div className="tabela-rolo">
              <table className="t perfis-t">
                <thead>
                  <tr>
                    <th>Perfil</th><th className="n">Ordens</th><th className="n">Abertas</th>
                    <th className="potencial-th">Potencial</th><th className="n">Encerradas que passaram</th>
                    <th className="n">Visitas por coleta</th><th className="n">Contatos por coleta</th><th className="acoes"><span className="sr">Abrir</span></th>
                  </tr>
                </thead>
                <tbody>
                  {d.perfis.map(p => {
                    const ativo = estaAtivo('perfil', p.codigo)
                    return (
                      <tr key={p.codigo} className={`${ativo ? 'sel' : ''}${p.amostraPequena ? ' pequena' : ''}`}>
                        <td className="perfil-c">
                          <button className="quadro-filtro" aria-pressed={ativo} onClick={() => setFiltro('perfil', p.codigo)}
                                  title={ativo ? 'Remover o filtro' : 'Filtrar a tela por este perfil'}>
                            <span className="mono">{p.codigo}</span>
                          </button>
                          <span className="perfil-nome">{p.nome}</span>
                        </td>
                        <td className="n">{fmtInt(p.ordens)}</td>
                        <td className="n">{fmtInt(p.abertas)}</td>
                        <td><div className="quadro-barra">
                          <span className="barra-trilho" aria-hidden="true"><i style={{ width: `${((p.potencial ?? 0) / maxPot) * 100}%` }} /></span>
                          <span className="quadro-barra-v">{p.amostraPequena ? <span className="marca-pequena">amostra pequena</span> : fmtPct(p.potencial)}</span>
                        </div></td>
                        <td className="n">{fmtInt(p.passaram)}</td>
                        <td className="n">{fmtDec(p.visitasPorColeta)}</td>
                        <td className="n">{fmtDec(p.contatosPorColeta)}</td>
                        <td className="acoes">
                          <button className="btn btn-o btn-p" onClick={() => nav(`/f2/perfil/${encodeURIComponent(p.codigo)}${q ? `?${q}` : ''}`)}>Abrir</button>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
            <Origem campos={d.perfisCampos} regra={d.perfisRegra} fonte={d.fonte} />
          </section>

          <section className="secao">
            <div className="secao-cab">
              <div>
                <h2>Pontos da frente</h2>
                <p className="sub">Cada ponto responde a uma pergunta da Vivo e abre a sua análise e a sua lista, com os filtros acima.</p>
              </div>
            </div>
            <CartoesDePonto pontos={d.pontos} />
          </section>
        </>
      )}
    </>
  )
}
