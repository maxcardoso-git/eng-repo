import { ChevronDown } from "lucide-react";

/** "a,b,c" do endereço → ["a", "b", "c"]; vazio → []. */
export function lista(v: string | null): string[] {
  return v ? v.split(",").filter(Boolean) : [];
}

/** Escolha múltipla num popover (projetos, no painel). */
export function Escolha({ rotulo, opcoes, marcados, aoMudar }: { rotulo: string; opcoes: { valor: string; rotulo: string }[]; marcados: string[]; aoMudar: (v: string[]) => void }) {
  return (
    <details className="filtro-escolha">
      <summary>
        {rotulo}
        {marcados.length > 0 && <span className="filtro-contagem">{marcados.length}</span>}
        <ChevronDown size={14} aria-hidden="true" />
      </summary>
      <div className="filtro-opcoes" role="group" aria-label={rotulo}>
        {opcoes.length === 0 && <p className="vazio">Nada para escolher.</p>}
        {opcoes.map((o) => (
          <label key={o.valor} className="filtro-opcao">
            <input
              type="checkbox"
              checked={marcados.includes(o.valor)}
              onChange={(e) => aoMudar(e.target.checked ? [...marcados, o.valor] : marcados.filter((x) => x !== o.valor))}
            />
            <span>{o.rotulo}</span>
          </label>
        ))}
      </div>
    </details>
  );
}

/** Fichas liga-desliga, cada uma um valor (farol, fase, pendências). */
export function Fichas<T extends string>({ rotulo, opcoes, marcados, aoMudar, icone }: { rotulo: string; opcoes: { valor: T; rotulo: string }[]; marcados: T[]; aoMudar: (v: T[]) => void; icone?: (v: T) => React.ReactNode }) {
  return (
    <div className="fichas" role="group" aria-label={rotulo}>
      <span className="fichas-rotulo">{rotulo}</span>
      {opcoes.map((o) => {
        const ligado = marcados.includes(o.valor);
        return (
          <button
            key={o.valor}
            type="button"
            className={`ficha${ligado ? " ficha-ligada" : ""}`}
            aria-pressed={ligado}
            onClick={() => aoMudar(ligado ? marcados.filter((x) => x !== o.valor) : [...marcados, o.valor])}
          >
            {icone?.(o.valor)}
            {o.rotulo}
          </button>
        );
      })}
    </div>
  );
}

