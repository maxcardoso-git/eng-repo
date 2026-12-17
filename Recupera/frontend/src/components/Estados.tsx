import { Link } from 'react-router-dom'
import type { ReactNode } from 'react'

/** Estados obrigatorios de toda tela (docs/12, secao 3): carregando, vazio, sem base, erro. */

export function Carregando({ linhas = 3, rotulo = 'Carregando' }: { linhas?: number; rotulo?: string }) {
  return (
    <div className="esqueleto" aria-busy="true" aria-label={rotulo}>
      {Array.from({ length: linhas }, (_, i) => <span key={i} style={{ width: `${92 - i * 17}%` }} />)}
    </div>
  )
}

export function Vazio({ titulo = 'Nenhuma ordem neste recorte', texto = 'Tire um filtro ou escolha outro recorte.', acao }:
  { titulo?: string; texto?: string; acao?: ReactNode }) {
  return (
    <div className="estado">
      <span className="estado-marca" aria-hidden="true" />
      <div>
        <h3>{titulo}</h3>
        <p>{texto}</p>
        {acao}
      </div>
    </div>
  )
}

export function SemBase() {
  return (
    <div className="estado estado-grande">
      <span className="estado-marca" aria-hidden="true" />
      <div>
        <h3>Nenhuma base carregada</h3>
        <p>As análises aparecem depois que a base por ordem é carregada. Em Administração, carregue os arquivos da Vivo ou a base fictícia.</p>
        <Link className="btn" to="/administracao/carregar">Carregar base</Link>
      </div>
    </div>
  )
}

export function Erro({ mensagem, titulo = 'Não foi possível carregar' }: { mensagem: string; titulo?: string }) {
  return (
    <div className="estado estado-erro" role="alert">
      <span className="estado-marca" aria-hidden="true" />
      <div>
        <h3>{titulo}</h3>
        <p>{mensagem}</p>
      </div>
    </div>
  )
}

/** Bloco cinza no lugar da secao que entraria quando o campo chegar (CLAUDE.md, regra 4). */
export function Aguardando({ titulo, pergunta, texto }: { titulo: string; pergunta: string; texto: string }) {
  return (
    <div className="aguardando">
      <div className="aguardando-k">Aguardando definição <span>{pergunta}</span></div>
      <h3>{titulo}</h3>
      <p>{texto}</p>
    </div>
  )
}

/** Rodape de toda analise: campos da Vivo usados, regra em uma linha e fonte (CLAUDE.md, regra 6). */
export function Origem({ campos, regra, fonte }: { campos: string[]; regra?: string; fonte?: string }) {
  return (
    <dl className="origem">
      <div><dt>Campos</dt><dd>{campos.map(c => <code key={c}>{c}</code>)}</dd></div>
      {regra && <div><dt>Regra</dt><dd>{regra}</dd></div>}
      {fonte && <div><dt>Fonte</dt><dd><code>{fonte}</code></dd></div>}
    </dl>
  )
}

/** "De onde vem" (docs/15, secao 2): os campos de origem e a regra do calculo, fechados ate o clique. */
export function DeOndeVem({ campos, regra, fonte, rotulo = 'De onde vem' }: { campos: string[]; regra?: string; fonte?: string; rotulo?: string }) {
  return (
    <details className="de-onde">
      <summary>{rotulo}</summary>
      <Origem campos={campos} regra={regra} fonte={fonte} />
    </details>
  )
}
