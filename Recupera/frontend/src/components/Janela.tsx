import { useEffect, useId, useRef, type ReactNode } from 'react'
import { createPortal } from 'react-dom'

const FOCAVEIS = 'button:not([disabled]), [href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'

/**
 * Janela sobre a tela (ou gaveta lateral com `gaveta`). Esc fecha, clique fora fecha, o foco fica dentro enquanto esta
 * aberta e volta para quem abriu ao fechar.
 */
export function Janela({ titulo, sub, aoFechar, pe, larga, gaveta, children }:
  { titulo: ReactNode; sub?: ReactNode; aoFechar: () => void; pe?: ReactNode; larga?: boolean; gaveta?: boolean; children: ReactNode }) {
  const caixa = useRef<HTMLDivElement>(null)
  const fechar = useRef(aoFechar)
  fechar.current = aoFechar
  const idTitulo = useId()

  useEffect(() => {
    const antes = document.activeElement as HTMLElement | null
    const el = caixa.current
    const primeiro = el?.querySelector<HTMLElement>('input:not([disabled]), [data-foco]') ?? el?.querySelector<HTMLElement>(FOCAVEIS)
    primeiro?.focus()
    const tecla = (e: KeyboardEvent) => {
      if (e.key === 'Escape') { e.stopPropagation(); fechar.current() }
      if (e.key === 'Tab' && el) {
        const f = Array.from(el.querySelectorAll<HTMLElement>(FOCAVEIS))
        if (!f.length) return
        const [p, u] = [f[0], f[f.length - 1]]
        if (e.shiftKey && document.activeElement === p) { e.preventDefault(); u.focus() }
        else if (!e.shiftKey && document.activeElement === u) { e.preventDefault(); p.focus() }
      }
    }
    document.addEventListener('keydown', tecla)
    const rolagem = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => {
      document.removeEventListener('keydown', tecla)
      document.body.style.overflow = rolagem
      antes?.focus?.()
    }
  }, [])

  return createPortal(
    <div className={`fundo${gaveta ? ' fundo-gaveta' : ''}`} onMouseDown={e => { if (e.target === e.currentTarget) fechar.current() }}>
      <div ref={caixa} className={`janela${larga ? ' janela-larga' : ''}${gaveta ? ' gaveta' : ''}`} role="dialog" aria-modal="true" aria-labelledby={idTitulo}>
        <div className="janela-cab">
          <div><h2 id={idTitulo}>{titulo}</h2>{sub && <p>{sub}</p>}</div>
          <button className="fechar" onClick={() => fechar.current()} aria-label="Fechar">×</button>
        </div>
        <div className="janela-corpo">{children}</div>
        {pe && <div className="janela-pe">{pe}</div>}
      </div>
    </div>,
    document.body,
  )
}
