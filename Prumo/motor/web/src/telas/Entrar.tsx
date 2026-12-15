import { ArrowRight, Building2, Eye, EyeOff, KeyRound, ScrollText, Stamp, Waypoints } from "lucide-react";
import { useState, type FormEvent } from "react";
import { entrarComEntra, guardarToken } from "../sessao";
import type { ConfigWeb } from "../tipos";

/** "prumo_" + 43 caracteres (`secrets.token_urlsafe(32)` em `api/autenticacao.py`). As listas mostram
 * só os 14 primeiros — a etiqueta, que não entra. */
const TAMANHO_DO_TOKEN = 49;
const TAMANHO_DA_ETIQUETA = 14;

/** O que dizer antes de mandar um token claramente incompleto para a API. */
export function avisoDoToken(texto: string): string | null {
  const t = texto.trim();
  if (!t.startsWith("prumo_") || t.length >= TAMANHO_DO_TOKEN) return null;
  if (t.length === TAMANHO_DA_ETIQUETA)
    return `Isso é só a etiqueta do token — os ${TAMANHO_DA_ETIQUETA} primeiros caracteres, que aparecem nas listas. Cole a linha inteira: o token tem ${TAMANHO_DO_TOKEN}.`;
  return `O token está incompleto: tem ${t.length} de ${TAMANHO_DO_TOKEN} caracteres. Cole a linha inteira.`;
}

/** Entrada: conta Microsoft da organização, quando configurada, ou token de acesso da API. */
export function Entrar({ config, erro, aoEntrar }: { config: ConfigWeb | null; erro?: string; aoEntrar: () => void }) {
  const [token, setToken] = useState("");
  const [indo, setIndo] = useState(false);
  const [visivel, setVisivel] = useState(false);
  const [aviso, setAviso] = useState<string | null>(null);
  const tamanho = token.trim().length;
  function comToken(ev: FormEvent) {
    ev.preventDefault();
    const problema = avisoDoToken(token);
    setAviso(problema);
    if (problema) return;
    guardarToken(token);
    aoEntrar();
  }
  return (
    <main className="entrar">
      <section className="entrar-palco" aria-label="Prumo">
        <div className="entrar-aurora" aria-hidden="true" />
        <div className="entrar-marca">
          <span className="marca-selo marca-selo-grande" aria-hidden="true">
            <svg className="marca-prumo" viewBox="0 0 24 40">
              <path className="marca-prumo-fio" d="M12 0v14" />
              <path className="marca-prumo-peso" d="M7 14h10l-1 4-4 14-4-14z" />
            </svg>
          </span>
          <span>
            <span className="marca-nome">Prumo</span>
            <span className="marca-sub">escritório de projetos</span>
          </span>
        </div>
        <h1 className="entrar-titulo">
          O escritório lê, propõe e recomenda. <em>Quem tem alçada decide.</em>
        </h1>
        <ul className="entrar-pilares">
          <li>
            <Waypoints size={18} aria-hidden="true" />
            <span>Cada pedido segue o rito certo, escolhido pela evidência das fontes.</span>
          </li>
          <li>
            <ScrollText size={18} aria-hidden="true" />
            <span>Cada número aponta o trecho de onde saiu.</span>
          </li>
          <li>
            <Stamp size={18} aria-hidden="true" />
            <span>Cada decisão fica na ata, no nome de quem registrou.</span>
          </li>
        </ul>
      </section>

      <section className="entrar-folha" aria-label="Entrar">
        <header>
          <p className="sobrescrito">Acesso</p>
          <h2 className="entrar-chamada">Entrar no escritório</h2>
        </header>
        {erro && !aviso && (
          <p className="problemas" role="alert">
            {erro}
          </p>
        )}
        {config?.entra && (
          <button
            type="button"
            className="botao botao-largo"
            disabled={indo}
            onClick={() => {
              setIndo(true);
              void entrarComEntra();
            }}
          >
            <Building2 size={18} aria-hidden="true" />
            {indo ? "Indo para a Microsoft…" : "Entrar com a conta da organização"}
          </button>
        )}
        {config?.entra && <p className="entrar-ou">ou</p>}
        <form className="entrar-token" onSubmit={comToken}>
          <label className="campo">
            <span className="campo-rotulo">Token de acesso</span>
            <span className="campo-com-icone campo-com-acao">
              <KeyRound size={17} aria-hidden="true" />
              <input
                type={visivel ? "text" : "password"}
                className="mono"
                autoComplete="off"
                spellCheck={false}
                value={token}
                onChange={(e) => {
                  setToken(e.target.value);
                  setAviso(null);
                }}
                placeholder="prumo_…"
                aria-invalid={aviso ? true : undefined}
                aria-describedby="token-ajuda"
                required
              />
              <button
                type="button"
                className="botao-icone campo-acao"
                onClick={() => setVisivel(!visivel)}
                aria-label={visivel ? "Esconder o token" : "Mostrar o token"}
                aria-pressed={visivel}
                title={visivel ? "Esconder o token" : "Mostrar o token"}
              >
                {visivel ? <EyeOff size={17} aria-hidden="true" /> : <Eye size={17} aria-hidden="true" />}
              </button>
            </span>
            <span className="campo-ajuda" id="token-ajuda">
              {token.trim().startsWith("prumo_") ? `${tamanho} de ${TAMANHO_DO_TOKEN} caracteres. ` : ""}
              Emitido pelo administrador do escritório: cole a linha inteira. Fica só nesta aba: fechou, saiu.
            </span>
          </label>
          {aviso && (
            <p className="problemas" role="alert">
              {aviso}
            </p>
          )}
          <button type="submit" className={config?.entra ? "botao-secundario botao-largo" : "botao botao-largo"}>
            Entrar com token
            <ArrowRight size={18} className="seta" aria-hidden="true" />
          </button>
        </form>
      </section>
    </main>
  );
}
