import type { EventoAssistente, GraficoAssistente, PerguntaAssistente } from "../tipos";

export type Bloco = { tipo: "texto"; texto: string } | { tipo: "grafico"; grafico: GraficoAssistente };

export interface MensagemConversa {
  id: string;
  papel: "usuario" | "assistente";
  /** O texto corrido: a pergunta, ou a resposta sem os gráficos (é o que volta como histórico). */
  texto: string;
  /** Na resposta, texto e gráficos na ordem em que chegaram. */
  blocos: Bloco[];
  consultas: string[];
  fontes: { rotulo: string; link: string }[];
  semFonte: string[];
  estado: "consultando" | "escrevendo" | "pronto" | "erro" | "parado";
  erro?: string;
}

export const MAX_PARES_NO_HISTORICO = 10;

export function pergunta(id: string, texto: string): MensagemConversa {
  return { id, papel: "usuario", texto, blocos: [], consultas: [], fontes: [], semFonte: [], estado: "pronto" };
}

export function resposta(id: string): MensagemConversa {
  return { id, papel: "assistente", texto: "", blocos: [], consultas: [], fontes: [], semFonte: [], estado: "consultando" };
}

/** A resposta depois de um evento do streaming. Texto que chega depois de um gráfico abre bloco novo. */
export function aplicar(m: MensagemConversa, e: EventoAssistente): MensagemConversa {
  switch (e.tipo) {
    case "texto": {
      const ultimo = m.blocos.at(-1);
      const blocos: Bloco[] =
        ultimo?.tipo === "texto"
          ? [...m.blocos.slice(0, -1), { tipo: "texto", texto: ultimo.texto + e.texto }]
          : [...m.blocos, { tipo: "texto", texto: e.texto }];
      return { ...m, blocos, texto: m.texto + e.texto, estado: "escrevendo" };
    }
    case "consulta":
      return { ...m, consultas: [...m.consultas, e.rotulo], estado: "consultando" };
    case "grafico":
      return { ...m, blocos: [...m.blocos, { tipo: "grafico", grafico: e.grafico }] };
    case "fim":
      return { ...m, fontes: e.fontes, semFonte: e.sem_fonte, estado: "pronto" };
    case "erro":
      return { ...m, estado: "erro", erro: e.mensagem };
    default:
      return m;
  }
}

/** O que vai para a API: as trocas que terminaram (as que falharam ficam de fora, com a pergunta
 * delas), as últimas primeiro a sair, e a pergunta nova no fim. */
export function historico(mensagens: MensagemConversa[], nova: string): PerguntaAssistente["mensagens"] {
  const pares: PerguntaAssistente["mensagens"] = [];
  for (let k = 0; k + 1 < mensagens.length; k++) {
    const q = mensagens[k];
    const r = mensagens[k + 1];
    if (q.papel === "usuario" && r.papel === "assistente" && r.estado === "pronto" && r.texto.trim()) {
      pares.push({ papel: "usuario", texto: q.texto }, { papel: "assistente", texto: r.texto });
      k++;
    }
  }
  return [...pares.slice(-MAX_PARES_NO_HISTORICO * 2), { papel: "usuario", texto: nova }];
}
