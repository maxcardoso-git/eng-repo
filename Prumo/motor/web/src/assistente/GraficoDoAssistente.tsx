import { useNavigate } from "react-router";
import { BarrasDivergentes, CartaoGrafico, GraficoLinhas, GraficoMarcos, GraficoQuadrante } from "../painel/Graficos";
import { dataBr, indice, pct, reais, reaisCheio } from "../painel/formato";
import type { GraficoAssistente } from "../tipos";

// A paleta validada do painel (ΔE CVD ≥ 19 entre vizinhas, contraste ≥ 3:1): a mesma cor diz a
// mesma série nas duas telas.
const COR = { s1: "#006aa7", s2: "#e8622c", s3: "#c5188b" };
const RAMPA = ["#ffffff", "#dceaf5", "#b4d3ec", "#7fb2dc", "#3f88c2", "#006aa7"];

function TabelaSimples({ cabecalho, linhas }: { cabecalho: string[]; linhas: (string | number)[][] }) {
  return (
    <table className="tabela tabela-compacta">
      <thead>
        <tr>
          {cabecalho.map((c, k) => (
            <th key={c} scope="col" className={k ? "num" : undefined}>
              {c}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {linhas.map((l) => (
          <tr key={String(l[0])}>
            {l.map((v, k) => (
              <td key={k} className={k ? "num" : undefined}>
                {v}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

/** Um gráfico da resposta do assistente: os dados vieram do registro, não do modelo. */
export function GraficoDoAssistente({ g }: { g: GraficoAssistente }) {
  const navegar = useNavigate();
  const abrir = (slug: string) => navegar(`/painel?foco=${encodeURIComponent(slug)}`);
  let corpo: React.ReactNode = null;
  let tabela: React.ReactNode = null;
  switch (g.tipo) {
    case "curva_s": {
      const p = g.dados.pontos;
      corpo = (
        <GraficoLinhas
          series={[
            { id: "vp", nome: "VP", cor: COR.s1, pontos: p.map((x) => ({ data: x.data, valor: x.vp })) },
            { id: "va", nome: "VA", cor: COR.s2, pontos: p.map((x) => ({ data: x.data, valor: x.va })) },
            { id: "cr", nome: "CR", cor: COR.s3, pontos: p.map((x) => ({ data: x.data, valor: x.cr })) },
          ]}
          referencias={[{ nome: "ONT", valor: g.dados.ont }]}
          formatar={reaisCheio}
          eixoReais
          descricao={`Curva S: VP, VA e CR acumulados em ${p.length} datas de corte, contra o ONT de ${reaisCheio(g.dados.ont)}`}
        />
      );
      tabela = (
        <TabelaSimples
          cabecalho={["Data de corte", "VP", "VA", "CR"]}
          linhas={p.map((x) => [dataBr(x.data), reaisCheio(x.vp), reaisCheio(x.va), reaisCheio(x.cr)])}
        />
      );
      break;
    }
    case "indices": {
      const p = g.dados.pontos;
      const lim = g.dados.limiares;
      corpo = (
        <GraficoLinhas
          series={[
            { id: "idc", nome: "IDC", cor: COR.s1, pontos: p.map((x) => ({ data: x.data, valor: x.idc })) },
            { id: "idp", nome: "IDP", cor: COR.s2, pontos: p.map((x) => ({ data: x.data, valor: x.idp })) },
          ]}
          referencias={[
            { nome: "atenção", valor: lim.idc_atencao },
            { nome: "bloqueio", valor: lim.idc_bloqueio },
          ]}
          formatar={indice}
          descricao={`IDC e IDP em ${p.length} datas de corte, com os limiares de atenção ${indice(lim.idc_atencao)} e bloqueio ${indice(lim.idc_bloqueio)}`}
        />
      );
      tabela = <TabelaSimples cabecalho={["Data de corte", "IDC", "IDP"]} linhas={p.map((x) => [dataBr(x.data), indice(x.idc), indice(x.idp)])} />;
      break;
    }
    case "vnt_portfolio": {
      const itens = g.dados.itens;
      corpo = (
        <BarrasDivergentes
          itens={itens.map((x) => ({ id: x.projeto, nome: x.nome, valor: x.vnt }))}
          formatar={(v) => reais(v, true)}
          aoSelecionar={abrir}
          rotuloNegativo="estoura o ONT"
          rotuloPositivo="sobra no ONT"
        />
      );
      tabela = <TabelaSimples cabecalho={["Projeto", "VNT"]} linhas={itens.map((x) => [x.nome, reaisCheio(x.vnt)])} />;
      break;
    }
    case "quadrante_portfolio": {
      const p = g.dados.pontos;
      corpo = (
        <GraficoQuadrante
          pontos={p.map((x) => ({ id: x.projeto, nome: x.nome, idc: x.idc, idp: x.idp, farol: x.farol }))}
          formatar={indice}
          aoSelecionar={abrir}
        />
      );
      tabela = <TabelaSimples cabecalho={["Projeto", "IDC", "IDP"]} linhas={p.map((x) => [x.nome, indice(x.idc), indice(x.idp)])} />;
      break;
    }
    case "marcos": {
      corpo = <GraficoMarcos marcos={g.dados.marcos} hoje={g.dados.hoje} formatarData={dataBr} />;
      tabela = (
        <TabelaSimples
          cabecalho={["Marco", "Data-base", "Onde está", "Deslize (dias)"]}
          linhas={g.dados.marcos.map((m) => [
            `${m.codigo} · ${m.nome}${m.contratual ? " (contratual)" : ""}`,
            dataBr(m.data_base),
            m.concluido_em ? `concluído ${dataBr(m.concluido_em)}` : m.previsto ? `previsto ${dataBr(m.previsto)}` : "—",
            m.deslize_dias,
          ])}
        />
      );
      break;
    }
    case "riscos": {
      const itens = g.dados.itens;
      const naCelula = (pp: number, ii: number) => itens.filter((x) => x.p === pp && x.i === ii).map((x) => x.codigo);
      const alta = (pp: number, ii: number) => pp * ii >= 12 || ii >= 4;
      corpo = (
        <div className="matriz-pi" role="img" aria-label={`Matriz de probabilidade por impacto: ${itens.map((x) => `${x.codigo} P${x.p} I${x.i}`).join(", ")}`}>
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
                  <span
                    key={ii}
                    className={`matriz-celula${alta(pp, ii) ? " matriz-alta" : ""}${n >= 3 ? " matriz-escura" : ""}`}
                    style={{ background: RAMPA[n] }}
                  >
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
      );
      tabela = <TabelaSimples cabecalho={["Risco", "P", "I", "Zona"]} linhas={itens.map((x) => [x.codigo, x.p, x.i, x.alto ? "alta" : "—"])} />;
      break;
    }
    case "reserva": {
      const p = g.dados.pontos;
      corpo = (
        <GraficoLinhas
          series={[
            { id: "consumo", nome: "Reserva", cor: COR.s3, pontos: p.map((x) => ({ data: x.data, valor: x.consumo })) },
            { id: "avanco", nome: "Avanço", cor: COR.s1, pontos: p.map((x) => ({ data: x.data, valor: x.avanco })) },
          ]}
          formatar={pct}
          incluirZero
          descricao="Contingência consumida contra o avanço do VA, em percentual"
        />
      );
      tabela = (
        <TabelaSimples cabecalho={["Data de corte", "Reserva consumida", "Avanço"]} linhas={p.map((x) => [dataBr(x.data), pct(x.consumo), pct(x.avanco)])} />
      );
      break;
    }
  }
  return (
    <div className="assistente-grafico">
      <CartaoGrafico titulo={g.titulo} subtitulo={g.subtitulo} tabela={tabela}>
        {corpo}
      </CartaoGrafico>
      {g.fontes.length > 0 && (
        <p className="assistente-grafico-fonte">
          Dados de{" "}
          {g.fontes.map(([rotulo, link], k) => (
            <span key={link}>
              {k ? ", " : ""}
              <a
                href={link}
                onClick={(e) => {
                  e.preventDefault();
                  navegar(link);
                }}
              >
                {rotulo}
              </a>
            </span>
          ))}
        </p>
      )}
    </div>
  );
}
