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
  acoesMedidas: number
  /** Os quatro arquivos chegaram (docs/17, item 2.1). Incompleta: fora da medicao das acoes e do resumo da carga. */
  completa: boolean; faltam: string[]; avisoData: string | null }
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
/** Agente (T7): a resposta cita campos e fonte, diz como foi montada e leva links com os filtros da pergunta. */
export type AguardandoAgente = { perguntas: number[]; titulo: string; texto: string }
export type RespostaAgente = {
  pergunta: string; resposta: string; modo: 'REGRA' | 'MODELO'; rotuloModo: string; intencao: string
  campos: string[]; fontes: string[]; links: { rotulo: string; para: string }[]; ordens: string[]
  aguardando: AguardandoAgente | null; aviso: string | null; todaBase: boolean
  tabela?: { colunas: string[]; linhas: string[][]; mostrar: string; abrir?: string; exportar?: string; ordens?: number } | null
  filtros: Record<string, string[]>; dataCorte: string | null; cargaEm: string | null
}
export type AtalhosAgente = {
  frente: number; atalhos: { pergunta: string; sobre: string }[]; aguardando: AguardandoAgente | null
  modo: 'REGRA' | 'MODELO'; rotuloModo: string; ordens?: number; filtros: Record<string, string[]>; dataCorte: string | null
}
export type Sugestao = { id: number; aviso?: string; campo_a: string; valor_a: string; campo_b: string; valor_b: string; ordens: number; coletadas: number
  pct: number; pct_referencia: number; abertas: number; frase: string; acao: string | null; destino: string | null; destinoRotulo: string | null
  origem_texto: string; situacao: 'PENDENTE' | 'APROVADA' | 'DESCARTADA'; decidida_por: string | null }
export type Sugestoes = { sugestoes: Sugestao[]; aviso: string; comModelo: boolean }
export type RascunhoAgente = { texto: string; textoOrigem: string; modo: 'REGRA' | 'MODELO'; campos: string[]; quantidade: number }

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
export type ItemTempo = { quando: string | null; data: string | null; hora: string | null
  tipo: 'DESCONEXAO' | 'DESPACHO' | 'CONTATO' | 'VISITA' | 'COLETA' | 'SEM_REGISTRO'; titulo: string; detalhe: string | null
  fonte: string | null; alerta: boolean; foraDoRaio?: boolean; dias?: number }
export type AcaoSugerida = MetaPonto & { slug: string; acao: string | null; porque: string }
export type AcaoRegistrada = { id: number; criada_em: string; piloto: boolean; grupo: 'ACAO' | 'CONTROLE' | null; situacao: string | null
  integracao: number | null; sistema: string | null; envio: string | null; protocolo: string | null; complemento: string | null; baixa_em: string | null }
export type PedidoEnvio = { situacao: number; ordens?: string[]; piloto?: boolean; texto?: string; origem?: 'LISTA' | 'ORDEM' | 'GATILHO'
  comportamento?: string; sugestao?: number; destino?: string }
export type PreviaEnvio = { situacao: MetaPonto; destino: string; destinoRotulo: string; quantidade: number; fora: number; enviar: number
  avulsa: boolean; podePiloto: boolean; piloto: boolean; recebem: number; controle: number; acompanha: string; medida: string
  medidaSituacao: string | null; texto: string; textoOrigem: string; aviso: string; rotulo: string }
export type ResultadoEnvio = { acao: number; protocolo: string; destino: string; destinoRotulo: string; situacao: string; recebem: number
  controle: number; fora: number; piloto: boolean; rotulo: string }
export type TarefaDestino = { id: number | null; situacao: string | null; nome: string | null; recebidaEm: string | null; aceito: boolean | null
  executado: boolean | null; complemento: string | null; baixaPor: string | null; baixaEm: string | null }
export type AcaoLinha = { id: number; situacao: string; slug: string; numero: number; tema: string; protocolo: string | null; enviadaEm: string
  dataCorte: string; usuario: string; destino: string | null; destinoRotulo: string | null; piloto: boolean; recebem: number; controle: number
  cargasDepois: number; estado: 'ENVIADA' | 'RECEBIDA' | 'BAIXADA' | 'EM_MEDICAO' | 'ENCERRADA'; estadoNome: string; tarefa: TarefaDestino
  sugerido?: string; texto?: string }
export type GrupoLeitura = { ordens: number; abertas: number; coletadas: number; pct: number | null; naoEncontradas: number }
export type LeituraCarga = { dadosAte: string; piloto?: GrupoLeitura; controle?: GrupoLeitura }
export type AcaoDetalhe = AcaoLinha & { sugerido: string; medida: string; medidaSituacao: string | null; texto: string | null; filtros: string
  origem: string | null; fora: number; encerradaEm: string | null; encerradaPor: string | null; curva: LeituraCarga[]; ultima: LeituraCarga | null
  diferenca: number | null; rotulo: string }
export type AcoesRegistradas = { faixa: { acoes: number; piloto: number; controle: number; cargasDesde: number }; acoes: AcaoLinha[]
  cargas: (CargaBase & { pontoDePartida: boolean })[]; rotulo: string }
export type Destinos = { destino: string; abas: { codigo: string; rotulo: string; tarefas: number; aguardando: number }[]; tarefas: AcaoLinha[]
  situacoes: { codigo: string; nome: string; baixa: boolean }[]; rotulo: string }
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
    troca?: { texto: string; aviso: string; semClassificacao: string }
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
export type ResumoCarga = { ultima: string; anterior: string; origem?: string; linhas: { texto: string; destino: Record<string, string>; link?: string }[]
  baseInteira: boolean; regra: string }
export type VisaoGeral = {
  vazia: boolean; dataCorte: string | null; tipo: string | null; filtros: Record<string, string[]>
  ordens: number; coletadas: number; abertas: number; taxaColeta: number
  fases: FaseVisao[]; fasesRegra: string; quadros: QuadroVisao[]; situacoes: Situacao[]; situacoesTotal: number
  resumoCarga: ResumoCarga | null; campos: string[]; fonte: string
}
export type EtapaTema = { chave: string; nome: string; regra: string; passaram: number; linha: string | null; ficaramTexto: string | null; ficaram: number | null }
export type CasaContato = { linha: string; agendamento: string; contato: string; ordens: number; primeiraVisita: number | null; ateHoje: number | null; abertas: number | null }
export type ComportamentoLinha = { codigo: string; nome: string; regra: string; comInsucesso: boolean; ordens: number; coletadas: number | null; abertas: number }
export type ItemNumero = { chave: string; rotulo: string; valor: number; extra: string | null }
export type GrupoBaixa = { codigo: string; nome: string; regra: string; ordens: number; faltas: { item: string; rotulo: string; ordens: number }[] }
export type Tema = Rodape & { frente: 1 | 2 | 3; titulo: string; gatilhos: Situacao[]
  etapas?: EtapaTema[]; contatoAntes?: CasaContato[]; contatoAntesTexto?: string; enriquecimento?: string[]
  comportamentos?: ComportamentoLinha[]; aprovadas?: { id: number; nome: string; acao: string; destino: string | null; abertas: number }[]
  fases?: { faixa: string; nome: string; abertas: number; mudam: number | null }[]; baixa?: number; checklist?: ItemNumero[]; grupos?: GrupoBaixa[]; textos?: string[] }
export type ComportamentoDetalhe = { codigo: string; nome: string; abertas: number; conclusao: string | null; aviso: string; campos: string[]
  passos: { passo: string; nome: string; ordens: number; coletadas: number | null; visitasPorColeta: number | null; contatosPorColeta: number | null }[]
  quem: { involuntaria: number | null; surpresa: number | null; apartamento: number | null; casa: number | null; naoInformado: number | null; regioes: { regiao: string; pct: number | null }[] }
  potencial: { tentativa: number; chegaram: number; coletaram: number | null; coletadas?: number }[] }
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
  carregar: (tipo: TipoArquivo, arquivo: File, sintetica: boolean, aoProgresso: (pct: number) => void, dadosAte?: string,
             abrirComIncompleta?: boolean) => {
    const f = new FormData()
    f.append('arquivo', arquivo)
    f.append('sintetica', String(sintetica))
    if (dadosAte) f.append('dadosAte', dadosAte)
    if (abrirComIncompleta) f.append('abrirComIncompleta', 'true')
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
  agente: (frente: 1 | 2 | 3, pergunta: string, query: string, tela?: string) =>
    pedir<RespostaAgente>('POST', `/api/f${frente}/agente?${query}`, { pergunta, tela }),
  leituraOrdem: (id: string) => get<{ texto: string; origem: string; guardada: boolean }>(`/api/ordens/${encodeURIComponent(id)}/leitura`),
  sugestoes: (frente: number, query = '') => get<Sugestoes>(`/api/temas/${frente}/sugestoes${query ? `?${query}` : ''}`),
  decidirSugestao: (id: number, decisao: 'aprovar' | 'descartar') => pedir<{ id: number; situacao: string }>('POST', `/api/sugestoes/${id}/${decisao}`),
  atalhosAgente: (frente: 1 | 2 | 3, query: string) => get<AtalhosAgente>(`/api/f${frente}/agente/atalhos?${query}`),
  rascunhoEnvio: (query: string, pedido: PedidoEnvio) => pedir<RascunhoAgente>('POST', `/api/envios/rascunho?${query}`, pedido),
  previaEnvio: (query: string, pedido: PedidoEnvio) => pedir<PreviaEnvio>('POST', `/api/envios/previa?${query}`, pedido),
  enviar: (query: string, pedido: PedidoEnvio) => pedir<ResultadoEnvio>('POST', `/api/envios?${query}`, pedido),
  acoesRegistradas: () => get<AcoesRegistradas>('/api/acoes-registradas'),
  acaoRegistrada: (id: number) => get<AcaoDetalhe>(`/api/acoes-registradas/${id}`),
  encerrarAcao: (id: number) => pedir<AcaoDetalhe>('POST', `/api/acoes-registradas/${id}/encerrar`),
  csvAcao: (id: number) => `${BASE}/api/acoes-registradas/${id}/csv`,
  destinos: (destino: string) => get<Destinos>(`/api/destinos?destino=${encodeURIComponent(destino)}`),
  baixaTarefa: (id: number, b: { aceito: boolean; executado: boolean; complemento?: string }) =>
    pedir<AcaoLinha>('POST', `/api/destinos/tarefas/${id}/baixa`, b),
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
  trocaParceiro: <T,>() => get<T>(`/api/parceiros/troca`),
  painelF3: (query: string) => get<PainelF3>(`/api/f3/painel?${query}`),
  regua: (query: string) => get<Regua>(`/api/f3/regua?${query}`),
  curva: (query: string) => get<Curva>(`/api/f3/curva?${query}`),
  ordem: (id: string, query: string) => get<OrdemDetalhe>(`/api/ordens/${encodeURIComponent(id)}?${query}`),
  historicoOrdemCsv: (id: string) => `${BASE}/api/ordens/${encodeURIComponent(id)}/historico.csv`,
  visaoGeral: (query: string) => get<VisaoGeral>(`/api/visao-geral?${query}`),
  situacoes: (query: string) => get<Situacoes>(`/api/situacoes?${query}`),
  tema: (frente: number, query: string) => get<Tema>(`/api/temas/${frente}?${query}`),
  comportamento: (codigo: string, query: string) => get<ComportamentoDetalhe>(`/api/temas/2/comportamentos/${encodeURIComponent(codigo)}?${query}`),
  ordens: (consulta: string) => get<ListaOrdens>(`/api/ordens?${consulta}`),
  csvOrdens: (consulta: string) => `${BASE}/api/ordens?${consulta}${consulta ? '&' : ''}formato=csv`,

  // lote (T12), integracoes simuladas (T14), parametros e de-para (T17)
  parametros: () => get<ListaParametros>('/api/parametros'),
  alterarParametro: (chave: string, corpo: { valor?: number; valorTexto?: string; origem: string; nota?: string }) =>
    pedir<ListaParametros>('PUT', `/api/parametros/${encodeURIComponent(chave)}`, corpo),
  depara: (tipo: TipoDePara) => get<DePara>(`/api/depara/${tipo}`),
  alterarDePara: (tipo: TipoDePara, corpo: AlteracaoDePara) => pedir<DePara>('PUT', `/api/depara/${tipo}`, corpo),
  recalcular: (motivo: string) => pedir<Tarefa>('POST', '/api/base/recalcular', { motivo }),
  recalculo: () => get<SituacaoRecalculo>('/api/base/recalculo'),
}
