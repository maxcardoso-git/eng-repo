import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { api, ErroApi } from "../api";
import { CartaoPergunta } from "../componentes/CartaoPergunta";
import { Mensagem } from "../componentes/Mensagem";
import { RitoFio } from "../componentes/RitoFio";
import { avisoDoToken, Entrar } from "../telas/Entrar";
import { campo, montar, sessao, situacao } from "./apoio";

afterEach(() => vi.restoreAllMocks());

const DECISAO = situacao({
  estado: "aguardando",
  aguardando: "decisao",
  pergunta: {
    tipo: "decisao",
    pergunta: "Decisão do patrocinador no GA",
    recomendada: "segurar",
    checklist: "GOV-001 v1",
    problemas: [],
  },
  formulario: [
    campo({
      nome: "escolha",
      rotulo: "Decisão",
      tipo: "escolha",
      obrigatorio: true,
      opcoes: [
        { valor: "prosseguir", rotulo: "Assumir" },
        { valor: "segurar", rotulo: "Não assumir — recomendada" },
      ],
    }),
    campo({ nome: "quem", rotulo: "Quem decide", tipo: "texto", obrigatorio: true }),
    campo({ nome: "papel", rotulo: "Papel", tipo: "texto", obrigatorio: true }),
    campo({ nome: "risco_aceito", rotulo: "Risco aceito", tipo: "texto_longo" }),
  ],
});

describe("Mensagem", () => {
  it("não renderiza HTML cru vindo do texto", () => {
    const { container } = montar(
      <Mensagem
        item={{ autor: "pessoa", nome: "Jorge", tipo: "pedido", texto: 'oi <img src=x onerror="alert(1)"> <script>alert(2)</script>' }}
        recolher={false}
      />,
    );
    expect(container.querySelector("img")).toBeNull();
    expect(container.querySelector("script")).toBeNull();
  });

  it("põe a tabela num contêiner com rolagem própria", () => {
    const { container } = montar(
      <Mensagem
        item={{ autor: "escritorio", nome: "", tipo: "resposta", texto: "| Passo | Fonte |\n|---|---|\n| Está na EAP? | PLA-001 v1 |" }}
        recolher={false}
      />,
    );
    const tabela = container.querySelector(".tabela-documento > table");
    expect(tabela).not.toBeNull();
    expect(tabela?.getAttribute("node")).toBeNull();
    expect(tabela).toHaveTextContent("PLA-001 v1");
  });

  it("não mostra as marcas internas do motor (comentário HTML)", () => {
    const { container } = montar(
      <Mensagem
        item={{ autor: "escritorio", nome: "", tipo: "resposta", texto: "# Ata\n\nDecidido.\n\n<!-- prumo:rito abc analise -->" }}
        recolher={false}
      />,
    );
    expect(container.textContent).toContain("Decidido.");
    expect(container.textContent).not.toContain("prumo:rito");
  });

  it("resposta longa do escritório recolhe e abre", async () => {
    montar(<Mensagem item={{ autor: "escritorio", nome: "", tipo: "resposta", texto: "x ".repeat(2000) }} recolher />);
    await userEvent.click(await screen.findByRole("button", { name: "Mostrar a resposta inteira" }));
    expect(screen.getByRole("button", { name: "Recolher a resposta" })).toBeInTheDocument();
  });
});

describe("CartaoPergunta", () => {
  it("a decisão sai como carimbo e o corpo vai com o que a pessoa marcou", async () => {
    const responder = vi.spyOn(api, "responder").mockResolvedValue(situacao({ estado: "concluido" }));
    const aoResponder = vi.fn();
    montar(<CartaoPergunta rito={DECISAO} aoResponder={aoResponder} />);
    expect(await screen.findByText("Recomendação do escritório")).toBeInTheDocument();
    expect(screen.getByText("Não assumir")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "GOV-001 v1" })).toHaveAttribute(
      "href",
      "/projetos/portal-de-fornecedores/artefatos/GOV-001",
    );
    await userEvent.click(screen.getByLabelText("Assumir"));
    await userEvent.type(screen.getByLabelText(/Quem decide/), "Jorge Prado");
    await userEvent.type(screen.getByLabelText(/Papel/), "patrocinador");
    await userEvent.type(screen.getByLabelText(/Risco aceito/), "assumir sem a ata");
    await userEvent.click(screen.getByRole("button", { name: "Registrar a decisão" }));
    await waitFor(() => expect(aoResponder).toHaveBeenCalled());
    expect(responder).toHaveBeenCalledWith("r1", {
      escolha: "prosseguir",
      quem: "Jorge Prado",
      papel: "patrocinador",
      risco_aceito: "assumir sem a ata",
    });
  });

  it("mostra o que o rito recusou e não deixa quem só lê responder", async () => {
    const recusada = situacao({ ...DECISAO, pergunta: { ...DECISAO.pergunta!, problemas: ["risco_aceito: obrigatório"] } });
    montar(<CartaoPergunta rito={recusada} aoResponder={() => {}} />, sessao(["ler"]));
    expect(await screen.findByText("risco_aceito: obrigatório")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Registrar a decisão" })).toBeNull();
  });

  it("erro da API aparece com os problemas", async () => {
    vi.spyOn(api, "responder").mockRejectedValue(new ErroApi(409, "o rito está executando um passo"));
    montar(<CartaoPergunta rito={DECISAO} aoResponder={() => {}} />);
    await userEvent.click(await screen.findByLabelText("Assumir"));
    await userEvent.type(screen.getByLabelText(/Quem decide/), "Jorge Prado");
    await userEvent.type(screen.getByLabelText(/Papel/), "patrocinador");
    await userEvent.click(screen.getByRole("button", { name: "Registrar a decisão" }));
    expect(await screen.findByText("o rito está executando um passo")).toBeInTheDocument();
  });
});

describe("RitoFio", () => {
  it("executando: mostra o andamento", async () => {
    vi.spyOn(api, "rito").mockResolvedValue(
      situacao({
        eventos: [{ em: "", no: "levantar_mandato", tentativa: 2, fase: "recusada", segundos: 3.2, problemas: ["trecho não confere"] }],
      }),
    );
    montar(<RitoFio id="r1" />);
    expect(await screen.findByRole("status")).toHaveTextContent("levantar mandato");
    expect(screen.getByText("trecho não confere")).toBeInTheDocument();
  });

  it("parado por falha: diz onde parou e oferece repetir o passo", async () => {
    vi.spyOn(api, "rito").mockResolvedValue(situacao({ estado: "parado_por_falha", pendente_em: ["levantar_mandato"], erro: "FalhaIA" }));
    const repetir = vi.spyOn(api, "repetir").mockResolvedValue(situacao({}));
    montar(<RitoFio id="r1" />);
    await userEvent.click(await screen.findByRole("button", { name: "Repetir o passo que falhou" }));
    expect(repetir).toHaveBeenCalledWith("r1");
  });

  it("aguardando: a pergunta aberta vira o cartão no fim do fio", async () => {
    vi.spyOn(api, "rito").mockResolvedValue(DECISAO);
    montar(<RitoFio id="r1" />);
    expect(await screen.findByText("Decisão do patrocinador no GA")).toBeInTheDocument();
  });

  it("concluído: aponta a ata", async () => {
    vi.spyOn(api, "rito").mockResolvedValue(situacao({ estado: "concluido", ata: "GOV-002 v1" }));
    montar(<RitoFio id="r1" />);
    expect(await screen.findByRole("link", { name: "GOV-002 v1" })).toHaveAttribute(
      "href",
      "/projetos/portal-de-fornecedores/artefatos/GOV-002",
    );
  });
});

describe("Entrar com token", () => {
  const COMPLETO = "prumo_" + "a".repeat(43);

  it("reconhece a etiqueta e o token cortado antes de chamar a API", () => {
    expect(avisoDoToken("prumo_VtwDDowi")).toMatch(/só a etiqueta/);
    expect(avisoDoToken("prumo_VtwDDowi93n8")).toMatch(/18 de 49/);
    expect(avisoDoToken(COMPLETO)).toBeNull();
    expect(avisoDoToken(`  ${COMPLETO}\n`)).toBeNull();
  });

  it("não entra com a etiqueta e explica; com o token inteiro, entra", async () => {
    const aoEntrar = vi.fn();
    render(<Entrar config={null} aoEntrar={aoEntrar} />);
    const campo = screen.getByLabelText(/Token de acesso/);
    await userEvent.type(campo, "prumo_VtwDDowi");
    expect(screen.getByText(/14 de 49 caracteres/)).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: /Entrar com token/ }));
    expect(screen.getByRole("alert")).toHaveTextContent("só a etiqueta");
    expect(aoEntrar).not.toHaveBeenCalled();

    await userEvent.click(screen.getByRole("button", { name: "Mostrar o token" }));
    expect(campo).toHaveAttribute("type", "text");

    await userEvent.clear(campo);
    await userEvent.type(campo, COMPLETO);
    await userEvent.click(screen.getByRole("button", { name: /Entrar com token/ }));
    expect(aoEntrar).toHaveBeenCalledOnce();
    expect(sessionStorage.getItem("prumo.token")).toBe(COMPLETO);
  });
});
