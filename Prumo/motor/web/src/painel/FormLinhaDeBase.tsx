import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Landmark, LoaderCircle, X } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";
import { createPortal } from "react-dom";
import { api, ErroApi } from "../api";
import { Campo } from "../componentes/Campo";
import { Problemas } from "../componentes/Problemas";
import type { LinhaDeBase } from "../tipos";
import { numero } from "../util";
import { reaisCheio } from "./formato";

/** Registrar a linha de base de custo. A versão 1 sai do documento de custos aprovado; mudar a base
 * (versão 2 em diante) pede também a ata da decisão — quem decide é a alçada, aqui só se registra. */
export function FormLinhaDeBase({ slug, nome, hoje, atual, aoFechar }: { slug: string; nome: string; hoje: string; atual: LinhaDeBase | null; aoFechar: () => void }) {
  const cliente = useQueryClient();
  const projeto = useQuery({ queryKey: ["projeto", slug], queryFn: () => api.projeto(slug) });
  const artefatos = projeto.data?.artefatos ?? [];
  const custos = artefatos.filter((a) => a.tema === "04-custos");
  const aprovados = custos.filter((a) => a.aprovador);
  const atas = artefatos.filter((a) => a.tema === "08-governanca-e-decisoes");
  const versao = (atual?.versao ?? 0) + 1;
  const mudanca = versao > 1;
  const [f, setF] = useState({
    ont: atual ? String(atual.ont).replace(".", ",") : "",
    contingencia: atual?.contingencia !== null && atual?.contingencia !== undefined ? String(atual.contingencia).replace(".", ",") : "",
    vigente_desde: hoje,
    fonte: "",
    decisao: "",
    motivo: "",
  });
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState<ErroApi | null>(null);
  const mudar = (k: keyof typeof f, v: string) => setF((x) => ({ ...x, [k]: v }));

  useEffect(() => {
    function tecla(ev: KeyboardEvent) {
      if (ev.key === "Escape") aoFechar();
    }
    window.addEventListener("keydown", tecla);
    return () => window.removeEventListener("keydown", tecla);
  }, [aoFechar]);

  async function enviar(ev: FormEvent) {
    ev.preventDefault();
    const ont = numero(f.ont);
    const contingencia = f.contingencia.trim() ? numero(f.contingencia) : null;
    if (ont === null || Number.isNaN(ont) || (contingencia !== null && Number.isNaN(contingencia))) {
      setErro(new ErroApi(0, "corrija antes de registrar", ["ONT e contingência: valor em reais, ex.: 2.000.000 ou 2000000,00"]));
      return;
    }
    setEnviando(true);
    setErro(null);
    try {
      await api.registrarLinhaDeBase(slug, {
        ont,
        contingencia,
        vigente_desde: f.vigente_desde,
        fonte: f.fonte,
        decisao: f.decisao || null,
        motivo: f.motivo,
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
      <form className="form-medicao" role="dialog" aria-modal="true" aria-label={`Linha de base de ${nome}`} onSubmit={(e) => void enviar(e)}>
        <header className="editor-cabeca">
          <div>
            <p className="sobrescrito">
              <Landmark size={13} aria-hidden="true" />
              {mudanca ? `Linha de base — versão ${versao}` : "Linha de base de custo"}
            </p>
            <h2>{nome}</h2>
          </div>
          <button type="button" className="botao-icone" onClick={aoFechar} aria-label="Fechar sem registrar" title="Fechar (Esc)">
            <X size={18} aria-hidden="true" />
          </button>
        </header>
        <div className="form-medicao-corpo">
          <p className="nota">
            <Landmark size={16} aria-hidden="true" />
            <span>
              {mudanca ? (
                <>
                  Mudar a linha de base pede <strong>a ata da decisão que a aprovou</strong> e a versão nova do documento de custos. A
                  versão {atual?.versao} ({reaisCheio(atual?.ont)}) continua no histórico; a nova vale daqui para a frente.
                </>
              ) : (
                <>
                  A primeira versão sai do <strong>documento de custos aprovado</strong>. Depois dela, o ONT das medições vem daqui e
                  só muda com decisão registrada.
                </>
              )}
            </span>
          </p>
          <div className="grade">
            <Campo
              rotulo="Documento de custos (aprovado)"
              obrigatorio
              ajuda={aprovados.length ? "a linha de base de onde o ONT sai" : custos.length ? "nenhum documento de custos aprovado ainda" : "nenhum documento de custos (CUS) no catálogo"}
            >
              <select value={f.fonte} onChange={(e) => mudar("fonte", e.target.value)} required className="mono">
                <option value="">—</option>
                {aprovados.map((a) => (
                  <option key={a.ref} value={a.ref}>
                    {a.ref} · {a.documento}
                  </option>
                ))}
              </select>
            </Campo>
            <Campo rotulo="Ata da decisão" obrigatorio={mudanca} ajuda={
                !mudanca
                  ? "opcional na primeira versão"
                  : atas.length
                    ? "a decisão (GOV) que aprovou a mudança"
                    : "nenhuma ata (GOV) no catálogo: a decisão é registrada antes da mudança"
              }>
              <select value={f.decisao} onChange={(e) => mudar("decisao", e.target.value)} required={mudanca} className="mono">
                <option value="">—</option>
                {atas.map((a) => (
                  <option key={a.ref} value={a.ref}>
                    {a.ref} · {a.documento}
                  </option>
                ))}
              </select>
            </Campo>
          </div>
          <div className="grade grade-numeros">
            <Campo rotulo="ONT — orçamento no término (R$)" obrigatorio>
              <input inputMode="decimal" value={f.ont} onChange={(e) => mudar("ont", e.target.value)} required />
            </Campo>
            <Campo rotulo="Contingência (R$)" ajuda="a reserva que a base carrega, se houver">
              <input inputMode="decimal" value={f.contingencia} onChange={(e) => mudar("contingencia", e.target.value)} />
            </Campo>
            <Campo rotulo="Vale desde" obrigatorio>
              <input type="date" value={f.vigente_desde} max={hoje} min={atual?.vigente_desde} onChange={(e) => mudar("vigente_desde", e.target.value)} required />
            </Campo>
          </div>
          <Campo rotulo={mudanca ? "Por que a base muda" : "De onde vem esta base"} obrigatorio largo ajuda="o que vai para o histórico, ao lado da decisão">
            <textarea rows={2} value={f.motivo} onChange={(e) => mudar("motivo", e.target.value)} required minLength={10} />
          </Campo>
          {erro && <Problemas titulo={erro.message} itens={erro.problemas} />}
        </div>
        <footer className="editor-rodape">
          <div className="editor-acoes">
            <p className="cartao-ajuda">Versão registrada não se reescreve: mudar é registrar a seguinte.</p>
            <button type="button" className="botao-secundario" onClick={aoFechar}>
              Cancelar
            </button>
            <button type="submit" className="botao" disabled={enviando}>
              {enviando ? <LoaderCircle size={17} className="gira" aria-hidden="true" /> : <Landmark size={17} aria-hidden="true" />}
              {enviando ? "Registrando…" : mudanca ? `Registrar a versão ${versao}` : "Registrar a linha de base"}
            </button>
          </div>
        </footer>
      </form>
    </div>,
    document.body,
  );
}
