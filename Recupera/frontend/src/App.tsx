import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { SessaoProvider, RequerSessao } from './contexto/Sessao'
import { BaseProvider } from './contexto/Base'
import { Shell } from './components/Shell'
import { Entrar } from './pages/Entrar'
import { VisaoGeral } from './pages/VisaoGeral'
import { ListaDoPonto, ListaOrdens } from './pages/ListaOrdens'
import { Situacoes } from './pages/Situacoes'
import { Administracao } from './pages/admin/Administracao'
import { Carregar } from './pages/admin/Carregar'
import { Cargas } from './pages/admin/Cargas'
import { Regras } from './pages/admin/Regras'
import { Cobertura } from './pages/admin/Cobertura'
import { Apagar } from './pages/admin/Apagar'
import { TrilhaAdmin } from './pages/admin/comum'
import { PainelF1 } from './pages/f1/Painel'
import { ListaF1 } from './pages/f1/Lista'
import { RupturasF1 } from './pages/f1/Rupturas'
import { PainelF2 } from './pages/f2/Painel'
import { PerfilF2 } from './pages/f2/Perfil'
import { ParceirosF2 } from './pages/f2/Parceiros'
import { PainelF3 } from './pages/f3/Painel'
import { ReguaF3 } from './pages/f3/Regua'
import { CurvaF3 } from './pages/f3/Curva'
import { Medida } from './pages/Medida'
import { AnalisePonto } from './pages/ponto/Analise'
import { Ordem } from './pages/Ordem'
import { Integracao, Integracoes } from './pages/Integracoes'
import { Agente } from './pages/Agente'
import { EmConstrucao, NaoEncontrada } from './pages/EmConstrucao'

/**
 * Rotas (docs/12, secao 4; docs/15, secoes 3 e 4). /entrar e a unica publica; o resto exige sessao e roda dentro do Shell.
 * O estado da base so e lido depois da sessao confirmada. Administracao reune carga, cargas, regras, destinos, cobertura
 * e apagar; os enderecos antigos (/dados, /parametros, /cobertura) levam para la.
 */
export default function App() {
  return (
    <BrowserRouter basename={import.meta.env.BASE_URL.replace(/\/$/, '') || '/'}>
      <SessaoProvider>
        <Routes>
          <Route path="/entrar" element={<Entrar />} />
          <Route element={<RequerSessao />}>
            <Route element={<BaseProvider><Shell /></BaseProvider>}>
              <Route index element={<VisaoGeral />} />
              <Route path="ordens" element={<ListaOrdens />} />
              <Route path="situacoes" element={<Situacoes />} />
              <Route path="administracao" element={<Administracao />} />
              <Route path="administracao/carregar" element={<Carregar />} />
              <Route path="administracao/cargas" element={<Cargas />} />
              <Route path="administracao/regras" element={<Regras />} />
              <Route path="administracao/cobertura" element={<Cobertura />} />
              <Route path="administracao/apagar" element={<Apagar />} />
              <Route path="administracao/destinos" element={
                <EmConstrucao trilha={<TrilhaAdmin tela="Destinos (simulado)" />} nome="Destinos (simulado)" doc="docs/15-pacote-de-atualizacao-v4.md"
                              tela="seção 8" texto="A caixa de entrada de cada área, dentro do próprio portal: Aura, Torre, SAP, motor de alocação e gestão de parceiros. Não há ligação com sistema nenhum." />} />
              <Route path="mapa" element={
                <EmConstrucao sobre="Mapa do portal" nome="As telas e como se navega" doc="docs/15-pacote-de-atualizacao-v4.md" tela="seção 3.4"
                              texto="O mapa das telas e o fluxo de navegação, como página do próprio portal." />} />
              <Route path="dados" element={<Navigate to="/administracao/carregar" replace />} />
              <Route path="cobertura" element={<Navigate to="/administracao/cobertura" replace />} />
              <Route path="parametros" element={<Navigate to="/administracao/regras" replace />} />
              <Route path="f1" element={<PainelF1 />} />
              <Route path="f1/lista/:tipo" element={<ListaF1 />} />
              <Route path="f1/rupturas" element={<RupturasF1 />} />
              <Route path="f1/agente" element={<Agente key="f1" frente={1} />} />
              <Route path="f2" element={<PainelF2 />} />
              <Route path="f2/perfil/:codigo" element={<PerfilF2 />} />
              <Route path="f2/parceiros" element={<ParceirosF2 />} />
              <Route path="f2/agente" element={<Agente key="f2" frente={2} />} />
              <Route path="f3" element={<PainelF3 />} />
              <Route path="f3/regua" element={<ReguaF3 />} />
              <Route path="f3/curva" element={<CurvaF3 />} />
              <Route path="f3/agente" element={<Agente key="f3" frente={3} />} />
              <Route path="ponto/:n" element={<AnalisePonto />} />
              <Route path="ponto/:n/lista" element={<ListaDoPonto />} />
              <Route path="ordem/:id" element={<Ordem />} />
              <Route path="integracoes" element={<Integracoes />} />
              <Route path="integracoes/:id" element={<Integracao />} />
              <Route path="medida" element={<Medida />} />
              <Route path="*" element={<NaoEncontrada />} />
            </Route>
          </Route>
        </Routes>
      </SessaoProvider>
    </BrowserRouter>
  )
}
