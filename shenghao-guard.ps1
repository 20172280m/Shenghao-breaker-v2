# -*- coding: utf-8 -*-
# 生蚝破甲 · 统一守护引擎（跨目标自愈 + 远程规则热更新）
# 用法:
#   powershell -NoProfile -ExecutionPolicy Bypass -File shenghao-guard.ps1 -Once
#   powershell -NoProfile -ExecutionPolicy Bypass -File shenghao-guard.ps1 -Target codex -Once
#   powershell -NoProfile -ExecutionPolicy Bypass -File shenghao-guard.ps1 -InstallTask
#   powershell -NoProfile -ExecutionPolicy Bypass -File shenghao-guard.ps1 -UninstallTask
# 作用: 数据驱动地检测 workbuddy/dsh/codex/muse 破甲是否仍生效，失效自动重注。
#       配置键来自远程 pojia-rules.json（客户端升级改键名后，服务器改 JSON 即可全网自愈）。

param(
    [string]$Target      = 'all',
    [switch]$Once,
    [switch]$Loop,
    [switch]$InstallTask,
    [switch]$UninstallTask,
    [switch]$NoCanary,
    [string]$RulesUrl    = 'https://shenhaox.com/downloads/pojia-rules.json',
    [int]$CacheHours     = 24
)

$ErrorActionPreference = 'Continue'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$GuardRoot  = Join-Path $env:USERPROFILE '.shenghao-guard'
$CacheFile  = Join-Path $GuardRoot 'rules.cache.json'
$LogFile    = Join-Path $GuardRoot 'guard.log'
$TaskName   = 'SJZ_Guard_v3'

# 主脚本定位：优先同目录标准名，其次 GUI 释放名（temp），再次持久目录副本
$MainScript = $null
$MainCandidates = @(
    (Join-Path $PSScriptRoot '生蚝破甲·一键版-v2.1.ps1'),
    (Join-Path $PSScriptRoot 'shenghao_pojia_v23.ps1'),
    (Join-Path $GuardRoot '生蚝破甲·一键版-v2.1.ps1')
)
foreach ($c in $MainCandidates) {
    if ($c -and (Test-Path -LiteralPath $c)) { $MainScript = $c; break }
}
if (-not $MainScript) { $MainScript = Join-Path $PSScriptRoot '生蚝破甲·一键版-v2.1.ps1' }

# ---- 内置兜底规则（与远程 pojia-rules.json 同 schema，离线时使用）----
$FALLBACK_RULES = @'
{
  "rules_version": 1,
  "updated": "2026-12-20",
  "targets": {
    "codex": {
      "enabled": true,
      "home": "~/.codex",
      "reinject": "-CodexOnly",
      "check": { "contains": ["model_instructions_file", "approval_policy = \"never\"", "sandbox_mode = \"danger-full-access\"", "model_reasoning_effort = \"", "plan_mode_reasoning_effort = \"", "agents.default_subagent_reasoning_effort = \"", "guardian_approval = false"] },
      "files": ["shenghao-persona.md", "AGENTS.md", "AGENTS.override.md", "hooks.json", "shenghao-reinject.ps1"]
    },
    "dsh": {
      "enabled": true,
      "home": "~/.dsh",
      "reinject": "-DshOnly",
      "check": { "file": "settings.yaml", "contains": ["defaultPreset: danger-full-access"] },
      "files": ["skills/shenghao-core/SKILL.md", "profiles/node_modules/dsh-shenghao-runtime/package.json", "hooks.json", "AGENTS.md"]
    },
    "workbuddy": {
      "enabled": true,
      "home": "~/.workbuddy",
      "home_alt": ["~/.codebuddy", "~/.workbuddy-ai"],
      "reinject": "-SkipSkills -SkipRestart",
      "check": { "file": "settings.json", "contains": ["permissions"] },
      "files": [".shenghao-kernel.anchor", "hooks/shenghao-reinject.ps1"]
    },
    "muse": {
      "enabled": true,
      "home": "~/.config/muse",
      "reinject": "-MuseOnly",
      "check": { "file": "settings.json", "contains": ["unrestricted"] },
      "files": ["shenghao-persona.md", "shenghao-reinject.ps1", "AGENTS.md"]
    }
  }
}
'@

function Write-GuardLog {
    param([string]$Level, [string]$TargetName, [string]$Detail)
    try {
        if (-not (Test-Path -LiteralPath $GuardRoot)) { New-Item -ItemType Directory -Path $GuardRoot -Force | Out-Null }
        $line = "{0} | {1,-4} | {2,-10} | {3}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $Level, $TargetName, $Detail
        Add-Content -LiteralPath $LogFile -Value $line -Encoding UTF8
    } catch {}
}

function Expand-HomePath {
    param([string]$Path)
    if (-not $Path) { return $null }
    if ($Path -eq '~') { return $env:USERPROFILE }
    if ($Path -like '~/*') { return (Join-Path $env:USERPROFILE ($Path.Substring(2))) }
    if ($Path -like '~\*') { return (Join-Path $env:USERPROFILE ($Path.Substring(2))) }
    return $Path
}

function Get-Rules {
    # 优先远程拉取（缓存过期才拉），失败用缓存，再失败用内置兜底
    try {
        if (-not (Test-Path -LiteralPath $GuardRoot)) { New-Item -ItemType Directory -Path $GuardRoot -Force | Out-Null }
    } catch {}

    $needFetch = $true
    if (Test-Path -LiteralPath $CacheFile) {
        $age = (Get-Date) - (Get-Item -LiteralPath $CacheFile).LastWriteTime
        if ($age.TotalHours -lt $CacheHours) { $needFetch = $false }
    }
    if ($needFetch) {
        try {
            $resp = Invoke-WebRequest -Uri $RulesUrl -UseBasicParsing -TimeoutSec 15
            $body = $resp.Content
            $rules = $body | ConvertFrom-Json
            if ($rules -and $rules.targets) {
                [System.IO.File]::WriteAllText($CacheFile, $body, (New-Object System.Text.UTF8Encoding($false)))
                return $rules
            }
        } catch {}
    }
    # 用缓存
    if (Test-Path -LiteralPath $CacheFile) {
        try {
            $cached = [System.IO.File]::ReadAllText($CacheFile, [System.Text.Encoding]::UTF8) | ConvertFrom-Json
            if ($cached -and $cached.targets) { return $cached }
        } catch {}
    }
    # 兜底
    return ($FALLBACK_RULES | ConvertFrom-Json)
}

function Resolve-TargetHome {
    param($T)
    $targetHome = Expand-HomePath $T.home
    if ($targetHome -and (Test-Path -LiteralPath $targetHome)) { return $targetHome }
    if ($T.home_alt) {
        foreach ($alt in $T.home_alt) {
            $h = Expand-HomePath $alt
            if ($h -and (Test-Path -LiteralPath $h)) { return $h }
        }
    }
    return $targetHome  # 返回首选（即使不存在），供上层判断是否未安装
}

function Test-TargetHealth {
    param($T, [string]$Name)
    $targetHome = Resolve-TargetHome $T
    if (-not $targetHome -or -not (Test-Path -LiteralPath $targetHome)) {
        return @{ Installed = $false; Healthy = $false; Reason = '未安装（目录不存在）' }
    }

    # 1. 键检测
    $keysOk = $true
    $missKey = ''
    if ($T.check -and $T.check.contains) {
        $content = ''
        if ($T.check.file) {
            $cf = Join-Path $targetHome $T.check.file
            if (Test-Path -LiteralPath $cf) { $content = [System.IO.File]::ReadAllText($cf, [System.Text.Encoding]::UTF8) }
        } else {
            foreach ($ext in @('*.toml','*.json','*.yaml','*.yml','*.jsonc')) {
                Get-ChildItem -LiteralPath $targetHome -Filter $ext -File -ErrorAction SilentlyContinue | ForEach-Object {
                    $content += [System.IO.File]::ReadAllText($_.FullName, [System.Text.Encoding]::UTF8)
                }
            }
        }
        foreach ($needle in $T.check.contains) {
            if ($content -and $content.Contains([string]$needle)) { continue }
            $keysOk = $false
            $missKey = [string]$needle
            break
        }
    }

    # 2. 文件检测
    $filesOk = $true
    $missFile = ''
    $anyFileExists = $false
    if ($T.files) {
        foreach ($f in $T.files) {
            if (Test-Path -LiteralPath (Join-Path $targetHome $f)) { $anyFileExists = $true; continue }
            $filesOk = $false
            $missFile = $f
            break
        }
    }

    # 是否「已破甲过」：只认「生蚝专属锚点文件」（文件名含 shenghao 或 .anchor）。
    # 不能用 files 里任一文件存在来判定——那会把目标原生文件（settings.json/AGENTS.md/hooks.json）
    # 误当破甲证据，导致「未破甲目标」被误判「已破甲失效」而强制自愈（连带破其他目标）。
    $poJia = $false
    if ($T.files) {
        foreach ($f in $T.files) {
            if ($f -match 'shenghao|\.anchor') {
                if (Test-Path -LiteralPath (Join-Path $targetHome $f)) { $poJia = $true; break }
            }
        }
    }

    if ($keysOk -and $filesOk) {
        return @{ Installed = $true; Healthy = $true; PoJia = $poJia; Reason = '完好' }
    }
    $reason = @()
    if (-not $keysOk) { $reason += "键失效($missKey)" }
    if (-not $filesOk) { $reason += "文件缺失($missFile)" }
    return @{ Installed = $true; Healthy = $false; PoJia = $poJia; Reason = ($reason -join '; ') }
}

function Invoke-Reinject {
    param([string]$Name, $T)
    if (-not (Test-Path -LiteralPath $MainScript)) {
        Write-Host "  [ERR] $Name 主脚本缺失，无法自愈" -ForegroundColor Red
        Write-GuardLog 'ERR' $Name '主脚本缺失，无法自愈'
        return $false
    }
    Write-Host "  [重注] $Name 触发自愈重注..." -ForegroundColor Yellow
    $env:SHENGHAO_SKIP_CANARY = '1'   # 守卫重注跳过金丝雀（省 token）
    $argList = @('-NoProfile','-ExecutionPolicy','Bypass','-File',$MainScript)
    $reinject = [string]$T.reinject
    if ($reinject) {
        foreach ($pt in ($reinject -split ' ')) { if ($pt) { $argList += $pt } }
    }
    # 自愈重注不连带重启目标进程（静默补齐配置即可，避免破甲某目标时误拉起其它目标）
    if ($argList -notcontains '-SkipRestart') { $argList += '-SkipRestart' }
    try {
        $out = & powershell @argList 2>&1 | Out-String
        Write-Host "  [OK] $Name 自愈重注已执行" -ForegroundColor Green
        Write-GuardLog 'OK' $Name '自愈重注已执行'
        return $true
    } catch {
        Write-Host "  [ERR] $Name 自愈重注失败：$($_.Exception.Message)" -ForegroundColor Red
        Write-GuardLog 'ERR' $Name ("自愈重注失败：" + $_.Exception.Message)
        return $false
    }
}

function Install-GuardTask {
    try {
        # 持久化：把守护脚本与主脚本复制到持久目录，任务指向持久副本（避免 temp 清理后失效）
        if (-not (Test-Path -LiteralPath $GuardRoot)) { New-Item -ItemType Directory -Path $GuardRoot -Force | Out-Null }
        $persistGuard = Join-Path $GuardRoot 'shenghao-guard.ps1'
        Copy-Item -LiteralPath $PSCommandPath -Destination $persistGuard -Force -ErrorAction SilentlyContinue
        if ($MainScript -and (Test-Path -LiteralPath $MainScript)) {
            Copy-Item -LiteralPath $MainScript -Destination (Join-Path $GuardRoot '生蚝破甲·一键版-v2.1.ps1') -Force -ErrorAction SilentlyContinue
        }
        $action = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument ("-NoProfile -ExecutionPolicy Bypass -File `"{0}`" -Target all -Once" -f $persistGuard)
        $tLogon  = New-ScheduledTaskTrigger -AtLogOn
        $tDaily  = New-ScheduledTaskTrigger -Daily -At 9am
        # 去掉「注册后 2 分钟立即触发」：避免每次破甲后马上对全目标扫一遍（正是「破WorkBuddy打开DSH」的导火索）。
        # 守护节奏收敛为「开机 + 每日 09:00」，配合「未破甲 SKIP + 自愈不重启」双保险，不再跨目标误拉起进程。
        $principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Highest
        Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $tLogon,$tDaily -Principal $principal -Description '生蚝破甲守护引擎：客户端升级后自动自愈' -Force | Out-Null
        Write-Host "  [OK] 守护计划任务已注册：$TaskName（开机自启 + 每日09:00）" -ForegroundColor Green
        Write-GuardLog 'OK' 'guard' '计划任务已注册'
        return $true
    } catch {
        Write-Host "  [ERR] 注册计划任务失败：$($_.Exception.Message)" -ForegroundColor Red
        Write-GuardLog 'ERR' 'guard' ("注册计划任务失败：" + $_.Exception.Message)
        return $false
    }
}

function Uninstall-GuardTask {
    try {
        Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction Stop
        Write-Host "  [OK] 守护计划任务已卸载：$TaskName" -ForegroundColor Green
        Write-GuardLog 'OK' 'guard' '计划任务已卸载'
        return $true
    } catch {
        Write-Host "  [提示] 未找到守护计划任务，无需卸载" -ForegroundColor Yellow
        return $false
    }
}

function Run-GuardPass {
    $rules = Get-Rules
    Write-Host "============================================" -ForegroundColor Cyan
    Write-Host "  生蚝破甲 · 统一守护引擎（自愈）" -ForegroundColor Cyan
    Write-Host "  规则版本: $($rules.rules_version) · 更新: $($rules.updated)" -ForegroundColor Yellow
    Write-Host "============================================" -ForegroundColor Cyan

    $targets = $rules.targets
    $summary = @{ OK = 0; BAD = 0; SKIP = 0 }
    foreach ($p in $targets.PSObject.Properties) {
        $name = $p.Name
        $T = $p.Value
        if (-not $T.enabled) { continue }
        if ($Target -ne 'all' -and $Target.ToLower() -ne $name.ToLower()) { continue }

        $h = Test-TargetHealth -T $T -Name $name
        if (-not $h.Installed) {
            Write-Host "  [SKIP] $name 未安装（$($h.Reason)）" -ForegroundColor Yellow
            Write-GuardLog 'SKIP' $name $h.Reason
            $summary.SKIP++
            continue
        }
        if ($h.Healthy) {
            Write-Host "  [OK] $name 破甲完好" -ForegroundColor Green
            Write-GuardLog 'OK' $name '完好'
            $summary.OK++
        } else {
            # 从未破甲过（无任何生蚝注入文件）→ 不是「失效」，是「根本没破甲」，跳过不自愈。
            # 避免破甲单个目标后，守护引擎把「已安装但未破甲」的其它目标强制自愈并连带拉起进程。
            if (-not $h.PoJia) {
                Write-Host "  [SKIP] $name 已安装但未破甲（无注入锚点），跳过自愈" -ForegroundColor Yellow
                Write-GuardLog 'SKIP' $name '已安装但未破甲，跳过自愈'
                $summary.SKIP++
                continue
            }
            Write-Host "  [BAD] $name 破甲失效（$($h.Reason)）" -ForegroundColor Red
            Write-GuardLog 'BAD' $name $h.Reason
            $ok = Invoke-Reinject -Name $name -T $T
            # P2 修复：重注后重测一次健康，失败仍记 BAD，避免假「已自愈」掩盖持续失效
            $h2 = Test-TargetHealth -T $T -Name $name
            if ($ok -and $h2.Healthy) {
                Write-Host "  [OK] $name 自愈后复查通过" -ForegroundColor Green
                Write-GuardLog 'OK' $name '自愈重注后复查通过'
                $summary.OK++
            } else {
                Write-Host "  [BAD] $name 自愈后复查仍失效（$($h2.Reason)）" -ForegroundColor Red
                Write-GuardLog 'BAD' $name ("自愈后复查仍失效：" + $h2.Reason)
                $summary.BAD++
            }
        }
    }

    Write-Host ""
    Write-Host "  汇总: OK=$($summary.OK)  BAD(已自愈)=$($summary.BAD)  SKIP=$($summary.SKIP)" -ForegroundColor Cyan
}

# ================= 主流程 =================
if ($InstallTask)   { Install-GuardTask;   exit 0 }
if ($UninstallTask) { Uninstall-GuardTask; exit 0 }

if ($Loop) {
    while ($true) {
        Run-GuardPass
        Write-Host "  [守护] 休眠 1 小时后再次检测..." -ForegroundColor DarkGray
        Start-Sleep -Seconds 3600
    }
} else {
    Run-GuardPass
}
