import "../acessos/acessos.css";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, Copy, KeyRound, LoaderCircle, Plus, ShieldAlert, UserMinus } from "lucide-react";
import { useRef, useState, type FormEvent } from "react";
import { api, ErroApi } from "../api";
import { Esqueleto } from "../componentes/Carregando";
import { Faixa } from "../componentes/Faixa";
import { Problemas } from "../componentes/Problemas";
import { usePode } from "../contexto";
import type { Acesso, AcessoCriado, Escopo } from "../tipos";
import { quando } from "../util";

const ORDEM: Escopo[] = ["ler", "operar", "auditar", "administrar"];
const TIPO = { pessoa: "pessoa", servico: "serviço" } as const;

/** Quem entra no Prumo por token e o que pode fazer. O token aparece uma vez, na criação; o banco
 * guarda só o hash. Ninguém revoga o próprio token por aqui. */
export default function TelaAcessos() {
  const pode = usePode("administrar");
  const cliente = useQueryClient();
  const q = useQuery({ queryKey: ["admin", "acessos"], queryFn: api.admin.acessos, enabled: pode });
  const [criado, setCriado] = useState<AcessoCriado | null>(null);

  if (!pode)
    return (
      <div className="pagina">
        <Faixa sobrescrito="Administração" icone={KeyRound} titulo="Acessos" />
        <div className="pagina-corpo sobe">
          <p className="aviso">Os acessos pedem o escopo administrar.</p>
        </div>
      </div>
    );

  const ativos = q.data?.acessos.filter((a) => a.ativo) ?? [];
  const revogados = q.data?.acessos.filter((a) => !a.ativo) ?? [];
  const atualizar = () => void cliente.invalidateQueries({ queryKey: ["admin", "acessos"] });

  return (
    <div className="pagina">
      <Faixa
        sobrescrito="Administração"
        icone={KeyRound}
        titulo="Acessos"
        tese="Quem entra no Prumo por token e o que cada um pode fazer. O token aparece uma única vez, quando é criado; o servidor guarda só o hash."
      />
      <div className="pagina-corpo pagina-larga sobe">
        {criado && <TokenNovo acesso={criado} aoFechar={() => setCriado(null)} />}

        <div className="acessos-mesa">
          <section aria-label="Acessos" className="cartao acessos-lista">
            {q.isPending ? (
              <Esqueleto rotulo="Carregando os acessos" linhas={4} />
            ) : q.isError ? (
              <Problemas titulo={(q.error as Error).message} itens={[]} />
            ) : (
              <>
                <h2 className="acessos-titulo">
                  Ativos <span className="acessos-contagem">{ativos.length}</span>
                </h2>
                <TabelaAcessos itens={ativos} aoRevogar={atualizar} />
                {revogados.length > 0 && (
                  <details className="acessos-revogados">
                    <summary>
                      Revogados <span className="acessos-contagem">{revogados.length}</span>
                    </summary>
                    <TabelaAcessos itens={revogados} aoRevogar={atualizar} />
                  </details>
                )}
              </>
            )}
            <p className="lista-meta acessos-entra">
              Contas da organização (Microsoft Entra ID) não aparecem aqui: recebem os escopos pelos papéis de aplicativo <code>Prumo.Operar</code>,{" "}
              <code>Prumo.Auditar</code> e <code>Prumo.Administrar</code>, no Azure.
            </p>
          </section>

          <aside className="acessos-lado">
            <NovoAcesso
              escopos={q.data?.escopos}
              aoCriar={(a) => {
                setCriado(a);
                atualizar();
              }}
            />
          </aside>
        </div>
      </div>
    </div>
  );
}

function Escopos({ itens }: { itens: Escopo[] }) {
  return (
    <span className="escopos">
      {itens.map((e) => (
        <span key={e} className={`escopo escopo-${e}`}>
          {e}
        </span>
      ))}
    </span>
  );
}

function TabelaAcessos({ itens, aoRevogar }: { itens: Acesso[]; aoRevogar: () => void }) {
  if (!itens.length) return <p className="aviso">Nenhum acesso por token ainda.</p>;
  return (
    <div className="tabela-rolagem">
      <table className="tabela tabela-acessos">
        <thead>
          <tr>
            <th scope="col">Quem</th>
            <th scope="col">Escopos</th>
            <th scope="col">
              <span className="sr-only">Ação</span>
            </th>
          </tr>
        </thead>
        <tbody>
          {itens.map((a) => (
            <LinhaAcesso key={a.prefixo} acesso={a} aoRevogar={aoRevogar} />
          ))}
        </tbody>
      </table>
    </div>
  );
}

function LinhaAcesso({ acesso: a, aoRevogar }: { acesso: Acesso; aoRevogar: () => void }) {
  const [confirmando, setConfirmando] = useState(false);
  const revogar = useMutation({ mutationFn: () => api.admin.revogarAcesso(a.prefixo), onSuccess: aoRevogar });
  return (
    <tr className={a.ativo ? undefined : "acesso-revogado"}>
      <td>
        <span className="acesso-nome">
          {a.nome}
          {a.voce && <span className="acesso-voce">você</span>}
        </span>
        <span className="acesso-meta">
          {TIPO[a.tipo]} · <code>{a.prefixo}…</code>
        </span>
        <span className="acesso-meta">
          criado em {quando(a.criado_em)} por {a.criado_por}
        </span>
      </td>
      <td>
        <Escopos itens={a.escopos} />
      </td>
      <td className="acesso-acao">
        {!a.ativo ? (
          <span className="acesso-meta">revogado em {quando(a.revogado_em ?? "")}</span>
        ) : a.voce ? (
          <span className="acesso-meta" title="Entre com outro token para revogar este">
            em uso nesta sessão
          </span>
        ) : confirmando ? (
          <span className="acesso-confirmar">
            <button type="button" className="botao-perigo" onClick={() => revogar.mutate()} disabled={revogar.isPending}>
              {revogar.isPending ? <LoaderCircle size={15} className="gira" aria-hidden="true" /> : <UserMinus size={15} aria-hidden="true" />}
              Revogar agora
            </button>
            <button type="button" className="botao-texto" onClick={() => setConfirmando(false)}>
              Manter
            </button>
          </span>
        ) : (
          <button type="button" className="botao-texto" onClick={() => setConfirmando(true)}>
            <UserMinus size={15} aria-hidden="true" />
            Revogar
          </button>
        )}
        {revogar.error && <span className="campo-erro">{(revogar.error as Error).message}</span>}
      </td>
    </tr>
  );
}

function NovoAcesso({ escopos: guia, aoCriar }: { escopos?: Record<Escopo, string>; aoCriar: (a: AcessoCriado) => void }) {
  const [nome, setNome] = useState("");
  const [tipo, setTipo] = useState<"pessoa" | "servico">("pessoa");
  const [escopos, setEscopos] = useState<Escopo[]>(["ler", "operar"]);
  const [erro, setErro] = useState<ErroApi | null>(null);
  const [rodada, setRodada] = useState(0); // campo novo a cada criação: vazio sem acusar "obrigatório"
  const criar = useMutation({
    mutationFn: () => api.admin.criarAcesso({ nome: nome.trim(), tipo, escopos }),
    onSuccess: (a) => {
      setNome("");
      setRodada((n) => n + 1);
      setErro(null);
      aoCriar(a);
    },
    onError: (e) => setErro(e instanceof ErroApi ? e : new ErroApi(0, String(e))),
  });
  function enviar(ev: FormEvent) {
    ev.preventDefault();
    criar.mutate();
  }
  const alternar = (e: Escopo) => setEscopos((atual) => (atual.includes(e) ? atual.filter((x) => x !== e) : ORDEM.filter((x) => x === e || atual.includes(x))));
  return (
    <form className="cartao acesso-novo" onSubmit={enviar} aria-label="Novo acesso">
      <h2 className="acessos-titulo">Novo acesso</h2>
      <label className="campo">
        <span className="campo-rotulo">
          {tipo === "pessoa" ? "Nome da pessoa" : "Nome do serviço"}
          <abbr title="obrigatório"> *</abbr>
        </span>
        <input key={rodada} value={nome} onChange={(e) => setNome(e.target.value)} required minLength={2} placeholder={tipo === "pessoa" ? "Paula Reis" : "Integração Teams"} />
        <span className="campo-ajuda">{tipo === "pessoa" ? "o nome que vai nas atas como quem registrou" : "o sistema que vai chamar a API"}</span>
      </label>
      <fieldset className="acesso-tipo">
        <legend className="campo-rotulo">Tipo</legend>
        {(["pessoa", "servico"] as const).map((t) => (
          <label key={t} className={`acesso-tipo-opcao${tipo === t ? " marcado" : ""}`}>
            <input type="radio" name="tipo" value={t} checked={tipo === t} onChange={() => setTipo(t)} />
            {t === "pessoa" ? "Pessoa" : "Serviço"}
          </label>
        ))}
      </fieldset>
      <fieldset className="acesso-fieldset">
        <legend className="campo-rotulo">
          Escopos<abbr title="obrigatório"> *</abbr>
        </legend>
        {ORDEM.map((e) => (
          <label key={e} className="acesso-escopo">
            <input type="checkbox" checked={escopos.includes(e)} onChange={() => alternar(e)} />
            <span>
              <span className={`escopo escopo-${e}`}>{e}</span>
              {guia && <span className="acesso-meta">{guia[e]}</span>}
            </span>
          </label>
        ))}
      </fieldset>
      {escopos.includes("administrar") && (
        <p className="nota nota-alerta">
          <ShieldAlert size={16} aria-hidden="true" />
          <span>Administrar abre o admin do método e esta tela: quem recebe pode criar e revogar acessos.</span>
        </p>
      )}
      {erro && <Problemas titulo={erro.message} itens={erro.problemas} />}
      <button type="submit" className="botao" disabled={criar.isPending || !escopos.length}>
        {criar.isPending ? <LoaderCircle size={17} className="gira" aria-hidden="true" /> : <Plus size={17} aria-hidden="true" />}
        {criar.isPending ? "Criando…" : "Criar acesso"}
      </button>
    </form>
  );
}

function TokenNovo({ acesso, aoFechar }: { acesso: AcessoCriado; aoFechar: () => void }) {
  const campo = useRef<HTMLInputElement>(null);
  const [copiado, setCopiado] = useState<"sim" | "selecionado" | null>(null);
  async function copiar() {
    try {
      await navigator.clipboard.writeText(acesso.token);
      setCopiado("sim");
    } catch {
      campo.current?.select();
      setCopiado("selecionado");
    }
  }
  return (
    <section className="token-novo" role="status" aria-label={`Token de ${acesso.nome}`}>
      <div className="token-novo-cabeca">
        <KeyRound size={18} aria-hidden="true" />
        <p>
          <strong>Token de {acesso.nome}</strong> — copie e entregue agora. Ele não aparece de novo: se perder, revogue e crie outro.
        </p>
      </div>
      <div className="token-novo-linha">
        <input ref={campo} className="mono" readOnly value={acesso.token} aria-label="Token" onFocus={(e) => e.currentTarget.select()} />
        <button type="button" className="botao" onClick={() => void copiar()}>
          {copiado === "sim" ? <Check size={17} aria-hidden="true" /> : <Copy size={17} aria-hidden="true" />}
          {copiado === "sim" ? "Copiado" : "Copiar"}
        </button>
        <button type="button" className="botao-secundario" onClick={aoFechar}>
          Já entreguei
        </button>
      </div>
      {copiado === "selecionado" && <p className="acesso-meta">O navegador não deixou copiar sozinho: o token está selecionado — use Cmd+C (ou Ctrl+C).</p>}
      <p className="acesso-meta">
        Escopos: <Escopos itens={acesso.escopos} /> · envie por um canal privado, nunca no grupo.
      </p>
    </section>
  );
}
