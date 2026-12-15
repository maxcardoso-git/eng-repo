# 08 | Bases Aura e Toolbox (recebidas em 17/11/2026)

Duas bases novas chegaram da Vivo (Rodrigo, Logística Reversa) depois da sessão de 16/11. As duas cruzam com a visão BI
pela **ordem** (mesmo formato: `8057041249-NX`, `8-A8BE7250C9C-1`). Este documento é a fonte da verdade para o layout
e as regras de carga. As perguntas ainda abertas sobre elas estão em `06-aguardando-definicao.md`, seção "Bases de 17/11".

Os arquivos de exemplo enviados pela Vivo **não entram no repositório**: a base Aura tem nome, telefone, endereço e e-mail.
Para desenvolver, usar `scripts/amostra/aura.csv` e `scripts/amostra/cerca.csv` (sintéticos, etiqueta "Base fictícia").

## 1. Relatório Cerca Eletrônica (Toolbox)

Arquivo Excel, aba `Cerca Eletrônica`, 21 colunas, gerado diariamente (processamento às 03:00 com as ocorrências do dia
anterior). Uma linha por pedido, com a **última ocorrência** registrada pelo parceiro e a posição do técnico no momento
do registro, comparada ao endereço de destino.

| Coluna | Exemplo | Tipo após normalização | Observação |
|---|---|---|---|
| Número Pedido | 8057041249-NX | text | chave = `ordem.ordem_id_bi` |
| Código Rastreio | 8057041249-NX | text | igual ao pedido no exemplo |
| Transportadora | CSS Solutions | text | → `parceiro.nome_normalizado` |
| ID Transportadora | 72 | text | → `parceiro.codigo_opl` (72 CSS, 80 Reintegra, 81 Rapido Parana) |
| Tipo Pedido | Pedido Reversa | text | filtrar só "Pedido Reversa" |
| Pedido Marketplace | vazio | ignorar | |
| Pedido ERP | vazio | ignorar | |
| Última Ocorrência | Cliente Ausente | text | catálogo em 1.1 |
| Data Ocorrência | 15/11/2026 | date | dd/MM/yyyy |
| Hora Ocorrência | 06:49:10 | time | HH:mm:ss |
| Latitude Ocorrência | -23,4518464000 | numeric | **vírgula decimal**, não é o inteiro /1e7 do BI |
| Longitude Ocorrência | -46,5426479000 | numeric | idem |
| Latitude Destino | -23,4426541 | numeric | idem |
| Longitude Destino | -46,542962 | numeric | idem |
| Distância (metros) | 1022,64 | numeric | vírgula decimal |
| Raio Configurado (metros) | 300 | int | parâmetro da Toolbox; guardar por linha |
| Status | Fora do raio | enum | DENTRO, FORA, SEM_COORDENADAS |
| Foi Insucesso | Sim | boolean | Sim/Não |
| Endereço Completo | vazio | **não carregar** | dado pessoal |
| Data Processamento | 16/11/2026 | date | |
| Hora Processamento | 03:00:53 | time | |

### 1.1 Valores vistos em "Última Ocorrência"

Cliente Ausente; Equipamento Retirado por terceiros; Equipamento descartado/ perdido; Equipamento continua Ativo;
Cliente recusa entrega de equipamento; Entregue no CD. Lista completa pendente (pergunta T3). Guardar o texto como veio
e mapear para `motivo_normalizado` por tabela de-para editável (`de_para_ocorrencia`), nunca por `if` no código.

### 1.2 Regras

- "Sem coordenadas" com lat/long 0,0 é esperado em "Entregue no CD". Nas demais ocorrências é falha de registro do
  parceiro até a Vivo responder (pergunta T2): contar, não excluir.
- Como o relatório traz só a última ocorrência por dia, a sequência de uma ordem é reconstruída pela carga diária:
  chave de dedup = (pedido, data ocorrência, hora ocorrência, ocorrência). Reimportar o mesmo arquivo não duplica.
- O que a base destrava: **F2-B7** Dentro/fora do raio (vem pronto), **F2-B6** Insucesso seguido de coleta (hora e geo da
  visita de insucesso), dimensão "registro de geo" no scorecard **F2-B5**, hora exata da visita para **F1-08** e **F1-04**.

## 2. Mailing Aura Log Reversa

Arquivo Excel, `Sheet1`, 45 colunas. Uma linha por disparo da Aura para uma ordem (granularidade a confirmar, pergunta
A1), com o telefone recebido e validado, as seis datas oferecidas ao cliente, a escolhida e o desfecho.

| Coluna | Exemplo | Carga | Observação |
|---|---|---|---|
| telefone recebido | 5511986314993 | **hash** | `telefone_hash` (HMAC, ver 3) |
| telefone válido | 5511986314993 | boolean | `telefone_valido` = igual ao recebido e não vazio |
| status | Cliente agendou coleta | text | catálogo em 2.1 |
| Data de envio | 2026-09-28 12:19 | timestamp | `disparo_em` |
| phone | 5511986314993 | **não carregar** | repetido |
| status_cliente | AGENDADO | text | catálogo em 2.1 |
| nome | ... | **não carregar** | dado pessoal |
| logradouro, numero, complemento, bairro | ... | **não carregar** | dado pessoal; `complemento` só alimenta `tipo_domicilio` se a ordem ainda não tiver |
| cidade, cep, estado | SAO PAULO, 480910, SP | text | cidade e UF podem completar a ordem; CEP só os 5 primeiros dígitos |
| opcao_1 .. opcao_6 | 2026-10-01 .. 2026-10-08 | date[6] | datas oferecidas |
| empresa | ANTEC | text | → `parceiro` (agendador) |
| ordem | 8-A8B331BB605-1 | text | chave = `ordem.ordem_id_bi` |
| veio_silencio | Não | boolean | significado a confirmar (pergunta A2) |
| data_selecionada | qui 01/10/2026 ou N/A | date | formato "ddd dd/MM/yyyy"; N/A = null |
| novo_logradouro .. novo_cep | N/A | boolean | carregar só `endereco_alterado` = algum campo diferente de N/A |
| ponto_referencia | N/A | boolean | `tem_ponto_referencia` |
| inadimplente | Nao | boolean | regra voluntário = adimplente |
| email | vazio | **não carregar** | dado pessoal; `tem_email` boolean |
| email_alterado | N/A | boolean | |
| dest_nome .. dest_email | CD Vivo, Maua | text | `cd_destino` = dest_nome + dest_cidade |
| codigo_postagem | N/A | boolean | `canal_correios` = diferente de N/A |
| erro_validacao | N/A | text | |

### 2.1 Valores vistos

`status`: Dados de disparo validados corretamente; Cliente agendou coleta; Cliente já devolveu; Cliente precisa de ajuda.
`status_cliente`: ENTRAR EM CONTATO; AGENDADO; JA DEVOLVIDO; TRANSFERIDO HO. Lista completa pendente (pergunta A2).
Guardar como veio e mapear por `de_para_status_aura`.

### 2.2 Regras

- `N/A` é nulo em todas as colunas. "Nao" e "Não" são o mesmo valor.
- Toda linha da Aura conta como **jornada de contato** para a Frente 1: F1-01 passa a considerar "sem contato" a ordem
  com `QTDE_CONTATO_CLIENTE = 0`, sem evento JORNADA **e sem linha na Aura**.
- `status = 'Cliente já devolveu'` em ordem com `coletado = false` é sinal para a Frente 3 (ordem que deveria estar
  fechada): entra na lista F3 "devolvido sem baixa", marcado como preliminar.
- `data_selecionada` preenchida **não** vira agendamento até a Vivo confirmar (pergunta A3). Guardar, não usar em F1-A2.

## 3. Pseudonimização

Telefone e e-mail nunca são gravados em claro. `Normalizador.pseudonimo(valor)` = HMAC-SHA256 com a chave
`recupera.pseudonimo.chave` (variável de ambiente `RECUPERA_PSEUDONIMO_CHAVE`, obrigatória, a aplicação não sobe sem
ela). Saída em hex, 64 caracteres. O mesmo telefone gera o mesmo hash em cargas diferentes, o que basta para contar
contatos alternativos (F1-A4) sem saber o número. Nome e endereço não são carregados de jeito nenhum.

## 4. Ordem de carga

BI → eventos → Aura → Cerca. Aura e Cerca só gravam linhas cujo `ordem` existe em `ordem.ordem_id_bi`; as demais
ficam na raw e são contadas em `carga.linhas_sem_ordem`, visíveis no relatório de qualidade (`GET /api/cargas/{id}`).
