import { useState } from 'react'
import { Link, useLocation, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { api, type AcaoSugerida, type ItemTempo, type OrdemDetalhe } from '../api/client'
import { Carregando, DeOndeVem, Erro, SemBase } from '../components/Estados'
import { useBase } from '../contexto/Base'
import { useDados } from '../hooks/useDados'
import { useFiltros } from '../hooks/useFiltros'
import { fmtDia, fmtInt } from '../util/formato'
import type { DeOndeVeio } from './ListaOrdens'
import { ConfirmarEnvio } from '../components/ConfirmarEnvio'

const TIPO: Record<ItemTempo['tipo'], string> = {
  DESCONEXAO: 'Desconexão', DESPACHO: 'Despacho', CONTATO: 'Contato', VISITA: 'Visita', COLETA: 'Coleta', SEM_REGISTRO: '',
}

/**
 * Ordem (docs/15, secao 5.7; esboco telas/v4/07). Etiquetas, linha do tempo unica das tres bases (visita fora do raio em
 * destaque; ordem em aberto termina com os dias sem registro), leitura da ordem, acao sugerida por gatilho com o botao de
 * envio simulado, outras opcoes e as acoes registradas que ja levaram a ordem.
 * Dado pessoal nao entra: sem telefone, e-mail, endereco ou coordenada; do e-mail, so se existe.
 */
export function Ordem() {
  const { id = '' } = useParams()
  const [params] = useSearchParams()
  const { query } = useFiltros()
  const { estado } = useBase()
  const nav = useNavigate()
  const veio = useLocation().state as DeOndeVeio | null
  const [enviar, setEnviar] = useState<AcaoSugerida | null>(null)
  const extra = new URLSearchParams()
  for (const k of ['ponto', 'visao']) { const v = params.get(k); if (v) extra.set(k, v) }
  const consulta = [query, extra.toString()].filter(Boolean).join('&')
  const { dados: d, erro } = useDados(() => api.ordem(id, consulta), `${id}?${consulta}|${estado?.ultimaCargaEm ?? ''}`)
  const { dados: leitura } = useDados(() => api.leituraOrdem(id), `${id}|${estado?.ultimaCargaEm ?? ''}`)

  if (estado?.vazia) return <SemBase />
  if (erro && !d) return <Erro mensagem={erro} titulo="Ordem não encontrada" />
  if (!d) return <Carregando linhas={9} rotulo={`Carregando a ordem ${id}`} />

  const o = d.ordem
  const l = d.leitura
  const q = query ? `?${query}` : ''
  const perguntar = () => {
    const p = new URLSearchParams(query)
    p.set('pergunta', `O que aconteceu com a ordem ${o.ordem} e por que a ação sugerida é essa?`)
    nav(`/f${d.acoes[0]?.frente ?? 1}/agente?${p.toString()}`)
  }

  return (
    <>
      <nav className="trilha" aria-label="Caminho">
        {veio ? (
          <>
            <Link to={`${veio.temaDestino}${q}`}>{veio.tema}</Link><span aria-hidden="true">/</span>
            <Link to={veio.lista}>{veio.titulo}</Link><span aria-hidden="true">/</span>
          </>
        ) : <><Link to={`/${q}`}>Visão geral</Link><span aria-hidden="true">/</span></>}
        <b>Ordem</b>
      </nav>
      <h1 className="or-titulo">Ordem {o.ordem}</h1>
      <ul className="or-etiquetas" aria-label="Dados da ordem">
        <li className="forte">{o.coletado ? `Coletada${o.dataColeta ? ` em ${fmtDia(o.dataColeta)}` : ''}` : 'Em aberto'}</li>
        <li className="forte">{o.faseNome} · {fmtInt(o.idadeMeses)} {o.idadeMeses === 1 ? 'mês' : 'meses'}</li>
        <li>Desconexão em {fmtDia(o.dataDesconexao)}</li>
        <li>{o.tipo}</li>
        {o.cidade && <li>{o.cidade}{o.uf ? `, ${o.uf}` : ''}</li>}
        {o.domicilio && <li>{o.domicilio}</li>}
        <li>Parceiro atual: {o.parceiroAtual ?? 'sem parceiro'}</li>
        <li>{o.equipamento}</li>
      </ul>

      <div className="or-grade">
        <div>
          <h2 className="or-h2">O que aconteceu, em ordem</h2>
          <ol className="or-tempo">
            {d.linha.map((i, k) => <ItemDoTempo key={k} i={i} />)}
          </ol>
          {d.historico && <Historico h={d.historico} />}
          <DeOndeVem campos={d.campos} fonte={d.fonte}
                     regra="Visita da base por ordem, evento de visita e ocorrência da cerca do mesmo dia viram uma linha só, com a distância ao endereço. Disparo da Aura e evento de jornada do mesmo dia, também. Telefone, e-mail, endereço e coordenadas não são mostrados." />
        </div>

        <aside>
          <div className="or-leitura">
            <h2>Leitura da ordem</h2>
            <p className="or-leitura-texto">{leitura ? leitura.texto : 'Preparando a leitura…'}</p>
            <dl>
              <div><dt>Comportamento</dt><dd>{l.comportamento ?? 'não classificado'}</dd></div>
              <div><dt>Potencial observado</dt><dd>{o.coletado ? 'ordem coletada' : l.potencial.texto ?? 'sem dado'}</dd></div>
              <div><dt>Contatos da Aura</dt><dd>{l.contatos}</dd></div>
              <div><dt>Visitas</dt><dd>{l.visitas}</dd></div>
              <div><dt>Parceiros</dt><dd>{l.parceiros}</dd></div>
              {l.troca && <div><dt>Parceiro com mais coleta na região</dt>
                <dd>{l.troca.texto}<span className="nota" style={{ display: 'block' }}>{l.troca.aviso} {l.troca.semClassificacao}</span></dd></div>}
              <div><dt>Visitas fora do raio</dt><dd>{l.foraDoRaio}</dd></div>
              <div><dt>E-mail disponível</dt><dd>{l.email}</dd></div>
            </dl>

            <div className="or-k">Ação sugerida para esta ordem</div>
            {d.acoes.length === 0 && <p className="or-sem">Esta ordem não está em nenhum gatilho.</p>}
            {d.acoes.map(a => (
              <div key={a.numero} className="or-acao">
                <b>{a.acao ?? a.nome}</b>
                <p>Por quê: {a.porque}</p>
                <p>Vem do gatilho "{a.nome}".</p>
                {!o.coletado && (
                  <button className="btn or-enviar" onClick={() => setEnviar(a)}>
                    Enviar esta ordem {a.destinoRotulo ? `à ${a.destinoRotulo}` : 'ao destino'} (simulado)
                  </button>
                )}
              </div>
            ))}
            {d.acoes.length > 0 && !o.coletado && (
              <p className="or-nota-escura">
                Ao clicar, abre a confirmação: o que vai, para onde e como o resultado será medido. Depois de confirmar, a ordem
                aparece em Ações registradas.
              </p>
            )}

            {d.registradas.length > 0 && (
              <>
                <div className="or-k">Já está em ação registrada</div>
                <ul className="or-registradas">
                  {d.registradas.map(r => (
                    <li key={r.id}>
                      <Link to={`/acoes?acao=${r.id}`}>{r.situacao ?? 'Ação'}</Link>
                      <span>
                        {fmtDia(r.criada_em)} · {r.piloto ? (r.grupo === 'CONTROLE' ? 'grupo de controle' : 'piloto, recebe a ação') : 'sem grupo de controle'}
                        {r.envio ? ` · ${r.envio.toLowerCase()}` : ''}{r.complemento ? `, ${r.complemento}` : ''}
                      </span>
                    </li>
                  ))}
                </ul>
              </>
            )}

            <div className="or-k">Outras opções</div>
            <ul className="or-opcoes">
              <li>
                <a href={api.historicoOrdemCsv(o.ordem)} download><b>Baixar o histórico desta ordem</b></a>
                <span>arquivo com a linha do tempo, para anexar como evidência</span>
              </li>
              <li>
                <button onClick={perguntar}><b>Perguntar ao agente</b></button>
                <span>ex.: "há outras ordens deste parceiro fora do raio{o.cidade ? ` em ${o.cidade}` : ''}?"</span>
              </li>
            </ul>
          </div>
          <div className="or-notas">
            {l.potencial.conta && <p>+ Potencial observado: {l.potencial.conta.charAt(0).toLowerCase() + l.potencial.conta.slice(1)}</p>}
            <p>+ Telefone e endereço não aparecem nesta tela. Só a cidade e o tipo de domicílio.</p>
          </div>
        </aside>
      </div>

      {enviar && <ConfirmarEnvio situacao={enviar} query={query} ordem={o.ordem} aoFechar={() => setEnviar(null)} />}
    </>
  )
}

function ItemDoTempo({ i }: { i: ItemTempo }) {
  if (i.tipo === 'SEM_REGISTRO')
    return (
      <li className="or-t destaque">
        <span className="or-t-data">desde então</span>
        <span />
        <span className="or-t-txt"><b>{i.titulo}</b> {i.detalhe}</span>
      </li>
    )
  const partes = i.detalhe?.split(' · ') ?? []
  return (
    <li className={`or-t${i.foraDoRaio ? ' destaque' : ''}`}>
      <span className="or-t-data">{fmtDia(i.data)}</span>
      <span className="or-t-tipo">{TIPO[i.tipo] ?? i.tipo}</span>
      <span className="or-t-txt">
        {i.titulo}
        {partes.length > 0 && (
          <small>
            {partes.map((p, k) => (
              <span key={k} className={p.startsWith('fora do raio') || p.startsWith('erro') ? 'rosa' : undefined}>{k > 0 ? ' · ' : ''}{p}</span>
            ))}
          </small>
        )}
      </span>
    </li>
  )
}

function Historico({ h }: { h: NonNullable<OrdemDetalhe['historico']> }) {
  return (
    <div className="or-baixa">
      <div className="secao-cab">
        <div>
          <h2>Histórico para a decisão de baixa</h2>
          <p className="sub">
            {h.naFaixa ? `Ordem sem coleta com ${h.idadeEncerramento} meses ou mais. ` : 'Ordem fora da faixa de baixa definitiva; o checklist é só leitura. '}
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
