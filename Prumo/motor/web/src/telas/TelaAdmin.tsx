import "@xyflow/react/dist/style.css";
import "../admin/admin.css";
import { useQuery } from "@tanstack/react-query";
import { Background, BackgroundVariant, Controls, ReactFlow, ReactFlowProvider, type EdgeTypes, type NodeTypes } from "@xyflow/react";
import { CircleCheck, GitBranch, GitPullRequestArrow, Radar, Workflow, X } from "lucide-react";
import { useMemo, useState } from "react";
import { useSearchParams } from "react-router";
import { api } from "../api";
import { dispor } from "../admin/disposicao";
import { EditorProposta } from "../admin/EditorProposta";
import { ArestaLaco, ArestaRota, NoMarco, NoPasso } from "../admin/Nos";
import { PainelPasso } from "../admin/PainelPasso";
import { Propostas } from "../admin/Propostas";
import { Esqueleto } from "../componentes/Carregando";
import { Faixa } from "../componentes/Faixa";
import { Problemas } from "../componentes/Problemas";
import { SeloEstado } from "../componentes/RitoFio";
import { usePode } from "../contexto";
import type { PropostaMetodo, TipoRito } from "../tipos";
import { NOME_DO_RITO, quando } from "../util";

const TIPOS_DE_NO: NodeTypes = { passo: NoPasso, marco: NoMarco };
const TIPOS_DE_ARESTA: EdgeTypes = { laco: ArestaLaco, rota: ArestaRota };

/** Admin do método: o grafo de cada rito como ele roda, o caminho de um rito real e as propostas
 * de mudança no que os passos de IA leem. */
export default function TelaAdmin() {
  const pode = usePode("administrar");
  const [busca, setBusca] = useSearchParams();
  const aba = busca.get("aba") === "propostas" ? "propostas" : "grafos";
  const pedido = busca.get("rito");
  const tipo: TipoRito = pedido === "entrada" || pedido === "controle" || pedido === "encerramento" ? pedido : "pedido";
  const acompanhar = busca.get("acompanhar") ?? "";
  const [selecionado, setSelecionado] = useState<string | null>(null);
  const [editando, setEditando] = useState<string | null>(null);
  const [criada, setCriada] = useState<PropostaMetodo | null>(null);

  const grafo = useQuery({ queryKey: ["admin", "grafo", tipo], queryFn: () => api.admin.grafo(tipo), enabled: pode, staleTime: Infinity });
  const metodo = useQuery({ queryKey: ["admin", "metodo"], queryFn: api.admin.metodo, enabled: pode });
  const propostas = useQuery({ queryKey: ["admin", "propostas"], queryFn: api.admin.propostas, enabled: pode });
  const ritos = useQuery({ queryKey: ["ritos"], queryFn: () => api.ritos(), enabled: pode });
  const caminho = useQuery({
    queryKey: ["admin", "caminho", acompanhar],
    queryFn: () => api.admin.caminho(acompanhar),
    enabled: pode && !!acompanhar,
    refetchInterval: (q) => (q.state.data?.estado === "executando" ? 2000 : false),
  });

  const desenho = useMemo(() => {
    if (!grafo.data) return null;
    const d = dispor(grafo.data, caminho.data?.tipo === tipo ? caminho.data : null);
    return { ...d, nos: d.nos.map((n) => ({ ...n, selected: n.id === selecionado })) };
  }, [grafo.data, caminho.data, tipo, selecionado]);

  function mudar(params: Record<string, string | null>) {
    const nova = new URLSearchParams(busca);
    for (const [k, v] of Object.entries(params)) {
      if (v) nova.set(k, v);
      else nova.delete(k);
    }
    setBusca(nova, { replace: true });
  }

  if (!pode)
    return (
      <div className="pagina">
        <Faixa sobrescrito="Admin do método" icone={Workflow} titulo="Grafos dos ritos" />
        <div className="pagina-corpo sobe">
          <p className="aviso">O admin do método pede o escopo administrar.</p>
        </div>
      </div>
    );

  const abertas = propostas.data?.filter((p) => p.estado === "aberta").length ?? 0;
  const ritosDoTipo = (ritos.data ?? []).filter((r) => r.tipo === tipo).slice().reverse();
  const passo = grafo.data?.nos.find((n) => n.id === selecionado) ?? null;

  return (
    <div className="pagina">
      <Faixa
        sobrescrito="Admin do método"
        icone={Workflow}
        titulo="Grafos dos ritos"
        tese="O fluxo é código e se vê aqui como roda. O que cada passo de IA lê — o protocolo do agente, a Constituição, os limiares — muda por proposta, revisada por outra pessoa."
      >
        <div className="abas" role="tablist" aria-label="Admin do método">
          <button type="button" role="tab" aria-selected={aba === "grafos"} className="aba" onClick={() => mudar({ aba: null })}>
            <Workflow size={16} aria-hidden="true" />
            Grafos
          </button>
          <button type="button" role="tab" aria-selected={aba === "propostas"} className="aba" onClick={() => mudar({ aba: "propostas" })}>
            <GitPullRequestArrow size={16} aria-hidden="true" />
            Propostas
            {abertas > 0 && <span className="aba-contagem">{abertas}</span>}
          </button>
        </div>
      </Faixa>

      <div className="pagina-corpo pagina-larga sobe">
        {criada && (
          <p className="nota nota-sucesso" role="status">
            <CircleCheck size={16} aria-hidden="true" />
            <span>
              Proposta #{criada.id} enviada para <code>{criada.arquivo}</code>. Ela não vale até outra pessoa aprovar.{" "}
              <button type="button" className="botao-texto" onClick={() => mudar({ aba: "propostas" })}>
                Ver as propostas
              </button>
            </span>
            <button type="button" className="botao-icone botao-icone-pequeno" onClick={() => setCriada(null)} aria-label="Fechar o aviso">
              <X size={14} aria-hidden="true" />
            </button>
          </p>
        )}

        {aba === "grafos" ? (
          <section className="admin-mesa" aria-label="Grafo do rito">
            <div className="admin-barra">
              <div className="segmentado" role="radiogroup" aria-label="Rito">
                {(["entrada", "pedido", "controle", "encerramento"] as TipoRito[]).map((t) => (
                  <button
                    key={t}
                    type="button"
                    role="radio"
                    aria-checked={tipo === t}
                    className="segmento"
                    onClick={() => {
                      setSelecionado(null);
                      mudar({ rito: t === "pedido" ? null : t, acompanhar: null });
                    }}
                  >
                    {NOME_DO_RITO[t]}
                  </button>
                ))}
              </div>
              <label className="acompanhar">
                <Radar size={16} aria-hidden="true" />
                <span className="sr-only">Acompanhar um rito real</span>
                <select value={acompanhar} onChange={(e) => mudar({ acompanhar: e.target.value || null })}>
                  <option value="">Só o grafo — acompanhar um rito real…</option>
                  {ritosDoTipo.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.projeto} · {r.criado_por} · {quando(r.criado_em)}
                    </option>
                  ))}
                </select>
              </label>
              {caminho.data && caminho.data.tipo === tipo && (
                <span className="acompanhando">
                  <SeloEstado estado={caminho.data.estado} />
                  <button type="button" className="botao-icone botao-icone-pequeno" onClick={() => mudar({ acompanhar: null })} aria-label="Parar de acompanhar">
                    <X size={14} aria-hidden="true" />
                  </button>
                </span>
              )}
              <span className="admin-publicacao" title="Para onde vão as propostas aprovadas">
                <GitBranch size={14} aria-hidden="true" />
                {metodo.data?.publicacao === "git" ? "aprovadas viram ramo no git" : "aprovadas ficam como patch"}
              </span>
            </div>
            <div className="admin-corpo">
              <div className="canvas">
                {grafo.isError ? (
                  <Problemas titulo={grafo.error.message} itens={[]} />
                ) : !desenho ? (
                  <Esqueleto rotulo="Desenhando o grafo" linhas={6} />
                ) : (
                  <ReactFlowProvider>
                    <ReactFlow
                      key={tipo}
                      nodes={desenho.nos}
                      edges={desenho.arestas}
                      nodeTypes={TIPOS_DE_NO}
                      edgeTypes={TIPOS_DE_ARESTA}
                      // o rito é uma cadeia longa: abre legível nos primeiros passos e rola como um
                      // documento (a roda desloca; pinça ou Ctrl+roda dá zoom)
                      fitView
                      fitViewOptions={{ nodes: desenho.nos.slice(0, 5).map((n) => ({ id: n.id })), padding: 0.25, minZoom: 0.7, maxZoom: 1 }}
                      panOnScroll
                      zoomOnScroll={false}
                      minZoom={0.3}
                      maxZoom={1.6}
                      nodesDraggable={false}
                      nodesConnectable={false}
                      onNodeClick={(_, n) => setSelecionado(n.id)}
                      onPaneClick={() => setSelecionado(null)}
                      aria-label={`Grafo: ${grafo.data?.nome ?? ""}`}
                    >
                      <Background variant={BackgroundVariant.Dots} gap={22} size={1.4} />
                      <Controls showInteractive={false} position="bottom-left" />
                    </ReactFlow>
                  </ReactFlowProvider>
                )}
              </div>
              <PainelPasso
                passo={passo}
                caminho={caminho.data?.tipo === tipo ? caminho.data : null}
                metodo={metodo.data}
                aoFechar={() => setSelecionado(null)}
                aoPropor={setEditando}
              />
            </div>
          </section>
        ) : (
          <section className="admin-propostas" aria-label="Propostas de mudança no método">
            <Propostas metodo={metodo.data} />
          </section>
        )}
      </div>

      {editando && (
        <EditorProposta
          arquivo={editando}
          aoFechar={() => setEditando(null)}
          aoCriar={(p) => {
            setEditando(null);
            setCriada(p);
          }}
        />
      )}
    </div>
  );
}
