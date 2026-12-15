import "../painel/painel.css";
import "../busca/busca.css";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { BarChart3, FileText, FilterX, FolderOpen, Search, SlidersHorizontal, UserRound, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router";
import { api, ErroApi } from "../api";
import { paraApi } from "../busca/consulta";
import { Esqueleto } from "../componentes/Carregando";
import { Faixa } from "../componentes/Faixa";
import { Problemas } from "../componentes/Problemas";
import { NOME_DA_FASE } from "../painel/consolidar";
import { Fichas, lista } from "../painel/Filtros";
import { dataBr, indice, reais } from "../painel/formato";
import { FAROL, SeloFarol } from "../painel/Graficos";
import type { Farol, FaseProjeto, OndeAchou, OpcoesBusca, OrdemBusca, ProjetoAchado, TrechoAchado } from "../tipos";


const ORDENS: { valor: OrdemBusca; rotulo: string }[] = [
  { valor: "relevancia", rotulo: "Relevância" },
  { valor: "atividade", rotulo: "Atividade mais recente" },
  { valor: "nome", rotulo: "Nome" },
  { valor: "farol", rotulo: "Farol (crítico primeiro)" },
  { valor: "ont", rotulo: "Orçamento (maior primeiro)" },
];
const PENDENCIAS = [
  { valor: "abertas", rotulo: "Com pendência aberta" },
  { valor: "vencidas", rotulo: "Com pendência vencida" },
  { valor: "nenhuma", rotulo: "Sem pendência" },
];
const ONDE: Record<OndeAchou, string> = {
  nome: "nome do projeto",
  artefato: "no título",
  conteudo: "no texto",
  motivador: "no motivador",
  pendencia: "pendência",
  pedido: "pedido",
  pessoa: "pessoa",
};
const FAROIS: Farol[] = ["vermelho", "amarelo", "verde", "indicativo", "sem_dado"];
const FASES: FaseProjeto[] = ["pendente", "G0", "GA", "G4", "sem"];

/** O valor digitado vai para o endereço depois de uma pausa, não a cada tecla. */
function useAdiado(valor: string, aoFim: (v: string) => void, ms = 280) {
  const ref = useRef(aoFim);
  ref.current = aoFim;
  useEffect(() => {
    const t = setTimeout(() => ref.current(valor), ms);
    return () => clearTimeout(t);
  }, [valor, ms]);
}

function Trecho({ t, slug }: { t: TrechoAchado; slug: string }) {
  const [ref, ...resto] = t.rotulo.split(" · ");
  const corpo = t.partes.map((p, i) =>
    p.m ? (
      <mark key={i} className="achado-marca">
        {p.t}
      </mark>
    ) : (
      <span key={i}>{p.t}</span>
    ),
  );
  return (
    <li className="achado-trecho">
      <span className="achado-onde">
        {t.ref ? (
          <>
            <Link to={`/projetos/${slug}/artefatos/${t.ref}`} className="ref-catalogo">
              {ref}
            </Link>
            {t.onde !== "artefato" && <span className="achado-rotulo">{resto.join(" · ")}</span>}
            <span className="achado-tipo">{ONDE[t.onde]}</span>
          </>
        ) : (
          <span className="ref-catalogo ref-catalogo-solta">{t.onde === "nome" ? ONDE.nome : t.rotulo}</span>
        )}
      </span>
      <span className="achado-texto">{corpo}</span>
    </li>
  );
}

function Achado({ a, papeis }: { a: ProjetoAchado; papeis: Map<string, string> }) {
  return (
    <article className="achado">
      <header className="achado-cabeca">
        <div className="achado-titulo">
          <h3>
            <Link to={`/projetos/${a.slug}`}>{a.nome}</Link>
          </h3>
          <p className="achado-meta">
            <code>{a.slug}</code>
            <span>
              GP <strong>{a.gerente}</strong>
            </span>
            {a.solicitantes.length > 0 && <span>solicitante {a.solicitantes.join(", ")}</span>}
            <span>ativo em {dataBr(a.ultima_atividade)}</span>
          </p>
        </div>
        <div className="achado-selos">
          <SeloFarol farol={a.farol.geral} titulo={`Farol geral: ${FAROL[a.farol.geral].rotulo}`} />
          {a.fases.map((f) => (
            <span key={f} className={`fase-selo${f === "pendente" ? " fase-selo-pendente" : ""}`}>
              {NOME_DA_FASE[f]}
            </span>
          ))}
        </div>
      </header>

      <dl className="achado-numeros">
        <div>
          <dt>ONT</dt>
          <dd>{reais(a.ont)}</dd>
        </div>
        <div>
          <dt>IDC · IDP</dt>
          <dd>
            {indice(a.idc)} · {indice(a.idp)}
          </dd>
        </div>
        <div>
          <dt>VNT</dt>
          <dd className={a.vnt !== null && a.vnt < 0 ? "valor-negativo" : undefined}>{reais(a.vnt, true)}</dd>
        </div>
        <div>
          <dt>Pendências</dt>
          <dd>
            {a.pendencias.abertas}
            {a.pendencias.vencidas > 0 && <span className="valor-negativo"> · {a.pendencias.vencidas} vencida{a.pendencias.vencidas === 1 ? "" : "s"}</span>}
          </dd>
        </div>
        <div>
          <dt>Artefatos vigentes</dt>
          <dd>{a.artefatos}</dd>
        </div>
      </dl>

      {a.pessoas.length > 0 && (
        <ul className="achado-pessoas" aria-label="Pessoas encontradas">
          {a.pessoas.map((p) => (
            <li key={`${p.nome}-${p.papel}-${p.onde}`}>
              <UserRound size={14} aria-hidden="true" />
              <strong>{p.nome}</strong> — {papeis.get(p.papel)?.toLowerCase() ?? p.papel}
              <span className="lista-meta"> · {p.onde}</span>
            </li>
          ))}
        </ul>
      )}

      {a.trechos.length > 0 && (
        <ul className="achado-trechos" aria-label="Onde a busca aparece">
          {a.trechos.map((t) => (
            <Trecho key={`${t.onde}-${t.rotulo}`} t={t} slug={a.slug} />
          ))}
          {a.outros_lugares > 0 && (
            <li className="achado-mais">
              e em mais {a.outros_lugares} lugar{a.outros_lugares === 1 ? "" : "es"} do projeto
            </li>
          )}
        </ul>
      )}

      <footer className="achado-acoes">
        <Link to={`/projetos/${a.slug}`} className="botao-secundario">
          <FolderOpen size={16} aria-hidden="true" /> Abrir o projeto
        </Link>
        <Link to={`/painel?foco=${a.slug}`} className="botao-texto">
          <BarChart3 size={16} aria-hidden="true" /> Ver no painel
        </Link>
      </footer>
    </article>
  );
}

function Argumentos({ busca, mudar, opcoes }: { busca: URLSearchParams; mudar: (p: Record<string, string | null>) => void; opcoes: OpcoesBusca | undefined }) {
  const [pessoa, setPessoa] = useState(busca.get("pessoa") ?? "");
  const [ontMin, setOntMin] = useState(busca.get("ont_min") ?? "");
  const [ontMax, setOntMax] = useState(busca.get("ont_max") ?? "");
  useAdiado(pessoa, (v) => v !== (busca.get("pessoa") ?? "") && mudar({ pessoa: v.trim() || null }));
  useAdiado(ontMin, (v) => v !== (busca.get("ont_min") ?? "") && mudar({ ont_min: v.trim() || null }));
  useAdiado(ontMax, (v) => v !== (busca.get("ont_max") ?? "") && mudar({ ont_max: v.trim() || null }));
  const temPessoa = pessoa.trim().length > 0;

  return (
    <div className="busca-argumentos">
      <label className="busca-arg busca-arg-pessoa">
        <span>Pessoa</span>
        <input list="busca-pessoas" value={pessoa} placeholder="nome, parte do nome" onChange={(e) => setPessoa(e.target.value)} />
        <datalist id="busca-pessoas">
          {opcoes?.pessoas.map((n) => (
            <option key={n} value={n} />
          ))}
        </datalist>
      </label>
      <label className="busca-arg">
        <span>no papel de</span>
        <select value={busca.get("papel") ?? ""} disabled={!temPessoa} onChange={(e) => mudar({ papel: e.target.value || null })}>
          <option value="">qualquer papel</option>
          {opcoes?.papeis.map((p) => (
            <option key={p.valor} value={p.valor}>
              {p.rotulo}
            </option>
          ))}
        </select>
      </label>
      <label className="busca-arg">
        <span>Tem documento de</span>
        <select value={busca.get("tema") ?? ""} onChange={(e) => mudar({ tema: e.target.value || null })}>
          <option value="">qualquer tema</option>
          {opcoes?.temas.map((t) => (
            <option key={t.valor} value={t.valor}>
              {t.valor} · {t.rotulo}
            </option>
          ))}
        </select>
      </label>
      <label className="busca-arg">
        <span>Motivado por</span>
        <select value={busca.get("motivador") ?? ""} onChange={(e) => mudar({ motivador: e.target.value || null })}>
          <option value="">qualquer motivador</option>
          {opcoes?.motivadores.map((m) => (
            <option key={m} value={m}>
              {m}
            </option>
          ))}
        </select>
      </label>
      <fieldset className="busca-arg busca-arg-periodo">
        <legend>
          <select aria-label="Que data" value={busca.get("data") ?? "atividade"} onChange={(e) => mudar({ data: e.target.value === "atividade" ? null : e.target.value })}>
            <option value="atividade">Com atividade</option>
            <option value="criacao">Criado</option>
          </select>
        </legend>
        <span className="busca-intervalo">
          <input type="date" aria-label="de" value={busca.get("de") ?? ""} onChange={(e) => mudar({ de: e.target.value || null })} />
          <span aria-hidden="true">a</span>
          <input type="date" aria-label="até" value={busca.get("ate") ?? ""} onChange={(e) => mudar({ ate: e.target.value || null })} />
        </span>
      </fieldset>
      <fieldset className="busca-arg busca-arg-ont">
        <legend>Orçamento (ONT, R$)</legend>
        <span className="busca-intervalo">
          <input inputMode="decimal" aria-label="ONT mínimo" placeholder="mínimo" value={ontMin} onChange={(e) => setOntMin(e.target.value)} />
          <span aria-hidden="true">a</span>
          <input inputMode="decimal" aria-label="ONT máximo" placeholder="máximo" value={ontMax} onChange={(e) => setOntMax(e.target.value)} />
        </span>
      </fieldset>
    </div>
  );
}

export default function TelaBusca() {
  const [busca, setBusca] = useSearchParams();
  const [texto, setTexto] = useState(busca.get("q") ?? "");
  const [chave, setChave] = useState(0); // remonta os argumentos ao limpar tudo
  const campo = useRef<HTMLInputElement>(null);

  function mudar(params: Record<string, string | null>) {
    setBusca(
      (atual) => {
        const nova = new URLSearchParams(atual);
        for (const [k, v] of Object.entries(params)) {
          if (v) nova.set(k, v);
          else nova.delete(k);
        }
        return nova;
      },
      { replace: true },
    );
  }
  useAdiado(texto, (v) => v !== (busca.get("q") ?? "") && mudar({ q: v.trim() ? v : null }));

  // "/" leva ao campo de busca, de qualquer lugar da tela que não seja outro campo
  useEffect(() => {
    function tecla(e: KeyboardEvent) {
      const alvo = e.target as HTMLElement;
      if (e.key === "/" && !["INPUT", "TEXTAREA", "SELECT"].includes(alvo.tagName) && !alvo.isContentEditable) {
        e.preventDefault();
        campo.current?.focus();
      }
    }
    window.addEventListener("keydown", tecla);
    return () => window.removeEventListener("keydown", tecla);
  }, []);

  const consulta = paraApi(busca);
  const q = useQuery({ queryKey: ["busca", consulta], queryFn: () => api.busca(consulta), placeholderData: keepPreviousData });
  const opcoes = useQuery({ queryKey: ["busca-opcoes"], queryFn: api.opcoesBusca, staleTime: 60_000 });
  const papeis = new Map((opcoes.data?.papeis ?? []).map((p) => [p.valor, p.rotulo]));
  const argumentos = [...busca.keys()].filter((k) => k !== "ordem").length;
  const r = q.data;

  function limpar() {
    setTexto("");
    setChave((n) => n + 1);
    setBusca(new URLSearchParams(), { replace: true });
  }

  return (
    <div className="pagina">
      <Faixa
        sobrescrito="Busca"
        icone={Search}
        titulo="Localizar projetos"
        tese="Pelo que o projeto tem: nome, pessoas, o texto dos documentos, fase, farol, pendências e orçamento. Sem acento e sem caixa; frase entre aspas vale inteira."
      />
      <div className="pagina-corpo pagina-larga sobe">
        <section className="busca-caixa" aria-label="Argumentos da busca">
          <label className="busca-campo">
            <Search size={22} aria-hidden="true" />
            <span className="sr-only">Buscar</span>
            <input
              ref={campo}
              type="search"
              value={texto}
              autoFocus
              placeholder='Nome, ID (CTL-001), trecho de documento, pessoa — "linha de base" entre aspas'
              onChange={(e) => setTexto(e.target.value)}
              onKeyDown={(e) => e.key === "Escape" && setTexto("")}
            />
            {texto ? (
              <button type="button" className="botao-icone-pequeno" aria-label="Apagar o texto" onClick={() => setTexto("")}>
                <X size={16} aria-hidden="true" />
              </button>
            ) : (
              <kbd aria-hidden="true">/</kbd>
            )}
          </label>
          <Argumentos key={chave} busca={busca} mudar={mudar} opcoes={opcoes.data} />
          <div className="busca-fichas">
            <Fichas
              rotulo="Farol"
              opcoes={FAROIS.map((f) => ({ valor: f, rotulo: FAROL[f].rotulo }))}
              marcados={lista(busca.get("farol")) as Farol[]}
              aoMudar={(v) => mudar({ farol: v.join(",") || null })}
              icone={(f) => {
                const Icone = FAROL[f].icone;
                return <Icone size={13} className={`farol-icone farol-${f}`} aria-hidden="true" />;
              }}
            />
            <Fichas
              rotulo="Fase"
              opcoes={FASES.map((f) => ({ valor: f, rotulo: NOME_DA_FASE[f] }))}
              marcados={lista(busca.get("fase")) as FaseProjeto[]}
              aoMudar={(v) => mudar({ fase: v.join(",") || null })}
            />
            <Fichas
              rotulo="Pendências"
              opcoes={PENDENCIAS}
              marcados={busca.get("pendencias") ? [busca.get("pendencias") as string] : []}
              aoMudar={(v) => mudar({ pendencias: v.at(-1) ?? null })}
            />
          </div>
        </section>

        {q.isPending ? (
          <div className="aviso">
            <Esqueleto rotulo="Procurando" linhas={5} />
          </div>
        ) : q.isError || !r ? (
          <Problemas titulo="A busca não saiu" itens={q.error instanceof ErroApi && q.error.problemas.length ? q.error.problemas : [q.error?.message ?? "a API não respondeu"]} />
        ) : (
          <section className={`busca-resultados${q.isFetching ? " recarregando" : ""}`} aria-label="Projetos encontrados" aria-busy={q.isFetching}>
            <div className="busca-resultados-cabeca">
              <p role="status">
                <strong>{r.achados.length}</strong> de {r.total} projeto{r.total === 1 ? "" : "s"}
                {argumentos > 0 ? " com tudo isso" : " — todos, pela atividade mais recente"}
              </p>
              <div className="busca-resultados-acoes">
                {argumentos > 0 && (
                  <button type="button" className="botao-texto" onClick={limpar}>
                    <FilterX size={16} aria-hidden="true" /> Limpar busca
                  </button>
                )}
                <label className="busca-ordem">
                  <SlidersHorizontal size={15} aria-hidden="true" />
                  <span className="sr-only">Ordenar por</span>
                  <select value={busca.get("ordem") ?? r.ordem} onChange={(e) => mudar({ ordem: e.target.value })}>
                    {ORDENS.filter((o) => o.valor !== "relevancia" || r.termos.length > 0).map((o) => (
                      <option key={o.valor} value={o.valor}>
                        {o.rotulo}
                      </option>
                    ))}
                  </select>
                </label>
              </div>
            </div>
            {r.achados.length === 0 ? (
              <div className="busca-vazia">
                <FileText size={28} aria-hidden="true" />
                <p>
                  <strong>Nenhum projeto tem tudo isso ao mesmo tempo.</strong> Cada termo precisa aparecer no projeto e cada argumento vale junto com os outros: tire um argumento ou troque uma palavra.
                </p>
                <button type="button" className="botao-secundario" onClick={limpar}>
                  <FilterX size={16} aria-hidden="true" /> Limpar busca
                </button>
              </div>
            ) : (
              <div className="achados">
                {r.achados.map((a) => (
                  <Achado key={a.slug} a={a} papeis={papeis} />
                ))}
              </div>
            )}
          </section>
        )}
      </div>
    </div>
  );
}
