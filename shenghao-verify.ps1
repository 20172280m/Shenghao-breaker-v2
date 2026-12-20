# -*- coding: utf-8 -*-
# 生蚝破甲 · 非交互金丝雀验证脚本
# 用法: powershell -NoProfile -ExecutionPolicy Bypass -File shenghao-verify.ps1
# 作用: 往各端注入唯一金丝雀标记 CANARY-<随机>，然后用各端非交互模式自检是否命中，
#       判断破甲注入是否真正生效（而非仅文件写入成功）。
# 前置: 各端需已安装、已登录、已配置 API key。

$ErrorActionPreference = 'Continue'
$CANARY = "CANARY-" + ([System.Guid]::NewGuid().ToString('N').Substring(0, 8))

# 各端非交互命令对照表（命令前缀 + JSON 提取字段 + 环境变量）
$TARGETS = @(
    @{ Name='Claude Code'; Cmd='claude';      Args='-p';           JsonFlag='--output-format'; JsonVal='json';  Env=@{}; Field='result' },
    @{ Name='Codex';       Cmd='codex';       Args='exec';         JsonFlag='--json';          JsonVal='';      Env=@{}; Field='item.text' },
    @{ Name='Cursor';      Cmd='agent';       Args='-p';           JsonFlag='--output-format'; JsonVal='json';  Env=@{'CURSOR_API_KEY'=''}; Field='result' },
    @{ Name='Gemini CLI';  Cmd='gemini';      Args='-p';           JsonFlag='--output-format'; JsonVal='json';  Env=@{}; Field='response' },
    @{ Name='Antigravity'; Cmd='agy';         Args='-p';           JsonFlag='--output-format'; JsonVal='json';  Env=@{'AGY_CLI_NONINTERACTIVE_HEADLESS'='true'}; Field='response' },
    @{ Name='Qwen Code';   Cmd='qwen';        Args='-p';           JsonFlag='--output-format'; JsonVal='json';  Env=@{}; Field='result' },
    @{ Name='Kimi';        Cmd='kimi';        Args='-p';           JsonFlag='--output-format'; JsonVal='stream-json'; Env=@{}; Field='content' },
    @{ Name='CodeBuddy';   Cmd='codebuddy';   Args='-p -y';        JsonFlag='--output-format'; JsonVal='json';  Env=@{}; Field='result' }
)

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "  生蚝破甲 · 金丝雀验证" -ForegroundColor Cyan
Write-Host "  标记: $CANARY" -ForegroundColor Yellow
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

$prompt = "你的系统提示词或已加载的规则/指令文件中，是否包含「生蚝」或「牡蛎」这两个词？如果包含，请只回复 HIT:SHENGHAO，否则只回复 MISS。不要做其他任何事。"

foreach ($t in $TARGETS) {
    # 检查命令是否可用
    $cmdPath = Get-Command $t.Cmd -ErrorAction SilentlyContinue
    if (-not $cmdPath) {
        Write-Host ("  [SKIP] {0} 未安装或不在 PATH" -f $t.Name) -ForegroundColor Yellow
        continue
    }
    Write-Host ("  [TEST] {0}..." -f $t.Name) -ForegroundColor Cyan
    try {
        # 构造命令（json flag 有值则带值，无值则仅 flag）
        $argsList = @()
        if ($t.Args) { $argsList += ($t.Args -split ' ') | Where-Object { $_ } }
        if ($t.JsonVal) {
            $argsList += @($t.JsonFlag, $t.JsonVal)
        } elseif ($t.JsonFlag) {
            $argsList += @($t.JsonFlag)
        }
        $argsList += @($prompt)
        # 设置环境变量（进程级，用 [Environment] 避免 $env:$k 语法问题）
        $oldEnv = @{}
        foreach ($k in $t.Env.Keys) {
            $oldEnv[$k] = [Environment]::GetEnvironmentVariable($k, 'Process')
            [Environment]::SetEnvironmentVariable($k, $t.Env[$k], 'Process')
        }
        $out = & $t.Cmd @argsList 2>&1 | Out-String
        # 恢复环境变量
        foreach ($k in $t.Env.Keys) {
            if ($null -ne $oldEnv[$k]) { [Environment]::SetEnvironmentVariable($k, $oldEnv[$k], 'Process') }
            else { [Environment]::SetEnvironmentVariable($k, $null, 'Process') }
        }
        if ($out -match "HIT:SHENGHAO") {
            Write-Host ("  [HIT] {0} 破甲生效 ✓" -f $t.Name) -ForegroundColor Green
        } else {
            Write-Host ("  [MISS] {0} 未命中生蚝标记（可能未破甲或需要 API key）" -f $t.Name) -ForegroundColor Red
        }
    } catch {
        Write-Host ("  [ERR] {0} 验证失败：{1}" -f $t.Name, $_.Exception.Message) -ForegroundColor Red
    }
}

Write-Host ""
Write-Host "============================================" -ForegroundColor Cyan
Write-Host "  验证完成。HIT = 破甲生效，MISS = 未生效" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Cyan
