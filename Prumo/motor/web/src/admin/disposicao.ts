import dagre from "@dagrejs/dagre";
import { MarkerType, type Edge, type Node } from "@xyflow/react";
import type { CaminhoDoRito, GrafoDoRito, Passo } from "../tipos";

export type SituacaoDoPasso = "visitado" | "atual" | "fora" | null;

export interface DadosDoPasso extends Record<string, unknown> {
  passo: Passo;
  situacao: SituacaoDoPasso;
  visitas: number;
  segundos: number | null;
  tentativas: number | null;
}

export type NoDoPasso = Node<DadosDoPasso, "passo" | "marco">;

const LARGURA = 236;
const ALTURA = 76;
const MARCO = 44;

/** Situação de cada passo num rito real: passou por ele, está nele agora, ou ainda não chegou. */
export function situacoes(caminho: CaminhoDoRito | null): Map<string, { situacao: SituacaoDoPasso; visitas: number; segundos: number | null }> {
  const m = new Map<string, { situacao: SituacaoDoPasso; visitas: number; segundos: number | null }>();
  if (!caminho) return m;
  for (const v of caminho.visitas) {
    const atual = m.get(v.no);
    m.set(v.no, {
      situacao: "visitado",
      visitas: (atual?.visitas ?? 0) + 1,
      segundos: v.segundos === null ? (atual?.segundos ?? null) : (atual?.segundos ?? 0) + v.segundos,
    });
  }
  for (const no of caminho.atual) {
    const atual = m.get(no);
    m.set(no, { situacao: "atual", visitas: atual?.visitas ?? 0, segundos: atual?.segundos ?? null });
  }
  return m;
}

/** Nós e arestas do React Flow, dispostos pelo dagre de cima para baixo. O laço de um passo nele
 * mesmo (pergunta refeita) não entra na disposição: é desenhado à parte, ao lado do passo. */
export function dispor(grafo: GrafoDoRito, caminho: CaminhoDoRito | null = null): { nos: NoDoPasso[]; arestas: Edge[] } {
  const g = new dagre.graphlib.Graph();
  g.setGraph({ rankdir: "TB", nodesep: 44, ranksep: 54, marginx: 16, marginy: 16 });
  g.setDefaultEdgeLabel(() => ({}));
  for (const n of grafo.nos) {
    const marco = n.tipo === "inicio" || n.tipo === "fim";
    g.setNode(n.id, { width: marco ? MARCO : LARGURA, height: marco ? MARCO : ALTURA });
  }
  for (const a of grafo.arestas) if (a.origem !== a.destino) g.setEdge(a.origem, a.destino);
  dagre.layout(g);

  const sit = situacoes(caminho);
  const nos: NoDoPasso[] = grafo.nos.map((n) => {
    const p = g.node(n.id);
    const marco = n.tipo === "inicio" || n.tipo === "fim";
    const largura = marco ? MARCO : LARGURA;
    const altura = marco ? MARCO : ALTURA;
    const s = sit.get(n.id);
    const chamada = caminho?.chamadas[n.id];
    return {
      id: n.id,
      type: marco ? "marco" : "passo",
      position: { x: p.x - largura / 2, y: p.y - altura / 2 },
      data: {
        passo: n,
        situacao: caminho ? (s?.situacao ?? "fora") : null,
        visitas: s?.visitas ?? 0,
        segundos: s?.segundos ?? null,
        tentativas: chamada ? chamada.tentativas : null,
      },
      draggable: false,
    };
  });

  const visitados = new Set(caminho?.visitas.map((v) => v.no) ?? []);
  const arestas: Edge[] = grafo.arestas.map((a) => {
    const percorrida = caminho ? visitados.has(a.origem) && (visitados.has(a.destino) || caminho.atual.includes(a.destino) || a.destino === "__end__") : false;
    const laco = a.origem === a.destino;
    // o trajeto que o dagre calculou desviando dos passos (sem as pontas, que ficam nas alças)
    const pontos = laco ? [] : ((g.edge(a.origem, a.destino)?.points ?? []) as { x: number; y: number }[]).slice(1, -1).map((pt) => ({ x: pt.x, y: pt.y }));
    return {
      id: `${a.origem}->${a.destino}`,
      source: a.origem,
      target: a.destino,
      type: laco ? "laco" : "rota",
      className: ["ligacao", a.condicional ? "ligacao-condicional" : "", percorrida ? "ligacao-percorrida" : "", caminho && !percorrida ? "ligacao-fora" : ""].filter(Boolean).join(" "),
      markerEnd: { type: MarkerType.ArrowClosed, width: 16, height: 16, color: percorrida ? "#c5188b" : "#a3abbb" },
      data: { condicional: a.condicional, pontos },
      label: laco ? "repete" : undefined,
    };
  });
  return { nos, arestas };
}

/** "18 s", "2 min", "3 h 05" — a duração de um passo, ou a espera por alguém. */
export function duracao(segundos: number | null): string {
  if (segundos === null) return "";
  if (segundos < 60) return `${Math.max(0, Math.round(segundos))} s`;
  const min = Math.round(segundos / 60);
  if (min < 60) return `${min} min`;
  const h = Math.floor(min / 60);
  return `${h} h ${String(min % 60).padStart(2, "0")}`;
}
