import { useQuery } from "@tanstack/react-query";
import { CircleAlert, FolderOpen, Library, Workflow } from "lucide-react";
import { useState } from "react";
import { useParams } from "react-router";
import { api } from "../api";
import { Composer } from "../componentes/Composer";
import { Faixa } from "../componentes/Faixa";
import { Painel } from "../componentes/Painel";
import { Proposta } from "../componentes/Proposta";
import { RitoFio } from "../componentes/RitoFio";
import { usePode } from "../contexto";
import type { Proposta as PropostaT } from "../tipos";
import { vencida } from "../util";

export function TelaProjeto() {
  const { slug = "" } = useParams();
  const podeOperar = usePode("operar");
  const [proposta, setProposta] = useState<PropostaT | null>(null);
  const projeto = useQuery({ queryKey: ["projeto", slug], queryFn: () => api.projeto(slug) });
  const ritos = useQuery({ queryKey: ["ritos", slug], queryFn: () => api.ritos(slug) });
  const recentes = [...(ritos.data ?? [])].sort((a, b) => b.criado_em.localeCompare(a.criado_em)).slice(0, 3);
  const p = projeto.data;
  const abertas = p?.pendencias.filter((x) => x.estado === "aberta") ?? [];
  const vencidas = abertas.filter((x) => vencida(x.prazo)).length;
  return (
    <div className="pagina pagina-com-painel">
      <div className="coluna-principal">
        <Faixa compacta sobreposta={podeOperar} sobrescrito="Projeto" icone={FolderOpen} titulo={p?.nome ?? slug}>
          {p && (
            <ul className="indicadores" aria-label="Situação do projeto">
              <li className={vencidas ? "indicador indicador-alerta" : "indicador"}>
                <CircleAlert size={16} aria-hidden="true" />
                <strong>{abertas.length}</strong> pendência{abertas.length === 1 ? "" : "s"} aberta{abertas.length === 1 ? "" : "s"}
                {vencidas ? ` · ${vencidas} vencida${vencidas === 1 ? "" : "s"}` : ""}
              </li>
              <li className="indicador">
                <Library size={16} aria-hidden="true" />
                <strong>{p.artefatos.length}</strong> no catálogo
              </li>
              <li className="indicador">
                <Workflow size={16} aria-hidden="true" />
                <strong>{ritos.data?.length ?? 0}</strong> rito{ritos.data?.length === 1 ? "" : "s"} pela web
              </li>
            </ul>
          )}
        </Faixa>
        <div className={podeOperar ? "pagina-corpo pagina-conversa sobe" : "pagina-corpo pagina-conversa"}>
          {podeOperar &&
            (proposta ? (
              <Proposta proposta={proposta} aoDescartar={() => setProposta(null)} />
            ) : (
              <Composer key={slug} projeto={slug} aoPropor={setProposta} />
            ))}
          {recentes.map((r) => (
            <RitoFio key={r.id} id={r.id} comLink />
          ))}
        </div>
      </div>
      <Painel slug={slug} />
    </div>
  );
}
