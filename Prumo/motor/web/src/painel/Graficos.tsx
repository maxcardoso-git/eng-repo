import { CircleCheck, CircleDashed, Minus, OctagonAlert, Table2, TriangleAlert, ChartLine, type LucideIcon } from "lucide-react";
import { useEffect, useId, useLayoutEffect, useRef, useState, type KeyboardEvent, type ReactNode } from "react";
import type { Farol } from "../tipos";
import { dataBr, diaDoAno, escala, mesAno, reaisDoEixo, ticks } from "./formato";

// --- farol: cor de estado sempre com ícone e rótulo --------------------------------------------

export const FAROL: Record<Farol, { rotulo: string; icone: LucideIcon }> = {
  verde: { rotulo: "Dentro", icone: CircleCheck },
  amarelo: { rotulo: "Atenção", icone: TriangleAlert },
  vermelho: { rotulo: "Crítico", icone: OctagonAlert },
  indicativo: { rotulo: "Indicativo", icone: CircleDashed },
  sem_dado: { rotulo: "Sem medição", icone: Minus },
};

export function SeloFarol({ farol, curto = false, titulo }: { farol: Farol; curto?: boolean; titulo?: string }) {
  const { rotulo, icone: Icone } = FAROL[farol];
  return (
    <span className={`farol-selo farol-${farol}`} title={titulo ?? rotulo}>
      <Icone size={14} strokeWidth={2.4} aria-hidden="true" />
      {curto ? <span className="sr-only">{rotulo}</span> : <span>{rotulo}</span>}
    </span>
  );
}

// --- moldura de gráfico com a tabela gêmea ------------------------------------------------------

export function CartaoGrafico({
  titulo,
  subtitulo,
  tabela,
  children,
  className,
}: {
  titulo: string;
  subtitulo?: ReactNode;
  tabela: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  const [verTabela, setVerTabela] = useState(false);
  return (
    <figure className={`grafico-cartao ${className ?? ""}`}>
      <figcaption className="grafico-cabeca">
        <span>
          <span className="grafico-titulo">{titulo}</span>
          {subtitulo && <span className="grafico-subtitulo">{subtitulo}</span>}
        </span>
        <button type="button" className="botao-texto grafico-alternar" onClick={() => setVerTabela(!verTabela)} aria-pressed={verTabela}>
          {verTabela ? <ChartLine size={15} aria-hidden="true" /> : <Table2 size={15} aria-hidden="true" />}
          {verTabela ? "Ver gráfico" : "Ver tabela"}
        </button>
      </figcaption>
      {verTabela ? <div className="grafico-tabela">{tabela}</div> : children}
    </figure>
  );
}

function useLargura<T extends HTMLElement>(): [React.RefObject<T | null>, number] {
  const ref = useRef<T | null>(null);
  const [largura, setLargura] = useState(0);
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return;
    setLargura(el.clientWidth);
    const obs = new ResizeObserver(([e]) => setLargura(Math.round(e.contentRect.width)));
    obs.observe(el);
    return () => obs.disconnect();
  }, []);
  return [ref, largura];
}

// --- linhas no tempo ----------------------------------------------------------------------------

export interface Serie {
  id: string;
  nome: string;
  cor: string;
  pontos: { data: string; valor: number | null }[];
}

export interface Referencia {
  nome: string;
  valor: number;
}

export function GraficoLinhas({
  series,
  referencias = [],
  formatar,
  formatarEixo: formatarEixoDado,
  eixoReais = false,
  altura = 260,
  incluirZero = false,
  descricao,
}: {
  series: Serie[];
  referencias?: Referencia[];
  formatar: (v: number) => string;
  formatarEixo?: (v: number) => string;
  /** Eixo em reais: compacto, com mais casas se o compacto repetir rótulo. */
  eixoReais?: boolean;
  altura?: number;
  incluirZero?: boolean;
  descricao: string;
}) {
  const [caixa, largura] = useLargura<HTMLDivElement>();
  const [indice, setIndice] = useState<number | null>(null);
  const idTooltip = useId();
  const datas = [...new Set(series.flatMap((s) => s.pontos.map((p) => p.data)))].sort();
  const valores = [...series.flatMap((s) => s.pontos.map((p) => p.valor)), ...referencias.map((r) => r.valor)].filter(
    (v): v is number => v !== null,
  );
  const W = Math.max(largura, 320);
  const M = { topo: 14, base: 30, esq: 66, dir: 128 };
  if (!datas.length || !valores.length)
    return (
      <div ref={caixa} className="grafico-vazio">
        Sem medições no período.
      </div>
    );
  const minV = incluirZero ? Math.min(0, ...valores) : Math.min(...valores);
  const maxV = Math.max(...valores);
  const folga = incluirZero ? 0 : (maxV - minV || Math.abs(maxV) || 1) * 0.08;
  const marcas = ticks(minV - folga, maxV + folga, 4);
  const y = escala([marcas[0], marcas.at(-1) ?? marcas[0]], [altura - M.base, M.topo]);
  const formatarEixo = formatarEixoDado ?? (eixoReais ? reaisDoEixo(marcas) : formatar);
  const x = escala([diaDoAno(datas[0]), diaDoAno(datas.at(-1) ?? datas[0])], [M.esq + 8, W - M.dir]);
  const xs = datas.map((d) => x(diaDoAno(d)));

  const caminhos = series.map((s) => {
    let d = "";
    let aberto = false;
    for (const data of datas) {
      const p = s.pontos.find((q) => q.data === data);
      if (!p || p.valor === null) {
        aberto = false;
        continue;
      }
      d += `${aberto ? "L" : "M"} ${x(diaDoAno(data)).toFixed(1)} ${y(p.valor).toFixed(1)} `;
      aberto = true;
    }
    return d.trim();
  });
  // rótulo direto no fim de cada linha — só se nenhum colidir; senão, legenda e tooltip bastam
  const fins = series
    .map((s) => {
      const p = [...s.pontos].reverse().find((q) => q.valor !== null);
      return p && p.valor !== null ? { s, px: x(diaDoAno(p.data)), py: y(p.valor), valor: p.valor } : null;
    })
    .filter((f): f is NonNullable<typeof f> => !!f);
  const ordenados = [...fins].sort((a, b) => a.py - b.py);
  const colidem = ordenados.some((f, k) => k > 0 && f.py - ordenados[k - 1].py < 16);
  const passoX = Math.max(1, Math.ceil(datas.length / Math.max(2, Math.floor((W - M.esq - M.dir) / 64))));

  function mover(ev: React.PointerEvent<SVGRectElement>) {
    const r = (ev.currentTarget.ownerSVGElement ?? ev.currentTarget).getBoundingClientRect();
    const px = ev.clientX - r.left;
    let melhor = 0;
    xs.forEach((v, k) => {
      if (Math.abs(v - px) < Math.abs(xs[melhor] - px)) melhor = k;
    });
    setIndice(melhor);
  }
  function teclado(ev: KeyboardEvent<SVGSVGElement>) {
    if (ev.key === "ArrowLeft") setIndice((i) => Math.max(0, (i ?? datas.length) - 1));
    else if (ev.key === "ArrowRight") setIndice((i) => Math.min(datas.length - 1, (i ?? -1) + 1));
    else if (ev.key === "Escape") setIndice(null);
    else return;
    ev.preventDefault();
  }

  const dataAtual = indice !== null ? datas[indice] : null;
  return (
    <div ref={caixa} className="grafico-linhas">
      {series.length > 1 && (
        <ul className="legenda-grafico" aria-label="Legenda">
          {series.map((s) => (
            <li key={s.id}>
              <svg width="18" height="8" aria-hidden="true">
                <line x1="1" y1="4" x2="17" y2="4" stroke={s.cor} strokeWidth="2.5" strokeLinecap="round" />
              </svg>
              {s.nome}
            </li>
          ))}
          {referencias.map((r) => (
            <li key={r.nome} className="legenda-referencia">
              <svg width="18" height="8" aria-hidden="true">
                <line x1="1" y1="4" x2="17" y2="4" className="linha-referencia" />
              </svg>
              {r.nome}
            </li>
          ))}
        </ul>
      )}
      <svg
        width={W}
        height={altura}
        role="img"
        aria-label={descricao}
        aria-describedby={dataAtual ? idTooltip : undefined}
        tabIndex={0}
        onKeyDown={teclado}
        onFocus={() => setIndice((i) => i ?? datas.length - 1)}
        onBlur={() => setIndice(null)}
        className="grafico-svg"
      >
        {marcas.map((t) => (
          <g key={t}>
            <line x1={M.esq} x2={W - M.dir + 8} y1={y(t)} y2={y(t)} className={t === 0 ? "eixo" : "grade"} />
            <text x={M.esq - 8} y={y(t) + 4} className="marca-eixo" textAnchor="end">
              {formatarEixo(t)}
            </text>
          </g>
        ))}
        {datas.map((d, k) =>
          k % passoX === 0 || k === datas.length - 1 ? (
            <text key={d} x={xs[k]} y={altura - 8} className="marca-eixo" textAnchor="middle">
              {mesAno(d)}
            </text>
          ) : null,
        )}
        {referencias.map((r) => {
          // o rótulo da referência vai na margem direita, fora dos dados; volta para dentro
          // só se ali disputar lugar com o rótulo direto de uma série
          const py = y(r.valor);
          const naMargem = colidem || fins.every((f) => Math.abs(f.py - py) >= 16);
          return (
            <g key={r.nome}>
              <line x1={M.esq} x2={W - M.dir + 8} y1={py} y2={py} className="linha-referencia" />
              <text x={naMargem ? W - M.dir + 14 : M.esq + 6} y={naMargem ? py + 4 : py - 6} className="rotulo-referencia">
                {r.nome} {formatar(r.valor)}
              </text>
            </g>
          );
        })}
        {series.map((s, k) => (
          <path key={s.id} d={caminhos[k]} fill="none" stroke={s.cor} strokeWidth={2} strokeLinejoin="round" strokeLinecap="round" />
        ))}
        {fins.map((f) => (
          <circle key={f.s.id} cx={f.px} cy={f.py} r={4} fill={f.s.cor} className="marcador" />
        ))}
        {!colidem &&
          fins.map((f) => (
            <text key={f.s.id} x={f.px + 10} y={f.py + 4} className="rotulo-direto">
              <tspan className="rotulo-direto-valor">{formatar(f.valor)}</tspan>
              {series.length > 1 && <tspan className="rotulo-direto-nome"> {f.s.nome}</tspan>}
            </text>
          ))}
        {dataAtual && (
          <g className="mira" aria-hidden="true">
            <line x1={xs[indice ?? 0]} x2={xs[indice ?? 0]} y1={M.topo} y2={altura - M.base} />
            {series.map((s) => {
              const p = s.pontos.find((q) => q.data === dataAtual);
              return p && p.valor !== null ? <circle key={s.id} cx={xs[indice ?? 0]} cy={y(p.valor)} r={4.5} fill={s.cor} className="marcador" /> : null;
            })}
          </g>
        )}
        <rect
          x={M.esq}
          y={M.topo}
          width={Math.max(0, W - M.esq - M.dir + 8)}
          height={altura - M.topo - M.base}
          fill="transparent"
          onPointerMove={mover}
          onPointerLeave={() => setIndice(null)}
        />
      </svg>
      {dataAtual && (
        <div
          id={idTooltip}
          role="status"
          className="tooltip-grafico"
          style={{ left: Math.min(xs[indice ?? 0] + 14, W - 210), top: M.topo + (series.length > 1 ? 30 : 4) }}
        >
          <p className="tooltip-data">{dataBr(dataAtual)}</p>
          {series.map((s) => {
            const p = s.pontos.find((q) => q.data === dataAtual);
            return (
              <p key={s.id} className="tooltip-linha">
                <svg width="14" height="8" aria-hidden="true">
                  <line x1="1" y1="4" x2="13" y2="4" stroke={s.cor} strokeWidth="2.5" strokeLinecap="round" />
                </svg>
                <strong>{p && p.valor !== null ? formatar(p.valor) : "—"}</strong>
                <span>{s.nome}</span>
              </p>
            );
          })}
        </div>
      )}
    </div>
  );
}

// --- quadrante IDP × IDC ------------------------------------------------------------------------

export interface PontoQuadrante {
  id: string;
  nome: string;
  idp: number;
  idc: number;
  farol: Farol;
}

export function GraficoQuadrante({
  pontos,
  formatar,
  aoSelecionar,
  altura = 300,
}: {
  pontos: PontoQuadrante[];
  formatar: (v: number) => string;
  aoSelecionar: (id: string) => void;
  altura?: number;
}) {
  const [caixa, largura] = useLargura<HTMLDivElement>();
  const [ativo, setAtivo] = useState<string | null>(null);
  const W = Math.max(largura, 300);
  const M = { topo: 16, base: 40, esq: 52, dir: 24 };
  if (!pontos.length)
    return (
      <div ref={caixa} className="grafico-vazio">
        Nenhum projeto com IDC e IDP no período.
      </div>
    );
  const xsV = pontos.map((p) => p.idp);
  const ysV = pontos.map((p) => p.idc);
  const dominio = (vs: number[]): [number, number] => [Math.min(0.8, Math.min(...vs) - 0.05), Math.max(1.15, Math.max(...vs) + 0.05)];
  const mx = ticks(...dominio(xsV), 5);
  const my = ticks(...dominio(ysV), 5);
  const x = escala([mx[0], mx.at(-1) ?? 1], [M.esq, W - M.dir]);
  const y = escala([my[0], my.at(-1) ?? 1], [altura - M.base, M.topo]);
  const rotular = pontos.length <= 8;
  const foco = pontos.find((p) => p.id === ativo);
  return (
    <div ref={caixa} className="grafico-quadrante">
      <svg width={W} height={altura} role="img" aria-label="Projetos por IDP (prazo) e IDC (custo)" className="grafico-svg">
        {my.map((t) => (
          <g key={`y${t}`}>
            <line x1={M.esq} x2={W - M.dir} y1={y(t)} y2={y(t)} className="grade" />
            <text x={M.esq - 8} y={y(t) + 4} className="marca-eixo" textAnchor="end">
              {formatar(t)}
            </text>
          </g>
        ))}
        {mx.map((t) => (
          <g key={`x${t}`}>
            <line x1={x(t)} x2={x(t)} y1={M.topo} y2={altura - M.base} className="grade" />
            <text x={x(t)} y={altura - M.base + 16} className="marca-eixo" textAnchor="middle">
              {formatar(t)}
            </text>
          </g>
        ))}
        <line x1={x(1)} x2={x(1)} y1={M.topo} y2={altura - M.base} className="linha-referencia" />
        <line x1={M.esq} x2={W - M.dir} y1={y(1)} y2={y(1)} className="linha-referencia" />
        <text x={x(1) + 6} y={M.topo + 10} className="rotulo-referencia">
          IDP 1,00 · no prazo
        </text>
        <text x={M.esq + 6} y={y(1) - 6} className="rotulo-referencia">
          IDC 1,00 · no custo
        </text>
        <text x={M.esq + 6} y={altura - M.base - 8} className="rotulo-quadrante">
          atrasado e acima do custo
        </text>
        <text x={W - M.dir - 6} y={M.topo + 26} className="rotulo-quadrante" textAnchor="end">
          adiantado e abaixo do custo
        </text>
        <text x={(M.esq + W - M.dir) / 2} y={altura - 6} className="titulo-eixo" textAnchor="middle">
          IDP — prazo (VA / VP)
        </text>
        <text x={14} y={(M.topo + altura - M.base) / 2} className="titulo-eixo" textAnchor="middle" transform={`rotate(-90 14 ${(M.topo + altura - M.base) / 2})`}>
          IDC — custo (VA / CR)
        </text>
        {pontos.map((p) => (
          <g
            key={p.id}
            className={`ponto-quadrante farol-ponto-${p.farol}${ativo === p.id ? " ponto-ativo" : ""}`}
            tabIndex={0}
            role="button"
            aria-label={`${p.nome}: IDC ${formatar(p.idc)}, IDP ${formatar(p.idp)}, ${FAROL[p.farol].rotulo}`}
            onPointerEnter={() => setAtivo(p.id)}
            onPointerLeave={() => setAtivo(null)}
            onFocus={() => setAtivo(p.id)}
            onBlur={() => setAtivo(null)}
            onClick={() => aoSelecionar(p.id)}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                aoSelecionar(p.id);
              }
            }}
          >
            <circle cx={x(p.idp)} cy={y(p.idc)} r={14} fill="transparent" />
            <circle cx={x(p.idp)} cy={y(p.idc)} r={6.5} className="ponto" />
            {rotular && (
              <text x={x(p.idp) + 11} y={y(p.idc) + 4} className="rotulo-ponto">
                {p.nome}
              </text>
            )}
          </g>
        ))}
      </svg>
      {foco && (
        <div className="tooltip-grafico" role="status" style={{ left: Math.min(x(foco.idp) + 16, W - 220), top: Math.max(4, y(foco.idc) - 70) }}>
          <p className="tooltip-data">{foco.nome}</p>
          <p className="tooltip-linha">
            <strong>{formatar(foco.idc)}</strong>
            <span>IDC</span>
          </p>
          <p className="tooltip-linha">
            <strong>{formatar(foco.idp)}</strong>
            <span>IDP</span>
          </p>
          <p className="tooltip-linha">
            <SeloFarol farol={foco.farol} />
          </p>
        </div>
      )}
    </div>
  );
}

// --- barras divergentes (VNT) -------------------------------------------------------------------

export interface ItemBarra {
  id: string;
  nome: string;
  valor: number | null;
  detalhe?: string;
}

/** Barra com a ponta do dado arredondada (4 px) e a base reta, crescendo do zero. */
function caminhoBarra(x0: number, x1: number, yTopo: number, altura: number): string {
  const r = Math.min(4, Math.abs(x1 - x0), altura / 2);
  if (x1 >= x0)
    return `M ${x0} ${yTopo} H ${x1 - r} Q ${x1} ${yTopo} ${x1} ${yTopo + r} V ${yTopo + altura - r} Q ${x1} ${yTopo + altura} ${x1 - r} ${yTopo + altura} H ${x0} Z`;
  return `M ${x0} ${yTopo} H ${x1 + r} Q ${x1} ${yTopo} ${x1} ${yTopo + r} V ${yTopo + altura - r} Q ${x1} ${yTopo + altura} ${x1 + r} ${yTopo + altura} H ${x0} Z`;
}

export function BarrasDivergentes({
  itens,
  formatar,
  aoSelecionar,
  rotuloNegativo,
  rotuloPositivo,
}: {
  itens: ItemBarra[];
  formatar: (v: number) => string;
  aoSelecionar: (id: string) => void;
  rotuloNegativo: string;
  rotuloPositivo: string;
}) {
  const [caixa, largura] = useLargura<HTMLDivElement>();
  const [ativo, setAtivo] = useState<string | null>(null);
  const W = Math.max(largura, 300);
  const linha = 36;
  const espessura = 16;
  const M = { topo: 28, base: 8, esq: Math.min(170, W * 0.32), dir: 16 };
  const ordenados = [...itens].sort((a, b) => (a.valor ?? Infinity) - (b.valor ?? Infinity));
  const absMax = Math.max(1, ...ordenados.map((i) => Math.abs(i.valor ?? 0))) * 1.25;
  const x = escala([-absMax, absMax], [M.esq + 70, W - M.dir - 70]);
  const altura = M.topo + ordenados.length * linha + M.base;
  if (!itens.length)
    return (
      <div ref={caixa} className="grafico-vazio">
        Nenhum projeto no recorte.
      </div>
    );
  return (
    <div ref={caixa} className="grafico-barras">
      <svg width={W} height={altura} role="img" aria-label="Variação no término por projeto" className="grafico-svg">
        <text x={x(0) - 8} y={14} className="rotulo-referencia" textAnchor="end">
          ← {rotuloNegativo}
        </text>
        <text x={x(0) + 8} y={14} className="rotulo-referencia">
          {rotuloPositivo} →
        </text>
        <line x1={x(0)} x2={x(0)} y1={M.topo - 6} y2={altura - M.base} className="eixo" />
        {ordenados.map((it, k) => {
          const yTopo = M.topo + k * linha + (linha - espessura) / 2;
          const v = it.valor;
          return (
            <g
              key={it.id}
              className={`barra-linha${ativo === it.id ? " barra-ativa" : ""}`}
              tabIndex={0}
              role="button"
              aria-label={`${it.nome}: ${v === null ? "sem medição" : formatar(v)}`}
              onPointerEnter={() => setAtivo(it.id)}
              onPointerLeave={() => setAtivo(null)}
              onFocus={() => setAtivo(it.id)}
              onBlur={() => setAtivo(null)}
              onClick={() => aoSelecionar(it.id)}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault();
                  aoSelecionar(it.id);
                }
              }}
            >
              <rect x={0} y={M.topo + k * linha} width={W} height={linha} fill="transparent" />
              <text x={M.esq - 10} y={yTopo + espessura / 2 + 4} className="rotulo-barra" textAnchor="end">
                {it.nome.length > 24 ? `${it.nome.slice(0, 23)}…` : it.nome}
              </text>
              {v === null ? (
                <text x={x(0) + 8} y={yTopo + espessura / 2 + 4} className="marca-eixo">
                  sem medição
                </text>
              ) : (
                <>
                  <path d={caminhoBarra(x(0), x(v), yTopo, espessura)} className={v < 0 ? "barra-negativa" : "barra-positiva"} />
                  <text
                    x={v < 0 ? x(v) - 8 : x(v) + 8}
                    y={yTopo + espessura / 2 + 4}
                    className="valor-barra"
                    textAnchor={v < 0 ? "end" : "start"}
                  >
                    {formatar(v)}
                  </text>
                </>
              )}
            </g>
          );
        })}
      </svg>
      {ativo &&
        (() => {
          const it = ordenados.find((i) => i.id === ativo);
          const k = ordenados.findIndex((i) => i.id === ativo);
          return it?.detalhe ? (
            <div className="tooltip-grafico" role="status" style={{ left: M.esq, top: M.topo + (k + 1) * linha }}>
              <p className="tooltip-data">{it.nome}</p>
              <p className="tooltip-linha tooltip-texto">{it.detalhe}</p>
            </div>
          ) : null;
        })()}
    </div>
  );
}

// --- sparkline e medidor ------------------------------------------------------------------------

export function Sparkline({ valores, referencia }: { valores: (number | null)[]; referencia?: number }) {
  const vs = valores.filter((v): v is number => v !== null);
  if (vs.length < 2) return null;
  const W = 96;
  const H = 30;
  const todos = referencia !== undefined ? [...vs, referencia] : vs;
  const y = escala([Math.min(...todos), Math.max(...todos)], [H - 4, 4]);
  const x = escala([0, vs.length - 1], [3, W - 5]);
  const d = vs.map((v, k) => `${k ? "L" : "M"} ${x(k).toFixed(1)} ${y(v).toFixed(1)}`).join(" ");
  return (
    <svg width={W} height={H} className="sparkline" aria-hidden="true">
      {referencia !== undefined && <line x1={0} x2={W} y1={y(referencia)} y2={y(referencia)} className="sparkline-referencia" />}
      <path d={d} fill="none" className="sparkline-linha" />
      <circle cx={x(vs.length - 1)} cy={y(vs.at(-1) ?? 0)} r={3} className="sparkline-ponto" />
    </svg>
  );
}

/** Medidor: o preenchimento sobre um trilho do mesmo tom, mais claro. */
export function Medidor({ valor, marca, rotulo }: { valor: number; marca?: number; rotulo: string }) {
  const v = Math.max(0, Math.min(1, valor));
  return (
    <span className="medidor" role="meter" aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(v * 100)} aria-label={rotulo}>
      <span className="medidor-trilho">
        <span className="medidor-cheio" style={{ width: `${v * 100}%` }} />
        {marca !== undefined && <span className="medidor-marca" style={{ left: `${Math.max(0, Math.min(1, marca)) * 100}%` }} />}
      </span>
    </span>
  );
}

/** Rola até o elemento quando a condição fica verdadeira (abrir o projeto em foco). */
export function useRolarQuando(cond: boolean): React.RefObject<HTMLElement | null> {
  const ref = useRef<HTMLElement | null>(null);
  useEffect(() => {
    if (cond) ref.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, [cond]);
  return ref;
}

// --- marcos: data-base × previsto/realizado ------------------------------------------------------

export interface MarcoGrafico {
  codigo: string;
  nome: string;
  contratual: boolean;
  data_base: string;
  previsto: string | null;
  concluido_em: string | null;
  deslize_dias: number;
  vencido: boolean;
  farol: Farol;
}

const DIA = 86_400_000;
const dia = (iso: string) => Date.parse(`${iso}T00:00:00Z`) / DIA;

/** Um marco por linha: o traço é a data-base, o círculo é onde ele está — vazado se previsto,
 * cheio se realizado. A cor diz a direção (atraso × no prazo) e o número diz quanto. */
export function GraficoMarcos({ marcos, hoje, formatarData }: { marcos: MarcoGrafico[]; hoje: string; formatarData: (iso: string) => string }) {
  const [caixa, largura] = useLargura<HTMLDivElement>();
  const [ativo, setAtivo] = useState<string | null>(null);
  const W = Math.max(largura, 320);
  const estreito = W < 560;
  const M = { topo: 26, base: 30, esq: estreito ? 64 : 210, dir: 64 };
  const LINHA = 34;
  const altura = M.topo + M.base + marcos.length * LINHA;
  if (!marcos.length) return <div ref={caixa} className="grafico-vazio">Nenhum marco registrado.</div>;
  const atual = (m: MarcoGrafico) => m.concluido_em ?? m.previsto ?? m.data_base;
  const dias = [...marcos.flatMap((m) => [dia(m.data_base), dia(atual(m))]), dia(hoje)];
  const [d0, d1] = [Math.min(...dias) - 12, Math.max(...dias) + 12];
  const x = escala([d0, d1], [M.esq, W - M.dir]);
  const yDe = (i: number) => M.topo + i * LINHA + LINHA / 2;
  // começo de cada mês no domínio; afinado para não amontoar
  const meses: string[] = [];
  const inicio = new Date(d0 * DIA);
  for (let c = new Date(Date.UTC(inicio.getUTCFullYear(), inicio.getUTCMonth() + 1, 1)); c.getTime() / DIA <= d1; c.setUTCMonth(c.getUTCMonth() + 1)) meses.push(c.toISOString().slice(0, 10));
  const passo = Math.max(1, Math.ceil(meses.length / Math.max(2, Math.floor((W - M.esq - M.dir) / 70))));
  const foco = marcos.find((m) => m.codigo === ativo);
  const iFoco = foco ? marcos.indexOf(foco) : -1;
  return (
    <div ref={caixa} className="grafico-marcos">
      <ul className="legenda-grafico" aria-label="Legenda">
        <li>
          <svg width="14" height="14" aria-hidden="true">
            <line x1="7" x2="7" y1="1" y2="13" className="marco-base" />
          </svg>
          data-base
        </li>
        <li>
          <svg width="14" height="14" aria-hidden="true">
            <circle cx="7" cy="7" r="4.5" className="marco-previsto marco-atraso" />
          </svg>
          previsto
        </li>
        <li>
          <svg width="14" height="14" aria-hidden="true">
            <circle cx="7" cy="7" r="5" className="marco-realizado marco-no-prazo" />
          </svg>
          realizado
        </li>
        <li className="legenda-cor">
          <span className="amostra amostra-atraso" aria-hidden="true" /> atraso
          <span className="amostra amostra-no-prazo" aria-hidden="true" /> no prazo
        </li>
      </ul>
      <svg width={W} height={altura} role="img" aria-label="Marcos: data-base e onde cada um está" className="grafico-svg">
        {meses.map((m, k) =>
          k % passo === 0 ? (
            <g key={m}>
              <line x1={x(dia(m))} x2={x(dia(m))} y1={M.topo - 6} y2={altura - M.base} className="grade" />
              <text x={x(dia(m))} y={altura - 10} className="marca-eixo" textAnchor="middle">
                {mesAno(m)}
              </text>
            </g>
          ) : null,
        )}
        <line x1={x(dia(hoje))} x2={x(dia(hoje))} y1={M.topo - 14} y2={altura - M.base} className="linha-referencia" />
        <text x={x(dia(hoje))} y={M.topo - 16} className="rotulo-referencia" textAnchor="middle">
          hoje
        </text>
        {marcos.map((m, i) => {
          const y = yDe(i);
          const xb = x(dia(m.data_base));
          const xa = x(dia(atual(m)));
          const direcao = m.deslize_dias > 0 || m.vencido ? "marco-atraso" : "marco-no-prazo";
          const deslize = m.deslize_dias === 0 ? "no prazo" : `${m.deslize_dias > 0 ? "+" : "−"}${Math.abs(m.deslize_dias)} d`;
          return (
            <g
              key={m.codigo}
              className={`linha-marco${ativo === m.codigo ? " linha-marco-ativa" : ""}`}
              tabIndex={0}
              aria-label={`${m.codigo} ${m.nome}${m.contratual ? ", contratual" : ""}: base ${formatarData(m.data_base)}, ${m.concluido_em ? `realizado ${formatarData(m.concluido_em)}` : m.previsto ? `previsto ${formatarData(m.previsto)}` : "sem posição"}, ${deslize}`}
              onPointerEnter={() => setAtivo(m.codigo)}
              onPointerLeave={() => setAtivo(null)}
              onFocus={() => setAtivo(m.codigo)}
              onBlur={() => setAtivo(null)}
            >
              <rect x={0} y={y - LINHA / 2} width={W} height={LINHA} fill="transparent" />
              <text x={8} y={y + 4} className="rotulo-marco">
                <tspan className="rotulo-marco-codigo">{m.codigo}</tspan>
                {!estreito && <tspan dx={6}>{m.nome.length > 22 ? `${m.nome.slice(0, 21)}…` : m.nome}</tspan>}
              </text>
              {m.contratual && (
                <text x={8} y={y + 16} className="rotulo-contratual">
                  contratual
                </text>
              )}
              {xa !== xb && <line x1={xb} x2={xa} y1={y} y2={y} className={`marco-traco ${direcao}`} />}
              <line x1={xb} x2={xb} y1={y - 8} y2={y + 8} className="marco-base" />
              <circle cx={xa} cy={y} r={m.concluido_em ? 6 : 5.5} className={`${m.concluido_em ? "marco-realizado" : "marco-previsto"} ${direcao}`} />
              <text x={W - M.dir + 10} y={y + 4} className="rotulo-deslize">
                {deslize}
              </text>
            </g>
          );
        })}
      </svg>
      {foco && (
        <div className="tooltip-grafico" role="status" style={{ left: Math.min(x(dia(atual(foco))) + 16, W - 230), top: Math.max(4, yDe(iFoco) - 40) }}>
          <p className="tooltip-data">
            {foco.codigo} — {foco.nome}
            {foco.contratual ? " · contratual" : ""}
          </p>
          <p className="tooltip-linha">
            <strong>{formatarData(foco.data_base)}</strong>
            <span>data-base</span>
          </p>
          <p className="tooltip-linha">
            <strong>{foco.concluido_em ? formatarData(foco.concluido_em) : foco.previsto ? formatarData(foco.previsto) : "—"}</strong>
            <span>{foco.concluido_em ? "realizado" : "previsto"}</span>
          </p>
          <p className="tooltip-linha">
            <SeloFarol farol={foco.farol} />
            {foco.vencido && <span>vencido sem conclusão</span>}
          </p>
        </div>
      )}
    </div>
  );
}
