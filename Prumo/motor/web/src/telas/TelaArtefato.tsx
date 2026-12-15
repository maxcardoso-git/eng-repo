import { useQuery } from "@tanstack/react-query";
import { CalendarDays, FileText, GitBranch, Hash, Layers, ShieldCheck, UserRound } from "lucide-react";
import { Link, useParams, useSearchParams } from "react-router";
import { api } from "../api";
import { Esqueleto } from "../componentes/Carregando";
import { Faixa } from "../componentes/Faixa";
import { Markdown } from "../componentes/Markdown";
import { Problemas } from "../componentes/Problemas";
import { dataCurta, idDaRef, NOME_DO_TEMA } from "../util";

/** Um artefato como documento: cabeçalho de catálogo, versões, bases e o conteúdo. */
export function TelaArtefato() {
  const { slug = "", id = "" } = useParams();
  const [busca, setBusca] = useSearchParams();
  const pedida = Number(busca.get("versao")) || undefined;
  const ultima = useQuery({ queryKey: ["artefato", slug, id], queryFn: () => api.artefato(slug, id) });
  const versao = useQuery({
    queryKey: ["artefato", slug, id, pedida],
    queryFn: () => api.artefato(slug, id, pedida),
    enabled: pedida !== undefined,
  });
  const a = pedida ? versao.data : ultima.data;
  const erro = ultima.error ?? versao.error;
  if (erro)
    return (
      <div className="pagina-corpo">
        <Problemas titulo={`Artefato não encontrado: ${erro.message}`} itens={[]} />
      </div>
    );
  if (!a || !ultima.data)
    return (
      <div className="pagina-corpo">
        <Esqueleto rotulo="Abrindo o artefato" linhas={6} />
      </div>
    );
  const total = ultima.data.versao;
  return (
    <article className="pagina">
      <Faixa
        compacta
        icone={FileText}
        sobrescrito={
          <>
            <Link to={`/projetos/${slug}`}>{slug}</Link> / {NOME_DO_TEMA[a.tema] ?? a.tema}
          </>
        }
        titulo={a.documento}
      />
      <div className="pagina-corpo pagina-documento sobe">
        <header className="documento-carimbo">
          <dl>
            <div>
              <dt>
                <Hash size={12} aria-hidden="true" />
                Referência
              </dt>
              <dd>
                <code>{a.ref}</code>
              </dd>
            </div>
            <div>
              <dt>
                <Layers size={12} aria-hidden="true" />
                Estado
              </dt>
              <dd>{a.estado}</dd>
            </div>
            <div>
              <dt>
                <UserRound size={12} aria-hidden="true" />
                Autor
              </dt>
              <dd>{a.autor}</dd>
            </div>
            <div>
              <dt>
                <CalendarDays size={12} aria-hidden="true" />
                Incluído em
              </dt>
              <dd>{dataCurta(a.data_inclusao)}</dd>
            </div>
            <div>
              <dt>
                <ShieldCheck size={12} aria-hidden="true" />
                Aprovação
              </dt>
              <dd>{a.aprovador ?? "sem aprovação registrada"}</dd>
            </div>
            <div>
              <dt>
                <GitBranch size={12} aria-hidden="true" />
                Versão
              </dt>
              <dd>
                {total > 1 ? (
                  <select
                    aria-label="Versão"
                    value={a.versao}
                    onChange={(e) => setBusca(Number(e.target.value) === total ? {} : { versao: e.target.value })}
                  >
                    {Array.from({ length: total }, (_, i) => total - i).map((v) => (
                      <option key={v} value={v}>
                        v{v}
                        {v === total ? " (atual)" : ""}
                      </option>
                    ))}
                  </select>
                ) : (
                  `v${a.versao}`
                )}
              </dd>
            </div>
          </dl>
          {a.bases.length > 0 && (
            <p className="documento-bases">
              Bases:{" "}
              {a.bases.map((b, i) => (
                <span key={b}>
                  {i > 0 && " · "}
                  <Link to={`/projetos/${slug}/artefatos/${idDaRef(b)}`}>
                    <code>{b}</code>
                  </Link>
                </span>
              ))}
            </p>
          )}
        </header>
        {a.versao !== total && (
          <p className="aviso-versao">
            Esta é a v{a.versao}. A versão atual é a v{total}.
          </p>
        )}
        <div className="folha">
          <Markdown texto={a.conteudo} />
        </div>
      </div>
    </article>
  );
}
