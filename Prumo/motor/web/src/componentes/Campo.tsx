import type { ReactNode } from "react";

/** Campo de formulário com rótulo, ajuda e o asterisco de obrigatório. */
export function Campo({
  rotulo,
  ajuda,
  obrigatorio,
  largo,
  children,
}: {
  rotulo: string;
  ajuda?: string;
  obrigatorio?: boolean;
  largo?: boolean;
  children: ReactNode;
}) {
  return (
    <label className={largo ? "campo campo-largo" : "campo"}>
      <span className="campo-rotulo">
        {rotulo}
        {obrigatorio ? <abbr title="obrigatório"> *</abbr> : null}
      </span>
      {children}
      {ajuda ? <span className="campo-ajuda">{ajuda}</span> : null}
    </label>
  );
}
