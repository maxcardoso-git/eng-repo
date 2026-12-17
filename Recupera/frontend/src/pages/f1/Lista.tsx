import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import type { ColumnDef } from '@tanstack/react-table'
import { BarraFiltros } from '../../components/BarraFiltros'
import { Cabecalho } from '../../components/Cabecalho'
import { Aguardando, Carregando, Erro, Vazio } from '../../components/Estados'
import { TabelaLista } from '../../components/TabelaLista'
import { api } from '../../api/client'
import { useBase } from '../../contexto/Base'
import { useFiltros } from '../../hooks/useFiltros'
import { fmtDia, fmtInt } from '../../util/formato'
import { CHAVES_F1, useOpcoesF1 } from './opcoes'

type Linha = { chave: string; ordem: string; data_desconexao: string; cluster: string; uf: string; idade_meses: number;
  contatos: number; visitas: number; ultimo_evento: string | null; parceiro_ult_agendamento: string | null }

const POR_PAGINA = 25
const msg = (e: unknown) => (e instanceof Error ? e.message : String(e))

/** Tela de abertura (docs/telas/f1/Lista): destino do "Ver lista". Selecao, acao em lote, exportacao, "Abrir" leva a ordem. */
export function ListaF1() {
  const { tipo = 'agendaveis-sem-agendamento' } = useParams()
  const { query, limpar } = useFiltros()
  const { ficticia } = useBase()
  const nav = useNavigate()
  const opcoes = useOpcoesF1()
  const [linhas, setLinhas] = useState<Linha[] | null>(null)
  const [pagina, setPagina] = useState(0)
  const [erro, setErro] = useState<string | null>(null)
  const [registro, setRegistro] = useState<{ id: number; ordens: number; url: string } | null>(null)

  useEffect(() => { setPagina(0) }, [query])
  useEffect(() => {
    let vivo = true
    setLinhas(null); setErro(null)
    api.lista<Omit<Linha, 'chave'>>(1, tipo, query, pagina, POR_PAGINA)
      .then(r => { if (vivo) setLinhas(r.linhas.map(l => ({ ...l, chave: l.ordem }))) })
      .catch(e => { if (vivo) setErro(msg(e)) })
    return () => { vivo = false }
  }, [tipo, query, pagina])

  const colunas = useMemo<ColumnDef<Linha, unknown>[]>(() => [
    { accessorKey: 'ordem', header: 'Ordem', meta: { mono: true } },
    { accessorKey: 'data_desconexao', header: 'Desconexão', cell: c => fmtDia(c.getValue() as string), meta: { mono: true } },
    { accessorKey: 'cluster', header: 'Cluster' },
    { accessorKey: 'uf', header: 'UF' },
    { accessorKey: 'idade_meses', header: 'Idade (meses)', meta: { n: true } },
    { accessorKey: 'contatos', header: 'Contatos', meta: { n: true } },
    { accessorKey: 'visitas', header: 'Visitas', meta: { n: true } },
    { accessorKey: 'ultimo_evento', header: 'Última ocorrência', cell: c => fmtDia(c.getValue() as string | null), meta: { mono: true } },
    { accessorKey: 'parceiro_ult_agendamento', header: 'Parceiro do último agendamento' },
  ], [])

  const marcar = async (chaves: string[]) => {
    setErro(null)
    try {
      const r = await api.acao({ frente: 1, acao: 'NOVA_JORNADA', filtros: query, ordens: chaves })
      setRegistro({ id: r.id, ordens: chaves.length, url: r.exportacao })
    } catch (e) { setErro(msg(e)) }
  }

  const q = query ? `?${query}` : ''
  const temProxima = (linhas?.length ?? 0) === POR_PAGINA

  return (
    <>
      <BarraFiltros chaves={CHAVES_F1} opcoes={opcoes} dica="Os filtros vieram do painel. Mudar aqui refaz a lista; a seleção vale para a ação em lote." />
      <Cabecalho trilha={<><Link to={`/f1${q}`}>Painel</Link><span aria-hidden="true">/</span><b>Lista</b></>}
                 sobre="Frente 1 · Lista" titulo="Ordens agendáveis sem agendamento"
                 texto="ORDEM_AGENDAVEL igual a SIM, FLAG_AGENDADO_DEMANDA igual a NÃO e sem coleta. Selecione para registrar em lote, ou abra uma a uma.">
        <a className="btn btn-o" href={api.csvUrl(1, tipo, query)} download>Exportar CSV{ficticia ? ' (base fictícia)' : ''}</a>
        <span>A exportação leva os filtros atuais.</span>
      </Cabecalho>

      {registro && (
        <div className="aviso" role="status" style={{ marginTop: 24 }}>
          <b>Lote {registro.id} registrado</b> com {fmtInt(registro.ordens)} ordens para nova jornada. Nada foi disparado:
          a lista é para a operação da Vivo executar pelo canal de hoje. <a className="lnk" href={registro.url} download>Baixar a lista do lote (CSV)</a>
        </div>
      )}
      {erro && <div style={{ marginTop: 24 }}><Erro mensagem={erro} /></div>}

      <section className="secao" style={{ marginTop: 12 }}>
        {!linhas && !erro && <Carregando linhas={8} rotulo="Carregando a lista" />}
        {linhas && linhas.length === 0 && pagina === 0 && <Vazio acao={<button className="btn btn-o" onClick={() => limpar()}>Limpar os filtros</button>} />}
        {linhas && (linhas.length > 0 || pagina > 0) && (
          <>
            <TabelaLista id={`f1:${tipo}`} colunas={colunas} linhas={linhas} total={`${fmtInt(linhas.length)} nesta página`}
                         aoAbrir={l => nav(`/ordem/${encodeURIComponent(l.ordem)}?${query}${query ? '&' : ''}lista=${tipo}`)}
                         acoes={[{ rotulo: 'Marcar para nova jornada', primaria: true, executar: marcar }]} />
            <div className="paginas">
              <span>Página {pagina + 1}. A ação em lote registra a escolha e gera a lista; não dispara comunicação.</span>
              <span style={{ display: 'flex', gap: 8 }}>
                <button className="btn btn-o btn-p" disabled={pagina === 0} onClick={() => setPagina(p => p - 1)}>Anterior</button>
                <button className="btn btn-o btn-p" disabled={!temProxima} onClick={() => setPagina(p => p + 1)}>Próxima</button>
              </span>
            </div>
          </>
        )}
      </section>

      <section className="secao g3">
        <div>
          <h3>O que a ação em lote faz</h3>
          <p className="sub">"Marcar para nova jornada" grava quem, quando, os filtros e as ordens, e gera o CSV. A aplicação não escreve em sistema da Vivo.</p>
        </div>
        <div>
          <h3>Filtros e ordenação</h3>
          <p className="sub">Os filtros são os da URL, os mesmos do painel. A ordenação das colunas fica guardada neste navegador.</p>
        </div>
        <Aguardando titulo="Canal do contato sugerido" pergunta="(1) (4)"
                    texto="Com o registro por mensagem e o telefone validado, a lista passa a dizer por qual canal tentar." />
      </section>
    </>
  )
}
