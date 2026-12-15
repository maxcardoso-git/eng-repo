import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Archive,
  CircleCheckBig,
  Landmark,
  LoaderCircle,
  OctagonAlert,
  RotateCcw,
  Stamp,
  type LucideIcon,
} from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router";
import { api, ErroApi } from "../api";
import { usePode } from "../contexto";
import type { EstadoRito, ItemLinha, Situacao } from "../tipos";
import { iniciais, idDaRef, NOME_DO_ESTADO, NOME_DO_RITO, quando } from "../util";
import { Andamento } from "./Andamento";
import { Esqueleto } from "./Carregando";
import { CartaoPergunta } from "./CartaoPergunta";
import { Mensagem } from "./Mensagem";
import { Problemas } from "./Problemas";
import { Prumo } from "./Prumo";

/** Um rito como conversa pendurada no fio de prumo: as falas, o que está rodando, a pergunta
 * aberta — e o peso no fim, onde está a próxima jogada. */
export function RitoFio({ id, comLink = false, semCabeca = false }: { id: string; comLink?: boolean; semCabeca?: boolean }) {
  const cliente = useQueryClient();
  const q = useQuery({
    queryKey: ["rito", id],
    queryFn: () => api.rito(id),
    refetchInterval: (query) => (query.state.data?.estado === "executando" ? 1500 : false),
  });
  // o rito mudou de estado: publicou artefatos, abriu pendências — o painel do projeto relê
  const estado = q.data?.estado;
  const projeto = q.data?.projeto;
  useEffect(() => {
    if (projeto) void cliente.invalidateQueries({ queryKey: ["projeto", projeto] });
  }, [cliente, estado, projeto]);
  if (q.isPending) return <Esqueleto rotulo="Abrindo o rito" linhas={4} />;
  if (q.isError) return <Problemas titulo={`Não foi possível abrir o rito: ${q.error.message}`} itens={[]} />;
  const s = q.data;
  const atualizar = () => {
    void cliente.invalidateQueries({ queryKey: ["rito", id] });
    void cliente.invalidateQueries({ queryKey: ["projeto", s.projeto] });
  };
  const ultimaDoEscritorio = s.linha_do_tempo.map((i) => i.autor).lastIndexOf("escritorio");
  return (
    <section className="fio" data-estado={s.estado} aria-label={`${NOME_DO_RITO[s.tipo]} em ${s.projeto}`}>
      {semCabeca ? (
        <Publicados s={s} />
      ) : (
        <header className="fio-cabeca">
          <h3>
            {comLink ? <Link to={`/ritos/${s.id}`}>{NOME_DO_RITO[s.tipo]}</Link> : NOME_DO_RITO[s.tipo]}
            <SeloEstado estado={s.estado} />
          </h3>
          <p className="fio-meta">
            <Link to={`/projetos/${s.projeto}`}>
              <code>{s.projeto}</code>
            </Link>{" "}
            · aberto por {s.criado_por} em {quando(s.criado_em)}
          </p>
          <Publicados s={s} />
        </header>
      )}
      <ol className="fio-linha">
        {s.linha_do_tempo.map((item, i) => (
          <li key={i} className={`no no-${item.autor}`}>
            <Marca item={item} />
            <Mensagem item={item} recolher={i !== ultimaDoEscritorio} />
          </li>
        ))}
        {s.estado === "executando" && (
          <li className="no no-andamento">
            <MarcaIcone icone={LoaderCircle} girando />
            <Andamento eventos={s.eventos} />
          </li>
        )}
        {s.estado === "parado_por_falha" && (
          <li className="no no-falha">
            <MarcaIcone icone={OctagonAlert} />
            <Falha s={s} aoRepetir={atualizar} />
          </li>
        )}
        {s.estado === "aguardando" && (
          <li className="no no-portao">
            <MarcaIcone icone={Stamp} />
            <CartaoPergunta rito={s} aoResponder={atualizar} />
          </li>
        )}
        {s.estado === "concluido" && s.ata && (
          <li className="no no-fim">
            <MarcaIcone icone={CircleCheckBig} />
            <p>
              Decisão registrada na ata{" "}
              <Link to={`/projetos/${s.projeto}/artefatos/${idDaRef(s.ata)}`}>
                <code>{s.ata}</code>
              </Link>
              .
            </p>
          </li>
        )}
        <li className="no-prumo" aria-hidden="true">
          <Prumo estado={s.estado} />
        </li>
      </ol>
    </section>
  );
}

const ICONE_DO_ESTADO: Record<EstadoRito, LucideIcon> = {
  executando: LoaderCircle,
  aguardando: Stamp,
  parado_por_falha: OctagonAlert,
  concluido: CircleCheckBig,
  encerrado: Archive,
};

/** O estado do rito como selo: cor e ícone dizem o mesmo que o texto. */
export function SeloEstado({ estado }: { estado: EstadoRito }) {
  const Icone = ICONE_DO_ESTADO[estado];
  return (
    <span className={`selo selo-${estado}`}>
      <Icone size={13} strokeWidth={2.4} className={estado === "executando" ? "gira" : undefined} aria-hidden="true" />
      {NOME_DO_ESTADO[estado]}
    </span>
  );
}

/** O marcador da fala no fio: o escritório com o seu brasão, a pessoa com as iniciais. */
function Marca({ item }: { item: ItemLinha }) {
  if (item.autor === "escritorio") return <MarcaIcone icone={Landmark} />;
  return (
    <span className="no-marca no-marca-pessoa" aria-hidden="true">
      {iniciais(item.nome || "Pessoa")}
    </span>
  );
}

function MarcaIcone({ icone: Icone, girando = false }: { icone: LucideIcon; girando?: boolean }) {
  return (
    <span className="no-marca" aria-hidden="true">
      <Icone size={15} strokeWidth={2.2} className={girando ? "gira" : undefined} />
    </span>
  );
}

function Publicados({ s }: { s: Situacao }) {
  const refs = Object.entries(s.publicados);
  if (!refs.length) return null;
  return (
    <p className="fio-publicados">
      Publicado neste rito:{" "}
      {refs.map(([chave, ref], i) => (
        <span key={chave}>
          {i > 0 && " · "}
          <Link to={`/projetos/${s.projeto}/artefatos/${idDaRef(ref)}`} title={chave}>
            <code>{ref}</code>
          </Link>
        </span>
      ))}
    </p>
  );
}

function Falha({ s, aoRepetir }: { s: Situacao; aoRepetir: () => void }) {
  const podeOperar = usePode("operar");
  const [erro, setErro] = useState<string | null>(null);
  const [repetindo, setRepetindo] = useState(false);
  async function repetir() {
    setRepetindo(true);
    try {
      await api.repetir(s.id);
      aoRepetir();
    } catch (e) {
      setErro(e instanceof ErroApi ? e.message : String(e));
    } finally {
      setRepetindo(false);
    }
  }
  return (
    <div className="falha" role="alert">
      <p>
        O rito parou em <code>{s.pendente_em.join(", ") || "um passo"}</code>. Nada foi preenchido no
        lugar do que faltou; o que já estava pronto continua salvo.
      </p>
      {s.erro && <pre className="falha-erro">{s.erro}</pre>}
      {podeOperar && (
        <button className="botao" type="button" onClick={() => void repetir()} disabled={repetindo}>
          <RotateCcw size={17} className={repetindo ? "gira" : undefined} aria-hidden="true" />
          {repetindo ? "Repetindo…" : "Repetir o passo que falhou"}
        </button>
      )}
      {erro && <p className="campo-erro">{erro}</p>}
    </div>
  );
}
