import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import type { ColumnDef } from '@tanstack/react-table'
import { api, type LinhaPonto, type ListaPonto } from '../../api/client'
import { BarraFiltros } from '../../components/BarraFiltros'
import { Cabecalho } from '../../components/Cabecalho'
import { Carregando, Erro, Origem, SemBase, Vazio } from '../../components/Estados'
import { Parametros } from '../../components/Ponto'
import { TabelaLista } from '../../components/TabelaLista'
import { useBase } from '../../contexto/Base'
import { useFiltros, type Chave } from '../../hooks/useFiltros'
import { GRUPOS_DO_PONTO, useOpcoes } from '../../hooks/useOpcoes'
import { fmtInt, fmtPct } from '../../util/formato'
import { CHAVES_DA_FRENTE } from './Analise'
import { EmConstrucao } from '../EmConstrucao'
import { PrepararLote } from './PrepararLote'

type Linha = LinhaPonto & { chave: string }

const POR_PAGINA = 25
const msg = (e: unknown) => (e instanceof Error ? e.message : String(e))

/**
 * T5 | Lista de ordens de um ponto (docs/12). Uma tela para os quinze: colunas fixas, "Por que está aqui" calculado por
 * ordem, exportacao CSV com os mesmos filtros. "Abrir" leva a ordem com o ponto, para percorrer a lista.
 * Aceite: o total e o do cartao com os mesmos filtros, e o CSV tem as mesmas linhas.
 */
export function ListaPonto() {
  const n = Number(useParams().n)
  const { query, limpar } = useFiltros()
  const { estado, ficticia } = useBase()
  const nav = useNavigate()
  const opcoes = useOpcoes({ grupo: GRUPOS_DO_PONTO[n] ?? [] })
  const [r, setR] = useState<ListaPonto | null>(null)
  const [pagina, setPagina] = useState(0)
  const [erro, setErro] = useState<string | null>(null)
  const [naoPronto, setNaoPronto] = useState(false)
  const [lote, setLote] = useState<string[] | null>(null)

  /** Abre o agente da frente com os mesmos filtros: com ordem marcada, o motivo dela; sem, o resumo do ponto. */
  function perguntarAoAgente(marcadas: string[]) {
    if (!r) return
    const pergunta = marcadas.length
      ? `Por que a ordem ${marcadas[0]} está na lista do ponto ${n}?`
      : `Resuma o ponto ${n}`
    const p = new URLSearchParams(query)
    p.set('pergunta', pergunta)
    nav(`/f${r.ponto.frente}/agente?${p.toString()}`)
  }

  useEffect(() => { setPagina(0) }, [query, n])
  useEffect(() => {
    let vivo = true
    setErro(null); setNaoPronto(false)
    api.listaPonto(n, query, pagina, POR_PAGINA)
      .then(d => { if (vivo) setR(d) })
      .catch(e => { if (!vivo) return; if (e?.status === 404) setNaoPronto(true); else setErro(msg(e)) })
    return () => { vivo = false }
  }, [n, query, pagina])

  const potencial = n === 10 || n === 11
  const colunas = useMemo<ColumnDef<Linha, unknown>[]>(() => [
    { accessorKey: 'ordem', header: 'Ordem', meta: { mono: true } },
    { accessorKey: 'cluster', header: 'Cluster' },
    { accessorKey: 'situacaoCliente', header: 'Situação' },
    { accessorKey: 'idadeMeses', header: 'Idade (meses)', meta: { n: true } },
    { accessorKey: 'visitas', header: 'Visitas', meta: { n: true } },
    { accessorKey: 'contatos', header: 'Contatos', meta: { n: true } },
    { accessorKey: 'parceiroAtual', header: 'Parceiro atual' },
    ...(potencial ? [{ accessorKey: 'potencial', header: 'Potencial', cell: c => fmtPct(c.getValue() as number | null), meta: { n: true } }
      ] as ColumnDef<Linha, unknown>[] : []),
    { accessorKey: 'motivo', header: 'Por que está aqui', enableSorting: false, cell: c => <span className="motivo">{c.getValue() as string}</span> },
  ], [potencial])

  if (estado?.vazia) return <SemBase />
  if (naoPronto) return <EmConstrucao sobre={`Ponto ${String(n).padStart(2, '0')}`} nome="Lista do ponto" tela="T5"
                                      texto="A lista deste ponto entra junto com a análise dele." />
  if (erro && !r) return <Erro mensagem={erro} />
  if (!r) return <Carregando linhas={8} rotulo="Carregando a lista" />

  const p = r.ponto
  const num = String(p.numero).padStart(2, '0')
  const q = query ? `?${query}` : ''
  const linhas: Linha[] = r.linhas.map(l => ({ ...l, chave: l.ordem }))
  const de = r.total === 0 ? 0 : pagina * POR_PAGINA + 1
  const ate = Math.min(r.total, (pagina + 1) * POR_PAGINA)
  const chaves: Chave[] = [...CHAVES_DA_FRENTE[p.frente], ...(n in GRUPOS_DO_PONTO ? (['grupo'] as Chave[]) : [])]

  return (
    <>
      <BarraFiltros chaves={chaves} opcoes={opcoes} dica="Os filtros vieram da análise. Mudar aqui refaz a lista e o arquivo exportado." />
      <Cabecalho trilha={<><Link to={`/ponto/${n}${q}`}>Ponto {num}</Link><span aria-hidden="true">/</span><b>Lista</b></>}
                 sobre={`Frente ${p.frente} · Ponto ${num} · Lista`} titulo={p.nome} texto={p.recomendacao}>
        <div className="cab-numero"><b>{fmtInt(r.total)}</b><span>ordens na lista</span></div>
        <a className="btn btn-o" href={api.csvPonto(n, query)} download>Exportar CSV{ficticia ? ' (base fictícia)' : ''}</a>
        <span>A exportação leva os filtros atuais.</span>
      </Cabecalho>

      {erro && <div style={{ marginTop: 24 }}><Erro mensagem={erro} /></div>}

      <section className="secao" style={{ marginTop: 12 }}>
        {r.total === 0 && <Vazio acao={<button className="btn btn-o" onClick={() => limpar()}>Limpar os filtros</button>} />}
        {r.total > 0 && (
          <>
            <TabelaLista id={`ponto:${n}`} colunas={colunas} linhas={linhas} total={`${fmtInt(r.total)} (${fmtInt(linhas.length)} nesta página)`}
                         aoAbrir={l => nav(`/ordem/${encodeURIComponent(l.ordem)}?${query}${query ? '&' : ''}ponto=${n}`)}
                         acoes={[
                           { rotulo: 'Perguntar ao agente', semSelecao: true, executar: marcadas => perguntarAoAgente(marcadas) },
                           { rotulo: 'Preparar lote', primaria: true, semSelecao: true, executar: marcadas => setLote(marcadas) },
                         ]} />
            <div className="paginas">
              <span>{fmtInt(de)} a {fmtInt(ate)} de {fmtInt(r.total)}. A ordem da lista é a do ponto; as colunas reordenam só a página.</span>
              <span style={{ display: 'flex', gap: 8 }}>
                <button className="btn btn-o btn-p" disabled={pagina === 0} onClick={() => setPagina(x => x - 1)}>Anterior</button>
                <button className="btn btn-o btn-p" disabled={ate >= r.total} onClick={() => setPagina(x => x + 1)}>Próxima</button>
              </span>
            </div>
          </>
        )}
        <Origem campos={r.campos} regra={r.regra} fonte={r.fonte} />
      </section>

      {lote && <PrepararLote ponto={p} query={query} marcadas={lote} total={r.total} aoFechar={() => setLote(null)} />}

      <section className="secao g2">
        <div>
          <h3>Parâmetros usados</h3>
          <p className="sub">Os mesmos da análise. Valores preliminares até a Vivo validar.</p>
          <Parametros itens={r.parametros} />
        </div>
        <div>
          <h3>O que a lista faz</h3>
          <p className="sub">
            Organiza as ordens do ponto e explica cada uma. A ferramenta não escreve em sistema da Vivo: "Preparar lote" grava a
            escolha, envia ao sistema simulado do destino, dentro da aplicação, e gera o arquivo para a operação executar pelo
            canal de hoje. Os envios ficam em <Link to="/integracoes">Integrações</Link>.
          </p>
        </div>
      </section>
    </>
  )
}
