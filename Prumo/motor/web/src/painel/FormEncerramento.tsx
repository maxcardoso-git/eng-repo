import { useQuery } from "@tanstack/react-query";
import { Archive, LoaderCircle, Plus, Trash2, X } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";
import { createPortal } from "react-dom";
import { useNavigate } from "react-router";
import { api, ErroApi } from "../api";
import { Campo } from "../componentes/Campo";
import { Problemas } from "../componentes/Problemas";
import type { ProjetoNoPeriodo } from "./consolidar";

type Licao = { licao: string; acao: string; dono: string };

/** Abrir o Encerramento (G4): o retrato final sai do registro (entregas, custo real × base, marcos,
 * riscos, reserva); aqui entra o que só quem fecha sabe — a revisão de benefício (ou quem mede,
 * quando e com qual métrica), as lições, o dono operacional de cada risco residual, contratos. */
export function FormEncerramento({ p, hoje, aoFechar }: { p: ProjetoNoPeriodo; hoje: string; aoFechar: () => void }) {
  const navegar = useNavigate();
  const projeto = useQuery({ queryKey: ["projeto", p.slug], queryFn: () => api.projeto(p.slug) });
  const documentos = (projeto.data?.artefatos ?? []).filter((a) => a.tema === "01-iniciacao" || a.tema === "02-qualificacao");
  const abertos = p.riscos.itens.filter((r) => r.situacao === "aberto");
  const [alcance, setAlcance] = useState<"projeto" | "fase">("projeto");
  const [data, setData] = useState(hoje);
  const [gp, setGp] = useState(p.gerente);
  const [alcada, setAlcada] = useState("patrocinador");
  const [medido, setMedido] = useState(false);
  const [beneficio, setBeneficio] = useState({ business_case: "", resultado: "", quem_mede: "", quando: "", metrica: "" });
  const [licoes, setLicoes] = useState<Licao[]>([]);
  const [donos, setDonos] = useState<Record<string, string>>({});
  const [contratos, setContratos] = useState("");
  const [reserva, setReserva] = useState("");
  const [transferencia, setTransferencia] = useState("");
  const [revisor, setRevisor] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState<ErroApi | null>(null);
  const b = (k: keyof typeof beneficio, v: string) => setBeneficio((x) => ({ ...x, [k]: v }));

  useEffect(() => {
    function tecla(ev: KeyboardEvent) {
      if (ev.key === "Escape") aoFechar();
    }
    window.addEventListener("keydown", tecla);
    return () => window.removeEventListener("keydown", tecla);
  }, [aoFechar]);

  async function enviar(ev: FormEvent) {
    ev.preventDefault();
    setEnviando(true);
    setErro(null);
    try {
      const s = await api.iniciarEncerramento({
        projeto: p.slug,
        alcance,
        data,
        gp,
        alcada,
        beneficio: {
          business_case: beneficio.business_case || null,
          resultado: medido ? beneficio.resultado : null,
          quem_mede: medido ? null : beneficio.quem_mede || null,
          quando: medido ? null : beneficio.quando || null,
          metrica: medido ? null : beneficio.metrica || null,
        },
        licoes,
        residuais: Object.entries(donos)
          .filter(([, v]) => v.trim())
          .map(([codigo, dono_operacional]) => ({ codigo, dono_operacional })),
        contratos: contratos.trim() || null,
        reserva_nao_usada: reserva || null,
        transferencia: transferencia.trim() || null,
        revisor_independente: revisor.trim() || null,
      });
      aoFechar();
      void navegar(`/ritos/${s.id}`);
    } catch (e) {
      setErro(e instanceof ErroApi ? e : new ErroApi(0, String(e)));
    } finally {
      setEnviando(false);
    }
  }

  return createPortal(
    <div className="editor-fundo" role="presentation" onMouseDown={(e) => e.target === e.currentTarget && aoFechar()}>
      <form className="form-medicao form-ciclo" role="dialog" aria-modal="true" aria-label={`Encerramento de ${p.nome}`} onSubmit={(e) => void enviar(e)}>
        <header className="editor-cabeca">
          <div>
            <p className="sobrescrito">
              <Archive size={13} aria-hidden="true" />
              Encerramento · G4
            </p>
            <h2>{p.nome}</h2>
          </div>
          <button type="button" className="botao-icone" onClick={aoFechar} aria-label="Fechar sem abrir" title="Fechar (Esc)">
            <X size={18} aria-hidden="true" />
          </button>
        </header>
        <div className="form-medicao-corpo">
          <p className="nota">
            <Archive size={16} aria-hidden="true" />
            <span>
              Entregas, custo real × linha de base, marcos, riscos e reserva saem do que está registrado. <strong>A revisão de benefício não é opcional</strong>:
              sem o resultado, ou sem quem mede, quando e com qual métrica, o projeto não encerra.
            </span>
          </p>

          <fieldset className="ciclo-grupo">
            <legend>Encerramento</legend>
            <div className="grade">
              <Campo rotulo="O que encerra" obrigatorio>
                <select value={alcance} onChange={(e) => setAlcance(e.target.value as "projeto" | "fase")}>
                  <option value="projeto">o projeto</option>
                  <option value="fase">uma fase</option>
                </select>
              </Campo>
              <Campo rotulo="Data" obrigatorio>
                <input type="date" value={data} max={hoje} onChange={(e) => setData(e.target.value)} required />
              </Campo>
              <Campo rotulo="GP" obrigatorio>
                <input value={gp} onChange={(e) => setGp(e.target.value)} required />
              </Campo>
              <Campo rotulo="Quem decide o G4" obrigatorio>
                <input value={alcada} onChange={(e) => setAlcada(e.target.value)} required />
              </Campo>
            </div>
          </fieldset>

          <fieldset className="ciclo-grupo">
            <legend>Revisão de benefício</legend>
            <div className="grade">
              <Campo rotulo="Business case" ajuda="o documento contra o qual se mede">
                <select value={beneficio.business_case} onChange={(e) => b("business_case", e.target.value)} className="mono">
                  <option value="">—</option>
                  {documentos.map((a) => (
                    <option key={a.ref} value={a.ref}>
                      {a.ref} · {a.documento}
                    </option>
                  ))}
                </select>
              </Campo>
              <label className="opcao opcao-contratual">
                <input type="checkbox" checked={medido} onChange={(e) => setMedido(e.target.checked)} />
                <span>O benefício já é medível</span>
              </label>
            </div>
            {medido ? (
              <Campo rotulo="Resultado obtido" obrigatorio largo ajuda="o que foi obtido contra o prometido, com a evidência">
                <textarea rows={2} value={beneficio.resultado} onChange={(e) => b("resultado", e.target.value)} required />
              </Campo>
            ) : (
              <div className="grade">
                <Campo rotulo="Quem mede" ajuda="um nome">
                  <input value={beneficio.quem_mede} onChange={(e) => b("quem_mede", e.target.value)} />
                </Campo>
                <Campo rotulo="Quando">
                  <input type="date" value={beneficio.quando} min={data} onChange={(e) => b("quando", e.target.value)} />
                </Campo>
                <Campo rotulo="Com qual métrica">
                  <input value={beneficio.metrica} onChange={(e) => b("metrica", e.target.value)} />
                </Campo>
              </div>
            )}
          </fieldset>

          <fieldset className="ciclo-grupo">
            <legend>Lições aprendidas</legend>
            {licoes.map((l, i) => (
              <div key={i} className="grade linha-licao">
                <Campo rotulo="Lição" obrigatorio>
                  <input value={l.licao} onChange={(e) => setLicoes((ls) => ls.map((x, k) => (k === i ? { ...x, licao: e.target.value } : x)))} required minLength={10} />
                </Campo>
                <Campo rotulo="O que muda (ação)" obrigatorio>
                  <input value={l.acao} onChange={(e) => setLicoes((ls) => ls.map((x, k) => (k === i ? { ...x, acao: e.target.value } : x)))} required minLength={5} />
                </Campo>
                <Campo rotulo="Dono" obrigatorio>
                  <input value={l.dono} onChange={(e) => setLicoes((ls) => ls.map((x, k) => (k === i ? { ...x, dono: e.target.value } : x)))} required />
                </Campo>
                <button type="button" className="botao-icone-pequeno" aria-label="Tirar a lição" onClick={() => setLicoes((ls) => ls.filter((_, k) => k !== i))}>
                  <Trash2 size={15} aria-hidden="true" />
                </button>
              </div>
            ))}
            <button type="button" className="botao-texto" onClick={() => setLicoes((ls) => [...ls, { licao: "", acao: "", dono: "" }])}>
              <Plus size={16} aria-hidden="true" /> Registrar uma lição
            </button>
          </fieldset>

          {abertos.length > 0 && (
            <fieldset className="ciclo-grupo">
              <legend>Riscos residuais — dono na operação</legend>
              <div className="grade">
                {abertos.map((r) => (
                  <Campo key={r.codigo} rotulo={`${r.codigo} · ${r.descricao.slice(0, 40)}`}>
                    <input value={donos[r.codigo] ?? ""} placeholder="quem assume na operação" onChange={(e) => setDonos((d) => ({ ...d, [r.codigo]: e.target.value }))} />
                  </Campo>
                ))}
              </div>
            </fieldset>
          )}

          <fieldset className="ciclo-grupo">
            <legend>Contratos, reserva e acervo</legend>
            <Campo rotulo="Contratos e pleitos" largo ajuda="encerrados, ou o estado explícito, com a fonte">
              <input value={contratos} onChange={(e) => setContratos(e.target.value)} />
            </Campo>
            <div className="grade">
              <Campo rotulo="Reserva não usada">
                <select value={reserva} onChange={(e) => setReserva(e.target.value)}>
                  <option value="">—</option>
                  <option value="devolver">devolver</option>
                  <option value="registrar">registrar</option>
                </select>
              </Campo>
              <Campo rotulo="Destino do acervo">
                <input value={transferencia} onChange={(e) => setTransferencia(e.target.value)} />
              </Campo>
              <Campo rotulo="Revisor independente">
                <input value={revisor} onChange={(e) => setRevisor(e.target.value)} />
              </Campo>
            </div>
          </fieldset>
          {erro && <Problemas titulo={erro.message} itens={erro.problemas} />}
        </div>
        <footer className="editor-rodape">
          <div className="editor-acoes">
            <p className="cartao-ajuda">O relatório final sai no catálogo; a decisão fica para a alçada, no rito.</p>
            <button type="button" className="botao-secundario" onClick={aoFechar}>
              Cancelar
            </button>
            <button type="submit" className="botao" disabled={enviando}>
              {enviando ? <LoaderCircle size={17} className="gira" aria-hidden="true" /> : <Archive size={17} aria-hidden="true" />}
              {enviando ? "Abrindo…" : "Abrir o encerramento"}
            </button>
          </div>
        </footer>
      </form>
    </div>,
    document.body,
  );
}
