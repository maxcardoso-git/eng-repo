import { Link, useParams } from 'react-router-dom'
import { api, type Abordagem } from '../../api/client'
import { BarraFiltros } from '../../components/BarraFiltros'
import { Cabecalho } from '../../components/Cabecalho'
import { Carregando, Erro, Origem, SemBase } from '../../components/Estados'
import { AvisoObservado } from '../../components/Ponto'
import { useBase } from '../../contexto/Base'
import { useDados } from '../../hooks/useDados'
import { semChaves, useFiltros } from '../../hooks/useFiltros'
import { CHAVES_F2, useOpcoes } from '../../hooks/useOpcoes'
import { fmtDec, fmtInt, fmtPct } from '../../util/formato'

const ULTIMO: Record<string, string> = { NENHUM: 'Sem visita ainda', AUSENCIA: 'Cliente ausente', ENDERECO: 'Problema de endereço',
  RECUSA: 'Recusa', OUTRO: 'Outro insucesso' }
const cap = (s: string | null) => (s ? s.charAt(0) + s.slice(1).toLowerCase() : 'Não informado')

/**
 * T9 | Frente 2, Perfil (docs/12). Quem esta no perfil, o potencial, a coleta por visita, o que funcionou por abordagem e a
 * recomendacao (maior coleta entre as abordagens com amostra; empate de ate 2 pontos fica com o menor esforco).
 * Aceite: abordagem com menos de 30 ordens aparece como amostra pequena e nao entra na recomendacao.
 */
export function PerfilF2() {
  const { codigo = '' } = useParams()
  const { query } = useFiltros()
  const { estado } = useBase()
  const opcoes = useOpcoes()
  // o codigo do caminho governa o perfil; um filtro de perfil na URL nao se aplica aqui
  const semPerfil = (() => { const p = new URLSearchParams(semChaves(query)); p.delete('perfil'); return p.toString() })()
  const { dados: d, erro } = useDados(() => api.perfil(codigo, semPerfil), `${codigo}?${semPerfil}`)

  if (estado?.vazia) return <SemBase />
  if (erro && !d) return <Erro mensagem={erro} />
  if (!d) return <Carregando linhas={8} rotulo="Carregando o perfil" />

  const p = d.perfil
  const lista = new URLSearchParams(semPerfil)
  lista.set('perfil', codigo)
  const q = semPerfil ? `?${semPerfil}` : ''
  const dims = [
    { rotulo: 'Situação do cliente', valor: cap(p.situacao_cliente), campo: 'SITUACAO_CLIENTE' },
    { rotulo: 'Agendamento', valor: cap(p.situacao_agendamento), campo: 'SITUACAO_AGENDAMENTO' },
    { rotulo: 'Tipo de domicílio', valor: cap(p.tipo_domicilio), campo: 'COMPLEMENTO e BLOCO' },
    { rotulo: 'Capital ou interior', valor: cap(p.regiao), campo: 'CLUSTER' },
    { rotulo: 'Resultado da última visita', valor: ULTIMO[p.ultimo_insucesso ?? ''] ?? 'Não informado', campo: 'STATUS_COLETA_VIS1 a VIS_M3' },
  ]
  const maxTent = Math.max(1, ...d.tentativas.map(t => t.taxa ?? 0))

  return (
    <>
      <BarraFiltros chaves={CHAVES_F2.filter(c => c !== 'perfil')} opcoes={opcoes}
                    dica="Os filtros recortam as ordens do perfil. O perfil é o do endereço da página." />
      <Cabecalho trilha={<><Link to={`/f2${q}`}>Painel</Link><span aria-hidden="true">/</span><b>Perfil</b></>}
                 sobre={<>Frente 2 · Perfil <span className="mono">{p.codigo}</span></>}
                 titulo={p.codigo === 'DEMAIS' ? 'Demais perfis' : p.nome}
                 texto={p.codigo === 'DEMAIS' ? p.nome : 'Ordens que hoje estão neste estado, e o que a base mostra das que já passaram por ele.'}>
        <dl className="cab-fatos">
          <div><dt>Ordens no perfil</dt><dd>{fmtInt(d.ordens)}</dd></div>
          <div><dt>Abertas</dt><dd>{fmtInt(d.abertas)}</dd></div>
          <div><dt>Potencial</dt><dd>{fmtPct(d.potencial)} <span>({fmtInt(d.passaramColetadas)} de {fmtInt(d.passaram)})</span></dd></div>
        </dl>
        <Link className="btn" to={`/ponto/10/lista?${lista.toString()}`}>Ver as {fmtInt(d.abertas)} ordens abertas</Link>
      </Cabecalho>

      <section className="secao g2">
        <div>
          <h2>O que define o grupo</h2>
          <p className="sub">As cinco dimensões do perfil, com o campo da Vivo de onde cada uma vem.</p>
          <dl className="variaveis variaveis-grande">
            {dims.map(v => <div key={v.rotulo}><dt>{v.rotulo}</dt><dd>{v.valor}<code>{v.campo}</code></dd></div>)}
          </dl>
        </div>
        <div>
          <h2>Coleta por visita, dentro do perfil</h2>
          <p className="sub">Ordens encerradas que estavam no perfil antes da visita e a tiveram, e quantas coletaram nela.</p>
          {d.tentativas.length === 0 ? <p className="nota">Nenhuma visita registrada nas ordens encerradas do perfil.</p> : (
            <div className="tabela-rolo" style={{ marginTop: 16 }}><table className="t">
              <thead><tr><th>Visita</th><th className="n">Tiveram</th><th className="n">Coletaram</th><th className="potencial-th">Coleta</th></tr></thead>
              <tbody>
                {d.tentativas.map(t => (
                  <tr key={t.tentativa} className={t.amostraPequena ? 'pequena' : undefined}>
                    <td>{t.tentativa >= 6 ? '6ª ou depois' : `${t.tentativa}ª visita`}</td>
                    <td className="n">{fmtInt(t.base)}</td>
                    <td className="n">{fmtInt(t.coletadas)}</td>
                    <td><div className="quadro-barra">
                      <span className="barra-trilho" aria-hidden="true"><i style={{ width: `${((t.taxa ?? 0) / maxTent) * 100}%` }} /></span>
                      <span className="quadro-barra-v">{t.amostraPequena ? <span className="marca-pequena">amostra pequena</span> : fmtPct(t.taxa)}</span>
                    </div></td>
                  </tr>
                ))}
              </tbody>
            </table></div>
          )}
        </div>
      </section>

      <section className="secao">
        <div className="secao-cab">
          <div>
            <h2>O que funcionou</h2>
            <p className="sub">Para cada abordagem observada nas ordens que passaram pelo perfil: ordens, coleta e o esforço por coleta.</p>
          </div>
        </div>
        <div className="recomendacao">
          <div className="recomendacao-k">Recomendação do perfil</div>
          {d.recomendacao.length === 0
            ? <p className="sub">Nenhuma abordagem tem ordens suficientes para comparar neste recorte.</p>
            : (
              <ul>
                {d.recomendacao.map(r => (
                  <li key={r.dimensao}><span>{r.dimensao}</span><b>{r.valor}</b>
                    <em>{fmtPct(r.taxa)} de coleta{r.esforcoPorColeta != null ? `, ${fmtDec(r.esforcoPorColeta)} visitas e contatos por coleta` : ''}</em></li>
                ))}
              </ul>
            )}
          <p className="nota">{d.regraRecomendacao}</p>
        </div>
        <AvisoObservado texto="Comparação observada na base, não é prova de causa. Indica onde olhar." />
        <div className="g3 abordagens">
          {d.abordagens.map(a => <TabelaAbordagem key={a.chave} rotulo={a.rotulo} linhas={a.linhas} minimo={d.amostraMinima} />)}
        </div>
        <Origem campos={d.campos} regra={d.regra} fonte={d.fonte} />
      </section>
    </>
  )
}

function TabelaAbordagem({ rotulo, linhas, minimo }: { rotulo: string; linhas: Abordagem[]; minimo: number }) {
  return (
    <div>
      <h3>{rotulo}</h3>
      <table className="t abordagem-t">
        <thead><tr><th>Abordagem</th><th className="n">Ordens</th><th className="n">Coleta</th><th className="n">Esforço</th></tr></thead>
        <tbody>
          {linhas.map(l => (
            <tr key={l.valor ?? 'nulo'} className={`${l.recomendada ? 'destaque' : ''}${l.amostraPequena ? ' pequena' : ''}`}>
              <td>
                {l.rotulo}
                {l.recomendada && <span className="marca-destaque">recomendada</span>}
                {l.amostraPequena && <span className="marca-pequena">amostra pequena</span>}
              </td>
              <td className="n">{fmtInt(l.ordens)}</td>
              <td className="n">{fmtPct(l.taxa)}</td>
              <td className="n" title={`${fmtDec(l.visitasPorColeta)} visitas e ${fmtDec(l.contatosPorColeta)} contatos por coleta`}>{fmtDec(l.esforcoPorColeta)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="nota">Esforço: visitas mais contatos por coleta. Menos de {minimo} ordens: amostra pequena, fora da recomendação.</p>
    </div>
  )
}
