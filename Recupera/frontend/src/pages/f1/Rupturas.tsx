import { Link, useSearchParams } from 'react-router-dom'
import { slugDe } from '../../util/situacao'
import { api, type ContatoAntes, type CorteRuptura, type GrupoJornada } from '../../api/client'
import { BarraFiltros } from '../../components/BarraFiltros'
import { Cabecalho } from '../../components/Cabecalho'
import { Aguardando, Carregando, Erro, Origem, SemBase, Vazio } from '../../components/Estados'
import { AvisoObservado } from '../../components/Ponto'
import { useBase } from '../../contexto/Base'
import { useDados } from '../../hooks/useDados'
import { useFiltros } from '../../hooks/useFiltros'
import { fmtDec, fmtInt, fmtPct } from '../../util/formato'
import { CHAVES_F1, useOpcoesF1 } from './opcoes'

/** Tom de cada jornada na faixa: agendadas em tinta, sem agendamento em cinza, o candidato a ruptura em rosa. */
const TOM: Record<string, string> = {
  AGENDADA_COM_CONTATO: 'j-a', AGENDADA_SEM_CONTATO: 'j-b', SURPRESA_COM_CONTATO: 'j-c', SURPRESA_SEM_CONTATO: 'j-d', SEM_VISITA: 'j-e',
}
const fmtPp = (v: number | null) => (v == null ? 'sem dado' : `${v > 0 ? '+' : ''}${fmtDec(v, 1)} p.p.`)

/** A faixa: o recorte inteiro dividido pelas cinco jornadas. As larguras somam 100%. */
function Faixa({ grupos, total }: { grupos: GrupoJornada[]; total: number }) {
  return (
    <div className="jornada-faixa" role="img"
         aria-label={grupos.map(g => `${g.rotulo}: ${fmtInt(g.ordens)} ordens, ${fmtPct(g.parte)}`).join('; ')}>
      {grupos.filter(g => g.ordens > 0).map(g => (
        <i key={g.codigo} className={TOM[g.codigo]} style={{ flexGrow: g.ordens / Math.max(1, total) }} title={`${g.rotulo}: ${fmtPct(g.parte)}`} />
      ))}
    </div>
  )
}

function LinhaJornada({ g, maxTaxa, lista }: { g: GrupoJornada; maxTaxa: number; lista: string }) {
  return (
    <li className={`jornada-l${g.candidato ? ' candidato' : ''}`}>
      <span className={`jornada-cor ${TOM[g.codigo]}`} aria-hidden="true" />
      <span className="jornada-nome">
        {g.rotulo}
        {g.surpresa && <span className="marca-pequena">modalidade prevista</span>}
        {g.candidato && <span className="marca-destaque">candidato a ruptura</span>}
        {g.amostraPequena && <span className="marca-pequena">amostra pequena</span>}
      </span>
      <span className="jornada-n"><b>{fmtInt(g.ordens)}</b><small>{fmtPct(g.parte)}</small></span>
      <span className="jornada-coleta">
        <span className="barra-trilho" aria-hidden="true"><i style={{ width: `${g.taxa == null ? 0 : (g.taxa / maxTaxa) * 100}%` }} /></span>
        <b>{g.taxa == null ? 'sem dado' : fmtPct(g.taxa)}</b>
      </span>
      <Link className="lnk" to={lista} aria-label={`Ver lista: ${g.rotulo}, sem coleta`}>Ver lista</Link>
    </li>
  )
}

function Contato({ c, lista }: { c: ContatoAntes; lista: string }) {
  const max = Math.max(1, c.com.taxa1 ?? 0, c.sem.taxa1 ?? 0)
  const lado = (rot: string, n: ContatoAntes['com'], forte: boolean) => (
    <div className={`contato-lado${forte ? ' forte' : ''}`}>
      <span className="contato-rot">{rot}</span>
      <span className="barra-trilho" aria-hidden="true"><i style={{ width: `${((n.taxa1 ?? 0) / max) * 100}%` }} /></span>
      <b>{n.taxa1 == null ? 'sem dado' : fmtPct(n.taxa1)}</b>
      <small>{fmtInt(n.ordens)} ordens · {n.visitasPorColeta == null ? 'sem coleta' : `${fmtDec(n.visitasPorColeta, 1)} visitas por coleta`}</small>
    </div>
  )
  const dif = c.diferenca
  return (
    <div className="contato">
      <div className="contato-cab">
        <h3>{c.rotulo}{c.modalidade === 'SURPRESA' && <span className="marca-pequena">modalidade prevista</span>}</h3>
        <div className={`contato-dif${dif != null && dif >= 5 ? ' alto' : ''}`}>
          <b>{fmtPp(dif)}</b><span>com contato antes</span>
        </div>
      </div>
      {lado('Com contato antes', c.com, dif != null && dif > 0)}
      {lado('Sem contato antes', c.sem, dif != null && dif < 0)}
      {c.amostraPequena && <p className="nota">Um dos lados tem menos ordens que a amostra mínima: a diferença é frágil.</p>}
      <Link className="lnk" to={lista}>Ver lista: {c.modalidade === 'AGENDADO' ? 'agendadas visitadas antes do contato' : 'sem agendamento e sem contato antes'}</Link>
    </div>
  )
}

function TabelaCorte({ linhas, chave, rotulo, listaDe }:
  { linhas: CorteRuptura[]; chave: 'cluster' | 'parceiro'; rotulo: string; listaDe: (v: string) => string }) {
  const { setFiltro, estaAtivo } = useFiltros()
  const max = Math.max(1, ...linhas.map(l => l.parteCandidatas ?? 0))
  const total = linhas.reduce((s, l) => s + l.ordens, 0)
  return (
    <div className="tabela-rolo">
      <table className="t quadro-t corte-t">
        <thead>
          <tr>
            <th>{rotulo}</th><th className="n">Ordens</th><th className="n">Com visita</th>
            <th className="quadro-barra-th">Sem agendamento e sem contato</th><th className="n">Coleta desse grupo</th>
            <th className="n">1ª visita, agendada com contato</th><th className="n">Sem contato</th><th className="n">Diferença</th>
            <th className="acoes"><span className="sr">Lista</span></th>
          </tr>
        </thead>
        <tbody>
          {linhas.map(l => {
            const ativo = estaAtivo(chave, l.valor)
            return (
              <tr key={l.valor} className={`${ativo ? 'sel' : ''}${l.amostraPequena ? ' pequena' : ''}`}>
                <td className="quadro-rot">
                  <button className="quadro-filtro" aria-pressed={ativo} onClick={() => setFiltro(chave, l.valor)}
                          title={ativo ? 'Remover o filtro' : 'Filtrar a tela'}>{l.valor}</button>
                  {l.amostraPequena && <span className="marca-pequena">amostra pequena</span>}
                </td>
                <td className="n">{fmtInt(l.ordens)}</td>
                <td className="n">{fmtInt(l.visitadas)}</td>
                <td><div className="quadro-barra">
                  <span className="barra-trilho" aria-hidden="true"><i style={{ width: `${((l.parteCandidatas ?? 0) / max) * 100}%` }} /></span>
                  <span className="quadro-barra-v">{l.parteCandidatas == null ? 'sem dado' : fmtPct(l.parteCandidatas)}<small> {fmtInt(l.candidatas)}</small></span>
                </div></td>
                <td className="n">{l.coletaCandidatas == null ? '' : fmtPct(l.coletaCandidatas)}</td>
                <td className="n">{l.coleta1Com == null ? '' : fmtPct(l.coleta1Com)}</td>
                <td className="n">{l.coleta1Sem == null ? '' : fmtPct(l.coleta1Sem)}</td>
                <td className="n">{l.diferenca == null ? '' : fmtPp(l.diferenca)}</td>
                <td className="acoes"><Link className="lnk" to={listaDe(l.valor)}>Ver lista</Link></td>
              </tr>
            )
          })}
        </tbody>
        <tfoot><tr><td>Total do recorte</td><td className="n">{fmtInt(total)}</td><td colSpan={7} /></tr></tfoot>
      </table>
    </div>
  )
}

/**
 * T4 | Frente 1, Rupturas (docs/12): os pontos 1 e 4 lado a lado. A jornada que cada ordem percorreu antes da primeira
 * visita, com a coleta de cada uma (os grupos somam o recorte), e o que o contato antes da visita muda na coleta da
 * primeira visita. Visita sem agendamento e modalidade prevista, nunca erro. Corte por cluster e parceiro.
 */
export function RupturasF1() {
  const { query } = useFiltros()
  const [sp, setSp] = useSearchParams()
  const { estado } = useBase()
  const opcoes = useOpcoesF1()
  const { dados: d, erro } = useDados(() => api.rupturas(query), query)
  const corte = sp.get('corte') === 'parceiro' ? 'parceiro' : 'cluster'

  if (estado?.vazia) return <SemBase />
  if (erro && !d) return <Erro mensagem={erro} />

  const lista = (n: 1 | 4, extra: Record<string, string> = {}) => {
    const p = new URLSearchParams(query)
    p.delete('corte')
    Object.entries(extra).forEach(([k, v]) => p.set(k, v))
    const s = p.toString()
    return `/ponto/${n}/lista${s ? `?${s}` : ''}`
  }
  const escolherCorte = (c: string) => {
    const n = new URLSearchParams(sp)
    if (c === 'cluster') n.delete('corte'); else n.set('corte', c)
    setSp(n, { replace: true })
  }

  return (
    <>
      <BarraFiltros chaves={CHAVES_F1} opcoes={opcoes}
                    dica="Clique num cluster ou parceiro para filtrar a tela. Cada jornada abre a lista das ordens dela ainda sem coleta." />
      <Cabecalho sobre="Frente 1 · Rupturas · Pontos 1 e 4" titulo="Onde a jornada se rompe"
                 texto="Cada ordem do recorte pela jornada que percorreu antes da primeira visita, e o que o contato antes da visita muda na coleta.">
        {d && <div className="cab-numero"><b>{fmtInt(d.total)}</b><span>{d.total === 1 ? 'ordem' : 'ordens'} no recorte</span></div>}
      </Cabecalho>

      {!d && <Carregando linhas={8} rotulo="Carregando as rupturas" />}
      {d && d.total === 0 && <Vazio />}
      {d && d.total > 0 && (
        <>
          <section className="secao g-lado rupturas" style={{ marginTop: 32 }}>
            <div>
              <div className="secao-cab">
                <div>
                  <h2>Jornada percorrida antes da 1ª visita</h2>
                  <p className="sub">Cada ordem cai em um grupo só; os grupos somam as {fmtInt(d.total)} ordens do recorte. A última
                    coluna é a coleta de cada grupo.</p>
                </div>
              </div>
              <Faixa grupos={d.grupos} total={d.total} />
              <div className="jornada-cab" aria-hidden="true"><span /><span>Jornada</span><span>Ordens</span><span>Coleta</span><span /></div>
              <ul className="jornada">
                {d.grupos.map(g => (
                  <LinhaJornada key={g.codigo} g={g} maxTaxa={Math.max(1, ...d.grupos.map(x => x.taxa ?? 0))}
                                lista={lista(1, { grupo: g.codigo })} />
                ))}
                <li className="jornada-l jornada-total">
                  <span /><span className="jornada-nome">Total do recorte</span>
                  <span className="jornada-n"><b>{fmtInt(d.grupos.reduce((s, g) => s + g.ordens, 0))}</b><small>100%</small></span>
                  <span /><span />
                </li>
              </ul>
              <p className="nota">Visita sem agendamento é modalidade prevista, não erro. O grupo sem agendamento e sem contato é candidato a
                ruptura: falta a Vivo definir a jornada prevista para cada perfil.</p>
              <div className="acoes-linha">
                <Link className="btn" to={lista(1)}>Ver ordens ({fmtInt(d.listas.p1)})</Link>
                <Link className="lnk" to={`/situacao/${slugDe(1)}${query ? `?${query}` : ''}`}>Análise da situação</Link>
              </div>
              <Origem campos={d.campos} regra={d.regra1} fonte={d.fonte} />
            </div>

            <div>
              <div className="secao-cab">
                <div>
                  <h2>Contato antes da 1ª visita</h2>
                  <p className="sub">Coleta na primeira visita das ordens com visita, com e sem contato antes, para cada modalidade.</p>
                </div>
              </div>
              {d.contato.map(c => (
                <Contato key={c.modalidade} c={c} lista={c.modalidade === 'AGENDADO' ? lista(4) : lista(4, { grupo: c.grupoSem })} />
              ))}
              <AvisoObservado />
              <div className="acoes-linha">
                <Link className="btn" to={lista(4)}>Ver ordens ({fmtInt(d.listas.p4)})</Link>
                <Link className="lnk" to={`/situacao/${slugDe(4)}${query ? `?${query}` : ''}`}>Análise da situação</Link>
              </div>
              <Origem campos={d.campos} regra={d.regra4} fonte={d.fonte} />
            </div>
          </section>

          <section className="secao">
            <div className="secao-cab">
              <div>
                <h2>Por {corte === 'cluster' ? 'cluster' : 'parceiro inicial'}</h2>
                <p className="sub">Onde a visita sem agendamento e sem contato se concentra, e a coleta na 1ª visita das agendadas com e sem
                  contato antes. Clique no nome para filtrar a tela.</p>
              </div>
              <fieldset className="escolha corte-escolha">
                <legend className="sr">Cortar por</legend>
                <div className="escolha-ops">
                  {(['cluster', 'parceiro'] as const).map(c => (
                    <label key={c}><input type="radio" name="corte" checked={corte === c} onChange={() => escolherCorte(c)} />
                      <span>{c === 'cluster' ? 'Cluster' : 'Parceiro'}</span></label>
                  ))}
                </div>
              </fieldset>
            </div>
            <TabelaCorte linhas={d.cortes[corte]} chave={corte} rotulo={corte === 'cluster' ? 'Cluster' : 'Parceiro inicial'}
                         listaDe={v => lista(1, { [corte]: v })} />
            <p className="nota">"Ver lista" abre as ordens sem agendamento e sem contato antes, ainda sem coleta, daquele {corte === 'cluster'
              ? 'cluster' : 'parceiro'}, com os filtros atuais. Linha com menos de {fmtInt(d.amostraMinima)} ordens visitadas: amostra pequena.</p>
          </section>

          <section className="secao g2">
            {d.faltas.map(f => (
              <Aguardando key={f} titulo={f} pergunta="não está na base recebida"
                          texto="Com ela, cada ordem do grupo sem agendamento e sem contato passa a ser ruptura confirmada ou caminho previsto para o perfil." />
            ))}
            <Aguardando titulo="Entrega e leitura por canal" pergunta="(1) (2) (3)"
                        texto="Com o registro por mensagem, a jornada passa a separar contato entregue, lido e respondido, e não só disparado." />
          </section>
        </>
      )}
    </>
  )
}
