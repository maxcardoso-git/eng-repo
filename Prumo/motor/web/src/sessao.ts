import type { AccountInfo, PublicClientApplication } from "@azure/msal-browser";
import type { ConfigWeb } from "./tipos";

/** A sessão no navegador: token da API (colado pela pessoa) ou conta do Entra ID (MSAL). Nada
 * fica em localStorage — fechar a aba encerra. */
const CHAVE = "prumo.token";
let msal: PublicClientApplication | null = null;
let escopo = "";

export async function prepararEntra(entra: NonNullable<ConfigWeb["entra"]>): Promise<void> {
  // carregado só quando a instalação usa Entra ID: é a maior parte do pacote
  const { PublicClientApplication } = await import("@azure/msal-browser");
  msal = new PublicClientApplication({
    auth: {
      clientId: entra.cliente,
      authority: `https://login.microsoftonline.com/${entra.tenant}`,
      // na raiz, a origem (como sempre foi); num subdiretório (ex.: /Prumo/), a origem com ele
      redirectUri:
        window.location.origin + (import.meta.env.BASE_URL === "/" ? "" : import.meta.env.BASE_URL),
    },
    cache: { cacheLocation: "sessionStorage" },
  });
  escopo = entra.escopo;
  await msal.initialize();
  const volta = await msal.handleRedirectPromise();
  const conta: AccountInfo | undefined = volta?.account ?? msal.getAllAccounts()[0];
  if (conta) msal.setActiveAccount(conta);
}

export function entrarComEntra(): Promise<void> {
  if (!msal) throw new Error("Entra ID não configurado nesta instalação");
  return msal.loginRedirect({ scopes: [escopo] });
}

export function guardarToken(token: string): void {
  sessionStorage.setItem(CHAVE, token.trim());
}

export async function tokenDaSessao(): Promise<string | null> {
  const token = sessionStorage.getItem(CHAVE);
  if (token) return token;
  const conta = msal?.getActiveAccount();
  if (!msal || !conta) return null;
  try {
    const r = await msal.acquireTokenSilent({ scopes: [escopo], account: conta });
    return r.accessToken;
  } catch {
    await msal.acquireTokenRedirect({ scopes: [escopo], account: conta });
    return null;
  }
}

export function encerrarSessao(): void {
  sessionStorage.removeItem(CHAVE);
  const conta = msal?.getActiveAccount();
  if (msal && conta) void msal.logoutRedirect({ account: conta });
}
