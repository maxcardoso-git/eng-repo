import { ArrowRight, LoaderCircle, Paperclip, Plus, X } from "lucide-react";
import { useState, type FormEvent } from "react";
import { api } from "../api";
import { useSessao } from "../contexto";
import { ouNulo, texto } from "../util";
import { Campo } from "./Campo";

export interface FonteForm {
  arquivo_id: string;
  nome: string;
  precedencia: string;
  origem: string;
  data_documento: string;
}
export interface IlegivelForm {
  arquivo_id: string;
  nome: string;
  precedencia: string;
  origem: string;
  motivo: string;
  sustenta: string;
  dono: string;
}
export interface DeclaradaForm {
  descricao: string;
  declarado_por: string;
  caminho_esperado: string;
  procurado_em: string;
  sustenta: string;
}
export interface EntradaForm {
  projeto: string;
  nome_projeto: string;
  gp: string;
  solicitante: string;
  pedido: string;
  prazo_lacunas: string;
  classificacao: string;
  revisor_independente: string;
  fontes: FonteForm[];
  ilegiveis: IlegivelForm[];
  declaradas: DeclaradaForm[];
  marco: { data: string; evento: string; fonte: string } | null;
}

type Linha = Record<string, unknown>;
const linhas = (v: unknown): Linha[] => (Array.isArray(v) ? (v as Linha[]) : []);

export function entradaDoRascunho(e: Linha): EntradaForm {
  const marco = e.marco_proposto as Linha | null | undefined;
  return {
    projeto: texto(e.projeto),
    nome_projeto: texto(e.nome_projeto),
    gp: texto(e.gp),
    solicitante: texto(e.solicitante),
    pedido: texto(e.pedido),
    prazo_lacunas: texto(e.prazo_lacunas),
    classificacao: texto(e.classificacao),
    revisor_independente: texto(e.revisor_independente),
    fontes: linhas(e.fontes).map((f) => ({
      arquivo_id: texto(f.arquivo_id),
      nome: texto(f.nome),
      precedencia: texto(f.precedencia),
      origem: texto(f.origem),
      data_documento: texto(f.data_documento),
    })),
    ilegiveis: linhas(e.fontes_ilegiveis).map((f) => ({
      arquivo_id: texto(f.arquivo_id),
      nome: texto(f.nome),
      precedencia: texto(f.precedencia),
      origem: texto(f.origem),
      motivo: texto(f.motivo),
      sustenta: texto(f.sustenta),
      dono: texto(f.dono),
    })),
    declaradas: linhas(e.fontes_declaradas).map((f) => ({
      descricao: texto(f.descricao),
      declarado_por: texto(f.declarado_por),
      caminho_esperado: texto(f.caminho_esperado),
      procurado_em: texto(f.procurado_em),
      sustenta: texto(f.sustenta),
    })),
    marco: marco
      ? { data: texto(marco.data), evento: texto(marco.evento), fonte: texto(marco.fonte) }
      : null,
  };
}

/** O corpo de POST /ritos/entrada. As fontes vão por `arquivo_id`: quem lê o arquivo é a API. */
export function corpoDaEntrada(f: EntradaForm): Linha {
  return {
    projeto: f.projeto.trim(),
    nome_projeto: f.nome_projeto.trim(),
    gp: f.gp.trim(),
    pedido: f.pedido.trim(),
    solicitante: f.solicitante.trim(),
    fontes: f.fontes.map((x) => ({
      arquivo_id: x.arquivo_id,
      nome: x.nome.trim(),
      precedencia: x.precedencia,
      origem: x.origem.trim(),
      data_documento: ouNulo(x.data_documento),
    })),
    fontes_ilegiveis: f.ilegiveis.map((x) => ({
      arquivo_id: x.arquivo_id,
      nome: x.nome.trim(),
      precedencia: x.precedencia,
      origem: x.origem.trim(),
      sustenta: x.sustenta.trim(),
      dono: ouNulo(x.dono),
    })),
    fontes_declaradas: f.declaradas.map((x) => ({
      descricao: x.descricao.trim(),
      declarado_por: x.declarado_por.trim(),
      caminho_esperado: x.caminho_esperado.trim(),
      procurado_em: x.procurado_em.trim(),
      sustenta: x.sustenta.trim(),
    })),
    marco_proposto: f.marco
      ? { data: f.marco.data, evento: f.marco.evento.trim(), fonte: ouNulo(f.marco.fonte) }
      : null,
    revisor_independente: ouNulo(f.revisor_independente),
    prazo_lacunas: f.prazo_lacunas,
    classificacao: f.classificacao,
  };
}

const DECLARADA_VAZIA: DeclaradaForm = {
  descricao: "",
  declarado_por: "",
  caminho_esperado: "99-fontes-externas/",
  procurado_em: "",
  sustenta: "",
};

export function FormEntrada({
  inicial,
  enviando,
  aoEnviar,
}: {
  inicial: EntradaForm;
  enviando: boolean;
  aoEnviar: (corpo: Linha) => void;
}) {
  const { eu, config } = useSessao();
  const [f, setF] = useState(inicial);
  const [erroArquivo, setErroArquivo] = useState<string | null>(null);
  const mudar = <K extends keyof EntradaForm>(k: K, v: EntradaForm[K]) => setF((a) => ({ ...a, [k]: v }));
  const precedencias = config.precedencias;

  async function anexar(lista: FileList | null) {
    setErroArquivo(null);
    for (const arquivo of Array.from(lista ?? [])) {
      try {
        const a = await api.enviarFonte(arquivo);
        const origem = `enviado por ${eu.nome} pela web`;
        if (a.legivel)
          setF((x) => ({
            ...x,
            fontes: [
              ...x.fontes,
              { arquivo_id: a.id, nome: a.nome_arquivo, precedencia: "", origem, data_documento: "" },
            ],
          }));
        else
          setF((x) => ({
            ...x,
            ilegiveis: [
              ...x.ilegiveis,
              {
                arquivo_id: a.id,
                nome: a.nome_arquivo,
                precedencia: "",
                origem,
                motivo: a.motivo ?? "",
                sustenta: "",
                dono: "",
              },
            ],
          }));
      } catch (e) {
        setErroArquivo(`${arquivo.name}: ${e instanceof Error ? e.message : String(e)}`);
      }
    }
  }

  function enviar(ev: FormEvent) {
    ev.preventDefault();
    aoEnviar(corpoDaEntrada(f));
  }

  return (
    <form className="formulario" onSubmit={enviar} aria-label="Entrada do rito">
      <fieldset className="grupo">
        <legend>Projeto</legend>
        <div className="grade">
          <Campo rotulo="Nome do projeto" obrigatorio>
            <input value={f.nome_projeto} onChange={(e) => mudar("nome_projeto", e.target.value)} required />
          </Campo>
          <Campo rotulo="Identificador" obrigatorio ajuda="minúsculas, números e hífen; não muda depois">
            <input
              value={f.projeto}
              onChange={(e) => mudar("projeto", e.target.value)}
              pattern="[a-z0-9]+(-[a-z0-9]+)*"
              required
              className="mono"
            />
          </Campo>
          <Campo rotulo="Gerente do projeto" obrigatorio>
            <input value={f.gp} onChange={(e) => mudar("gp", e.target.value)} required />
          </Campo>
          <Campo rotulo="Solicitante" obrigatorio>
            <input value={f.solicitante} onChange={(e) => mudar("solicitante", e.target.value)} required />
          </Campo>
        </div>
        <Campo rotulo="Pedido, como chegou" obrigatorio largo>
          <textarea rows={4} value={f.pedido} onChange={(e) => mudar("pedido", e.target.value)} required />
        </Campo>
      </fieldset>

      <fieldset className="grupo">
        <legend>Fontes</legend>
        <p className="grupo-ajuda">
          Só é fonte o documento que foi lido. A precedência decide quem vence quando duas fontes
          divergem.
        </p>
        {f.fontes.length === 0 && <p className="vazio">Nenhum arquivo legível anexado.</p>}
        {f.fontes.map((x, i) => (
          <div className="fonte" key={x.arquivo_id}>
            <Campo rotulo="Nome da fonte" obrigatorio>
              <input
                value={x.nome}
                onChange={(e) => mudar("fontes", f.fontes.map((y, j) => (j === i ? { ...y, nome: e.target.value } : y)))}
                required
              />
            </Campo>
            <Campo rotulo="Precedência" obrigatorio>
              <select
                value={x.precedencia}
                onChange={(e) =>
                  mudar("fontes", f.fontes.map((y, j) => (j === i ? { ...y, precedencia: e.target.value } : y)))
                }
                required
              >
                <option value="">—</option>
                {precedencias.map((p) => (
                  <option key={p}>{p}</option>
                ))}
              </select>
            </Campo>
            <Campo rotulo="Data do documento">
              <input
                type="date"
                value={x.data_documento}
                onChange={(e) =>
                  mudar("fontes", f.fontes.map((y, j) => (j === i ? { ...y, data_documento: e.target.value } : y)))
                }
              />
            </Campo>
            <button
              type="button"
              className="botao-texto"
              onClick={() => mudar("fontes", f.fontes.filter((_, j) => j !== i))}
            >
              <X size={15} aria-hidden="true" />
              Tirar
            </button>
          </div>
        ))}
        {f.ilegiveis.map((x, i) => (
          <div className="fonte fonte-ilegivel" key={x.arquivo_id}>
            <p className="fonte-aviso">
              <code>{x.nome}</code> — encontrado, ilegível: {x.motivo}. Entra no catálogo e bloqueia o
              que depende dele, como a fonte declarada.
            </p>
            <Campo rotulo="Precedência" obrigatorio>
              <select
                value={x.precedencia}
                onChange={(e) =>
                  mudar("ilegiveis", f.ilegiveis.map((y, j) => (j === i ? { ...y, precedencia: e.target.value } : y)))
                }
                required
              >
                <option value="">—</option>
                {precedencias.map((p) => (
                  <option key={p}>{p}</option>
                ))}
              </select>
            </Campo>
            <Campo rotulo="O que ele sustenta" obrigatorio>
              <input
                value={x.sustenta}
                onChange={(e) =>
                  mudar("ilegiveis", f.ilegiveis.map((y, j) => (j === i ? { ...y, sustenta: e.target.value } : y)))
                }
                required
              />
            </Campo>
            <Campo rotulo="Quem traz a versão legível" ajuda="sem nome, fica com o gerente">
              <input
                value={x.dono}
                onChange={(e) =>
                  mudar("ilegiveis", f.ilegiveis.map((y, j) => (j === i ? { ...y, dono: e.target.value } : y)))
                }
              />
            </Campo>
            <button
              type="button"
              className="botao-texto"
              onClick={() => mudar("ilegiveis", f.ilegiveis.filter((_, j) => j !== i))}
            >
              <X size={15} aria-hidden="true" />
              Tirar
            </button>
          </div>
        ))}
        <label className="anexar">
          <input type="file" multiple onChange={(e) => void anexar(e.target.files)} />
          <Paperclip size={17} aria-hidden="true" />
          <span>Anexar mais arquivos</span>
        </label>
        {erroArquivo && <p className="campo-erro">{erroArquivo}</p>}
      </fieldset>

      <fieldset className="grupo">
        <legend>Documentos citados que ninguém entregou</legend>
        <p className="grupo-ajuda">
          Dizer que tem não é ter: o documento citado e não localizado vira pendência com dono e
          bloqueia o que depende dele.
        </p>
        {f.declaradas.map((x, i) => {
          const set = (k: keyof DeclaradaForm, v: string) =>
            mudar("declaradas", f.declaradas.map((y, j) => (j === i ? { ...y, [k]: v } : y)));
          return (
            <div className="fonte" key={i}>
              <Campo rotulo="Documento" obrigatorio>
                <input value={x.descricao} onChange={(e) => set("descricao", e.target.value)} required />
              </Campo>
              <Campo rotulo="Quem disse que existe" obrigatorio>
                <input value={x.declarado_por} onChange={(e) => set("declarado_por", e.target.value)} required />
              </Campo>
              <Campo rotulo="Onde procuramos" obrigatorio>
                <input value={x.procurado_em} onChange={(e) => set("procurado_em", e.target.value)} required />
              </Campo>
              <Campo rotulo="O que ele sustenta" obrigatorio>
                <input value={x.sustenta} onChange={(e) => set("sustenta", e.target.value)} required />
              </Campo>
              <Campo rotulo="Onde guardar quando aparecer" obrigatorio>
                <input
                  className="mono"
                  value={x.caminho_esperado}
                  onChange={(e) => set("caminho_esperado", e.target.value)}
                  required
                />
              </Campo>
              <button
                type="button"
                className="botao-texto"
                onClick={() => mudar("declaradas", f.declaradas.filter((_, j) => j !== i))}
              >
                <X size={15} aria-hidden="true" />
                Tirar
              </button>
            </div>
          );
        })}
        <button type="button" className="botao-secundario" onClick={() => mudar("declaradas", [...f.declaradas, DECLARADA_VAZIA])}>
          <Plus size={17} aria-hidden="true" />
          Registrar documento citado
        </button>
      </fieldset>

      <fieldset className="grupo">
        <legend>Marco e prazos</legend>
        <div className="grade">
          <Campo rotulo="Prazo das lacunas" obrigatorio ajuda="prazo das pendências do inventário">
            <input type="date" value={f.prazo_lacunas} onChange={(e) => mudar("prazo_lacunas", e.target.value)} required />
          </Campo>
          <Campo rotulo="Classificação" obrigatorio>
            <select value={f.classificacao} onChange={(e) => mudar("classificacao", e.target.value)} required>
              {config.classificacoes.map((c) => (
                <option key={c}>{c}</option>
              ))}
            </select>
          </Campo>
          <Campo rotulo="Revisor independente" ajuda="quem revisa o portão sem ter produzido os artefatos">
            <input value={f.revisor_independente} onChange={(e) => mudar("revisor_independente", e.target.value)} />
          </Campo>
        </div>
        {f.marco ? (
          <div className="grade">
            <Campo rotulo="Data proposta do marco" obrigatorio>
              <input
                type="date"
                value={f.marco.data}
                onChange={(e) => f.marco && mudar("marco", { ...f.marco, data: e.target.value })}
                required
              />
            </Campo>
            <Campo rotulo="Evento do marco" obrigatorio>
              <input
                value={f.marco.evento}
                onChange={(e) => f.marco && mudar("marco", { ...f.marco, evento: e.target.value })}
                required
              />
            </Campo>
            <Campo rotulo="Fonte do marco">
              <select value={f.marco.fonte} onChange={(e) => f.marco && mudar("marco", { ...f.marco, fonte: e.target.value })}>
                <option value="">sem fonte</option>
                {f.fontes.map((x) => (
                  <option key={x.arquivo_id}>{x.nome}</option>
                ))}
              </select>
            </Campo>
            <button type="button" className="botao-texto" onClick={() => mudar("marco", null)}>
              <X size={15} aria-hidden="true" />
              Tirar o marco
            </button>
          </div>
        ) : (
          <button
            type="button"
            className="botao-secundario"
            onClick={() => mudar("marco", { data: "", evento: "", fonte: "" })}
          >
            <Plus size={17} aria-hidden="true" />
            Propor marco de assunção
          </button>
        )}
      </fieldset>

      <div className="formulario-acoes">
        <p className="cartao-ajuda">
          Abertura ou Assunção é o rito que decide, pela evidência das fontes. Você confirma quando ele
          perguntar.
        </p>
        <button className="botao" type="submit" disabled={enviando}>
          {enviando && <LoaderCircle size={18} className="gira" aria-hidden="true" />}
          {enviando ? "Começando…" : "Começar o rito de entrada"}
          {!enviando && <ArrowRight size={18} className="seta" aria-hidden="true" />}
        </button>
      </div>
    </form>
  );
}
