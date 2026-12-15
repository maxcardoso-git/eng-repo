import { useQuery } from "@tanstack/react-query";
import { Gauge, LoaderCircle, Plus, Trash2, X } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";
import { createPortal } from "react-dom";
import { useNavigate } from "react-router";
import { api, ErroApi } from "../api";
import { Campo } from "../componentes/Campo";
import { Problemas } from "../componentes/Problemas";
import { numero } from "../util";
import type { ProjetoNoPeriodo } from "./consolidar";
import { dataBr } from "./formato";

type Risco = { id: string; nota_p: string; nota_i: string; dono: string; com_resposta: boolean; materializado: boolean };
type Dimensao = { farol: string; evidencia: string };

const NOTAS = ["1", "2", "3", "4", "5"];
const OUTRA = "outra";

/** Abrir o Ciclo de controle (G3) do período: os números saem do que já está registrado (medição,
 * linha de base); aqui entra o que só quem acompanha sabe — riscos reavaliados, reserva consumida,
 * escopo e qualidade com evidência. O veredito, quem calcula é o motor; quem decide é a alçada. */
export function FormCicloControle({ p, hoje, aoFechar }: { p: ProjetoNoPeriodo; hoje: string; aoFechar: () => void }) {
  const navegar = useNavigate();
  const projeto = useQuery({ queryKey: ["projeto", p.slug], queryFn: () => api.projeto(p.slug) });
  const artefatos = projeto.data?.artefatos ?? [];
  const registros = artefatos.filter((a) => a.tema === "05-riscos");
  const fontes = artefatos.filter((a) => a.tema === "07-controle-e-status" || a.tema === "04-custos");
  const atas = artefatos.filter((a) => a.tema === "08-governanca-e-decisoes");
  const cortes = [...new Set(p.medicoes.map((m) => m.data_corte))].sort().reverse();

  const [corte, setCorte] = useState(cortes[0] ?? OUTRA);
  const [outra, setOutra] = useState(hoje);
  const [gp, setGp] = useState(p.gerente);
  const [alcada, setAlcada] = useState("patrocinador / CCB");
  const [registro, setRegistro] = useState("");
  const [riscos, setRiscos] = useState<Risco[]>([]);
  const [consumo, setConsumo] = useState("");
  const [fonteConsumo, setFonteConsumo] = useState("");
  const [critico, setCritico] = useState(true);
  const [final, setFinal] = useState(false);
  const [escopo, setEscopo] = useState<Dimensao>({ farol: "", evidencia: "" });
  const [qualidade, setQualidade] = useState<Dimensao>({ farol: "", evidencia: "" });
  const [revisor, setRevisor] = useState("");
  const [fonteRevisor, setFonteRevisor] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState<ErroApi | null>(null);

  useEffect(() => {
    if (!registro && registros.length === 1) setRegistro(registros[0].ref);
  }, [registro, registros]);
  useEffect(() => {
    function tecla(ev: KeyboardEvent) {
      if (ev.key === "Escape") aoFechar();
    }
    window.addEventListener("keydown", tecla);
    return () => window.removeEventListener("keydown", tecla);
  }, [aoFechar]);

  const mudarRisco = (i: number, campo: keyof Risco, valor: string | boolean) => setRiscos((rs) => rs.map((r, k) => (k === i ? { ...r, [campo]: valor } : r)));
  const dimensao = (d: Dimensao) => (d.farol ? { farol: d.farol, evidencia: d.evidencia } : null);

  async function enviar(ev: FormEvent) {
    ev.preventDefault();
    const gasto = consumo.trim() ? numero(consumo) : null;
    if (gasto !== null && Number.isNaN(gasto)) {
      setErro(new ErroApi(0, "corrija antes de abrir", ["contingência consumida: valor em reais, ex.: 180.000"]));
      return;
    }
    setEnviando(true);
    setErro(null);
    try {
      const s = await api.iniciarControle({
        projeto: p.slug,
        data_corte: corte === OUTRA ? outra : corte,
        gp,
        alcada,
        registro_riscos: registro || null,
        riscos: riscos.map((r) => ({
          id: r.id,
          nota_p: Number(r.nota_p),
          nota_i: Number(r.nota_i),
          dono: r.dono || null,
          com_resposta: r.com_resposta,
          materializado: r.materializado,
        })),
        consumo_contingencia: gasto,
        fonte_contingencia: fonteConsumo || null,
        afeta_caminho_critico: critico,
        trecho_final: final,
        escopo: dimensao(escopo),
        qualidade: dimensao(qualidade),
        revisor_independente: revisor.trim() || null,
        fonte_assegurador: fonteRevisor || null,
      });
      aoFechar();
      void navegar(`/ritos/${s.id}`);
    } catch (e) {
      setErro(e instanceof ErroApi ? e : new ErroApi(0, String(e)));
    } finally {
      setEnviando(false);
    }
  }

  const linhaDimensao = (rotulo: string, d: Dimensao, mudar: (d: Dimensao) => void) => (
    <div className="ciclo-dimensao">
      <Campo rotulo={rotulo}>
        <select value={d.farol} onChange={(e) => mudar({ ...d, farol: e.target.value })}>
          <option value="">sem evidência (lacuna)</option>
          <option value="verde">🟢 verde</option>
          <option value="amarelo">🟡 amarelo</option>
          <option value="vermelho">🔴 vermelho</option>
        </select>
      </Campo>
      <Campo rotulo="Evidência" obrigatorio={!!d.farol} ajuda="arquivo, ata ou métrica — “ok verbal” não passa">
        <input value={d.evidencia} onChange={(e) => mudar({ ...d, evidencia: e.target.value })} required={!!d.farol} minLength={5} disabled={!d.farol} />
      </Campo>
    </div>
  );

  return createPortal(
    <div className="editor-fundo" role="presentation" onMouseDown={(e) => e.target === e.currentTarget && aoFechar()}>
      <form className="form-medicao form-ciclo" role="dialog" aria-modal="true" aria-label={`Ciclo de controle de ${p.nome}`} onSubmit={(e) => void enviar(e)}>
        <header className="editor-cabeca">
          <div>
            <p className="sobrescrito">
              <Gauge size={13} aria-hidden="true" />
              Ciclo de controle · G3
            </p>
            <h2>{p.nome}</h2>
          </div>
          <button type="button" className="botao-icone" onClick={aoFechar} aria-label="Fechar sem abrir" title="Fechar (Esc)">
            <X size={18} aria-hidden="true" />
          </button>
        </header>
        <div className="form-medicao-corpo">
          <p className="nota">
            <Gauge size={16} aria-hidden="true" />
            <span>
              Os números do período saem do que já está registrado — a medição da data de corte, a série do IDC e a linha de base. Aqui
              entra o que só quem acompanha sabe. O escritório recomenda; <strong>quem decide é a alçada</strong> (Art. 2).
            </span>
          </p>

          <fieldset className="ciclo-grupo">
            <legend>Período</legend>
            <div className="grade">
              <Campo rotulo="Data de corte" obrigatorio ajuda={cortes.length ? "as datas com medição registrada" : "nenhuma medição registrada"}>
                <select value={corte} onChange={(e) => setCorte(e.target.value)}>
                  {cortes.map((c) => (
                    <option key={c} value={c}>
                      {dataBr(c)}
                    </option>
                  ))}
                  <option value={OUTRA}>outra data (sem medição)</option>
                </select>
              </Campo>
              {corte === OUTRA && (
                <Campo rotulo="Qual data" obrigatorio>
                  <input type="date" value={outra} max={hoje} onChange={(e) => setOutra(e.target.value)} required />
                </Campo>
              )}
              <Campo rotulo="GP" obrigatorio ajuda="dono dos encaminhamentos">
                <input value={gp} onChange={(e) => setGp(e.target.value)} required />
              </Campo>
              <Campo rotulo="Quem decide o G3" obrigatorio ajuda="patrocinador, CCB — com a fonte da alçada">
                <input value={alcada} onChange={(e) => setAlcada(e.target.value)} required />
              </Campo>
            </div>
          </fieldset>

          <fieldset className="ciclo-grupo">
            <legend>Riscos e reserva</legend>
            <div className="grade">
              <Campo rotulo="Registro de riscos" ajuda={registros.length ? "o RIS reavaliado neste ciclo" : "nenhum registro de riscos (RIS) no catálogo"}>
                <select value={registro} onChange={(e) => setRegistro(e.target.value)} className="mono">
                  <option value="">—</option>
                  {registros.map((a) => (
                    <option key={a.ref} value={a.ref}>
                      {a.ref} · {a.documento}
                    </option>
                  ))}
                </select>
              </Campo>
              <Campo rotulo="Contingência consumida (R$)" ajuda={p.linha_de_base?.contingencia ? `de ${p.linha_de_base.contingencia.toLocaleString("pt-BR")} na linha de base` : "a linha de base não registra contingência"}>
                <input inputMode="decimal" value={consumo} onChange={(e) => setConsumo(e.target.value)} />
              </Campo>
              <Campo rotulo="Fonte do consumo" obrigatorio={!!consumo.trim()}>
                <select value={fonteConsumo} onChange={(e) => setFonteConsumo(e.target.value)} required={!!consumo.trim()} className="mono">
                  <option value="">—</option>
                  {fontes.map((a) => (
                    <option key={a.ref} value={a.ref}>
                      {a.ref} · {a.documento}
                    </option>
                  ))}
                </select>
              </Campo>
            </div>
            <table className="ciclo-riscos">
              <caption className="sr-only">Riscos reavaliados</caption>
              {riscos.length > 0 && (
                <thead>
                  <tr>
                    <th scope="col">ID</th>
                    <th scope="col">P</th>
                    <th scope="col">I</th>
                    <th scope="col">Dono</th>
                    <th scope="col">Com resposta</th>
                    <th scope="col">Materializado</th>
                    <th scope="col">
                      <span className="sr-only">Tirar</span>
                    </th>
                  </tr>
                </thead>
              )}
              <tbody>
                {riscos.map((r, i) => (
                  <tr key={i}>
                    <td>
                      <input aria-label="ID do risco" value={r.id} onChange={(e) => mudarRisco(i, "id", e.target.value)} required placeholder="R-07" />
                    </td>
                    <td>
                      <select aria-label="Nota de probabilidade" value={r.nota_p} onChange={(e) => mudarRisco(i, "nota_p", e.target.value)}>
                        {NOTAS.map((n) => (
                          <option key={n}>{n}</option>
                        ))}
                      </select>
                    </td>
                    <td>
                      <select aria-label="Nota de impacto" value={r.nota_i} onChange={(e) => mudarRisco(i, "nota_i", e.target.value)}>
                        {NOTAS.map((n) => (
                          <option key={n}>{n}</option>
                        ))}
                      </select>
                    </td>
                    <td>
                      <input aria-label="Dono do risco" value={r.dono} onChange={(e) => mudarRisco(i, "dono", e.target.value)} placeholder="sem dono" />
                    </td>
                    <td>
                      <input type="checkbox" aria-label="Com resposta implementada" checked={r.com_resposta} onChange={(e) => mudarRisco(i, "com_resposta", e.target.checked)} />
                    </td>
                    <td>
                      <input type="checkbox" aria-label="Materializado" checked={r.materializado} onChange={(e) => mudarRisco(i, "materializado", e.target.checked)} />
                    </td>
                    <td>
                      <button type="button" className="botao-icone-pequeno" aria-label={`Tirar ${r.id || "o risco"}`} onClick={() => setRiscos((rs) => rs.filter((_, k) => k !== i))}>
                        <Trash2 size={15} aria-hidden="true" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <button type="button" className="botao-texto" onClick={() => setRiscos((rs) => [...rs, { id: "", nota_p: "3", nota_i: "3", dono: "", com_resposta: false, materializado: false }])}>
              <Plus size={16} aria-hidden="true" /> Reavaliar um risco
            </button>
            <p className="campo-ajuda">Notas de 1 a 5. "Alto" quem diz é o motor, pelos limiares (score ≥ 12 ou impacto ≥ 4). Sem riscos reavaliados, o G3 aponta a lacuna.</p>
          </fieldset>

          <fieldset className="ciclo-grupo">
            <legend>Prazo, escopo e qualidade</legend>
            <label className="opcao">
              <input type="checkbox" checked={critico} onChange={(e) => setCritico(e.target.checked)} />
              <span>O atraso afeta o caminho crítico ou a release</span>
            </label>
            <label className="opcao">
              <input type="checkbox" checked={final} onChange={(e) => setFinal(e.target.checked)} />
              <span>Trecho final do projeto — o IDP converge a 1,0; prazo se mede por marcos</span>
            </label>
            {linhaDimensao("Escopo / entrega", escopo, setEscopo)}
            {linhaDimensao("Qualidade / aceite", qualidade, setQualidade)}
          </fieldset>

          <fieldset className="ciclo-grupo">
            <legend>Asseguração independente</legend>
            <div className="grade">
              <Campo rotulo="Revisor independente" ajuda="PMO, QA de projeto, delegado do patrocinador">
                <input value={revisor} onChange={(e) => setRevisor(e.target.value)} />
              </Campo>
              <Campo rotulo="Onde está a revisão">
                <select value={fonteRevisor} onChange={(e) => setFonteRevisor(e.target.value)} className="mono" disabled={!revisor.trim()}>
                  <option value="">—</option>
                  {atas.map((a) => (
                    <option key={a.ref} value={a.ref}>
                      {a.ref} · {a.documento}
                    </option>
                  ))}
                </select>
              </Campo>
            </div>
          </fieldset>
          {erro && <Problemas titulo={erro.message} itens={erro.problemas} />}
        </div>
        <footer className="editor-rodape">
          <div className="editor-acoes">
            <p className="cartao-ajuda">O parecer do G3 sai no catálogo; a decisão fica para a alçada, no rito.</p>
            <button type="button" className="botao-secundario" onClick={aoFechar}>
              Cancelar
            </button>
            <button type="submit" className="botao" disabled={enviando}>
              {enviando ? <LoaderCircle size={17} className="gira" aria-hidden="true" /> : <Gauge size={17} aria-hidden="true" />}
              {enviando ? "Abrindo…" : "Abrir o ciclo de controle"}
            </button>
          </div>
        </footer>
      </form>
    </div>,
    document.body,
  );
}
