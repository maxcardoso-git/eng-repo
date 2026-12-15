import { useQuery } from "@tanstack/react-query";
import { BookOpen, ChevronDown, Code2, FilePen, Gauge, Hand, Sparkles, X } from "lucide-react";
import { useState } from "react";
import { api } from "../api";
import { Esqueleto } from "../componentes/Carregando";
import { Markdown } from "../componentes/Markdown";
import type { CaminhoDoRito, Metodo, Passo } from "../tipos";
import { duracao } from "./disposicao";
import { nomeDoPasso, ROTULO_DO_TIPO } from "./Nos";

/** Tira o cabeçalho YAML do SKILL.md (name, description), que é para a ferramenta, não para ler. */
function semCabecalho(texto: string): string {
  return texto.replace(/^---\n[\s\S]*?\n---\n/, "");
}

function Protocolo({ arquivo, aoPropor }: { arquivo: string; aoPropor: (arquivo: string) => void }) {
  const [aberto, setAberto] = useState(false);
  const q = useQuery({ queryKey: ["admin", "texto", arquivo], queryFn: () => api.admin.texto(arquivo), enabled: aberto });
  return (
    <div className={aberto ? "protocolo protocolo-aberto" : "protocolo"}>
      <div className="protocolo-cabeca">
        <button type="button" className="protocolo-alternar" onClick={() => setAberto(!aberto)} aria-expanded={aberto}>
          <BookOpen size={16} aria-hidden="true" />
          <span>
            <code>{arquivo}</code>
          </span>
          <ChevronDown size={16} className="protocolo-seta" aria-hidden="true" />
        </button>
        <button type="button" className="botao-secundario botao-pequeno" onClick={() => aoPropor(arquivo)}>
          <FilePen size={15} aria-hidden="true" />
          Propor mudança
        </button>
      </div>
      {aberto && (
        <div className="protocolo-texto">
          {q.isPending ? <Esqueleto rotulo="Abrindo o protocolo" linhas={5} /> : q.data ? <Markdown texto={semCabecalho(q.data.conteudo)} /> : null}
        </div>
      )}
    </div>
  );
}

export function PainelPasso({
  passo,
  caminho,
  metodo,
  aoFechar,
  aoPropor,
}: {
  passo: Passo | null;
  caminho: CaminhoDoRito | null;
  metodo: Metodo | undefined;
  aoFechar: () => void;
  aoPropor: (arquivo: string) => void;
}) {
  if (!passo || passo.tipo === "inicio" || passo.tipo === "fim") {
    return (
      <aside className="painel-passo" aria-label="Como ler o grafo">
        <p className="sobrescrito">Como ler</p>
        <h2 className="painel-passo-titulo">O grafo é o rito como ele roda</h2>
        <p className="painel-passo-resumo">
          Tirado do próprio motor: cada passo, cada ligação e cada desvio. Clique num passo para ver o
          que ele faz e, nos passos de IA, o protocolo do agente que ele lê.
        </p>
        <ul className="legenda">
          <li>
            <span className="legenda-cor legenda-ia">
              <Sparkles size={13} aria-hidden="true" />
            </span>
            <span>
              <strong>IA</strong> — chama o modelo de IA com a Constituição e o SKILL.md do agente; o motor confere a saída.
            </span>
          </li>
          <li>
            <span className="legenda-cor legenda-pausa">
              <Hand size={13} aria-hidden="true" />
            </span>
            <span>
              <strong>Espera alguém</strong> — o rito para e pergunta: estimativa, confirmação ou a decisão.
            </span>
          </li>
          <li>
            <span className="legenda-cor legenda-codigo">
              <Code2 size={13} aria-hidden="true" />
            </span>
            <span>
              <strong>Regra em código</strong> — números, classificação, publicação e ata. A IA não toca.
            </span>
          </li>
          <li>
            <span className="legenda-traco" aria-hidden="true" />
            <span>Tracejado: ligação que depende do que o passo anterior encontrou.</span>
          </li>
        </ul>
        {metodo && (
          <section className="painel-passo-secao">
            <h3>
              <Gauge size={15} aria-hidden="true" />
              Limiares padrão
            </h3>
            <dl className="limiares">
              {metodo.limiares.map((l) => (
                <div key={l.nome}>
                  <dt>{l.nome.replaceAll("_", " ")}</dt>
                  <dd>{l.valor}</dd>
                </div>
              ))}
            </dl>
            <p className="painel-passo-nota">
              Definidos em <code>{metodo.fonte_dos_limiares}</code> e conferidos com o código pelos testes. A calibração de
              cada projeto fica na ata do G1, não aqui.
            </p>
            <button type="button" className="botao-secundario botao-pequeno" onClick={() => aoPropor(metodo.fonte_dos_limiares)}>
              <FilePen size={15} aria-hidden="true" />
              Propor mudança nos limiares
            </button>
          </section>
        )}
      </aside>
    );
  }

  const visitas = caminho?.visitas.filter((v) => v.no === passo.id) ?? [];
  const chamada = caminho?.chamadas[passo.id];
  const agora = caminho?.atual.includes(passo.id);
  const total = visitas.reduce((s, v) => s + (v.segundos ?? 0), 0);
  return (
    <aside className="painel-passo" aria-label={`Passo ${nomeDoPasso(passo.id)}`}>
      <div className="painel-passo-topo">
        <span className={`tipo-passo tipo-${passo.tipo}`}>{passo.tipo === "ia" ? "IA" : ROTULO_DO_TIPO[passo.tipo]}</span>
        <button type="button" className="botao-icone" onClick={aoFechar} aria-label="Fechar o passo" title="Fechar">
          <X size={17} aria-hidden="true" />
        </button>
      </div>
      <h2 className="painel-passo-titulo">{nomeDoPasso(passo.id)}</h2>
      <p className="painel-passo-id">
        <code>{passo.id}</code>
      </p>
      {passo.resumo && <p className="painel-passo-resumo">{passo.resumo}</p>}

      {caminho && (
        <section className="painel-passo-secao">
          <h3>Neste rito</h3>
          {agora ? (
            <p className="painel-passo-agora">O rito está aqui agora{caminho.estado === "aguardando" ? ", esperando resposta" : ""}.</p>
          ) : visitas.length === 0 ? (
            <p className="vazio">O rito ainda não passou por aqui.</p>
          ) : null}
          {visitas.length > 0 && (
            <dl className="numeros-do-passo">
              <div>
                <dt>Passagens</dt>
                <dd>{visitas.length}</dd>
              </div>
              <div>
                <dt>{passo.tipo === "pausa" ? "Espera" : "Duração"}</dt>
                <dd>{duracao(total)}</dd>
              </div>
              {chamada && (
                <>
                  <div>
                    <dt>Tentativas</dt>
                    <dd>{chamada.tentativas}</dd>
                  </div>
                  <div>
                    <dt>Recusadas</dt>
                    <dd>{chamada.recusas}</dd>
                  </div>
                </>
              )}
            </dl>
          )}
          {chamada && (
            <p className="painel-passo-nota">
              Modelo <code>{chamada.modelo}</code>
              {chamada.recusas > 0 ? " — a validação recusou e a IA refez; a resposta aceita é a que valeu." : "."}
            </p>
          )}
        </section>
      )}

      {passo.tipo === "ia" && (
        <section className="painel-passo-secao">
          <h3>
            <Sparkles size={15} aria-hidden="true" />
            Agente
          </h3>
          <p className="painel-passo-nota">
            O passo lê a Constituição e o protocolo do agente a cada chamada. Mudar o protocolo muda o que a IA faz aqui — e
            em todo passo que usa o mesmo agente.
          </p>
          {(passo.agentes ?? []).map((a) => (
            <Protocolo key={a} arquivo={`${a}/SKILL.md`} aoPropor={aoPropor} />
          ))}
        </section>
      )}

      {(passo.autores?.length ?? 0) > 0 && (
        <section className="painel-passo-secao">
          <h3>Publica em nome de</h3>
          <p className="painel-passo-nota">
            {passo.autores?.map((a) => <code key={a}>{a}</code>).reduce<React.ReactNode[]>((acc, el, k) => (k ? [...acc, ", ", el] : [el]), [])}
            {" — "}autoria dos artefatos que este passo grava; não chama a IA.
          </p>
        </section>
      )}

      {passo.tipo !== "ia" && metodo && (
        <section className="painel-passo-secao">
          <h3>O que rege este passo</h3>
          <p className="painel-passo-nota">
            {passo.tipo === "pausa"
              ? "A pergunta e o que ela aceita são regra do motor (Art. 2: decisão nominal de quem tem alçada)."
              : "É código, conferido com o método pelos testes de conformidade."}{" "}
            O texto do método que o fundamenta está na Constituição:
          </p>
          <Protocolo arquivo="CONSTITUICAO.md" aoPropor={aoPropor} />
        </section>
      )}
    </aside>
  );
}
