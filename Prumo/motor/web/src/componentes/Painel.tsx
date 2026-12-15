import { useQuery } from "@tanstack/react-query";
import { ChevronRight, Clock, History, Library, ListTodo, Radar } from "lucide-react";
import { Link } from "react-router";
import { api } from "../api";
import type { Artefato, Projeto } from "../tipos";
import { Esqueleto } from "./Carregando";
import { dataCurta, NOME_DO_RITO, NOME_DO_TEMA, quando, vencida } from "../util";

/** O painel do projeto: o que está pendente, como saiu a última varredura, o catálogo e os ritos.
 * Tudo lido do acervo — o painel não guarda nada. */
export function Painel({ slug }: { slug: string }) {
  const q = useQuery({ queryKey: ["projeto", slug], queryFn: () => api.projeto(slug) });
  const ritos = useQuery({ queryKey: ["ritos", slug], queryFn: () => api.ritos(slug) });
  if (q.isPending)
    return (
      <aside className="painel">
        <Esqueleto rotulo="Abrindo o projeto" linhas={6} />
      </aside>
    );
  if (q.isError) return <aside className="painel">Projeto não encontrado: {q.error.message}</aside>;
  const p = q.data;
  const abertas = p.pendencias.filter((x) => x.estado === "aberta");
  return (
    <aside className="painel" aria-label={`Painel de ${p.nome}`}>
      <header className="painel-cabeca">
        <p className="sobrescrito">Projeto</p>
        <h2>{p.nome}</h2>
        <p className="painel-meta">
          <code>{p.slug}</code> · curador {p.curador}
        </p>
      </header>

      <section className="painel-secao">
        <h3>
          <ListTodo size={16} aria-hidden="true" />
          Pendências <span className="contagem">{abertas.length}</span>
        </h3>
        {abertas.length === 0 ? (
          <p className="vazio">Nenhuma pendência aberta.</p>
        ) : (
          <ol className="pendencias">
            {abertas.map((x) => (
              <li key={x.numero} className={vencida(x.prazo) ? "pendencia vencida" : "pendencia"}>
                <span className="pendencia-numero">#{x.numero}</span>
                <span className="pendencia-texto">{x.descricao}</span>
                <span className="pendencia-dono">
                  <span>{x.dono}</span>
                  <span className="prazo">
                    <Clock size={12} aria-hidden="true" />
                    até {dataCurta(x.prazo)}
                    {vencida(x.prazo) ? " · vencida" : ""}
                  </span>
                  {x.gate ? <span className="bloqueia">bloqueia {x.gate}</span> : null}
                </span>
              </li>
            ))}
          </ol>
        )}
      </section>

      <Varredura p={p} />

      <section className="painel-secao">
        <h3>
          <Library size={16} aria-hidden="true" />
          Catálogo <span className="contagem">{p.artefatos.length}</span>
        </h3>
        <Catalogo slug={p.slug} artefatos={p.artefatos} />
      </section>

      <section className="painel-secao">
        <h3>
          <History size={16} aria-hidden="true" />
          Ritos <span className="contagem">{ritos.data?.length ?? 0}</span>
        </h3>
        {ritos.data?.length ? (
          <ul className="lista-ritos">
            {ritos.data.map((r) => (
              <li key={r.id}>
                <Link to={`/ritos/${r.id}`}>{NOME_DO_RITO[r.tipo]}</Link>
                <span className="lista-meta">
                  {r.criado_por} · {quando(r.criado_em)}
                </span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="vazio">Nenhum rito aberto pela web.</p>
        )}
      </section>
    </aside>
  );
}

function Varredura({ p }: { p: Projeto }) {
  const v = p.ultima_varredura;
  return (
    <section className="painel-secao">
      <h3>
        <Radar size={16} aria-hidden="true" />
        Última varredura
      </h3>
      {!v ? (
        <p className="vazio">A biblioteca ainda não foi varrida.</p>
      ) : (
        <>
          <p className="painel-meta">
            {dataCurta(v.data)} · {v.gate} · {v.conclusao}
          </p>
          <ol className="verificacoes">
            {v.verificacoes.map((x) => (
              <li key={x.ordem} className={x.ok ? "verificacao" : "verificacao com-achado"}>
                <span className="farol" aria-label={x.ok ? "conforme" : "com achado"} />
                <span>
                  <ComCodigo texto={x.texto} />
                </span>
                {!x.ok && x.itens.length > 0 && (
                  <ul>
                    {x.itens.map((i) => (
                      <li key={i}>
                        <ComCodigo texto={i} />
                      </li>
                    ))}
                  </ul>
                )}
              </li>
            ))}
          </ol>
        </>
      )}
    </section>
  );
}

function Catalogo({ slug, artefatos }: { slug: string; artefatos: Artefato[] }) {
  if (!artefatos.length) return <p className="vazio">Nada catalogado ainda.</p>;
  const temas = new Map<string, Artefato[]>();
  for (const a of artefatos) temas.set(a.tema, [...(temas.get(a.tema) ?? []), a]);
  return (
    <div className="catalogo">
      {[...temas.entries()]
        .sort(([a], [b]) => a.localeCompare(b))
        .map(([tema, lista]) => (
          <details key={tema} open={!tema.startsWith("99")}>
            <summary>
              <ChevronRight size={15} className="catalogo-seta" aria-hidden="true" />
              {NOME_DO_TEMA[tema] ?? tema} <span className="contagem">{lista.length}</span>
            </summary>
            <ul>
              {lista.map((a) => (
                <li key={a.id} className={`artefato estado-${a.estado.toLowerCase().replace(/\s/g, "-")}`}>
                  <Link to={`/projetos/${slug}/artefatos/${a.id}`}>
                    <code>{a.ref}</code>
                  </Link>
                  <span>{a.documento}</span>
                  <span className="lista-meta">{a.estado}</span>
                </li>
              ))}
            </ul>
          </details>
        ))}
    </div>
  );
}

/** Texto curto do motor com `trechos em código`: vira <code>, sem passar HTML. */
export function ComCodigo({ texto }: { texto: string }) {
  return (
    <>
      {texto.split("`").map((parte, i) => (i % 2 ? <code key={i}>{parte}</code> : parte))}
    </>
  );
}
