import { useEffect, useState } from 'react'

/**
 * Carrega uma resposta da API e refaz quando `chave` muda (em geral a query da URL e o identificador da tela).
 * Resposta antiga que chega depois de uma nova e descartada.
 */
export function useDados<T>(buscar: () => Promise<T>, chave: string) {
  const [dados, setDados] = useState<T | null>(null)
  const [erro, setErro] = useState<string | null>(null)
  const [carregando, setCarregando] = useState(true)

  useEffect(() => {
    let vivo = true
    setCarregando(true); setErro(null)
    buscar()
      .then(d => { if (vivo) setDados(d) })
      .catch((e: unknown) => { if (vivo) { setErro(e instanceof Error ? e.message : String(e)); setDados(null) } })
      .finally(() => { if (vivo) setCarregando(false) })
    return () => { vivo = false }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [chave])

  return { dados, erro, carregando }
}
