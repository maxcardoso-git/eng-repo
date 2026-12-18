import { useEffect, useId, useMemo, useRef, useState, type ReactNode } from 'react'
import { useBase } from '../contexto/Base'
import { ATALHOS, atalhoDoPeriodo, periodoDoAtalho, rotuloValor, useFiltros, type Atalho } from '../hooks/useFiltros'
import { useOpcoesTopo } from '../hooks/useOpcoes'
import { fmtDia, nomeProprio } from '../util/formato'

const ROTULO_ATALHO: Record<Atalho, string> = { mes: 'Mês', '3m': '3 meses', '12m': '12 meses', ano: '', tudo: 'Tudo' }
const mes = (aaaamm: string | null | undefined) => (aaaamm ? `${aaaamm.slice(5, 7)}/${aaaamm.slice(0, 4)}` : '')

/** Meses entre dois AAAA-MM, inclusive, do mais antigo ao mais recente. */
function mesesEntre(de: string, ate: string) {
  const r: string[] = []
  let a = Number(de.slice(0, 4)), m = Number(de.slice(5, 7))
  const fim = Number(ate.slice(0, 4)) * 12 + Number(ate.slice(5, 7))
  while (a * 12 + m <= fim && r.length < 600) {
    r.push(`${a}-${String(m).padStart(2, '0')}`)
    if (++m > 12) { m = 1; a++ }
  }
  return r
}

/**
 * Barra de filtros do topo (docs/15, secao 3.2): periodo da desconexao (por mes, com atalhos contados a partir de "Dados
 * ate"), regiao (cluster agrupado por regional), parceiro final e tipo. Vale para tudo o que a tela mostra e fica na URL.
 * A direita, a data de referencia da carga em uso e a etiqueta da base ficticia.
 */
export function FiltrosTopo() {
  const { estado, ficticia } = useBase()
  const opcoes = useOpcoesTopo()
  const { filtros, setFiltro, removerFiltro, definirPeriodo } = useFiltros()
  const dadosAte = estado?.dataCorte ?? null
  const atual = estado?.historico?.[0]
  const incompleta = atual && !atual.completa ? atual : null
  const de = filtros.de?.[0], ate = filtros.ate?.[0]
  const atalho = atalhoDoPeriodo(de, ate, dadosAte)
  const ultimoMes = dadosAte?.slice(0, 7) ?? opcoes?.meses.ate ?? null
  const primeiroMes = opcoes?.meses.de ?? null
  const meses = useMemo(() => (primeiroMes && ultimoMes ? mesesEntre(primeiroMes, ultimoMes) : []), [primeiroMes, ultimoMes])
  const vazia = !estado || estado.vazia

  const resumoPeriodo = de || ate
    ? `${mes(de ?? primeiroMes)} a ${mes(ate ?? ultimoMes)}`
    : primeiroMes && ultimoMes ? `${mes(primeiroMes)} a ${mes(ultimoMes)}` : 'Tudo'

  return (
    <div className="ftopo" role="region" aria-label="Filtros">
      <div className="ftopo-grupo">
        <span className="ftopo-rot" id="rot-desconexao">Desconexão</span>
        <Caixa rotulo="Período da desconexão" resumo={resumoPeriodo} ativo={!!(de || ate)} desabilitada={vazia || meses.length === 0} larga>
          {fechar => <Periodo meses={meses} de={de ?? meses[0]} ate={ate ?? meses[meses.length - 1]}
                              aplicar={(d, a) => {
                                // a base inteira escolhida mes a mes e o mesmo que "Tudo": sai da URL
                                if (d === meses[0] && a === meses[meses.length - 1]) definirPeriodo()
                                else definirPeriodo(d, a)
                                fechar()
                              }} />}
        </Caixa>
        <div className="ftopo-atalhos" role="group" aria-labelledby="rot-desconexao">
          {ATALHOS.map(a => (
            <button key={a} aria-pressed={atalho === a} disabled={vazia || !dadosAte}
                    onClick={() => { const p = dadosAte ? periodoDoAtalho(a, dadosAte) : {}; definirPeriodo(p.de, p.ate) }}>
              {a === 'ano' ? (dadosAte?.slice(0, 4) ?? 'Ano') : ROTULO_ATALHO[a]}
            </button>
          ))}
        </div>
      </div>

      <div className="ftopo-grupo">
        <span className="ftopo-rot">Região</span>
        <Caixa rotulo="Região" resumo={resumo(filtros.cluster, 'Todas', nomeProprio)} ativo={!!filtros.cluster?.length} desabilitada={vazia}>
          {() => (
            <Lista vazio={!opcoes?.regioes.length} limpar={filtros.cluster?.length ? () => removerFiltro('cluster') : undefined}>
              {opcoes?.regioes.map(r => {
                const todos = r.clusters.every(c => filtros.cluster?.includes(c.cluster))
                return (
                  <div key={r.regional} className="pop-grupo">
                    <button role="checkbox" aria-checked={todos} className="pop-op pop-op-grupo"
                            onClick={() => r.clusters.forEach(c => { if (todos || !filtros.cluster?.includes(c.cluster)) setFiltro('cluster', c.cluster, 'somar') })}>
                      <span className="caixa" aria-hidden="true" /><span>{nomeProprio(r.regional)}</span>
                    </button>
                    {r.clusters.map(c => (
                      <Op key={c.cluster} marcado={!!filtros.cluster?.includes(c.cluster)} alternar={() => setFiltro('cluster', c.cluster, 'somar')}>
                        {nomeProprio(c.cluster)}
                      </Op>
                    ))}
                  </div>
                )
              })}
            </Lista>
          )}
        </Caixa>
      </div>

      <div className="ftopo-grupo">
        <span className="ftopo-rot">Parceiro</span>
        <Caixa rotulo="Parceiro" resumo={resumo(filtros.parceiro, 'Todos', nomeProprio)} ativo={!!filtros.parceiro?.length} desabilitada={vazia}>
          {() => (
            <Lista vazio={!opcoes?.parceiros.length} limpar={filtros.parceiro?.length ? () => removerFiltro('parceiro') : undefined}>
              {opcoes?.parceiros.map(p => (
                <Op key={p.nome} marcado={!!filtros.parceiro?.includes(p.nome)} alternar={() => setFiltro('parceiro', p.nome, 'somar')}>{nomeProprio(p.nome)}</Op>
              ))}
            </Lista>
          )}
        </Caixa>
      </div>

      <div className="ftopo-grupo">
        <span className="ftopo-rot">Tipo</span>
        <Caixa rotulo="Tipo" resumo={resumo(filtros.situacaoCliente, 'Todos', v => rotuloValor('situacaoCliente', v))}
               ativo={!!filtros.situacaoCliente?.length} desabilitada={vazia}>
          {() => (
            <Lista vazio={!opcoes?.tipos.length} limpar={filtros.situacaoCliente?.length ? () => removerFiltro('situacaoCliente') : undefined}>
              {opcoes?.tipos.map(t => (
                <Op key={t.valor} marcado={!!filtros.situacaoCliente?.includes(t.valor)} alternar={() => setFiltro('situacaoCliente', t.valor, 'somar')}>
                  {t.rotulo} <span className="pop-nota">{t.valor}</span>
                </Op>
              ))}
            </Lista>
          )}
        </Caixa>
      </div>

      <div className="ftopo-dir">
        {dadosAte && <span>Dados até {fmtDia(dadosAte)}</span>}
        {incompleta && <span className="ftopo-ficticia" title={`Carga incompleta: ${incompleta.faltam.length === 1 ? 'falta' : 'faltam'} ${incompleta.faltam.join(', ')}. Fica fora da medição das ações e do resumo da carga.`}>
          Carga incompleta, {incompleta.faltam.length === 1 ? 'falta' : 'faltam'} {incompleta.faltam.join(', ').toLowerCase()}</span>}
        {ficticia && <span className="ftopo-ficticia" title="Dados gerados para demonstração, no layout das bases da Vivo.">Base fictícia</span>}
      </div>
    </div>
  )
}

function resumo(valores: string[] | undefined, nenhum: string, rotulo: (v: string) => string) {
  if (!valores?.length) return nenhum
  return valores.length === 1 ? rotulo(valores[0]) : `${valores.length} escolhidos`
}

/** Botao com o resumo e a caixa que abre por baixo. Fecha com Esc ou clique fora. */
function Caixa({ rotulo, resumo, ativo, desabilitada, larga, children }:
  { rotulo: string; resumo: string; ativo: boolean; desabilitada?: boolean; larga?: boolean; children: (fechar: () => void) => ReactNode }) {
  const [aberto, setAberto] = useState(false)
  const raiz = useRef<HTMLDivElement>(null)
  const botao = useRef<HTMLButtonElement>(null)
  const id = useId()

  useEffect(() => {
    if (!aberto) return
    const fora = (e: MouseEvent) => { if (!raiz.current?.contains(e.target as Node)) setAberto(false) }
    const tecla = (e: KeyboardEvent) => { if (e.key === 'Escape') { setAberto(false); botao.current?.focus() } }
    document.addEventListener('mousedown', fora)
    document.addEventListener('keydown', tecla)
    return () => { document.removeEventListener('mousedown', fora); document.removeEventListener('keydown', tecla) }
  }, [aberto])

  return (
    <div className={`ftopo-caixa${ativo ? ' on' : ''}${larga ? ' larga' : ''}`} ref={raiz}>
      <button ref={botao} className="ftopo-b" aria-expanded={aberto} aria-controls={id} aria-label={`${rotulo}: ${resumo}`}
              disabled={desabilitada} onClick={() => setAberto(a => !a)}>
        {resumo}
      </button>
      {aberto && <div className="pop" id={id} role="group" aria-label={rotulo}>{children(() => setAberto(false))}</div>}
    </div>
  )
}

function Lista({ vazio, limpar, children }: { vazio: boolean; limpar?: () => void; children: ReactNode }) {
  return (
    <>
      <div className="pop-lista">{vazio ? <div className="pop-vazio">Nenhuma opção na base carregada.</div> : children}</div>
      {limpar && <div className="pop-pe"><span /><button className="lnk" onClick={limpar}>Limpar</button></div>}
    </>
  )
}

function Op({ marcado, alternar, children }: { marcado: boolean; alternar: () => void; children: ReactNode }) {
  return (
    <button role="checkbox" aria-checked={marcado} className="pop-op" onClick={alternar}>
      <span className="caixa" aria-hidden="true" /><span>{children}</span>
    </button>
  )
}

/** Escolha mes a mes: de e ate, dentro dos meses da base. */
function Periodo({ meses, de, ate, aplicar }: { meses: string[]; de: string; ate: string; aplicar: (de: string, ate: string) => void }) {
  const [d, setD] = useState(de)
  const [a, setA] = useState(ate)
  const invertido = d > a
  return (
    <div className="pop-periodo">
      <label>De
        <select className="select" value={d} onChange={e => setD(e.target.value)} autoFocus>
          {meses.map(m => <option key={m} value={m}>{mes(m)}</option>)}
        </select>
      </label>
      <label>Até
        <select className="select" value={a} onChange={e => setA(e.target.value)}>
          {meses.map(m => <option key={m} value={m}>{mes(m)}</option>)}
        </select>
      </label>
      {invertido && <p className="pop-erro" role="alert">O mês inicial vem depois do final.</p>}
      <div className="pop-pe">
        <span>Mês da desconexão</span>
        <button className="btn btn-p" disabled={invertido} onClick={() => aplicar(d, a)}>Aplicar</button>
      </div>
    </div>
  )
}
