import { useState } from "react";
import type { ItemLinha } from "../tipos";
import { Markdown } from "./Markdown";

const LONGA = 2400;

/** Uma fala na linha do rito. A pessoa fala em texto de interface; o escritório responde em
 * documento — a mesma diferença que há entre o pedido e o artefato. */
export function Mensagem({ item, recolher }: { item: ItemLinha; recolher: boolean }) {
  const longa = item.autor === "escritorio" && recolher && item.texto.length > LONGA;
  const [aberta, setAberta] = useState(false);
  return (
    <article className={`mensagem mensagem-${item.autor}`}>
      <header className="mensagem-quem">
        <span>{item.autor === "escritorio" ? "Escritório" : item.nome || "Pessoa"}</span>
        <span className="mensagem-tipo">{ROTULO[item.tipo] ?? item.tipo}</span>
      </header>
      <div className={longa && !aberta ? "mensagem-corpo recolhida" : "mensagem-corpo"}>
        {item.autor === "escritorio" ? (
          <Markdown texto={item.texto} />
        ) : (
          <div className="fala">
            <Markdown texto={item.texto} />
          </div>
        )}
      </div>
      {longa && (
        <button type="button" className="botao-texto" onClick={() => setAberta(!aberta)}>
          {aberta ? "Recolher a resposta" : "Mostrar a resposta inteira"}
        </button>
      )}
    </article>
  );
}

const ROTULO: Record<string, string> = {
  pedido: "pedido",
  resposta: "resposta",
  decisao: "decisão",
  estimativa: "estimativa",
  confirmacao: "confirmação do rito",
};
