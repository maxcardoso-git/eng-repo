import { useEffect, useId, useMemo, useRef, useState } from 'react'
import { CHAVES_DO_TOPO, ROTULOS, rotuloValor, useFiltros, type Chave } from '../hooks/useFiltros'

export type OpcoesFiltro = Partial<Record<Chave, string[]>>

/** O periodo do topo (de, ate) substitui a safra: a caixa de safra sai; um valor que venha pela URL continua como chip. */
const SO_NO_TOPO: Chave[] = [...CHAVES_DO_TOPO, 'safra']

/**
 * Recorte adicional da tela, abaixo da barra de filtros do topo (docs/15, secao 3.2), que ja filtra periodo, regiao,
 * parceiro e tipo. Uma caixa por chave que a tela oferece, com escolha multipla; chips do que esta aplicado aqui;
 * "Limpar" (so as chaves desta barra). Cada escolha chama setFiltro e vai para a URL (CLAUDE.md, regra 3).
 * Chaves em `unicos` (grupo, periodo) aceitam um valor so: escolher outro troca o anterior, porque a API le um valor so
 * e nenhum filtro pode ficar ignorado em silencio.
 */
export function BarraFiltros({ chaves: pedidas, opcoes, dica, unicos = ['grupo', 'periodo'] }:
  { chaves: Chave[]; opcoes: OpcoesFiltro; dica?: string; unicos?: Chave[] }) {
  const { filtros, setFiltro, removerFiltro, limpar: limparChaves, ativos: todos } = useFiltros()
  const chaves = pedidas.filter(c => !SO_NO_TOPO.includes(c))
  const ativos = todos.filter(a => !CHAVES_DO_TOPO.includes(a.chave))
  const limpar = () => limparChaves([...new Set(ativos.map(a => a.chave))])
  if (chaves.length === 0 && ativos.length === 0) return dica ? <p className="dica">{dica}</p> : null
  return (
    <>
      <div className="filtros" role="region" aria-label="Recorte desta tela">
        <span className="filtros-rot">Recorte</span>
        {chaves.map(c => (
          <Seletor key={c} chave={c} opcoes={opcoes[c] ?? []} marcados={filtros[c] ?? []}
                   alternar={v => setFiltro(c, v, unicos.includes(c) ? 'trocar' : 'somar')} limpar={() => removerFiltro(c)} />
        ))}
        <div className="chips" aria-live="polite">
          {ativos.length === 0 && <span className="chips-vazio">Sem recorte além da barra do topo</span>}
          {ativos.map(a => (
            <button key={`${a.chave}:${a.valor}`} className="chip" onClick={() => removerFiltro(a.chave, a.valor)}
                    aria-label={`Remover filtro ${ROTULOS[a.chave]}: ${rotuloValor(a.chave, a.valor)}`}>
              <i>{ROTULOS[a.chave]}</i>{rotuloValor(a.chave, a.valor)}<b aria-hidden="true">×</b>
            </button>
          ))}
          {ativos.length > 0 && <button className="lnk" onClick={limpar}>Limpar</button>}
        </div>
      </div>
      {dica && <p className="dica">{dica}</p>}
    </>
  )
}

function Seletor({ chave, opcoes, marcados, alternar, limpar }:
  { chave: Chave; opcoes: string[]; marcados: string[]; alternar: (v: string) => void; limpar: () => void }) {
  const [aberto, setAberto] = useState(false)
  const [busca, setBusca] = useState('')
  const raiz = useRef<HTMLDivElement>(null)
  const botao = useRef<HTMLButtonElement>(null)
  const id = useId()
  const rotulo = ROTULOS[chave]

  // Valor que veio pela URL e nao esta nas opcoes do recorte continua visivel e removivel.
  const todos = useMemo(() => [...marcados.filter(m => !opcoes.includes(m)), ...opcoes], [marcados, opcoes])
  const lista = useMemo(() => {
    const b = busca.trim().toLocaleLowerCase('pt-BR')
    return b ? todos.filter(o => rotuloValor(chave, o).toLocaleLowerCase('pt-BR').includes(b)) : todos
  }, [todos, busca, chave])

  useEffect(() => {
    if (!aberto) { setBusca(''); return }
    const fora = (e: MouseEvent) => { if (!raiz.current?.contains(e.target as Node)) setAberto(false) }
    const tecla = (e: KeyboardEvent) => { if (e.key === 'Escape') { setAberto(false); botao.current?.focus() } }
    document.addEventListener('mousedown', fora)
    document.addEventListener('keydown', tecla)
    return () => { document.removeEventListener('mousedown', fora); document.removeEventListener('keydown', tecla) }
  }, [aberto])

  const resumo = marcados.length === 0 ? 'Todos' : marcados.length === 1 ? rotuloValor(chave, marcados[0]) : `${marcados.length} escolhidos`

  return (
    <div className={`seletor${marcados.length ? ' on' : ''}`} ref={raiz}>
      <button ref={botao} className="seletor-b" aria-expanded={aberto} aria-controls={id} onClick={() => setAberto(a => !a)}
              disabled={todos.length === 0}>
        <span className="seletor-l">{rotulo}</span>
        <span className="seletor-v">{resumo}</span>
      </button>
      {aberto && (
        <div className="pop" id={id} role="group" aria-label={rotulo}>
          {todos.length > 8 && (
            <input className="pop-busca" autoFocus value={busca} onChange={e => setBusca(e.target.value)}
                   placeholder={`Buscar ${rotulo.toLocaleLowerCase('pt-BR')}`} aria-label={`Buscar ${rotulo}`} />
          )}
          <div className="pop-lista">
            {lista.length === 0 && <div className="pop-vazio">Nada encontrado.</div>}
            {lista.map((o, i) => (
              <button key={o} role="checkbox" aria-checked={marcados.includes(o)} className="pop-op" onClick={() => alternar(o)}
                      autoFocus={todos.length <= 8 && i === 0}>
                <span className="caixa" aria-hidden="true" /><span>{rotuloValor(chave, o)}</span>
              </button>
            ))}
          </div>
          <div className="pop-pe">
            <span>{marcados.length ? `${marcados.length} de ${todos.length}` : `${todos.length} opções`}</span>
            {marcados.length > 0 && <button className="lnk" onClick={limpar}>Limpar {rotulo.toLocaleLowerCase('pt-BR')}</button>}
          </div>
        </div>
      )}
    </div>
  )
}
