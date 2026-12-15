import { BarChart3, BellRing, KeyRound, LogOut, MessageSquarePlus, MessagesSquare, Search, ShieldCheck, Workflow } from "lucide-react";
import { Link, NavLink, Outlet } from "react-router";
import { usePode, useSessao } from "../contexto";
import { iniciais } from "../util";

/** A moldura do escritório: marca, novo pedido, assistente, busca, painel, avisos, auditoria, admin, acessos e quem
 * está na sessão. Os projetos se abrem pela busca e pelo painel. */
export function Moldura() {
  const { eu, sair } = useSessao();
  const podeOperar = usePode("operar");
  const podeAuditar = usePode("auditar");
  const podeAdministrar = usePode("administrar");
  return (
    <div className="moldura">
      <a className="pular" href="#conteudo">
        Ir para o conteúdo
      </a>
      <nav className="trilho" aria-label="Navegação">
        <div className="trilho-aurora" aria-hidden="true" />
        <Link to="/" className="marca">
          <span className="marca-selo" aria-hidden="true">
            <svg className="marca-prumo" viewBox="0 0 24 40">
              <path className="marca-prumo-fio" d="M12 0v14" />
              <path className="marca-prumo-peso" d="M7 14h10l-1 4-4 14-4-14z" />
            </svg>
          </span>
          <span>
            <span className="marca-nome">Prumo</span>
            <span className="marca-sub">escritório de projetos</span>
          </span>
        </Link>
        {podeOperar && (
          <NavLink to="/" end className="trilho-novo">
            <MessageSquarePlus size={18} aria-hidden="true" />
            <span>Novo pedido</span>
          </NavLink>
        )}
        <NavLink to="/assistente" className="trilho-auditoria trilho-busca">
          <MessagesSquare size={18} aria-hidden="true" />
          <span>Assistente</span>
        </NavLink>
        <NavLink to="/busca" className="trilho-auditoria trilho-busca">
          <Search size={18} aria-hidden="true" />
          <span>Buscar projetos</span>
        </NavLink>
        <NavLink to="/painel" className="trilho-auditoria trilho-busca">
          <BarChart3 size={18} aria-hidden="true" />
          <span>Painel de indicadores</span>
        </NavLink>
        <NavLink to="/avisos" className="trilho-auditoria trilho-painel">
          <BellRing size={18} aria-hidden="true" />
          <span>Avisos e conformidade</span>
        </NavLink>
        {podeAuditar && (
          <NavLink to="/auditoria" className="trilho-auditoria">
            <ShieldCheck size={18} aria-hidden="true" />
            <span>Auditoria</span>
          </NavLink>
        )}
        {podeAdministrar && (
          <NavLink to="/admin" className="trilho-auditoria">
            <Workflow size={18} aria-hidden="true" />
            <span>Admin do método</span>
          </NavLink>
        )}
        {podeAdministrar && (
          <NavLink to="/acessos" className="trilho-auditoria">
            <KeyRound size={18} aria-hidden="true" />
            <span>Acessos</span>
          </NavLink>
        )}
        <footer className="trilho-eu">
          <span className="avatar" aria-hidden="true">
            {iniciais(eu.nome)}
          </span>
          <span className="trilho-quem">
            <span className="trilho-nome">{eu.nome}</span>
            <span className="trilho-escopos">
              {eu.origem === "entra" ? "conta da organização" : "token"} · {eu.escopos.join(", ")}
            </span>
          </span>
          <button type="button" className="botao-icone" onClick={sair} aria-label="Sair" title="Sair">
            <LogOut size={17} aria-hidden="true" />
          </button>
        </footer>
      </nav>
      <main className="conteudo" id="conteudo">
        <Outlet />
      </main>
    </div>
  );
}
