import type { CSSProperties } from "react";

/** Enquanto a API responde: blocos com brilho no lugar do conteúdo, e o texto para leitor de tela. */
export function Esqueleto({ linhas = 3, rotulo }: { linhas?: number; rotulo: string }) {
  return (
    <div className="esqueleto" role="progressbar" aria-busy="true" aria-label={rotulo}>
      {Array.from({ length: linhas }, (_, i) => (
        <span key={i} className="esqueleto-linha" style={{ "--i": i } as CSSProperties} />
      ))}
    </div>
  );
}

/** A abertura do escritório: o peso balança até a sessão chegar. */
export function Abrindo({ texto }: { texto: string }) {
  return (
    <div className="abrindo" role="status">
      <svg className="abrindo-prumo" viewBox="0 0 24 40" aria-hidden="true">
        <path className="prumo-fio" d="M12 0v14" />
        <path className="prumo-peso" d="M7 14h10l-1 4-4 14-4-14z" />
      </svg>
      <p>{texto}</p>
    </div>
  );
}
