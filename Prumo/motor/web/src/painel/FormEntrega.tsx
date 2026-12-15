import { useQuery, useQueryClient } from "@tanstack/react-query";
import { LoaderCircle, PackageCheck, X } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";
import { createPortal } from "react-dom";
import { api, ErroApi } from "../api";
import { Campo } from "../componentes/Campo";
import { Problemas } from "../componentes/Problemas";
import type { EntregaItem, RegraMedicao } from "../tipos";
import { numero } from "../util";

const NOVA = "__nova";
type Passo = "planejada" | "iniciada" | "percentual" | "verificada" | "aceita";

const PASSOS: Record<Passo, { rotulo: string; temas: string[]; ajuda: string }> = {
  planejada: { rotulo: "Planejada (valor e regra)", temas: ["04-custos", "03-planejamento"], ajuda: "o plano de custos ou a EAP aprovados" },
  iniciada: { rotulo: "Iniciada", temas: ["07-controle-e-status", "06-execucao-e-aceites"], ajuda: "o status ou o registro de execução" },
  percentual: { rotulo: "Percentual físico", temas: ["07-controle-e-status", "06-execucao-e-aceites"], ajuda: "a evidência do físico — verificável" },
  verificada: { rotulo: "Verificada (8.3)", temas: ["06-execucao-e-aceites", "07-controle-e-status"], ajuda: "o relatório de testes / verificação" },
  aceita: { rotulo: "Aceita (5.5)", temas: ["06-execucao-e-aceites"], ajuda: "o termo de aceite" },
};
const REGRAS: { valor: RegraMedicao; rotulo: string }[] = [
  { valor: "0/100", rotulo: "0/100 — vale só aceita" },
  { valor: "50/50", rotulo: "50/50 — metade ao iniciar, o resto no aceite" },
  { valor: "percentual", rotulo: "Percentual físico verificável" },
];

/** Um passo da vida de uma entrega. O VA reconhecido sai da regra de medição; aceite só depois da
 * verificação (8.3 → 5.5), com o nome de quem aceitou. */
export function FormEntrega({ slug, nome, hoje, entregas, aoFechar }: { slug: string; nome: string; hoje: string; entregas: EntregaItem[]; aoFechar: () => void }) {
  const cliente = useQueryClient();
  const projeto = useQuery({ queryKey: ["projeto", slug], queryFn: () => api.projeto(slug) });
  const artefatos = projeto.data?.artefatos ?? [];
  const atas = artefatos.filter((a) => a.tema === "08-governanca-e-decisoes");

  const [codigo, setCodigo] = useState(entregas.find((e) => e.situacao !== "aceita")?.codigo ?? entregas[0]?.codigo ?? NOVA);
  const existente = entregas.find((e) => e.codigo === codigo) ?? null;
  const [passo, setPasso] = useState<Passo>("planejada");
  const [f, setF] = useState({ codigo: "", nome: "", valor: "", regra: "0/100" as RegraMedicao, data: hoje, fonte: "", percentual: "", quem: "", decisao: "", observacao: "" });
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState<ErroApi | null>(null);
  const mudar = (k: keyof typeof f, v: string) => setF((x) => ({ ...x, [k]: v }));

  useEffect(() => {
    if (existente) {
      const proximo: Passo = existente.situacao === "planejada" ? (existente.regra === "percentual" ? "percentual" : "iniciada") : existente.situacao === "em_andamento" ? (existente.regra === "percentual" ? "percentual" : "verificada") : "aceita";
      setPasso(proximo);
      setF((x) => ({ ...x, codigo: existente.codigo, nome: existente.nome, valor: String(existente.valor).replace(".", ","), regra: existente.regra, fonte: "" }));
    } else {
      setPasso("planejada");
      setF((x) => ({ ...x, codigo: `E-${String(entregas.length + 1).padStart(2, "0")}`, nome: "", valor: "", regra: "0/100", fonte: "" }));
    }
  }, [existente, entregas.length]);
  useEffect(() => {
    function tecla(ev: KeyboardEvent) {
      if (ev.key === "Escape") aoFechar();
    }
    window.addEventListener("keydown", tecla);
    return () => window.removeEventListener("keydown", tecla);
  }, [aoFechar]);

  const passosPossiveis: Passo[] = existente ? ["iniciada", ...(existente.regra === "percentual" ? (["percentual"] as Passo[]) : []), "verificada", "aceita", "planejada"] : ["planejada"];
  const fontes = artefatos.filter((a) => PASSOS[passo].temas.includes(a.tema) && (passo !== "planejada" || a.aprovador));
  const replanejar = !!existente && passo === "planejada";

  async function enviar(ev: FormEvent) {
    ev.preventDefault();
    const valor = passo === "planejada" ? numero(f.valor) : null;
    const percentual = passo === "percentual" ? numero(f.percentual) : null;
    if ((passo === "planejada" && (valor === null || Number.isNaN(valor))) || (passo === "percentual" && (percentual === null || Number.isNaN(percentual)))) {
      setErro(new ErroApi(0, "corrija antes de registrar", ["valor em reais (ex.: 300.000) e percentual de 0 a 100"]));
      return;
    }
    setEnviando(true);
    setErro(null);
    try {
      await api.registrarEntrega(slug, {
        codigo: f.codigo,
        evento: passo,
        data: f.data,
        fonte: f.fonte,
        nome: passo === "planejada" ? f.nome : null,
        valor,
        regra: passo === "planejada" ? f.regra : null,
        percentual: percentual === null ? null : percentual / 100,
        quem: passo === "aceita" ? f.quem : null,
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
      <form className="form-medicao" role="dialog" aria-modal="true" aria-label={`Entrega de ${nome}`} onSubmit={(e) => void enviar(e)}>
        <header className="editor-cabeca">
          <div>
            <p className="sobrescrito">
              <PackageCheck size={13} aria-hidden="true" />
              Entrega e aceite
            </p>
            <h2>{nome}</h2>
          </div>
          <button type="button" className="botao-icone" onClick={aoFechar} aria-label="Fechar sem registrar" title="Fechar (Esc)">
            <X size={18} aria-hidden="true" />
          </button>
        </header>
        <div className="form-medicao-corpo">
          <p className="nota">
            <PackageCheck size={16} aria-hidden="true" />
            <span>
              O VA de cada entrega sai da <strong>regra de medição</strong> declarada no plano — "% que o time acha que fez" não é VA. Aceite
              só depois da verificação (8.3 → 5.5), com o nome de quem aceitou.
            </span>
          </p>
          <div className="grade">
            <Campo rotulo="Entrega" obrigatorio>
              <select value={codigo} onChange={(e) => setCodigo(e.target.value)}>
                {entregas.map((e) => (
                  <option key={e.codigo} value={e.codigo}>
                    {e.codigo} · {e.nome}
                  </option>
                ))}
                <option value={NOVA}>nova entrega…</option>
              </select>
            </Campo>
            <Campo rotulo="Passo" obrigatorio>
              <select value={passo} onChange={(e) => setPasso(e.target.value as Passo)}>
                {passosPossiveis.map((p) => (
                  <option key={p} value={p}>
                    {p === "planejada" && existente ? "Replanejar (pede a ata)" : PASSOS[p].rotulo}
                  </option>
                ))}
              </select>
            </Campo>
            <Campo rotulo="Data" obrigatorio>
              <input type="date" value={f.data} max={hoje} onChange={(e) => mudar("data", e.target.value)} required />
            </Campo>
          </div>
          {passo === "planejada" && (
            <div className="grade">
              {!existente && (
                <Campo rotulo="Código" obrigatorio ajuda="E-01, E-02…">
                  <input value={f.codigo} onChange={(e) => mudar("codigo", e.target.value)} required pattern="E-\d{2,3}" />
                </Campo>
              )}
              <Campo rotulo="Nome" obrigatorio>
                <input value={f.nome} onChange={(e) => mudar("nome", e.target.value)} required minLength={3} />
              </Campo>
              <Campo rotulo="Valor (VP do pacote, R$)" obrigatorio>
                <input inputMode="decimal" value={f.valor} onChange={(e) => mudar("valor", e.target.value)} required />
              </Campo>
              <Campo rotulo="Regra de medição do VA" obrigatorio>
                <select value={f.regra} onChange={(e) => mudar("regra", e.target.value)}>
                  {REGRAS.map((r) => (
                    <option key={r.valor} value={r.valor}>
                      {r.rotulo}
                    </option>
                  ))}
                </select>
              </Campo>
            </div>
          )}
          {passo === "percentual" && (
            <Campo rotulo="Físico verificado (%)" obrigatorio ajuda="o que a evidência mostra, não a impressão do time">
              <input inputMode="decimal" value={f.percentual} onChange={(e) => mudar("percentual", e.target.value)} required />
            </Campo>
          )}
          {passo === "aceita" && (
            <Campo rotulo="Quem aceitou" obrigatorio ajuda="aceite é nominal: quem tem a alçada do cliente">
              <input value={f.quem} onChange={(e) => mudar("quem", e.target.value)} required />
            </Campo>
          )}
          <div className="grade">
            <Campo rotulo="Fonte" obrigatorio ajuda={fontes.length ? PASSOS[passo].ajuda : `nenhum documento de ${PASSOS[passo].temas.join(" ou ")} no catálogo`}>
              <select value={f.fonte} onChange={(e) => mudar("fonte", e.target.value)} required className="mono">
                <option value="">—</option>
                {fontes.map((a) => (
                  <option key={a.ref} value={a.ref}>
                    {a.ref} · {a.documento}
                  </option>
                ))}
              </select>
            </Campo>
            {replanejar && (
              <Campo rotulo="Ata da decisão" obrigatorio ajuda="mudar valor ou regra é mudar a linha de base">
                <select value={f.decisao} onChange={(e) => mudar("decisao", e.target.value)} required className="mono">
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
            <p className="cartao-ajuda">Passo registrado não se reescreve.</p>
            <button type="button" className="botao-secundario" onClick={aoFechar}>
              Cancelar
            </button>
            <button type="submit" className="botao" disabled={enviando}>
              {enviando ? <LoaderCircle size={17} className="gira" aria-hidden="true" /> : <PackageCheck size={17} aria-hidden="true" />}
              {enviando ? "Registrando…" : "Registrar o passo"}
            </button>
          </div>
        </footer>
      </form>
    </div>,
    document.body,
  );
}
