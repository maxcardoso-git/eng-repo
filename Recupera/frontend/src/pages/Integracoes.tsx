import { useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { api } from '../api/client'
import { Cabecalho } from '../components/Cabecalho'
import { Carregando, Erro, Vazio } from '../components/Estados'
import { useDados } from '../hooks/useDados'
import { fmtData, fmtDia, fmtInt } from '../util/formato'
import { SITUACAO } from './ponto/PrepararLote'

const AVISO = 'Os sistemas de destino (Torre, Aura, Motor de alocação, SAP e Gestão de parceiros) são simulados dentro da aplicação. '
  + 'Cada lote gera um envio aqui, com a resposta e o protocolo. Nenhum sistema da Vivo é acionado.'

const num = (n: number | null) => (n == null ? '' : String(n).padStart(2, '0'))

/**
 * T14 | Integracoes simuladas (docs/12, secao 6): caixa de saida, uma linha por envio. Filtro por sistema e por ponto,
 * na URL (`?sistema=TORRE&ponto=15`), com chip. "Abrir" mostra o que foi enviado e a resposta.
 */
export function Integracoes() {
  const [sp, setSp] = useSearchParams()
  const nav = useNavigate()
  const sistema = sp.get('sistema') ?? ''
  const ponto = sp.get('ponto') ?? ''
  const query = new URLSearchParams([...(sistema ? [['sistema', sistema]] : []), ...(ponto ? [['ponto', ponto]] : [])]).toString()
  const { dados: d, erro } = useDados(() => api.integracoes(query), query)

  const definir = (k: 'sistema' | 'ponto', v: string) => {
    const n = new URLSearchParams(sp)
    if (v) n.set(k, v); else n.delete(k)
    setSp(n)
  }

  if (erro && !d) return <Erro mensagem={erro} />
  if (!d) return <Carregando linhas={6} rotulo="Carregando a caixa de saída" />
  const rotuloSistema = d.sistemas.find(s => s.codigo === sistema)?.rotulo ?? sistema
  const nomePonto = d.pontos.find(p => String(p.numero) === ponto)?.nome

  return (
    <>
      <Cabecalho sobre="Integrações" titulo="Integrações simuladas"
                 texto="A caixa de saída dos lotes: o que foi enviado a cada sistema de destino e o que ele respondeu.">
        <div className="cab-numero"><b>{fmtInt(d.linhas.length)}</b><span>{d.linhas.length === 1 ? 'envio' : 'envios'}{query ? ' no filtro' : ''}</span></div>
      </Cabecalho>

      <p className="aviso aviso-g simulado-cab" role="note"><b>Integração simulada.</b> {AVISO}</p>

      <div className="filtros filtros-simples" role="group" aria-label="Filtros da caixa de saída">
        <label className="seletor-nativo">
          <span>Sistema</span>
          <select value={sistema} onChange={e => definir('sistema', e.target.value)}>
            <option value="">Todos</option>
            {d.sistemas.map(s => <option key={s.codigo} value={s.codigo}>{s.rotulo}</option>)}
          </select>
        </label>
        <label className="seletor-nativo">
          <span>Ponto</span>
          <select value={ponto} onChange={e => definir('ponto', e.target.value)}>
            <option value="">Todos</option>
            {d.pontos.map(p => <option key={p.numero} value={p.numero}>{num(p.numero)} · {p.nome}</option>)}
          </select>
        </label>
        <span className="chips">
          {sistema && <button className="chip" onClick={() => definir('sistema', '')} aria-label={`Remover o filtro Sistema ${rotuloSistema}`}>
            Sistema <b>{rotuloSistema}</b> <span aria-hidden="true">×</span></button>}
          {ponto && <button className="chip" onClick={() => definir('ponto', '')} aria-label={`Remover o filtro Ponto ${ponto}`}>
            Ponto <b>{num(Number(ponto))}{nomePonto ? ` · ${nomePonto}` : ''}</b> <span aria-hidden="true">×</span></button>}
          {!sistema && !ponto && <span className="chips-vazio">Todos os envios</span>}
        </span>
      </div>

      <section className="secao" style={{ marginTop: 20 }}>
        {d.linhas.length === 0
          ? <Vazio titulo={query ? 'Nenhum envio neste filtro' : 'Nenhum envio ainda'}
                   texto="O lote é preparado na lista de cada ponto, em Preparar lote. Cada disparo simulado aparece aqui."
                   acao={query ? <button className="btn btn-o" onClick={() => setSp(new URLSearchParams())}>Limpar os filtros</button> : undefined} />
          : (
            <div className="tabela-rolo">
              <table className="t">
                <thead>
                  <tr><th>Enviado em</th><th>Ponto</th><th>Sistema</th><th className="n">Ordens</th><th>Situação</th><th>Protocolo</th>
                    <th className="acoes"><span className="sr">Abrir</span></th></tr>
                </thead>
                <tbody>
                  {d.linhas.map(l => (
                    <tr key={l.id}>
                      <td>{fmtData(l.criado_em)}</td>
                      <td>{l.ponto ? <Link to={`/ponto/${l.ponto}`}>{num(l.ponto)} · {l.ponto_nome}</Link> : ''}</td>
                      <td>{l.sistema_rotulo ?? l.sistema}</td>
                      <td className="n">{fmtInt(l.enviadas)}{l.piloto && <span className="nota-cel"> + {fmtInt(l.ordens - (l.enviadas ?? 0))} em controle</span>}</td>
                      <td><span className={`sit-lote sit-${l.situacao.toLowerCase()}`}>{SITUACAO[l.situacao]}</span>
                        {l.recusadas ? <span className="nota-cel"> ({fmtInt(l.recusadas)} recusadas)</span> : null}</td>
                      <td className="mono">{l.protocolo}</td>
                      <td className="acoes"><button className="btn btn-o btn-p" onClick={() => nav(`/integracoes/${l.id}`)}>Abrir</button></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        <p className="nota" style={{ marginTop: 14 }}>Fonte: <span className="mono">{d.fonte}</span>.</p>
      </section>
    </>
  )
}

/** T14, detalhe de um envio: o que foi enviado, a resposta, os grupos do piloto e as primeiras ordens. */
export function Integracao() {
  const id = Number(useParams().id)
  const { dados: d, erro } = useDados(() => api.integracao(id), String(id))
  const [todas, setTodas] = useState(false)

  if (erro && !d) return <Erro mensagem={erro} />
  if (!d) return <Carregando linhas={6} rotulo="Carregando o envio" />
  const e = d.enviado
  const r = d.resposta
  const controle = d.grupos.find(g => g.grupo === 'CONTROLE')?.n ?? 0
  const ordens = todas ? d.ordensLista : d.ordensLista.slice(0, 25)

  return (
    <>
      <Cabecalho trilha={<><Link to="/integracoes">Integrações</Link><span aria-hidden="true">/</span><b>{d.protocolo}</b></>}
                 sobre={`Ponto ${num(d.ponto)} · ${d.sistema_rotulo ?? d.sistema}`} titulo={<span className="mono-titulo">{d.protocolo}</span>}
                 texto={`${d.ponto_nome ?? ''}. Lote ${d.lote}, registrado por ${d.usuario} em ${fmtData(d.criado_em)}.`}>
        <span className={`sit-lote sit-${d.situacao.toLowerCase()} sit-grande`}>{SITUACAO[d.situacao]}</span>
        <a className="btn btn-o" href={d.csv} download>Baixar o CSV do lote</a>
      </Cabecalho>

      <p className="aviso aviso-g simulado-cab" role="note"><b>Integração simulada.</b> {AVISO}</p>

      <section className="secao g2">
        <div>
          <h3>O que foi enviado</h3>
          <dl className="revisar">
            <div><dt>Ação</dt><dd className="mono">{e.acao}</dd></div>
            <div><dt>Ordens</dt><dd>{fmtInt(e.quantidade)}{e.piloto ? ` do grupo de ação; ${fmtInt(controle)} ficaram em controle e não foram enviadas` : ''}</dd></div>
            <div><dt>Recorte</dt><dd>{e.recorte}</dd></div>
            <div><dt>Data de corte</dt><dd>{fmtDia(d.data_corte)}</dd></div>
            <div><dt>Parâmetros</dt><dd>
              {Object.keys(e.parametros).length === 0 ? 'Nenhum.' : Object.entries(e.parametros).map(([k, v]) => (
                <span key={k} className="param-chip"><span className="mono">{k}</span> {String(v)}</span>))}
            </dd></div>
            {e.piloto && <div><dt>Semente do sorteio</dt><dd className="mono">{d.semente}</dd></div>}
          </dl>
          <h4 className="texto-enviado-t">Texto</h4>
          <p className="texto-enviado">{e.texto || 'Sem texto.'}</p>
        </div>
        <div>
          <h3>A resposta do sistema</h3>
          <div className={`lote-resposta sit-${r.situacao.toLowerCase()}`}>
            <div className="lote-resposta-cab"><span className="etiqueta">{SITUACAO[r.situacao]}</span><span className="mono">{r.protocolo}</span></div>
            <p className="lote-resposta-msg">{r.mensagem}</p>
            <dl className="lote-numeros">
              <div><dt>Aceitas</dt><dd>{fmtInt(r.aceitas)}</dd></div>
              <div><dt>Recusadas</dt><dd>{fmtInt(r.recusadas)}</dd></div>
            </dl>
            {Object.keys(r.motivos).length > 0 && (
              <ul className="lote-motivos">{Object.entries(r.motivos).map(([m, n]) => <li key={m}><b>{fmtInt(n)}</b> {m}</li>)}</ul>
            )}
            <p className="nota">Recebido em {fmtData(r.recebidoEm)}. A resposta é calculada da base no momento do envio, sem sorteio.</p>
          </div>
        </div>
      </section>

      <section className="secao">
        <div className="secao-cab"><h2>Ordens do lote</h2>
          <p className="sub">{d.ordensLista.length < d.ordens ? `As primeiras ${fmtInt(d.ordensLista.length)} de ${fmtInt(d.ordens)}. O CSV traz todas.` : `${fmtInt(d.ordens)} ordens.`}</p></div>
        <div className="tabela-rolo">
          <table className="t">
            <thead><tr><th>Ordem</th><th>Grupo</th><th>Resposta</th></tr></thead>
            <tbody>
              {ordens.map(o => (
                <tr key={o.ordem}>
                  <td className="mono"><Link to={`/ordem/${encodeURIComponent(o.ordem)}`}>{o.ordem}</Link></td>
                  <td>{o.grupo === 'ACAO' ? 'Ação' : o.grupo === 'CONTROLE' ? 'Controle' : ''}</td>
                  <td>{o.aceita == null ? 'Não enviada (controle)' : o.aceita ? 'Aceita' : <>Recusada: {o.motivo}</>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {ordens.length < d.ordensLista.length && (
          <button className="quadro-mais" onClick={() => setTodas(true)}>Mostrar as {fmtInt(d.ordensLista.length)}</button>)}
        <p className="nota" style={{ marginTop: 14 }}>Fonte: <span className="mono">{d.fonte}</span>.</p>
      </section>
    </>
  )
}
