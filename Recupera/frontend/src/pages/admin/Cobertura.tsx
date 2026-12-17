import { useEffect, useState } from 'react'
import { api, type CampoCobertura, type DetalheCampo, type PontoCobertura } from '../../api/client'
import { useBase } from '../../contexto/Base'
import { Cabecalho } from '../../components/Cabecalho'
import { Carregando, Erro, Origem, SemBase } from '../../components/Estados'
import { Janela } from '../../components/Janela'
import { Medidor } from '../../components/Medidor'
import { FRENTES } from '../../components/Shell'
import { fmtInt, fmtPct } from '../../util/formato'

import { msg, TrilhaAdmin } from './comum'

const SITUACAO: Record<PontoCobertura['situacao'], string> = {
  COMPLETO: 'Completo',
  PARCIAL: 'Parcial',
  NAO_ESTA_NA_BASE: 'Não está na base recebida',
  AGUARDA_VIVO: 'Aguarda definição da Vivo',
}

/**
 * Cobertura dos dados (docs/12 T16; docs/15, secao 3.3), em Administracao. Para cada situacao, com o nome da secao 6, os
 * campos de origem que ela usa e quanto deles veio preenchido. Situacao que depende de informacao da Vivo (a classificacao
 * dos parceiros) aparece como "aguarda definicao da Vivo". Clique no campo abre os valores distintos e os textos fora do
 * de-para. E a tela de diagnostico da base real.
 */
export function Cobertura() {
  const { estado } = useBase()
  const [dados, setDados] = useState<{ pontos: PontoCobertura[]; arquivosCarregados: string[]; fonte: string } | null>(null)
  const [erro, setErro] = useState<string | null>(null)
  const [campo, setCampo] = useState<CampoCobertura | null>(null)

  useEffect(() => {
    let vivo = true
    setErro(null)
    api.cobertura().then(d => { if (vivo) setDados(d) }).catch(e => { if (vivo) setErro(msg(e)) })
    return () => { vivo = false }
  }, [estado?.ultimaCargaEm])

  if (estado?.vazia) return <SemBase />
  if (erro) return <Erro mensagem={erro} />
  if (!dados) return <Carregando linhas={8} rotulo="Carregando a cobertura" />

  const conta = (s: PontoCobertura['situacao']) => dados.pontos.filter(p => p.situacao === s).length

  return (
    <>
      <Cabecalho trilha={<TrilhaAdmin tela="Cobertura dos dados" />} titulo="O que cada situação encontra na base"
                 texto="Para cada situação, os campos de origem que ela usa e quanto deles veio preenchido. Quando a base real se comportar diferente da fictícia, é aqui que aparece qual campo explica." />

      <dl className="cob-resumo">
        {(['COMPLETO', 'PARCIAL', 'NAO_ESTA_NA_BASE', 'AGUARDA_VIVO'] as const).filter(s => s !== 'AGUARDA_VIVO' || conta(s) > 0).map(s => (
          <div key={s}><dt><span className={`sit sit-${s}`}>{SITUACAO[s]}</span></dt><dd>{conta(s)}</dd></div>
        ))}
      </dl>

      {FRENTES.map(f => {
        const pontos = dados.pontos.filter(p => p.frente === f.n)
        if (!pontos.length) return null
        return (
          <section key={f.n} className="cob-frente" aria-labelledby={`t-cob-${f.n}`}>
            <h2 id={`t-cob-${f.n}`}>{f.nome} <span>{pontos.length} {pontos.length === 1 ? 'situação' : 'situações'}</span></h2>
            {pontos.map(p => (
              <article key={p.numero} className="ponto">
                <div>
                  <h3>{p.nome}</h3>
                  <span className={`sit sit-${p.situacao}`}>{SITUACAO[p.situacao]}</span>
                  {p.aguarda && <p className="ponto-faltas"><b>Aguarda definição da Vivo</b>{p.aguarda.replace(/^Aguarda definição da Vivo:\s*/, '')}</p>}
                  {p.faltas.length > 0 && (
                    <p className="ponto-faltas"><b>Não está na base recebida</b>{p.faltas.join('; ')}.</p>
                  )}
                </div>
                <div className="campos">
                  {p.campos.map(c => (
                    <button key={`${c.arquivo}:${c.campo}`} className="campo-l" onClick={() => setCampo(c)}
                            aria-label={`${c.rotuloArquivo}, ${c.campo}: ${rotuloCampo(c)}. Ver valores`}>
                      <span className="campo-arq">{c.rotuloArquivo}</span>
                      <span className="campo-nome">{c.campo}</span>
                      {c.percentual != null && (c.situacao === 'PREENCHIDO' || c.situacao === 'VAZIO')
                        ? <Medidor percentual={c.percentual} rotulo={`Preenchimento de ${c.campo}`} />
                        : <span />}
                      <span className={`campo-sit${c.situacao === 'PREENCHIDO' ? '' : ' alerta'}`}>{rotuloCampo(c)}</span>
                    </button>
                  ))}
                </div>
              </article>
            ))}
          </section>
        )
      })}

      <Origem campos={['ponto_campo (campos de cada situação, doc 13)']} regra="Preenchido é valor não vazio, diferente de N/A e de NULL. Completo: todos os campos da situação preenchidos. Parcial: parte deles. Não está na base recebida: nenhum. Aguarda definição da Vivo: depende de informação que a Vivo ainda não passou."
              fonte={dados.fonte} />

      {campo && <DetalheDoCampo campo={campo} aoFechar={() => setCampo(null)} />}
    </>
  )
}

function rotuloCampo(c: CampoCobertura) {
  switch (c.situacao) {
    case 'PREENCHIDO': return `${fmtInt(c.preenchidos)} linhas`
    case 'VAZIO': return 'vazio'
    case 'AUSENTE': return 'coluna ausente'
    case 'NAO_CARREGADO': return 'arquivo não carregado'
  }
}

function DetalheDoCampo({ campo, aoFechar }: { campo: CampoCobertura; aoFechar: () => void }) {
  const [d, setD] = useState<DetalheCampo | null>(null)
  const [erro, setErro] = useState<string | null>(null)

  useEffect(() => {
    api.campo(campo.arquivo, campo.campo).then(setD).catch(e => setErro(msg(e)))
  }, [campo])

  const fora = d?.valores?.filter(v => v.noDePara === false).length ?? 0
  const total = d?.valores?.reduce((a, v) => a + v.linhas, 0) ?? 0

  return (
    <Janela gaveta titulo={<span className="mono" style={{ fontSize: 18 }}>{campo.campo}</span>} sub={campo.rotuloArquivo} aoFechar={aoFechar}>
      {erro && <Erro mensagem={erro} />}
      {!d && !erro && <Carregando linhas={6} />}
      {d && (
        <>
          <div className="contagens" style={{ columns: 1 }}>
            {d.total != null && <div><span>Linhas no arquivo</span><b>{fmtInt(d.total)}</b></div>}
            {d.preenchidos != null && <div><span>Preenchidas</span><b>{fmtInt(d.preenchidos)} · {fmtPct(d.total ? (d.preenchidos / d.total) * 100 : 0)}</b></div>}
            {d.distintos != null && <div><span>Valores distintos</span><b>{fmtInt(d.distintos)}</b></div>}
            {d.dePara && <div><span>De-para</span><b className="mono">{d.dePara}</b></div>}
          </div>
          {d.nota && <div className="aviso aviso-g" style={{ marginTop: 18 }}>{d.nota}</div>}
          {d.valores && d.valores.length > 0 && (
            <div className="valores" style={{ marginTop: 22 }}>
              <h3>Valores encontrados</h3>
              {d.dePara && (
                <p className="sub">{fora === 0 ? 'Todos os textos estão no de-para.' : `${fora} ${fora === 1 ? 'texto não está' : 'textos não estão'} no de-para e contam como fora de catálogo.`}</p>
              )}
              <div style={{ marginTop: 10, borderTop: 'var(--regra)' }}>
                {d.valores.map((v, i) => (
                  <div key={i} className="valor">
                    <span className="valor-t">{v.valor ?? <em>sem valor</em>}{v.noDePara === false && <span className="fora">fora do de-para</span>}</span>
                    <span className="n">{fmtInt(v.linhas)}</span>
                    <span className="n" style={{ color: 'var(--g600)' }}>{fmtPct(total ? (v.linhas / total) * 100 : 0)}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </>
      )}
    </Janela>
  )
}
