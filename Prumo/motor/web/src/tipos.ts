export type Escopo = "ler" | "operar" | "auditar" | "administrar";

export interface Eu {
  id: string;
  nome: string;
  tipo: "pessoa" | "servico";
  origem: "entra" | "token";
  escopos: Escopo[];
}

/** Um token da API, sem o segredo. `voce`: é o da sessão atual. */
export interface Acesso {
  prefixo: string;
  nome: string;
  tipo: "pessoa" | "servico";
  escopos: Escopo[];
  criado_por: string;
  criado_em: string;
  revogado_em: string | null;
  ativo: boolean;
  voce: boolean;
}

export interface Acessos {
  acessos: Acesso[];
  escopos: Record<Escopo, string>;
}

/** Só a resposta da criação traz o token — a única vez em que ele aparece. */
export interface AcessoCriado extends Acesso {
  token: string;
}

export interface ConfigWeb {
  entra: { tenant: string; cliente: string; escopo: string } | null;
  precedencias: string[];
  classificacoes: string[];
}

export interface ProjetoResumo {
  slug: string;
  nome: string;
  curador: string;
  criado_em: string;
}

export interface Artefato {
  id: string;
  documento: string;
  tipo: string;
  tema: string;
  estado: string;
  versao: number;
  ref: string;
  autor: string;
  data_inclusao: string;
  aprovador: string | null;
}

export interface ArtefatoCompleto extends Artefato {
  bases: string[];
  conteudo: string;
}

export interface Pendencia {
  numero: number;
  tipo: string;
  descricao: string;
  dono: string;
  prazo: string;
  estado: string;
  gate: string | null;
  referencia: string | null;
  caminho_esperado: string | null;
}

export interface Verificacao {
  ordem: number;
  texto: string;
  ok: boolean;
  itens: string[];
}

export interface Projeto extends ProjetoResumo {
  artefatos: Artefato[];
  pendencias: Pendencia[];
  ultima_varredura: {
    data: string;
    gate: string;
    conclusao: string;
    verificacoes: Verificacao[];
  } | null;
}

export type TipoRito = "entrada" | "pedido" | "controle" | "encerramento";

export interface RitoResumo {
  id: string;
  tipo: TipoRito;
  projeto: string;
  criado_por: string;
  criado_em: string;
}

export type EstadoRito =
  | "executando"
  | "aguardando"
  | "parado_por_falha"
  | "concluido"
  | "encerrado";

export interface Evento {
  em: string;
  no: string;
  tentativa: number;
  fase: "inicio" | "aceita" | "recusada" | "erro";
  segundos: number;
  problemas: string[];
}

export type TipoCampo = "texto" | "texto_longo" | "numero" | "data" | "escolha" | "fontes";

export interface Campo {
  nome: string;
  rotulo: string;
  tipo: TipoCampo;
  obrigatorio: boolean;
  ajuda: string | null;
  opcoes: { valor: string; rotulo: string }[] | null;
}

export interface ItemLinha {
  autor: "pessoa" | "escritorio";
  nome: string;
  tipo: string;
  texto: string;
}

export interface Pergunta {
  tipo: string;
  pergunta?: string;
  problemas?: string[];
  recomendada?: string;
  recomendacao?: string;
  checklist?: string;
  analise?: string;
  hipotese?: string | null;
  [chave: string]: unknown;
}

export interface Situacao extends RitoResumo {
  estado: EstadoRito;
  aguardando: string | null;
  pergunta: Pergunta | null;
  resposta: string | null;
  pendente_em: string[];
  publicados: Record<string, string>;
  ata: string | null;
  eventos: Evento[];
  erro: string | null;
  formulario: Campo[];
  linha_do_tempo: ItemLinha[];
  /** Na decisão: quem tem a alçada pelos papéis registrados (vazio se não há papéis). */
  quem_decide?: { pessoa: string; papel: NomePapel; nome_do_papel: string; fonte: string }[];
  quorum_ccb?: QuorumCcb | null;
  /** Na mudança (pedido, G3): quem pediu — não aprova sozinho. */
  quem_pediu?: string | null;
}

export interface ArquivoEnviado {
  id: string;
  nome_arquivo: string;
  tipo: string;
  sha256: string;
  tamanho: number;
  paginas: number | null;
  legivel: boolean;
  motivo: string | null;
  avisos: string[];
}

export interface Candidato {
  ref: string;
  documento: string;
  estado: string;
}

export interface Proposta {
  gatilho: string | null;
  trecho_gatilho?: string | null;
  agente?: { nome: string; motivo: string };
  chamada?: { modelo?: string; tentativas?: number };
  rito: TipoRito | null;
  motivo: string;
  entrada: Record<string, unknown> | null;
  faltando: string[];
  sugeridos?: string[];
  candidatos?: Record<string, Candidato[]>;
}

export interface ItemAuditoria {
  seq: number;
  em: string;
  principal: string | null;
  nome: string | null;
  origem: string | null;
  metodo: string;
  caminho: string;
  status: number;
  corpo_sha256: string | null;
  rito_id: string | null;
  detalhe: Record<string, unknown> | null;
}

// --- admin do método -------------------------------------------------------------------------

export type TipoPasso = "ia" | "pausa" | "codigo" | "inicio" | "fim";

export interface Passo {
  id: string;
  tipo: TipoPasso;
  agentes?: string[];
  autores?: string[];
  resumo?: string;
}

export interface Ligacao {
  origem: string;
  destino: string;
  condicional: boolean;
}

export interface GrafoDoRito {
  tipo: TipoRito;
  nome: string;
  nos: Passo[];
  arestas: Ligacao[];
}

export interface Visita {
  no: string;
  inicio: string | null;
  fim: string | null;
  segundos: number | null;
}

export interface CaminhoDoRito {
  rito: string;
  tipo: TipoRito;
  projeto: string;
  estado: EstadoRito;
  visitas: Visita[];
  atual: string[];
  chamadas: Record<string, { agente: string; modelo: string; tentativas: number; recusas: number }>;
}

export interface ArquivoDoMetodo {
  arquivo: string;
  grupo: "constituicao" | "agente" | "comum";
  agente: string;
  sha256: string;
}

export interface Metodo {
  arquivos: ArquivoDoMetodo[];
  limiares: { nome: string; valor: number; origem: string }[];
  fonte_dos_limiares: string;
  publicacao: "git" | "patch";
}

export interface TextoDoMetodo {
  arquivo: string;
  sha256: string;
  conteudo: string;
}

export type EstadoProposta = "aberta" | "aprovada" | "recusada" | "publicada";

export interface PropostaMetodo {
  id: number;
  arquivo: string;
  base_sha256: string;
  motivo: string;
  autor: string;
  autor_id: string;
  criado_em: string;
  estado: EstadoProposta;
  decidido_por: string | null;
  decidido_em: string | null;
  motivo_decisao: string | null;
  publicado_em: string | null;
  ramo: string | null;
  commit: string | null;
  desatualizada: boolean;
  diff?: string;
}

// --- painel de indicadores ------------------------------------------------------------------

export type Farol = "verde" | "amarelo" | "vermelho" | "indicativo" | "sem_dado";

export interface Indicadores {
  vc: number;
  vpr: number;
  idc: number | null;
  idp: number | null;
  pct_va: number;
  pct_vp: number;
  maturidade: string;
  ent: number | null;
  ent_formula: string;
  ept: number | null;
  vnt: number | null;
  idpt: number | null;
  /** Earned Schedule (só com linha de base: o início dela é o t0). */
  idp_t?: number | null;
  es_dias?: number | null;
  at_dias?: number | null;
  vpr_t_dias?: number | null;
  es_limitado?: boolean;
}

export interface MedicaoPainel {
  id: number;
  data_corte: string;
  vp: number;
  va: number;
  cr: number;
  ont: number;
  fonte: string;
  formula_ent: string;
  justificativa_ent: string;
  ept_bottom_up: number | null;
  observacao: string | null;
  registrado_por: string;
  registrado_em: string;
  retifica: number;
  /** Como o ONT da medição fica diante da linha de base vigente na data de corte; null sem base. */
  base: { versao: number; ont: number; confere: boolean } | null;
  /** Com entregas cobrindo o ONT: o VA que a regra de medição reconhece na data de corte. */
  va_entregas: { va: number; confere: boolean } | null;
  indicadores: Indicadores;
}

/** Um risco lido do documento, para revisar antes de importar. Nota vazia: o documento não deu. */
export interface RiscoLido {
  codigo: string;
  descricao: string | null;
  nota_p: number | null;
  nota_i: number | null;
  impacto: number | null;
  dono: string | null;
  estrategia: string | null;
  resposta: string | null;
  situacao: "aberto" | "materializado" | "encerrado";
  trecho: string;
  conversoes: string[];
  problemas: string[];
  /** false: ID provisório (R-novo-1) — quem incorpora dá o código definitivo antes de importar. */
  codigo_definitivo: boolean;
  ja_registrado: boolean;
  igual_ao_registrado: boolean;
}

export interface RascunhoRiscos {
  fonte: string;
  documento: string;
  metodo: "tabela" | "ia";
  data_sugerida: string;
  tolerancia: { valor: number; origem: string } | null;
  itens: RiscoLido[];
}

export interface RiscoItem {
  codigo: string;
  descricao: string;
  nota_p: number;
  nota_i: number;
  score: number;
  alto: boolean;
  impacto: number | null;
  dono: string | null;
  estrategia: string | null;
  resposta: string | null;
  com_resposta: boolean;
  decisao_ccb: string | null;
  situacao: "aberto" | "materializado" | "encerrado";
  data: string;
  fonte: string;
}

export interface ResumoRiscos {
  itens: RiscoItem[];
  matriz: number[][];
  altos_sem_resposta: string[];
  sem_dono: string[];
  materializados: string[];
  reserva: {
    contingencia: number | null;
    consumida: number;
    gerenciamento_usada: number;
    saldo: number | null;
    consumo: number | null;
    avanco: number | null;
    folga_pp: number | null;
    esgotada: boolean;
    limite_pp: number;
  };
  movimentos: { data: string; valor: number; tipo: string; risco: string | null; justificativa: string; fonte: string; decisao: string | null }[];
}

export type RegraMedicao = "0/100" | "50/50" | "percentual";

export interface EntregaItem {
  codigo: string;
  nome: string;
  valor: number;
  regra: RegraMedicao;
  situacao: "planejada" | "em_andamento" | "verificada" | "aceita";
  fracao: number;
  va: number;
  iniciada_em: string | null;
  percentual: number | null;
  verificada_em: string | null;
  aceita_em: string | null;
  aceita_por: string | null;
  termo: string | null;
}

export interface ResumoEntregas {
  itens: EntregaItem[];
  valor_total: number;
  va_reconhecido: number;
  cobertura: number | null;
  estrita: boolean;
  aceitas: number;
  verificadas_sem_aceite: number;
}

/** A posição que vale de um marco do cronograma. */
export interface Marco {
  codigo: string;
  nome: string;
  contratual: boolean;
  data_base: string;
  previsto: string | null;
  concluido_em: string | null;
  data_corte: string;
  fonte: string;
  decisao: string | null;
  situacao: "concluido" | "previsto" | "sem_posicao";
  deslize_dias: number;
  vencido: boolean;
  farol: Farol;
  bases_anteriores: string[];
  registrado_por: string;
}

/** Uma versão da linha de base de custo: a 1 sai do CUS aprovado; as seguintes, também da ata. */
export interface LinhaDeBase {
  versao: number;
  ont: number;
  contingencia: number | null;
  vigente_desde: string;
  fonte: string;
  decisao: string | null;
  motivo: string;
  registrado_por: string;
  registrado_em: string;
}

export interface ProjetoPainel {
  slug: string;
  nome: string;
  gerente: string;
  solicitantes: string[];
  portao: { gate: string; escolha: string | null; data: string | null } | null;
  decisao_pendente: boolean;
  ritos: number;
  pedidos_fora_da_base: number;
  pendencias: { abertas: number; vencidas: number };
  farol: { custo: Farol; prazo: Farol; governanca: Farol; geral: Farol };
  idc_abaixo_do_bloqueio: number;
  /** Os limiares do projeto: os calibrados no G1 (ou na GA) e os defaults no resto. */
  limiares: LimiaresPainel;
  calibracao: Calibracao | null;
  declaracao_limiares: string;
  cadencia_dias: number;
  /** Quem tem cada papel agora (patrocinador, CCB, GP…), com a fonte que o atribuiu. */
  papeis: PapelProjeto[];
  quorum_ccb: QuorumCcb | null;
  linha_de_base: LinhaDeBase | null;
  linhas_de_base: LinhaDeBase[];
  marcos: Marco[];
  entregas: ResumoEntregas;
  riscos: ResumoRiscos;
  reserva_serie: { data_corte: string; consumo: number | null; avanco: number }[];
  medicoes: MedicaoPainel[];
}

export type NomePapel = "patrocinador" | "ccb" | "gp" | "pmo" | "aceitante" | "parte_interessada";

export interface PapelProjeto {
  papel: NomePapel;
  nome_do_papel: string;
  pessoa: string;
  ativo: boolean;
  desde: string;
  fonte: string;
  motivo: string | null;
  registrado_por: string;
}

/** Quantos membros do CCB a ata da reunião precisa nomear. Sem registro, vale 1 (não formalizado). */
export interface QuorumCcb {
  versao: number;
  quorum: number;
  vigente_desde: string;
  fonte: string;
  motivo: string;
  registrado_por: string;
}

export interface PapeisDoProjeto {
  atuais: PapelProjeto[];
  historico: PapelProjeto[];
  papeis: Record<NomePapel, string>;
  alcada: Record<string, string[]>;
  quorum_ccb: QuorumCcb | null;
  quoruns: QuorumCcb[];
}

export interface Calibracao {
  versao: number;
  valores: Record<string, number>;
  cadencia_dias: number | null;
  vigente_desde: string;
  fonte: string;
  motivo: string;
  registrado_por: string;
}

export interface LimiaresPainel {
  idc_atencao: number;
  idc_bloqueio: number;
  idp_atencao: number;
  idp_bloqueio: number;
  va_minimo_idc: number;
  periodos_sustentado: number;
}

export interface Painel {
  limiares: LimiaresPainel;
  origem_dos_limiares: string;
  formulas_ent: Record<string, string>;
  hoje: string;
  projetos: ProjetoPainel[];
}

// --- busca de projetos ---------------------------------------------------------------------

export type FaseProjeto = "pendente" | "G0" | "GA" | "G4" | "sem";
export type OrdemBusca = "relevancia" | "atividade" | "nome" | "farol" | "ont";
export type OndeAchou = "nome" | "artefato" | "conteudo" | "motivador" | "pendencia" | "pedido" | "pessoa";

export interface TrechoAchado {
  onde: OndeAchou;
  rotulo: string;
  ref: string | null;
  partes: { t: string; m: boolean }[];
}

export interface ProjetoAchado {
  slug: string;
  nome: string;
  gerente: string;
  solicitantes: string[];
  curador: string;
  criado_em: string;
  ultima_atividade: string;
  fases: FaseProjeto[];
  decisao_pendente: boolean;
  farol: { custo: Farol; prazo: Farol; governanca: Farol; geral: Farol };
  pendencias: { abertas: number; vencidas: number };
  artefatos: number;
  ont: number | null;
  idc: number | null;
  idp: number | null;
  vnt: number | null;
  data_corte: string | null;
  relevancia: number;
  trechos: TrechoAchado[];
  outros_lugares: number;
  pessoas: { nome: string; papel: string; onde: string }[];
}

export interface ResultadoBusca {
  total: number;
  termos: string[];
  ordem: OrdemBusca;
  achados: ProjetoAchado[];
}

export interface OpcoesBusca {
  pessoas: string[];
  papeis: { valor: string; rotulo: string }[];
  temas: { valor: string; rotulo: string }[];
  motivadores: string[];
}

// --- avisos e conformidade ------------------------------------------------------------------

export interface Aviso {
  gravidade: "vermelho" | "amarelo";
  tipo: string;
  projeto: string;
  projeto_nome: string;
  titulo: string;
  detalhe: string;
  link: string;
}

export interface Avisos {
  hoje: string;
  criterios: Record<string, string>;
  avisos: Aviso[];
  conformidade: { slug: string; nome: string; criterios: Record<string, { ok: boolean; nota: string }> }[];
  resumo: Record<string, number | null>;
  cadencia_dias: number;
}

// --- assistente ------------------------------------------------------------------------------

/** Um gráfico da resposta: montado no servidor com os dados registrados (o modelo só escolhe qual). */
interface GraficoBase {
  id: string;
  titulo: string;
  subtitulo?: string;
  projeto: string | null;
  /** [rótulo, link] de onde vieram os dados. */
  fontes: [string, string][];
}
export type GraficoAssistente = GraficoBase &
  (
    | { tipo: "curva_s"; dados: { pontos: { data: string; vp: number; va: number; cr: number }[]; ont: number } }
    | { tipo: "indices"; dados: { pontos: { data: string; idc: number | null; idp: number | null }[]; limiares: LimiaresPainel } }
    | { tipo: "vnt_portfolio"; dados: { itens: { projeto: string; nome: string; vnt: number | null }[] } }
    | { tipo: "quadrante_portfolio"; dados: { pontos: { projeto: string; nome: string; idc: number; idp: number; farol: Farol }[] } }
    | { tipo: "marcos"; dados: { marcos: Omit<Marco, "data_corte" | "fonte" | "decisao" | "situacao" | "bases_anteriores" | "registrado_por">[]; hoje: string } }
    | { tipo: "riscos"; dados: { matriz: number[][]; itens: { codigo: string; p: number; i: number; alto: boolean }[] } }
    | { tipo: "reserva"; dados: { pontos: { data: string; consumo: number; avanco: number }[] } }
  );

export type EventoAssistente =
  | { tipo: "inicio"; modelo: string }
  | { tipo: "texto"; texto: string }
  | { tipo: "consulta"; ferramenta: string; rotulo: string }
  | { tipo: "grafico"; grafico: GraficoAssistente }
  | { tipo: "fim"; fontes: { rotulo: string; link: string }[]; sem_fonte: string[] }
  | { tipo: "erro"; mensagem: string };

export interface PerguntaAssistente {
  mensagens: { papel: "usuario" | "assistente"; texto: string }[];
  projeto?: string | null;
}
