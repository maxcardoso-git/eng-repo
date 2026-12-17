import { useCallback, useMemo } from 'react'
import { useSearchParams } from 'react-router-dom'
import { nomeProprio } from '../util/formato'

/**
 * Os filtros vivem na URL (CLAUDE.md, regra 3). Este hook e a unica porta de entrada e saida.
 * Chaves: de e ate (periodo da desconexao, AAAA-MM), safra, cluster, regional, uf, cidade, tipoMaterial, parceiro,
 * situacaoCliente, jornada, perfil, faixaIdade, comportamento. Mesmos nomes que a API (FiltroParams). Varios valores por
 * chave sao permitidos (de e ate: um so).
 * Mais duas que so valem nas telas de um ponto: grupo (o grupo do quadro: grupo do ponto 15, dimensao do ponto 9) e
 * periodo (a janela do scorecard do ponto 9). Tambem viram chip; links para fora do ponto as deixam para tras.
 */
export const CHAVES = ['de', 'ate', 'safra', 'cluster', 'regional', 'uf', 'cidade', 'tipoMaterial', 'parceiro', 'situacaoCliente', 'jornada', 'perfil',
  'faixaIdade', 'comportamento', 'grupo', 'periodo'] as const
export type Chave = (typeof CHAVES)[number]

/** Chaves que so fazem sentido dentro de um ponto (ver acima). */
export const CHAVES_DO_PONTO: Chave[] = ['grupo', 'periodo']

/** Chaves da barra de filtros do topo (docs/15, secao 3.2): valem em todas as telas e se mantem ao trocar de tela. */
export const CHAVES_DO_TOPO: Chave[] = ['de', 'ate', 'cluster', 'parceiro', 'situacaoCliente']

export const ROTULOS: Record<Chave, string> = {
  de: 'Desconexão a partir de', ate: 'Desconexão até', comportamento: 'Comportamento',
  safra: 'Safra', cluster: 'Região', regional: 'Regional', uf: 'UF', cidade: 'Cidade', tipoMaterial: 'Tipo de material',
  parceiro: 'Parceiro', situacaoCliente: 'Tipo', jornada: 'Jornada', perfil: 'Perfil', faixaIdade: 'Fase',
  grupo: 'Grupo', periodo: 'Período',
}

/** Valores com nome legivel no chip. O valor na URL continua o codigo, igual ao da API. */
const VALORES: Partial<Record<Chave, Record<string, string>>> = {
  faixaIdade: { '0-6': 'Recuperação interna', '7-12': 'Backlog com especializados', '13-24': 'Bloqueio e controle', '25+': 'Baixa definitiva' },
  situacaoCliente: { ADIMPLENTE: 'Voluntária', INADIMPLENTE: 'Involuntária' },
  grupo: {
    DIVERGENCIA: 'Com divergência', INCOMPLETO: 'Histórico incompleto', COMPLETO: 'Histórico completo',
    CONTATO: 'Sem contato registrado', VISITAS: 'Menos visitas que a referência', PARCEIROS: 'Menos parceiros que a referência',
    ERRO_DESPACHO: 'Erro de despacho sem redespacho',
    FORA: 'Fora do raio', SEM_COORDENADAS: 'Sem coordenadas', ISC: 'Insucesso seguido de coleta',
    AGENDADA_COM_CONTATO: 'Agendada, com contato antes', AGENDADA_SEM_CONTATO: 'Agendada, sem contato antes',
    SURPRESA_COM_CONTATO: 'Sem agendamento, com contato antes', SURPRESA_SEM_CONTATO: 'Sem agendamento e sem contato antes',
    SEM_VISITA: 'Sem visita registrada',
    ULTIMO_MES: 'No último mês da janela regular', SEM_TENTATIVA: 'Sem nenhuma tentativa',
    TELEFONE_INVALIDO: 'Telefone inválido na Aura', SEM_RESPOSTA: 'Telefone válido, sem resposta',
  },
  periodo: { mes: 'Mês da data de corte', '3m': 'Últimos 3 meses', '12m': 'Últimos 12 meses' },
}
/** Chaves cujo valor vem em maiusculas da base e vai para a tela como nome proprio. */
const NOMES: Chave[] = ['cluster', 'regional', 'cidade', 'parceiro']
export const rotuloValor = (chave: Chave, valor: string) =>
  (chave === 'de' || chave === 'ate') && /^\d{4}-\d{2}$/.test(valor) ? `${valor.slice(5)}/${valor.slice(0, 4)}`
    : VALORES[chave]?.[valor] ?? (NOMES.includes(chave) ? nomeProprio(valor) : valor)

/** Tira chaves de uma query string pronta (ex.: grupo e periodo ao sair de um ponto). */
export function semChaves(query: string, chaves: Chave[] = CHAVES_DO_PONTO) {
  const p = new URLSearchParams(query)
  chaves.forEach(c => p.delete(c))
  return p.toString()
}

export type Filtros = Partial<Record<Chave, string[]>>

/**
 * Como um clique muda a chave:
 * - trocar (barras, padrao): o valor clicado passa a ser o unico; clicar de novo num valor ja escolhido tira so ele.
 * - somar (caixa de escolha multipla): liga ou desliga o valor e mantem os outros.
 * - fixar: deixa so o valor, mesmo que ja estivesse escolhido.
 */
export type ModoFiltro = 'trocar' | 'somar' | 'fixar'

/** Regra pura do clique, separada do hook para teste. Devolve novos parametros; nao altera os recebidos. */
export function aplicarFiltro(params: URLSearchParams, chave: Chave, valor: string, modo: ModoFiltro = 'trocar') {
  const p = new URLSearchParams(params)
  const atuais = p.getAll(chave)
  const tinha = atuais.includes(valor)
  p.delete(chave)
  let novos: string[]
  if (modo === 'fixar') novos = [valor]
  else if (tinha) novos = atuais.filter(v => v !== valor)
  else novos = modo === 'somar' ? [...atuais, valor] : [valor]
  novos.forEach(v => p.append(chave, v))
  return p
}

/** Atalhos do periodo da desconexao (docs/15, secao 3.2). */
export type Atalho = 'mes' | '3m' | '12m' | 'ano' | 'tudo'
export const ATALHOS: Atalho[] = ['mes', '3m', '12m', 'ano', 'tudo']

const mesTexto = (t: number) => `${Math.floor(t / 12)}-${String((t % 12) + 1).padStart(2, '0')}`
const mesNumero = (aaaamm: string) => Number(aaaamm.slice(0, 4)) * 12 + Number(aaaamm.slice(5, 7)) - 1

/**
 * Meses de um atalho, contados para tras a partir do mes de "Dados ate" (nao da data de hoje). "Tudo" e sem periodo.
 * Ex.: dados ate 2026-11-30: mes = 2026-11 a 2026-11; 3m = 2026-09 a 2026-11; ano = 2026-01 a 2026-11.
 */
export function periodoDoAtalho(atalho: Atalho, dadosAte: string): { de?: string; ate?: string } {
  if (atalho === 'tudo') return {}
  const fim = mesNumero(dadosAte)
  const voltar = atalho === 'mes' ? 0 : atalho === '3m' ? 2 : atalho === '12m' ? 11 : fim % 12
  return { de: mesTexto(fim - voltar), ate: mesTexto(fim) }
}

/** Qual atalho corresponde ao periodo da URL; null quando o periodo foi escolhido mes a mes. */
export function atalhoDoPeriodo(de: string | undefined, ate: string | undefined, dadosAte: string | null): Atalho | null {
  if (!de && !ate) return 'tudo'
  if (!dadosAte) return null
  return ATALHOS.find(a => { const p = periodoDoAtalho(a, dadosAte); return p.de === de && p.ate === ate }) ?? null
}

export function useFiltros() {
  const [params, setParams] = useSearchParams()

  const filtros = useMemo<Filtros>(() => {
    const f: Filtros = {}
    for (const k of CHAVES) {
      const v = params.getAll(k)
      if (v.length) f[k] = v
    }
    // Sem safra na URL vale a base inteira. A safra padrao de 2025 do kit deixava vazios os pontos 11 e 15 (docs/06).
    return f
  }, [params])

  /** Unica porta de escrita dos filtros (docs/05). Ver ModoFiltro. */
  const setFiltro = useCallback((chave: Chave, valor: string, modo: ModoFiltro = 'trocar') => {
    setParams(aplicarFiltro(params, chave, valor, modo), { replace: false })
  }, [params, setParams])

  const removerFiltro = useCallback((chave: Chave, valor?: string) => {
    const p = new URLSearchParams(params)
    const atuais = p.getAll(chave)
    p.delete(chave)
    if (valor !== undefined) atuais.filter(v => v !== valor).forEach(v => p.append(chave, v))
    setParams(p)
  }, [params, setParams])

  /** Periodo da desconexao: de e ate juntos (ausentes = sem limite daquele lado). */
  const definirPeriodo = useCallback((de?: string, ate?: string) => {
    const p = new URLSearchParams(params)
    p.delete('de'); p.delete('ate')
    if (de) p.set('de', de)
    if (ate) p.set('ate', ate)
    setParams(p)
  }, [params, setParams])

  /** Tira todas as chaves de filtro, ou so as pedidas (ex.: as do recorte da tela, sem tocar na barra do topo). */
  const limpar = useCallback((chaves: readonly Chave[] = CHAVES) => {
    const p = new URLSearchParams(params)
    for (const k of chaves) p.delete(k)
    setParams(p)
  }, [params, setParams])

  /** Query string pronta para a API e para links: preserva todos os filtros ao navegar. */
  const query = useMemo(() => {
    const p = new URLSearchParams()
    for (const k of CHAVES) (filtros[k] ?? []).forEach(v => p.append(k, v))
    return p.toString()
  }, [filtros])

  /** Chips: tudo o que esta aplicado, safra inclusive (nao ha mais safra fixa). */
  const ativos = useMemo(() => {
    const lista: { chave: Chave; valor: string }[] = []
    for (const k of CHAVES) (filtros[k] ?? []).forEach(valor => lista.push({ chave: k, valor }))
    return lista
  }, [filtros])

  const estaAtivo = useCallback((chave: Chave, valor: string) => (filtros[chave] ?? []).includes(valor), [filtros])

  return { filtros, setFiltro, removerFiltro, definirPeriodo, limpar, query, ativos, estaAtivo }
}
