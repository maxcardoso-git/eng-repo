import { describe, expect, it } from 'vitest'
import { faixas } from './formato'

describe('faixas', () => {
  it('le os limites superiores e fecha com a faixa aberta', () => {
    expect(faixas('3,9')).toBe('0 a 3, 4 a 9, 10 ou mais')
    expect(faixas('3, 9, 30', 'dias')).toBe('0 a 3, 4 a 9, 10 a 30, 31 ou mais dias')
  })
  it('devolve o texto como veio quando nao sao limites inteiros', () => {
    expect(faixas('')).toBe('')
    expect(faixas('3,x')).toBe('3,x')
    expect(faixas('2.5')).toBe('2.5')
  })
})
