import "../painel/painel.css";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, BellRing, Check, Info, X } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";
import { api } from "../api";
import { Esqueleto } from "../componentes/Carregando";
import { Faixa } from "../componentes/Faixa";
import { Problemas } from "../componentes/Problemas";
import { Fichas } from "../painel/Filtros";
import { pct } from "../painel/formato";
import { SeloFarol } from "../painel/Graficos";
import type { Aviso } from "../tipos";

const TIPOS: Record<string, string> = {
  pendencia: "Pendência",
  decisao: "Decisão parada",
  status: "Status do mês",
  g3: "Gatilho do G3",
  marco: "Marco contratual",
  aceite: "Aceite parado",
  risco: "Riscos altos",
  reserva: "Reserva",
};
const CURTO: Record<string, string> = {
  linha_de_base: "Linha de base",
  status_do_mes: "Status do mês",
  ciclo_g3: "Ciclo G3",
  pendencias: "Pendências",
  varredura: "Varredura",
  riscos: "Riscos",
  marcos: "Marcos",
  papeis: "Alçada",
};

/** O que pede ação agora em todo o portfólio — e quem está seguindo o método. Tudo sai do que está
 * registrado; nada se digita aqui. */
export default function TelaAvisos() {
  const q = useQuery({ queryKey: ["avisos"], queryFn: api.avisos });
  const [gravidade, setGravidade] = useState<string[]>([]);
  const [tipos, setTipos] = useState<string[]>([]);
  const r = q.data;
  const filtrados: Aviso[] = (r?.avisos ?? []).filter((a) => (!gravidade.length || gravidade.includes(a.gravidade)) && (!tipos.length || tipos.includes(a.tipo)));
  const presentes = [...new Set((r?.avisos ?? []).map((a) => a.tipo))];

  return (
    <div className="pagina">
      <Faixa
        sobrescrito="Avisos"
        icone={BellRing}
        titulo="O que pede ação agora"
        tese="Pendências vencendo, decisões paradas, status atrasado, gatilhos do G3, marcos contratuais, riscos sem resposta e reserva à frente do avanço — de todo o portfólio, tirados do que está registrado."
      />
      <div className="pagina-corpo pagina-larga sobe">
        {q.isPending ? (
          <div className="aviso">
            <Esqueleto rotulo="Juntando os avisos" linhas={6} />
          </div>
        ) : q.isError || !r ? (
          <Problemas titulo={`Os avisos não abriram: ${q.error?.message ?? ""}`} itens={[]} />
        ) : (
          <>
            <section className="filtros-painel" aria-label="Filtros dos avisos">
              <Fichas
                rotulo="Gravidade"
                opcoes={[
                  { valor: "vermelho", rotulo: "Crítico" },
                  { valor: "amarelo", rotulo: "Atenção" },
                ]}
                marcados={gravidade}
                aoMudar={setGravidade}
              />
              <Fichas rotulo="Tipo" opcoes={presentes.map((t) => ({ valor: t, rotulo: TIPOS[t] ?? t }))} marcados={tipos} aoMudar={setTipos} />
            </section>

            <section className="avisos-lista" aria-label="Avisos">
              <p className="lista-meta" role="status">
                {filtrados.length} aviso{filtrados.length === 1 ? "" : "s"} · {r.avisos.filter((a) => a.gravidade === "vermelho").length} crítico
                {r.avisos.filter((a) => a.gravidade === "vermelho").length === 1 ? "" : "s"} no portfólio
              </p>
              {filtrados.length === 0 ? (
                <p className="vazio">Nada pedindo ação com esses filtros.</p>
              ) : (
                <ul>
                  {filtrados.map((a, i) => (
                    <li key={`${a.projeto}-${a.tipo}-${i}`} className={`aviso-item aviso-${a.gravidade}`}>
                      <SeloFarol farol={a.gravidade} />
                      <div className="aviso-corpo">
                        <p className="aviso-titulo">
                          <strong>{a.titulo}</strong>
                          <span className="lista-meta">
                            {" "}
                            · {a.projeto_nome} · {TIPOS[a.tipo] ?? a.tipo}
                          </span>
                        </p>
                        <p className="aviso-detalhe">{a.detalhe}</p>
                      </div>
                      <Link to={a.link} className="botao-texto">
                        Abrir <ArrowRight size={15} aria-hidden="true" />
                      </Link>
                    </li>
                  ))}
                </ul>
              )}
            </section>

            <section className="conformidade" aria-label="Conformidade do portfólio">
              <h2>Conformidade com o método</h2>
              <p className="lista-meta">
                Quem está seguindo o ciclo: base registrada, status medido no mês, ciclo de controle na cadência ({r.cadencia_dias} dias), pendências em dia,
                acervo varrido, riscos reavaliados, marcos, alçada formalizada (patrocinador registrado). Passe o mouse ou foque a célula para a nota.
              </p>
              <div className="tabela-rolagem">
                <table className="tabela tabela-compacta tabela-conformidade">
                  <thead>
                    <tr>
                      <th scope="col">Projeto</th>
                      {Object.keys(r.criterios).map((k) => (
                        <th key={k} scope="col" title={r.criterios[k]}>
                          {CURTO[k] ?? k}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {r.conformidade.map((p) => (
                      <tr key={p.slug}>
                        <th scope="row">
                          <Link to={`/painel?foco=${p.slug}`}>{p.nome}</Link>
                        </th>
                        {Object.keys(r.criterios).map((k) => {
                          const c = p.criterios[k];
                          return (
                            <td key={k} title={c.nota} tabIndex={0} className={c.ok ? "conf-ok" : "conf-falta"}>
                              {c.ok ? <Check size={15} aria-hidden="true" /> : <X size={15} aria-hidden="true" />}
                              <span className="conf-nota">{c.ok ? "sim" : "não"}</span>
                              <span className="sr-only">: {c.nota}</span>
                            </td>
                          );
                        })}
                      </tr>
                    ))}
                  </tbody>
                  <tfoot>
                    <tr>
                      <th scope="row">Portfólio</th>
                      {Object.keys(r.criterios).map((k) => (
                        <td key={k} className="conf-total">
                          {r.resumo[k] === null ? "—" : pct(r.resumo[k])}
                        </td>
                      ))}
                    </tr>
                  </tfoot>
                </table>
              </div>
              <p className="painel-rodape">
                <Info size={15} aria-hidden="true" />
                <span>
                  A cadência é mensal por padrão: a calibração de cada projeto mora no G1, e o motor ainda não a lê. Teams ou Slack (F7) vão ler
                  estes mesmos avisos.
                </span>
              </p>
            </section>
          </>
        )}
      </div>
    </div>
  );
}
