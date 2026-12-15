<#
    verificar-independencia.ps1
    Prova que o Prumo é autocontido, não depende de nenhum pacote externo, que a camada de
    portabilidade (AGENTS.md, CLAUDE.md, .cursor/) está completa e em dia com os SKILL.md, e que
    as duas cópias de cada template de bootstrap não divergiram.

    Uso:   .\verificar-independencia.ps1
           .\verificar-independencia.ps1 -Raiz C:\caminho\para\prumo
           pwsh ./verificar-independencia.ps1     # macOS / Linux (PowerShell 7+)

    Saida: lista de violacoes por checagem. Exit code 0 = limpo, 1 = ha violacoes.
    Rode antes de empacotar e depois de qualquer mudanca estrutural.
#>

[CmdletBinding()]
param(
    [string]$Raiz = $PSScriptRoot
)

# --- configuracao -----------------------------------------------------------

# Termos que caracterizam dependencia de pacote externo. Acrescente aqui se o
# ecossistema mudar. Comparacao case-insensitive.
$TermosProibidos = @(
    'lucille',
    'product-manager',
    'orquestrador-downstream',
    'arquiteto-senior',
    'desenvolvedor-senior',
    'qa-engineer',
    'tech-lead-review'
)

$AgentesEsperados = @(
    'prumo-orquestrador','prumo-curador','prumo-iniciacao','prumo-qualificacao',
    'prumo-planejamento','prumo-custos','prumo-riscos','prumo-controle',
    'prumo-gates','prumo-resolucao'
)

# Artefatos de projeto real: nunca podem estar dentro do framework.
$ArtefatosDeProjeto = @(
    'constituicao-projeto.md','contexto-projeto.md','CATALOGO.md','HISTORICO.md'
)

# --- infraestrutura ---------------------------------------------------------

$script:Violacoes = 0
$script:Checagem  = 0

function Inicia-Checagem {
    param([string]$Titulo)
    $script:Checagem++
    Write-Host ""
    Write-Host ("[{0}] {1}" -f $script:Checagem, $Titulo) -ForegroundColor Cyan
}

function Reporta {
    param([string[]]$Achados)
    if ($Achados.Count -eq 0) {
        Write-Host "    ok" -ForegroundColor Green
    } else {
        $script:Violacoes += $Achados.Count
        foreach ($a in $Achados) { Write-Host ("    VIOLACAO  " + $a) -ForegroundColor Red }
    }
}

if (-not (Test-Path -LiteralPath $Raiz)) {
    Write-Host "Raiz nao encontrada: $Raiz" -ForegroundColor Red
    exit 1
}
$Raiz = (Resolve-Path -LiteralPath $Raiz).Path

Write-Host ""
Write-Host "Prumo - verificacao de independencia" -ForegroundColor White
Write-Host ("Raiz: " + $Raiz) -ForegroundColor DarkGray

$arquivosTexto = Get-ChildItem -LiteralPath $Raiz -Recurse -File -Force -Include *.md,*.json,*.ps1 -ErrorAction SilentlyContinue |
                 Where-Object { $_.Name -ne 'verificar-independencia.ps1' -and $_.FullName -notmatch '[\\/]\.git[\\/]' }

# --- 1. referencias a pacote externo ----------------------------------------

Inicia-Checagem "Nenhuma referencia a pacote externo"
$achados = @()
foreach ($f in $arquivosTexto) {
    $linhas = Get-Content -LiteralPath $f.FullName -Encoding UTF8
    for ($i = 0; $i -lt $linhas.Count; $i++) {
        foreach ($termo in $TermosProibidos) {
            if ($linhas[$i] -match [regex]::Escape($termo)) {
                $rel = $f.FullName.Substring($Raiz.Length + 1)
                $achados += ("{0}:{1}  contem '{2}'" -f $rel, ($i + 1), $termo)
            }
        }
    }
}
Reporta $achados

# --- 2. caminhos que escapam da raiz ----------------------------------------

Inicia-Checagem "Nenhum caminho relativo escapando (../ seguido de segmento)"
$achados = @()
foreach ($f in ($arquivosTexto | Where-Object { $_.Extension -eq '.md' })) {
    $linhas = Get-Content -LiteralPath $f.FullName -Encoding UTF8
    for ($i = 0; $i -lt $linhas.Count; $i++) {
        if ($linhas[$i] -match '[.][.]/[A-Za-z0-9_.-]') {
            $rel = $f.FullName.Substring($Raiz.Length + 1)
            $achados += ("{0}:{1}" -f $rel, ($i + 1))
        }
    }
}
Reporta $achados

# --- 3. links internos que nao resolvem -------------------------------------

Inicia-Checagem "Todo link entre crases resolve (raiz do framework ou do agente)"
$achados = @()
$padrao = '`((?:comum/|docs/|templates/|references/|prumo-[a-z]+/)[A-Za-z0-9._/-]*\.md|CONSTITUICAO\.md|README\.md|CHANGELOG\.md|AGENTS\.md|CLAUDE\.md)`'
foreach ($f in ($arquivosTexto | Where-Object { $_.Extension -eq '.md' })) {
    $rel = $f.FullName.Substring($Raiz.Length + 1)
    # base do agente, quando o arquivo vive dentro de uma pasta prumo-*
    $primeiroSeg = ($rel -split '[\\/]')[0]
    $baseAgente = if ($primeiroSeg -like 'prumo-*') { Join-Path $Raiz $primeiroSeg } else { $Raiz }

    $texto = Get-Content -LiteralPath $f.FullName -Encoding UTF8 -Raw
    foreach ($m in [regex]::Matches($texto, $padrao)) {
        $alvo = $m.Groups[1].Value
        $okRaiz   = Test-Path -LiteralPath (Join-Path $Raiz $alvo)
        $okAgente = Test-Path -LiteralPath (Join-Path $baseAgente $alvo)
        if (-not ($okRaiz -or $okAgente)) {
            $achados += ("{0}  ->  {1}" -f $rel, $alvo)
        }
    }
}
Reporta ($achados | Select-Object -Unique)

# --- 4. frontmatter e nucleo nos dez agentes --------------------------------

Inicia-Checagem "Os dez agentes tem frontmatter completo e o bloco Nucleo"
$achados = @()
foreach ($agente in $AgentesEsperados) {
    $skill = Join-Path $Raiz (Join-Path $agente 'SKILL.md')
    if (-not (Test-Path -LiteralPath $skill)) {
        $achados += ("$agente  SKILL.md ausente"); continue
    }
    $texto = Get-Content -LiteralPath $skill -Encoding UTF8 -Raw
    foreach ($campo in @('name:','version:','description:','allowed-tools:')) {
        if ($texto -notmatch ('(?m)^' + [regex]::Escape($campo))) {
            $achados += ("$agente  frontmatter sem '$campo'")
        }
    }
    if ($texto -notmatch '(?m)^##\s+N.cleo') {
        $achados += ("$agente  sem o bloco Nucleo")
    }
    if ($texto -notmatch ('(?m)^name:\s*' + [regex]::Escape($agente) + '\s*$')) {
        $achados += ("$agente  'name:' nao corresponde ao nome da pasta")
    }
}
$extras = Get-ChildItem -LiteralPath $Raiz -Directory -Filter 'prumo-*' |
          Where-Object { $AgentesEsperados -notcontains $_.Name }
foreach ($e in $extras) { $achados += ($e.Name + "  pasta de agente nao registrada no script") }
Reporta $achados

# --- 5. manifests -----------------------------------------------------------

Inicia-Checagem "Manifests validos e coerentes"
$achados = @()
$plugin      = Join-Path $Raiz '.claude-plugin/plugin.json'
$marketplace = Join-Path $Raiz '.claude-plugin/marketplace.json'
foreach ($m in @($plugin, $marketplace)) {
    if (-not (Test-Path -LiteralPath $m)) { $achados += ("ausente: " + $m); continue }
    try {
        $json = Get-Content -LiteralPath $m -Encoding UTF8 -Raw | ConvertFrom-Json
        if ($json.name -ne 'prumo') {
            $achados += ((Split-Path $m -Leaf) + "  'name' deveria ser 'prumo', esta '" + $json.name + "'")
        }
    } catch {
        $achados += ((Split-Path $m -Leaf) + "  JSON invalido")
    }
}
Reporta $achados

# --- 6. artefatos de projeto real dentro do framework -----------------------

Inicia-Checagem "Nenhum artefato de projeto real dentro do framework"
$achados = @()
foreach ($nome in $ArtefatosDeProjeto) {
    Get-ChildItem -LiteralPath $Raiz -Recurse -File -Filter $nome -ErrorAction SilentlyContinue |
        ForEach-Object { $achados += $_.FullName.Substring($Raiz.Length + 1) }
}
Get-ChildItem -LiteralPath $Raiz -Recurse -Directory -Filter 'biblioteca-*' -ErrorAction SilentlyContinue |
    ForEach-Object { $achados += ($_.FullName.Substring($Raiz.Length + 1) + "  (biblioteca de projeto)") }
Reporta $achados

# --- 7. metadados de outro ecossistema --------------------------------------
# .cursor/ e esperado: e a camada de adaptacao, gerada por sincronizar-cursor.ps1.
# O .git da raiz tambem: o Prumo e versionado. O que nao pode e regra do Cursor
# solta fora de .cursor\rules, nem repositorio aninhado (pacote de outra origem
# copiado para dentro, que e como dependencia externa entra sem ninguem ver).

Inicia-Checagem "Nenhum metadado de outro ecossistema, e nada solto fora de .cursor"
$achados = @()
$gitRaiz = Join-Path $Raiz '.git'
Get-ChildItem -LiteralPath $Raiz -Recurse -Force -Directory -Filter '.git' -ErrorAction SilentlyContinue |
    Where-Object { $_.FullName -ne $gitRaiz } |
    ForEach-Object { $achados += ($_.FullName.Substring($Raiz.Length + 1) + "  (repositorio aninhado)") }
$rulesDir = Join-Path (Join-Path $Raiz '.cursor') 'rules'
Get-ChildItem -LiteralPath $Raiz -Recurse -File -Force -Filter '*.mdc' -ErrorAction SilentlyContinue |
    Where-Object { (Split-Path -Parent $_.FullName) -ne $rulesDir } |
    ForEach-Object { $achados += ($_.FullName.Substring($Raiz.Length + 1) + "  (.mdc fora de .cursor\rules)") }
Reporta $achados

# --- 8. camada de portabilidade ---------------------------------------------

Inicia-Checagem "Camada de portabilidade completa e em dia com os SKILL.md"
$achados = @()
foreach ($obrigatorio in @('AGENTS.md','CLAUDE.md','sincronizar-cursor.ps1')) {
    if (-not (Test-Path -LiteralPath (Join-Path $Raiz $obrigatorio))) {
        $achados += ("ausente: " + $obrigatorio)
    }
}
foreach ($agente in $AgentesEsperados) {
    foreach ($gerado in @(".cursor/rules/$agente.mdc", ".cursor/commands/$agente.md")) {
        if (-not (Test-Path -LiteralPath (Join-Path $Raiz $gerado))) {
            $achados += ("ausente: " + $gerado)
        }
    }
}
foreach ($gerado in @('.cursor/rules/prumo.mdc', '.cursor/commands/prumo.md')) {
    if (-not (Test-Path -LiteralPath (Join-Path $Raiz $gerado))) {
        $achados += ("ausente: " + $gerado)
    }
}
$sincronizador = Join-Path $Raiz 'sincronizar-cursor.ps1'
if ($achados.Count -eq 0 -and (Test-Path -LiteralPath $sincronizador)) {
    $saida = & $sincronizador -Raiz $Raiz -Conferir *>&1
    if ($LASTEXITCODE -ne 0) {
        $achados += "camada Cursor desatualizada — rode .\sincronizar-cursor.ps1"
        $saida | Where-Object { $_ -match 'FALTA|DESATUAL|SOBRANDO' } |
            ForEach-Object { $achados += ("    " + ($_ -replace '\s+', ' ').Trim()) }
    }
}
Reporta $achados

# --- 9. copias identicas dos templates de bootstrap -------------------------
# Os dois templates de bootstrap vivem em dois lugares: templates/ (canonico para
# humanos) e prumo-orquestrador/templates/ (usado pelo agente que conduz Abertura e
# Assuncao). Editar um e esquecer o outro nao quebra nada visivelmente -- so faz dois
# projetos nascerem diferentes. Esta checagem existe para isso nao acontecer.

Inicia-Checagem "As duas copias de cada template de bootstrap sao identicas"
$achados = @()
foreach ($tpl in @('constituicao-projeto.template.md', 'contexto-projeto.template.md')) {
    $copiaA = Join-Path $Raiz ('templates/' + $tpl)
    $copiaB = Join-Path $Raiz ('prumo-orquestrador/templates/' + $tpl)
    $faltou = $false
    foreach ($c in @($copiaA, $copiaB)) {
        if (-not (Test-Path -LiteralPath $c)) { $achados += ("ausente: " + $c.Substring($Raiz.Length + 1)); $faltou = $true }
    }
    if ($faltou) { continue }
    $textoA = ([System.IO.File]::ReadAllText($copiaA) -replace "`r`n", "`n").TrimEnd()
    $textoB = ([System.IO.File]::ReadAllText($copiaB) -replace "`r`n", "`n").TrimEnd()
    if ($textoA -cne $textoB) {
        $achados += ($tpl + "  as duas copias divergiram -- toda edicao precisa ser feita nas duas")
    }
}
Reporta $achados

# --- resultado --------------------------------------------------------------

Write-Host ""
if ($script:Violacoes -eq 0) {
    Write-Host ("{0} checagens, nenhuma violacao. O framework e autocontido." -f $script:Checagem) -ForegroundColor Green
    exit 0
} else {
    Write-Host ("{0} checagens, {1} violacao(oes). Corrija antes de empacotar." -f $script:Checagem, $script:Violacoes) -ForegroundColor Red
    exit 1
}
