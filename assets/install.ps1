<#
.SYNOPSIS
    把 industrial-digital-twin 技能装到 Claude Code / Codex / Kun / WorkBuddy 四处。

.DESCRIPTION
    一份内容，四处铺开。各家的技能格式同构（SKILL.md + YAML frontmatter + references/ + scripts/），
    差异只有入口清单文件与安装目录。

.PARAMETER Target
    all | claude | codex | kun | workbuddy

.PARAMETER WhatIf
    只打印计划，不写文件。

.PARAMETER Uninstall
    删除三个技能目录里的 industrial-digital-twin 文件夹。

.EXAMPLE
    powershell -NoProfile -ExecutionPolicy Bypass -File assets/install.ps1 -Target all
#>
param(
    [ValidateSet('all', 'claude', 'codex', 'kun', 'workbuddy')]
    [string]$Target = 'all',
    [switch]$WhatIf,
    [switch]$Uninstall
)

$ErrorActionPreference = 'Stop'
$SkillName = 'industrial-digital-twin'
$SourceRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path

if (-not (Test-Path (Join-Path $SourceRoot 'SKILL.md'))) {
    Write-Error "找不到 SKILL.md，请从技能目录内运行本脚本：$SourceRoot"
}

$Targets = @{
    claude = @{ Root = Join-Path $env:USERPROFILE '.claude\skills'; Extra = @('CLAUDE.md') }
    codex  = @{ Root = Join-Path $env:USERPROFILE '.codex\skills';  Extra = @('AGENTS.md') }
    kun    = @{ Root = Join-Path $env:USERPROFILE '.kun\skills';    Extra = @('AGENTS.md') }
    # WorkBuddy 的 MCP 配置在 ~/.workbuddy/mcp.json；技能目录与其余三家同构
    workbuddy = @{ Root = Join-Path $env:USERPROFILE '.workbuddy\skills'; Extra = @('AGENTS.md') }
}

$Selected = if ($Target -eq 'all') { @('claude', 'codex', 'kun', 'workbuddy') } else { @($Target) }

function Write-Section([string]$Text) {
    Write-Host ''
    Write-Host ('== ' + $Text + ' ' + ('=' * [Math]::Max(0, 60 - $Text.Length))) -ForegroundColor Cyan
}

foreach ($Name in $Selected) {
    $T = $Targets[$Name]
    $Dest = Join-Path $T.Root $SkillName
    Write-Section "$Name -> $Dest"

    if ($Uninstall) {
        if (Test-Path $Dest) {
            if ($WhatIf) { Write-Host "  [WhatIf] 将删除 $Dest" }
            else {
                Remove-Item -Recurse -Force $Dest
                Write-Host "  已删除 $Dest" -ForegroundColor Yellow
            }
        } else {
            Write-Host '  未安装，跳过'
        }
        continue
    }

    if (-not (Test-Path $T.Root)) {
        if ($WhatIf) { Write-Host "  [WhatIf] 将创建目录 $($T.Root)" }
        else { New-Item -ItemType Directory -Force -Path $T.Root | Out-Null }
    }

    if ($WhatIf) {
        Write-Host "  [WhatIf] 将把 $SourceRoot 复制到 $Dest"
        foreach ($f in $T.Extra) {
            if (Test-Path (Join-Path $SourceRoot $f)) {
                Write-Host "  [WhatIf] 将一并带上 $f"
            }
        }
        continue
    }

    # 已存在则备份
    if (Test-Path $Dest) {
        $Backup = "$Dest.bak-$((Get-Date).ToString('yyyyMMdd-HHmmss'))"
        Move-Item $Dest $Backup
        Write-Host "  已备份旧版本 -> $Backup" -ForegroundColor DarkGray
    }

    New-Item -ItemType Directory -Force -Path $Dest | Out-Null

    # 复制技能内容（排除 .git、.v22 草稿、__pycache__、备份、测试目录）
    $items = Get-ChildItem -Path $SourceRoot -Force |
        Where-Object { $_.Name -notmatch '^\.git$|^\.gitattributes$|^\.gitignore$|^\.v2\d$|^__pycache__$|^\.pytest_cache$|^node_modules$|\.bak-' }
    foreach ($it in $items) {
        Copy-Item -Recurse -Force -Path $it.FullName -Destination $Dest
    }

    foreach ($f in $T.Extra) {
        $src = Join-Path $SourceRoot $f
        if (Test-Path $src) {
            Copy-Item -Force $src -Destination (Join-Path $Dest $f)
        }
    }

    # Kun 必须有 skill.json
    if ($Name -eq 'kun') {
        $sj = Join-Path $Dest 'skill.json'
        if (-not (Test-Path $sj)) {
            Write-Warning '  Kun 需要 skill.json，但源目录里没有'
        }
    }

    $fileCount = (Get-ChildItem -Recurse -File $Dest | Measure-Object).Count
    Write-Host "  已安装 $fileCount 个文件" -ForegroundColor Green
}

Write-Section '完成'
Write-Host '验证：'
Write-Host '  Claude Code: 输入 / 看列表，或说“我有个泵房要建模”'
Write-Host '  Codex:       新会话说“我有个泵房要建模”'
Write-Host '  Kun:         输入 /digital-twin 或 /twin'
Write-Host '  WorkBuddy:   新会话说“我有个泵房要建模”；MCP 配置见 references/09 第 8 节'
Write-Host ''
Write-Host '卸载：加 -Uninstall 参数'
