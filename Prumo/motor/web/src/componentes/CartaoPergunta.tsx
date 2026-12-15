import { Info, LoaderCircle, Paperclip, Send, Split, Stamp, X } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link } from "react-router";
import { api, ErroApi } from "../api";
import { usePode, useSessao } from "../contexto";
import type { ArquivoEnviado, Campo, Situacao } from "../tipos";
import { idDaRef, numero } from "../util";
import { Problemas } from "./Problemas";

interface FonteNova {
  arquivo: ArquivoEnviado;
  precedencia: string;
  origem: string;
}
type Valor = string | FonteNova[];

/** Monta o corpo da resposta a partir dos campos que a API descreveu. Campo vazio não vai: quem
 * valida é o rito, que devolve a pergunta com os problemas. */
export function corpoDaResposta(campos: Campo[], valores: Record<string, Valor>): Record<string, unknown> {
  const corpo: Record<string, unknown> = {};
  for (const c of campos) {
    const v = valores[c.nome];
    if (v === undefined || v === "") continue;
    if (Array.isArray(v)) {
      if (v.length)
        corpo[c.nome] = v.map((f) => ({
          arquivo_id: f.arquivo.id,
          nome: f.arquivo.nome_arquivo,
          precedencia: f.precedencia,
          origem: f.origem,
        }));
    } else if (c.tipo === "numero") {
      corpo[c.nome] = numero(v);
    } else {
      corpo[c.nome] = v;
    }
  }
  return corpo;
}

const ACAO: Record<string, string> = {
  decisao: "Registrar a decisão",
  estimativa: "Enviar a estimativa",
  rito: "Responder",
};

export function CartaoPergunta({ rito, aoResponder }: { rito: Situacao; aoResponder: () => void }) {
  const { eu } = useSessao();
  const podeOperar = usePode("operar");
  const p = rito.pergunta;
  const [valores, setValores] = useState<Record<string, Valor>>({});
  const [erro, setErro] = useState<ErroApi | null>(null);
  const [enviando, setEnviando] = useState(false);
  if (!p) return null;
  const decisao = p.tipo === "decisao";
  const escolha = rito.formulario.find((c) => c.nome === "escolha");
  const base = typeof (p.checklist ?? p.analise) === "string" ? String(p.checklist ?? p.analise) : null;
  const recomendada = escolha?.opcoes
    ?.find((o) => o.valor === p.recomendada)
    ?.rotulo.replace(" — recomendada", "");

  async function enviar(ev: FormEvent) {
    ev.preventDefault();
    setEnviando(true);
    setErro(null);
    try {
      await api.responder(rito.id, corpoDaResposta(rito.formulario, valores));
      setValores({});
      aoResponder();
    } catch (e) {
      setErro(e instanceof ErroApi ? e : new ErroApi(0, String(e)));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <form className={decisao ? "cartao carimbo" : "cartao"} onSubmit={enviar} aria-label={p.pergunta}>
      {decisao ? (
        <dl className="carimbo-grade">
          <div className="carimbo-titulo">
            <dt>Portão</dt>
            <dd>{p.pergunta}</dd>
          </div>
          <div>
            <dt>Projeto</dt>
            <dd>
              <code>{rito.projeto}</code>
            </dd>
          </div>
          <div>
            <dt>Base</dt>
            <dd>
              {base ? (
                <Link to={`/projetos/${rito.projeto}/artefatos/${idDaRef(base)}`}>
                  <code>{base}</code>
                </Link>
              ) : (
                "—"
              )}
            </dd>
          </div>
          <div className="carimbo-recomendacao">
            <dt>Recomendação do escritório</dt>
            <dd>{recomendada ?? (typeof p.recomendacao === "string" ? p.recomendacao : null) ?? p.recomendada ?? "—"}</dd>
          </div>
          <div>
            <dt>Quem registra</dt>
            <dd>{eu.nome}</dd>
          </div>
        </dl>
      ) : (
        <p className="cartao-pergunta">{p.pergunta}</p>
      )}
      {p.hipotese ? (
        <p className="nota">
          <Info size={16} aria-hidden="true" />
          <span>Hipótese do escritório: {p.hipotese}.</span>
        </p>
      ) : null}
      {typeof p.contradicao === "string" && p.contradicao ? (
        <p className="nota nota-alerta">
          <Split size={16} aria-hidden="true" />
          <span>Contradição nas fontes: {p.contradicao}</span>
        </p>
      ) : null}
      {typeof p.lacuna === "string" && p.lacuna ? (
        <p className="nota">
          <Info size={16} aria-hidden="true" />
          <span>{p.lacuna}</span>
        </p>
      ) : null}
      {p.problemas?.length ? <Problemas titulo="O rito não aceitou a resposta" itens={p.problemas} /> : null}
      {erro && <Problemas titulo={erro.message} itens={erro.problemas} />}
      {!podeOperar ? (
        <p className="cartao-ajuda">
          Você pode ler este rito. Registrar a resposta pede o escopo <strong>operar</strong>.
        </p>
      ) : (
        <>
          <div className="campos">
            {rito.formulario.map((c) => (
              <CampoDaPergunta
                key={c.nome}
                campo={c}
                valor={valores[c.nome]}
                mudar={(v) => setValores((atual) => ({ ...atual, [c.nome]: v }))}
              />
            ))}
          </div>
          {decisao && (
            <p className="cartao-ajuda">
              {rito.quem_decide?.length ? (
                <>
                  Alçada registrada: {rito.quem_decide.map((x) => `${x.pessoa} (${x.nome_do_papel.toLowerCase()})`).join(", ")} — a decisão de outra pessoa
                  não é aceita.{" "}
                </>
              ) : (
                <>A decisão é de quem tem a alçada; sem papéis registrados no projeto, a ata diz [SEM ALÇADA FORMALIZADA]. </>
              )}
              {rito.quorum_ccb && rito.quorum_ccb.quorum >= 2 && (
                <>Quórum do CCB: {rito.quorum_ccb.quorum} ({rito.quorum_ccb.fonte}) — a decisão do CCB cita a ata da reunião com os membros presentes. </>
              )}
              {rito.quem_pediu && <>Quem pediu a mudança ({rito.quem_pediu.split(" (")[0]}) não a aprova sozinho. </>}
              O registro fica em seu nome, {eu.nome}.
            </p>
          )}
          <button className={decisao ? "botao botao-carimbo" : "botao"} type="submit" disabled={enviando}>
            {enviando ? (
              <LoaderCircle size={18} className="gira" aria-hidden="true" />
            ) : decisao ? (
              <Stamp size={18} aria-hidden="true" />
            ) : null}
            {enviando ? "Enviando…" : (ACAO[p.tipo] ?? "Responder")}
            {!enviando && !decisao && <Send size={17} className="seta" aria-hidden="true" />}
          </button>
        </>
      )}
    </form>
  );
}

function CampoDaPergunta({
  campo,
  valor,
  mudar,
}: {
  campo: Campo;
  valor: Valor | undefined;
  mudar: (v: Valor) => void;
}) {
  const id = `campo-${campo.nome}`;
  const rotulo = (
    <span className="campo-rotulo">
      {campo.rotulo}
      {campo.obrigatorio ? <abbr title="obrigatório"> *</abbr> : null}
    </span>
  );
  const ajuda = campo.ajuda ? <span className="campo-ajuda">{campo.ajuda}</span> : null;
  if (campo.tipo === "escolha") {
    return (
      <fieldset className="campo campo-escolha">
        <legend>{rotulo}</legend>
        {ajuda}
        {(campo.opcoes ?? []).map((o) => (
          <label key={o.valor} className="opcao">
            <input
              type="radio"
              name={campo.nome}
              value={o.valor}
              checked={valor === o.valor}
              onChange={() => mudar(o.valor)}
              required={campo.obrigatorio}
            />
            <span>{o.rotulo}</span>
          </label>
        ))}
      </fieldset>
    );
  }
  if (campo.tipo === "fontes") {
    return <CampoFontes campo={campo} valor={Array.isArray(valor) ? valor : []} mudar={mudar} />;
  }
  const texto = typeof valor === "string" ? valor : "";
  return (
    <label className="campo" htmlFor={id}>
      {rotulo}
      {campo.tipo === "texto_longo" ? (
        <textarea id={id} rows={3} value={texto} onChange={(e) => mudar(e.target.value)} required={campo.obrigatorio} />
      ) : (
        <input
          id={id}
          type={campo.tipo === "data" ? "date" : "text"}
          inputMode={campo.tipo === "numero" ? "decimal" : undefined}
          value={texto}
          onChange={(e) => mudar(e.target.value)}
          required={campo.obrigatorio}
        />
      )}
      {ajuda}
    </label>
  );
}

function CampoFontes({ campo, valor, mudar }: { campo: Campo; valor: FonteNova[]; mudar: (v: Valor) => void }) {
  const { eu, config } = useSessao();
  const [erro, setErro] = useState<string | null>(null);
  async function anexar(arquivos: FileList | null) {
    setErro(null);
    const novas: FonteNova[] = [];
    for (const a of Array.from(arquivos ?? [])) {
      try {
        const enviado = await api.enviarFonte(a);
        if (!enviado.legivel) setErro(`${enviado.nome_arquivo}: ${enviado.motivo} — traga a versão legível`);
        else novas.push({ arquivo: enviado, precedencia: config.precedencias[0] ?? "", origem: `enviado por ${eu.nome} pela web` });
      } catch (e) {
        setErro(e instanceof Error ? e.message : String(e));
      }
    }
    mudar([...valor, ...novas]);
  }
  return (
    <fieldset className="campo">
      <legend className="campo-rotulo">{campo.rotulo}</legend>
      {campo.ajuda && <span className="campo-ajuda">{campo.ajuda}</span>}
      {valor.map((f, i) => (
        <div key={f.arquivo.id} className="fonte-linha">
          <code>{f.arquivo.nome_arquivo}</code>
          <select
            aria-label={`Precedência de ${f.arquivo.nome_arquivo}`}
            value={f.precedencia}
            onChange={(e) => mudar(valor.map((x, j) => (j === i ? { ...x, precedencia: e.target.value } : x)))}
          >
            {config.precedencias.map((p) => (
              <option key={p}>{p}</option>
            ))}
          </select>
          <button type="button" className="botao-texto" onClick={() => mudar(valor.filter((_, j) => j !== i))}>
            <X size={15} aria-hidden="true" />
            Tirar
          </button>
        </div>
      ))}
      <label className="anexar">
        <input type="file" multiple onChange={(e) => void anexar(e.target.files)} aria-label="Anexar fonte nova" />
        <Paperclip size={17} aria-hidden="true" />
        <span>Anexar fonte nova</span>
      </label>
      {erro && <span className="campo-erro">{erro}</span>}
    </fieldset>
  );
}
