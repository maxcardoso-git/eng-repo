/**
 * Cliente da API. Sessao por cookie (mesma origem: o Vite encaminha /api em desenvolvimento, o nginx em servidor).
 * Pedido que altera algo leva o token CSRF do cookie XSRF-TOKEN no cabecalho X-XSRF-TOKEN.
 * 401 fora de /api/sessao avisa a aplicacao (evento recupera:sessao-expirada) e a tela vai para /entrar.
 */
export type Serie = { chave: string; rotulo: string; ordens: number; valor: number; percentual: number }
export type IndicadorResposta<V = Record<string, number>, L = Record<string, unknown>> = {
  codigo: string
  nome: string
  estado: 'pronto' | 'preliminar' | 'a_confirmar' | 'aguardando'
  valor: V
  series: Record<string, Serie[]>
  linhas: L[]
  campos: string[]
  fonte: string
  regra?: string | null
  filtros: Record<string, string[]>
  cargaEm: string | null
}

export type Usuario = { login: string; nome: string }

export type Relatorio = {
  rejeitadasPorMotivo?: Record<string, number>
  foraDeCatalogo?: Record<string, Record<string, number>>
  colunasIgnoradas?: string[]
}
export type Carga = {
  id: number
  arquivo: string
  tipo: TipoArquivo
  rotulo: string
  linhasLidas: number
  linhasRejeitadas: number
  duplicados: number
  datasCorrigidas: number
  linhasSemOrdem: number
  foraCatalogo: number
  iniciadaEm: string
  concluidaEm: string
  dataCorte: string | null
  sintetica: boolean
  usuario: string | null
  relatorio: Relatorio
}
export type TipoArquivo = 'ordem' | 'eventos' | 'aura' | 'cerca'
export type Tarefa = {
  id: string
  descricao: string
  situacao: 'EM_ANDAMENTO' | 'CONCLUIDA' | 'FALHOU'
  fase: 'PREPARANDO' | 'LENDO' | 'GRAVANDO' | 'RECALCULANDO' | 'AGREGANDO' | 'FOTOGRAFANDO' | 'CONCLUIDA'
  arquivo: string | null
  rotulo: string | null
  linhas: number
  percentual: number | null
  erro: string | null
  cargas: number[]
  iniciadaEm: string
  concluidaEm: string | null
}
export type EstadoBase = {
  vazia: boolean
  tipo: 'FICTICIA' | 'REAL' | null
  dataCorte: string | null
  ultimaCargaEm: string | null
  ordens: number
  arquivos: { tipo: TipoArquivo; rotulo: string; habilitado: boolean; carga: Carga | null }[]
  tarefa: Tarefa | null
  ficticiaDisponivel: boolean
  /** Quantas cargas (conjuntos dos quatro arquivos) estao guardadas, e o historico delas, da mais recente para a mais antiga. */
  cargas: number
  historico: CargaBase[]
}

/** Uma carga da base (docs/15, secao 7): os quatro arquivos com a data de referencia "Dados ate". */
export type CargaBase = { id: number; dadosAte: string; tipo: 'FICTICIA' | 'REAL'; usuario: string | null; enviadaEm: string
  atualizadaEm: string | null; ordens: number | null; emAberto: number | null; coletadas: number | null; arquivos: string[]
  acoesMedidas: number }
export type PosicoesFicticia = { disponivel: boolean; posicoes: { data: string; carregada: boolean; pode: boolean }[]
  proxima: string | null; bloqueada: boolean }
export type OpcoesTopo = {
  regioes: { regional: string; clusters: { cluster: string; ordens: number }[] }[]
  parceiros: { nome: string; ordens: number }[]
  tipos: { valor: string; rotulo: string; ordens: number }[]
  meses: { de: string | null; ate: string | null }
  dadosAte: string | null
}
export type Administracao = {
  tipo: 'FICTICIA' | 'REAL' | null
  ultimaCarga: CargaBase | null
  cargas: { quantas: number; de: string | null; ate: string | null }
  regras: { regras: number; preliminares: number; aguardam: number }
  destinos: { tarefas: number; aguardando: number }
  cobertura: { situacoes: number; aguardando: number }
  apagar: Record<string, number>
}
export type SituacaoRegra = 'PRELIMINAR' | 'INFORMADO_VIVO' | 'AGUARDA_VIVO'
export type Regra = { chave: string; frase: string; valor: string | null; valorTexto: string | null; valorTela: string; unidade: string | null
  usadoEm: string | null; situacao: SituacaoRegra; nota: string | null; editavel: boolean; alteradoPor: string | null; alteradoEm: string | null }
export type Comportamento = { codigo: string; posicao: number; nome: string; vis1: string | null; aura1: string | null; canais: string | null
  com_insucesso: boolean; regra: string | null; alterado_por: string | null; alterado_em: string | null; ordens: number }
export type HistoricoRegra = { id: number; tipo: string; chave: string; regra: string | null; valor_antes: string | null
  valor_depois: string | null; motivo: string | null; alterado_por: string; alterado_em: string }
export type Regras = {
  temas: { tema: string; nome: string; regras: Regra[] }[]
  contagens: { regras: number; preliminares: number; aguardam: number }
  comportamentos: Comportamento[]
  parceiros: { nome: string; tipo: string; origem: string; transportadora: string | null; alterado_por: string | null; alterado_em: string | null
    ordens: number }[]
  historico: HistoricoRegra[]
  dadosAte: string | null
}
export type MudancaRegra = { tipo: 'PARAMETRO' | 'COMPORTAMENTO'; chave: string; valor?: number | null; valorTexto?: string | null
  situacao?: SituacaoRegra | null; nome?: string | null; vis1?: string | null; aura1?: string | null; canais?: string[] | null; motivo?: string }
export type EfeitoRegra = { regra: string; antes: string; depois: string; semBase: boolean; semEfeito: boolean; dadosAte?: string
  medidas: { grupo: string; nome: string; antes: number; depois: number; entram: number; saem: number }[] }

export type NumeroFrente = { rotulo: string; valor: number; total: number; percentual: number; campos: string[]; regra: string }
export type Inicio = {
  vazia: boolean
  dataCorte: string | null
  tipo: 'FICTICIA' | 'REAL' | null
  ordens: number
  coletadas: number
  abertas: number
  taxaColeta: number
  campos: string[]
  idade: { meses: number; ordens: number; coletadas: number; abertas: number }[]
  idadeRegra: string
  frente1: NumeroFrente[]
  frente2: NumeroFrente[]
  frente3: NumeroFrente[]
  fonte: string
}

export type CampoCobertura = {
  arquivo: 'ORDEM' | 'EVENTOS' | 'AURA' | 'CERCA'
  rotuloArquivo: string
  campo: string
  situacao: 'PREENCHIDO' | 'VAZIO' | 'AUSENTE' | 'NAO_CARREGADO'
  total?: number
  preenchidos?: number
  percentual?: number
}
export type PontoCobertura = {
  numero: number
  frente: 1 | 2 | 3
  nome: string
  situacao: 'COMPLETO' | 'PARCIAL' | 'NAO_ESTA_NA_BASE' | 'AGUARDA_VIVO'
  campos: CampoCobertura[]
  faltas: string[]
  slug?: string
  aguarda?: string | null
}
export type DetalheCampo = {
  arquivo: string
  rotuloArquivo: string
  campo: string
  situacao?: string
  total?: number
  preenchidos?: number
  distintos?: number
  nota?: string
  dePara?: string
  valores?: { valor: string | null; linhas: number; noDePara?: boolean }[]
}

// ------------------------------------------------------------------ pontos (T5, T13) e telas da onda 2
export type Rodape = { filtros: Record<string, string[]>; dataCorte: string | null; cargaEm: string | null }
export type CartaoPonto = { valor: number; unidade: string; rotulo: string; nota: string }
export type ResumoPonto = { numero: number; nome: string; pronto: boolean; cartao?: CartaoPonto; lista?: number }
export type MetaPonto = {
  numero: number; frente: 1 | 2 | 3; nome: string; pergunta: string; recomendacao: string; medida: string
  destino: string | null; destinoRotulo: string | null; dependeDe: string[]; atencao: string | null; faltas: string[]; piloto: boolean
}
export type Parametro = { chave: string; valor: number | null; valorTexto: string | null; descricao: string; unidade: string | null
  origem: 'PRELIMINAR' | 'INFORMADO_VIVO' | string; origemNota: string | null }
export type TipoColuna = 'int' | 'pct' | 'dec' | 'pp' | 'texto'
export type QuadroLinha = { chave: string; rotulo: string; filtroChave: string | null; filtroValor: string | null
  valores: Record<string, number | string | null>; destaque: boolean; amostraPequena: boolean }
export type Quadro = { id: string; titulo: string; nota: string | null; colunas: { chave: string; rotulo: string; tipo: TipoColuna }[]
  linhas: QuadroLinha[]; barra: string | null; barraRotulo: string | null }
export type Lote = { id: number; criada_em: string; usuario: string; qtd_ordens: number; piloto: boolean; acao: string
  integracao: number | null; sistema: string | null; situacao: string | null; protocolo: string | null }
export type SituacaoLote = 'ACEITO' | 'ACEITO_PARCIAL' | 'RECUSADO'
/** Agente (T7): a resposta cita campos e fonte, diz como foi montada e leva links com os filtros da pergunta. */
export type AguardandoAgente = { perguntas: number[]; titulo: string; texto: string }
export type RespostaAgente = {
  pergunta: string; resposta: string; modo: 'REGRA' | 'MODELO'; rotuloModo: string; intencao: string
  campos: string[]; fontes: string[]; links: { rotulo: string; para: string }[]; ordens: string[]
  aguardando: AguardandoAgente | null; aviso: string | null; todaBase: boolean
  filtros: Record<string, string[]>; dataCorte: string | null; cargaEm: string | null
}
export type AtalhosAgente = {
  frente: number; atalhos: { pergunta: string; sobre: string }[]; aguardando: AguardandoAgente | null
  modo: 'REGRA' | 'MODELO'; rotuloModo: string; ordens?: number; filtros: Record<string, string[]>; dataCorte: string | null
}
export type RascunhoAgente = { texto: string; textoOrigem: string; modo: 'REGRA' | 'MODELO'; campos: string[]; quantidade: number }

export type PedidoLote = { ordens?: string[]; todas: boolean; piloto: boolean; texto?: string }
export type PreviaLote = { ponto: MetaPonto; destino: string; destinoRotulo: string; tipoTexto: string; quantidade: number; texto: string
  textoOrigem: string; parametros: Parametro[]; amostraMinima: number; filtros: string; rotulo: string }
export type ResultadoLote = { lote: number; integracao: number; sistema: string; sistemaRotulo: string; protocolo: string; situacao: SituacaoLote
  mensagem: string; ordens: number; enviadas: number; aceitas: number; recusadas: number; motivos: Record<string, number>; piloto: boolean
  grupoAcao: number | null; grupoControle: number | null; semente: string | null; csv: string; rotulo: string }
export type LinhaIntegracao = { id: number; criado_em: string; sistema: string; situacao: SituacaoLote; protocolo: string; lote: number
  ponto: number | null; ponto_nome: string | null; sistema_rotulo: string | null; usuario: string; piloto: boolean; ordens: number
  aceitas: number | null; recusadas: number | null; enviadas: number | null }
export type Integracoes = { linhas: LinhaIntegracao[]; sistemas: { codigo: string; rotulo: string }[]; pontos: { numero: number; nome: string }[]
  rotulo: string; fonte: string }
export type IntegracaoDetalhe = LinhaIntegracao & {
  enviado: { ponto: number; acao: string; destino: string; quantidade: number; parametros: Record<string, number | string | null>; recorte: string
    texto: string; piloto: boolean }
  resposta: { protocolo: string; situacao: SituacaoLote; mensagem: string; aceitas: number; recusadas: number; motivos: Record<string, number>
    recebidoEm: string }
  filtros: string; semente: string | null; data_corte: string | null; texto: string | null
  grupos: { grupo: 'ACAO' | 'CONTROLE' | 'SEM_PILOTO'; n: number; aceitas: number; recusadas: number }[]
  ordensLista: { ordem: string; grupo: string | null; aceita: boolean | null; motivo: string | null }[]
  csv: string; rotulo: string; fonte: string
}
export type SituacaoRecalculo = { ultimaAlteracao: string | null; ultimoCalculo: string | null; pendente: boolean; tarefa: Tarefa | null }
export type ParametroLinha = { chave: string; valor: number | null; valor_texto: string | null; descricao: string | null; unidade: string | null
  usado_em: string | null; origem: 'PRELIMINAR' | 'INFORMADO_VIVO'; origem_nota: string | null; alterado_por: string | null; alterado_em: string | null
  recalcula: boolean }
export type ListaParametros = { parametros: ParametroLinha[]; recalculo: SituacaoRecalculo; fonte: string
  historico: { chave: string; valor_antes: string; valor_depois: string; alterado_por: string; alterado_em: string }[] }
export type TipoDePara = 'resultado' | 'aura' | 'ocorrencia' | 'parceiro'
export type LinhaDePara = { chave: string; uso: number; origem?: string; alterado_por?: string | null; alterado_em?: string | null
  motivo?: string; sucesso?: boolean; status?: string; respondeu?: boolean; agendou?: boolean; insucesso?: boolean
  tipo?: string; transportadora?: string | null }
export type DePara = { tipo: TipoDePara; rotulo: string; campo: string; opcoes: Record<string, string[]>; linhas: LinhaDePara[]
  aClassificar: LinhaDePara[]; fonte: string; recalculo: SituacaoRecalculo }
export type AlteracaoDePara = { chave: string; origem: string; justificativa: string; motivo?: string; sucesso?: boolean; status?: string; respondeu?: boolean
  agendou?: boolean; insucesso?: boolean; tipo?: string; transportadora?: string | null }
export type AguardandoPonto = { titulo: string; pergunta: string; texto: string }
export type AnalisePonto = Rodape & {
  ponto: MetaPonto; parametros: Parametro[]; campos: string[]; pronto: boolean
  cartao?: CartaoPonto; lista?: number; quadros?: Quadro[]; aguardando?: AguardandoPonto | null; regra?: string; fonte?: string
  observado: boolean; lotes: Lote[]
}
export type LinhaPonto = { ordem: string; cluster: string | null; situacaoCliente: string | null; idadeMeses: number | null
  visitas: number | null; contatos: number | null; parceiroAtual: string | null; potencial: number | null; perfil: string | null; motivo: string }
export type ListaPonto = Rodape & { ponto: MetaPonto; parametros: Parametro[]; total: number; pagina: number; limite: number
  linhas: LinhaPonto[]; regra: string; campos: string[]; fonte: string }

export type NumerosJornada = { ordens: number; coletadas: number; coletadasNa1: number; visitas: number; taxa: number | null
  taxa1: number | null; visitasPorColeta: number | null }
export type GrupoJornada = NumerosJornada & { codigo: string; rotulo: string; surpresa: boolean; candidato: boolean; parte: number | null
  amostraPequena: boolean }
export type ContatoAntes = { modalidade: 'AGENDADO' | 'SURPRESA'; rotulo: string; grupoCom: string; grupoSem: string; com: NumerosJornada
  sem: NumerosJornada; diferenca: number | null; amostraPequena: boolean }
export type CorteRuptura = { valor: string; ordens: number; visitadas: number; candidatas: number; parteCandidatas: number | null
  coletaCandidatas: number | null; coleta1Com: number | null; coleta1Sem: number | null; diferenca: number | null; amostraPequena: boolean }
export type Rupturas = Rodape & { total: number; grupos: GrupoJornada[]; contato: ContatoAntes[]
  cortes: { cluster: CorteRuptura[]; parceiro: CorteRuptura[] }; listas: { p1: number; p4: number }; regra1: string; regra4: string
  campos: string[]; fonte: string; amostraMinima: number; faltas: string[] }
export type NumeroPainel = { rotulo: string; valor: number | null; unidade: 'ordens' | 'pct' | 'dec'; campos: string[]; regra: string }
export type PerfilResumo = { codigo: string; nome: string; ordens: number; abertas: number; passaram: number; potencial: number | null
  visitasPorColeta: number | null; contatosPorColeta: number | null; amostraPequena: boolean }
export type PainelF1 = Rodape & { numeros: NumeroPainel[]; pontos: ResumoPonto[]; fonte: string }
export type PainelF2 = Rodape & { numeros: NumeroPainel[]; perfis: PerfilResumo[]; perfisRegra: string; perfisCampos: string[]
  pontos: ResumoPonto[]; fonte: string }
export type Abordagem = { valor: string | null; rotulo: string; ordens: number; coletadas: number; taxa: number | null
  visitasPorColeta: number | null; contatosPorColeta: number | null; esforcoPorColeta: number | null; amostraPequena: boolean; recomendada: boolean }
export type PerfilDetalhe = Rodape & {
  perfil: { codigo: string; nome: string; situacao_cliente: string | null; situacao_agendamento: string | null; tipo_domicilio: string | null
    regiao: string | null; ultimo_insucesso: string | null }
  ordens: number; abertas: number; passaram: number; passaramColetadas: number; potencial: number | null
  tentativas: { tentativa: number; base: number; coletadas: number; taxa: number | null; amostraPequena: boolean }[]
  abordagens: { chave: string; rotulo: string; linhas: Abordagem[] }[]
  recomendacao: { dimensao: string; valor: string; taxa: number; esforcoPorColeta: number | null }[]
  regraRecomendacao: string; regra: string; campos: string[]; fonte: string; amostraMinima: number
}
export type CelulaScore = { valor: number | null; mediana: number | null; ocorrencias: number; base: number; destaque: boolean }
export type DimensaoP9 = 'FORA' | 'SEM_COORDENADAS' | 'ISC'
export type LinhaScore = { parceiro: string; cluster: string; visitas: number; insucessos: number } & Record<DimensaoP9, CelulaScore>
export type Parceiros = Rodape & {
  periodo: { chave: string; inicio: string; fim: string; rotulo: string }
  linhas: LinhaScore[]
  destaques: { parceiro: string; cluster: string; dimensao: DimensaoP9; valor: number; mediana: number; diferenca: number; base: number }[]
  limiar: number; amostraMinima: number; diasIsc: number; regra: string; parametros: Parametro[]; campos: string[]; fonte: string
}
export type PainelF3 = Rodape & {
  abertas: number
  faixas: { faixa: string; rotulo: string; fase: string; ordens: number; abertas: number; parte: number | null }[]
  faixasRegra: string; faixasCampos: string[]
  fechamento: { mes: string; desconectadas: number; coletadas: number; abertas: number
    safras: { safra: string; ordens: number; fecharam: number; taxa: number | null }[]; regra: string; campos: string[] }
  pontos: ResumoPonto[]; fonte: string
}
export type VisitaCurva = { k: number; rotulo: string; visitas: number; coletas: number; taxa: number | null; amostraPequena: boolean }
export type PerfilRegua = { codigo: string; nome: string; referencia: number; mediana: number | null; referenciaUsada: number | null
  doPerfil: boolean; distribuicao: number[]; abertas: number[]; totalAbertas: number; abaixo: number }
export type Regua = Rodape & {
  x: number; janela: number; amostraMinima: number
  perfis?: PerfilRegua[]; geral?: { ordens: number; mediana: number | null } | null
  abertasRegua?: number; lista?: number; ultimoMes?: number; semTentativa?: number; curva?: VisitaCurva[]
  regra?: string; campos?: string[]; fonte?: string; parametros?: Parametro[]; faltas?: string[]; atencao?: string | null
}
export type TransicaoCurva = { antes: number; rotulo: string; rotuloLongo: string; ordens: number; coletadas: number; taxa: number | null
  parte: number | null; semEsgotar: boolean; amostraPequena: boolean }
export type Curva = Rodape & {
  nVisitas: number; janela: number; amostraMinima: number
  dePara?: boolean; origemTipo?: 'FICTICIA' | 'VIVO' | null; especializados?: string[]; aguardando?: AguardandoPonto | null
  lista?: number; regular?: VisitaCurva[]; transicao?: TransicaoCurva[]; totalTransicoes?: number
  porParceiro?: { parceiro: string; ordens: number; semEsgotar: number | null; taxa: number | null; amostraPequena: boolean }[]
  regra?: string; campos?: string[]; fonte?: string; parametros?: Parametro[]; faltas?: string[]
}
export type GrupoMedida = { ordens: number; abertas: number; coletadas: number; taxa: number | null; visitas: number; contatos: number
  visitasPorOrdem: number | null; contatosPorOrdem: number | null }
export type LoteMedida = {
  lote: number; ponto: number; pontoNome: string; medidaPonto: string | null; destino: string | null; criadaEm: string; usuario: string | null
  ordens: number; dataCorte: string | null; integracao: number | null; protocolo: string | null; acao: number; controle: number
  situacao: 'AGUARDANDO' | 'SIMULADO' | 'CARGA'; cargaEm: string | null; simuladoEm: string | null
  comparacao?: { acao: GrupoMedida; controle: GrupoMedida; diferenca: number | null; amostraPequena: boolean; simulado: boolean }
}
export type Medida = { tipoBase: 'FICTICIA' | 'REAL' | null; simulavel: boolean; amostraMinima: number; ultimaCargaEm: string | null
  dataCorte: string | null; lotes: LoteMedida[]; semPiloto: number; rotuloSimulado: string; regra: string; campos: string[]; fonte: string }
export type ItemTempo = { quando: string | null; data: string | null; hora: string | null
  tipo: 'DESCONEXAO' | 'DESPACHO' | 'CONTATO' | 'VISITA' | 'COLETA' | 'SEM_REGISTRO'; titulo: string; detalhe: string | null
  fonte: string | null; alerta: boolean; foraDoRaio?: boolean; dias?: number }
export type AcaoSugerida = MetaPonto & { slug: string; acao: string | null; porque: string }
export type AcaoRegistrada = { id: number; criada_em: string; piloto: boolean; grupo: 'ACAO' | 'CONTROLE' | null; situacao: string | null
  integracao: number | null; sistema: string | null; envio: SituacaoLote | null; protocolo: string | null }
export type OrdemDetalhe = Rodape & {
  ordem: {
    ordem: string; cluster: string | null; regional: string | null; uf: string | null; cidade: string | null
    situacaoCliente: string | null; situacaoAgendamento: string | null; tipoDomicilio: string | null; tipoMaterial: string | null
    equipamentos: number | null; dataDesconexao: string | null; idadeMeses: number | null; faixaIdade: string | null; fase: string | null
    coletado: boolean; dataColeta: string | null; canalRetencao: string | null; statusRetencao: string | null; visitas: number | null
    contatos: number | null; disparosAura: number | null; parceiroInicial: string | null; parceiroAtual: string | null
    parceiroColeta: string | null; parceirosDistintos: number | null; devolvidoSegundoAura: boolean | null
    tipo: string; faseNome: string; domicilio: string | null; equipamento: string
  }
  linha: ItemTempo[]
  leitura: {
    comportamento: string | null; comportamentoCodigo: string | null
    potencial: { valor: number | null; fonte: string | null; tentativa: string | null; base: number | null; coletadas: number | null
      texto: string | null; conta?: string }
    contatos: string; visitas: string; parceiros: string; foraDoRaio: string; email: 'Sim' | 'Não'; texto: string | null; campos: string[]
  }
  acoes: AcaoSugerida[]
  registradas: AcaoRegistrada[]
  historico?: { naFaixa: boolean; grupo: string | null; grupoRotulo: string | null; idadeEncerramento: number
    itens: { chave: string; rotulo: string; ok: boolean; detalhe: string }[]; divergencias: string[]; regra: string }
  navegacao?: { ponto: number; nome: string; posicao: { ordem: string; posicao: number; anterior: string | null; proxima: string | null; total: number } | null }
  campos: string[]; fonte: string
}

export type FaseVisao = { faixa: string; nome: string; meses: string; abertas: number }
export type LinhaQuadro = { valor: string | null; rotulo: string; sub: string | null; ordens?: number; coletadas?: number; taxaColeta?: number
  abertas: number; fases: number[] }
export type QuadroVisao = { codigo: string; titulo: string; coluna: string; campo: string; soAbertas: boolean; linhas: LinhaQuadro[] }
export type Situacao = { numero: number; slug: string; nome: string; frente: 1 | 2 | 3; acao: string | null; destino: string | null
  aguarda: string | null; contaOrdens: boolean; ordens: number | null; valor?: number; unidade?: string }
export type ResumoCarga = { ultima: string; anterior: string; linhas: { texto: string; destino: Record<string, string> }[]
  baseInteira: boolean; regra: string }
export type VisaoGeral = {
  vazia: boolean; dataCorte: string | null; tipo: string | null; filtros: Record<string, string[]>
  ordens: number; coletadas: number; abertas: number; taxaColeta: number
  fases: FaseVisao[]; fasesRegra: string; quadros: QuadroVisao[]; situacoes: Situacao[]; situacoesTotal: number
  resumoCarga: ResumoCarga | null; campos: string[]; fonte: string
}
export type Situacoes = { temas: { frente: 1 | 2 | 3; tema: string; situacoes: Situacao[] }[]; dataCorte: string | null }
export type ColunaPropria = { chave: string; rotulo: string; tipo: 'data' | 'n' | 'simnao' | 'texto' }
export type LinhaOrdem = { ordem: string; desconexao: string | null; cidade: string | null; uf: string | null; parceiroAtual: string | null
  tipo: string; fase: string; faixa: string | null; idadeMeses: number | null; coletado: boolean; potencial: number | null
  potencialFonte: 'COMPORTAMENTO' | 'AMOSTRA_PEQUENA' | 'SEM_VISITA' | null; potencialTentativa: number | null
  extras: Record<string, unknown>; motivo: string }
export type ListaOrdens = Rodape & {
  titulo: string; origem: { tema: string; destino: string; bloco?: string }
  situacao: (MetaPonto & { slug: string; acao: string | null }) | null; aguarda: string | null; recorte: Record<string, string>
  colunas: ColunaPropria[]; total: number; resumo: { valor: number; rotulo: string }[]; linhas: LinhaOrdem[]
  pagina: number; limite: number; ordenar: string | null; direcao: 'asc' | 'desc'; ordenacaoPadrao: string
  regra: string; campos: string[]; fonte: string
}

export class ApiErro extends Error {
  constructor(public status: number, mensagem: string, public corpo?: Record<string, unknown>) { super(mensagem) }
}

const MENSAGENS: Record<number, string> = {
  401: 'Sessão encerrada. Entre de novo.',
  403: 'Pedido recusado. Recarregue a página e tente de novo.',
  404: 'Não encontrado.',
  413: 'Arquivo maior que o limite aceito.',
  500: 'Erro interno. O registro técnico está no log da aplicação.',
  502: 'A aplicação não respondeu. Tente de novo em instantes.',
  503: 'A aplicação está indisponível. Tente de novo em instantes.',
}

/**
 * Prefixo do subdiretório em que a aplicação é servida (ex.: '/Recupera'), vindo do `--base` do build do Vite.
 * Na raiz (desenvolvimento), fica vazio e as URLs continuam '/api/...'.
 */
const BASE = import.meta.env.BASE_URL.replace(/\/$/, '')

function csrf(): string {
  const c = document.cookie.split('; ').find(x => x.startsWith('XSRF-TOKEN='))
  return c ? decodeURIComponent(c.slice('XSRF-TOKEN='.length)) : ''
}

function avisarSeExpirou(status: number, url: string) {
  if (status === 401 && !url.startsWith('/api/sessao')) window.dispatchEvent(new Event('recupera:sessao-expirada'))
}

async function pedir<T>(metodo: 'GET' | 'POST' | 'PUT' | 'DELETE', url: string, corpo?: unknown): Promise<T> {
  const headers: Record<string, string> = { Accept: 'application/json' }
  if (metodo !== 'GET') headers['X-XSRF-TOKEN'] = csrf()
  let body: BodyInit | undefined
  if (corpo instanceof FormData) body = corpo
  else if (corpo !== undefined) { headers['Content-Type'] = 'application/json'; body = JSON.stringify(corpo) }
  let r: Response
  try {
    r = await fetch(BASE + url, { method: metodo, headers, body, credentials: 'same-origin' })
  } catch {
    throw new ApiErro(0, 'Sem conexão com a aplicação. Confira a rede e tente de novo.')
  }
  avisarSeExpirou(r.status, url)
  if (!r.ok) {
    let c: Record<string, unknown> | undefined
    try { c = await r.json() } catch { /* sem corpo */ }
    throw new ApiErro(r.status, (c?.mensagem as string) ?? MENSAGENS[r.status] ?? `Erro ${r.status}.`, c)
  }
  if (r.status === 204) return undefined as T
  return r.json() as Promise<T>
}

const get = <T,>(url: string) => pedir<T>('GET', url)

/** Envio com progresso do upload (fetch nao informa). Resolve com a tarefa de carga criada pelo servidor. */
function enviar(url: string, form: FormData, aoProgresso: (pct: number) => void): Promise<Tarefa> {
  return new Promise((resolve, reject) => {
    const x = new XMLHttpRequest()
    x.open('POST', BASE + url)
    x.setRequestHeader('X-XSRF-TOKEN', csrf())
    x.setRequestHeader('Accept', 'application/json')
    x.upload.onprogress = e => { if (e.lengthComputable) aoProgresso(Math.round((e.loaded / e.total) * 100)) }
    x.onerror = () => reject(new ApiErro(0, 'O envio foi interrompido. Confira a rede e tente de novo.'))
    x.onload = () => {
      avisarSeExpirou(x.status, url)
      let c: Record<string, unknown> | undefined
      try { c = JSON.parse(x.responseText) } catch { /* sem corpo */ }
      if (x.status >= 200 && x.status < 300) resolve(c as unknown as Tarefa)
      else reject(new ApiErro(x.status, (c?.mensagem as string) ?? MENSAGENS[x.status] ?? `Erro ${x.status}.`, c))
    }
    x.send(form)
  })
}

export const api = {
  // sessao
  sessao: () => get<Usuario>('/api/sessao'),
  entrar: (login: string, senha: string) => pedir<Usuario>('POST', '/api/sessao', { login, senha }),
  sair: () => pedir<void>('DELETE', '/api/sessao'),

  // base (tela Dados)
  base: () => get<EstadoBase>('/api/base'),
  inicio: () => get<Inicio>('/api/inicio'),
  carregar: (tipo: TipoArquivo, arquivo: File, sintetica: boolean, aoProgresso: (pct: number) => void, dadosAte?: string) => {
    const f = new FormData()
    f.append('arquivo', arquivo)
    f.append('sintetica', String(sintetica))
    if (dadosAte) f.append('dadosAte', dadosAte)
    return enviar(`/api/base/carga/${tipo}`, f, aoProgresso)
  },
  ficticia: () => get<PosicoesFicticia>('/api/base/ficticia'),
  carregarFicticia: (pedido: { data?: string; todas?: boolean } = {}) => pedir<Tarefa>('POST', '/api/base/ficticia', pedido),
  tarefa: (id: string) => get<Tarefa>(`/api/base/tarefa/${id}`),
  cargasBase: () => get<CargaBase[]>('/api/cargas-base'),
  previaApagar: () => get<{ tipo: string; contagens: Record<string, number> }>('/api/base/apagar'),
  apagar: (escopo: 'CARGAS' | 'TUDO') =>
    pedir<{ apagado: Record<string, number>; escopo: string }>('DELETE', `/api/base?confirmacao=APAGAR&escopo=${escopo}`),
  lotesCsvUrl: `${BASE}/api/base/lotes.csv`,
  carga: (id: number) => get<Carga>(`/api/cargas/${id}`),

  // topo e administracao (docs/15, secao 3)
  filtros: () => get<OpcoesTopo>('/api/filtros'),
  administracao: () => get<Administracao>('/api/administracao'),
  buscarOrdem: (numero: string) => get<{ ordem: string }>(`/api/ordens/buscar?numero=${encodeURIComponent(numero)}`),
  regras: () => get<Regras>('/api/regras'),
  efeitoRegra: (m: MudancaRegra) => pedir<EfeitoRegra>('POST', '/api/regras/efeito', m),
  salvarRegra: (m: MudancaRegra) => pedir<{ regra: string; tarefa: Tarefa | null }>('PUT', '/api/regras', m),
  historicoRegrasCsvUrl: `${BASE}/api/regras/historico.csv`,

  // cobertura
  cobertura: () => get<{ pontos: PontoCobertura[]; arquivosCarregados: string[]; fonte: string }>('/api/cobertura'),
  campo: (arquivo: string, campo: string) =>
    get<DetalheCampo>(`/api/cobertura/campo?arquivo=${encodeURIComponent(arquivo)}&campo=${encodeURIComponent(campo)}`),

  // indicadores e listas
  indicador: <V = Record<string, number>, L = Record<string, unknown>>(frente: 1 | 2 | 3, codigo: string, query: string) =>
    get<IndicadorResposta<V, L>>(`/api/f${frente}/indicadores/${codigo}?${query}`),
  lista: <T,>(frente: 1 | 2 | 3, nome: string, query: string, pagina = 0, limite = 25) =>
    get<{ linhas: T[]; pagina: number; limite: number }>(`/api/f${frente}/listas/${nome}?${query}&pagina=${pagina}&limite=${limite}`),
  csvUrl: (frente: 1 | 2 | 3, nome: string, query: string) => `${BASE}/api/f${frente}/listas/${nome}?${query}&formato=csv`,
  agente: (frente: 1 | 2 | 3, pergunta: string, query: string) =>
    pedir<RespostaAgente>('POST', `/api/f${frente}/agente?${query}`, { pergunta }),
  atalhosAgente: (frente: 1 | 2 | 3, query: string) => get<AtalhosAgente>(`/api/f${frente}/agente/atalhos?${query}`),
  rascunhoLote: (n: number, query: string, pedido: PedidoLote) =>
    pedir<RascunhoAgente>('POST', `/api/pontos/${n}/lote/rascunho?${query}`, pedido),
  acao: (body: { frente: number; acao: string; filtros: string; ordens: string[]; observacao?: string }) =>
    pedir<{ id: number; exportacao: string }>('POST', '/api/acoes', body),

  // pontos (T13, T5) e telas das frentes 2 e 3
  pontos: (frente: 1 | 2 | 3, query: string) => get<Rodape & { frente: number; pontos: ResumoPonto[] }>(`/api/pontos?frente=${frente}&${query}`),
  analisePonto: (n: number, query: string) => get<AnalisePonto>(`/api/pontos/${n}/analise?${query}`),
  listaPonto: (n: number, query: string, pagina = 0, limite = 25) =>
    get<ListaPonto>(`/api/pontos/${n}/lista?${query}&pagina=${pagina}&limite=${limite}`),
  csvPonto: (n: number, query: string) => `${BASE}/api/pontos/${n}/lista?${query}&formato=csv`,
  rupturas: (query: string) => get<Rupturas>(`/api/f1/rupturas?${query}`),
  painelF1: (query: string) => get<PainelF1>(`/api/f1/painel?${query}`),
  painelF2: (query: string) => get<PainelF2>(`/api/f2/painel?${query}`),
  perfil: (codigo: string, query: string) => get<PerfilDetalhe>(`/api/f2/perfis/${encodeURIComponent(codigo)}?${query}`),
  parceiros: (query: string) => get<Parceiros>(`/api/f2/parceiros?${query}`),
  painelF3: (query: string) => get<PainelF3>(`/api/f3/painel?${query}`),
  regua: (query: string) => get<Regua>(`/api/f3/regua?${query}`),
  curva: (query: string) => get<Curva>(`/api/f3/curva?${query}`),
  medida: () => get<Medida>('/api/medida'),
  simularMedida: (lote: number) => pedir<LoteMedida>('POST', `/api/medida/${lote}/simular`),
  desfazerSimulacao: (lote: number) => pedir<LoteMedida>('DELETE', `/api/medida/${lote}/simular`),
  ordem: (id: string, query: string) => get<OrdemDetalhe>(`/api/ordens/${encodeURIComponent(id)}?${query}`),
  historicoOrdemCsv: (id: string) => `${BASE}/api/ordens/${encodeURIComponent(id)}/historico.csv`,
  visaoGeral: (query: string) => get<VisaoGeral>(`/api/visao-geral?${query}`),
  situacoes: (query: string) => get<Situacoes>(`/api/situacoes?${query}`),
  ordens: (consulta: string) => get<ListaOrdens>(`/api/ordens?${consulta}`),
  csvOrdens: (consulta: string) => `${BASE}/api/ordens?${consulta}${consulta ? '&' : ''}formato=csv`,

  // lote (T12), integracoes simuladas (T14), parametros e de-para (T17)
  previaLote: (n: number, query: string, pedido: PedidoLote) => pedir<PreviaLote>('POST', `/api/pontos/${n}/lote/previa?${query}`, pedido),
  registrarLote: (n: number, query: string, pedido: PedidoLote) => pedir<ResultadoLote>('POST', `/api/pontos/${n}/lote?${query}`, pedido),
  integracoes: (query: string) => get<Integracoes>(`/api/integracoes?${query}`),
  integracao: (id: number) => get<IntegracaoDetalhe>(`/api/integracoes/${id}`),
  parametros: () => get<ListaParametros>('/api/parametros'),
  alterarParametro: (chave: string, corpo: { valor?: number; valorTexto?: string; origem: string; nota?: string }) =>
    pedir<ListaParametros>('PUT', `/api/parametros/${encodeURIComponent(chave)}`, corpo),
  depara: (tipo: TipoDePara) => get<DePara>(`/api/depara/${tipo}`),
  alterarDePara: (tipo: TipoDePara, corpo: AlteracaoDePara) => pedir<DePara>('PUT', `/api/depara/${tipo}`, corpo),
  recalcular: (motivo: string) => pedir<Tarefa>('POST', '/api/base/recalcular', { motivo }),
  recalculo: () => get<SituacaoRecalculo>('/api/base/recalculo'),
}
