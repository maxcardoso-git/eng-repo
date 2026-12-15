import type { ReactNode } from 'react'

/** Cabecalho de pagina: sobretitulo, titulo, texto curto e, a direita, metadados ou acoes. Fecha com o filete de tinta. */
export function Cabecalho({ sobre, titulo, texto, trilha, children }:
  { sobre?: ReactNode; titulo: ReactNode; texto?: ReactNode; trilha?: ReactNode; children?: ReactNode }) {
  return (
    <header className="cab">
      <div className="cab-texto">
        {trilha && <nav className="trilha" aria-label="Você está em">{trilha}</nav>}
        {sobre && <div className="sobre">{sobre}</div>}
        <h1>{titulo}</h1>
        {texto && <p className="lead">{texto}</p>}
      </div>
      {children && <div className="cab-dir">{children}</div>}
    </header>
  )
}
