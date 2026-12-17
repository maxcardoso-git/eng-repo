import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../../api/client'
import { Cabecalho } from '../../components/Cabecalho'
import { Carregando, Erro } from '../../components/Estados'
import { Janela } from '../../components/Janela'
import { useBase } from '../../contexto/Base'
import { fmtInt } from '../../util/formato'
import { msg, TrilhaAdmin } from './comum'

type Escopo = 'CARGAS' | 'TUDO'

const ROTULO_CONTAGEM: Record<string, string> = {
  ordens: 'Ordens', tentativas: 'Tentativas de visita', eventos: 'Eventos', contatosAura: 'Contatos da Aura',
  ocorrenciasCerca: 'Ocorrências da cerca', cargas: 'Cargas guardadas', arquivos: 'Arquivos carregados', lotes: 'Ações registradas',
  integracoes: 'Envios simulados',
}
const DA_BASE = ['ordens', 'tentativas', 'eventos', 'contatosAura', 'ocorrenciasCerca', 'cargas', 'arquivos']
const DAS_ACOES = ['lotes', 'integracoes']

/**
 * Apagar a base (docs/15, secao 7): so as cargas (as acoes registradas ficam e continuam sendo medidas nas cargas
 * seguintes) ou tudo, inclusive as acoes. E o caminho para trocar a base ficticia pela real. Antes de apagar acoes,
 * oferece a exportacao. Confirmacao digitando APAGAR; a limpeza fica registrada.
 */
export function Apagar() {
  const { estado, recarregar } = useBase()
  const [previa, setPrevia] = useState<{ tipo: string; contagens: Record<string, number> } | null>(null)
  const [erro, setErro] = useState<string | null>(null)
  const [escopo, setEscopo] = useState<Escopo | null>(null)
  const [aviso, setAviso] = useState<string | null>(null)
  const [versao, setVersao] = useState(0)

  useEffect(() => { api.previaApagar().then(setPrevia).catch(e => setErro(msg(e))) }, [versao])

  const ficticia = estado?.tipo === 'FICTICIA'
  const ocupado = estado?.tarefa?.situacao === 'EM_ANDAMENTO'
  const c = previa?.contagens ?? {}
  const vazia = !c.ordens && !c.cargas && !c.lotes

  return (
    <>
      <Cabecalho trilha={<TrilhaAdmin tela="Apagar a base" />} titulo="Apagar a base"
                 texto="Para trocar a base fictícia pela real, ou começar de novo. Ficam sempre os usuários, as regras e parâmetros, o histórico de alterações e os de-para informados pela Vivo." />
      {aviso && <div className="aviso aviso-g" role="status" style={{ marginTop: 24 }}>{aviso}</div>}
      {erro && <Erro mensagem={erro} />}
      {!previa && !erro && <Carregando linhas={4} rotulo="Contando o que existe" />}
      {previa && vazia && !aviso && <div className="aviso aviso-g" style={{ marginTop: 28 }}>Não há base nem ação registrada para apagar.</div>}
      {previa && !vazia && (
        <div className="apagar-ops">
          <article className="apagar-op">
            <h2>{ficticia ? 'Apagar só as cargas fictícias' : 'Apagar só as cargas'}</h2>
            <p>Apaga {c.cargas === 1 ? 'a carga guardada' : `as ${fmtInt(c.cargas)} cargas guardadas`}, com ordens, eventos, contatos e ocorrências.{' '}
              {c.lotes > 0
                ? <>{c.lotes === 1 ? 'A ação registrada fica' : `As ${fmtInt(c.lotes)} ações registradas ficam`} e volta{c.lotes === 1 ? '' : 'm'} a ser
                  medida{c.lotes === 1 ? '' : 's'} a partir da próxima carga: as ordens que não estiverem nela contam como não encontradas.</>
                : <>As ações registradas, quando houver, ficam e voltam a ser medidas a partir da próxima carga.</>}</p>
            <Contagens contagens={c} chaves={DA_BASE} />
            <button className="btn btn-perigo" onClick={() => setEscopo('CARGAS')} disabled={ocupado || !c.cargas}>
              {ficticia ? 'Apagar só as cargas fictícias' : 'Apagar só as cargas'}
            </button>
          </article>
          <article className="apagar-op">
            <h2>Apagar tudo, inclusive ações registradas</h2>
            <p>Apaga as cargas e também as ações registradas, os envios simulados e as tarefas dos destinos. Exporte as ações antes, se for
              preciso guardar o registro.</p>
            <Contagens contagens={c} chaves={[...DA_BASE, ...DAS_ACOES]} />
            <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
              <button className="btn btn-perigo" onClick={() => setEscopo('TUDO')} disabled={ocupado}>Apagar tudo</button>
              {c.lotes > 0 && <a className="btn btn-o" href={api.lotesCsvUrl}>Exportar as ações (CSV)</a>}
            </div>
          </article>
        </div>
      )}
      {ocupado && <p className="nota" style={{ marginTop: 16 }}>Há uma carga ou recálculo em andamento. Aguarde terminar para apagar.</p>}
      <p className="nota" style={{ marginTop: 24 }}>Depois de apagar, <Link className="lnk" to="/administracao/carregar">carregue a nova base</Link>.
        Fictícia e real não se misturam: com cargas de um tipo, o envio do outro é recusado.</p>

      {escopo && previa && (
        <Confirmar escopo={escopo} ficticia={ficticia} contagens={c} aoFechar={() => setEscopo(null)}
                   aoApagar={async r => {
                     setEscopo(null)
                     await recarregar()
                     setVersao(v => v + 1)
                     setAviso(escopo === 'TUDO'
                       ? `Tudo apagado: ${fmtInt(r.ordens)} ordens, ${fmtInt(r.cargas)} cargas e ${fmtInt(r.lotes)} ações registradas. A limpeza ficou registrada com usuário, data e contagens.`
                       : `Cargas apagadas: ${fmtInt(r.ordens)} ordens em ${fmtInt(r.cargas)} cargas. As ações registradas continuam. A limpeza ficou registrada com usuário, data e contagens.`)
                   }} />
      )}
    </>
  )
}

function Contagens({ contagens, chaves }: { contagens: Record<string, number>; chaves: string[] }) {
  return (
    <div className="contagens">
      {chaves.map(k => <div key={k}><span>{ROTULO_CONTAGEM[k] ?? k}</span><b>{fmtInt(contagens[k] ?? 0)}</b></div>)}
    </div>
  )
}

function Confirmar({ escopo, ficticia, contagens, aoFechar, aoApagar }:
  { escopo: Escopo; ficticia: boolean; contagens: Record<string, number>; aoFechar: () => void; aoApagar: (r: Record<string, number>) => void }) {
  const [texto, setTexto] = useState('')
  const [erro, setErro] = useState<string | null>(null)
  const [indo, setIndo] = useState(false)
  const titulo = escopo === 'TUDO' ? 'Apagar tudo, inclusive ações registradas' : ficticia ? 'Apagar só as cargas fictícias' : 'Apagar só as cargas'

  const confirmar = async () => {
    setIndo(true); setErro(null)
    try {
      const r = await api.apagar(escopo)
      aoApagar(r.apagado ?? {})
    } catch (e) {
      setErro(`${msg(e)} Nada foi apagado.`)
      setIndo(false)
    }
  }

  return (
    <Janela titulo={titulo} sub="Isto não pode ser desfeito." aoFechar={aoFechar}
            pe={<>
              <button className="btn btn-o" onClick={aoFechar}>Cancelar</button>
              <button className="btn btn-perigo" onClick={confirmar} disabled={texto !== 'APAGAR' || indo}>{indo ? 'Apagando' : titulo}</button>
            </>}>
      <p className="sub" style={{ marginTop: 0, marginBottom: 12 }}>Será apagado:</p>
      <Contagens contagens={contagens} chaves={escopo === 'TUDO' ? [...DA_BASE, ...DAS_ACOES] : DA_BASE} />
      {escopo === 'TUDO' && (contagens.lotes ?? 0) > 0 && (
        <div className="aviso aviso-g" style={{ marginTop: 18 }}>
          As ações registradas somem junto. <a className="lnk" href={api.lotesCsvUrl}>Exportar as {fmtInt(contagens.lotes)} ações (CSV)</a>
        </div>
      )}
      <div className="campo confirmar" style={{ marginTop: 20, marginBottom: 0 }}>
        <label htmlFor="confirmar-apagar">Para confirmar, digite APAGAR</label>
        <input id="confirmar-apagar" autoFocus value={texto} onChange={e => setTexto(e.target.value.toUpperCase())} autoComplete="off" spellCheck={false}
               onKeyDown={e => { if (e.key === 'Enter' && texto === 'APAGAR' && !indo) confirmar() }} />
      </div>
      {erro && <div className="aviso" role="alert" style={{ marginTop: 16 }}>{erro}</div>}
    </Janela>
  )
}
