import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ClipboardCheck, LoaderCircle, X } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";
import { createPortal } from "react-dom";
import { Link } from "react-router";
import { api, ErroApi } from "../api";
import { Campo } from "../componentes/Campo";
import { Problemas } from "../componentes/Problemas";
import type { LinhaDeBase, MedicaoPainel } from "../tipos";
import { idDaRef, numero } from "../util";
import { vigenteEm } from "./consolidar";
import { dataBr, reaisCheio } from "./formato";

/** Quando cada fórmula de ENT se aplica (prumo-custos, controle e desenvolvimento §4.2). */
const QUANDO: Record<string, string> = {
  DESEMPENHO_ATUAL: "O desempenho de custo de até aqui deve continuar.",
  DESVIO_PONTUAL: "O desvio foi pontual; o que falta segue o orçado.",
  BOTTOM_UP: "Quem executa reestimou o que falta, item a item.",
  CUSTO_E_PRAZO: "O atraso também pressiona o custo: prazo e custo juntos.",
};

const ROTULO_DA_FORMULA: Record<string, string> = {
  DESEMPENHO_ATUAL: "Desempenho atual",
  DESVIO_PONTUAL: "Desvio pontual",
  BOTTOM_UP: "Reestimativa (bottom-up)",
  CUSTO_E_PRAZO: "Custo e prazo",
};

/** Registrar a medição do período: os números saem do status (CTL) e a fórmula do ENT vem com o
 * porquê (Art. 6). Os índices, quem calcula é o motor. */
export function FormMedicao({
  slug,
  nome,
  hoje,
  formulas,
  ultima,
  linhas,
  vaPelasEntregas = null,
  aoFechar,
}: {
  slug: string;
  nome: string;
  hoje: string;
  formulas: Record<string, string>;
  ultima: MedicaoPainel | null;
  linhas: LinhaDeBase[];
  /** Com entregas cobrindo o ONT: o VA vem da regra de medição delas (hoje: este valor). */
  vaPelasEntregas?: number | null;
  aoFechar: () => void;
}) {
  const cliente = useQueryClient();
  const projeto = useQuery({ queryKey: ["projeto", slug], queryFn: () => api.projeto(slug) });
  const status = (projeto.data?.artefatos ?? []).filter((a) => a.tema === "07-controle-e-status");
  const [f, setF] = useState({
    data_corte: hoje,
    vp: "",
    va: "",
    cr: "",
    ont: ultima ? String(ultima.ont).replace(".", ",") : "",
    fonte: "",
    formula_ent: ultima?.formula_ent ?? "DESEMPENHO_ATUAL",
    justificativa_ent: "",
    ept_bottom_up: "",
    observacao: "",
  });
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState<ErroApi | null>(null);
  const mudar = (k: keyof typeof f, v: string) => setF((x) => ({ ...x, [k]: v }));
  // com linha de base vigente na data de corte, o ONT vem dela — não se digita
  const base = f.data_corte ? vigenteEm(linhas, f.data_corte) : null;

  useEffect(() => {
    function tecla(ev: KeyboardEvent) {
      if (ev.key === "Escape") aoFechar();
    }
    window.addEventListener("keydown", tecla);
    return () => window.removeEventListener("keydown", tecla);
  }, [aoFechar]);

  async function enviar(ev: FormEvent) {
    ev.preventDefault();
    const nums: Record<string, number | null> = { vp: numero(f.vp), cr: numero(f.cr) };
    if (vaPelasEntregas === null) nums.va = numero(f.va);
    if (!base) nums.ont = numero(f.ont);
    const ruins = Object.entries(nums).filter(([, v]) => v === null || Number.isNaN(v)).map(([k]) => k.toUpperCase());
    if (ruins.length) {
      setErro(new ErroApi(0, "corrija antes de registrar", [`${ruins.join(", ")}: valor em reais, ex.: 680.000 ou 680000,00`]));
      return;
    }
    setEnviando(true);
    setErro(null);
    try {
      await api.registrarMedicao(slug, {
        data_corte: f.data_corte,
        ...nums,
        fonte: f.fonte,
        formula_ent: f.formula_ent,
        justificativa_ent: f.justificativa_ent,
        ept_bottom_up: f.formula_ent === "BOTTOM_UP" ? numero(f.ept_bottom_up) : null,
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

  // portal: o cartão do projeto em foco anima com transform, o que prenderia um position:fixed
  return createPortal(
    <div className="editor-fundo" role="presentation" onMouseDown={(e) => e.target === e.currentTarget && aoFechar()}>
      <form className="form-medicao" role="dialog" aria-modal="true" aria-label={`Registrar medição de ${nome}`} onSubmit={(e) => void enviar(e)}>
        <header className="editor-cabeca">
          <div>
            <p className="sobrescrito">
              <ClipboardCheck size={13} aria-hidden="true" />
              Medição do período
            </p>
            <h2>{nome}</h2>
          </div>
          <button type="button" className="botao-icone" onClick={aoFechar} aria-label="Fechar sem registrar" title="Fechar (Esc)">
            <X size={18} aria-hidden="true" />
          </button>
        </header>
        <div className="form-medicao-corpo">
          <p className="nota">
            <ClipboardCheck size={16} aria-hidden="true" />
            <span>
              Valores <strong>acumulados até a data de corte</strong>, copiados do status do período. O motor calcula IDC, IDP,
              ENT, EPT, VNT e IDPT — ninguém digita um índice.
            </span>
          </p>
          <div className="grade">
            <Campo rotulo="Data de corte" obrigatorio>
              <input type="date" value={f.data_corte} max={hoje} onChange={(e) => mudar("data_corte", e.target.value)} required />
            </Campo>
            <Campo rotulo="Fonte (status do período)" obrigatorio ajuda={status.length ? "o CTL de onde os números saíram" : "nenhum status (CTL) no catálogo"}>
              <select value={f.fonte} onChange={(e) => mudar("fonte", e.target.value)} required className="mono">
                <option value="">—</option>
                {status.map((a) => (
                  <option key={a.ref} value={a.ref}>
                    {a.ref} · {a.documento}
                  </option>
                ))}
              </select>
            </Campo>
          </div>
          <div className="grade grade-numeros">
            <Campo rotulo="VP — valor planejado (R$)" obrigatorio>
              <input inputMode="decimal" value={f.vp} onChange={(e) => mudar("vp", e.target.value)} required />
            </Campo>
            {vaPelasEntregas !== null ? (
              <div className="campo campo-fixo">
                <span className="campo-rotulo">VA — das entregas</span>
                <strong>pela regra de medição</strong>
                <span className="campo-ajuda">
                  As entregas cobrem o ONT: o VA da data de corte sai da regra de cada uma (hoje, {reaisCheio(vaPelasEntregas)}). Avanço se
                  registra na entrega.
                </span>
              </div>
            ) : (
              <Campo rotulo="VA — valor agregado (R$)" obrigatorio>
                <input inputMode="decimal" value={f.va} onChange={(e) => mudar("va", e.target.value)} required />
              </Campo>
            )}
            <Campo rotulo="CR — custo real (R$)" obrigatorio>
              <input inputMode="decimal" value={f.cr} onChange={(e) => mudar("cr", e.target.value)} required />
            </Campo>
            {base ? (
              <div className="campo campo-fixo">
                <span className="campo-rotulo">ONT — da linha de base</span>
                <strong>{reaisCheio(base.ont)}</strong>
                <span className="campo-ajuda">
                  v{base.versao} · <Link to={`/projetos/${slug}/artefatos/${idDaRef(base.fonte)}`}>{base.fonte}</Link> · desde {dataBr(base.vigente_desde)}. Só muda com
                  nova versão da base, com a decisão.
                </span>
              </div>
            ) : (
              <Campo rotulo="ONT — orçamento no término (R$)" obrigatorio ajuda="sem linha de base na data de corte: o que o status declara">
                <input inputMode="decimal" value={f.ont} onChange={(e) => mudar("ont", e.target.value)} required />
              </Campo>
            )}
          </div>
          <fieldset className="campo campo-escolha">
            <legend className="campo-rotulo">
              Fórmula do ENT<abbr title="obrigatório"> *</abbr>
            </legend>
            <div className="formulas">
              {Object.entries(formulas).map(([k, expressao]) => (
                <label key={k} className="opcao opcao-formula">
                  <input type="radio" name="formula_ent" value={k} checked={f.formula_ent === k} onChange={() => mudar("formula_ent", k)} />
                  <span>
                    <strong>{ROTULO_DA_FORMULA[k] ?? k}</strong> <code>{expressao}</code>
                    <span className="campo-ajuda">{QUANDO[k]}</span>
                  </span>
                </label>
              ))}
            </div>
          </fieldset>
          {f.formula_ent === "BOTTOM_UP" && (
            <Campo rotulo="EPT reestimada por quem executa (R$)" obrigatorio>
              <input inputMode="decimal" value={f.ept_bottom_up} onChange={(e) => mudar("ept_bottom_up", e.target.value)} required />
            </Campo>
          )}
          <Campo rotulo="Por que esta fórmula" obrigatorio largo ajuda="o ENT nunca sai sem dizer qual fórmula e por quê (Art. 6)">
            <textarea rows={2} value={f.justificativa_ent} onChange={(e) => mudar("justificativa_ent", e.target.value)} required minLength={10} />
          </Campo>
          <Campo rotulo="Observação" largo>
            <input value={f.observacao} onChange={(e) => mudar("observacao", e.target.value)} />
          </Campo>
          {erro && <Problemas titulo={erro.message} itens={erro.problemas} />}
        </div>
        <footer className="editor-rodape">
          <div className="editor-acoes">
            <p className="cartao-ajuda">Registrar de novo na mesma data de corte retifica a anterior — nada se apaga.</p>
            <button type="button" className="botao-secundario" onClick={aoFechar}>
              Cancelar
            </button>
            <button type="submit" className="botao" disabled={enviando}>
              {enviando ? <LoaderCircle size={17} className="gira" aria-hidden="true" /> : <ClipboardCheck size={17} aria-hidden="true" />}
              {enviando ? "Registrando…" : "Registrar a medição"}
            </button>
          </div>
        </footer>
      </form>
    </div>,
    document.body,
  );
}
