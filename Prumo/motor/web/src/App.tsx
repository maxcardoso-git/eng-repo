import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { lazy, Suspense, useCallback, useEffect, useMemo, useState } from "react";
import { ArrowLeft, Compass } from "lucide-react";
import { createBrowserRouter, Link, RouterProvider } from "react-router";
import { api, configurarSessao, ErroApi } from "./api";
import { Abrindo, Esqueleto } from "./componentes/Carregando";
import { Faixa } from "./componentes/Faixa";
import { ContextoSessao, type Sessao } from "./contexto";
import { encerrarSessao, prepararEntra, tokenDaSessao } from "./sessao";
import { Entrar } from "./telas/Entrar";
import { Inicio } from "./telas/Inicio";
import { Moldura } from "./telas/Moldura";
import { TelaArtefato } from "./telas/TelaArtefato";
import { TelaAuditoria } from "./telas/TelaAuditoria";
import { TelaProjeto } from "./telas/TelaProjeto";
import { TelaRito } from "./telas/TelaRito";
import type { ConfigWeb, Eu } from "./tipos";

// O admin traz o React Flow: carrega só para quem abre a tela.
const TelaAdmin = lazy(() => import("./telas/TelaAdmin"));
const TelaPainel = lazy(() => import("./telas/TelaPainel"));
const TelaBusca = lazy(() => import("./telas/TelaBusca"));
const TelaAvisos = lazy(() => import("./telas/TelaAvisos"));
const TelaAcessos = lazy(() => import("./telas/TelaAcessos"));
const TelaAssistente = lazy(() => import("./telas/TelaAssistente"));

const cliente = new QueryClient({
  defaultOptions: {
    queries: {
      retry: (n, e) => !(e instanceof ErroApi && e.status >= 400 && e.status < 500) && n < 2,
      refetchOnWindowFocus: false,
      staleTime: 5_000,
    },
  },
});

function NaoEncontrada() {
  return (
    <div className="pagina">
      <Faixa sobrescrito="Endereço desconhecido" icone={Compass} titulo="Esta página não existe" tese="O link pode ter mudado, ou o projeto ainda não foi aberto no escritório." />
      <div className="pagina-corpo sobe">
        <div className="aviso">
          <Link to="/" className="botao-secundario">
            <ArrowLeft size={17} aria-hidden="true" />
            Voltar ao novo pedido
          </Link>
        </div>
      </div>
    </div>
  );
}

const roteador = createBrowserRouter([
  {
    element: <Moldura />,
    children: [
      { path: "/", element: <Inicio /> },
      { path: "/projetos/:slug", element: <TelaProjeto /> },
      { path: "/projetos/:slug/artefatos/:id", element: <TelaArtefato /> },
      { path: "/ritos/:id", element: <TelaRito /> },
      { path: "/auditoria", element: <TelaAuditoria /> },
      {
        path: "/avisos",
        element: (
          <Suspense
            fallback={
              <div className="pagina-corpo">
                <Esqueleto rotulo="Abrindo os avisos" linhas={6} />
              </div>
            }
          >
            <TelaAvisos />
          </Suspense>
        ),
      },
      {
        path: "/busca",
        element: (
          <Suspense
            fallback={
              <div className="pagina-corpo">
                <Esqueleto rotulo="Abrindo a busca" linhas={6} />
              </div>
            }
          >
            <TelaBusca />
          </Suspense>
        ),
      },
      {
        path: "/painel",
        element: (
          <Suspense
            fallback={
              <div className="pagina-corpo">
                <Esqueleto rotulo="Abrindo o painel" linhas={6} />
              </div>
            }
          >
            <TelaPainel />
          </Suspense>
        ),
      },
      {
        path: "/admin",
        element: (
          <Suspense
            fallback={
              <div className="pagina-corpo">
                <Esqueleto rotulo="Abrindo o admin do método" linhas={6} />
              </div>
            }
          >
            <TelaAdmin />
          </Suspense>
        ),
      },
      {
        path: "/assistente",
        element: (
          <Suspense
            fallback={
              <div className="pagina-corpo">
                <Esqueleto rotulo="Abrindo o assistente" linhas={4} />
              </div>
            }
          >
            <TelaAssistente />
          </Suspense>
        ),
      },
      {
        path: "/acessos",
        element: (
          <Suspense
            fallback={
              <div className="pagina-corpo">
                <Esqueleto rotulo="Abrindo os acessos" linhas={5} />
              </div>
            }
          >
            <TelaAcessos />
          </Suspense>
        ),
      },
      { path: "*", element: <NaoEncontrada /> },
    ],
  },
], {
  // subdiretório do build (--base do Vite, ex.: /Prumo/); na raiz, "/"
  basename: import.meta.env.BASE_URL.replace(/\/$/, "") || "/",
});

type Estado =
  | { fase: "carregando" }
  | { fase: "fora"; config: ConfigWeb | null; erro?: string }
  | { fase: "dentro"; config: ConfigWeb; eu: Eu };

export function App() {
  const [estado, setEstado] = useState<Estado>({ fase: "carregando" });

  const iniciar = useCallback(async () => {
    let config: ConfigWeb;
    try {
      config = await api.config();
    } catch (e) {
      setEstado({ fase: "fora", config: null, erro: `A API não respondeu: ${e instanceof Error ? e.message : e}` });
      return;
    }
    try {
      if (config.entra) await prepararEntra(config.entra);
    } catch (e) {
      setEstado({ fase: "fora", config, erro: `A entrada pela Microsoft falhou: ${e instanceof Error ? e.message : e}` });
      return;
    }
    configurarSessao(tokenDaSessao, () => {
      sessionStorage.removeItem("prumo.token");
      cliente.clear();
      setEstado({ fase: "fora", config, erro: "A sessão não vale mais. Entre de novo." });
    });
    if (!(await tokenDaSessao())) {
      setEstado({ fase: "fora", config });
      return;
    }
    try {
      setEstado({ fase: "dentro", config, eu: await api.eu() });
    } catch (e) {
      sessionStorage.removeItem("prumo.token");
      setEstado({ fase: "fora", config, erro: e instanceof ErroApi && e.status === 401 ? "Token ou conta não reconhecidos." : String(e) });
    }
  }, []);

  useEffect(() => {
    void iniciar();
  }, [iniciar]);

  const sessao = useMemo<Sessao | null>(
    () =>
      estado.fase === "dentro"
        ? {
            eu: estado.eu,
            config: estado.config,
            sair: () => {
              encerrarSessao();
              cliente.clear();
              setEstado({ fase: "fora", config: estado.config });
            },
          }
        : null,
    [estado],
  );

  if (estado.fase === "carregando") return <Abrindo texto="Abrindo o escritório…" />;
  if (estado.fase === "fora" || !sessao)
    return <Entrar config={estado.fase === "fora" ? estado.config : null} erro={estado.fase === "fora" ? estado.erro : undefined} aoEntrar={() => void iniciar()} />;
  return (
    <ContextoSessao.Provider value={sessao}>
      <QueryClientProvider client={cliente}>
        <RouterProvider router={roteador} />
      </QueryClientProvider>
    </ContextoSessao.Provider>
  );
}
