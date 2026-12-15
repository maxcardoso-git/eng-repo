# 01 | Contexto da POC

## O problema da Vivo

- Cerca de 120 mil desconexões por mês. Cada uma gera uma ordem de reversa para recolher o equipamento (HGU, modem WiFi 6,
  decodificador IPTV). A efetividade de coleta foi de 40% em 2023 para a faixa de 64% a 65% em 2025 (valor a confirmar),
  com meta de 70% em 2026 e 90% em 2027.
- Um ponto percentual de efetividade equivale a cerca de 1.200 equipamentos por mês.
- O processo: desconexão, envio ao motor de alocação, despacho para um parceiro (OPL), visitas, coleta, devolução ao CD.
  Parceiros regulares são pagos só pelo sucesso. Há um parceiro especializado para o backlog, bem mais caro.
- Comunicação com o cliente via jornadas Aura (automação) e Atento (humana), que fazem upload de lotes e devolvem um status.

## O novo fluxo de baixa (apresentado pela Vivo em 03/11/2026, em aprovação com a contabilidade)

| Janela | Fase | O que acontece |
|---|---|---|
| 0 a 6 meses | Recuperação interna | Coleta regular pelos parceiros, orquestrada pela Toolbox. Evidência: foto, geolocalização, contatos Aura |
| 7 a 12 meses | Backlog | Empresa especializada em localizar o cliente. Contratada via Compras. Cara |
| 13 a 24 meses | Bloqueio e controle | Número de série bloqueado no SAP. Se o equipamento voltar, pode ser reativado |
| 25º mês em diante | Baixa definitiva | Comitê de Baixas (Projetos, Logística, Contabilidade, Segurança, Campo) delibera: apto à baixa, reentrada no fluxo, baixa do ativo |

Regra anterior: 6 meses (95% das recuperações ocorrem nesse prazo). Nasceu de um ponto de auditoria em 2023; ativos de
2020 a 2024 foram baixados em lote em 2025, por isso a data de baixa desses anos não marca o fim real do ciclo.
A meta da área: no máximo 10% das ordens terminando em "funeral". O termo "funeral" está em revisão pela diretoria.

## As três frentes

### Frente 1 | Auditoria das comunicações
Comprova, ordem a ordem, o que a Vivo fez para falar com o cliente antes de cada visita. Saídas: painel por jornada e
agendamento, primeira ruptura da jornada, linha do tempo da ordem, agente.

### Frente 2 | Clusterização do churn
Agrupa o não devolvido por comportamento observado (geografia, parceiro, visitas, motivos, retenção, equipamento,
adimplência, domicílio) e recomenda uma ação por perfil. Todo ganho é estimativa sobre comportamento observado e se
comprova em piloto controlado. Saídas: painel de efetividade e perfis, detalhe do perfil, lista do perfil, scorecard do
parceiro, agente.

### Frente 3 | Funeral das ordens e baixa de ativos
Audita o esgotamento das tentativas antes da baixa e aponta, no dia a dia, as ordens a caminho do funeral (régua
reversa). Alimenta o Comitê de Baixas com duas listas: apto à baixa e reentrada no fluxo. Saídas: painel por faixa de
idade, régua reversa, lista para o comitê, curva de retorno marginal, checklist por ordem.

## O que a POC não faz
- Não altera o rito de baixa. A deliberação é do comitê e a baixa segue pelo rito contábil.
- Não dispara comunicação, não altera cadastro, não escreve em sistema da Vivo.
- Não redesenha as regras do motor. Audita se foram cumpridas; onde apontar falha de regra, vira recomendação.
- Não tem autenticação, perfis de acesso nem acabamento visual de produto. É prova de conceito.

## Pessoas (pontos focais)
- Vivo: Izabela Falcetti (gestora da área), Rodrigo Santos de Oliveira (base e regras), Amanda Pereira, Clayton Matias
  (contrato), Michelli Araujo, Carmen Alessandra Reis.
- Eng: Rafael Berlezi (account manager). Pedidos à Vivo passam sempre pelos pontos focais.

## Estado em 05/11/2026
- Layout da base recebido em 03/11 (duas planilhas, amostra). Base completa, 17 perguntas sobre campos e regras do motor
  por status ainda pendentes. Recorte sugerido pela Vivo: 2025 completo.
- Contrato da POC assinado com a base recebida. Desenvolvimento já começou em paralelo.
- Próxima sessão com a Vivo: terça, 10/11/2026.

## Cronograma (13 semanas a partir da base completa em mãos)
- S1 e S2: fundação comum (ingestão, dicionário, qualidade).
- S3 a S6: Frente 1. S4 a S8: Frente 2. S6 a S10: Frente 3.
- S11 e S12: testes cegos e de estresse. S13: entrega.
