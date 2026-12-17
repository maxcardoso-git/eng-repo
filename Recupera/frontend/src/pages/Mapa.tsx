import { Link } from 'react-router-dom'
import { Cabecalho } from '../components/Cabecalho'

/**
 * Mapa do portal (docs/15, secao 3.4): as telas e o fluxo de navegacao, como pagina do proprio portal, para mudar junto com
 * ele. Os links levam a cada tela.
 */
const GRUPOS: { titulo: string; telas: { nome: string; para: string; texto: string }[] }[] = [
  { titulo: 'Menu principal', telas: [
    { nome: 'Visão geral', para: '/', texto: 'O que está em aberto, por fase e por quadro, e o que pede ação agora. Resumo da carga.' },
    { nome: 'Auditoria das comunicações', para: '/f1', texto: 'Por onde as ordens passaram e se o contato chegou antes da visita. Gatilhos e indicadores da frente 1.' },
    { nome: 'Clusterização', para: '/f2', texto: 'Como o cliente se comportou na primeira tentativa e o que funcionou depois. Parceiros e indicadores da frente 2.' },
    { nome: 'Funeral das ordens', para: '/f3', texto: 'Fases, baixa definitiva e o que cada ordem comprova. Gatilhos e indicadores da frente 3.' },
    { nome: 'Ações registradas', para: '/acoes', texto: 'O que foi enviado e o que aconteceu depois, piloto contra controle, a cada carga.' },
  ] },
  { titulo: 'Telas compartilhadas', telas: [
    { nome: 'Lista de ordens', para: '/ordens', texto: 'Abre de qualquer número clicado, com o recorte na URL e os filtros da barra.' },
    { nome: 'Ordem', para: '/ordens', texto: 'Linha do tempo, leitura da ordem e o envio da ação sugerida. Também por Buscar ordem.' },
    { nome: 'Confirmar envio', para: '/situacoes', texto: 'Janela sobre o gatilho, a lista ou a ordem: o que vai, para onde, piloto e como se mede.' },
    { nome: 'Análise da situação', para: '/situacoes', texto: 'Abre pelo nome do gatilho: o padrão que os dados mostram antes da lista.' },
  ] },
  { titulo: 'Menu do usuário', telas: [
    { nome: 'Administração', para: '/administracao', texto: 'Carga da base, cargas guardadas, regras e parâmetros, cobertura e apagar.' },
    { nome: 'Destinos (simulado)', para: '/administracao/destinos', texto: 'A caixa de entrada de cada área, onde se dá baixa na tarefa recebida.' },
    { nome: 'Mapa do portal', para: '/mapa', texto: 'Esta página.' },
  ] },
]

const FLUXO = ['Tela do tema', 'Lista de ordens', 'Ordem', 'Confirmar envio', 'Destinos (simulado)', 'Ações registradas']

export function Mapa() {
  return (
    <>
      <Cabecalho sobre="Mapa do portal" titulo="As telas e como se navega"
                 texto="Todo número clicável abre a Lista de ordens com o mesmo recorte. Os filtros da barra acompanham a navegação." />
      <section className="secao">
        <h2>Fluxo</h2>
        <ol className="mapa-fluxo">{FLUXO.map(f => <li key={f}>{f}</li>)}</ol>
        <p className="nota">Do gatilho, da lista ou da ordem sai o botão de envio. Depois de confirmar, a tarefa aparece em Destinos (simulado) e a
          ação em Ações registradas, medida a cada nova carga. O botão Agente abre o painel lateral em qualquer tela.</p>
      </section>
      {GRUPOS.map(g => (
        <section key={g.titulo} className="secao">
          <h2>{g.titulo}</h2>
          <div className="mapa-grade">
            {g.telas.map(t => (
              <Link key={t.nome} to={t.para} className="mapa-tela"><b>{t.nome}</b><span>{t.texto}</span></Link>
            ))}
          </div>
        </section>
      ))}
    </>
  )
}
