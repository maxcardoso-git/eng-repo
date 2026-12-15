import { useMemo, useState } from 'react'
import { flexRender, getCoreRowModel, getSortedRowModel, useReactTable, type ColumnDef, type SortingState } from '@tanstack/react-table'

type Meta = { n?: boolean; mono?: boolean }

/**
 * Tabela das telas de abertura: selecao por linha, ordenacao por coluna (guardada em localStorage por `id`),
 * "Abrir" leva ao detalhe. Acoes em lote recebem as chaves selecionadas; nenhuma escreve em sistema da Vivo.
 */
export function TabelaLista<T extends { chave: string }>({ id, colunas, linhas, aoAbrir, acoes, total }: {
  id: string
  colunas: ColumnDef<T, unknown>[]
  linhas: T[]
  aoAbrir: (linha: T) => void
  /** `emConstrucao`: a acao aparece, desabilitada, com o motivo no title. `semSelecao`: vale tambem sem linha marcada. */
  acoes: { rotulo: string; primaria?: boolean; executar: (chaves: string[]) => void; emConstrucao?: string; semSelecao?: boolean }[]
  total?: string
}) {
  const [selecao, setSelecao] = useState<Set<string>>(new Set())
  const [ordenacao, setOrdenacao] = useState<SortingState>(() => {
    try { return JSON.parse(localStorage.getItem(`ordenacao:${id}`) ?? '[]') } catch { return [] }
  })
  const onSorting = (u: SortingState | ((s: SortingState) => SortingState)) => {
    const novo = typeof u === 'function' ? u(ordenacao) : u
    setOrdenacao(novo)
    try { localStorage.setItem(`ordenacao:${id}`, JSON.stringify(novo)) } catch { /* sem storage */ }
  }
  const tabela = useReactTable({ data: linhas, columns: colunas, state: { sorting: ordenacao }, onSortingChange: onSorting,
    getCoreRowModel: getCoreRowModel(), getSortedRowModel: getSortedRowModel() })
  const todas = useMemo(() => linhas.map(l => l.chave), [linhas])
  const tudo = todas.length > 0 && todas.every(k => selecao.has(k))
  const alternar = (k: string) => setSelecao(s => { const n = new Set(s); if (n.has(k)) n.delete(k); else n.add(k); return n })
  const classe = (m: unknown) => ((m as Meta | undefined)?.n ? 'n' : (m as Meta | undefined)?.mono ? 'mono' : undefined)

  return (
    <div>
      <div className="lote">
        <span><b>{selecao.size}</b> selecionadas de {total ?? linhas.length}</span>
        <button className="lnk" onClick={() => setSelecao(tudo ? new Set() : new Set(todas))} disabled={!todas.length}>
          {tudo ? 'Desmarcar a página' : 'Selecionar a página'}
        </button>
        <span className="lote-acoes">
          {acoes.map(a => (
            <button key={a.rotulo} className={`btn${a.primaria ? '' : ' btn-o'}`} disabled={(selecao.size === 0 && !a.semSelecao) || !!a.emConstrucao}
                    title={a.emConstrucao} onClick={() => a.executar([...selecao])}>
              {a.rotulo}{a.emConstrucao && <span className="em-construcao">em construção</span>}
            </button>
          ))}
        </span>
      </div>
      <div className="tabela-rolo">
        <table className="t">
          <thead>
            {tabela.getHeaderGroups().map(hg => (
              <tr key={hg.id}>
                <th style={{ width: 30 }}><span className="sr">Seleção</span></th>
                {hg.headers.map(h => {
                  const ord = h.column.getIsSorted()
                  return (
                    <th key={h.id} className={classe(h.column.columnDef.meta)}
                        aria-sort={ord === 'asc' ? 'ascending' : ord === 'desc' ? 'descending' : 'none'}>
                      <button onClick={h.column.getToggleSortingHandler()}>
                        {flexRender(h.column.columnDef.header, h.getContext())}
                        <span aria-hidden="true">{ord === 'asc' ? '↑' : ord === 'desc' ? '↓' : ''}</span>
                      </button>
                    </th>
                  )
                })}
                <th className="acoes"><span className="sr">Abrir</span></th>
              </tr>
            ))}
          </thead>
          <tbody>
            {tabela.getRowModel().rows.map(r => {
              const marcada = selecao.has(r.original.chave)
              return (
                <tr key={r.id} className={marcada ? 'sel' : undefined}>
                  <td>
                    <button className="sel-caixa" role="checkbox" aria-checked={marcada} onClick={() => alternar(r.original.chave)}
                            aria-label={`Selecionar ${r.original.chave}`} />
                  </td>
                  {r.getVisibleCells().map(c => (
                    <td key={c.id} className={classe(c.column.columnDef.meta)}>{flexRender(c.column.columnDef.cell, c.getContext())}</td>
                  ))}
                  <td className="acoes"><button className="btn btn-o btn-p" onClick={() => aoAbrir(r.original)}>Abrir</button></td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}
