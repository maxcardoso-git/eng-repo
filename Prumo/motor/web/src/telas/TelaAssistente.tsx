import "../painel/painel.css";
import "../assistente/assistente.css";
import { useQuery } from "@tanstack/react-query";
import { ArrowUp, CircleAlert, MessagesSquare, Square, TriangleAlert, X } from "lucide-react";
import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from "react";
import { Link, useSearchParams } from "react-router";
import { api, ErroApi, perguntarAoAssistente } from "../api";
import { aplicar, historico, pergunta, resposta, type MensagemConversa } from "../assistente/conversa";
import { GraficoDoAssistente } from "../assistente/GraficoDoAssistente";
import { Faixa } from "../componentes/Faixa";
import { Markdown } from "../componentes/Markdown";
import { Prumo } from "../componentes/Prumo";
import { useSessao } from "../contexto";

const GUARDADA = "prumo.assistente";

function sugestoes(nomes: string[], projeto: string | null): { grupo: string; texto: string }[] {
  if (projeto)
    return [
      {
        grupo: "Situação",
        texto: `Como está ${projeto}? Resuma custo, prazo e riscos.`,
      },
      {
        grupo: "Custo",
        texto: `Mostre a curva S de ${projeto} e diga o que ela indica.`,
      },
      {
        grupo: "Prazo",
        texto: `Quais marcos de ${projeto} estão atrasados e quanto?`,
      },
      {
        grupo: "Riscos",
        texto: `Quais riscos de ${projeto} estão altos e sem resposta?`,
      },
    ];
  const [a, b] = nomes;
  return [
    {
      grupo: "Portfólio",
      texto: "Quais projetos estão em vermelho, e por quê?",
    },
    {
      grupo: "Portfólio",
      texto: "Compare custo e prazo de todos os projetos num gráfico.",
    },
    ...(a ? [{ grupo: "Projeto", texto: `Como está ${a}?` }] : []),
    ...(b
      ? [
          {
            grupo: "Projeto",
            texto: `Mostre a evolução do IDC e do IDP de ${b}.`,
          },
        ]
      : []),
    { grupo: "Riscos", texto: "Quais riscos altos estão sem resposta?" },
    { grupo: "Ação", texto: "O que pede ação agora no portfólio?" },
  ];
}

function lerGuardada(): MensagemConversa[] {
  try {
    const salvo = JSON.parse(sessionStorage.getItem(GUARDADA) ?? "[]") as MensagemConversa[];
    // resposta interrompida por recarregar a página não fica girando
    return salvo.map((m) => (m.estado === "consultando" || m.estado === "escrevendo" ? { ...m, estado: "parado" } : m));
  } catch {
    return [];
  }
}

/** O assistente do escritório: pergunta em linguagem natural, resposta com os dados registrados —
 * texto, gráficos e links para de onde cada número veio. A conversa fica só nesta aba. */
export default function TelaAssistente() {
  const { eu } = useSessao();
  const [busca, setBusca] = useSearchParams();
  const projetos = useQuery({ queryKey: ["projetos"], queryFn: api.projetos });
  const slug = busca.get("projeto");
  const doProjeto = projetos.data?.find((p) => p.slug === slug) ?? null;
  const [mensagens, setMensagens] = useState<MensagemConversa[]>(lerGuardada);
  const [texto, setTexto] = useState("");
  const controle = useRef<AbortController | null>(null);
  const fim = useRef<HTMLDivElement>(null);
  const campo = useRef<HTMLTextAreaElement>(null);
  const respondendo = mensagens.at(-1)?.papel === "assistente" && ["consultando", "escrevendo"].includes(mensagens.at(-1)?.estado ?? "");

  useEffect(() => {
    sessionStorage.setItem(GUARDADA, JSON.stringify(mensagens));
  }, [mensagens]);
  useEffect(() => {
    // acompanha a resposta enquanto ela cresce, se a pessoa está perto do fim
    const perto = window.innerHeight + window.scrollY >= document.body.scrollHeight - 240;
    if (perto) fim.current?.scrollIntoView({ block: "end" });
  }, [mensagens]);
  useEffect(() => () => controle.current?.abort(), []);

  async function perguntar(textoDaPergunta: string) {
    const limpo = textoDaPergunta.trim();
    if (!limpo || respondendo) return;
    setTexto("");
    const id = crypto.randomUUID();
    const corpo = { mensagens: historico(mensagens, limpo), projeto: slug };
    setMensagens((atual) => [...atual, pergunta(`${id}-p`, limpo), resposta(`${id}-r`)]);
    requestAnimationFrame(() => fim.current?.scrollIntoView({ block: "end", behavior: "smooth" }));
    const ac = new AbortController();
    controle.current = ac;
    const atualizar = (f: (m: MensagemConversa) => MensagemConversa) => setMensagens((atual) => atual.map((m) => (m.id === `${id}-r` ? f(m) : m)));
    try {
      await perguntarAoAssistente(corpo, (e) => atualizar((m) => aplicar(m, e)), ac.signal);
      atualizar((m) => (m.estado === "consultando" || m.estado === "escrevendo" ? { ...m, estado: "pronto" } : m));
    } catch (e) {
      if (ac.signal.aborted) atualizar((m) => ({ ...m, estado: "parado" }));
      else {
        const msg = e instanceof ErroApi ? [e.message, ...e.problemas].join(" — ") : "sem conexão com o Prumo";
        atualizar((m) => ({ ...m, estado: "erro", erro: msg }));
      }
    } finally {
      controle.current = null;
      campo.current?.focus();
    }
  }

  function enviar(ev: FormEvent) {
    ev.preventDefault();
    void perguntar(texto);
  }
  function tecla(ev: KeyboardEvent<HTMLTextAreaElement>) {
    if (ev.key === "Enter" && !ev.shiftKey && !ev.nativeEvent.isComposing) {
      ev.preventDefault();
      void perguntar(texto);
    }
  }
  function recomecar() {
    controle.current?.abort();
    setMensagens([]);
    campo.current?.focus();
  }

  const nomes = (projetos.data ?? []).map((p) => p.nome);
  return (
    <div className="pagina pagina-assistente">
      <Faixa
        compacta
        sobreposta={false}
        sobrescrito="Assistente"
        icone={MessagesSquare}
        titulo="Pergunte sobre os projetos"
        tese="Respostas com os dados do registro: cada número com a fonte, cada gráfico montado com o que está registrado."
      />
      <div className="pagina-corpo assistente-corpo">
        <div className="assistente-conversa" aria-live="polite" aria-busy={respondendo}>
          {mensagens.length === 0 ? (
            <section className="assistente-vazio" aria-label="Sugestões de pergunta">
              <p className="assistente-vazio-titulo">
                {doProjeto ? (
                  <>
                    Sobre <strong>{doProjeto.nome}</strong>, por exemplo:
                  </>
                ) : (
                  <>Comece por uma destas, ou escreva a sua:</>
                )}
              </p>
              <ul className="assistente-sugestoes">
                {sugestoes(nomes, doProjeto?.nome ?? null).map((s) => (
                  <li key={s.texto}>
                    <button type="button" onClick={() => void perguntar(s.texto)}>
                      <span className="assistente-sugestao-grupo">{s.grupo}</span>
                      <span>{s.texto}</span>
                    </button>
                  </li>
                ))}
              </ul>
            </section>
          ) : (
            mensagens.map((m) => (m.papel === "usuario" ? <Pergunta key={m.id} texto={m.texto} quem={eu.nome} /> : <Resposta key={m.id} m={m} />))
          )}
          <div ref={fim} className="assistente-fim" />
        </div>
      </div>
      <form className="assistente-compositor" onSubmit={enviar}>
        <div className="assistente-compositor-dentro">
          {doProjeto && (
            <div className="assistente-compositor-topo">
              <span className="assistente-contexto">
                Sobre: {doProjeto.nome}
                <button
                  type="button"
                  className="botao-icone botao-icone-pequeno"
                  aria-label="Perguntar sobre o portfólio todo"
                  title="Tirar o projeto do contexto"
                  onClick={() => {
                    busca.delete("projeto");
                    setBusca(busca, { replace: true });
                  }}
                >
                  <X size={13} aria-hidden="true" />
                </button>
              </span>
            </div>
          )}
          <div className="assistente-caixa">
            <textarea
              ref={campo}
              value={texto}
              onChange={(e) => setTexto(e.target.value)}
              onKeyDown={tecla}
              rows={Math.min(6, Math.max(1, texto.split("\n").length))}
              placeholder={doProjeto ? `Pergunte sobre ${doProjeto.nome}…` : "Pergunte sobre o portfólio, um projeto, riscos, marcos…"}
              aria-label="Sua pergunta"
              maxLength={8000}
              autoFocus
            />
            {respondendo ? (
              <button
                type="button"
                className="assistente-enviar assistente-parar"
                onClick={() => controle.current?.abort()}
                aria-label="Parar a resposta"
                title="Parar"
              >
                <Square size={15} fill="currentColor" aria-hidden="true" />
              </button>
            ) : (
              <button type="submit" className="assistente-enviar" disabled={!texto.trim()} aria-label="Perguntar" title="Perguntar (Enter)">
                <ArrowUp size={19} aria-hidden="true" />
              </button>
            )}
          </div>
          <p className="assistente-rodape">
            A conversa fica só nesta aba. Números conferidos com as fontes consultadas — confira pelos links.
            {mensagens.length > 0 && (
              <>
                <span className="assistente-sep" aria-hidden="true">·</span>
                <button type="button" className="botao-texto assistente-recomecar" onClick={recomecar}>
                  Nova conversa
                </button>
              </>
            )}
          </p>
        </div>
      </form>
    </div>
  );
}

function Pergunta({ texto, quem }: { texto: string; quem: string }) {
  return (
    <div className="assistente-pergunta">
      <span className="sr-only">{quem} perguntou:</span>
      <p>{texto}</p>
    </div>
  );
}

function Resposta({ m }: { m: MensagemConversa }) {
  const ativa = m.estado === "consultando" || m.estado === "escrevendo";
  const consultaAtual = m.consultas.at(-1);
  return (
    <article className={`assistente-resposta${ativa ? " assistente-ativa" : ""}`} aria-label="Resposta do assistente">
      <div className="assistente-fio" aria-hidden="true">
        <Prumo estado={ativa ? "executando" : m.estado === "erro" ? "parado_por_falha" : "lendo"} />
      </div>
      {m.blocos.map((b, k) => (b.tipo === "texto" ? <Markdown key={k} texto={b.texto} /> : <GraficoDoAssistente key={b.grafico.id + k} g={b.grafico} />))}
      {m.estado === "consultando" && (
        <p className="assistente-consultando" role="status">
          {consultaAtual ? `${consultaAtual}…` : "Pensando…"}
        </p>
      )}
      {m.estado === "erro" && (
        <p className="nota nota-alerta" role="alert">
          <CircleAlert size={16} aria-hidden="true" />
          <span>{m.erro}</span>
        </p>
      )}
      {m.estado === "parado" && <p className="assistente-parado">Resposta interrompida.</p>}
      {m.semFonte.length > 0 && (
        <p className="nota nota-alerta assistente-a-validar">
          <TriangleAlert size={16} aria-hidden="true" />
          <span>
            <strong>[A VALIDAR]</strong> {m.semFonte.join(", ")} — {m.semFonte.length > 1 ? "valores que não vieram" : "valor que não veio"} dos dados
            consultados. Confira antes de usar.
          </span>
        </p>
      )}
      {m.estado === "pronto" && (m.fontes.length > 0 || m.consultas.length > 0) && (
        <footer className="assistente-fontes">
          {m.fontes.length > 0 && <span className="assistente-fontes-rotulo">Fontes</span>}
          {m.fontes.map((f) => (
            <Link key={f.link} to={f.link} className="assistente-fonte">
              {f.rotulo}
            </Link>
          ))}
        </footer>
      )}
    </article>
  );
}
