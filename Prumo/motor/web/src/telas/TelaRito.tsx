import { useQuery } from "@tanstack/react-query";
import { Workflow } from "lucide-react";
import { Link, useParams } from "react-router";
import { api } from "../api";
import { Faixa } from "../componentes/Faixa";
import { Painel } from "../componentes/Painel";
import { RitoFio, SeloEstado } from "../componentes/RitoFio";
import { NOME_DO_RITO, quando } from "../util";

export function TelaRito() {
  const { id = "" } = useParams();
  const q = useQuery({ queryKey: ["rito", id], queryFn: () => api.rito(id) });
  const s = q.data;
  return (
    <div className="pagina pagina-com-painel">
      <div className="coluna-principal">
        <Faixa
          compacta
          sobreposta={false}
          icone={Workflow}
          sobrescrito={s ? <Link to={`/projetos/${s.projeto}`}>{s.projeto}</Link> : "Rito"}
          titulo={s ? NOME_DO_RITO[s.tipo] : "Abrindo o rito…"}
          tese={s ? `Aberto por ${s.criado_por} em ${quando(s.criado_em)}.` : undefined}
        >
          {s && <SeloEstado estado={s.estado} />}
        </Faixa>
        <div className="pagina-corpo pagina-conversa">
          <RitoFio id={id} semCabeca />
        </div>
      </div>
      {s && <Painel slug={s.projeto} />}
    </div>
  );
}
