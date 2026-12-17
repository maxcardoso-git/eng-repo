import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type Carga, type Tarefa } from '../../api/client'
import { Janela } from '../../components/Janela'
import { useBase } from '../../contexto/Base'
import { fmtData, fmtInt } from '../../util/formato'

export const msg = (e: unknown) => (e instanceof Error ? e.message : String(e))

/** Trilha das telas da Administracao (docs/15, secao 3.3). */
export function TrilhaAdmin({ tela }: { tela: string }) {
  return <><Link to="/administracao">Administração</Link><i aria-hidden="true">/</i><span>{tela}</span></>
}

const FASES: { chave: Tarefa['fase']; rotulo: string }[] = [
  { chave: 'PREPARANDO', rotulo: 'Preparando' },
  { chave: 'LENDO', rotulo: 'Lendo o arquivo' },
  { chave: 'GRAVANDO', rotulo: 'Gravando' },
  { chave: 'RECALCULANDO', rotulo: 'Recalculando' },
  { chave: 'AGREGANDO', rotulo: 'Agregando' },
  { chave: 'FOTOGRAFANDO', rotulo: 'Guardando a carga' },
  { chave: 'CONCLUIDA', rotulo: 'Concluída' },
]

/**
 * Acompanha a tarefa da fila (carga ou recalculo) ate terminar; ao fim, rele o estado da base (topo e telas).
 * Retoma o acompanhamento se a pagina abriu com uma tarefa em andamento.
 */
export function useTarefa(aoTerminar?: (t: Tarefa) => void) {
  const { estado, recarregar } = useBase()
  const [tarefa, setTarefa] = useState<Tarefa | null>(null)
  const fim = useRef(aoTerminar)
  fim.current = aoTerminar

  useEffect(() => {
    if (estado?.tarefa?.situacao === 'EM_ANDAMENTO') setTarefa(t => t ?? estado.tarefa)
  }, [estado?.tarefa])

  useEffect(() => {
    if (!tarefa || tarefa.situacao !== 'EM_ANDAMENTO') return
    const t = setTimeout(async () => {
      try {
        const n = await api.tarefa(tarefa.id)
        setTarefa(n)
        if (n.situacao !== 'EM_ANDAMENTO') { await recarregar(); fim.current?.(n) }
      } catch (e) {
        setTarefa({ ...tarefa, situacao: 'FALHOU', erro: msg(e) })
      }
    }, 1000)
    return () => clearTimeout(t)
  }, [tarefa, recarregar])

  return [tarefa, setTarefa] as const
}

export function PainelTarefa({ tarefa, aoFechar }: { tarefa: Tarefa; aoFechar?: () => void }) {
  const atual = FASES.findIndex(f => f.chave === tarefa.fase)
  const lendo = tarefa.fase === 'LENDO' && tarefa.percentual != null
  const recalculo = tarefa.descricao.startsWith('Recálculo')
  const titulo = tarefa.situacao === 'FALHOU' ? (recalculo ? 'O recálculo não terminou' : 'A carga não terminou')
    : tarefa.situacao === 'CONCLUIDA' ? (recalculo ? 'Recálculo concluído' : 'Carga concluída')
    : recalculo ? 'Recalculando a base' : 'Carregando'
  const fases = recalculo ? FASES.filter(f => !['PREPARANDO', 'LENDO', 'GRAVANDO'].includes(f.chave)) : FASES
  return (
    <div className="tarefa" role="status" aria-live="polite" style={{ marginTop: 28 }}>
      <div className="tarefa-cab">
        <b>{titulo}{tarefa.rotulo ? `: ${tarefa.rotulo}` : ''}</b>
        <span>{tarefa.arquivo ?? tarefa.descricao}{tarefa.linhas > 0 ? ` · ${fmtInt(tarefa.linhas)} linhas` : ''}</span>
      </div>
      {tarefa.situacao === 'FALHOU' ? (
        <div className="aviso" role="alert">{tarefa.erro ?? 'Erro interno. O registro técnico está no log da aplicação.'}
          {recalculo ? ' A base continua como estava.' : ' Nada deste arquivo foi gravado.'}</div>
      ) : (
        <>
          <ol className="fases">
            {fases.map(f => {
              const i = FASES.indexOf(f)
              return <li key={f.chave} className={tarefa.situacao === 'CONCLUIDA' || i < atual ? 'feita' : i === atual ? 'atual' : ''}>{f.rotulo}</li>
            })}
          </ol>
          {tarefa.situacao === 'EM_ANDAMENTO' && (
            <div className={`progresso${lendo ? '' : ' indeterminado'}`} aria-hidden="true"><i style={{ width: `${tarefa.percentual ?? 0}%` }} /></div>
          )}
        </>
      )}
      {aoFechar && <div><button className="lnk" onClick={aoFechar}>Fechar este aviso</button></div>}
    </div>
  )
}

export function Num({ v }: { v: number | null | undefined }) {
  return <td className={`n${v ? '' : ' zero'}`}>{fmtInt(v ?? 0)}</td>
}

/** Relatorio de qualidade de um arquivo (continua como no portal anterior, docs/15 secao 3.3). */
export function Relatorio({ carga, aoFechar }: { carga: Carga; aoFechar: () => void }) {
  const r = carga.relatorio ?? {}
  const motivos = Object.entries(r.rejeitadasPorMotivo ?? {}).sort((a, b) => b[1] - a[1])
  const fora = Object.entries(r.foraDeCatalogo ?? {})
  const ignoradas = r.colunasIgnoradas ?? []
  const limpo = !motivos.length && !fora.length && !ignoradas.length
  const resumo: [string, number][] = [
    ['Linhas lidas', carga.linhasLidas], ['Rejeitadas', carga.linhasRejeitadas], ['Duplicadas descartadas', carga.duplicados],
    ['Datas corrigidas', carga.datasCorrigidas], ['Sem ordem correspondente', carga.linhasSemOrdem], ['Textos fora de catálogo', carga.foraCatalogo],
  ]
  return (
    <Janela titulo={`Relatório da carga: ${carga.rotulo}`} sub={<><span className="mono">{carga.arquivo}</span>, carregado em {fmtData(carga.concluidaEm)}{carga.usuario ? ` por ${carga.usuario}` : ''}.</>}
            aoFechar={aoFechar} larga pe={<button className="btn" onClick={aoFechar} data-foco>Fechar</button>}>
      <div className="contagens">
        {resumo.map(([k, v]) => <div key={k}><span>{k}</span><b>{fmtInt(v)}</b></div>)}
      </div>
      {limpo && <p className="nota">Nenhuma linha rejeitada, nenhum texto fora do catálogo e nenhuma coluna ignorada.</p>}
      {motivos.length > 0 && (
        <div className="secao" style={{ marginTop: 28 }}>
          <h3>Linhas rejeitadas, por motivo</h3>
          <table className="t" style={{ marginTop: 10 }}>
            <thead><tr><th>Motivo</th><th className="n">Linhas</th></tr></thead>
            <tbody>{motivos.map(([m, q]) => <tr key={m}><td>{m}</td><td className="n">{fmtInt(q)}</td></tr>)}</tbody>
          </table>
        </div>
      )}
      {fora.length > 0 && (
        <div className="secao" style={{ marginTop: 28 }}>
          <h3>Textos fora do catálogo</h3>
          <p className="sub">Valores que o de-para não reconhece. Entram nas contagens como "outro" até serem classificados em Regras e parâmetros.</p>
          {fora.map(([campo, textos]) => (
            <table key={campo} className="t" style={{ marginTop: 12 }}>
              <thead><tr><th><code>{campo}</code></th><th className="n">Linhas</th></tr></thead>
              <tbody>{Object.entries(textos).sort((a, b) => b[1] - a[1]).map(([t, q]) => <tr key={t}><td>{t}</td><td className="n">{fmtInt(q)}</td></tr>)}</tbody>
            </table>
          ))}
        </div>
      )}
      {ignoradas.length > 0 && (
        <div className="secao" style={{ marginTop: 28 }}>
          <h3>Colunas lidas e não gravadas</h3>
          <p className="sub">{ignoradas.map(c => <code key={c} className="campo-cod">{c}</code>)}</p>
        </div>
      )}
    </Janela>
  )
}
