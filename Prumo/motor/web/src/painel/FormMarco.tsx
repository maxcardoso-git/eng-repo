import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Flag, LoaderCircle, X } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";
import { createPortal } from "react-dom";
import { api, ErroApi } from "../api";
import { Campo } from "../componentes/Campo";
import { Problemas } from "../componentes/Problemas";
import type { Marco } from "../tipos";

const NOVO = "__novo";

/** Registrar um marco (pela linha de base de cronograma aprovada) ou a posição dele no status do
 * período. Mudar a data-base ou o compromisso contratual é mudar a linha de base de prazo: pede a
 * ata da decisão. */
export function FormMarco({ slug, nome, hoje, marcos, aoFechar }: { slug: string; nome: string; hoje: string; marcos: Marco[]; aoFechar: () => void }) {
  const cliente = useQueryClient();
  const projeto = useQuery({ queryKey: ["projeto", slug], queryFn: () => api.projeto(slug) });
  const artefatos = projeto.data?.artefatos ?? [];
  const cronogramas = artefatos.filter((a) => a.tema === "03-planejamento" && a.aprovador);
  const status = artefatos.filter((a) => a.tema === "07-controle-e-status" || a.tema === "03-planejamento");
  const atas = artefatos.filter((a) => a.tema === "08-governanca-e-decisoes");

  const [codigo, setCodigo] = useState(marcos[0]?.codigo ?? NOVO);
  const existente = marcos.find((m) => m.codigo === codigo) ?? null;
  const [f, setF] = useState({ codigo: "", nome: "", contratual: false, data_base: hoje, situacao: "previsto", data: hoje, data_corte: hoje, fonte: "", decisao: "", observacao: "" });
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState<ErroApi | null>(null);
  const mudar = (k: keyof typeof f, v: string | boolean) => setF((x) => ({ ...x, [k]: v }));

  useEffect(() => {
    if (existente)
      setF((x) => ({
        ...x,
        codigo: existente.codigo,
        nome: existente.nome,
        contratual: existente.contratual,
        data_base: existente.data_base,
        situacao: existente.concluido_em ? "realizado" : "previsto",
        data: existente.concluido_em ?? existente.previsto ?? existente.data_base,
      }));
    else setF((x) => ({ ...x, codigo: `M-${String(marcos.length + 1).padStart(2, "0")}`, nome: "", contratual: false, data_base: hoje, situacao: "base" }));
  }, [existente, marcos.length, hoje]);
  useEffect(() => {
    function tecla(ev: KeyboardEvent) {
      if (ev.key === "Escape") aoFechar();
    }
    window.addEventListener("keydown", tecla);
    return () => window.removeEventListener("keydown", tecla);
  }, [aoFechar]);

  const mudouBase = !!existente && (f.data_base !== existente.data_base || f.contratual !== existente.contratual);
  const fontes = existente ? status : cronogramas;

  async function enviar(ev: FormEvent) {
    ev.preventDefault();
    setEnviando(true);
    setErro(null);
    try {
      await api.registrarMarco(slug, {
        codigo: f.codigo,
        nome: f.nome,
        contratual: f.contratual,
        data_base: f.data_base,
        previsto: f.situacao === "previsto" ? f.data : null,
        concluido_em: f.situacao === "realizado" ? f.data : null,
        data_corte: f.data_corte,
        fonte: f.fonte,
        decisao: f.decisao || null,
        observacao: f.observacao.trim() || null,
      });
      void cliente.invalidateQueries({ queryKey: ["painel"] });
      aoFechar();
    } catch (e) {
      setErro(e instanceof ErroApi ? e : new ErroApi(0, String(e)));
    } finally {
      setEnviando(false);
    }
  }

  return createPortal(
    <div className="editor-fundo" role="presentation" onMouseDown={(e) => e.target === e.currentTarget && aoFechar()}>
      <form className="form-medicao" role="dialog" aria-modal="true" aria-label={`Marco de ${nome}`} onSubmit={(e) => void enviar(e)}>
        <header className="editor-cabeca">
          <div>
            <p className="sobrescrito">
              <Flag size={13} aria-hidden="true" />
              Marco do cronograma
            </p>
            <h2>{nome}</h2>
          </div>
          <button type="button" className="botao-icone" onClick={aoFechar} aria-label="Fechar sem registrar" title="Fechar (Esc)">
            <X size={18} aria-hidden="true" />
          </button>
        </header>
        <div className="form-medicao-corpo">
          <p className="nota">
            <Flag size={16} aria-hidden="true" />
            <span>
              {existente ? (
                <>
                  A posição do marco no status do período: <strong>previsto ou realizado</strong>. Mudar a data-base ou o compromisso
                  contratual é mudar a linha de base de prazo — pede a ata da decisão.
                </>
              ) : (
                <>
                  O marco entra pela <strong>linha de base de cronograma aprovada</strong>, com a data-base. Marque se é contratual: é a
                  origem de multa e de pleito.
                </>
              )}
            </span>
          </p>
          <div className="grade">
            <Campo rotulo="Marco" obrigatorio>
              <select value={codigo} onChange={(e) => setCodigo(e.target.value)}>
                {marcos.map((m) => (
                  <option key={m.codigo} value={m.codigo}>
                    {m.codigo} · {m.nome}
                  </option>
                ))}
                <option value={NOVO}>novo marco…</option>
              </select>
            </Campo>
            {!existente && (
              <Campo rotulo="Código" obrigatorio ajuda="M-01, M-02…">
                <input value={f.codigo} onChange={(e) => mudar("codigo", e.target.value)} required pattern="M-\d{2,3}" />
              </Campo>
            )}
            <Campo rotulo="Nome" obrigatorio>
              <input value={f.nome} onChange={(e) => mudar("nome", e.target.value)} required minLength={3} />
            </Campo>
          </div>
          <div className="grade">
            <Campo rotulo="Data-base" obrigatorio ajuda={existente ? `na linha de base: ${existente.data_base.split("-").reverse().join("/")}` : "a data da linha de base de cronograma"}>
              <input type="date" value={f.data_base} onChange={(e) => mudar("data_base", e.target.value)} required />
            </Campo>
            <label className="opcao opcao-contratual">
              <input type="checkbox" checked={f.contratual} onChange={(e) => mudar("contratual", e.target.checked)} />
              <span>Contratual — multa e pleito</span>
            </label>
          </div>
          {existente && (
            <fieldset className="campo campo-escolha">
              <legend className="campo-rotulo">Onde o marco está</legend>
              <div className="grade">
                <label className="opcao">
                  <input type="radio" name="situacao" checked={f.situacao === "previsto"} onChange={() => mudar("situacao", "previsto")} />
                  <span>Previsto para</span>
                </label>
                <label className="opcao">
                  <input type="radio" name="situacao" checked={f.situacao === "realizado"} onChange={() => mudar("situacao", "realizado")} />
                  <span>Realizado em</span>
                </label>
                <Campo rotulo="Data" obrigatorio>
                  <input type="date" value={f.data} max={f.situacao === "realizado" ? f.data_corte : undefined} onChange={(e) => mudar("data", e.target.value)} required />
                </Campo>
              </div>
            </fieldset>
          )}
          <div className="grade">
            <Campo rotulo={existente ? "Data do status" : "Desde"} obrigatorio>
              <input type="date" value={f.data_corte} max={hoje} onChange={(e) => mudar("data_corte", e.target.value)} required />
            </Campo>
            <Campo rotulo={existente ? "Fonte (status ou cronograma)" : "Linha de base de cronograma (aprovada)"} obrigatorio>
              <select value={f.fonte} onChange={(e) => mudar("fonte", e.target.value)} required className="mono">
                <option value="">—</option>
                {fontes.map((a) => (
                  <option key={a.ref} value={a.ref}>
                    {a.ref} · {a.documento}
                  </option>
                ))}
              </select>
            </Campo>
            {(mudouBase || f.decisao) && (
              <Campo rotulo="Ata da decisão" obrigatorio={mudouBase} ajuda={atas.length ? "a decisão (GOV) que mudou a base" : "nenhuma ata (GOV) no catálogo"}>
                <select value={f.decisao} onChange={(e) => mudar("decisao", e.target.value)} required={mudouBase} className="mono">
                  <option value="">—</option>
                  {atas.map((a) => (
                    <option key={a.ref} value={a.ref}>
                      {a.ref} · {a.documento}
                    </option>
                  ))}
                </select>
              </Campo>
            )}
          </div>
          {erro && <Problemas titulo={erro.message} itens={erro.problemas} />}
        </div>
        <footer className="editor-rodape">
          <div className="editor-acoes">
            <p className="cartao-ajuda">Posição registrada não se reescreve: a próxima vale a partir da data dela.</p>
            <button type="button" className="botao-secundario" onClick={aoFechar}>
              Cancelar
            </button>
            <button type="submit" className="botao" disabled={enviando}>
              {enviando ? <LoaderCircle size={17} className="gira" aria-hidden="true" /> : <Flag size={17} aria-hidden="true" />}
              {enviando ? "Registrando…" : existente ? "Registrar a posição" : "Registrar o marco"}
            </button>
          </div>
        </footer>
      </form>
    </div>,
    document.body,
  );
}
