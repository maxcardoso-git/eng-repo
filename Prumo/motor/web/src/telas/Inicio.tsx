import { useQuery } from "@tanstack/react-query";
import { Archive, ArrowUpRight, FilePlus2, Gauge, GitPullRequestArrow, History, Inbox } from "lucide-react";
import type { CSSProperties } from "react";
import { useState } from "react";
import { Link } from "react-router";
import { api } from "../api";
import { Esqueleto } from "../componentes/Carregando";
import { Composer } from "../componentes/Composer";
import { Faixa } from "../componentes/Faixa";
import { Proposta } from "../componentes/Proposta";
import { usePode } from "../contexto";
import type { Proposta as PropostaT } from "../tipos";
import { NOME_DO_RITO, quando } from "../util";

export function Inicio() {
  const podeOperar = usePode("operar");
  const [proposta, setProposta] = useState<PropostaT | null>(null);
  const ritos = useQuery({ queryKey: ["ritos"], queryFn: () => api.ritos() });
  return (
    <div className="pagina">
      <Faixa
        sobrescrito="Novo pedido"
        icone={Inbox}
        titulo="O que chegou ao escritório?"
        tese="Cole o pedido como chegou e anexe o que foi entregue. O escritório lê, propõe o rito e mostra de onde tirou cada campo. Nada começa antes de você confirmar."
      />
      <div className="pagina-corpo pagina-conversa sobe">
        {podeOperar ? (
          proposta ? (
            <Proposta proposta={proposta} aoDescartar={() => setProposta(null)} />
          ) : (
            <Composer aoPropor={setProposta} />
          )
        ) : (
          <p className="aviso">
            Sua sessão lê o escritório. Abrir pedidos pede o escopo <strong>operar</strong>.
          </p>
        )}
        <section className="recentes" aria-labelledby="recentes-titulo">
          <h2 id="recentes-titulo" className="secao-titulo">
            <History size={18} aria-hidden="true" />
            Ritos recentes
          </h2>
          {ritos.isPending ? (
            <Esqueleto rotulo="Carregando os ritos" linhas={3} />
          ) : ritos.data?.length ? (
            <ul className="cartoes-ritos">
              {ritos.data.slice(0, 12).map((r, i) => {
                const Icone = r.tipo === "pedido" ? GitPullRequestArrow : r.tipo === "controle" ? Gauge : r.tipo === "encerramento" ? Archive : FilePlus2;
                return (
                  <li key={r.id} style={{ "--i": i } as CSSProperties}>
                    <Link to={`/ritos/${r.id}`} className="cartao-rito">
                      <span className={`cartao-rito-icone rito-${r.tipo}`} aria-hidden="true">
                        <Icone size={18} />
                      </span>
                      <span className="cartao-rito-texto">
                        <span className="cartao-rito-nome">{NOME_DO_RITO[r.tipo]}</span>
                        <span className="lista-meta">
                          <code>{r.projeto}</code> · {r.criado_por} · {quando(r.criado_em)}
                        </span>
                      </span>
                      <ArrowUpRight size={18} className="cartao-rito-seta" aria-hidden="true" />
                    </Link>
                  </li>
                );
              })}
            </ul>
          ) : (
            <p className="vazio">Nenhum rito aberto pela web ainda.</p>
          )}
        </section>
      </div>
    </div>
  );
}
