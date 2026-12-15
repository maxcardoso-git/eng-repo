import { useInfiniteQuery } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { ChevronsDown, Filter, LoaderCircle, Search, ShieldCheck } from "lucide-react";
import { Link } from "react-router";
import { api } from "../api";
import { Esqueleto } from "../componentes/Carregando";
import { Faixa } from "../componentes/Faixa";
import { usePode } from "../contexto";
import { quando } from "../util";

const LIMITE = 100;

/** O rastro: quem chamou o quê, em nome de quem, com que resultado. Só leitura. */
export function TelaAuditoria() {
  const podeAuditar = usePode("auditar");
  const [rito, setRito] = useState("");
  const [filtro, setFiltro] = useState("");
  const q = useInfiniteQuery({
    queryKey: ["auditoria", filtro],
    queryFn: ({ pageParam }) => api.auditoria({ rito_id: filtro || undefined, depois_de: pageParam, limite: LIMITE }),
    initialPageParam: 0,
    getNextPageParam: (ultima) => (ultima.length === LIMITE ? ultima[ultima.length - 1]?.seq : undefined),
    enabled: podeAuditar,
  });
  if (!podeAuditar)
    return (
      <div className="pagina">
        <Faixa sobrescrito="Auditoria" icone={ShieldCheck} titulo="Quem fez o quê" />
        <div className="pagina-corpo sobe">
          <p className="aviso">A auditoria pede o escopo auditar.</p>
        </div>
      </div>
    );
  const itens = q.data?.pages.flat() ?? [];
  function filtrar(ev: FormEvent) {
    ev.preventDefault();
    setFiltro(rito.trim());
  }
  return (
    <div className="pagina">
      <Faixa
        sobrescrito="Auditoria"
        icone={ShieldCheck}
        titulo="Quem fez o quê"
        tese="Cada chamada à API, com quem estava na sessão, o resultado e o hash do corpo. O conteúdo dos pedidos não fica aqui."
      />
      <div className="pagina-corpo pagina-larga sobe">
        <form className="filtro" onSubmit={filtrar}>
          <label className="campo">
            <span className="campo-rotulo">Rito</span>
            <span className="campo-com-icone">
              <Search size={16} aria-hidden="true" />
              <input className="mono" value={rito} onChange={(e) => setRito(e.target.value)} placeholder="id do rito" />
            </span>
          </label>
          <button type="submit" className="botao-secundario">
            <Filter size={16} aria-hidden="true" />
            Filtrar
          </button>
        </form>
        <div className="tabela-rolagem">
          <table className="tabela">
            <thead>
              <tr>
                <th scope="col">#</th>
                <th scope="col">Quando</th>
                <th scope="col">Quem</th>
                <th scope="col">Chamada</th>
                <th scope="col">Resultado</th>
                <th scope="col">Rito</th>
                <th scope="col">Detalhe</th>
              </tr>
            </thead>
            <tbody>
              {itens.map((i) => (
                <tr key={i.seq} className={i.status >= 400 ? "linha-erro" : undefined}>
                  <td className="mono">{i.seq}</td>
                  <td>{quando(i.em)}</td>
                  <td>
                    {i.nome ?? "—"}
                    {i.origem ? <span className="lista-meta"> · {i.origem}</span> : null}
                  </td>
                  <td className="mono">
                    <span className={`metodo metodo-${i.metodo.toLowerCase()}`}>{i.metodo}</span> {i.caminho}
                  </td>
                  <td>
                    <span className={`status status-${Math.floor(i.status / 100)}xx`}>{i.status}</span>
                  </td>
                  <td>
                    {i.rito_id ? (
                      <Link to={`/ritos/${i.rito_id}`} className="mono">
                        {i.rito_id.slice(0, 8)}
                      </Link>
                    ) : (
                      "—"
                    )}
                  </td>
                  <td className="mono detalhe">{i.detalhe ? detalhe(i.detalhe) : ""}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {q.isPending && <Esqueleto rotulo="Lendo o rastro" linhas={5} />}
        {!q.isPending && itens.length === 0 && <p className="vazio">Nada registrado com esse filtro.</p>}
        {q.hasNextPage && (
          <button type="button" className="botao-secundario" onClick={() => void q.fetchNextPage()} disabled={q.isFetchingNextPage}>
            {q.isFetchingNextPage ? (
              <LoaderCircle size={16} className="gira" aria-hidden="true" />
            ) : (
              <ChevronsDown size={16} aria-hidden="true" />
            )}
            {q.isFetchingNextPage ? "Carregando…" : "Carregar mais"}
          </button>
        )}
      </div>
    </div>
  );
}

/** "chave: valor" em linha; hash e id longos ficam com o começo, que basta para conferir. */
export function detalhe(d: Record<string, unknown>): string {
  return Object.entries(d)
    .map(([k, v]) => {
      const t = typeof v === "string" ? v : JSON.stringify(v);
      return `${k}: ${/^[0-9a-f]{24,}$/.test(t) ? `${t.slice(0, 10)}…` : t}`;
    })
    .join(" · ");
}
