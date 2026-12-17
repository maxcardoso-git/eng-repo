import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { Cabecalho } from '../components/Cabecalho'
import { useFiltros } from '../hooks/useFiltros'

/** Rota prevista (docs/12, secao 4) ainda sem tela. Diz o que vai entrar e mantem os filtros para o retorno. */
export function EmConstrucao({ sobre, nome, texto, tela, doc = 'docs/12-especificacao-tela-a-tela.md', trilha }:
  { sobre?: string; nome: string; texto: string; tela: string; doc?: string; trilha?: ReactNode }) {
  const { query } = useFiltros()
  return (
    <>
      <Cabecalho sobre={sobre} trilha={trilha} titulo={nome} texto={texto} />
      <div className="construcao">
        <div className="construcao-regua" aria-hidden="true">
          {Array.from({ length: 26 }, (_, i) => <i key={i} style={{ height: i % 6 === 0 ? 34 : 14 }} />)}
        </div>
        <div>
          <span className="etiqueta etiqueta-g">Em construção</span>
          <p className="sub" style={{ marginTop: 12 }}>Esta tela ainda não foi construída. Especificação: <code>{doc}</code>, {tela}.</p>
        </div>
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
          <Link className="btn btn-o" to={`/${query ? `?${query}` : ''}`}>Visão geral</Link>
        </div>
      </div>
    </>
  )
}

export function NaoEncontrada() {
  return (
    <>
      <Cabecalho sobre="Endereço" titulo="Esta página não existe" texto="O endereço pode ter mudado. Volte à visão geral e siga pelo menu do topo." />
      <div className="construcao"><div><Link className="btn" to="/">Visão geral</Link></div></div>
    </>
  )
}
