import { lista } from "../painel/Filtros";
import { numero } from "../util";

const SIMPLES = ["q", "pessoa", "papel", "tema", "motivador", "data", "de", "ate", "ont_min", "ont_max", "ordem", "pendencias"] as const;
const LISTAS = ["farol", "fase"] as const;

/** O endereço da tela vira a consulta da API: listas repetem o parâmetro; papel sem pessoa não vai. */
export function paraApi(b: URLSearchParams): string {
  const p = new URLSearchParams();
  for (const k of SIMPLES) {
    const v = b.get(k)?.trim();
    if (!v) continue;
    if (k === "papel" && !b.get("pessoa")?.trim()) continue;
    if (k === "ont_min" || k === "ont_max") {
      const n = numero(v);
      if (n !== null && Number.isFinite(n)) p.set(k, String(n));
      continue;
    }
    p.set(k, v);
  }
  for (const k of LISTAS) for (const v of lista(b.get(k))) p.append(k, v);
  return p.toString();
}
