import { Check, LoaderCircle, RotateCcw, X, type LucideIcon } from "lucide-react";
import type { Evento } from "../tipos";

const FASE: Record<Evento["fase"], string> = {
  inicio: "começou",
  aceita: "pronto",
  recusada: "recusado pela validação — vai de novo",
  erro: "falhou",
};

const ICONE: Record<Evento["fase"], LucideIcon> = {
  inicio: LoaderCircle,
  aceita: Check,
  recusada: RotateCcw,
  erro: X,
};

/** O que o escritório está fazendo agora: cada chamada à IA, com o tempo e, se a validação
 * recusou, o motivo. */
export function Andamento({ eventos }: { eventos: Evento[] }) {
  const ultimos = eventos.slice(-8);
  return (
    <div className="andamento" role="status" aria-live="polite">
      <p className="andamento-titulo">O escritório está trabalhando nisto.</p>
      <div className="andamento-barra" aria-hidden="true" />
      {ultimos.length === 0 ? (
        <p className="andamento-vazio">Conferindo a entrada e catalogando as fontes…</p>
      ) : (
        <ol className="andamento-lista">
          {ultimos.map((e, i) => {
            const Icone = ICONE[e.fase];
            const ultimo = i === ultimos.length - 1;
            return (
              <li key={`${e.em}-${i}`} className={`evento evento-${e.fase}`}>
                <Icone
                  size={14}
                  strokeWidth={2.4}
                  className={e.fase === "inicio" && ultimo ? "evento-icone gira" : "evento-icone"}
                  aria-hidden="true"
                />
                <code>{e.no.replaceAll("_", " ")}</code>
                <span>
                  {FASE[e.fase]}
                  {e.tentativa > 1 ? ` (tentativa ${e.tentativa})` : ""}
                  {e.fase !== "inicio" ? ` · ${Math.round(e.segundos)} s` : ""}
                </span>
                {e.problemas.length > 0 && (
                  <ul className="evento-problemas">
                    {e.problemas.map((p) => (
                      <li key={p}>{p}</li>
                    ))}
                  </ul>
                )}
              </li>
            );
          })}
        </ol>
      )}
    </div>
  );
}
