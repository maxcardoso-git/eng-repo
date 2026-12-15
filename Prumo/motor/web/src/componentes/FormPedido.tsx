import { ArrowRight, LoaderCircle } from "lucide-react";
import { useState, type FormEvent } from "react";
import { useSessao } from "../contexto";
import type { Candidato } from "../tipos";
import { numero, numeros, ouNulo, texto } from "../util";
import { Campo } from "./Campo";

export interface PedidoForm {
  pedido: string;
  solicitante: string;
  gp: string;
  alcada: string;
  eap: string;
  registro_riscos: string;
  linha_de_base_custos: string;
  fonte_medicao: string;
  plano_de_recuperacao: string;
  vp: string;
  va: string;
  cr: string;
  ont: string;
  serie_idc: string;
  vp_restante_periodo: string;
  comprometido_periodo: string;
  contingencia: string;
  classificacao: string;
  est_valor: string;
  est_base: string;
  est_quem: string;
}

type Linha = Record<string, unknown>;

const formatar = (v: unknown): string =>
  typeof v === "number" ? v.toLocaleString("pt-BR", { maximumFractionDigits: 6 }) : texto(v);

export function pedidoDoRascunho(e: Linha): PedidoForm {
  const c = (e.contexto ?? {}) as Linha;
  const m = (c.medicao ?? {}) as Linha;
  const est = (e.estimativa ?? {}) as Linha;
  return {
    pedido: texto(e.pedido),
    solicitante: texto(e.solicitante),
    gp: texto(c.gp),
    alcada: texto(c.alcada),
    eap: texto(c.eap),
    registro_riscos: texto(c.registro_riscos),
    linha_de_base_custos: texto(c.linha_de_base_custos),
    fonte_medicao: texto(c.fonte_medicao),
    plano_de_recuperacao: texto(c.plano_de_recuperacao),
    vp: formatar(m.vp),
    va: formatar(m.va),
    cr: formatar(m.cr),
    ont: formatar(m.ont),
    serie_idc: Array.isArray(c.serie_idc) ? c.serie_idc.map(formatar).join("; ") : "",
    vp_restante_periodo: formatar(c.vp_restante_periodo),
    comprometido_periodo: formatar(c.comprometido_periodo),
    contingencia: formatar(c.contingencia_disponivel_com_dono),
    classificacao: texto(c.classificacao),
    est_valor: formatar(est.valor),
    est_base: texto(est.base),
    est_quem: texto(est.quem),
  };
}

const NUMEROS: [keyof PedidoForm, string][] = [
  ["vp", "VP"],
  ["va", "VA"],
  ["cr", "CR"],
  ["ont", "ONT"],
  ["vp_restante_periodo", "VP restante do período"],
  ["comprometido_periodo", "comprometido do período"],
  ["contingencia", "contingência com dono"],
  ["est_valor", "valor da estimativa"],
];

/** O corpo de POST /ritos/pedido, ou o que impede montá-lo. Número que não se lê não vai como
 * zero: volta para a pessoa corrigir. */
export function corpoDoPedido(projeto: string, f: PedidoForm): { corpo: Linha; problemas: string[] } {
  const problemas: string[] = [];
  const n: Partial<Record<keyof PedidoForm, number | null>> = {};
  for (const [campo, rotulo] of NUMEROS) {
    const v = numero(f[campo]);
    if (Number.isNaN(v)) problemas.push(`${rotulo}: "${f[campo]}" não é um número`);
    n[campo] = v;
  }
  const serie = numeros(f.serie_idc);
  if (serie.some(Number.isNaN)) problemas.push("série do IDC: separe os números por ponto e vírgula");
  const temEstimativa = [f.est_valor, f.est_base, f.est_quem].some((x) => x.trim());
  const corpo: Linha = {
    projeto,
    pedido: f.pedido.trim(),
    solicitante: f.solicitante.trim(),
    contexto: {
      gp: f.gp.trim(),
      alcada: f.alcada.trim(),
      eap: f.eap.trim(),
      registro_riscos: f.registro_riscos.trim(),
      linha_de_base_custos: f.linha_de_base_custos.trim(),
      fonte_medicao: f.fonte_medicao.trim(),
      plano_de_recuperacao: ouNulo(f.plano_de_recuperacao),
      medicao: { vp: n.vp, va: n.va, cr: n.cr, ont: n.ont },
      serie_idc: serie,
      vp_restante_periodo: n.vp_restante_periodo,
      comprometido_periodo: n.comprometido_periodo,
      contingencia_disponivel_com_dono: n.contingencia ?? 0,
      classificacao: f.classificacao,
    },
    estimativa: temEstimativa ? { valor: n.est_valor, base: f.est_base.trim(), quem: f.est_quem.trim() } : null,
  };
  return { corpo, problemas };
}

const REFS: [keyof PedidoForm, string, string][] = [
  ["eap", "EAP", "planejamento"],
  ["registro_riscos", "Registro de riscos", "riscos"],
  ["linha_de_base_custos", "Linha de base de custos", "custos"],
  ["fonte_medicao", "Status do período", "controle: de onde vêm medição, VP e série do IDC"],
];

export function FormPedido({
  projeto,
  inicial,
  candidatos,
  enviando,
  aoEnviar,
  aoRecusar,
}: {
  projeto: string;
  inicial: PedidoForm;
  candidatos: Record<string, Candidato[]>;
  enviando: boolean;
  aoEnviar: (corpo: Linha) => void;
  aoRecusar: (problemas: string[]) => void;
}) {
  const { config } = useSessao();
  const [f, setF] = useState(inicial);
  const mudar = (k: keyof PedidoForm, v: string) => setF((a) => ({ ...a, [k]: v }));
  const num = (k: keyof PedidoForm, rotulo: string, obrigatorio = true, ajuda?: string) => (
    <Campo rotulo={rotulo} obrigatorio={obrigatorio} ajuda={ajuda}>
      <input inputMode="decimal" value={f[k]} onChange={(e) => mudar(k, e.target.value)} required={obrigatorio} />
    </Campo>
  );

  function enviar(ev: FormEvent) {
    ev.preventDefault();
    const { corpo, problemas } = corpoDoPedido(projeto, f);
    if (problemas.length) aoRecusar(problemas);
    else aoEnviar(corpo);
  }

  return (
    <form className="formulario" onSubmit={enviar} aria-label="Pedido fora da base">
      <fieldset className="grupo">
        <legend>Pedido</legend>
        <Campo rotulo="Pedido, como chegou" obrigatorio largo>
          <textarea rows={4} value={f.pedido} onChange={(e) => mudar("pedido", e.target.value)} required />
        </Campo>
        <div className="grade">
          <Campo rotulo="Solicitante" obrigatorio>
            <input value={f.solicitante} onChange={(e) => mudar("solicitante", e.target.value)} required />
          </Campo>
          <Campo rotulo="Gerente do projeto" obrigatorio>
            <input value={f.gp} onChange={(e) => mudar("gp", e.target.value)} required />
          </Campo>
          <Campo rotulo="Alçada" obrigatorio ajuda="quem decide (CCB, patrocinador), com a fonte">
            <input value={f.alcada} onChange={(e) => mudar("alcada", e.target.value)} required />
          </Campo>
        </div>
      </fieldset>

      <fieldset className="grupo">
        <legend>Bases do projeto</legend>
        <p className="grupo-ajuda">Cada número aponta o artefato de onde veio (Art. 6).</p>
        <div className="grade">
          {REFS.map(([campo, rotulo, ajuda]) => {
            const lista = candidatos[campo] ?? [];
            return (
              <Campo key={campo} rotulo={rotulo} obrigatorio ajuda={lista.length ? ajuda : `nenhum artefato vigente de ${ajuda}`}>
                <select className="mono" value={f[campo]} onChange={(e) => mudar(campo, e.target.value)} required>
                  <option value="">—</option>
                  {lista.map((c) => (
                    <option key={c.ref} value={c.ref}>
                      {c.ref} · {c.documento} ({c.estado})
                    </option>
                  ))}
                </select>
              </Campo>
            );
          })}
          <Campo rotulo="Plano de recuperação" ajuda="referência, se houver: REC-001 v1">
            <input className="mono" value={f.plano_de_recuperacao} onChange={(e) => mudar("plano_de_recuperacao", e.target.value)} />
          </Campo>
        </div>
      </fieldset>

      <fieldset className="grupo">
        <legend>Medição do período</legend>
        <p className="grupo-ajuda">Do status do período escolhido acima. Em reais; vírgula para decimais.</p>
        <div className="grade grade-numeros">
          {num("vp", "VP (R$)")}
          {num("va", "VA (R$)")}
          {num("cr", "CR (R$)")}
          {num("ont", "ONT (R$)")}
          {num("vp_restante_periodo", "VP restante do período (R$)")}
          {num("comprometido_periodo", "Comprometido do período (R$)")}
          {num("contingencia", "Contingência com dono (R$)", false, "em branco é zero")}
        </div>
        <Campo rotulo="Série do IDC" obrigatorio ajuda="do mais antigo ao atual, separados por ponto e vírgula: 0,95; 0,91; 0,88">
          <input value={f.serie_idc} onChange={(e) => mudar("serie_idc", e.target.value)} required />
        </Campo>
        <Campo rotulo="Classificação" obrigatorio>
          <select value={f.classificacao} onChange={(e) => mudar("classificacao", e.target.value)} required>
            {config.classificacoes.map((c) => (
              <option key={c}>{c}</option>
            ))}
          </select>
        </Campo>
      </fieldset>

      <fieldset className="grupo">
        <legend>Estimativa do incremento</legend>
        <p className="grupo-ajuda">
          De quem executa. Se ainda não houver, deixe em branco: o rito pergunta quando chegar a vez.
        </p>
        <div className="grade">
          {num("est_valor", "Valor (R$)", false)}
          <Campo rotulo="Base" ajuda="análoga, paramétrica, três pontos, bottom-up">
            <input value={f.est_base} onChange={(e) => mudar("est_base", e.target.value)} />
          </Campo>
          <Campo rotulo="Quem estimou">
            <input value={f.est_quem} onChange={(e) => mudar("est_quem", e.target.value)} />
          </Campo>
        </div>
      </fieldset>

      <div className="formulario-acoes">
        <button className="botao" type="submit" disabled={enviando}>
          {enviando && <LoaderCircle size={18} className="gira" aria-hidden="true" />}
          {enviando ? "Começando…" : "Começar o pedido fora da base"}
          {!enviando && <ArrowRight size={18} className="seta" aria-hidden="true" />}
        </button>
      </div>
    </form>
  );
}
