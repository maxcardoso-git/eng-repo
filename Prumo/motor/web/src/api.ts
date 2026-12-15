import type {
  EventoAssistente,
  PerguntaAssistente,
  Acesso,
  AcessoCriado,
  Acessos,
  Escopo,
  ArquivoEnviado,
  Calibracao,
  PapeisDoProjeto,
  PapelProjeto,
  QuorumCcb,
  RascunhoRiscos,
  Avisos,
  ArtefatoCompleto,
  CaminhoDoRito,
  ConfigWeb,
  GrafoDoRito,
  MedicaoPainel,
  Metodo,
  Painel,
  PropostaMetodo,
  TextoDoMetodo,
  Eu,
  ItemAuditoria,
  Projeto,
  ProjetoResumo,
  Proposta,
  RitoResumo,
  Situacao,
  LinhaDeBase,
  Marco,
  OpcoesBusca,
  ResultadoBusca,
  ResumoEntregas,
} from "./tipos";

/** Prefixo do subdiretório em que o web app é servido (ex.: "/Prumo"), vindo do `--base` do build do
 * Vite. Na raiz (desenvolvimento), fica vazio e as chamadas continuam em "/api/...". */
const BASE = import.meta.env.BASE_URL.replace(/\/$/, "");

/** Erro da API com o que ela disse: o detalhe e, quando houver, a lista de problemas. */
export class ErroApi extends Error {
  constructor(
    readonly status: number,
    detalhe: string,
    readonly problemas: string[] = [],
  ) {
    super(detalhe);
  }
}

type FonteDeToken = () => Promise<string | null>;
let tokenAtual: FonteDeToken = async () => null;
let aoPerderSessao: () => void = () => {};

export function configurarSessao(token: FonteDeToken, perdeu: () => void): void {
  tokenAtual = token;
  aoPerderSessao = perdeu;
}

function lerErro(status: number, corpo: unknown): ErroApi {
  if (corpo && typeof corpo === "object" && "detail" in corpo) {
    const { detail, problemas } = corpo as { detail: unknown; problemas?: string[] };
    if (Array.isArray(detail)) {
      // validação do FastAPI: [{loc, msg}]
      const itens = detail.map((d: { loc?: unknown[]; msg?: string }) =>
        `${(d.loc ?? []).slice(1).join(".") || "corpo"}: ${d.msg ?? ""}`,
      );
      return new ErroApi(status, "pedido inválido", itens);
    }
    return new ErroApi(status, String(detail), problemas ?? []);
  }
  return new ErroApi(status, `a API respondeu ${status}`);
}

async function pedir<T>(caminho: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  const token = await tokenAtual();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (init.body && !(init.body instanceof FormData)) headers.set("content-type", "application/json");
  const resposta = await fetch(`${BASE}/api${caminho}`, { ...init, headers });
  const json = resposta.headers.get("content-type")?.includes("json");
  const corpo: unknown = json ? await resposta.json() : null;
  if (resposta.status === 401) aoPerderSessao();
  if (!resposta.ok) throw lerErro(resposta.status, corpo);
  return corpo as T;
}

/** Resposta em texto (o patch de uma proposta), com a mesma sessão e o mesmo mapa de erros. */
async function pedirTexto(caminho: string): Promise<string> {
  const headers = new Headers();
  const token = await tokenAtual();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const resposta = await fetch(`${BASE}/api${caminho}`, { headers });
  if (resposta.status === 401) aoPerderSessao();
  if (!resposta.ok) throw lerErro(resposta.status, await resposta.json().catch(() => null));
  return resposta.text();
}

const enviar = (corpo: unknown): RequestInit => ({ method: "POST", body: JSON.stringify(corpo) });

/** Separa os eventos SSE completos do que ainda não chegou inteiro. */
export function lerEventos(buffer: string): { eventos: EventoAssistente[]; resto: string } {
  const partes = buffer.split("\n\n");
  const resto = partes.pop() ?? "";
  const eventos = partes.filter((p) => p.startsWith("data: ")).map((p) => JSON.parse(p.slice(6)) as EventoAssistente);
  return { eventos, resto };
}

/** Pergunta ao assistente e entrega cada evento da resposta conforme chega (SSE sobre fetch: o
 * EventSource não manda o token). */
export async function perguntarAoAssistente(
  corpo: PerguntaAssistente,
  aoEvento: (e: EventoAssistente) => void,
  sinal?: AbortSignal,
): Promise<void> {
  const headers = new Headers({ "content-type": "application/json" });
  const token = await tokenAtual();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const resposta = await fetch(`${BASE}/api/assistente`, { method: "POST", headers, body: JSON.stringify(corpo), signal: sinal });
  if (resposta.status === 401) aoPerderSessao();
  if (!resposta.ok || !resposta.body) throw lerErro(resposta.status, await resposta.json().catch(() => null));
  const leitor = resposta.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  for (;;) {
    const { value, done } = await leitor.read();
    if (done) break;
    const lido = lerEventos(buffer + value);
    buffer = lido.resto;
    lido.eventos.forEach(aoEvento);
  }
}

function consulta(parametros: Record<string, string | number | undefined>): string {
  const p = new URLSearchParams();
  for (const [k, v] of Object.entries(parametros)) if (v !== undefined && v !== "") p.set(k, String(v));
  const s = p.toString();
  return s ? `?${s}` : "";
}

export const api = {
  config: () => pedir<ConfigWeb>("/config"),
  eu: () => pedir<Eu>("/eu"),
  projetos: () => pedir<ProjetoResumo[]>("/projetos"),
  projeto: (slug: string) => pedir<Projeto>(`/projetos/${encodeURIComponent(slug)}`),
  artefato: (slug: string, id: string, versao?: number) =>
    pedir<ArtefatoCompleto>(
      `/projetos/${encodeURIComponent(slug)}/artefatos/${encodeURIComponent(id)}${consulta({ versao })}`,
    ),
  ritos: (projeto?: string) => pedir<RitoResumo[]>(`/ritos${consulta({ projeto })}`),
  rito: (id: string) => pedir<Situacao>(`/ritos/${encodeURIComponent(id)}`),
  iniciarEntrada: (entrada: unknown) => pedir<Situacao>("/ritos/entrada", enviar(entrada)),
  iniciarPedido: (pedido: unknown) => pedir<Situacao>("/ritos/pedido", enviar(pedido)),
  iniciarControle: (ciclo: unknown) => pedir<Situacao>("/ritos/controle", enviar(ciclo)),
  iniciarEncerramento: (corpo: unknown) => pedir<Situacao>("/ritos/encerramento", enviar(corpo)),
  responder: (id: string, corpo: unknown) =>
    pedir<Situacao>(`/ritos/${encodeURIComponent(id)}/respostas`, enviar(corpo)),
  repetir: (id: string) =>
    pedir<Situacao>(`/ritos/${encodeURIComponent(id)}/repetir`, { method: "POST" }),
  triagem: (texto: string, arquivos: string[], projeto?: string) =>
    pedir<Proposta>("/triagem", enviar({ texto, arquivos, projeto: projeto ?? null })),
  rascunhoEntrada: () => pedir<Proposta>("/rascunhos/entrada"),
  rascunhoPedido: (slug: string) =>
    pedir<Proposta>(`/projetos/${encodeURIComponent(slug)}/rascunho-pedido`),
  enviarFonte: (arquivo: File) => {
    const corpo = new FormData();
    corpo.append("arquivo", arquivo);
    return pedir<ArquivoEnviado>("/fontes", { method: "POST", body: corpo });
  },
  auditoria: (parametros: { rito_id?: string; depois_de?: number; limite?: number }) =>
    pedir<ItemAuditoria[]>(`/auditoria${consulta(parametros)}`),
  painel: () => pedir<Painel>("/painel"),
  avisos: () => pedir<Avisos>("/avisos"),
  busca: (parametros: string) => pedir<ResultadoBusca>(`/busca${parametros ? `?${parametros}` : ""}`),
  opcoesBusca: () => pedir<OpcoesBusca>("/busca/opcoes"),
  registrarMedicao: (slug: string, corpo: Record<string, unknown>) =>
    pedir<MedicaoPainel>(`/projetos/${encodeURIComponent(slug)}/medicoes`, enviar(corpo)),
  reavaliarRisco: (slug: string, corpo: Record<string, unknown>) =>
    pedir<unknown>(`/projetos/${encodeURIComponent(slug)}/riscos`, enviar(corpo)),
  usarReserva: (slug: string, corpo: Record<string, unknown>) =>
    pedir<unknown>(`/projetos/${encodeURIComponent(slug)}/reserva`, enviar(corpo)),
  registrarEntrega: (slug: string, corpo: Record<string, unknown>) =>
    pedir<ResumoEntregas>(`/projetos/${encodeURIComponent(slug)}/entregas`, enviar(corpo)),
  registrarMarco: (slug: string, corpo: Record<string, unknown>) =>
    pedir<Marco>(`/projetos/${encodeURIComponent(slug)}/marcos`, enviar(corpo)),
  registrarCalibracao: (slug: string, corpo: Record<string, unknown>) =>
    pedir<Calibracao>(`/projetos/${encodeURIComponent(slug)}/calibracao`, enviar(corpo)),
  papeis: (slug: string) => pedir<PapeisDoProjeto>(`/projetos/${encodeURIComponent(slug)}/papeis`),
  registrarQuorumCcb: (slug: string, corpo: Record<string, unknown>) =>
    pedir<QuorumCcb>(`/projetos/${encodeURIComponent(slug)}/papeis/quorum-ccb`, enviar(corpo)),
  registrarPapel: (slug: string, corpo: Record<string, unknown>) =>
    pedir<PapelProjeto>(`/projetos/${encodeURIComponent(slug)}/papeis`, enviar(corpo)),
  calibracao: (slug: string) =>
    pedir<{ atual: Calibracao | null; parametros: Record<string, string>; defaults: Record<string, number>; declaracao: string }>(
      `/projetos/${encodeURIComponent(slug)}/calibracao`,
    ),
  registrarLinhaDeBase: (slug: string, corpo: Record<string, unknown>) =>
    pedir<LinhaDeBase>(`/projetos/${encodeURIComponent(slug)}/linha-de-base`, enviar(corpo)),
  lerRegistroDeRiscos: (slug: string, fonte: string) =>
    pedir<RascunhoRiscos>(`/projetos/${encodeURIComponent(slug)}/riscos/importacao`, enviar({ fonte })),
  importarRiscos: (slug: string, corpo: { fonte: string; data: string; itens: Record<string, unknown>[] }) =>
    pedir<{ registrados: string[] }>(`/projetos/${encodeURIComponent(slug)}/riscos/importacao/confirmar`, enviar(corpo)),
  admin: {
    grafo: (tipo: string) => pedir<GrafoDoRito>(`/admin/grafos/${encodeURIComponent(tipo)}`),
    caminho: (rito: string) => pedir<CaminhoDoRito>(`/admin/ritos/${encodeURIComponent(rito)}/caminho`),
    metodo: () => pedir<Metodo>("/admin/metodo"),
    texto: (arquivo: string) => pedir<TextoDoMetodo>(`/admin/metodo/${arquivo.split("/").map(encodeURIComponent).join("/")}`),
    propostas: () => pedir<PropostaMetodo[]>("/admin/propostas"),
    proposta: (id: number) => pedir<PropostaMetodo>(`/admin/propostas/${id}`),
    propor: (corpo: { arquivo: string; base_sha256: string; texto: string; motivo: string }) =>
      pedir<PropostaMetodo>("/admin/propostas", enviar(corpo)),
    aprovar: (id: number, motivo: string) => pedir<PropostaMetodo>(`/admin/propostas/${id}/aprovar`, enviar({ motivo })),
    recusar: (id: number, motivo: string) => pedir<PropostaMetodo>(`/admin/propostas/${id}/recusar`, enviar({ motivo })),
    publicar: (id: number) => pedir<PropostaMetodo>(`/admin/propostas/${id}/publicar`, { method: "POST" }),
    patch: (id: number) => pedirTexto(`/admin/propostas/${id}/patch`),
    acessos: () => pedir<Acessos>("/admin/acessos"),
    criarAcesso: (corpo: { nome: string; tipo: "pessoa" | "servico"; escopos: Escopo[] }) =>
      pedir<AcessoCriado>("/admin/acessos", enviar(corpo)),
    revogarAcesso: (prefixo: string) =>
      pedir<Acesso>(`/admin/acessos/${encodeURIComponent(prefixo)}/revogar`, { method: "POST" }),
  },
};
