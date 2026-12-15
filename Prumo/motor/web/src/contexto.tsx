import { createContext, useContext } from "react";
import type { ConfigWeb, Escopo, Eu } from "./tipos";

export interface Sessao {
  eu: Eu;
  config: ConfigWeb;
  sair: () => void;
}

export const ContextoSessao = createContext<Sessao | null>(null);

export function useSessao(): Sessao {
  const s = useContext(ContextoSessao);
  if (!s) throw new Error("fora da sessão");
  return s;
}

export function usePode(escopo: Escopo): boolean {
  return useSessao().eu.escopos.includes(escopo);
}
