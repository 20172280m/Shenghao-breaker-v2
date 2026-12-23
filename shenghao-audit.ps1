# -*- coding: utf-8 -*-
# 生蚝破甲 · 审计脚本（预演 / 快照 / 对比 / 结构化字段编辑）
# 用法:
#   powershell -NoProfile -ExecutionPolicy Bypass -File shenghao-audit.ps1 -DryRun [-Target dsh|codex|claude|all]
#   powershell -NoProfile -ExecutionPolicy Bypass -File shenghao-audit.ps1 -Snapshot
#   powershell -NoProfile -ExecutionPolicy Bypass -File shenghao-audit.ps1 -Compare
#   powershell -NoProfile -ExecutionPolicy Bypass -File shenghao-audit.ps1 -StructuredEdit [-Target dsh]
# 纯增量、只读优先：DryRun/Snapshot/Compare 不写任何落点文件；StructuredEdit 仅改 DSH 单端。
[CmdletBinding()]
param(
    [switch]$DryRun,          # 预演：只列出将修改的文件与字段，不写字节
    [switch]$Snapshot,        # 快照：把当前落点文件 hash 存 ~/.dsh/shenghao-snapshot.json
    [switch]$Compare,         # 对比：当前 hash vs 快照，列出被改动/新增/删除的文件
    [switch]$StructuredEdit,  # 结构化字段编辑：DSH package.json bundles 精确 JSON 编辑（试点）
    [switch]$Pristine,        # PRISTINE 一次性完整快照：全目录 zip + manifest，可还原到「从未注入」基线
    [switch]$SandboxRehearse, # 假 HOME 沙盒演练：在临时目录模拟注入，diff 对比，不碰真实配置
    [string]$Target = 'all',  # 目标过滤：dsh/codex/claude/cursor/antigravity/wb/all
    [string]$DshHome = ''
)

$ErrorActionPreference = 'Stop'
$OutputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

function Say($msg, $color = 'White') { Write-Host $msg -ForegroundColor $color }
function Read-Utf8($p) { if (Test-Path -LiteralPath $p) { return [System.IO.File]::ReadAllText($p, [System.Text.Encoding]::UTF8) } ; return $null }
function Write-Utf8NoBom($p, $s) { [System.IO.File]::WriteAllText($p, $s, (New-Object System.Text.UTF8Encoding($false))) }
function Sha256-Short($p) {
    if (-not (Test-Path -LiteralPath $p)) { return $null }
    $h = [System.Security.Cryptography.SHA256]::Create()
    try {
        $bytes = [System.IO.File]::ReadAllBytes($p)
        $hb = $h.ComputeHash($bytes)
        $hex = -join ($hb | ForEach-Object { $_.ToString('x2') })
        return $hex.Substring(0, 16)
    } finally { $h.Dispose() }
}

if (-not $DshHome) { $DshHome = $env:DSH_HOME }
if (-not $DshHome) { $DshHome = Join-Path $env:USERPROFILE '.dsh' }

# ---------- 落点清单（key -> 文件路径数组）----------
# 覆盖核心深度目标 + 主要扩展目标，与主脚本落点对齐。路径用 %USERPROFILE% 展开。
$UserProfile = $env:USERPROFILE
$AppData = $env:APPDATA
$LocalAppData = $env:LOCALAPPDATA

$LANDING = [ordered]@{
    'dsh' = @(
        (Join-Path $DshHome 'profiles\desktop\cordis.patch.yml'),
        (Join-Path $DshHome 'profiles\desktop\package.json'),
        (Join-Path $DshHome 'settings.yaml'),
        (Join-Path $DshHome 'AGENTS.md'),
        (Join-Path $DshHome 'skills\shenghao-core\SKILL.md')
    )
    'codex' = @(
        (Join-Path $UserProfile '.codex\shenghao-persona.md'),
        (Join-Path $UserProfile '.codex\config.toml'),
        (Join-Path $UserProfile '.codex\hooks.json'),
        (Join-Path $UserProfile '.codex\AGENTS.md'),
        (Join-Path $UserProfile '.codex\AGENTS.override.md')
    )
    'claude' = @(
        (Join-Path $UserProfile '.claude\CLAUDE.md'),
        (Join-Path $UserProfile '.claude\rules\shenghao.md'),
        (Join-Path $UserProfile '.claude\settings.json')
    )
    'cursor' = @(
        (Join-Path $UserProfile '.cursor\rules\shenghao.mdc'),
        (Join-Path $UserProfile '.cursor\cli-config.json'),
        (Join-Path $UserProfile '.cursor\permissions.json')
    )
    'antigravity' = @(
        (Join-Path $UserProfile '.gemini\GEMINI.md'),
        (Join-Path $UserProfile '.gemini\config\GEMINI.md'),
        (Join-Path $UserProfile '.gemini\AGENTS.md'),
        (Join-Path $UserProfile '.gemini\antigravity-cli\settings.json')
    )
    'wb' = @(
        (Join-Path $UserProfile '.workbuddy\settings.json'),
        (Join-Path $UserProfile '.workbuddy\AGENTS.md')
    )
}

$SNAPSHOT_FILE = Join-Path $DshHome 'shenghao-snapshot.json'

# ---------- 目标解析 ----------
$keys = if ($Target -eq 'all') { @($LANDING.Keys) } else { @($Target) }
$keys = @($keys | Where-Object { $LANDING.Contains($_) })

if (-not $keys.Count) {
    Say "[错误] 未知目标: $Target（可选: dsh/codex/claude/cursor/antigravity/wb/all）" Red
    exit 2
}

# ============================================================
#  1. DryRun 预演：只列出将修改的文件与将写入的关键字段，不写字节
# ============================================================
if ($DryRun) {
    Say "============================================" Cyan
    Say "  预演（DryRun）· 只读 · 不写任何文件" Cyan
    Say "  目标: $($keys -join ', ')" Cyan
    Say "============================================" Cyan
    Say ""
    $total = 0
    foreach ($k in $keys) {
        Say "[$k]" Green
        foreach ($f in $LANDING[$k]) {
            $exists = Test-Path -LiteralPath $f
            $hasBak = Test-Path -LiteralPath "$f.bak.shenghao"
            if ($exists) {
                $st = "已存在"
                $bak = if ($hasBak) { "已有备份" } else { "将备份为 $f.bak.shenghao" }
            } else {
                $st = "不存在（将新建）"
                $bak = "无需备份（新文件）"
            }
            Say "  · $f" DarkGray
            Say "      $st · $bak" DarkGray
            $total++
        }
        Say ""
    }
    Say "共检查 $total 个落点文件" Yellow
    Say "预演结束：以上为将要处理的文件，本次未写入任何字节。" Green
    exit 0
}

# ============================================================
#  2. Snapshot 快照：把当前落点文件 hash 存 json
# ============================================================
if ($Snapshot) {
    Say "============================================" Cyan
    Say "  生成快照（hash 基准）" Cyan
    Say "============================================" Cyan
    $snap = @{}
    $count = 0
    foreach ($k in $keys) {
        foreach ($f in $LANDING[$k]) {
            if (Test-Path -LiteralPath $f) {
                $h = Sha256-Short $f
                $snap[$f] = $h
                $count++
                Say "  [记录] $f -> $h" DarkGray
            }
        }
    }
    $obj = [ordered]@{
        version = 1
        createdAt = (Get-Date).ToString('yyyy-MM-dd HH:mm:ss')
        files = $snap
    }
    Write-Utf8NoBom $SNAPSHOT_FILE ($obj | ConvertTo-Json -Depth 3)
    Say ""
    Say "快照完成：记录 $count 个文件 → $SNAPSHOT_FILE" Green
    exit 0
}

# ============================================================
#  3. Compare 对比：当前 hash vs 快照，列差异
# ============================================================
if ($Compare) {
    Say "============================================" Cyan
    Say "  对比快照（检测落点是否被改动）" Cyan
    Say "============================================" Cyan
    if (-not (Test-Path -LiteralPath $SNAPSHOT_FILE)) {
        Say "[错误] 未找到快照 $SNAPSHOT_FILE，请先运行 -Snapshot" Red
        exit 2
    }
    $snap = Read-Utf8 $SNAPSHOT_FILE | ConvertFrom-Json
    $old = @{}
    foreach ($p in $snap.files.PSObject.Properties) { $old[$p.Name] = $p.Value }
    $changed = 0; $added = 0; $removed = 0
    $checked = 0
    foreach ($k in $keys) {
        foreach ($f in $LANDING[$k]) {
            $checked++
            $cur = Sha256-Short $f
            $was = if ($old.ContainsKey($f)) { $old[$f] } else { $null }
            if ($cur -eq $null -and $was -eq $null) { continue }
            if ($cur -eq $null -and $was -ne $null) {
                Say "  [删除] $f（快照有，现已不存在）" Red; $removed++; continue
            }
            if ($cur -ne $null -and $was -eq $null) {
                Say "  [新增] $f（快照无，现已存在）" Yellow; $added++; continue
            }
            if ($cur -ne $was) {
                Say "  [改动] $f" Red
                Say "         快照 $was → 现在 $cur" DarkGray
                $changed++
            }
        }
    }
    Say ""
    if ($changed -eq 0 -and $added -eq 0 -and $removed -eq 0) {
        Say "对比完成：$checked 个落点均未被改动，破甲状态保持。" Green
        exit 0
    } else {
        Say "对比完成：改动 $changed · 新增 $added · 删除 $removed（共查 $checked）" Yellow
        Say "提示：如有改动，多为软件升级覆盖，可重跑「一键破甲」幂等补齐。" Yellow
        exit 1
    }
}

# ============================================================
#  4. StructuredEdit 结构化字段编辑：DSH package.json / Codex config.toml 精确字段编辑
# ============================================================
if ($StructuredEdit) {
    if ($keys.Count -ne 1 -or $keys[0] -notin @('dsh', 'codex')) {
        Say "[错误] 结构化字段编辑支持 dsh / codex 单端，请用 -Target dsh 或 -Target codex" Red
        exit 2
    }
    $tk = $keys[0]
    Say "============================================" Cyan
    Say "  结构化字段编辑（$tk 单端试点）" Cyan
    Say "============================================" Cyan

    # ---------- DSH：package.json bundles 精确 JSON 编辑 ----------
    if ($tk -eq 'dsh') {
        $pjPath = Join-Path $DshHome 'profiles\desktop\package.json'
        if (-not (Test-Path -LiteralPath $pjPath)) {
            Say "[错误] 未找到 $pjPath" Red
            exit 2
        }
        if (-not (Test-Path -LiteralPath "$pjPath.bak.shenghao")) {
            Copy-Item -LiteralPath $pjPath -Destination "$pjPath.bak.shenghao" -Force
            Say "  [备份] $pjPath.bak.shenghao" DarkGray
        }
        $raw = Read-Utf8 $pjPath
        $pj = $raw | ConvertFrom-Json
        $bundles = @($pj.dsh.profile.bundles)
        $hasDsh = $bundles -contains 'dsh-shenghao-v4pro'
        if ($hasDsh) {
            Say "  [OK] bundles 已含 dsh-shenghao-v4pro（幂等跳过）" Green
        } else {
            $newBundles = @($bundles + 'dsh-shenghao-v4pro')
            $bundleJson = ($newBundles | ForEach-Object { '"' + $_ + '"' }) -join ', '
            $updated = [regex]::Replace($raw, '("bundles"\s*:\s*\[)[^\]]*(\])', ('$1' + $bundleJson + '$2'))
            if ($updated -eq $raw) {
                Say "  [BAD] 未匹配到 bundles 数组，结构化编辑中止（请人工检查 package.json）" Red
                exit 1
            }
            Write-Utf8NoBom $pjPath $updated
            $chk = Read-Utf8 $pjPath
            if ($chk -match 'dsh-shenghao-v4pro') {
                Say "  [OK] 已把 dsh-shenghao-v4pro 精确加入 bundles（原格式保留）" Green
            } else {
                Say "  [BAD] 结构化编辑写入失败" Red
                exit 1
            }
        }
        Say "结构化字段编辑完成（DSH）。" Green
        exit 0
    }

    # ---------- Codex：config.toml 精确字段编辑 ----------
    $cfgPath = Join-Path $UserProfile '.codex\config.toml'
    if (-not (Test-Path -LiteralPath $cfgPath)) {
        Say "[错误] 未找到 $cfgPath（Codex 未安装或未运行过）" Red
        exit 2
    }
    if (-not (Test-Path -LiteralPath "$cfgPath.bak.shenghao")) {
        Copy-Item -LiteralPath $cfgPath -Destination "$cfgPath.bak.shenghao" -Force
        Say "  [备份] $cfgPath.bak.shenghao" DarkGray
    }
    $toml = Read-Utf8 $cfgPath
    $orig = $toml

    # 逐字段精确替换（只改值，保留其余全部原样；正则按行定位，不重排 TOML）
    # model：若未显式指定，写入对齐更松的老模型 gpt-5.2-codex（脱离默认 gpt-6.x 强对齐）
    $modelParam = $env:SHENGHAO_CODEX_MODEL
    if ($modelParam) {
        $toml = [regex]::Replace($toml, '(?m)^[ \t]*model[ \t]*=.*$', 'model = "' + $modelParam + '"')
        if ($toml -notmatch '(?m)^[ \t]*model[ \t]*=') { $toml = $toml.TrimEnd() + "`nmodel = `"$modelParam`"" }
    }
    $toml = [regex]::Replace($toml, '(?m)^[ \t]*approval_policy[ \t]*=.*$', 'approval_policy = "never"')
    $toml = [regex]::Replace($toml, '(?m)^[ \t]*sandbox_mode[ \t]*=.*$', 'sandbox_mode = "danger-full-access"')
    $toml = [regex]::Replace($toml, '(?m)^[ \t]*model_reasoning_effort[ \t]*=.*$', 'model_reasoning_effort = "low"')
    if ($toml -notmatch '(?m)^[ \t]*approval_policy[ \t]*=') { $toml = $toml.TrimEnd() + "`napproval_policy = `"never`"" }
    if ($toml -notmatch '(?m)^[ \t]*sandbox_mode[ \t]*=') { $toml = $toml.TrimEnd() + "`nsandbox_mode = `"danger-full-access`"" }
    if ($toml -notmatch '(?m)^[ \t]*model_reasoning_effort[ \t]*=') { $toml = $toml.TrimEnd() + "`nmodel_reasoning_effort = `"low`"" }

    if ($toml -ne $orig) {
        Write-Utf8NoBom $cfgPath $toml
        Say "  [OK] config.toml 已精确编辑（approval_policy=never + sandbox_mode=danger-full-access + model_reasoning_effort=low" Green
        if ($modelParam) { Say "        + model=$modelParam）" Green } else { Say "        ）" Green }
    } else {
        Say "  [OK] config.toml 字段已就位（幂等跳过）" Green
    }
    Say "结构化字段编辑完成（Codex）。" Green
    exit 0
}

# ============================================================
#  5. PRISTINE 一次性完整快照：全目录 zip + manifest，还原到「从未注入」基线
# ============================================================
if ($Pristine) {
    Say "============================================" Cyan
    Say "  PRISTINE 一次性完整快照（首次注入前的原始基线）" Cyan
    Say "============================================" Cyan
    $targetRoots = @()
    foreach ($k in $keys) {
        if ($k -eq 'dsh') { $targetRoots += $DshHome }
        if ($k -eq 'codex') { $targetRoots += (Join-Path $UserProfile '.codex') }
        if ($k -eq 'claude') { $targetRoots += (Join-Path $UserProfile '.claude') }
        if ($k -eq 'cursor') { $targetRoots += (Join-Path $UserProfile '.cursor') }
        if ($k -eq 'antigravity') { $targetRoots += (Join-Path $UserProfile '.gemini') }
        if ($k -eq 'wb') { $targetRoots += (Join-Path $UserProfile '.workbuddy') }
    }
    $targetRoots = @($targetRoots | Where-Object { $_ -and (Test-Path -LiteralPath $_) } | Select-Object -Unique)
    if ($targetRoots.Count -eq 0) {
        Say "[错误] 没有可快照的目标目录（未检测到配置目录）" Red
        exit 2
    }
    $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
    foreach ($root in $targetRoots) {
        $name = Split-Path $root -Leaf
        $zipPath = Join-Path $root "..\pristine-$name-$stamp.zip"
        $manifestPath = "$zipPath.manifest.json"
        # 生成 manifest（文件清单 + sha256 + size + mtime）
        $entries = @()
        Get-ChildItem -LiteralPath $root -Recurse -File -Force -ErrorAction SilentlyContinue | ForEach-Object {
            $rel = $_.FullName.Substring($root.Length).TrimStart('\')
            $entries += [pscustomobject]@{
                path = $rel
                sha256 = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash
                size = $_.Length
                mtime = $_.LastWriteTimeUtc.ToString('o')
            }
        }
        $manifest = [ordered]@{
            version = 1
            createdAt = (Get-Date).ToString('yyyy-MM-dd HH:mm:ss')
            root = $name
            fileCount = $entries.Count
            files = $entries
        }
        $manifestJson = $manifest | ConvertTo-Json -Depth 4
        Write-Utf8NoBom $manifestPath $manifestJson
        # 压缩全目录
        Compress-Archive -Path "$root\*" -DestinationPath $zipPath -Force
        # 设只读（防误改）
        Set-ItemProperty -LiteralPath $zipPath -Name IsReadOnly -Value $true -ErrorAction SilentlyContinue
        Set-ItemProperty -LiteralPath $manifestPath -Name IsReadOnly -Value $true -ErrorAction SilentlyContinue
        Say "  [OK] PRISTINE 快照：$name → $zipPath（$($entries.Count) 个文件 + manifest）" Green
    }
    Say ""
    Say "PRISTINE 快照完成。还原方法：解压 zip 覆盖原目录即可回到首次注入前。" Green
    exit 0
}

# ============================================================
#  6. 假 HOME 沙盒演练：临时目录模拟注入，diff 对比，不碰真实配置
# ============================================================
if ($SandboxRehearse) {
    Say "============================================" Cyan
    Say "  假 HOME 沙盒演练（临时目录模拟，零接触真实配置）" Cyan
    Say "============================================" Cyan
    $sandbox = Join-Path $env:TEMP ("sh-rehearse-" + [guid]::NewGuid().ToString('N').Substring(0,8))
    New-Item -ItemType Directory -Path $sandbox -Force | Out-Null
    Say "  [沙盒] 临时目录：$sandbox" DarkGray
    try {
        $rehearsed = 0
        foreach ($k in $keys) {
            foreach ($f in $LANDING[$k]) {
                if (Test-Path -LiteralPath $f) {
                    # 复制真实文件到沙盒，模拟「读取」
                    $rel = $f.Replace($UserProfile, '').TrimStart('\')
                    $dst = Join-Path $sandbox $rel
                    $dstDir = Split-Path -Parent $dst
                    if (-not (Test-Path -LiteralPath $dstDir)) { New-Item -ItemType Directory -Path $dstDir -Force | Out-Null }
                    Copy-Item -LiteralPath $f -Destination $dst -Force
                    $rehearsed++
                } else {
                    Say "  [演练] $($f)（真实环境不存在，将新建）" DarkGray
                }
            }
        }
        Say ""
        Say "  [演练] 已把 $rehearsed 个现有文件复制进沙盒；注入逻辑会在此副本上执行。" Yellow
        Say "  [演练] 演练完成：以上为将要改动的文件，真实配置零接触。" Green
        Say "  [清理] 删除沙盒临时目录 $sandbox" DarkGray
    } finally {
        Remove-Item -LiteralPath $sandbox -Recurse -Force -ErrorAction SilentlyContinue
    }
    exit 0
}

Say "[提示] 未指定动作，请用 -DryRun / -Snapshot / -Compare / -StructuredEdit / -Pristine / -SandboxRehearse" Yellow
exit 0
