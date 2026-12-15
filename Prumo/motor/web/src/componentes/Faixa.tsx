import type { LucideIcon } from "lucide-react";
import type { ReactNode } from "react";

/** O cabeçalho de cada tela: faixa noturna com a aurora da marca, de onde o trabalho começa. */
export function Faixa({
  sobrescrito,
  titulo,
  tese,
  icone: Icone,
  compacta = false,
  sobreposta = true,
  children,
}: {
  sobrescrito?: ReactNode;
  titulo: ReactNode;
  tese?: ReactNode;
  icone?: LucideIcon;
  compacta?: boolean;
  /** O primeiro cartão da tela sobe por cima da faixa; sem cartão no topo, a faixa fecha sozinha. */
  sobreposta?: boolean;
  children?: ReactNode;
}) {
  const classes = ["faixa", compacta && "faixa-compacta", !sobreposta && "faixa-solta"].filter(Boolean).join(" ");
  return (
    <header className={classes}>
      <div className="faixa-aurora" aria-hidden="true" />
      <div className="faixa-dentro">
        {sobrescrito ? (
          <p className="faixa-sobrescrito">
            {Icone ? <Icone size={15} strokeWidth={2.2} aria-hidden="true" /> : null}
            <span>{sobrescrito}</span>
          </p>
        ) : null}
        <h1 className="faixa-titulo">{titulo}</h1>
        {tese ? <p className="faixa-tese">{tese}</p> : null}
        {children ? <div className="faixa-extra">{children}</div> : null}
      </div>
    </header>
  );
}
