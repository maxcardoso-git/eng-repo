import { Link } from 'react-router-dom'
import { Cabecalho } from '../components/Cabecalho'
import { useFiltros } from '../hooks/useFiltros'

/** Rota prevista (docs/12, secao 4) ainda sem tela. Diz o que vai entrar e mantem os filtros para o retorno. */
export function EmConstrucao({ sobre, nome, texto, tela }: { sobre: string; nome: string; texto: string; tela: string }) {
  const { query } = useFiltros()
  return (
    <>
      <Cabecalho sobre={sobre} titulo={nome} texto={texto} />
      <div className="construcao">
        <div className="construcao-regua" aria-hidden="true">
          {Array.from({ length: 26 }, (_, i) => <i key={i} style={{ height: i % 6 === 0 ? 34 : 14 }} />)}
        </div>
        <div>
          <span className="etiqueta etiqueta-g">Em construção</span>
          <p className="sub" style={{ marginTop: 12 }}>Esta tela ainda não foi construída. Especificação: <code>docs/12-especificacao-tela-a-tela.md</code>, {tela}.</p>
        </div>
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
          <Link className="btn btn-o" to="/">Voltar ao início</Link>
          <Link className="btn btn-o" to={`/f1${query ? `?${query}` : ''}`}>Painel da Frente 1</Link>
        </div>
      </div>
    </>
  )
}

export function NaoEncontrada() {
  return (
    <>
      <Cabecalho sobre="Endereço" titulo="Esta página não existe" texto="O endereço pode ter mudado. Volte ao início e siga pela navegação do topo." />
      <div className="construcao"><div><Link className="btn" to="/">Voltar ao início</Link></div></div>
    </>
  )
}
