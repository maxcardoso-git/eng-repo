export type TipoLinha = "igual" | "mais" | "menos" | "trecho";

export interface LinhaDiff {
  tipo: TipoLinha;
  texto: string;
}

const LIMITE_LCS = 4_000_000;

/** Diff por linhas: o que saiu (menos), o que entrou (mais) e o que ficou igual. Tira o começo e o
 * fim em comum e compara o meio pela maior subsequência comum. */
export function diffLinhas(antes: string, depois: string): LinhaDiff[] {
  const a = antes.split("\n");
  const b = depois.split("\n");
  let ini = 0;
  while (ini < a.length && ini < b.length && a[ini] === b[ini]) ini++;
  let fimA = a.length;
  let fimB = b.length;
  while (fimA > ini && fimB > ini && a[fimA - 1] === b[fimB - 1]) {
    fimA--;
    fimB--;
  }
  const meioA = a.slice(ini, fimA);
  const meioB = b.slice(ini, fimB);
  const saida: LinhaDiff[] = a.slice(0, ini).map((texto) => ({ tipo: "igual", texto }));

  if (meioA.length * meioB.length > LIMITE_LCS) {
    // grande demais para comparar linha a linha: mostra o bloco inteiro trocado
    saida.push(...meioA.map((texto): LinhaDiff => ({ tipo: "menos", texto })));
    saida.push(...meioB.map((texto): LinhaDiff => ({ tipo: "mais", texto })));
  } else {
    const n = meioA.length;
    const m = meioB.length;
    const t = new Uint32Array((n + 1) * (m + 1));
    for (let i = n - 1; i >= 0; i--)
      for (let j = m - 1; j >= 0; j--)
        t[i * (m + 1) + j] =
          meioA[i] === meioB[j] ? t[(i + 1) * (m + 1) + j + 1] + 1 : Math.max(t[(i + 1) * (m + 1) + j], t[i * (m + 1) + j + 1]);
    let i = 0;
    let j = 0;
    while (i < n && j < m) {
      if (meioA[i] === meioB[j]) {
        saida.push({ tipo: "igual", texto: meioA[i] });
        i++;
        j++;
      } else if (t[(i + 1) * (m + 1) + j] >= t[i * (m + 1) + j + 1]) {
        saida.push({ tipo: "menos", texto: meioA[i++] });
      } else {
        saida.push({ tipo: "mais", texto: meioB[j++] });
      }
    }
    while (i < n) saida.push({ tipo: "menos", texto: meioA[i++] });
    while (j < m) saida.push({ tipo: "mais", texto: meioB[j++] });
  }
  saida.push(...a.slice(fimA).map((texto): LinhaDiff => ({ tipo: "igual", texto })));
  return saida;
}

/** Só o que mudou e algumas linhas em volta; o resto vira um marcador "… N linhas iguais". */
export function recortar(linhas: LinhaDiff[], contexto = 3): LinhaDiff[] {
  const perto = new Array<boolean>(linhas.length).fill(false);
  linhas.forEach((l, k) => {
    if (l.tipo !== "igual") for (let d = -contexto; d <= contexto; d++) if (linhas[k + d]) perto[k + d] = true;
  });
  const saida: LinhaDiff[] = [];
  let pulo = 0;
  linhas.forEach((l, k) => {
    if (perto[k]) {
      if (pulo) saida.push({ tipo: "trecho", texto: `… ${pulo} ${pulo === 1 ? "linha igual" : "linhas iguais"}` });
      pulo = 0;
      saida.push(l);
    } else pulo++;
  });
  if (pulo) saida.push({ tipo: "trecho", texto: `… ${pulo} ${pulo === 1 ? "linha igual" : "linhas iguais"}` });
  return saida;
}

/** O diff unificado do servidor (o mesmo do patch), em linhas para mostrar. */
export function linhasDoPatch(patch: string): LinhaDiff[] {
  const saida: LinhaDiff[] = [];
  for (const l of patch.split("\n")) {
    if (l.startsWith("diff --git") || l.startsWith("--- ") || l.startsWith("+++ ")) continue;
    if (l.startsWith("@@")) saida.push({ tipo: "trecho", texto: l });
    else if (l.startsWith("+")) saida.push({ tipo: "mais", texto: l.slice(1) });
    else if (l.startsWith("-")) saida.push({ tipo: "menos", texto: l.slice(1) });
    else if (l.startsWith(" ")) saida.push({ tipo: "igual", texto: l.slice(1) });
  }
  return saida;
}

export function contagem(linhas: LinhaDiff[]): { mais: number; menos: number } {
  return {
    mais: linhas.filter((l) => l.tipo === "mais").length,
    menos: linhas.filter((l) => l.tipo === "menos").length,
  };
}
