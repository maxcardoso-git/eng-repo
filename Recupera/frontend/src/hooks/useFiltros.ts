import { useCallback, useMemo } from 'react'
import { useSearchParams } from 'react-router-dom'

/**
 * Os filtros vivem na URL (CLAUDE.md, regra 3). Este hook e a unica porta de entrada e saida.
 * Chaves: safra, cluster, regional, uf, cidade, tipoMaterial, parceiro, situacaoCliente, jornada, perfil, faixaIdade.
 * Mesmos nomes que a API (FiltroParams). Varios valores por chave sao permitidos.
 * Mais duas que so valem nas telas de um ponto: grupo (o grupo do quadro: grupo do ponto 15, dimensao do ponto 9) e
 * periodo (a janela do scorecard do ponto 9). Tambem viram chip; links para fora do ponto as deixam para tras.
 */
export const CHAVES = ['safra', 'cluster', 'regional', 'uf', 'cidade', 'tipoMaterial', 'parceiro', 'situacaoCliente', 'jornada', 'perfil',
  'faixaIdade', 'grupo', 'periodo'] as const
export type Chave = (typeof CHAVES)[number]

/** Chaves que so fazem sentido dentro de um ponto (ver acima). */
export const CHAVES_DO_PONTO: Chave[] = ['grupo', 'periodo']

export const ROTULOS: Record<Chave, string> = {
  safra: 'Safra', cluster: 'Cluster', regional: 'Regional', uf: 'UF', cidade: 'Cidade', tipoMaterial: 'Tipo de material',
  parceiro: 'Parceiro', situacaoCliente: 'Situação do cliente', jornada: 'Jornada', perfil: 'Perfil', faixaIdade: 'Faixa de idade',
  grupo: 'Grupo', periodo: 'Período',
}

/** Valores com nome legivel no chip. O valor na URL continua o codigo, igual ao da API. */
const VALORES: Partial<Record<Chave, Record<string, string>>> = {
  faixaIdade: { '0-6': '0 a 6 meses', '7-12': '7 a 12 meses', '13-24': '13 a 24 meses', '25+': '25 meses ou mais' },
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
export const rotuloValor = (chave: Chave, valor: string) => VALORES[chave]?.[valor] ?? valor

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

  const limpar = useCallback(() => {
    const p = new URLSearchParams(params)
    for (const k of CHAVES) p.delete(k)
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

  return { filtros, setFiltro, removerFiltro, limpar, query, ativos, estaAtivo }
}
