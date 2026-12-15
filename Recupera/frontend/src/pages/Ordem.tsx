import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { api, type ItemTempo, type OrdemDetalhe } from '../api/client'
import { BarraFiltros } from '../components/BarraFiltros'
import { Cabecalho } from '../components/Cabecalho'
import { Carregando, Erro, Origem, SemBase } from '../components/Estados'
import { useBase } from '../contexto/Base'
import { useDados } from '../hooks/useDados'
import { rotuloValor, semChaves, useFiltros } from '../hooks/useFiltros'
import { fmtDia, fmtInt, fmtPct } from '../util/formato'

const FONTES: ItemTempo['fonte'][] = ['Base por ordem', 'Eventos', 'Aura', 'Cerca']
const CLASSE_FONTE: Record<ItemTempo['fonte'], string> = { 'Base por ordem': 'f-base', Eventos: 'f-eventos', Aura: 'f-aura', Cerca: 'f-cerca' }

/**
 * T6 | Ordem (docs/12). Linha do tempo com a fonte de cada item, perfil e potencial com as variaveis que pesaram, pontos em
 * que a ordem aparece e, na faixa de encerramento ou com ?visao=historico, o checklist do ponto 15.
 * Dado pessoal nao entra: sem telefone, e-mail, endereco ou coordenada; da Aura, so se ha telefone valido e e-mail.
 * Com ?ponto=n, "Anterior" e "Proxima" percorrem a lista daquele ponto com os mesmos filtros.
 */
export function Ordem() {
  const { id = '' } = useParams()
  const [params] = useSearchParams()
  const { query } = useFiltros()
  const { estado } = useBase()
  const nav = useNavigate()
  const ponto = params.get('ponto')
  const visao = params.get('visao')
  const extra = new URLSearchParams()
  if (ponto) extra.set('ponto', ponto)
  if (visao) extra.set('visao', visao)
  const consulta = [query, extra.toString()].filter(Boolean).join('&')
  const { dados: d, erro } = useDados(() => api.ordem(id, consulta), `${id}?${consulta}`)

  if (estado?.vazia) return <SemBase />
  if (erro && !d) return <Erro mensagem={erro} titulo="Ordem não encontrada" />
  if (!d) return <Carregando linhas={9} rotulo={`Carregando a ordem ${id}`} />

  const o = d.ordem
  const nv = d.navegacao
  const pos = nv?.posicao
  const ir = (outra: string) => nav(`/ordem/${encodeURIComponent(outra)}?${consulta}`)
  const num = nv ? String(nv.ponto).padStart(2, '0') : ''
  const fora = semChaves(query)

  return (
    <>
      <BarraFiltros chaves={[]} opcoes={{}}
                    dica={nv ? `Aberta a partir da lista do ponto ${num}. Anterior e próxima percorrem essa lista com os filtros acima.`
                      : 'A ordem não depende de filtro. Os filtros acima seguem junto ao voltar.'} />
      <Cabecalho
        trilha={nv
          ? <><Link to={`/ponto/${nv.ponto}?${query}`}>Ponto {num}</Link><span aria-hidden="true">/</span>
              <Link to={`/ponto/${nv.ponto}/lista?${query}`}>Lista</Link><span aria-hidden="true">/</span>
              <b>Ordem</b>{pos && <span className="mono">{fmtInt(pos.posicao)} de {fmtInt(pos.total)}</span>}</>
          : <><Link to={`/${fora ? `?${fora}` : ''}`}>Início</Link><span aria-hidden="true">/</span><b>Ordem</b></>}
        sobre="Ordem"
        titulo={<span className="mono-titulo">{o.ordem}</span>}
        texto={[o.cluster, rotuloSituacao(o.situacaoCliente), o.tipoDomicilio && `domicílio ${o.tipoDomicilio.toLowerCase()}`].filter(Boolean).join(' · ')}>
        <dl className="cab-fatos">
          <div><dt>Desconexão</dt><dd>{fmtDia(o.dataDesconexao)}</dd></div>
          <div><dt>Idade</dt><dd>{fmtInt(o.idadeMeses)} meses · {rotuloValor('faixaIdade', o.faixaIdade ?? '')}</dd></div>
          <div><dt>Material</dt><dd>{o.tipoMaterial ?? 'não informado'} · {fmtInt(o.equipamentos)} equip.</dd></div>
          <div><dt>Cidade</dt><dd>{o.cidade ?? 'não informada'}{o.uf ? `, ${o.uf}` : ''}</dd></div>
        </dl>
        {nv && (
          <div className="nav-ordem">
            <button className="btn btn-o btn-p" disabled={!pos?.anterior} onClick={() => pos?.anterior && ir(pos.anterior)}>Anterior</button>
            <button className="btn btn-p" disabled={!pos?.proxima} onClick={() => pos?.proxima && ir(pos.proxima)}>Próxima</button>
          </div>
        )}
      </Cabecalho>

      <section className="secao" style={{ marginTop: 32 }} aria-label="Resumo da ordem">
        <div className="kpis">
          <div className={`kpi${o.coletado ? '' : ' kpi-alerta'}`}>
            <div className="kpi-l">Situação</div>
            <div className="kpi-v kpi-v-texto">{o.coletado ? 'Coletada' : 'Sem coleta'}</div>
            <div className="kpi-s">{o.coletado ? `Coleta em ${fmtDia(o.dataColeta)}${o.parceiroColeta ? `, ${o.parceiroColeta}` : ''}.`
              : `Parceiro atual: ${o.parceiroAtual ?? 'sem parceiro'}.`}</div>
          </div>
          <div className="kpi">
            <div className="kpi-l">Visitas</div>
            <div className="kpi-v">{fmtInt(o.visitas)}</div>
            <div className="kpi-s">{fmtInt(o.parceirosDistintos)} parceiro(s) no histórico. Inicial: {o.parceiroInicial ?? 'não informado'}.</div>
          </div>
          <div className="kpi">
            <div className="kpi-l">Contatos</div>
            <div className="kpi-v">{fmtInt(o.contatos)}</div>
            <div className="kpi-s">{fmtInt(o.disparosAura)} disparo(s) da Aura. Modalidade: {o.canalRetencao ?? 'não informada'}.</div>
          </div>
          <div className="kpi">
            <div className="kpi-l">Potencial</div>
            <div className="kpi-v">{o.coletado ? '' : fmtPct(d.perfil.potencial)}</div>
            <div className="kpi-s">{o.coletado ? 'Ordem coletada: sem potencial a calcular.' : textoPotencial(d)}</div>
          </div>
        </div>
      </section>

      <section className="secao g-lado">
        <div>
          {d.historico && <Historico h={d.historico} />}
          <div className="secao-cab" style={{ marginTop: d.historico ? 48 : 0 }}>
            <div>
              <h2>Linha do tempo</h2>
              <p className="sub">Tudo o que as quatro fontes registram desta ordem, em ordem de data.</p>
            </div>
            <ul className="legenda-fontes" aria-label="Fontes">
              {FONTES.map(f => <li key={f} className={CLASSE_FONTE[f]}>{f}</li>)}
            </ul>
          </div>
          <ol className="tempo">
            {d.linha.map((i, k) => (
              <li key={k} className={`${CLASSE_FONTE[i.fonte]}${i.alerta ? ' alerta' : ''}`}>
                <time className="tempo-quando">{fmtDia(i.data)}{i.hora && <span>{i.hora}</span>}</time>
                <span className="tempo-marca" aria-hidden="true" />
                <div className="tempo-corpo">
                  <b>{i.titulo}</b>
                  {i.detalhe && <p>{i.detalhe}</p>}
                </div>
                <span className="tempo-fonte">{i.fonte}</span>
              </li>
            ))}
          </ol>
          <Origem campos={d.campos} fonte={d.fonte}
                  regra="Datas sem hora aparecem só com o dia. Telefone, e-mail, endereço e coordenadas não são mostrados." />
        </div>

        <aside className="lateral">
          <div className="lateral-bloco">
            <h3>Perfil e potencial</h3>
            {d.perfil.codigo ? (
              <>
                <p className="perfil-cod"><Link to={`/f2/perfil/${encodeURIComponent(d.perfil.codigo)}${fora ? `?${fora}` : ''}`}>{d.perfil.codigo}</Link></p>
                <p className="sub">{d.perfil.nome}</p>
                <dl className="variaveis">
                  {d.perfil.variaveis.map(v => (
                    <div key={v.rotulo}><dt>{v.rotulo}</dt><dd>{v.valor}<code>{v.campo}</code></dd></div>
                  ))}
                </dl>
              </>
            ) : <p className="sub">Ordem sem perfil calculado.</p>}
          </div>
          <div className="lateral-bloco">
            <h3>Em quais pontos aparece</h3>
            {d.pontos.length === 0 && <p className="sub">Esta ordem não está na lista de nenhum ponto pronto.</p>}
            <ul className="em-pontos">
              {d.pontos.map(p => (
                <li key={p.numero}>
                  <Link to={`/ponto/${p.numero}${fora ? `?${fora}` : ''}`}><span className="mono">{String(p.numero).padStart(2, '0')}</span> {p.nome}</Link>
                  <p>{p.motivo}</p>
                </li>
              ))}
            </ul>
          </div>
        </aside>
      </section>
    </>
  )
}

function rotuloSituacao(s: string | null) {
  if (!s) return null
  return s.charAt(0) + s.slice(1).toLowerCase()
}

function textoPotencial(d: OrdemDetalhe) {
  const p = d.perfil
  if (p.potencial == null) return 'Sem base para calcular.'
  if (p.fonte === 'TENTATIVA')
    return `Coleta na ${p.tentativa}ª visita em ordens do mesmo perfil: ${fmtInt(p.coletadas)} de ${fmtInt(p.base)}.`
  return `A ${p.tentativa}ª visita tem pouca base no perfil; vale a coleta do perfil: ${fmtInt(p.coletadas)} de ${fmtInt(p.base)}.`
}

function Historico({ h }: { h: NonNullable<OrdemDetalhe['historico']> }) {
  return (
    <div className="historico">
      <div className="secao-cab">
        <div>
          <h2>Histórico para o encerramento</h2>
          <p className="sub">
            {h.naFaixa ? `Ordem sem coleta com ${h.idadeEncerramento} meses ou mais: entra no ponto 15. ` : 'Ordem fora da faixa de encerramento; o checklist é só leitura. '}
            Critério, resultado e o que foi registrado. A ferramenta não decide nem sugere baixa.
          </p>
        </div>
        {h.grupoRotulo && <span className={`etiqueta${h.grupo === 'COMPLETO' ? '' : ' etiqueta-pink'}`}>{h.grupoRotulo}</span>}
      </div>
      {h.divergencias.map(t => <p key={t} className="aviso" style={{ marginBottom: 12 }}><b>Divergência.</b> {t}</p>)}
      <ul className="checklist">
        {h.itens.map(i => (
          <li key={i.chave} className={i.ok ? 'ok' : 'falta'}>
            <span className="check" aria-label={i.ok ? 'cumprido' : 'em aberto'} />
            <b>{i.rotulo}</b>
            <span>{i.detalhe}</span>
          </li>
        ))}
      </ul>
      <p className="nota">{h.regra}</p>
    </div>
  )
}
