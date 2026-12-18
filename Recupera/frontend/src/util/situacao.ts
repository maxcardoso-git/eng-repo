/** Endereco da analise da situacao pelo nome curto (docs/16, item 2.6): sem "ponto N" na URL visivel. */
export const SLUGS: Record<number, string> = {
  1: 'visitadas-sem-contato-antes', 2: 'email-disponivel', 3: 'sem-agendamento-sem-contato', 4: 'visitadas-antes-do-contato',
  5: 'loja-sem-devolucao', 6: 'ausente-duas-vezes', 7: 'apartamento-com-insucesso', 8: 'mesmo-parceiro-sem-sucesso',
  9: 'parceiros-fora-do-padrao', 10: 'esforco-proporcional', 11: 'abertas-no-mes', 12: 'menos-tentativas', 13: 'erro-de-despacho',
  14: 'transicao-especializado', 15: 'baixa-definitiva',
}
export const slugDe = (n: number | string) => SLUGS[Number(n)] ?? String(n)
export const numeroDe = (s: string | undefined) => {
  if (!s) return NaN
  if (/^\d+$/.test(s)) return Number(s)
  const e = Object.entries(SLUGS).find(([, v]) => v === s)
  return e ? Number(e[0]) : NaN
}
