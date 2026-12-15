import { useQuery, useQueryClient } from "@tanstack/react-query";
import { LoaderCircle, SlidersHorizontal, X } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";
import { createPortal } from "react-dom";
import { api, ErroApi } from "../api";
import { Campo } from "../componentes/Campo";
import { Problemas } from "../componentes/Problemas";
import { numero } from "../util";

/** Registrar a calibração do G1 (ou a ratificação na GA): só o que muda do default vai para o
 * registro, com a fonte — a ata ou o plano aprovado. Recalibrar é registrar a versão seguinte. */
export function FormCalibracao({ slug, nome, hoje, aoFechar }: { slug: string; nome: string; hoje: string; aoFechar: () => void }) {
  const cliente = useQueryClient();
  const cal = useQuery({ queryKey: ["calibracao", slug], queryFn: () => api.calibracao(slug) });
  const projeto = useQuery({ queryKey: ["projeto", slug], queryFn: () => api.projeto(slug) });
  const fontes = (projeto.data?.artefatos ?? []).filter((a) => ["08-governanca-e-decisoes", "04-custos", "05-riscos"].includes(a.tema) && a.aprovador);
  const [valores, setValores] = useState<Record<string, string>>({});
  const [cadencia, setCadencia] = useState("");
  const [desde, setDesde] = useState(hoje);
  const [fonte, setFonte] = useState("");
  const [motivo, setMotivo] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState<ErroApi | null>(null);
  const br = (v: number) => String(v).replace(".", ",");

  useEffect(() => {
    if (!cal.data) return;
    const atuais = { ...cal.data.defaults, ...(cal.data.atual?.valores ?? {}) };
    setValores(Object.fromEntries(Object.entries(atuais).map(([k, v]) => [k, br(v)])));
    setCadencia(String(cal.data.atual?.cadencia_dias ?? 30));
  }, [cal.data]);
  useEffect(() => {
    function tecla(ev: KeyboardEvent) {
      if (ev.key === "Escape") aoFechar();
    }
    window.addEventListener("keydown", tecla);
    return () => window.removeEventListener("keydown", tecla);
  }, [aoFechar]);

  async function enviar(ev: FormEvent) {
    ev.preventDefault();
    if (!cal.data) return;
    const mudados: Record<string, number> = {};
    const ruins: string[] = [];
    for (const [k, texto] of Object.entries(valores)) {
      const v = numero(texto);
      if (v === null || Number.isNaN(v)) ruins.push(cal.data.parametros[k] ?? k);
      else if (Math.abs(v - cal.data.defaults[k]) > 1e-9) mudados[k] = v;
    }
    if (ruins.length) {
      setErro(new ErroApi(0, "corrija antes de registrar", ruins.map((r) => `${r}: número, ex.: 0,93`)));
      return;
    }
    const dias = Number(cadencia);
    setEnviando(true);
    setErro(null);
    try {
      await api.registrarCalibracao(slug, {
        valores: mudados,
        cadencia_dias: dias && dias !== 30 ? dias : null,
        vigente_desde: desde,
        fonte,
        motivo,
      });
      void cliente.invalidateQueries({ queryKey: ["painel"] });
      void cliente.invalidateQueries({ queryKey: ["calibracao", slug] });
      aoFechar();
    } catch (e) {
      setErro(e instanceof ErroApi ? e : new ErroApi(0, String(e)));
    } finally {
      setEnviando(false);
    }
  }

  return createPortal(
    <div className="editor-fundo" role="presentation" onMouseDown={(e) => e.target === e.currentTarget && aoFechar()}>
      <form className="form-medicao" role="dialog" aria-modal="true" aria-label={`Calibração de ${nome}`} onSubmit={(e) => void enviar(e)}>
        <header className="editor-cabeca">
          <div>
            <p className="sobrescrito">
              <SlidersHorizontal size={13} aria-hidden="true" />
              Calibração do G1{cal.data?.atual ? ` — versão ${cal.data.atual.versao + 1}` : ""}
            </p>
            <h2>{nome}</h2>
          </div>
          <button type="button" className="botao-icone" onClick={aoFechar} aria-label="Fechar sem registrar" title="Fechar (Esc)">
            <X size={18} aria-hidden="true" />
          </button>
        </header>
        <div className="form-medicao-corpo">
          <p className="nota">
            <SlidersHorizontal size={16} aria-hidden="true" />
            <span>
              Os números do método são <strong>defaults</strong>. No G1 (ou na GA, em projeto assumido) eles se calibram com o patrocinador; aqui se
              registra o que foi aprovado, com a ata ou o plano. Só o que muda do default entra no registro.
            </span>
          </p>
          <div className="grade grade-calibracao">
            {cal.data &&
              Object.entries(cal.data.parametros).map(([k, rotulo]) => (
                <Campo key={k} rotulo={rotulo} ajuda={`default ${br(cal.data.defaults[k])}`}>
                  <input inputMode="decimal" value={valores[k] ?? ""} onChange={(e) => setValores((v) => ({ ...v, [k]: e.target.value }))} required />
                </Campo>
              ))}
            <Campo rotulo="Cadência de controle (dias)" ajuda="default 30 (mensal)">
              <input inputMode="numeric" value={cadencia} onChange={(e) => setCadencia(e.target.value)} />
            </Campo>
          </div>
          <div className="grade">
            <Campo rotulo="Vale desde" obrigatorio>
              <input type="date" value={desde} max={hoje} onChange={(e) => setDesde(e.target.value)} required />
            </Campo>
            <Campo rotulo="Fonte (aprovada)" obrigatorio ajuda={fontes.length ? "a ata do G1/GA ou o plano de custos/riscos" : "nenhuma ata ou plano aprovado no catálogo"}>
              <select value={fonte} onChange={(e) => setFonte(e.target.value)} required className="mono">
                <option value="">—</option>
                {fontes.map((a) => (
                  <option key={a.ref} value={a.ref}>
                    {a.ref} · {a.documento}
                  </option>
                ))}
              </select>
            </Campo>
          </div>
          <Campo rotulo="Por que estes números" obrigatorio largo>
            <textarea rows={2} value={motivo} onChange={(e) => setMotivo(e.target.value)} required minLength={10} />
          </Campo>
          {erro && <Problemas titulo={erro.message} itens={erro.problemas} />}
        </div>
        <footer className="editor-rodape">
          <div className="editor-acoes">
            <p className="cartao-ajuda">Calibração registrada não se reescreve: recalibrar é a versão seguinte.</p>
            <button type="button" className="botao-secundario" onClick={aoFechar}>
              Cancelar
            </button>
            <button type="submit" className="botao" disabled={enviando || !cal.data}>
              {enviando ? <LoaderCircle size={17} className="gira" aria-hidden="true" /> : <SlidersHorizontal size={17} aria-hidden="true" />}
              {enviando ? "Registrando…" : "Registrar a calibração"}
            </button>
          </div>
        </footer>
      </form>
    </div>,
    document.body,
  );
}
