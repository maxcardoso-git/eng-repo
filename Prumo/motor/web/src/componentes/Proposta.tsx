import { useQueryClient } from "@tanstack/react-query";
import { Bot, Quote, Sparkles, Trash2, TriangleAlert } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router";
import { api, ErroApi } from "../api";
import type { Proposta as PropostaT } from "../tipos";
import { entradaDoRascunho, FormEntrada } from "./FormEntrada";
import { FormPedido, pedidoDoRascunho } from "./FormPedido";
import { Problemas } from "./Problemas";

/** A proposta do escritório para a pessoa revisar. A triagem só classifica e extrai com trecho;
 * o rito começa quando a pessoa confirma o formulário. */
export function Proposta({ proposta, aoDescartar }: { proposta: PropostaT; aoDescartar: () => void }) {
  const navegar = useNavigate();
  const cliente = useQueryClient();
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState<ErroApi | null>(null);
  const triada = proposta.gatilho !== null;

  async function comecar(corpo: Record<string, unknown>) {
    setEnviando(true);
    setErro(null);
    try {
      const s = proposta.rito === "pedido" ? await api.iniciarPedido(corpo) : await api.iniciarEntrada(corpo);
      void cliente.invalidateQueries({ queryKey: ["projetos"] });
      void cliente.invalidateQueries({ queryKey: ["ritos"] });
      navegar(`/ritos/${s.id}`);
    } catch (e) {
      setErro(e instanceof ErroApi ? e : new ErroApi(0, String(e)));
      setEnviando(false);
    }
  }

  return (
    <section className="proposta" aria-label="Proposta do escritório">
      <header className="proposta-cabeca">
        <p className="sobrescrito">{triada ? "Proposta do escritório" : "Formulário sem triagem"}</p>
        {triada ? (
          <dl className="proposta-leitura">
            <div>
              <dt>
                <Sparkles size={13} aria-hidden="true" />
                Gatilho
              </dt>
              <dd>{proposta.gatilho}</dd>
            </div>
            {proposta.agente && (
              <div>
                <dt>
                  <Bot size={13} aria-hidden="true" />
                  Agente
                </dt>
                <dd>
                  <code>{proposta.agente.nome}</code>
                </dd>
              </div>
            )}
          </dl>
        ) : null}
        {proposta.trecho_gatilho ? (
          <blockquote className="trecho">
            <Quote size={16} className="trecho-aspas" aria-hidden="true" />
            <span className="trecho-rotulo">Do seu pedido:</span> “{proposta.trecho_gatilho}”
          </blockquote>
        ) : null}
        <p className="proposta-motivo">{proposta.motivo}</p>
        {triada && (
          <p className="cartao-ajuda">
            Triagem feita por IA, só com o que está escrito no pedido e nos arquivos — cada campo veio
            com o trecho de onde saiu. Confira tudo: nada começa sem você.
          </p>
        )}
      </header>

      {proposta.faltando.length > 0 && (
        <div className="faltando">
          <TriangleAlert size={18} className="faltando-icone" aria-hidden="true" />
          <p>Falta, para o rito começar:</p>
          <ul>
            {proposta.faltando.map((x) => (
              <li key={x}>{x}</li>
            ))}
          </ul>
        </div>
      )}

      {erro && <Problemas titulo={`O rito não começou: ${erro.message}`} itens={erro.problemas} />}

      {proposta.rito === "entrada" && proposta.entrada && (
        <FormEntrada inicial={entradaDoRascunho(proposta.entrada)} enviando={enviando} aoEnviar={(c) => void comecar(c)} />
      )}
      {proposta.rito === "pedido" && proposta.entrada && (
        <FormPedido
          projeto={String(proposta.entrada.projeto)}
          inicial={pedidoDoRascunho(proposta.entrada)}
          candidatos={proposta.candidatos ?? {}}
          enviando={enviando}
          aoEnviar={(c) => void comecar(c)}
          aoRecusar={(p) => setErro(new ErroApi(0, "corrija antes de enviar", p))}
        />
      )}
      <button type="button" className="botao-texto botao-texto-discreto" onClick={aoDescartar}>
        <Trash2 size={15} aria-hidden="true" />
        Descartar a proposta
      </button>
    </section>
  );
}
