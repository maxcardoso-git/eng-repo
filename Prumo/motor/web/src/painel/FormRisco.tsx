import { useQuery, useQueryClient } from "@tanstack/react-query";
import { LoaderCircle, ShieldAlert, X } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";
import { createPortal } from "react-dom";
import { api, ErroApi } from "../api";
import { Campo } from "../componentes/Campo";
import { Problemas } from "../componentes/Problemas";
import type { RiscoItem } from "../tipos";
import { numero } from "../util";

const NOVO = "__novo";
const NOTAS = ["1", "2", "3", "4", "5"];
const ESTRATEGIAS = ["mitigar", "evitar", "transferir", "aceitar", "explorar", "melhorar", "compartilhar"];

/** Reavaliar um risco (ou registrar uso de reserva): cada reavaliação é uma posição nova, com a
 * fonte; materializado vira questão. Uso de contingência diz de qual risco; de gerenciamento, cita a
 * decisão do patrocinador. */
export function FormRisco({ slug, nome, hoje, riscos, modo, aoFechar }: { slug: string; nome: string; hoje: string; riscos: RiscoItem[]; modo: "risco" | "reserva"; aoFechar: () => void }) {
  const cliente = useQueryClient();
  const projeto = useQuery({ queryKey: ["projeto", slug], queryFn: () => api.projeto(slug) });
  const artefatos = projeto.data?.artefatos ?? [];
  const atas = artefatos.filter((a) => a.tema === "08-governanca-e-decisoes");
  const [codigo, setCodigo] = useState(riscos[0]?.codigo ?? NOVO);
  const existente = riscos.find((r) => r.codigo === codigo) ?? null;
  const [f, setF] = useState({
    codigo: "",
    descricao: "",
    nota_p: "3",
    nota_i: "3",
    dono: "",
    estrategia: "mitigar",
    resposta: "",
    com_resposta: false,
    decisao_ccb: "",
    situacao: "aberto",
    data: hoje,
    fonte: "",
    valor: "",
    tipo: "contingencia",
    risco: riscos[0]?.codigo ?? "",
    justificativa: "",
    decisao: "",
  });
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState<ErroApi | null>(null);
  const mudar = (k: keyof typeof f, v: string | boolean) => setF((x) => ({ ...x, [k]: v }));

  useEffect(() => {
    if (modo !== "risco") return;
    if (existente)
      setF((x) => ({
        ...x,
        codigo: existente.codigo,
        descricao: existente.descricao,
        nota_p: String(existente.nota_p),
        nota_i: String(existente.nota_i),
        dono: existente.dono ?? "",
        estrategia: existente.estrategia ?? "mitigar",
        resposta: existente.resposta ?? "",
        com_resposta: existente.com_resposta,
        situacao: existente.situacao,
      }));
    else setF((x) => ({ ...x, codigo: `R-${String(riscos.length + 1).padStart(2, "0")}`, descricao: "", dono: "", resposta: "", com_resposta: false, situacao: "aberto" }));
  }, [existente, riscos.length, modo]);
  useEffect(() => {
    function tecla(ev: KeyboardEvent) {
      if (ev.key === "Escape") aoFechar();
    }
    window.addEventListener("keydown", tecla);
    return () => window.removeEventListener("keydown", tecla);
  }, [aoFechar]);

  const fontes =
    modo === "reserva"
      ? artefatos.filter((a) => ["07-controle-e-status", "08-governanca-e-decisoes", "04-custos", "05-riscos"].includes(a.tema))
      : artefatos.filter((a) => (existente ? ["05-riscos", "07-controle-e-status", "08-governanca-e-decisoes"] : ["05-riscos"]).includes(a.tema));

  async function enviar(ev: FormEvent) {
    ev.preventDefault();
    setEnviando(true);
    setErro(null);
    try {
      if (modo === "risco") {
        await api.reavaliarRisco(slug, {
          codigo: f.codigo,
          descricao: f.descricao,
          nota_p: Number(f.nota_p),
          nota_i: Number(f.nota_i),
          dono: f.dono.trim() || null,
          estrategia: f.estrategia,
          resposta: f.resposta.trim() || null,
          com_resposta: f.com_resposta,
          decisao_ccb: f.decisao_ccb || null,
          situacao: f.situacao,
          data: f.data,
          fonte: f.fonte,
        });
      } else {
        const valor = numero(f.valor);
        if (valor === null || Number.isNaN(valor)) throw new ErroApi(0, "corrija antes de registrar", ["valor em reais, ex.: 25.000"]);
        await api.usarReserva(slug, {
          data: f.data,
          valor,
          tipo: f.tipo,
          risco: f.tipo === "contingencia" ? f.risco || null : null,
          justificativa: f.justificativa,
          fonte: f.fonte,
          decisao: f.decisao || null,
        });
      }
      void cliente.invalidateQueries({ queryKey: ["painel"] });
      aoFechar();
    } catch (e) {
      setErro(e instanceof ErroApi ? e : new ErroApi(0, String(e)));
    } finally {
      setEnviando(false);
    }
  }

  const seletorDeFonte = (
    <Campo rotulo="Fonte" obrigatorio ajuda={modo === "risco" && !existente ? "o risco entra pelo registro de riscos (RIS)" : "o status, a ata ou o registro"}>
      <select value={f.fonte} onChange={(e) => mudar("fonte", e.target.value)} required className="mono">
        <option value="">—</option>
        {fontes.map((a) => (
          <option key={a.ref} value={a.ref}>
            {a.ref} · {a.documento}
          </option>
        ))}
      </select>
    </Campo>
  );

  return createPortal(
    <div className="editor-fundo" role="presentation" onMouseDown={(e) => e.target === e.currentTarget && aoFechar()}>
      <form className="form-medicao" role="dialog" aria-modal="true" aria-label={modo === "risco" ? `Reavaliar risco de ${nome}` : `Uso de reserva de ${nome}`} onSubmit={(e) => void enviar(e)}>
        <header className="editor-cabeca">
          <div>
            <p className="sobrescrito">
              <ShieldAlert size={13} aria-hidden="true" />
              {modo === "risco" ? "Reavaliação de risco" : "Uso de reserva"}
            </p>
            <h2>{nome}</h2>
          </div>
          <button type="button" className="botao-icone" onClick={aoFechar} aria-label="Fechar sem registrar" title="Fechar (Esc)">
            <X size={18} aria-hidden="true" />
          </button>
        </header>
        <div className="form-medicao-corpo">
          {modo === "risco" ? (
            <>
              <div className="grade">
                <Campo rotulo="Risco" obrigatorio>
                  <select value={codigo} onChange={(e) => setCodigo(e.target.value)}>
                    {riscos.map((r) => (
                      <option key={r.codigo} value={r.codigo}>
                        {r.codigo} · {r.descricao.slice(0, 50)}
                      </option>
                    ))}
                    <option value={NOVO}>novo risco…</option>
                  </select>
                </Campo>
                {!existente && (
                  <Campo rotulo="Código" obrigatorio ajuda="R-01, R-02…">
                    <input value={f.codigo} onChange={(e) => mudar("codigo", e.target.value)} required pattern="R-\d{2,3}" />
                  </Campo>
                )}
                <Campo rotulo="Data da reavaliação" obrigatorio>
                  <input type="date" value={f.data} max={hoje} onChange={(e) => mudar("data", e.target.value)} required />
                </Campo>
              </div>
              <Campo rotulo="Causa → evento → consequência" obrigatorio largo>
                <input value={f.descricao} onChange={(e) => mudar("descricao", e.target.value)} required minLength={5} />
              </Campo>
              <div className="grade grade-numeros">
                <Campo rotulo="Probabilidade (1–5)" obrigatorio>
                  <select value={f.nota_p} onChange={(e) => mudar("nota_p", e.target.value)}>
                    {NOTAS.map((n) => (
                      <option key={n}>{n}</option>
                    ))}
                  </select>
                </Campo>
                <Campo rotulo="Impacto (1–5)" obrigatorio ajuda="escala derivada de T">
                  <select value={f.nota_i} onChange={(e) => mudar("nota_i", e.target.value)}>
                    {NOTAS.map((n) => (
                      <option key={n}>{n}</option>
                    ))}
                  </select>
                </Campo>
                <Campo rotulo="Dono" ajuda="sem dono, o risco não está gerenciado">
                  <input value={f.dono} onChange={(e) => mudar("dono", e.target.value)} />
                </Campo>
                <Campo rotulo="Situação" obrigatorio>
                  <select value={f.situacao} onChange={(e) => mudar("situacao", e.target.value)}>
                    <option value="aberto">aberto</option>
                    <option value="materializado">materializado (vira questão)</option>
                    <option value="encerrado">encerrado</option>
                  </select>
                </Campo>
              </div>
              <div className="grade">
                <Campo rotulo="Estratégia">
                  <select value={f.estrategia} onChange={(e) => mudar("estrategia", e.target.value)}>
                    {ESTRATEGIAS.map((e) => (
                      <option key={e}>{e}</option>
                    ))}
                  </select>
                </Campo>
                <Campo rotulo="Resposta (ação)">
                  <input value={f.resposta} onChange={(e) => mudar("resposta", e.target.value)} />
                </Campo>
                <label className="opcao opcao-contratual">
                  <input type="checkbox" checked={f.com_resposta} onChange={(e) => mudar("com_resposta", e.target.checked)} />
                  <span>Resposta implementada</span>
                </label>
              </div>
              <div className="grade">
                {seletorDeFonte}
                <Campo rotulo="Aceito sem resposta pelo CCB" ajuda="a ata (GOV), se houver">
                  <select value={f.decisao_ccb} onChange={(e) => mudar("decisao_ccb", e.target.value)} className="mono">
                    <option value="">—</option>
                    {atas.map((a) => (
                      <option key={a.ref} value={a.ref}>
                        {a.ref} · {a.documento}
                      </option>
                    ))}
                  </select>
                </Campo>
              </div>
            </>
          ) : (
            <>
              <p className="nota">
                <ShieldAlert size={16} aria-hidden="true" />
                <span>
                  Contingência é para risco identificado — diga qual. Reserva de gerenciamento é do patrocinador: cite a decisão. Reserva se
                  compara ao avanço, não ao calendário.
                </span>
              </p>
              <div className="grade grade-numeros">
                <Campo rotulo="Tipo" obrigatorio>
                  <select value={f.tipo} onChange={(e) => mudar("tipo", e.target.value)}>
                    <option value="contingencia">contingência</option>
                    <option value="gerenciamento">gerenciamento</option>
                  </select>
                </Campo>
                {f.tipo === "contingencia" && (
                  <Campo rotulo="Risco" obrigatorio>
                    <select value={f.risco} onChange={(e) => mudar("risco", e.target.value)} required>
                      <option value="">—</option>
                      {riscos.map((r) => (
                        <option key={r.codigo} value={r.codigo}>
                          {r.codigo}
                        </option>
                      ))}
                    </select>
                  </Campo>
                )}
                <Campo rotulo="Valor (R$)" obrigatorio>
                  <input inputMode="decimal" value={f.valor} onChange={(e) => mudar("valor", e.target.value)} required />
                </Campo>
                <Campo rotulo="Data" obrigatorio>
                  <input type="date" value={f.data} max={hoje} onChange={(e) => mudar("data", e.target.value)} required />
                </Campo>
              </div>
              <Campo rotulo="Justificativa" obrigatorio largo>
                <input value={f.justificativa} onChange={(e) => mudar("justificativa", e.target.value)} required minLength={10} />
              </Campo>
              <div className="grade">
                {seletorDeFonte}
                {f.tipo === "gerenciamento" && (
                  <Campo rotulo="Decisão do patrocinador" obrigatorio>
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
            </>
          )}
          {erro && <Problemas titulo={erro.message} itens={erro.problemas} />}
        </div>
        <footer className="editor-rodape">
          <div className="editor-acoes">
            <p className="cartao-ajuda">Nada se reescreve: a reavaliação seguinte vale a partir da data dela.</p>
            <button type="button" className="botao-secundario" onClick={aoFechar}>
              Cancelar
            </button>
            <button type="submit" className="botao" disabled={enviando}>
              {enviando ? <LoaderCircle size={17} className="gira" aria-hidden="true" /> : <ShieldAlert size={17} aria-hidden="true" />}
              {enviando ? "Registrando…" : modo === "risco" ? "Registrar a reavaliação" : "Registrar o uso"}
            </button>
          </div>
        </footer>
      </form>
    </div>,
    document.body,
  );
}
