import "../painel/painel.css";
import { useQuery } from "@tanstack/react-query";
import { Archive, ArrowDownRight, ArrowUpRight, BarChart3, ClipboardCheck, FileInput, Flag, Gauge, Landmark, MessagesSquare, PackageCheck, ShieldAlert, SlidersHorizontal, FilterX, FolderOpen, Info, Stamp, TriangleAlert } from "lucide-react";
import { useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router";
import { api } from "../api";
import { Esqueleto } from "../componentes/Carregando";
import { Faixa } from "../componentes/Faixa";
import { Problemas } from "../componentes/Problemas";
import { usePode } from "../contexto";
import { consolidar, faseDo, filtrar, inicioDoPeriodo, NOME_DA_FASE, ORDEM_DO_FAROL, seriePortfolio, type Fase, type Filtros, type Periodo, type ProjetoNoPeriodo } from "../painel/consolidar";
import { Escolha, Fichas, lista } from "../painel/Filtros";
import { FormCalibracao } from "../painel/FormCalibracao";
import { FormCicloControle } from "../painel/FormCicloControle";
import { FormEncerramento } from "../painel/FormEncerramento";
import { FormEntrega } from "../painel/FormEntrega";
import { FormImportarRiscos } from "../painel/FormImportarRiscos";
import { FormLinhaDeBase } from "../painel/FormLinhaDeBase";
import { FormMarco } from "../painel/FormMarco";
import { FormPapel } from "../painel/FormPapel";
import { FormRisco } from "../painel/FormRisco";
import { FormMedicao } from "../painel/FormMedicao";
import { dataBr, indice, mesAno, numeroCheio, pct, reais, reaisCheio } from "../painel/formato";
import { BarrasDivergentes, CartaoGrafico, FAROL, GraficoLinhas, GraficoMarcos, GraficoQuadrante, Medidor, SeloFarol, Sparkline, useRolarQuando } from "../painel/Graficos";
import type { Farol, LimiaresPainel, Painel } from "../tipos";
import { idDaRef } from "../util";

// Séries: azul, laranja, magenta — ordem validada (ΔE CVD ≥ 19 entre vizinhas, contraste ≥ 3:1).
const COR = { s1: "#006aa7", s2: "#e8622c", s3: "#c5188b" };

const CONTAGEM_DO_FAROL: Record<Farol, [string, string]> = {
  vermelho: ["crítico", "críticos"],
  amarelo: ["em atenção", "em atenção"],
  verde: ["dentro", "dentro"],
  indicativo: ["indicativo", "indicativos"],
  sem_dado: ["sem medição", "sem medição"],
};
const contagemDoFarol = (f: Farol, n: number) => CONTAGEM_DO_FAROL[f][n === 1 ? 0 : 1];

const PERIODOS: { valor: Periodo; rotulo: string }[] = [
  { valor: "tudo", rotulo: "Todo o histórico" },
  { valor: "3m", rotulo: "Últimos 3 meses" },
  { valor: "6m", rotulo: "Últimos 6 meses" },
  { valor: "12m", rotulo: "Últimos 12 meses" },
  { valor: "personalizado", rotulo: "Personalizado…" },
];


// --- filtros (uma linha, acima de tudo) ---------------------------------------------------------

// --- números do topo ----------------------------------------------------------------------------

function Delta({ atual, anterior, formatar, maiorMelhor, desde }: { atual: number | null; anterior: number | null | undefined; formatar: (v: number) => string; maiorMelhor: boolean; desde?: string }) {
  if (atual === null || anterior === null || anterior === undefined) return null;
  const d = atual - anterior;
  if (Math.abs(d) < 1e-9) return <span className="delta delta-neutro">sem mudança{desde ? ` desde ${mesAno(desde)}` : ""}</span>;
  const bom = maiorMelhor ? d > 0 : d < 0;
  const Icone = d > 0 ? ArrowUpRight : ArrowDownRight;
  return (
    <span className={`delta ${bom ? "delta-bom" : "delta-ruim"}`}>
      <Icone size={14} aria-hidden="true" />
      {d > 0 ? "+" : "−"}
      {formatar(Math.abs(d))}
      {desde ? ` desde ${mesAno(desde)}` : ""}
    </span>
  );
}

// --- detalhe do projeto em foco -----------------------------------------------------------------

function LinhaDeBaseDoProjeto({ p, podeOperar, aoRegistrar }: { p: ProjetoNoPeriodo; podeOperar: boolean; aoRegistrar: () => void }) {
  const atual = p.linha_de_base;
  const divergentes = p.medicoes.filter((m) => m.base && !m.base.confere).length;
  const semBase = p.medicoes.filter((m) => !m.base).length;
  const artefato = (ref: string) => `/projetos/${p.slug}/artefatos/${idDaRef(ref)}`;
  return (
    <section className="linha-base" aria-label="Linha de base de custo">
      <header className="linha-base-cabeca">
        <h3>
          <Landmark size={17} aria-hidden="true" /> Linha de base de custo
        </h3>
        {podeOperar && (
          <button type="button" className="botao-secundario" onClick={aoRegistrar}>
            <Landmark size={16} aria-hidden="true" />
            {atual ? `Mudar a base (versão ${atual.versao + 1})` : "Registrar a linha de base"}
          </button>
        )}
      </header>
      {atual ? (
        <dl className="linha-base-atual">
          <div>
            <dt>Versão vigente</dt>
            <dd>v{atual.versao}</dd>
          </div>
          <div>
            <dt>ONT</dt>
            <dd>{reaisCheio(atual.ont)}</dd>
          </div>
          <div>
            <dt>Contingência</dt>
            <dd>{atual.contingencia === null ? <span className="lista-meta">sem saldo registrado</span> : reaisCheio(atual.contingencia)}</dd>
          </div>
          <div>
            <dt>Vale desde</dt>
            <dd>{dataBr(atual.vigente_desde)}</dd>
          </div>
          <div>
            <dt>Documento de custos</dt>
            <dd>
              <Link to={artefato(atual.fonte)} className="mono">
                {atual.fonte}
              </Link>
            </dd>
          </div>
          <div>
            <dt>Decisão</dt>
            <dd>
              {atual.decisao ? (
                <Link to={artefato(atual.decisao)} className="mono">
                  {atual.decisao}
                </Link>
              ) : (
                <span className="lista-meta">versão inicial</span>
              )}
            </dd>
          </div>
        </dl>
      ) : (
        <p className="nota nota-alerta">
          <TriangleAlert size={16} aria-hidden="true" />
          <span>
            Sem linha de base registrada: o ONT de cada medição é o que o status declara, e nada controla a mudança dele (prumo-controle,
            Frente 2). Registre a base a partir do documento de custos aprovado.
          </span>
        </p>
      )}
      {atual && divergentes > 0 && (
        <p className="nota nota-alerta">
          <TriangleAlert size={16} aria-hidden="true" />
          <span>
            {divergentes} medição{divergentes === 1 ? "" : "ões"} com ONT diferente da base vigente na data de corte — mudança sem decisão
            registrada é achado.
          </span>
        </p>
      )}
      {atual && semBase > 0 && (
        <p className="lista-meta">
          {semBase} medição{semBase === 1 ? "" : "ões"} anterior{semBase === 1 ? "" : "es"} à linha de base: o ONT delas é o do status.
        </p>
      )}
      {p.linhas_de_base.length > 1 && (
        <details className="linha-base-historico">
          <summary>Histórico da linha de base ({p.linhas_de_base.length} versões)</summary>
          <table className="tabela tabela-compacta">
            <thead>
              <tr>
                <th scope="col">Versão</th>
                <th scope="col" className="num">
                  ONT
                </th>
                <th scope="col">Desde</th>
                <th scope="col">Documento</th>
                <th scope="col">Decisão</th>
                <th scope="col">Por quê</th>
                <th scope="col">Registrou</th>
              </tr>
            </thead>
            <tbody>
              {[...p.linhas_de_base].reverse().map((x) => (
                <tr key={x.versao}>
                  <td>v{x.versao}</td>
                  <td className="num">{reaisCheio(x.ont)}</td>
                  <td>{dataBr(x.vigente_desde)}</td>
                  <td>
                    <Link to={artefato(x.fonte)}>
                      <code className="fonte-curta">{x.fonte}</code>
                    </Link>
                  </td>
                  <td>
                    {x.decisao ? (
                      <Link to={artefato(x.decisao)}>
                        <code className="fonte-curta">{x.decisao}</code>
                      </Link>
                    ) : (
                      "—"
                    )}
                  </td>
                  <td>{x.motivo}</td>
                  <td>{x.registrado_por}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </details>
      )}
    </section>
  );
}

// Rampa sequencial de um só tom (azul), do claro ao escuro: quantidade de riscos na célula.
const RAMPA = ["#ffffff", "#dceaf5", "#b4d3ec", "#7fb2dc", "#3f88c2", "#006aa7"];

function RiscosDoProjeto({ p, podeOperar, aoReavaliar, aoUsarReserva, aoImportar }: { p: ProjetoNoPeriodo; podeOperar: boolean; aoReavaliar: () => void; aoUsarReserva: () => void; aoImportar: () => void }) {
  const r = p.riscos;
  const res = r.reserva;
  const abertos = r.itens.filter((x) => x.situacao === "aberto");
  const naCelula = (pp: number, ii: number) => abertos.filter((x) => x.nota_p === pp && x.nota_i === ii).map((x) => x.codigo);
  const alta = (pp: number, ii: number) => pp * ii >= 12 || ii >= 4;
  const temSerie = p.reserva_serie.some((x) => x.consumo !== null);
  return (
    <section className="riscos-projeto" aria-label="Riscos e reserva">
      <div className="riscos-grade">
        <CartaoGrafico
          titulo="Riscos abertos — P × I"
          subtitulo="contorno tracejado: zona alta (score ≥ 12 ou impacto ≥ 4)"
          tabela={
            <table className="tabela tabela-compacta">
              <thead>
                <tr>
                  <th scope="col">Risco</th>
                  <th scope="col" className="num">
                    P × I
                  </th>
                  <th scope="col">Dono</th>
                  <th scope="col">Resposta</th>
                  <th scope="col">Situação</th>
                </tr>
              </thead>
              <tbody>
                {r.itens.map((x) => (
                  <tr key={x.codigo}>
                    <td>
                      {x.codigo} · {x.descricao}
                    </td>
                    <td className="num">
                      {x.nota_p} × {x.nota_i} = {x.score}
                      {x.alto ? " · alto" : ""}
                    </td>
                    <td>{x.dono ?? "sem dono"}</td>
                    <td>{x.com_resposta ? `${x.estrategia ?? ""}: ${x.resposta ?? ""}` : x.decisao_ccb ? `aceito (${x.decisao_ccb})` : "sem resposta"}</td>
                    <td>{x.situacao}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          }
        >
          {abertos.length === 0 ? (
            <p className="vazio">Nenhum risco aberto registrado.</p>
          ) : (
            <div className="matriz-pi" role="img" aria-label={`Matriz de probabilidade por impacto: ${abertos.map((x) => `${x.codigo} P${x.nota_p} I${x.nota_i}`).join(", ")}`}>
              <span className="matriz-eixo-y" aria-hidden="true">
                probabilidade
              </span>
              {[5, 4, 3, 2, 1].map((pp) => (
                <div key={pp} className="matriz-linha" aria-hidden="true">
                  <span className="matriz-rotulo">{pp}</span>
                  {[1, 2, 3, 4, 5].map((ii) => {
                    const cods = naCelula(pp, ii);
                    const n = Math.min(cods.length, RAMPA.length - 1);
                    return (
                      <span key={ii} className={`matriz-celula${alta(pp, ii) ? " matriz-alta" : ""}${n >= 3 ? " matriz-escura" : ""}`} style={{ background: RAMPA[n] }}>
                        {cods.join(" ")}
                      </span>
                    );
                  })}
                </div>
              ))}
              <div className="matriz-linha matriz-rodape" aria-hidden="true">
                <span className="matriz-rotulo" />
                {[1, 2, 3, 4, 5].map((ii) => (
                  <span key={ii} className="matriz-rotulo">
                    {ii}
                  </span>
                ))}
              </div>
              <span className="matriz-eixo-x" aria-hidden="true">
                impacto
              </span>
            </div>
          )}
        </CartaoGrafico>
        <CartaoGrafico
          titulo="Reserva × avanço"
          subtitulo={`reserva: contingência consumida · avanço: VA / ONT — a reserva à frente do avanço em mais de ${pct(res.limite_pp)} é atenção`}
          tabela={
            <TabelaSerie
              datas={p.reserva_serie.map((x) => x.data_corte)}
              colunas={[
                { nome: "Contingência consumida", valores: p.reserva_serie.map((x) => x.consumo), formatar: pct },
                { nome: "Avanço (VA/ONT)", valores: p.reserva_serie.map((x) => x.avanco), formatar: pct },
              ]}
            />
          }
        >
          {res.contingencia === null || !temSerie ? (
            <p className="vazio">A linha de base não registra contingência: não há saldo para comparar com o avanço.</p>
          ) : (
            <GraficoLinhas
              descricao={`Reserva consumida e avanço de ${p.nome}`}
              incluirZero
              formatar={pct}
              series={[
                { id: "consumo", nome: "Reserva", cor: COR.s3, pontos: p.reserva_serie.map((x) => ({ data: x.data_corte, valor: x.consumo })) },
                { id: "avanco", nome: "Avanço", cor: COR.s1, pontos: p.reserva_serie.map((x) => ({ data: x.data_corte, valor: x.avanco })) },
              ]}
            />
          )}
        </CartaoGrafico>
      </div>
      <div className="marcos-rodape">
        <div className="riscos-notas">
          {r.altos_sem_resposta.length > 0 && (
            <p className="nota nota-alerta">
              <TriangleAlert size={16} aria-hidden="true" />
              <span>
                {r.altos_sem_resposta.length} risco{r.altos_sem_resposta.length === 1 ? "" : "s"} alto{r.altos_sem_resposta.length === 1 ? "" : "s"} sem resposta e sem decisão do CCB (
                {r.altos_sem_resposta.join(", ")}){r.altos_sem_resposta.length >= 2 ? " — bloqueia a recomendação no G3" : ""}.
              </span>
            </p>
          )}
          {r.materializados.length > 0 && <p className="lista-meta">Materializados, tratados como questão: {r.materializados.join(", ")}.</p>}
          {res.contingencia !== null && (
            <p className="lista-meta">
              Contingência {reaisCheio(res.contingencia)} · consumida {reaisCheio(res.consumida)}
              {res.consumo !== null && ` (${pct(res.consumo)})`}
              {res.folga_pp !== null && ` · avanço ${pct(res.avanco)} → ${res.folga_pp > 0 ? "+" : ""}${Math.round(res.folga_pp * 100)} p.p.`}
              {res.esgotada && " · esgotada"}
            </p>
          )}
        </div>
        {podeOperar && (
          <div className="riscos-acoes">
            <button type="button" className="botao-secundario" onClick={aoReavaliar}>
              <ShieldAlert size={16} aria-hidden="true" />
              Reavaliar risco
            </button>
            <button type="button" className="botao-texto" onClick={aoUsarReserva}>
              Registrar uso de reserva
            </button>
            <button type="button" className="botao-texto" onClick={aoImportar}>
              <FileInput size={16} aria-hidden="true" />
              Importar do documento
            </button>
          </div>
        )}
      </div>
    </section>
  );
}

const SITUACAO_DA_ENTREGA: Record<string, string> = {
  planejada: "planejada",
  em_andamento: "em andamento",
  verificada: "verificada — aguardando aceite",
  aceita: "aceita",
};

function EntregasDoProjeto({ p, podeOperar, aoRegistrar }: { p: ProjetoNoPeriodo; podeOperar: boolean; aoRegistrar: () => void }) {
  const e = p.entregas;
  const maior = Math.max(1, ...e.itens.map((x) => x.valor));
  const artefato = (ref: string) => `/projetos/${p.slug}/artefatos/${idDaRef(ref)}`;
  return (
    <section className="entregas-projeto" aria-label="Entregas e aceite">
      <CartaoGrafico
        titulo="Entregas e aceite"
        subtitulo="o VA que a regra de medição reconhece, entrega a entrega — aceite só depois da verificação (8.3 → 5.5)"
        tabela={
          <table className="tabela tabela-compacta">
            <thead>
              <tr>
                <th scope="col">Entrega</th>
                <th scope="col">Regra</th>
                <th scope="col" className="num">
                  Valor
                </th>
                <th scope="col" className="num">
                  VA reconhecido
                </th>
                <th scope="col">Situação</th>
                <th scope="col">Aceite</th>
              </tr>
            </thead>
            <tbody>
              {e.itens.map((x) => (
                <tr key={x.codigo}>
                  <td>
                    {x.codigo} · {x.nome}
                  </td>
                  <td>{x.regra}</td>
                  <td className="num">{reaisCheio(x.valor)}</td>
                  <td className="num">{reaisCheio(x.va)}</td>
                  <td>{SITUACAO_DA_ENTREGA[x.situacao]}</td>
                  <td>{x.aceita_em ? `${dataBr(x.aceita_em)} · ${x.aceita_por}` : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        }
      >
        {e.itens.length === 0 ? (
          <p className="vazio">Nenhuma entrega registrada: o VA é o que o status declara.</p>
        ) : (
          <ul className="barras-entregas">
            {e.itens.map((x) => (
              <li key={x.codigo}>
                <span className="entrega-nome">
                  <strong>{x.codigo}</strong> {x.nome}
                  <span className="lista-meta"> · {x.regra}</span>
                </span>
                <span className="entrega-trilho" style={{ width: `${(x.valor / maior) * 100}%` }} aria-hidden="true">
                  <span className={`entrega-va entrega-${x.situacao}`} style={{ width: `${x.fracao * 100}%` }} />
                </span>
                <span className="entrega-rotulo">
                  {reais(x.va)} de {reais(x.valor)} · <span className={`entrega-situacao entrega-situacao-${x.situacao}`}>{SITUACAO_DA_ENTREGA[x.situacao]}</span>
                  {x.termo && (
                    <>
                      {" "}
                      ·{" "}
                      <Link to={artefato(x.termo)}>
                        <code className="fonte-curta">{x.termo}</code>
                      </Link>
                    </>
                  )}
                </span>
              </li>
            ))}
          </ul>
        )}
      </CartaoGrafico>
      <div className="marcos-rodape">
        <p className="lista-meta">
          VA reconhecido {reais(e.va_reconhecido)}
          {e.cobertura !== null && ` · entregas cobrem ${pct(e.cobertura)} do ONT`}
          {e.estrita ? " — o VA das medições vem daqui" : e.itens.length ? " — regra dos 100%: até cobrir o ONT, o VA da medição é o do status" : ""}
        </p>
        {podeOperar && (
          <button type="button" className="botao-secundario" onClick={aoRegistrar}>
            <PackageCheck size={16} aria-hidden="true" />
            {e.itens.length ? "Registrar passo de entrega" : "Registrar a primeira entrega"}
          </button>
        )}
      </div>
    </section>
  );
}

function MarcosDoProjeto({ p, hoje, podeOperar, aoRegistrar }: { p: ProjetoNoPeriodo; hoje: string; podeOperar: boolean; aoRegistrar: () => void }) {
  const contratuaisFora = p.marcos.filter((m) => m.contratual && m.farol !== "verde");
  return (
    <section className="marcos-projeto" aria-label="Marcos do cronograma">
      <CartaoGrafico
        titulo="Marcos do cronograma"
        subtitulo="data-base contra onde cada marco está — perto do fim, o prazo se mede por marcos"
        tabela={
          <table className="tabela tabela-compacta">
            <thead>
              <tr>
                <th scope="col">Marco</th>
                <th scope="col">Data-base</th>
                <th scope="col">Previsto / realizado</th>
                <th scope="col" className="num">
                  Deslize
                </th>
                <th scope="col">Farol</th>
                <th scope="col">Fonte</th>
              </tr>
            </thead>
            <tbody>
              {p.marcos.map((m) => (
                <tr key={m.codigo}>
                  <td>
                    {m.codigo} · {m.nome}
                    {m.contratual && <span className="lista-meta"> · contratual</span>}
                  </td>
                  <td>
                    {dataBr(m.data_base)}
                    {m.bases_anteriores.length > 0 && <span className="lista-meta"> (era {m.bases_anteriores.map(dataBr).join(", ")})</span>}
                  </td>
                  <td>{m.concluido_em ? `realizado ${dataBr(m.concluido_em)}` : m.previsto ? `previsto ${dataBr(m.previsto)}` : "—"}</td>
                  <td className="num">{m.deslize_dias === 0 ? "0" : `${m.deslize_dias > 0 ? "+" : "−"}${Math.abs(m.deslize_dias)} d`}</td>
                  <td>
                    <SeloFarol farol={m.farol} />
                  </td>
                  <td>
                    <code className="fonte-curta">{m.fonte}</code>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        }
      >
        <GraficoMarcos marcos={p.marcos} hoje={hoje} formatarData={dataBr} />
      </CartaoGrafico>
      <div className="marcos-rodape">
        {contratuaisFora.length > 0 ? (
          <p className="nota nota-alerta">
            <TriangleAlert size={16} aria-hidden="true" />
            <span>
              Marco contratual fora do prazo ({contratuaisFora.map((m) => m.codigo).join(", ")}): origem de multa e de pleito — registrar e
              notificar no prazo do contrato.
            </span>
          </p>
        ) : (
          <span />
        )}
        {podeOperar && (
          <button type="button" className="botao-secundario" onClick={aoRegistrar}>
            <Flag size={16} aria-hidden="true" />
            {p.marcos.length ? "Registrar posição de marco" : "Registrar o primeiro marco"}
          </button>
        )}
      </div>
    </section>
  );
}

function DetalheProjeto({ p, lim: limPadrao, painel, aoFechar }: { p: ProjetoNoPeriodo; lim: LimiaresPainel; painel: Painel; aoFechar: () => void }) {
  const lim = p.limiares ?? limPadrao; // os do projeto: calibrados no G1, ou os defaults
  const podeOperar = usePode("operar");
  const [registrando, setRegistrando] = useState(false);
  const [registrandoBase, setRegistrandoBase] = useState(false);
  const [abrindoCiclo, setAbrindoCiclo] = useState(false);
  const [encerrando, setEncerrando] = useState(false);
  const [calibrando, setCalibrando] = useState(false);
  const [vendoPapeis, setVendoPapeis] = useState(false);
  const [registrandoMarco, setRegistrandoMarco] = useState(false);
  const [registrandoEntrega, setRegistrandoEntrega] = useState(false);
  const [formRisco, setFormRisco] = useState<"risco" | "reserva" | null>(null);
  const [importando, setImportando] = useState(false);
  const ref = useRolarQuando(true);
  const i = p.ultima?.indicadores;
  const serie = p.serie;
  const datas = serie.map((m) => m.data_corte);
  const anterior = serie.at(-2)?.indicadores;
  const limiaresIguais = lim.idc_atencao === lim.idp_atencao && lim.idc_bloqueio === lim.idp_bloqueio;
  const temES = serie.some((m) => m.indicadores.idp_t !== null && m.indicadores.idp_t !== undefined);
  return (
    <section className="detalhe-projeto" ref={ref as React.RefObject<HTMLElement>} aria-label={`Indicadores de ${p.nome}`}>
      <header className="detalhe-cabeca">
        <div>
          <p className="sobrescrito">
            <FolderOpen size={13} aria-hidden="true" />
            Projeto em foco
          </p>
          <h2>{p.nome}</h2>
          <p className="lista-meta">
            Gerente {p.gerente}
            {p.portao ? ` · portão ${p.portao.gate}${p.portao.escolha ? ` (${p.portao.escolha})` : ""}` : ""}
            {p.decisao_pendente ? " · decisão pendente" : ""}
          </p>
        </div>
        <div className="detalhe-acoes">
          <Link to={`/projetos/${p.slug}`} className="botao-secundario">
            Abrir o projeto
          </Link>
          <Link to={`/assistente?projeto=${encodeURIComponent(p.slug)}`} className="botao-texto">
            <MessagesSquare size={17} aria-hidden="true" />
            Perguntar ao assistente
          </Link>
          {podeOperar && (
            <button type="button" className="botao-texto" onClick={() => setEncerrando(true)}>
              <Archive size={17} aria-hidden="true" />
              Encerramento (G4)
            </button>
          )}
          {podeOperar && (
            <button type="button" className="botao-secundario" onClick={() => setAbrindoCiclo(true)}>
              <Gauge size={17} aria-hidden="true" />
              Ciclo de controle (G3)
            </button>
          )}
          {podeOperar && (
            <button type="button" className="botao" onClick={() => setRegistrando(true)}>
              <ClipboardCheck size={17} aria-hidden="true" />
              Registrar medição
            </button>
          )}
          <button type="button" className="botao-texto" onClick={aoFechar}>
            Fechar o foco
          </button>
        </div>
      </header>

      <LinhaDeBaseDoProjeto p={p} podeOperar={podeOperar} aoRegistrar={() => setRegistrandoBase(true)} />
      <p className={`calibracao-linha${p.calibracao ? " calibracao-feita" : ""}`}>
        <SlidersHorizontal size={15} aria-hidden="true" />
        <span>
          {p.calibracao ? (
            <>
              Limiares calibrados no G1 (v{p.calibracao.versao}, {p.calibracao.fonte}): IDC {indice(lim.idc_atencao)} / {indice(lim.idc_bloqueio)} · sustentado em{" "}
              {lim.periodos_sustentado} períodos · cadência de {p.cadencia_dias} dias.
            </>
          ) : (
            <>Limiares: defaults do framework — o veredito diz isso. A calibração do G1 ainda não foi registrada.</>
          )}
        </span>
        {podeOperar && (
          <button type="button" className="botao-texto" onClick={() => setCalibrando(true)}>
            {p.calibracao ? "Recalibrar" : "Registrar a calibração"}
          </button>
        )}
      </p>
      <p className={`calibracao-linha papeis-linha${p.papeis.some((x) => x.papel === "patrocinador") ? " calibracao-feita" : ""}`}>
        <Landmark size={15} aria-hidden="true" />
        <span>
          {p.papeis.length ? (
            <>
              Alçada:{" "}
              {p.papeis.map((x, n) => (
                <span key={`${x.papel}-${x.pessoa}`} className="papel-item">
                  {n ? " · " : ""}
                  {x.nome_do_papel} <strong>{x.pessoa}</strong>
                </span>
              ))}
              {p.papeis.some((x) => x.papel === "patrocinador") ? "" : " — sem patrocinador registrado: G0, GA e G4 ficam sem quem decide."}
              {p.quorum_ccb ? ` · quórum do CCB: ${p.quorum_ccb.quorum}` : ""}
            </>
          ) : (
            <>Alçada não formalizada: sem papéis registrados, a decisão passa e a ata diz [SEM ALÇADA FORMALIZADA].</>
          )}
        </span>
        <button type="button" className="botao-texto" onClick={() => setVendoPapeis(true)}>
          {podeOperar ? (p.papeis.length ? "Papéis" : "Registrar papéis") : "Ver papéis"}
        </button>
      </p>

      {!i ? (
        <p className="aviso">Nenhuma medição no período. {podeOperar ? "Registre a primeira a partir do status do período (CTL)." : ""}</p>
      ) : (
        <>
          {p.idc_abaixo_do_bloqueio >= lim.periodos_sustentado && (
            <p className="nota nota-alerta">
              <TriangleAlert size={16} aria-hidden="true" />
              <span>
                IDC abaixo do bloqueio ({indice(lim.idc_bloqueio)}) há {p.idc_abaixo_do_bloqueio} medições seguidas — sustentado pelo
                critério do método ({lim.periodos_sustentado}).
              </span>
            </p>
          )}
          <dl className="blocos">
            <div className="bloco">
              <dt>IDC · custo</dt>
              <dd>{indice(i.idc)}</dd>
              <SeloFarol farol={p.farolDoPeriodo.custo} />
              <Delta atual={i.idc} anterior={anterior?.idc} formatar={indice} maiorMelhor desde={serie.at(-2)?.data_corte} />
              <span className="bloco-nota">
                VA / CR · {i.maturidade}
              </span>
            </div>
            <div className="bloco">
              <dt>IDP · prazo</dt>
              <dd>{indice(i.idp)}</dd>
              <SeloFarol farol={p.farolDoPeriodo.prazo} />
              <Delta atual={i.idp} anterior={anterior?.idp} formatar={indice} maiorMelhor desde={serie.at(-2)?.data_corte} />
              <span className="bloco-nota">VA / VP</span>
              {i.idp_t !== null && i.idp_t !== undefined && (
                <span className="bloco-nota bloco-es" title="Earned Schedule: o instante em que o VP planejado valia o VA de hoje">
                  IDP(t) <strong>{indice(i.idp_t)}</strong> · {Math.round(i.vpr_t_dias ?? 0) === 0 ? "no prazo" : `${Math.abs(Math.round(i.vpr_t_dias ?? 0))} dias ${(i.vpr_t_dias ?? 0) < 0 ? "de atraso" : "adiantado"}`} — Earned
                  Schedule{i.es_limitado ? " (VA além do VP conhecido)" : ""}
                </span>
              )}
            </div>
            <div className="bloco">
              <dt>ENT · estimativa no término</dt>
              <dd>{reais(i.ent)}</dd>
              <span className="bloco-nota" title={p.ultima?.justificativa_ent}>
                <code>{i.ent_formula}</code> — {p.ultima?.justificativa_ent}
              </span>
            </div>
            <div className="bloco">
              <dt>VNT · variação no término</dt>
              <dd className={i.vnt !== null && i.vnt < 0 ? "valor-negativo" : undefined}>{reais(i.vnt, true)}</dd>
              <Delta atual={i.vnt} anterior={anterior?.vnt} formatar={(v) => reais(v)} maiorMelhor desde={serie.at(-2)?.data_corte} />
              <span className="bloco-nota">ONT − ENT</span>
            </div>
            <div className="bloco">
              <dt>IDPT · para terminar no ONT</dt>
              <dd>{indice(i.idpt)}</dd>
              <span className="bloco-nota">
                (ONT − VA) / (ONT − CR){i.idpt !== null && i.idpt > 1.1 ? " — acima de 1,10: voltar ao orçado é improvável" : ""}
              </span>
            </div>
            <div className="bloco">
              <dt>Concluído (VA / ONT)</dt>
              <dd>{pct(i.pct_va)}</dd>
              <Medidor valor={i.pct_va} marca={i.pct_vp} rotulo={`${pct(i.pct_va)} concluído; ${pct(i.pct_vp)} planejado`} />
              <span className="bloco-nota">planejado até aqui: {pct(i.pct_vp)} (traço)</span>
            </div>
          </dl>

          <div className="graficos-detalhe">
            <CartaoGrafico
              titulo="Curva S — valor planejado, agregado e custo"
              subtitulo="acumulado até cada data de corte"
              tabela={
                <TabelaSerie
                  datas={datas}
                  colunas={[
                    { nome: "VP", valores: serie.map((m) => m.vp), formatar: reaisCheio },
                    { nome: "VA", valores: serie.map((m) => m.va), formatar: reaisCheio },
                    { nome: "CR", valores: serie.map((m) => m.cr), formatar: reaisCheio },
                    { nome: "ONT", valores: serie.map((m) => m.ont), formatar: reaisCheio },
                  ]}
                />
              }
            >
              <GraficoLinhas
                descricao={`Curva S de ${p.nome}`}
                incluirZero
                formatar={(v) => reais(v)}
                eixoReais
                series={[
                  { id: "vp", nome: "VP", cor: COR.s1, pontos: serie.map((m) => ({ data: m.data_corte, valor: m.vp })) },
                  { id: "va", nome: "VA", cor: COR.s2, pontos: serie.map((m) => ({ data: m.data_corte, valor: m.va })) },
                  { id: "cr", nome: "CR", cor: COR.s3, pontos: serie.map((m) => ({ data: m.data_corte, valor: m.cr })) },
                ]}
                referencias={[{ nome: "ONT", valor: serie.at(-1)?.ont ?? 0 }]}
              />
            </CartaoGrafico>
            <CartaoGrafico
              titulo={temES ? "IDC, IDP e IDP(t) no tempo" : "IDC e IDP no tempo"}
              subtitulo={limiaresIguais ? `limiares do método: atenção ${indice(lim.idc_atencao)} · bloqueio ${indice(lim.idc_bloqueio)}` : "limiares do IDC"}
              tabela={
                <TabelaSerie
                  datas={datas}
                  colunas={[
                    { nome: "IDC", valores: serie.map((m) => m.indicadores.idc), formatar: indice },
                    { nome: "IDP", valores: serie.map((m) => m.indicadores.idp), formatar: indice },
                    ...(temES ? [{ nome: "IDP(t)", valores: serie.map((m) => m.indicadores.idp_t ?? null), formatar: indice }] : []),
                  ]}
                />
              }
            >
              <GraficoLinhas
                descricao={`IDC e IDP de ${p.nome}`}
                formatar={indice}
                series={[
                  { id: "idc", nome: "IDC", cor: COR.s1, pontos: serie.map((m) => ({ data: m.data_corte, valor: m.indicadores.idc })) },
                  { id: "idp", nome: "IDP", cor: COR.s2, pontos: serie.map((m) => ({ data: m.data_corte, valor: m.indicadores.idp })) },
                  ...(temES ? [{ id: "idp_t", nome: "IDP(t)", cor: COR.s3, pontos: serie.map((m) => ({ data: m.data_corte, valor: m.indicadores.idp_t ?? null })) }] : []),
                ]}
                referencias={[
                  { nome: "atenção", valor: lim.idc_atencao },
                  { nome: "bloqueio", valor: lim.idc_bloqueio },
                ]}
              />
            </CartaoGrafico>
            <CartaoGrafico
              titulo="ENT contra o ONT"
              subtitulo="a estimativa no término de cada medição, com a fórmula declarada"
              tabela={
                <TabelaSerie
                  datas={datas}
                  colunas={[
                    { nome: "ENT", valores: serie.map((m) => m.indicadores.ent), formatar: reaisCheio },
                    { nome: "Fórmula", valores: serie.map((m) => m.indicadores.ent_formula), formatar: (v: string) => v },
                    { nome: "ONT", valores: serie.map((m) => m.ont), formatar: reaisCheio },
                    { nome: "VNT", valores: serie.map((m) => m.indicadores.vnt), formatar: (v: number) => reais(v, true) },
                  ]}
                />
              }
            >
              <GraficoLinhas
                descricao={`ENT e ONT de ${p.nome}`}
                formatar={(v) => reais(v)}
                eixoReais
                series={[{ id: "ent", nome: "ENT", cor: COR.s3, pontos: serie.map((m) => ({ data: m.data_corte, valor: m.indicadores.ent })) }]}
                referencias={[{ nome: "ONT", valor: serie.at(-1)?.ont ?? 0 }]}
              />
            </CartaoGrafico>
          </div>

          <MarcosDoProjeto p={p} hoje={painel.hoje} podeOperar={podeOperar} aoRegistrar={() => setRegistrandoMarco(true)} />
          <EntregasDoProjeto p={p} podeOperar={podeOperar} aoRegistrar={() => setRegistrandoEntrega(true)} />
          <RiscosDoProjeto p={p} podeOperar={podeOperar} aoReavaliar={() => setFormRisco("risco")} aoUsarReserva={() => setFormRisco("reserva")} aoImportar={() => setImportando(true)} />

          <div className="tabela-rolagem">
            <table className="tabela tabela-medicoes">
              <caption className="sr-only">Medições de {p.nome}</caption>
              <thead>
                <tr>
                  <th scope="col">Data de corte</th>
                  <th scope="col" className="num">
                    VP <span className="unidade">(R$)</span>
                  </th>
                  <th scope="col" className="num">
                    VA <span className="unidade">(R$)</span>
                  </th>
                  <th scope="col" className="num">
                    CR <span className="unidade">(R$)</span>
                  </th>
                  <th scope="col" className="num">
                    ONT <span className="unidade">(R$)</span>
                  </th>
                  <th scope="col">IDC</th>
                  <th scope="col">IDP</th>
                  <th scope="col" className="num">
                    ENT <span className="unidade">(R$)</span>
                  </th>
                  <th scope="col" className="num">
                    VNT <span className="unidade">(R$)</span>
                  </th>
                  <th scope="col">Base</th>
                  <th scope="col">Fonte</th>
                  <th scope="col">Registrou</th>
                </tr>
              </thead>
              <tbody>
                {[...serie].reverse().map((m) => (
                  <tr key={m.id}>
                    <td>
                      {dataBr(m.data_corte)}
                      {m.retifica > 0 && <span className="lista-meta"> · retifica {m.retifica}</span>}
                    </td>
                    <td className="num">{numeroCheio(m.vp)}</td>
                    <td className="num">{numeroCheio(m.va)}</td>
                    <td className="num">{numeroCheio(m.cr)}</td>
                    <td className="num">{numeroCheio(m.ont)}</td>
                    <td className="num">{indice(m.indicadores.idc)}</td>
                    <td className="num">{indice(m.indicadores.idp)}</td>
                    <td className="num" title={m.indicadores.ent_formula}>
                      {numeroCheio(m.indicadores.ent)}
                    </td>
                    <td className={`num${(m.indicadores.vnt ?? 0) < 0 ? " valor-negativo" : ""}`}>{numeroCheio(m.indicadores.vnt, true)}</td>
                    <td>
                      {!m.base ? (
                        <span className="lista-meta">sem base</span>
                      ) : m.base.confere ? (
                        <span className="base-confere">v{m.base.versao}</span>
                      ) : (
                        <span className="base-diverge" title={`a base v${m.base.versao} diz ${reaisCheio(m.base.ont)}`}>
                          <TriangleAlert size={13} aria-hidden="true" /> difere da v{m.base.versao}
                        </span>
                      )}
                    </td>
                    <td>
                      <Link to={`/projetos/${p.slug}/artefatos/${m.fonte.split(" ")[0]}`}>
                        <code className="fonte-curta">{m.fonte}</code>
                      </Link>
                    </td>
                    <td>{m.registrado_por}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
      {registrando && (
        <FormMedicao
          slug={p.slug}
          nome={p.nome}
          hoje={painel.hoje}
          formulas={painel.formulas_ent}
          ultima={p.ultima}
          linhas={p.linhas_de_base}
          vaPelasEntregas={p.entregas.estrita ? p.entregas.va_reconhecido : null}
          aoFechar={() => setRegistrando(false)}
        />
      )}
      {importando && <FormImportarRiscos slug={p.slug} nome={p.nome} hoje={painel.hoje} aoFechar={() => setImportando(false)} />}
      {formRisco && <FormRisco slug={p.slug} nome={p.nome} hoje={painel.hoje} riscos={p.riscos.itens} modo={formRisco} aoFechar={() => setFormRisco(null)} />}
      {registrandoEntrega && <FormEntrega slug={p.slug} nome={p.nome} hoje={painel.hoje} entregas={p.entregas.itens} aoFechar={() => setRegistrandoEntrega(false)} />}
      {registrandoMarco && <FormMarco slug={p.slug} nome={p.nome} hoje={painel.hoje} marcos={p.marcos} aoFechar={() => setRegistrandoMarco(false)} />}
      {vendoPapeis && <FormPapel slug={p.slug} nome={p.nome} hoje={painel.hoje} aoFechar={() => setVendoPapeis(false)} />}
      {calibrando && <FormCalibracao slug={p.slug} nome={p.nome} hoje={painel.hoje} aoFechar={() => setCalibrando(false)} />}
      {encerrando && <FormEncerramento p={p} hoje={painel.hoje} aoFechar={() => setEncerrando(false)} />}
      {abrindoCiclo && <FormCicloControle p={p} hoje={painel.hoje} aoFechar={() => setAbrindoCiclo(false)} />}
      {registrandoBase && <FormLinhaDeBase slug={p.slug} nome={p.nome} hoje={painel.hoje} atual={p.linha_de_base} aoFechar={() => setRegistrandoBase(false)} />}
    </section>
  );
}

/** Cada coluna formata o próprio tipo (reais, índice, texto da fórmula). */
type Coluna = { nome: string; valores: (number | string | null)[]; formatar: (v: never) => string };

function TabelaSerie({ datas, colunas }: { datas: string[]; colunas: Coluna[] }) {
  return (
    <table className="tabela tabela-compacta">
      <thead>
        <tr>
          <th scope="col">Data de corte</th>
          {colunas.map((c) => (
            <th key={c.nome} scope="col">
              {c.nome}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {datas.map((d, k) => (
          <tr key={d}>
            <td>{dataBr(d)}</td>
            {colunas.map((c) => (
              <td key={c.nome} className="num">
                {c.valores[k] === null || c.valores[k] === undefined ? "—" : c.formatar(c.valores[k] as never)}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

// --- a tela -------------------------------------------------------------------------------------

export default function TelaPainel() {
  const [busca, setBusca] = useSearchParams();
  const q = useQuery({ queryKey: ["painel"], queryFn: api.painel });
  const periodo = (busca.get("periodo") as Periodo | null) ?? "tudo";
  const foco = busca.get("foco");

  function mudar(params: Record<string, string | null>) {
    const nova = new URLSearchParams(busca);
    for (const [k, v] of Object.entries(params)) {
      if (v) nova.set(k, v);
      else nova.delete(k);
    }
    setBusca(nova, { replace: true });
  }

  const painel = q.data;
  const filtros: Filtros = useMemo(() => {
    const hoje = painel?.hoje ?? new Date().toISOString().slice(0, 10);
    return {
      de: periodo === "personalizado" ? busca.get("de") : inicioDoPeriodo(hoje, periodo),
      ate: periodo === "personalizado" ? busca.get("ate") : null,
      projetos: lista(busca.get("projetos")),
      farois: lista(busca.get("farol")) as Farol[],
      gerente: busca.get("gerente"),
      solicitante: busca.get("solicitante"),
      fases: lista(busca.get("fase")) as Fase[],
    };
  }, [busca, periodo, painel?.hoje]);

  const recorte = useMemo(
    () => (painel ? filtrar(painel.projetos, filtros, painel.limiares).sort((a, b) => ORDEM_DO_FAROL[a.farolDoPeriodo.geral] - ORDEM_DO_FAROL[b.farolDoPeriodo.geral] || a.nome.localeCompare(b.nome)) : []),
    [painel, filtros],
  );
  const total = consolidar(recorte);
  const linhaDoTempo = seriePortfolio(recorte);
  const anterior = linhaDoTempo.at(-2);
  const filtrando = busca.toString().replace(/(^|&)foco=[^&]*/, "").length > 0;

  if (q.isPending)
    return (
      <div className="pagina">
        <Faixa sobrescrito="Painel" icone={BarChart3} titulo="Indicadores dos projetos" />
        <div className="pagina-corpo sobe">
          <div className="aviso">
            <Esqueleto rotulo="Calculando os indicadores" linhas={6} />
          </div>
        </div>
      </div>
    );
  if (q.isError || !painel)
    return (
      <div className="pagina">
        <Faixa sobrescrito="Painel" icone={BarChart3} titulo="Indicadores dos projetos" />
        <div className="pagina-corpo sobe">
          <Problemas titulo={`O painel não abriu: ${q.error?.message ?? ""}`} itens={[]} />
        </div>
      </div>
    );

  const lim = painel.limiares;
  const gerentes = [...new Set(painel.projetos.map((p) => p.gerente))].sort();
  const solicitantes = [...new Set(painel.projetos.flatMap((p) => p.solicitantes))].sort();
  const projetoEmFoco = recorte.find((p) => p.slug === foco) ?? null;
  const pontos = recorte
    .filter((p) => p.ultima && p.ultima.indicadores.idc !== null && p.ultima.indicadores.idp !== null)
    .map((p) => ({ id: p.slug, nome: p.nome, idc: p.ultima?.indicadores.idc ?? 0, idp: p.ultima?.indicadores.idp ?? 0, farol: p.farolDoPeriodo.geral }));

  return (
    <div className="pagina">
      <Faixa
        sobrescrito="Painel"
        icone={BarChart3}
        titulo="Indicadores dos projetos"
        tese="Valor agregado no padrão PMI, calculado pelo motor a partir das medições registradas com fonte. O farol segue os limiares do método."
      />
      <div className="pagina-corpo pagina-larga sobe">
        <section className="filtros-painel" aria-label="Filtros do painel">
          <label className="filtro-periodo">
            <span className="sr-only">Período</span>
            <select value={periodo} onChange={(e) => mudar({ periodo: e.target.value === "tudo" ? null : e.target.value })}>
              {PERIODOS.map((p) => (
                <option key={p.valor} value={p.valor}>
                  {p.rotulo}
                </option>
              ))}
            </select>
          </label>
          {periodo === "personalizado" && (
            <span className="filtro-datas">
              <input type="date" aria-label="De" value={busca.get("de") ?? ""} onChange={(e) => mudar({ de: e.target.value || null })} />
              <span aria-hidden="true">–</span>
              <input type="date" aria-label="Até" value={busca.get("ate") ?? ""} onChange={(e) => mudar({ ate: e.target.value || null })} />
            </span>
          )}
          <Escolha
            rotulo="Projetos"
            opcoes={painel.projetos.map((p) => ({ valor: p.slug, rotulo: p.nome }))}
            marcados={filtros.projetos}
            aoMudar={(v) => mudar({ projetos: v.join(",") || null })}
          />
          <label className="filtro-select">
            <span className="sr-only">Gerente</span>
            <select value={filtros.gerente ?? ""} onChange={(e) => mudar({ gerente: e.target.value || null })}>
              <option value="">Todo gerente</option>
              {gerentes.map((g) => (
                <option key={g}>{g}</option>
              ))}
            </select>
          </label>
          <label className="filtro-select">
            <span className="sr-only">Solicitante</span>
            <select value={filtros.solicitante ?? ""} onChange={(e) => mudar({ solicitante: e.target.value || null })}>
              <option value="">Todo solicitante</option>
              {solicitantes.map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
          </label>
          <Fichas<Farol>
            rotulo="Farol"
            opcoes={(["vermelho", "amarelo", "verde", "indicativo", "sem_dado"] as Farol[]).map((f) => ({ valor: f, rotulo: FAROL[f].rotulo }))}
            marcados={filtros.farois}
            aoMudar={(v) => mudar({ farol: v.join(",") || null })}
            icone={(f) => {
              const Icone = FAROL[f].icone;
              return <Icone size={13} className={`farol-icone farol-${f}`} aria-hidden="true" />;
            }}
          />
          <Fichas<Fase>
            rotulo="Fase"
            opcoes={(["pendente", "G0", "GA", "G4", "sem"] as Fase[]).map((f) => ({ valor: f, rotulo: NOME_DA_FASE[f] }))}
            marcados={filtros.fases}
            aoMudar={(v) => mudar({ fase: v.join(",") || null })}
            icone={(f) => (f === "pendente" ? <Stamp size={13} aria-hidden="true" /> : null)}
          />
          {filtrando && (
            <button type="button" className="botao-texto" onClick={() => setBusca(foco ? new URLSearchParams({ foco }) : new URLSearchParams(), { replace: true })}>
              <FilterX size={15} aria-hidden="true" />
              Limpar filtros
            </button>
          )}
        </section>

        <section className={`painel-topo${q.isFetching ? " recarregando" : ""}`} aria-label="Portfólio">
          <div className="heroi">
            <p className="heroi-rotulo">Variação no término do portfólio</p>
            <p className={`heroi-valor${total.vnt !== null && total.vnt < 0 ? " valor-negativo" : ""}`}>{reais(total.vnt, true)}</p>
            <Delta atual={total.vnt} anterior={anterior?.vnt} formatar={(v) => reais(v)} maiorMelhor desde={anterior?.data} />
            <p className="heroi-nota">
              ONT − ENT somados, na última medição de {total.medidos} de {total.projetos} projeto{total.projetos === 1 ? "" : "s"} no recorte.
              {total.vnt !== null && total.vnt < 0 ? " Negativo: o portfólio projeta gastar mais que o orçado." : ""}
            </p>
          </div>
          <dl className="blocos blocos-portfolio">
            <div className="bloco">
              <dt>IDC do portfólio</dt>
              <dd>{indice(total.idc)}</dd>
              <Sparkline valores={linhaDoTempo.map((x) => x.idc)} referencia={1} />
              <span className="bloco-nota">ΣVA / ΣCR</span>
            </div>
            <div className="bloco">
              <dt>IDP do portfólio</dt>
              <dd>{indice(total.idp)}</dd>
              <Sparkline valores={linhaDoTempo.map((x) => x.idp)} referencia={1} />
              <span className="bloco-nota">ΣVA / ΣVP</span>
            </div>
            <div className="bloco">
              <dt>Projetos por farol</dt>
              <dd>{total.projetos}</dd>
              <ul className="contagem-farol">
                {(["vermelho", "amarelo", "verde", "indicativo", "sem_dado"] as Farol[])
                  .filter((f) => total.farois[f] > 0)
                  .map((f) => (
                    <li key={f}>
                      <SeloFarol farol={f} curto /> {total.farois[f]} {contagemDoFarol(f, total.farois[f])}
                    </li>
                  ))}
              </ul>
            </div>
            <div className="bloco">
              <dt>Pendências abertas</dt>
              <dd>{total.pendencias.abertas}</dd>
              <span className="bloco-nota">
                {total.pendencias.vencidas} vencida{total.pendencias.vencidas === 1 ? "" : "s"} · {total.decisoesPendentes} decisão
                {total.decisoesPendentes === 1 ? "" : "ões"} pendente{total.decisoesPendentes === 1 ? "" : "s"}
              </span>
            </div>
          </dl>
        </section>

        {recorte.length === 0 ? (
          <p className="aviso">
            <Info size={16} aria-hidden="true" /> Nenhum projeto com esses filtros.
          </p>
        ) : (
          <>
            <div className="graficos-portfolio">
              <CartaoGrafico
                titulo="Custo × prazo por projeto"
                subtitulo="IDC e IDP da última medição; a cor é o farol"
                tabela={
                  <table className="tabela tabela-compacta">
                    <thead>
                      <tr>
                        <th scope="col">Projeto</th>
                        <th scope="col">IDC</th>
                        <th scope="col">IDP</th>
                        <th scope="col">Farol</th>
                      </tr>
                    </thead>
                    <tbody>
                      {pontos.map((pt) => (
                        <tr key={pt.id}>
                          <td>{pt.nome}</td>
                          <td className="num">{indice(pt.idc)}</td>
                          <td className="num">{indice(pt.idp)}</td>
                          <td>
                            <SeloFarol farol={pt.farol} />
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                }
              >
                <GraficoQuadrante pontos={pontos} formatar={indice} aoSelecionar={(id) => mudar({ foco: id })} />
              </CartaoGrafico>
              <CartaoGrafico
                titulo="Variação no término por projeto"
                subtitulo="VNT = ONT − ENT, na última medição"
                tabela={
                  <table className="tabela tabela-compacta">
                    <thead>
                      <tr>
                        <th scope="col">Projeto</th>
                        <th scope="col">ONT</th>
                        <th scope="col">ENT</th>
                        <th scope="col">VNT</th>
                      </tr>
                    </thead>
                    <tbody>
                      {recorte.map((p) => (
                        <tr key={p.slug}>
                          <td>{p.nome}</td>
                          <td className="num">{reaisCheio(p.ultima?.ont)}</td>
                          <td className="num">{reaisCheio(p.ultima?.indicadores.ent)}</td>
                          <td className="num">{reais(p.ultima?.indicadores.vnt ?? null, true)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                }
              >
                <BarrasDivergentes
                  itens={recorte.map((p) => ({
                    id: p.slug,
                    nome: p.nome,
                    valor: p.ultima?.indicadores.vnt ?? null,
                    detalhe: p.ultima ? `ENT ${reais(p.ultima.indicadores.ent)} (${p.ultima.indicadores.ent_formula}) · ONT ${reais(p.ultima.ont)}` : undefined,
                  }))}
                  formatar={(v) => reais(v, true)}
                  aoSelecionar={(id) => mudar({ foco: id })}
                  rotuloNegativo="acima do orçado"
                  rotuloPositivo="abaixo do orçado"
                />
              </CartaoGrafico>
            </div>

            <div className="tabela-rolagem tabela-projetos-caixa">
              <table className="tabela tabela-projetos">
                <caption className="sr-only">Projetos no recorte</caption>
                <thead>
                  <tr>
                    <th scope="col">Projeto</th>
                    <th scope="col">Custo · IDC</th>
                    <th scope="col">Prazo · IDP</th>
                    <th scope="col">Governança</th>
                    <th scope="col">Concluído</th>
                    <th scope="col">ENT</th>
                    <th scope="col">VNT</th>
                    <th scope="col">Fase</th>
                    <th scope="col">Última medição</th>
                  </tr>
                </thead>
                <tbody>
                  {recorte.map((p) => {
                    const i = p.ultima?.indicadores;
                    return (
                      <tr key={p.slug} className={foco === p.slug ? "linha-foco" : undefined}>
                        <td>
                          <button type="button" className="nome-projeto" onClick={() => mudar({ foco: p.slug })}>
                            {p.nome}
                          </button>
                          <span className="lista-meta">{p.gerente}</span>
                        </td>
                        <td>
                          <span className="celula-farol">
                            <SeloFarol farol={p.farolDoPeriodo.custo} curto />
                            <span className="num">{indice(i?.idc)}</span>
                          </span>
                        </td>
                        <td>
                          <span className="celula-farol">
                            <SeloFarol farol={p.farolDoPeriodo.prazo} curto />
                            <span className="num">{indice(i?.idp)}</span>
                          </span>
                        </td>
                        <td>
                          <span className="celula-farol">
                            <SeloFarol farol={p.farol.governanca} curto />
                            <span>
                              {p.pendencias.abertas} pend.{p.pendencias.vencidas ? ` · ${p.pendencias.vencidas} venc.` : ""}
                            </span>
                          </span>
                        </td>
                        <td className="celula-medidor">
                          {i ? (
                            <>
                              <Medidor valor={i.pct_va} marca={i.pct_vp} rotulo={`${pct(i.pct_va)} concluído`} />
                              <span className="num">{pct(i.pct_va)}</span>
                            </>
                          ) : (
                            "—"
                          )}
                        </td>
                        <td className="num">{reais(i?.ent ?? null)}</td>
                        <td className={`num${i?.vnt !== null && i?.vnt !== undefined && i.vnt < 0 ? " valor-negativo" : ""}`}>{reais(i?.vnt ?? null, true)}</td>
                        <td>
                          {faseDo(p).map((f) => (
                            <span key={f} className="fase-item">
                              {NOME_DA_FASE[f]}
                            </span>
                          ))}
                        </td>
                        <td>
                          {p.ultima ? (
                            <>
                              <span className="num">{dataBr(p.ultima.data_corte)}</span> <code className="lista-meta fonte-curta">{p.ultima.fonte}</code>
                            </>
                          ) : (
                            "—"
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
            <p className="painel-rodape">
              <Info size={14} aria-hidden="true" />
              Limiares: {painel.origem_dos_limiares} — default: IDC atenção {indice(lim.idc_atencao)}, bloqueio {indice(lim.idc_bloqueio)}; IDC com VA
              abaixo de {pct(lim.va_minimo_idc)} do ONT é indicativo.
            </p>
          </>
        )}

        {projetoEmFoco && <DetalheProjeto key={projetoEmFoco.slug} p={projetoEmFoco} lim={lim} painel={painel} aoFechar={() => mudar({ foco: null })} />}
      </div>
    </div>
  );
}
