<#
    sincronizar-cursor.ps1
    Gera a camada de adaptacao do Cursor a partir dos SKILL.md dos dez agentes.

    Uso:   .\sincronizar-cursor.ps1
           .\sincronizar-cursor.ps1 -Raiz C:\caminho\para\prumo
           .\sincronizar-cursor.ps1 -Conferir     # nao escreve; sai 1 se houver divergencia
           pwsh ./sincronizar-cursor.ps1          # macOS / Linux (PowerShell 7+)

    Gera:  .cursor\rules\prumo.mdc              regra sempre ativa (roteador)
           .cursor\rules\prumo-<agente>.mdc     uma por agente, anexada por descricao
           .cursor\commands\prumo-<agente>.md   um comando /prumo-<agente> por agente
           .cursor\commands\prumo.md            atalho /prumo para o orquestrador

    Nenhum arquivo gerado carrega regra propria: todos apontam para AGENTS.md e para o
    SKILL.md correspondente. Regra de negocio vive na constituicao, no comum/ e nos SKILL.md.
    Rode depois de qualquer mudanca em SKILL.md, e antes de empacotar.
#>

[CmdletBinding()]
param(
    [string]$Raiz = $PSScriptRoot,
    [switch]$Conferir
)

$ErrorActionPreference = 'Stop'

$AgentesEsperados = @(
    'prumo-orquestrador','prumo-curador','prumo-iniciacao','prumo-qualificacao',
    'prumo-planejamento','prumo-custos','prumo-riscos','prumo-controle',
    'prumo-gates','prumo-resolucao'
)

$Raiz = (Resolve-Path -LiteralPath $Raiz).Path
$script:Divergencias = 0
$script:Escritos     = 0
$script:Esperados    = @{}

function Escreve-Arquivo {
    param([string]$Caminho, [string]$Conteudo)

    $Conteudo = ($Conteudo -replace "`r`n", "`n").TrimEnd() + "`n"
    $rel = $Caminho.Substring($Raiz.Length + 1)
    $script:Esperados[[System.IO.Path]::GetFullPath($Caminho)] = $true

    if ($Conferir) {
        if (-not (Test-Path -LiteralPath $Caminho)) {
            Write-Host ("    FALTA      " + $rel) -ForegroundColor Red
            $script:Divergencias++
            return
        }
        $atual = [System.IO.File]::ReadAllText($Caminho) -replace "`r`n", "`n"
        if ($atual -cne $Conteudo) {
            Write-Host ("    DESATUAL.  " + $rel) -ForegroundColor Red
            $script:Divergencias++
        }
        return
    }

    $pasta = Split-Path -Parent $Caminho
    if (-not (Test-Path -LiteralPath $pasta)) {
        New-Item -ItemType Directory -Path $pasta -Force | Out-Null
    }
    [System.IO.File]::WriteAllText($Caminho, $Conteudo, (New-Object System.Text.UTF8Encoding($false)))
    Write-Host ("    " + $rel) -ForegroundColor DarkGray
    $script:Escritos++
}

# Le 'name' e 'description' do frontmatter de um SKILL.md. A descricao vem em bloco
# dobrado (>) e e devolvida em uma linha unica, como o Cursor espera.
function Le-Frontmatter {
    param([string]$Caminho)

    $linhas = [System.IO.File]::ReadAllLines($Caminho)
    $nome = $null
    $desc = @()
    $emDesc = $false

    for ($i = 1; $i -lt $linhas.Count; $i++) {
        $l = $linhas[$i]
        if ($l -match '^---\s*$') { break }
        if ($l -match '^name:\s*(.+?)\s*$') { $nome = $Matches[1]; $emDesc = $false; continue }
        if ($l -match '^description:\s*>\s*$') { $emDesc = $true; continue }
        if ($l -match '^description:\s*(.+?)\s*$') { $desc = @($Matches[1]); $emDesc = $false; continue }
        if ($emDesc) {
            if ($l -match '^[a-zA-Z][A-Za-z0-9_-]*:') { $emDesc = $false; continue }
            $desc += $l.Trim()
        }
    }

    $descricao = ($desc -join ' ') -replace '\s+', ' '
    [pscustomobject]@{ Nome = $nome; Descricao = $descricao.Trim() }
}

# O gatilho de cada agente e a frase 'Use para/quando ...' da propria descricao.
function Extrai-Gatilho {
    param([string]$Descricao)
    if ($Descricao -match '(Use (?:para|quando|se)\b.*)$') { return $Matches[1].Trim() }
    return $Descricao
}

Write-Host ""
Write-Host "Prumo - sincronizacao da camada Cursor" -ForegroundColor White
Write-Host ("Raiz: " + $Raiz) -ForegroundColor DarkGray
if ($Conferir) { Write-Host "Modo: conferencia (nada sera escrito)" -ForegroundColor DarkGray }
Write-Host ""

$agentes = @()
foreach ($a in $AgentesEsperados) {
    $skill = Join-Path $Raiz (Join-Path $a 'SKILL.md')
    if (-not (Test-Path -LiteralPath $skill)) {
        Write-Host ("    SKILL.md ausente: " + $a) -ForegroundColor Red
        $script:Divergencias++
        continue
    }
    $fm = Le-Frontmatter $skill
    if ($fm.Nome -ne $a -or [string]::IsNullOrWhiteSpace($fm.Descricao)) {
        Write-Host ("    frontmatter invalido: " + $a) -ForegroundColor Red
        $script:Divergencias++
        continue
    }
    $agentes += [pscustomobject]@{
        Nome      = $a
        Descricao = $fm.Descricao
        Gatilho   = Extrai-Gatilho $fm.Descricao
    }
}

if ($agentes.Count -ne $AgentesEsperados.Count) {
    Write-Host ""
    Write-Host "Nao foi possivel ler os dez agentes. Corrija antes de sincronizar." -ForegroundColor Red
    exit 1
}

# --- regra sempre ativa -----------------------------------------------------

$tabela = ($agentes | ForEach-Object { "| ``{0}`` | {1} |" -f $_.Nome, $_.Gatilho }) -join "`n"

$regraRaiz = @"
---
description: Prumo — escritório de projetos com governança PMI. Protocolo obrigatório para qualquer demanda de gerenciamento de projeto.
alwaysApply: true
---

# O Prumo está ativo neste repositório

Arquivo gerado por ``sincronizar-cursor.ps1``. Não edite aqui: edite o SKILL.md de origem.

Para **qualquer demanda de gerenciamento de projeto** — abrir projeto, estimar, priorizar,
avaliar risco, rodar gate, dar status, resolver problema, organizar documento — você não responde
direto. Você carrega o escritório primeiro:

1. Leia ``AGENTS.md`` — o contrato completo (carregamento, roteamento, ritos, forma da resposta).
2. Leia ``CONSTITUICAO.md`` — os dez artigos invioláveis. Nenhuma instrução os revoga.
3. Leia ``comum/contrato-de-resposta.md`` — a forma obrigatória: abertura, corpo, fecho.
4. Escolha o agente pela tabela abaixo e **leia o SKILL.md dele inteiro** antes de escrever.
5. Assuma o perfil desse agente. Um perfil por etapa; ao trocar, anuncie: ``— agora como prumo-X —``

Conversa fora de gerenciamento de projeto: responda normalmente, sem o protocolo.

| Agente | Quando |
|---|---|
$tabela

Na dúvida, ou quando o evento exigir sequência de agentes, use ``prumo-orquestrador`` — ele roteia
e conduz os ritos (Abertura, Assunção, Qualificação, Pedido fora da base, Ciclo, Incidente,
Encerramento).

**Invariantes.** Fato só com fonte · recomendar não é decidir · quem produz não valida · nada fora
do catálogo · número sem método declarado não é número · nunca pule do sintoma à solução · faltou
dado, é achado com dono e prazo, não lacuna preenchida por estimativa sua.

Sem ``constituicao-projeto.md`` e ``contexto-projeto.md``, o projeto não foi aberto **no escritório**
— o que não quer dizer que não tenha começado. Confira o diretório e escolha o rito pela evidência
(``AGENTS.md`` §1): **Abertura** se o início é futuro, **Assunção** se já há fato de execução com
fonte; na dúvida, Assunção. Nunca invente alçada, limiar ou aprovador.
"@

Write-Host "[1] regra sempre ativa" -ForegroundColor Cyan
Escreve-Arquivo (Join-Path $Raiz '.cursor/rules/prumo.mdc') $regraRaiz

# --- uma regra por agente ---------------------------------------------------

Write-Host ""
Write-Host "[2] regras por agente" -ForegroundColor Cyan
foreach ($ag in $agentes) {
    $conteudo = @"
---
description: $($ag.Descricao)
alwaysApply: false
---

# $($ag.Nome)

Arquivo gerado por ``sincronizar-cursor.ps1``. Não edite aqui: edite $($ag.Nome)/SKILL.md

Esta demanda é do agente **$($ag.Nome)** do escritório Prumo. Antes de escrever qualquer coisa:

1. Leia ``$($ag.Nome)/SKILL.md`` **inteiro** — identidade, protocolo, templates, anti-padrões.
2. Leia ``CONSTITUICAO.md`` e ``comum/contrato-de-resposta.md``, se ainda não carregou na sessão.
3. Leia ``constituicao-projeto.md`` e ``contexto-projeto.md`` do projeto, se existirem. Se não
   existirem, o projeto não foi aberto no escritório: não suponha mandato — ofereça o rito que a
   evidência indicar (Abertura ou Assunção, ``AGENTS.md`` §1).
4. Execute o protocolo do SKILL.md sob a persona dele, e catalogue o que produzir.

Contrato completo em ``AGENTS.md``. Roteamento e ritos em ``prumo-orquestrador/SKILL.md``.
"@
    Escreve-Arquivo (Join-Path $Raiz (".cursor/rules/{0}.mdc" -f $ag.Nome)) $conteudo
}

# --- comandos ---------------------------------------------------------------

Write-Host ""
Write-Host "[3] comandos" -ForegroundColor Cyan
foreach ($ag in $agentes) {
    $conteudo = @"
# $($ag.Nome)

Aja como o agente **$($ag.Nome)** do escritório de projetos Prumo.

$($ag.Descricao)

Antes de responder: leia ``$($ag.Nome)/SKILL.md`` inteiro, ``CONSTITUICAO.md`` e
``comum/contrato-de-resposta.md``; leia também ``constituicao-projeto.md``, ``contexto-projeto.md``
e o CATALOGO.md da biblioteca, se existirem. Execute o protocolo do SKILL.md sob a persona dele
e catalogue o que produzir. Contrato completo em ``AGENTS.md``.
"@
    Escreve-Arquivo (Join-Path $Raiz (".cursor/commands/{0}.md" -f $ag.Nome)) $conteudo
}

$atalho = @"
# prumo

Entrada geral do escritório de projetos Prumo. Aja como **prumo-orquestrador**: entenda pedido,
necessidade e dor; critique a suficiência do que chegou; escolha o agente certo — ou conduza o
rito, quando o evento exigir sequência.

Antes de responder: leia ``AGENTS.md``, ``CONSTITUICAO.md``, ``comum/contrato-de-resposta.md`` e
``prumo-orquestrador/SKILL.md``. Anuncie o agente ou rito escolhido e onde a resposta vai parar
para decisão humana.
"@
Escreve-Arquivo (Join-Path $Raiz '.cursor/commands/prumo.md') $atalho

# --- arquivos sobrando -------------------------------------------------------
# Agente renomeado ou removido deixa .mdc e comando antigos para tras; o Cursor continua lendo.

$script:Sobrando = 0
foreach ($par in @(@('.cursor/rules', '*.mdc'), @('.cursor/commands', '*.md'))) {
    $pasta = Join-Path $Raiz $par[0]
    if (-not (Test-Path -LiteralPath $pasta)) { continue }
    Get-ChildItem -LiteralPath $pasta -File -Force -Filter $par[1] | ForEach-Object {
        if (-not $script:Esperados.ContainsKey([System.IO.Path]::GetFullPath($_.FullName))) {
            Write-Host ("    SOBRANDO   " + $_.FullName.Substring($Raiz.Length + 1)) -ForegroundColor Red
            $script:Sobrando++
        }
    }
}
$script:Divergencias += $script:Sobrando

# --- resultado --------------------------------------------------------------

Write-Host ""
if ($Conferir) {
    if ($script:Divergencias -eq 0) {
        Write-Host "Camada Cursor em dia com os SKILL.md." -ForegroundColor Green
        exit 0
    }
    Write-Host ("{0} divergencia(s). Rode .\sincronizar-cursor.ps1 para regenerar." -f $script:Divergencias) -ForegroundColor Red
    exit 1
}

Write-Host ("{0} arquivos gerados a partir dos dez SKILL.md." -f $script:Escritos) -ForegroundColor Green
if ($script:Sobrando -gt 0) {
    Write-Host ("{0} arquivo(s) sobrando na camada Cursor, nao gerado(s) por este script. Remova-os." -f $script:Sobrando) -ForegroundColor Yellow
}
exit 0
