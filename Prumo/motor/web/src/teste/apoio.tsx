import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render } from "@testing-library/react";
import type { ReactNode } from "react";
import { createMemoryRouter, RouterProvider } from "react-router";
import { ContextoSessao, type Sessao } from "../contexto";
import type { Campo, Escopo, Situacao } from "../tipos";

export const CONFIG = {
  entra: null,
  precedencias: ["Contrato", "Ata assinada", "Plano", "E-mail", "Dado de sistema", "Verbal"],
  classificacoes: ["Confidencial — cliente", "Interna"],
};

export function sessao(escopos: Escopo[] = ["ler", "operar"]): Sessao {
  return {
    eu: { id: "u1", nome: "Mariana Costa", tipo: "pessoa", origem: "token", escopos },
    config: CONFIG,
    sair: () => {},
  };
}

export function montar(no: ReactNode, s: Sessao = sessao()) {
  const cliente = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  const roteador = createMemoryRouter([{ path: "*", element: no }]);
  return render(
    <ContextoSessao.Provider value={s}>
      <QueryClientProvider client={cliente}>
        <RouterProvider router={roteador} />
      </QueryClientProvider>
    </ContextoSessao.Provider>,
  );
}

export const campo = (c: Partial<Campo> & Pick<Campo, "nome" | "tipo">): Campo => ({
  rotulo: c.nome,
  obrigatorio: false,
  ajuda: null,
  opcoes: null,
  ...c,
});

export function situacao(s: Partial<Situacao>): Situacao {
  return {
    id: "r1",
    tipo: "entrada",
    projeto: "portal-de-fornecedores",
    criado_por: "Mariana Costa",
    criado_em: "2026-12-11T10:00:00+00:00",
    estado: "executando",
    aguardando: null,
    pergunta: null,
    resposta: null,
    pendente_em: [],
    publicados: {},
    ata: null,
    eventos: [],
    erro: null,
    formulario: [],
    linha_do_tempo: [],
    ...s,
  };
}
