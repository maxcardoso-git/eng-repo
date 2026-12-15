import type { ComponentPropsWithoutRef } from "react";
import ReactMarkdown, { type Components, type ExtraProps } from "react-markdown";
import { Link, useInRouterContext } from "react-router";
import remarkGfm from "remark-gfm";

interface No {
  type: string;
  value?: string;
  children?: No[];
}

const COMENTARIO = /^\s*<!--[\s\S]*?-->\s*$/;

/** Tira os comentários HTML (`<!-- prumo:rito … -->`, marcas internas do motor) antes de mostrar. */
function tirarComentarios(no: No): void {
  if (!no.children) return;
  no.children = no.children.filter((f) => !(f.type === "html" && COMENTARIO.test(f.value ?? "")));
  no.children.forEach(tirarComentarios);
}

const semComentarios = () => (arvore: No) => tirarComentarios(arvore);

/** Tabela larga não espreme as colunas: ocupa a largura toda e, se não couber, rola de lado. */
function Tabela({ node: _no, ...props }: ComponentPropsWithoutRef<"table"> & ExtraProps) {
  return (
    <div className="tabela-documento" role="region" aria-label="Tabela" tabIndex={0}>
      <table {...props} />
    </div>
  );
}

/** Link interno ("/painel?foco=…", "/projetos/…") navega sem recarregar; externo abre em outra aba. */
function Ancora({ node: _no, href, children, ...props }: ComponentPropsWithoutRef<"a"> & ExtraProps) {
  const noRoteador = useInRouterContext();
  if (href?.startsWith("/") && noRoteador)
    return (
      <Link to={href} {...props}>
        {children}
      </Link>
    );
  return (
    <a href={href} {...props} {...(href?.startsWith("/") ? {} : { target: "_blank", rel: "noreferrer" })}>
      {children}
    </a>
  );
}

const COMPONENTES: Components = { table: Tabela, a: Ancora };

/** Markdown do escritório (respostas, atas, artefatos). HTML cru não é renderizado. */
export function Markdown({ texto }: { texto: string }) {
  return (
    <div className="documento">
      <ReactMarkdown remarkPlugins={[remarkGfm, semComentarios]} components={COMPONENTES}>
        {texto}
      </ReactMarkdown>
    </div>
  );
}
