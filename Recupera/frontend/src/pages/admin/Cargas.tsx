import { Link } from 'react-router-dom'
import { api, type CargaBase } from '../../api/client'
import { Cabecalho } from '../../components/Cabecalho'
import { Carregando, Erro } from '../../components/Estados'
import { useBase } from '../../contexto/Base'
import { useDados } from '../../hooks/useDados'
import { fmtData, fmtDia, fmtInt, juntar } from '../../util/formato'
import { Num, TrilhaAdmin } from './comum'

/**
 * Cargas da base (docs/15, secao 7): cada carga guardada com a sua data. A tela sempre mostra a ultima; as anteriores
 * ficam para a evolucao e para medir as acoes. Da carga guardam-se, por ordem, a situacao de coleta, a fase, o
 * comportamento e os gatilhos em que a ordem estava.
 */
export function Cargas() {
  const { estado } = useBase()
  const { dados: cargas, erro } = useDados<CargaBase[]>(() => api.cargasBase(), `${estado?.dataCorte}|${estado?.ultimaCargaEm}`)

  return (
    <>
      <Cabecalho trilha={<TrilhaAdmin tela="Cargas da base" />} titulo="Cada carga, com a sua data"
                 texto="A tela sempre mostra a última carga. As anteriores ficam guardadas: é com elas que se vê a evolução e se medem as ações registradas.">
        <Link className="btn" to="/administracao/carregar">Carregar base</Link>
      </Cabecalho>
      {erro && <Erro mensagem={erro} />}
      {!cargas && !erro && <Carregando linhas={5} rotulo="Lendo as cargas" />}
      {cargas && cargas.length === 0 && (
        <div className="aviso aviso-g" style={{ marginTop: 28 }}>Nenhuma carga guardada. <Link className="lnk" to="/administracao/carregar">Carregar uma base</Link>.</div>
      )}
      {cargas && cargas.length > 0 && (
        <section className="secao">
          <div className="tabela-rolo">
            <table className="t">
              <thead>
                <tr>
                  <th>Dados até</th><th>Tipo</th><th className="n">Ordens na base</th><th className="n">Em aberto</th><th className="n">Coletadas</th>
                  <th className="n">Ações medidas</th><th>Enviada</th><th>Arquivos</th>
                </tr>
              </thead>
              <tbody>
                {cargas.map((c, i) => (
                  <tr key={c.id} className={i === 0 ? 'linha-atual' : ''}>
                    <td className="mono"><b>{fmtDia(c.dadosAte)}</b>{i === 0 && <span className="etiqueta etiqueta-g" style={{ marginLeft: 10 }}>Em uso</span>}
                      {!c.completa && <span className="etiqueta etiqueta-prel" style={{ marginLeft: 10 }}>Incompleta</span>}
                      {c.avisoData && <><br /><span className="nota-cel">{c.avisoData}</span></>}</td>
                    <td>{c.tipo === 'FICTICIA' ? 'Fictícia' : 'Vivo'}</td>
                    <Num v={c.ordens} /><Num v={c.emAberto} /><Num v={c.coletadas} /><Num v={c.acoesMedidas} />
                    <td className="nota-cel">{fmtData(c.atualizadaEm ?? c.enviadaEm)}{c.usuario ? `, ${c.usuario}` : ''}</td>
                    <td className="nota-cel">{c.completa ? 'os quatro' : `${fmtInt(4 - c.faltam.length)} de 4, ${c.faltam.length === 1 ? 'falta' : 'faltam'} ${juntar(c.faltam)}`}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="nota" style={{ marginTop: 12 }}>
            Ações medidas: ações registradas antes da data da carga, cujas ordens foram procuradas nela. Uma carga com a mesma data de
            outra substitui a anterior; uma data anterior à última é recusada.
          </p>
        </section>
      )}
    </>
  )
}
