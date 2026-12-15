import { OctagonAlert } from "lucide-react";

/** O que impediu a ação, dito pelo motor. Sem desculpas, com o que corrigir. */
export function Problemas({ titulo, itens }: { titulo: string; itens: string[] }) {
  if (!itens.length && !titulo) return null;
  return (
    <div className="problemas" role="alert">
      <OctagonAlert size={18} className="problemas-icone" aria-hidden="true" />
      <div>
        <p>{itens.length ? `${titulo}:` : titulo}</p>
        {itens.length > 0 && (
          <ul>
            {itens.map((p) => (
              <li key={p}>{p}</li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
