import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Check,
  ChevronDown,
  Download,
  GitBranch,
  GitPullRequestArrow,
  LoaderCircle,
  TriangleAlert,
  UserRoundCheck,
  X,
} from "lucide-react";
import { useState } from "react";
import { api, ErroApi } from "../api";
import { Esqueleto } from "../componentes/Carregando";
import { Problemas } from "../componentes/Problemas";
import { useSessao } from "../contexto";
import type { EstadoProposta, Metodo, PropostaMetodo } from "../tipos";
import { quando } from "../util";
import { contagem, linhasDoPatch } from "./diff";
import { LinhasDoDiff } from "./EditorProposta";

const NOME_DO_ESTADO: Record<EstadoProposta, string> = {
  aberta: "aguardando revisão",
  aprovada: "aprovada",
  recusada: "recusada",
  publicada: "publicada no git",
};

function Detalhe({ p, metodo }: { p: PropostaMetodo; metodo: Metodo | undefined }) {
  const { eu } = useSessao();
  const cliente = useQueryClient();
  const q = useQuery({ queryKey: ["admin", "proposta", p.id, p.estado], queryFn: () => api.admin.proposta(p.id) });
  const [motivo, setMotivo] = useState("");
  const [fazendo, setFazendo] = useState<string | null>(null);
  const [erro, setErro] = useState<ErroApi | null>(null);
  const minha = p.autor_id === eu.id;

  async function agir(acao: "aprovar" | "recusar" | "publicar") {
    setFazendo(acao);
    setErro(null);
    try {
      if (acao === "aprovar") await api.admin.aprovar(p.id, motivo);
      else if (acao === "recusar") await api.admin.recusar(p.id, motivo);
      else await api.admin.publicar(p.id);
      setMotivo("");
      void cliente.invalidateQueries({ queryKey: ["admin"] });
    } catch (e) {
      setErro(e instanceof ErroApi ? e : new ErroApi(0, String(e)));
    } finally {
      setFazendo(null);
    }
  }

  async function baixar() {
    try {
      const texto = await api.admin.patch(p.id);
      const url = URL.createObjectURL(new Blob([texto], { type: "text/x-diff" }));
      const a = document.createElement("a");
      a.href = url;
      a.download = `proposta-${String(p.id).padStart(4, "0")}.patch`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (e) {
      setErro(e instanceof ErroApi ? e : new ErroApi(0, String(e)));
    }
  }

  const linhas = q.data?.diff ? linhasDoPatch(q.data.diff) : [];
  return (
    <div className="proposta-detalhe">
      {q.isPending ? <Esqueleto rotulo="Abrindo a proposta" linhas={5} /> : <LinhasDoDiff linhas={linhas} />}
      {p.motivo_decisao && (
        <p className="nota">
          <UserRoundCheck size={16} aria-hidden="true" />
          <span>
            {p.estado === "recusada" ? "Recusada" : "Aprovada"} por {p.decidido_por}: {p.motivo_decisao}
          </span>
        </p>
      )}
      {p.ramo && (
        <p className="nota">
          <GitBranch size={16} aria-hidden="true" />
          <span>
            No ramo <code>{p.ramo}</code> (<code>{p.commit?.slice(0, 10)}</code>). Quem mantém o repositório junta ao{" "}
            <code>motor</code> depois de sincronizar o Cursor e rodar os testes.
          </span>
        </p>
      )}
      {erro && <Problemas titulo={erro.message} itens={erro.problemas} />}
      <div className="proposta-acoes">
        {p.estado === "aberta" &&
          (minha ? (
            <p className="cartao-ajuda">Você propôs — outra pessoa com o escopo administrar revisa (revisão independente).</p>
          ) : (
            <>
              <label className="campo proposta-motivo-decisao">
                <span className="campo-rotulo">Motivo da decisão</span>
                <input value={motivo} onChange={(e) => setMotivo(e.target.value)} placeholder="obrigatório para recusar" />
              </label>
              <button type="button" className="botao-secundario" onClick={() => void agir("recusar")} disabled={!!fazendo || !motivo.trim()}>
                {fazendo === "recusar" ? <LoaderCircle size={16} className="gira" aria-hidden="true" /> : <X size={16} aria-hidden="true" />}
                Recusar
              </button>
              <button type="button" className="botao" onClick={() => void agir("aprovar")} disabled={!!fazendo || p.desatualizada}>
                {fazendo === "aprovar" ? <LoaderCircle size={16} className="gira" aria-hidden="true" /> : <Check size={16} aria-hidden="true" />}
                Aprovar
              </button>
            </>
          ))}
        {(p.estado === "aprovada" || p.estado === "publicada") && (
          <button type="button" className="botao-secundario" onClick={() => void baixar()}>
            <Download size={16} aria-hidden="true" />
            Baixar o patch
          </button>
        )}
        {p.estado === "aprovada" && metodo?.publicacao === "git" && (
          <button type="button" className="botao" onClick={() => void agir("publicar")} disabled={!!fazendo}>
            {fazendo === "publicar" ? <LoaderCircle size={16} className="gira" aria-hidden="true" /> : <GitPullRequestArrow size={16} aria-hidden="true" />}
            Publicar no git
          </button>
        )}
      </div>
    </div>
  );
}

/** As propostas de mudança no método: abertas primeiro; cada uma com o diff aprovado ou recusado. */
export function Propostas({ metodo }: { metodo: Metodo | undefined }) {
  const q = useQuery({ queryKey: ["admin", "propostas"], queryFn: api.admin.propostas });
  const [aberta, setAberta] = useState<number | null>(null);
  if (q.isPending) return <Esqueleto rotulo="Lendo as propostas" linhas={4} />;
  if (q.isError) return <Problemas titulo={q.error.message} itens={[]} />;
  const lista = [...(q.data ?? [])].sort((a, b) => Number(b.estado === "aberta") - Number(a.estado === "aberta") || b.id - a.id);
  if (!lista.length)
    return (
      <div className="propostas-vazio">
        <GitPullRequestArrow size={28} aria-hidden="true" />
        <p>Nenhuma proposta ainda.</p>
        <p className="cartao-ajuda">No grafo, clique num passo de IA e use “Propor mudança” no protocolo do agente.</p>
      </div>
    );
  return (
    <ul className="propostas">
      {lista.map((p) => {
        const expandida = aberta === p.id;
        const n = p.diff ? contagem(linhasDoPatch(p.diff)) : null;
        return (
          <li key={p.id} className={`proposta-item proposta-${p.estado}${expandida ? " proposta-expandida" : ""}`}>
            <button type="button" className="proposta-linha" onClick={() => setAberta(expandida ? null : p.id)} aria-expanded={expandida}>
              <span className="proposta-numero">#{p.id}</span>
              <span className="proposta-texto">
                <span className="proposta-motivo-texto">{p.motivo}</span>
                <span className="lista-meta">
                  <code>{p.arquivo}</code> · {p.autor} · {quando(p.criado_em)}
                  {n ? ` · +${n.mais} −${n.menos}` : ""}
                </span>
              </span>
              {p.desatualizada && (
                <span className="proposta-desatualizada" title="O arquivo mudou depois da proposta">
                  <TriangleAlert size={14} aria-hidden="true" />
                  desatualizada
                </span>
              )}
              <span className={`selo-proposta selo-proposta-${p.estado}`}>{NOME_DO_ESTADO[p.estado]}</span>
              <ChevronDown size={18} className="proposta-seta" aria-hidden="true" />
            </button>
            {expandida && <Detalhe p={p} metodo={metodo} />}
          </li>
        );
      })}
    </ul>
  );
}
