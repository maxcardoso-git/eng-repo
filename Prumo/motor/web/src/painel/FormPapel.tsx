import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Landmark, LoaderCircle, UserMinus, Users, X } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";
import { createPortal } from "react-dom";
import { api, ErroApi } from "../api";
import { Campo } from "../componentes/Campo";
import { Problemas } from "../componentes/Problemas";
import type { Artefato, NomePapel, QuorumCcb } from "../tipos";
import { dataBr } from "./formato";

const RITO: Record<string, string> = {
  entrada: "G0 / GA",
  pedido: "Pedido fora da base",
  controle: "G3",
  encerramento: "G4",
};
const TEMAS_DA_FONTE = ["01-iniciacao", "03-planejamento", "08-governanca-e-decisoes"];

/** Os papéis do projeto: atribuir ou retirar, com a fonte aprovada que nomeia a pessoa. É daqui que
 * a API confere a alçada de cada decisão e o aceite das entregas. */
export function FormPapel({ slug, nome, hoje, aoFechar }: { slug: string; nome: string; hoje: string; aoFechar: () => void }) {
  const cliente = useQueryClient();
  const papeis = useQuery({ queryKey: ["papeis", slug], queryFn: () => api.papeis(slug) });
  const projeto = useQuery({ queryKey: ["projeto", slug], queryFn: () => api.projeto(slug) });
  const fontes = (projeto.data?.artefatos ?? []).filter((a) => TEMAS_DA_FONTE.includes(a.tema) && a.aprovador);
  const [retirando, setRetirando] = useState(false);
  const [papel, setPapel] = useState<NomePapel>("patrocinador");
  const [pessoa, setPessoa] = useState("");
  const [desde, setDesde] = useState(hoje);
  const [fonte, setFonte] = useState("");
  const [motivo, setMotivo] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState<ErroApi | null>(null);

  useEffect(() => {
    function tecla(ev: KeyboardEvent) {
      if (ev.key === "Escape") aoFechar();
    }
    window.addEventListener("keydown", tecla);
    return () => window.removeEventListener("keydown", tecla);
  }, [aoFechar]);

  function retirar(p: NomePapel, quem: string) {
    setRetirando(true);
    setPapel(p);
    setPessoa(quem);
    setMotivo("");
    setErro(null);
  }
  function atribuir() {
    setRetirando(false);
    setPessoa("");
    setMotivo("");
    setErro(null);
  }

  async function enviar(ev: FormEvent) {
    ev.preventDefault();
    setEnviando(true);
    setErro(null);
    try {
      await api.registrarPapel(slug, { papel, pessoa, ativo: !retirando, desde, fonte, motivo: motivo.trim() || null });
      void cliente.invalidateQueries({ queryKey: ["painel"] });
      void cliente.invalidateQueries({ queryKey: ["papeis", slug] });
      void cliente.invalidateQueries({ queryKey: ["avisos"] });
      atribuir();
    } catch (e) {
      setErro(e instanceof ErroApi ? e : new ErroApi(0, String(e)));
    } finally {
      setEnviando(false);
    }
  }

  const atuais = papeis.data?.atuais ?? [];
  return createPortal(
    <div className="editor-fundo" role="presentation" onMouseDown={(e) => e.target === e.currentTarget && aoFechar()}>
      <form className="form-medicao" role="dialog" aria-modal="true" aria-label={`Papéis de ${nome}`} onSubmit={(e) => void enviar(e)}>
        <header className="editor-cabeca">
          <div>
            <p className="sobrescrito">
              <Landmark size={13} aria-hidden="true" />
              Papéis e alçada
            </p>
            <h2>{nome}</h2>
          </div>
          <button type="button" className="botao-icone" onClick={aoFechar} aria-label="Fechar" title="Fechar (Esc)">
            <X size={18} aria-hidden="true" />
          </button>
        </header>
        <div className="form-medicao-corpo">
          <p className="nota">
            <Landmark size={16} aria-hidden="true" />
            <span>
              Com papéis registrados, a API só aceita a decisão de quem tem a alçada e o aceite de entrega do aceitante ou do patrocinador. Sem papéis, a
              decisão passa e a ata diz <strong>[SEM ALÇADA FORMALIZADA]</strong>.
            </span>
          </p>
          {papeis.data && (
            <dl className="alcada-ritos">
              {Object.entries(papeis.data.alcada).map(([rito, quem]) => (
                <div key={rito}>
                  <dt>{RITO[rito] ?? rito}</dt>
                  <dd>{quem.join(" ou ")}</dd>
                </div>
              ))}
            </dl>
          )}
          {papeis.data && (
            <QuorumDoCcb
              slug={slug}
              hoje={hoje}
              fontes={fontes}
              atual={papeis.data.quorum_ccb}
              membros={atuais.filter((x) => x.papel === "ccb").length}
            />
          )}
          {atuais.length ? (
            <div className="tabela-rolagem">
              <table className="tabela tabela-compacta">
                <caption className="sr-only">Papéis atuais</caption>
                <thead>
                  <tr>
                    <th scope="col">Papel</th>
                    <th scope="col">Pessoa</th>
                    <th scope="col" className="num">
                      Desde
                    </th>
                    <th scope="col">Fonte</th>
                    <th scope="col">
                      <span className="sr-only">Ação</span>
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {atuais.map((x) => (
                    <tr key={`${x.papel}-${x.pessoa}`}>
                      <td>{x.nome_do_papel}</td>
                      <td>{x.pessoa}</td>
                      <td className="num">{dataBr(x.desde)}</td>
                      <td>
                        <code>{x.fonte}</code>
                      </td>
                      <td>
                        <button type="button" className="botao-texto" onClick={() => retirar(x.papel, x.pessoa)}>
                          <UserMinus size={15} aria-hidden="true" />
                          Retirar
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="lista-meta">{papeis.isLoading ? "Carregando…" : "Nenhum papel registrado ainda."}</p>
          )}

          <h3 className="form-subtitulo">{retirando ? `Retirar: ${pessoa}` : "Atribuir um papel"}</h3>
          <div className="grade">
            <Campo rotulo="Papel" obrigatorio>
              <select value={papel} onChange={(e) => setPapel(e.target.value as NomePapel)} disabled={retirando} required>
                {Object.entries(papeis.data?.papeis ?? {}).map(([k, rotulo]) => (
                  <option key={k} value={k}>
                    {rotulo}
                  </option>
                ))}
              </select>
            </Campo>
            <Campo rotulo="Pessoa" obrigatorio ajuda={retirando ? undefined : "o nome como está no documento"}>
              <input value={pessoa} onChange={(e) => setPessoa(e.target.value)} readOnly={retirando} required />
            </Campo>
            <Campo rotulo="Desde" obrigatorio>
              <input type="date" value={desde} max={hoje} onChange={(e) => setDesde(e.target.value)} required />
            </Campo>
            <Campo
              rotulo="Fonte (aprovada)"
              obrigatorio
              ajuda={fontes.length ? "termo de abertura, plano (RACI, comunicação) ou ata" : "nenhum termo, plano ou ata aprovado no catálogo"}
            >
              <select value={fonte} onChange={(e) => setFonte(e.target.value)} required className="mono">
                <option value="">—</option>
                {fontes.map((a) => (
                  <option key={a.ref} value={a.ref}>
                    {a.ref} · {a.documento}
                  </option>
                ))}
              </select>
            </Campo>
          </div>
          <Campo rotulo={retirando ? "Por que sai" : "Observação"} obrigatorio={retirando} largo>
            <textarea rows={2} value={motivo} onChange={(e) => setMotivo(e.target.value)} required={retirando} />
          </Campo>
          {erro && <Problemas titulo={erro.message} itens={erro.problemas} />}
        </div>
        <footer className="editor-rodape">
          <div className="editor-acoes">
            <p className="cartao-ajuda">Papel registrado não se apaga: retirar é um registro novo, com a fonte.</p>
            {retirando ? (
              <button type="button" className="botao-secundario" onClick={atribuir}>
                Voltar a atribuir
              </button>
            ) : (
              <button type="button" className="botao-secundario" onClick={aoFechar}>
                Fechar
              </button>
            )}
            <button type="submit" className="botao" disabled={enviando || !papeis.data}>
              {enviando ? (
                <LoaderCircle size={17} className="gira" aria-hidden="true" />
              ) : retirando ? (
                <UserMinus size={17} aria-hidden="true" />
              ) : (
                <Landmark size={17} aria-hidden="true" />
              )}
              {enviando ? "Registrando…" : retirando ? "Retirar o papel" : "Atribuir o papel"}
            </button>
          </div>
        </footer>
      </form>
    </div>,
    document.body,
  );
}

/** O quórum do CCB: quantos membros a ata da reunião precisa nomear para a decisão valer (pedido
 * fora da base e G3). Sem registro, vale 1 e a ata diz que não está formalizado. Botões, não
 * formulário: este bloco vive dentro do formulário dos papéis. */
function QuorumDoCcb({ slug, hoje, fontes, atual, membros }: { slug: string; hoje: string; fontes: Artefato[]; atual: QuorumCcb | null; membros: number }) {
  const cliente = useQueryClient();
  const [aberto, setAberto] = useState(false);
  const [quorum, setQuorum] = useState(String(atual?.quorum ?? 2));
  const [desde, setDesde] = useState(hoje);
  const [fonte, setFonte] = useState("");
  const [motivo, setMotivo] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState<ErroApi | null>(null);

  async function registrar() {
    setEnviando(true);
    setErro(null);
    try {
      await api.registrarQuorumCcb(slug, { quorum: Number(quorum), vigente_desde: desde, fonte, motivo });
      void cliente.invalidateQueries({ queryKey: ["papeis", slug] });
      void cliente.invalidateQueries({ queryKey: ["painel"] });
      setAberto(false);
      setMotivo("");
    } catch (e) {
      setErro(e instanceof ErroApi ? e : new ErroApi(0, String(e)));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <section className="quorum-ccb" aria-label="Quórum do CCB">
      <p className="quorum-ccb-linha">
        <Users size={16} aria-hidden="true" />
        <span>
          {atual ? (
            <>
              <strong>Quórum do CCB: {atual.quorum}</strong> ({atual.fonte}, desde {dataBr(atual.vigente_desde)})
              {atual.quorum >= 2 ? " — a decisão do CCB cita a ata da reunião, que precisa nomear os membros presentes." : "."}
            </>
          ) : (
            <>
              <strong>Quórum do CCB não formalizado</strong> — vale 1 membro, e a ata diz isso.
            </>
          )}{" "}
          Quem pediu a mudança não a aprova sozinho. {membros} membro(s) do CCB registrado(s).
        </span>
        {!aberto && (
          <button type="button" className="botao-texto" onClick={() => setAberto(true)}>
            {atual ? "Mudar o quórum" : "Registrar o quórum"}
          </button>
        )}
      </p>
      {aberto && (
        <div className="quorum-ccb-form">
          <div className="grade">
            <Campo rotulo="Quórum (membros)" obrigatorio ajuda="quantos a ata precisa nomear">
              <input type="number" min={1} max={9} value={quorum} onChange={(e) => setQuorum(e.target.value)} />
            </Campo>
            <Campo rotulo="Vale desde" obrigatorio>
              <input type="date" value={desde} max={hoje} onChange={(e) => setDesde(e.target.value)} />
            </Campo>
            <Campo rotulo="Fonte (aprovada)" obrigatorio ajuda="termo de abertura, plano de mudanças ou ata">
              <select value={fonte} onChange={(e) => setFonte(e.target.value)} className="mono">
                <option value="">—</option>
                {fontes.map((a) => (
                  <option key={a.ref} value={a.ref}>
                    {a.ref} · {a.documento}
                  </option>
                ))}
              </select>
            </Campo>
          </div>
          <Campo rotulo="Por que este quórum" obrigatorio largo>
            <textarea rows={2} value={motivo} onChange={(e) => setMotivo(e.target.value)} />
          </Campo>
          {erro && <Problemas titulo={erro.message} itens={erro.problemas} />}
          <div className="quorum-ccb-acoes">
            <button type="button" className="botao-secundario" onClick={() => setAberto(false)}>
              Cancelar
            </button>
            <button type="button" className="botao" onClick={() => void registrar()} disabled={enviando || !fonte || motivo.trim().length < 10}>
              {enviando ? <LoaderCircle size={17} className="gira" aria-hidden="true" /> : <Users size={17} aria-hidden="true" />}
              Registrar o quórum
            </button>
          </div>
        </div>
      )}
    </section>
  );
}
