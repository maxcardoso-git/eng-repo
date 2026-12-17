import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { api, type Administracao as Dados } from '../../api/client'
import { Cabecalho } from '../../components/Cabecalho'
import { Carregando, Erro } from '../../components/Estados'
import { useBase } from '../../contexto/Base'
import { useDados } from '../../hooks/useDados'
import { fmtDia, fmtInt } from '../../util/formato'

const plural = (n: number, um: string, varios: string) => `${fmtInt(n)} ${n === 1 ? um : varios}`
const diaMes = (iso: string | null) => (iso ? fmtDia(iso).slice(0, 5) : '')

/**
 * Administracao (docs/15, secao 3.3): seis blocos, cada um com a linha de situacao e o atalho para a tela.
 * Chega-se pelo circulo do usuario; nao aparece no menu principal.
 */
export function Administracao() {
  const { estado } = useBase()
  const { dados: d, erro } = useDados<Dados>(() => api.administracao(), `${estado?.dataCorte}|${estado?.ultimaCargaEm}`)

  return (
    <>
      <Cabecalho sobre="Administração" titulo="O que mantém o portal em dia"
                 texto="Carga da base, regras, destinos simulados e cobertura dos dados. Chega-se aqui pelo círculo do usuário, no canto de qualquer tela." />
      {erro && <Erro mensagem={erro} />}
      {!d && !erro && <Carregando linhas={6} rotulo="Lendo a situação do portal" />}
      {d && (
        <div className="adm-blocos">
          <Bloco n={1} titulo="Carregar base" escuro para="/administracao/carregar" atalho="Carregar"
                 texto="Envia os quatro arquivos, confere o layout e mostra o relatório de qualidade.">
            {d.ultimaCarga ? <>Última carga: <b>dados até {fmtDia(d.ultimaCarga.dadosAte)}</b></> : <>Nenhuma base carregada</>}
          </Bloco>
          <Bloco n={2} titulo="Cargas da base" para="/administracao/cargas" atalho="Abrir"
                 texto="Cada carga guardada com a sua data. É o que permite medir as ações e ver a evolução.">
            {d.cargas.quantas === 0 ? <>Nenhuma carga guardada</>
              : d.cargas.quantas === 1 ? <><b>1 carga</b>, dados até {fmtDia(d.cargas.ate)}</>
              : <><b>{plural(d.cargas.quantas, 'carga', 'cargas')}</b>, de {d.cargas.de?.slice(0, 4) === d.cargas.ate?.slice(0, 4)
                  ? diaMes(d.cargas.de) : fmtDia(d.cargas.de)} a {fmtDia(d.cargas.ate)}</>}
          </Bloco>
          <Bloco n={3} titulo="Regras e parâmetros" para="/administracao/regras" atalho="Abrir"
                 texto="As regras por trás de cada gatilho, com efeito antes de salvar e histórico.">
            <b>{plural(d.regras.regras, 'regra', 'regras')}</b> · {plural(d.regras.preliminares, 'preliminar', 'preliminares')} · {fmtInt(d.regras.aguardam)} {d.regras.aguardam === 1 ? 'aguarda' : 'aguardam'} a Vivo
          </Bloco>
          <Bloco n={4} titulo="Destinos (simulado)" para="/administracao/destinos" atalho="Abrir"
                 texto="A caixa de entrada de Aura, Torre, SAP, motor e gestão de parceiros.">
            {d.destinos.aguardando === 0 ? <>Nenhuma tarefa aguardando baixa</>
              : <><b>{plural(d.destinos.aguardando, 'tarefa', 'tarefas')}</b> {d.destinos.aguardando === 1 ? 'recebida, aguardando baixa' : 'recebidas, aguardando baixa'}</>}
          </Bloco>
          <Bloco n={5} titulo="Cobertura dos dados" para="/administracao/cobertura" atalho="Abrir"
                 texto="Para cada situação, os campos que a análise usa e quanto veio preenchido.">
            {d.cobertura.aguardando === 0 ? <>Todas as {fmtInt(d.cobertura.situacoes)} situações com os campos de que precisam</>
              : <><b>{plural(d.cobertura.aguardando, 'situação', 'situações')}</b> {d.cobertura.aguardando === 1 ? 'aguarda' : 'aguardam'} definição da Vivo</>}
          </Bloco>
          <Bloco n={6} titulo="Apagar a base" para="/administracao/apagar" atalho="Apagar" tracejado
                 texto={d.tipo === 'REAL' ? 'Apaga só as cargas, ou tudo, inclusive as ações. Pede confirmação.'
                   : 'Apaga só as cargas fictícias, ou tudo, inclusive as ações. Pede confirmação.'}>
            {d.tipo === 'FICTICIA' ? <>Para trocar a base fictícia pela real</> : d.tipo === 'REAL' ? <>Base da Vivo carregada</> : <>Nenhuma base carregada</>}
          </Bloco>
        </div>
      )}
      <ul className="adm-notas">
        <li>Acesso: hoje há um usuário só. Perfis de acesso, para separar quem consulta de quem muda regra, não fazem parte desta versão.</li>
        <li>Nas outras telas, a marca "preliminar" ao lado de um número leva direto à regra correspondente.</li>
      </ul>
    </>
  )
}

function Bloco({ n, titulo, texto, para, atalho, escuro, tracejado, children }:
  { n: number; titulo: string; texto: string; para: string; atalho: string; escuro?: boolean; tracejado?: boolean; children: ReactNode }) {
  return (
    <article className={`adm-bloco${escuro ? ' escuro' : ''}${tracejado ? ' tracejado' : ''}`}>
      <span className="adm-n">{n}</span>
      <h2><Link to={para}>{titulo}</Link></h2>
      <p>{texto}</p>
      <div className="adm-pe">
        <span>{children}</span>
        <Link to={para} aria-label={`${atalho}: ${titulo}`}>{atalho} <i aria-hidden="true">→</i></Link>
      </div>
    </article>
  )
}
