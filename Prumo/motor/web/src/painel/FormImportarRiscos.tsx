import { useQuery, useQueryClient } from "@tanstack/react-query";
import { CircleAlert, FileInput, LoaderCircle, Sparkles, Table2, X } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";
import { createPortal } from "react-dom";
import { api, ErroApi } from "../api";
import { Campo } from "../componentes/Campo";
import { Problemas } from "../componentes/Problemas";
import type { RascunhoRiscos, RiscoLido } from "../tipos";
import { reaisCheio } from "./formato";

const NOTAS = [1, 2, 3, 4, 5];
const ESTRATEGIAS = ["mitigar", "evitar", "transferir", "aceitar", "explorar", "melhorar", "compartilhar"];

interface Linha extends RiscoLido {
  incluir: boolean;
  com_resposta: boolean;
}

const CODIGO = /^R-\d{2,3}$/;
const completo = (l: Linha) => CODIGO.test(l.codigo) && !!l.descricao && l.nota_p !== null && l.nota_i !== null;

/** Importar o registro de riscos de um documento do catálogo: o motor lê (a tabela direto, ou a IA
 * com trecho conferido), converte pelo método e devolve um rascunho. Nada grava até confirmar — e
 * confirmar grava tudo ou nada. */
export function FormImportarRiscos({ slug, nome, hoje, aoFechar }: { slug: string; nome: string; hoje: string; aoFechar: () => void }) {
  const cliente = useQueryClient();
  const projeto = useQuery({ queryKey: ["projeto", slug], queryFn: () => api.projeto(slug) });
  const fontes = (projeto.data?.artefatos ?? []).filter((a) => a.tema === "05-riscos");
  const [fonte, setFonte] = useState("");
  const [lendo, setLendo] = useState(false);
  const [rascunho, setRascunho] = useState<RascunhoRiscos | null>(null);
  const [linhas, setLinhas] = useState<Linha[]>([]);
  const [data, setData] = useState(hoje);
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState<ErroApi | null>(null);
  const [feito, setFeito] = useState<string[] | null>(null);

  useEffect(() => {
    function tecla(ev: KeyboardEvent) {
      if (ev.key === "Escape") aoFechar();
    }
    window.addEventListener("keydown", tecla);
    return () => window.removeEventListener("keydown", tecla);
  }, [aoFechar]);
  useEffect(() => {
    if (!fonte && fontes.length) setFonte(fontes[fontes.length - 1].ref);
  }, [fonte, fontes]);

  async function ler(ev: FormEvent) {
    ev.preventDefault();
    setLendo(true);
    setErro(null);
    try {
      const r = await api.lerRegistroDeRiscos(slug, fonte);
      setRascunho(r);
      setData(r.data_sugerida > hoje ? hoje : r.data_sugerida);
      setLinhas(
        r.itens.map((x) => {
          const l = { ...x, com_resposta: false, incluir: false };
          return { ...l, incluir: !x.igual_ao_registrado && completo(l) };
        }),
      );
    } catch (e) {
      setErro(e instanceof ErroApi ? e : new ErroApi(0, String(e)));
    } finally {
      setLendo(false);
    }
  }

  async function importar(ev: FormEvent) {
    ev.preventDefault();
    if (!rascunho) return;
    setEnviando(true);
    setErro(null);
    try {
      const itens = linhas
        .filter((l) => l.incluir)
        .map((l) => ({
          codigo: l.codigo,
          descricao: l.descricao,
          nota_p: l.nota_p,
          nota_i: l.nota_i,
          impacto: l.impacto,
          dono: l.dono?.trim() || null,
          estrategia: l.estrategia,
          resposta: l.resposta?.trim() || null,
          com_resposta: l.com_resposta,
          situacao: l.situacao,
        }));
      const r = await api.importarRiscos(slug, { fonte: rascunho.fonte, data, itens });
      setFeito(r.registrados);
      void cliente.invalidateQueries({ queryKey: ["painel"] });
      void cliente.invalidateQueries({ queryKey: ["avisos"] });
    } catch (e) {
      setErro(e instanceof ErroApi ? e : new ErroApi(0, String(e)));
    } finally {
      setEnviando(false);
    }
  }

  const mudar = (i: number, campo: keyof Linha, valor: unknown) =>
    setLinhas((atual) => atual.map((l, j) => (j === i ? { ...l, [campo]: valor } : l)));
  const escolhidas = linhas.filter((l) => l.incluir);
  const incompletas = escolhidas.filter((l) => !completo(l));

  return createPortal(
    <div className="editor-fundo" role="presentation" onMouseDown={(e) => e.target === e.currentTarget && aoFechar()}>
      <form
        className="form-medicao form-importacao"
        role="dialog"
        aria-modal="true"
        aria-label={`Importar riscos de ${nome}`}
        onSubmit={(e) => void (rascunho ? importar(e) : ler(e))}
      >
        <header className="editor-cabeca">
          <div>
            <p className="sobrescrito">
              <FileInput size={13} aria-hidden="true" />
              Importar o registro de riscos
            </p>
            <h2>{nome}</h2>
          </div>
          <button type="button" className="botao-icone" onClick={aoFechar} aria-label="Fechar sem importar" title="Fechar (Esc)">
            <X size={18} aria-hidden="true" />
          </button>
        </header>

        <div className="form-medicao-corpo">
          {feito ? (
            <p className="nota" role="status">
              <Table2 size={16} aria-hidden="true" />
              <span>
                {feito.length} risco(s) registrados a partir de <code>{rascunho?.fonte}</code>: {feito.join(", ")}. O painel já mostra a matriz e os altos sem
                resposta.
              </span>
            </p>
          ) : !rascunho ? (
            <>
              <p className="nota">
                <FileInput size={16} aria-hidden="true" />
                <span>
                  O motor lê o documento e devolve um rascunho para você revisar. Tabela no formato do registro de riscos é lida direto; texto corrido, pela IA,
                  com o trecho de cada risco conferido. Probabilidade em % e impacto em R$ viram nota pelas faixas do método. Nada grava antes de você confirmar.
                </span>
              </p>
              <Campo rotulo="Documento (registro de riscos)" obrigatorio ajuda={fontes.length ? undefined : "nenhum documento RIS no catálogo deste projeto"}>
                <select value={fonte} onChange={(e) => setFonte(e.target.value)} required className="mono">
                  <option value="">—</option>
                  {fontes.map((a) => (
                    <option key={a.ref} value={a.ref}>
                      {a.ref} · {a.documento}
                    </option>
                  ))}
                </select>
              </Campo>
            </>
          ) : (
            <>
              <p className={`nota${rascunho.metodo === "ia" ? " nota-alerta" : ""}`}>
                {rascunho.metodo === "ia" ? <Sparkles size={16} aria-hidden="true" /> : <Table2 size={16} aria-hidden="true" />}
                <span>
                  {rascunho.metodo === "ia" ? (
                    <>
                      <strong>Lido pela IA</strong> — o documento não tem tabela de riscos. Os trechos foram conferidos no documento; confira cada risco antes de
                      importar.
                    </>
                  ) : (
                    <>
                      <strong>Lido da tabela</strong> de <code>{rascunho.fonte}</code>, sem IA: cada número saiu da célula.
                    </>
                  )}{" "}
                  {rascunho.tolerancia ? (
                    <>
                      T = {reaisCheio(rascunho.tolerancia.valor)}: {rascunho.tolerancia.origem}.
                    </>
                  ) : (
                    <>Sem linha de base: impacto em R$ não vira nota — preencha à mão ou registre a base antes.</>
                  )}
                </span>
              </p>
              {linhas.length === 0 ? (
                <p className="aviso">Nenhum risco encontrado no documento.</p>
              ) : (
                <div className="tabela-rolagem">
                  <table className="tabela tabela-compacta tabela-importacao">
                    <thead>
                      <tr>
                        <th scope="col">
                          <span className="sr-only">Importar</span>
                        </th>
                        <th scope="col">Risco</th>
                        <th scope="col">P</th>
                        <th scope="col">I</th>
                        <th scope="col">Dono</th>
                        <th scope="col">Estratégia</th>
                        <th scope="col">Situação</th>
                        <th scope="col" title="Resposta já implementada">
                          Resp. feita
                        </th>
                      </tr>
                    </thead>
                    {linhas.map((l, i) => (
                      <LinhaLida key={i} linha={l} mudar={(campo, valor) => mudar(i, campo, valor)} />
                    ))}
                  </table>
                </div>
              )}
              <div className="grade">
                <Campo rotulo="Data da reavaliação" obrigatorio ajuda="a data do documento, se ela não for posterior a hoje">
                  <input type="date" value={data} max={hoje} onChange={(e) => setData(e.target.value)} required />
                </Campo>
              </div>
            </>
          )}
          {erro && <Problemas titulo={erro.message} itens={erro.problemas} />}
        </div>

        <footer className="editor-rodape">
          <div className="editor-acoes">
            <p className="cartao-ajuda">
              {feito
                ? "Cada risco virou uma posição com a fonte; materializado abriu a questão."
                : rascunho
                  ? `${escolhidas.length} de ${linhas.length} selecionado(s)${incompletas.length ? ` · ${incompletas.length} sem código definitivo, nota ou descrição` : ""}`
                  : "Nada é gravado nesta etapa."}
            </p>
            {rascunho && !feito && (
              <button type="button" className="botao-secundario" onClick={() => setRascunho(null)}>
                Outro documento
              </button>
            )}
            {feito ? (
              <button type="button" className="botao" onClick={aoFechar}>
                Fechar
              </button>
            ) : rascunho ? (
              <button type="submit" className="botao" disabled={enviando || !escolhidas.length || incompletas.length > 0}>
                {enviando ? <LoaderCircle size={17} className="gira" aria-hidden="true" /> : <FileInput size={17} aria-hidden="true" />}
                {enviando ? "Importando…" : `Importar ${escolhidas.length} risco(s)`}
              </button>
            ) : (
              <button type="submit" className="botao" disabled={lendo || !fonte}>
                {lendo ? <LoaderCircle size={17} className="gira" aria-hidden="true" /> : <Table2 size={17} aria-hidden="true" />}
                {lendo ? "Lendo…" : "Ler o documento"}
              </button>
            )}
          </div>
        </footer>
      </form>
    </div>,
    document.body,
  );
}

function LinhaLida({ linha: l, mudar }: { linha: Linha; mudar: (campo: keyof Linha, valor: unknown) => void }) {
  const nota = (v: string) => (v ? Number(v) : null);
  return (
    <tbody className={l.incluir ? undefined : "importacao-fora"}>
      <tr>
        <td>
          <input type="checkbox" checked={l.incluir} onChange={(e) => mudar("incluir", e.target.checked)} aria-label={`Importar ${l.codigo}`} />
        </td>
        <td className="importacao-risco">
          {l.codigo_definitivo ? (
            <strong>{l.codigo}</strong>
          ) : (
            <input
              className={`mono importacao-codigo${CODIGO.test(l.codigo) ? "" : " campo-faltando"}`}
              value={l.codigo}
              onChange={(e) => mudar("codigo", e.target.value.trim().toUpperCase())}
              aria-label={`Código definitivo de ${l.codigo}`}
              title="ID provisório: dê o código definitivo (R-nn)"
            />
          )}
          {l.igual_ao_registrado ? <span className="importacao-selo">igual ao registrado</span> : l.ja_registrado ? <span className="importacao-selo">reavalia</span> : null}
          <span className="importacao-descricao">{l.descricao ?? "— sem descrição"}</span>
        </td>
        <td>
          <select value={l.nota_p ?? ""} onChange={(e) => mudar("nota_p", nota(e.target.value))} aria-label={`P de ${l.codigo}`} className={l.nota_p === null ? "campo-faltando" : undefined}>
            <option value="">—</option>
            {NOTAS.map((n) => (
              <option key={n}>{n}</option>
            ))}
          </select>
        </td>
        <td>
          <select value={l.nota_i ?? ""} onChange={(e) => mudar("nota_i", nota(e.target.value))} aria-label={`I de ${l.codigo}`} className={l.nota_i === null ? "campo-faltando" : undefined}>
            <option value="">—</option>
            {NOTAS.map((n) => (
              <option key={n}>{n}</option>
            ))}
          </select>
        </td>
        <td>
          <input value={l.dono ?? ""} onChange={(e) => mudar("dono", e.target.value)} aria-label={`Dono de ${l.codigo}`} placeholder="quem responde" />
        </td>
        <td>
          <select value={l.estrategia ?? ""} onChange={(e) => mudar("estrategia", e.target.value || null)} aria-label={`Estratégia de ${l.codigo}`}>
            <option value="">—</option>
            {ESTRATEGIAS.map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </td>
        <td>
          <select value={l.situacao} onChange={(e) => mudar("situacao", e.target.value)} aria-label={`Situação de ${l.codigo}`}>
            <option value="aberto">aberto</option>
            <option value="materializado">materializado</option>
            <option value="encerrado">encerrado</option>
          </select>
        </td>
        <td>
          <input type="checkbox" checked={l.com_resposta} onChange={(e) => mudar("com_resposta", e.target.checked)} aria-label={`Resposta de ${l.codigo} já implementada`} />
        </td>
      </tr>
      <tr className="importacao-origem">
        <td />
        <td colSpan={7}>
          <details open={l.problemas.length > 0}>
            <summary>
              {l.problemas.length ? (
                <span className="importacao-problemas">
                  <CircleAlert size={14} aria-hidden="true" /> {l.problemas.length} ponto(s) a conferir
                </span>
              ) : (
                "Trecho e conversões"
              )}
            </summary>
            <code className="importacao-trecho">{l.trecho}</code>
            {l.conversoes.map((c) => (
              <span key={c} className="importacao-conversao">
                {c}
              </span>
            ))}
            {l.problemas.map((p) => (
              <span key={p} className="importacao-problema">
                {p}
              </span>
            ))}
          </details>
        </td>
      </tr>
    </tbody>
  );
}
