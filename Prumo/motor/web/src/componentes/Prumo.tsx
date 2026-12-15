import type { EstadoRito } from "../tipos";

/** O peso do prumo no fim do fio. Balança enquanto o escritório trabalha, assenta onde alguém
 * decide, e vira um nó quando a decisão está registrada. */
export function Prumo({ estado }: { estado: EstadoRito | "lendo" }) {
  if (estado === "concluido" || estado === "encerrado") {
    return (
      <svg className="prumo prumo-fim" viewBox="0 0 24 16" aria-hidden="true">
        <path d="M2 4h20" />
        <path d="M12 0v4" />
      </svg>
    );
  }
  return (
    <svg className={`prumo prumo-${estado}`} viewBox="0 0 24 40" aria-hidden="true">
      <path className="prumo-fio" d="M12 0v14" />
      <path className="prumo-peso" d="M7 14h10l-1 4-4 14-4-14z" />
      <path className="prumo-brilho" d="M10 17l2 9" />
    </svg>
  );
}
