import { BaseEdge, EdgeLabelRenderer, Handle, Position, type EdgeProps, type NodeProps } from "@xyflow/react";
import { CircleCheck, Code2, Flag, Hand, Play, Sparkles } from "lucide-react";
import { duracao, type NoDoPasso } from "./disposicao";

// Os nós do motor têm nome sem acento (são identificadores); para ler, as palavras voltam a tê-lo.
const ACENTOS: Record<string, string> = {
  decisao: "decisão",
  analise: "análise",
  portao: "portão",
  evidencias: "evidências",
  catalogo: "catálogo",
}

/** "registrar_decisao" → "Registrar decisão". */
export function nomeDoPasso(id: string): string {
  const t = id
    .split("_")
    .map((p) => ACENTOS[p] ?? p)
    .join(" ");
  return t.charAt(0).toUpperCase() + t.slice(1);
}

export const ROTULO_DO_TIPO = { ia: "IA", pausa: "espera alguém", codigo: "regra em código" } as const;

/** Um passo do rito: a cor diz o tipo (IA, pausa, código); no rito acompanhado, a situação. */
export function NoPasso({ data, selected }: NodeProps<NoDoPasso>) {
  const { passo, situacao, visitas, segundos, tentativas } = data;
  const Icone = passo.tipo === "ia" ? Sparkles : passo.tipo === "pausa" ? Hand : Code2;
  const classes = ["passo", `passo-${passo.tipo}`, situacao ? `passo-${situacao}` : "", selected ? "passo-selecionado" : ""];
  return (
    <div className={classes.filter(Boolean).join(" ")}>
      <Handle type="target" position={Position.Top} className="passo-alca" />
      <div className="passo-cabeca">
        <span className="passo-icone" aria-hidden="true">
          <Icone size={14} strokeWidth={2.3} />
        </span>
        <span className="passo-nome">{nomeDoPasso(passo.id)}</span>
        {situacao === "visitado" && <CircleCheck size={16} className="passo-feito" aria-label="já passou" />}
        {situacao === "atual" && <span className="passo-agora">agora</span>}
      </div>
      <div className="passo-rodape">
        {passo.tipo === "ia" ? (
          (passo.agentes ?? []).map((a) => (
            <span key={a} className="passo-agente">
              {a.replace("prumo-", "")}
            </span>
          ))
        ) : (
          <span className="passo-tipo">{ROTULO_DO_TIPO[passo.tipo as "pausa" | "codigo"]}</span>
        )}
        {situacao && segundos !== null && (
          <span className="passo-tempo">
            {duracao(segundos)}
            {visitas > 1 ? ` · ${visitas}×` : ""}
            {tentativas && tentativas > 1 ? ` · ${tentativas} tentativas` : ""}
          </span>
        )}
      </div>
      <Handle type="source" position={Position.Bottom} className="passo-alca" />
    </div>
  );
}

/** Começo e fim do rito. */
export function NoMarco({ data }: NodeProps<NoDoPasso>) {
  const inicio = data.passo.tipo === "inicio";
  return (
    <div className={`marco-rito ${inicio ? "marco-inicio" : "marco-fim"}`} title={inicio ? "início" : "fim"}>
      {inicio ? <Handle type="source" position={Position.Bottom} className="passo-alca" /> : <Handle type="target" position={Position.Top} className="passo-alca" />}
      {inicio ? <Play size={15} aria-label="início" /> : <Flag size={15} aria-label="fim" />}
    </div>
  );
}

/** Ligação que segue o trajeto do dagre (desvia dos passos), com os cantos arredondados. */
export function ArestaRota({ id, sourceX, sourceY, targetX, targetY, markerEnd, data }: EdgeProps) {
  const meio = ((data?.pontos as { x: number; y: number }[] | undefined) ?? []).filter(
    (pt) => Number.isFinite(pt.x) && Number.isFinite(pt.y),
  );
  const pontos = [{ x: sourceX, y: sourceY }, ...meio, { x: targetX, y: targetY }];
  let d = `M ${pontos[0].x} ${pontos[0].y}`;
  for (let k = 1; k < pontos.length - 1; k++) {
    const [a, b, c] = [pontos[k - 1], pontos[k], pontos[k + 1]];
    const r = Math.min(14, Math.hypot(b.x - a.x, b.y - a.y) / 2, Math.hypot(c.x - b.x, c.y - b.y) / 2);
    const entra = { x: b.x - ((b.x - a.x) / (Math.hypot(b.x - a.x, b.y - a.y) || 1)) * r, y: b.y - ((b.y - a.y) / (Math.hypot(b.x - a.x, b.y - a.y) || 1)) * r };
    const sai = { x: b.x + ((c.x - b.x) / (Math.hypot(c.x - b.x, c.y - b.y) || 1)) * r, y: b.y + ((c.y - b.y) / (Math.hypot(c.x - b.x, c.y - b.y) || 1)) * r };
    d += ` L ${entra.x} ${entra.y} Q ${b.x} ${b.y} ${sai.x} ${sai.y}`;
  }
  d += ` L ${pontos.at(-1)?.x} ${pontos.at(-1)?.y}`;
  return <BaseEdge id={id} path={d} markerEnd={markerEnd} />;
}

/** Passo que volta para ele mesmo (a pergunta é refeita até a resposta valer): um laço ao lado. */
export function ArestaLaco({ id, sourceX, sourceY, targetX, targetY, markerEnd, label }: EdgeProps) {
  const dx = 270; // o laço passa da borda do passo (236 px), e o rótulo fica fora dele
  const caminho = `M ${sourceX} ${sourceY} C ${sourceX + dx} ${sourceY + 52}, ${targetX + dx} ${targetY - 52}, ${targetX} ${targetY}`;
  return (
    <>
      <BaseEdge id={id} path={caminho} markerEnd={markerEnd} />
      {label && (
        <EdgeLabelRenderer>
          <div
            className="laco-rotulo nodrag nopan"
            style={{ transform: `translate(-50%, -50%) translate(${sourceX + dx * 0.74}px, ${(sourceY + targetY) / 2}px)` }}
          >
            {label}
          </div>
        </EdgeLabelRenderer>
      )}
    </>
  );
}
