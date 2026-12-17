import { describe, expect, it } from 'vitest'
import { CHAVES, ROTULOS, aplicarFiltro, atalhoDoPeriodo, periodoDoAtalho, rotuloValor, semChaves } from './useFiltros'
import { FAIXAS, GRUPOS_DO_PONTO, PERIODOS } from './useOpcoes'
import { nomeProprio } from '../util/formato'

describe('useFiltros', () => {
  it('toda chave tem rotulo e corresponde ao contrato da API', () => {
    for (const k of CHAVES) expect(ROTULOS[k]).toBeTruthy()
    expect(CHAVES).toContain('safra')
    expect(CHAVES).toContain('faixaIdade')
  })
})

describe('aplicarFiltro', () => {
  const p = (q: string) => new URLSearchParams(q)

  it('trocar: clique em barra deixa so o valor clicado e preserva as outras chaves', () => {
    const r = aplicarFiltro(p('cluster=A&cluster=B&uf=SP'), 'cluster', 'C')
    expect(r.getAll('cluster')).toEqual(['C'])
    expect(r.getAll('uf')).toEqual(['SP'])
  })

  it('trocar: clicar de novo num valor escolhido tira so ele', () => {
    expect(aplicarFiltro(p('cluster=A&cluster=B'), 'cluster', 'A').getAll('cluster')).toEqual(['B'])
    expect(aplicarFiltro(p('cluster=A'), 'cluster', 'A').has('cluster')).toBe(false)
  })

  it('somar: a caixa de escolha multipla liga e desliga sem perder os outros valores', () => {
    const r = aplicarFiltro(p('cluster=A'), 'cluster', 'B', 'somar')
    expect(r.getAll('cluster')).toEqual(['A', 'B'])
    expect(aplicarFiltro(r, 'cluster', 'A', 'somar').getAll('cluster')).toEqual(['B'])
  })

  it('fixar: deixa so o valor, mesmo ja escolhido', () => {
    expect(aplicarFiltro(p('safra=2025&safra=2026'), 'safra', '2025', 'fixar').getAll('safra')).toEqual(['2025'])
  })

  it('nao altera os parametros recebidos', () => {
    const original = p('cluster=A')
    aplicarFiltro(original, 'cluster', 'B', 'somar')
    expect(original.toString()).toBe('cluster=A')
  })
})

describe('chaves do ponto', () => {
  it('semChaves tira grupo e periodo ao sair do ponto e preserva os outros filtros, inclusive repetidos', () => {
    expect(semChaves('cluster=A&cluster=B&grupo=FORA&periodo=12m&safra=2026')).toBe('cluster=A&cluster=B&safra=2026')
    expect(semChaves('grupo=FORA')).toBe('')
  })

  it('todo valor fixo que vira chip tem nome legivel, e valor desconhecido aparece como veio', () => {
    for (const g of Object.values(GRUPOS_DO_PONTO).flat()) expect(rotuloValor('grupo', g)).not.toBe(g)
    for (const p of PERIODOS) expect(rotuloValor('periodo', p)).not.toBe(p)
    for (const f of FAIXAS) expect(rotuloValor('faixaIdade', f)).not.toBe(f)
    expect(rotuloValor('tipoMaterial', 'HGU XPTO')).toBe('HGU XPTO')
    expect(rotuloValor('cluster', '(RJ) RIO DE JANEIRO')).toBe('Rio de Janeiro')
  })
})

describe('nome proprio', () => {
  it('tira a UF do cluster, poe acento conhecido e deixa sigla como veio', () => {
    expect(nomeProprio('(SP) SAO PAULO CAPITAL')).toBe('São Paulo capital')
    expect(nomeProprio('(MG) UBERLÂNDIA')).toBe('Uberlândia')
    expect(nomeProprio('CORREIOS PAP')).toBe('Correios PAP')
    expect(nomeProprio('RL')).toBe('RL')
    expect(nomeProprio('CSS')).toBe('CSS')
    expect(nomeProprio('EU ENTREGO')).toBe('Eu Entrego')
    expect(nomeProprio('TOTAL EXPRESS')).toBe('Total Express')
  })
})

describe('periodo da desconexao', () => {
  it('atalhos contam para tras a partir do mes de Dados ate', () => {
    expect(periodoDoAtalho('mes', '2026-11-30')).toEqual({ de: '2026-11', ate: '2026-11' })
    expect(periodoDoAtalho('3m', '2026-11-30')).toEqual({ de: '2026-09', ate: '2026-11' })
    expect(periodoDoAtalho('12m', '2026-11-30')).toEqual({ de: '2025-12', ate: '2026-11' })
    expect(periodoDoAtalho('ano', '2026-11-30')).toEqual({ de: '2026-01', ate: '2026-11' })
    expect(periodoDoAtalho('3m', '2026-01-31')).toEqual({ de: '2025-11', ate: '2026-01' })
    expect(periodoDoAtalho('tudo', '2026-11-30')).toEqual({})
  })

  it('reconhece o atalho do periodo da URL', () => {
    expect(atalhoDoPeriodo(undefined, undefined, '2026-11-30')).toBe('tudo')
    expect(atalhoDoPeriodo('2026-09', '2026-11', '2026-11-30')).toBe('3m')
    expect(atalhoDoPeriodo('2026-02', '2026-11', '2026-11-30')).toBeNull()
  })

  it('mostra o mes como MM/AAAA no chip', () => {
    expect(rotuloValor('de', '2026-09')).toBe('09/2026')
  })
})
