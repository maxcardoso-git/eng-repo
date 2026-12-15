import { useQuery, useQueryClient } from "@tanstack/react-query";
import { FilePen, GitPullRequestArrow, LoaderCircle, X } from "lucide-react";
import { useEffect, useMemo, useRef, useState, type FormEvent } from "react";
import { api, ErroApi } from "../api";
import { Esqueleto } from "../componentes/Carregando";
import { Problemas } from "../componentes/Problemas";
import type { PropostaMetodo } from "../tipos";
import { contagem, diffLinhas, recortar } from "./diff";

export function LinhasDoDiff({ linhas }: { linhas: ReturnType<typeof recortar> }) {
  if (!linhas.length) return <p className="vazio">Nada mudou ainda.</p>;
  return (
    <pre className="diff" aria-label="Diferenças">
      {linhas.map((l, k) => (
        <span key={k} className={`diff-linha diff-${l.tipo}`}>
          <span className="diff-sinal" aria-hidden="true">
            {l.tipo === "mais" ? "+" : l.tipo === "menos" ? "−" : l.tipo === "trecho" ? "" : " "}
          </span>
          {l.texto || " "}
        </span>
      ))}
    </pre>
  );
}

/** Propor mudança num arquivo do método. Nada vale até outra pessoa aprovar; aprovada, vira ramo
 * no git (ou patch), e quem mantém o repositório junta depois dos testes. */
export function EditorProposta({
  arquivo,
  aoFechar,
  aoCriar,
}: {
  arquivo: string;
  aoFechar: () => void;
  aoCriar: (p: PropostaMetodo) => void;
}) {
  const cliente = useQueryClient();
  const q = useQuery({ queryKey: ["admin", "texto", arquivo], queryFn: () => api.admin.texto(arquivo), staleTime: 0 });
  const [texto, setTexto] = useState<string | null>(null);
  const [motivo, setMotivo] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState<ErroApi | null>(null);
  const caixa = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    if (q.data && texto === null) setTexto(q.data.conteudo);
  }, [q.data, texto]);

  useEffect(() => {
    function tecla(ev: KeyboardEvent) {
      if (ev.key === "Escape") aoFechar();
    }
    window.addEventListener("keydown", tecla);
    return () => window.removeEventListener("keydown", tecla);
  }, [aoFechar]);

  const linhas = useMemo(
    () => (q.data && texto !== null ? recortar(diffLinhas(q.data.conteudo, texto)) : []),
    [q.data, texto],
  );
  const { mais, menos } = contagem(linhas);
  const mudou = mais + menos > 0;

  async function enviar(ev: FormEvent) {
    ev.preventDefault();
    if (!q.data || texto === null) return;
    setEnviando(true);
    setErro(null);
    try {
      const p = await api.admin.propor({ arquivo, base_sha256: q.data.sha256, texto, motivo });
      void cliente.invalidateQueries({ queryKey: ["admin", "propostas"] });
      aoCriar(p);
    } catch (e) {
      setErro(e instanceof ErroApi ? e : new ErroApi(0, String(e)));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <div className="editor-fundo" role="presentation" onMouseDown={(e) => e.target === e.currentTarget && aoFechar()}>
      <form className="editor" role="dialog" aria-modal="true" aria-label={`Propor mudança em ${arquivo}`} onSubmit={(e) => void enviar(e)}>
        <header className="editor-cabeca">
          <div>
            <p className="sobrescrito">
              <FilePen size={13} aria-hidden="true" />
              Proposta de mudança no método
            </p>
            <h2>
              <code>{arquivo}</code>
            </h2>
          </div>
          <button type="button" className="botao-icone" onClick={aoFechar} aria-label="Fechar sem propor" title="Fechar (Esc)">
            <X size={18} aria-hidden="true" />
          </button>
        </header>

        {q.isPending || texto === null ? (
          <div className="editor-corpo">
            <Esqueleto rotulo="Abrindo o arquivo" linhas={8} />
          </div>
        ) : (
          <div className="editor-corpo">
            <label className="editor-texto campo">
              <span className="campo-rotulo">Texto do arquivo</span>
              <textarea
                ref={caixa}
                className="mono"
                value={texto}
                spellCheck={false}
                onChange={(e) => setTexto(e.target.value)}
                aria-describedby="editor-ajuda"
              />
              <span className="campo-ajuda" id="editor-ajuda">
                O arquivo inteiro como ficaria. A versão em vigor continua valendo até a proposta ser aprovada e juntada.
              </span>
            </label>
            <section className="editor-previa" aria-label="Prévia das diferenças">
              <h3>
                Prévia
                {mudou && (
                  <span className="editor-contagem">
                    <span className="diff-n-mais">+{mais}</span> <span className="diff-n-menos">−{menos}</span>
                  </span>
                )}
              </h3>
              <LinhasDoDiff linhas={linhas} />
            </section>
          </div>
        )}

        <footer className="editor-rodape">
          <label className="campo editor-motivo">
            <span className="campo-rotulo">
              Motivo<abbr title="obrigatório"> *</abbr>
            </span>
            <input
              value={motivo}
              onChange={(e) => setMotivo(e.target.value)}
              placeholder="O que muda e por quê — ex.: explicita que o EMV usa a faixa de probabilidade da matriz 5×5"
              required
              minLength={10}
            />
          </label>
          {erro && <Problemas titulo={erro.message} itens={erro.problemas} />}
          <div className="editor-acoes">
            <p className="cartao-ajuda">Quem aprova é outra pessoa com o escopo administrar — nunca quem propôs.</p>
            <button type="button" className="botao-secundario" onClick={aoFechar}>
              Cancelar
            </button>
            <button type="submit" className="botao" disabled={!mudou || enviando || motivo.trim().length < 10}>
              {enviando ? <LoaderCircle size={17} className="gira" aria-hidden="true" /> : <GitPullRequestArrow size={17} aria-hidden="true" />}
              {enviando ? "Enviando…" : "Enviar a proposta"}
            </button>
          </div>
        </footer>
      </form>
    </div>
  );
}
