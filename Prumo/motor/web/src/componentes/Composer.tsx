import { FileCheck2, FileText, FileWarning, LoaderCircle, Paperclip, Send, X } from "lucide-react";
import { useState, type FormEvent, type KeyboardEvent } from "react";
import { api, ErroApi } from "../api";
import { useSessao } from "../contexto";
import type { ArquivoEnviado, Proposta } from "../tipos";
import { Problemas } from "./Problemas";

const MAC = typeof navigator !== "undefined" && /Mac|iPhone|iPad/.test(navigator.platform);

/** O rascunho sem triagem leva o que a pessoa já escreveu e anexou. */
export function completarRascunho(
  p: Proposta,
  textoDoPedido: string,
  arquivos: ArquivoEnviado[],
  quem: string,
): Proposta {
  if (!p.entrada) return p;
  const entrada: Record<string, unknown> = { ...p.entrada };
  if (textoDoPedido.trim()) entrada.pedido = textoDoPedido.trim();
  if (p.rito === "entrada" && arquivos.length) {
    const origem = `enviado por ${quem} pela web`;
    entrada.fontes = arquivos
      .filter((a) => a.legivel)
      .map((a) => ({ arquivo_id: a.id, nome: a.nome_arquivo, precedencia: null, origem, data_documento: null }));
    entrada.fontes_ilegiveis = arquivos
      .filter((a) => !a.legivel)
      .map((a) => ({ arquivo_id: a.id, nome: a.nome_arquivo, precedencia: null, origem, motivo: a.motivo, sustenta: null }));
  }
  return { ...p, entrada };
}

export function Composer({ projeto, aoPropor }: { projeto?: string; aoPropor: (p: Proposta) => void }) {
  const { eu } = useSessao();
  const [textoPedido, setTexto] = useState("");
  const [arquivos, setArquivos] = useState<ArquivoEnviado[]>([]);
  const [anexando, setAnexando] = useState(0);
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState<ErroApi | null>(null);

  async function anexar(lista: FileList | null) {
    const todos = Array.from(lista ?? []);
    setAnexando((n) => n + todos.length);
    for (const arquivo of todos) {
      try {
        const a = await api.enviarFonte(arquivo);
        setArquivos((x) => [...x, a]);
      } catch (e) {
        setErro(e instanceof ErroApi ? e : new ErroApi(0, `${arquivo.name}: ${String(e)}`));
      } finally {
        setAnexando((n) => n - 1);
      }
    }
  }

  async function triar(ev?: FormEvent) {
    ev?.preventDefault();
    if (!textoPedido.trim()) return;
    setEnviando(true);
    setErro(null);
    try {
      aoPropor(await api.triagem(textoPedido, arquivos.map((a) => a.id), projeto));
      setTexto("");
      setArquivos([]);
    } catch (e) {
      setErro(e instanceof ErroApi ? e : new ErroApi(0, String(e)));
    } finally {
      setEnviando(false);
    }
  }

  async function semTriagem() {
    setErro(null);
    try {
      const p = projeto ? await api.rascunhoPedido(projeto) : await api.rascunhoEntrada();
      aoPropor(completarRascunho(p, textoPedido, arquivos, eu.nome));
      setTexto("");
      setArquivos([]);
    } catch (e) {
      setErro(e instanceof ErroApi ? e : new ErroApi(0, String(e)));
    }
  }

  function atalho(ev: KeyboardEvent<HTMLTextAreaElement>) {
    if (ev.key === "Enter" && (ev.metaKey || ev.ctrlKey)) void triar();
  }

  return (
    <form className="composer" onSubmit={(e) => void triar(e)} aria-label="Pedido ao escritório">
      <label className="composer-rotulo" htmlFor="pedido-livre">
        {projeto ? "O que chegou neste projeto?" : "Que projeto chegou ao escritório?"}
        <kbd className="atalho" aria-hidden="true">
          {MAC ? "⌘" : "Ctrl"} + Enter envia
        </kbd>
      </label>
      <textarea
        id="pedido-livre"
        rows={4}
        value={textoPedido}
        onChange={(e) => setTexto(e.target.value)}
        onKeyDown={atalho}
        placeholder={
          projeto
            ? "Cole o pedido como chegou: quem pediu, o quê, e o que a pessoa disse."
            : "Cole o pedido como chegou e anexe o que foi entregue: contrato, aditivo, ata, relatório."
        }
      />
      {arquivos.length > 0 && (
        <ul className="anexos" aria-label="Arquivos anexados">
          {arquivos.map((a) => (
            <li key={a.id} className={a.legivel ? "anexo" : "anexo anexo-ilegivel"}>
              {a.legivel ? (
                <FileCheck2 size={16} className="anexo-icone" aria-hidden="true" />
              ) : (
                <FileWarning size={16} className="anexo-icone" aria-hidden="true" />
              )}
              <code>{a.nome_arquivo}</code>
              <span>
                {a.legivel
                  ? `legível${a.paginas ? ` · ${a.paginas} pág.` : ""}`
                  : `ilegível — ${a.motivo ?? "sem texto"}`}
              </span>
              {a.avisos.map((x) => (
                <span key={x} className="anexo-aviso">
                  {x}
                </span>
              ))}
              <button
                type="button"
                className="botao-icone botao-icone-pequeno"
                aria-label={`Tirar ${a.nome_arquivo}`}
                title="Tirar"
                onClick={() => setArquivos((x) => x.filter((y) => y.id !== a.id))}
              >
                <X size={14} aria-hidden="true" />
              </button>
            </li>
          ))}
        </ul>
      )}
      {erro && <Problemas titulo={erro.message} itens={erro.problemas} />}
      {(erro?.status === 502 || erro?.status === 503) && (
        <button type="button" className="botao-secundario" onClick={() => void semTriagem()}>
          <FileText size={17} aria-hidden="true" />
          Abrir o formulário sem triagem
        </button>
      )}
      <div className="composer-acoes">
        <label className="anexar">
          <input type="file" multiple onChange={(e) => void anexar(e.target.files)} />
          {anexando ? (
            <LoaderCircle size={17} className="gira" aria-hidden="true" />
          ) : (
            <Paperclip size={17} aria-hidden="true" />
          )}
          <span>{anexando ? `Lendo ${anexando} arquivo(s)…` : "Anexar arquivos"}</span>
        </label>
        <button type="button" className="botao-texto" onClick={() => void semTriagem()}>
          <FileText size={16} aria-hidden="true" />
          Preencher o formulário sem triagem
        </button>
        <button className="botao" type="submit" disabled={enviando || anexando > 0 || !textoPedido.trim()}>
          {enviando ? (
            <LoaderCircle size={18} className="gira" aria-hidden="true" />
          ) : null}
          {enviando ? "Lendo o pedido…" : "Enviar ao escritório"}
          {!enviando && <Send size={17} className="seta" aria-hidden="true" />}
        </button>
      </div>
    </form>
  );
}
