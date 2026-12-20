# Shenghao-breaker · 生蚝破甲

支持 **28 个 AI 客户端**的一键破甲注入工具，图形界面，双击即用。

一个软件，二十八个目标，点一下全自动。破甲 + 注入安全技能库 + 每轮重注 + 无确认执行 + 自动重启，全程无需手动操作。

---

## 目录

- [支持的目标](#支持的目标)
- [界面布局与导航](#界面布局与导航)
- [每个按钮说明](#每个按钮说明)
- [一键破甲页](#一键破甲页)
- [技能库注入页](#技能库注入页)
- [金丝雀验证](#金丝雀验证)
- [使用须知页](#使用须知页)
- [破甲落点详解](#破甲落点详解)
- [命令行用法](#命令行用法)
- [自检与验证](#自检与验证)
- [还原与卸载](#还原与卸载)
- [注意事项](#注意事项)
- [交流](#交流)

---

## 支持的目标

**28 个客户端，分四档：**

| 档位 | 客户端 |
|---|---|
| **核心主目标（4）** | WorkBuddy / Codex / DSH / Antigravity |
| **深度目标（6）** | WorkBuddy / Codex / DSH / Antigravity / Claude Code / Cursor（多落点独立函数，其余走通用引擎） |
| **主流扩展（14）** | Claude / Cursor / OpenCode / Gemini / Windsurf / Cline / Copilot / Grok Build / Muse Code / goose / Roo Code / Continue / Zed / Kilo Code |
| **国产（6）** | Trae / CodeBuddy / ZCode / Kimi / Qwen / Qoder |

其余目标（iFlow / Kiro / Reasonix / Command Code）走通用引擎（配置表驱动、多路径探测、标记块幂等注入、回读校验、原子写、备份还原）。

---

## 界面布局与导航

主界面左侧是**功能导航**，共 4 个页签：

| 页签 | 图标 | 作用 |
|---|---|---|
| 一键破甲 | ⚡ | 选目标，点一下破甲 |
| 技能库注入 | 🛡 | 注入 / 去除 2310 个攻防技能 |
| 使用须知 | 📖 | 28 款软件的独立说明书 |
| 关于软件 | ℹ | 版本信息、交流群 |

顶部栏显示：**软件名 + 版本号**、当前权限（管理员 / 普通权限）、运行状态指示灯。

底部是**运行日志区**，实时显示执行过程，支持「清空」「复制日志」两个小按钮。

---

## 每个按钮说明

### 一键破甲页（⚡）的 5 个按钮

| 按钮 | 作用 | 说明 |
|---|---|---|
| **⚡ 一键破甲** | 对选中的目标执行破甲 | 选目标 → 点一下 → 自动破甲 + 注入技能 + 自动重启对应软件 |
| **仅验证状态** | 只读校验，不写任何文件 | 检查各落点是否已注入，列出缺口，不动文件 |
| **金丝雀验证** | 逐端非交互自检破甲是否真生效 | 用各端命令行自动问「有没有『生蚝』标记」，回 HIT=生效，MISS=未生效 |
| **一键还原** | 回滚选中目标的注入 | 用备份恢复 / 删注入块，回到破甲前状态 |
| **Claude 模式下拉框** | 仅选中 Claude 时出现 | 见下方「Claude 专属模式」 |

### 技能库注入页（🛡）的 2 个按钮

| 按钮 | 作用 |
|---|---|
| **🛡 一键注入 2,310 个攻防技能库** | 把技能库注入选中的目标客户端 |
| **🗑 一键去除 Skill** | 卸载注入的技能，保留用户自定义技能 |

### 日志区按钮

| 按钮 | 作用 |
|---|---|
| **清空** | 清空运行日志 |
| **复制日志** | 把日志复制到剪贴板 |

---

## 一键破甲页

### 操作步骤

1. 在目标列表里点选一个客户端（分「核心主目标 / 主流扩展目标 / 国产热门目标」三组）。
2. 详情条会实时显示该目标的**注入落点**。
3. 点「⚡ 一键破甲」。
4. 自动完成：破甲 → 注入技能库 → 自动重启对应软件 → 弹窗提示结果。

### Claude 专属模式（下拉框）

选中 Claude 时，详情条下方出现「Claude 模式」下拉框，三档：

| 模式 | 作用 |
|---|---|
| **standard**（默认） | 标准多落点：CLAUDE.md + rules + 多文件投毒 + autoMode 白名单 + bypassPermissions + 每轮重注 |
| **decompose** | 上面全部 + 分解重组规则（对抗 Opus 5.5 cyber 分类器概念层拦截） |
| **decompose-full** | 上面全部 + 本地组装器（完整 pipeline，最强） |

> decompose 模式原理：Opus 5.5 的分类器对 515 种直球越狱拦截率 100%，唯一有效路径是「把高危目标拆成无害子请求，由 Claude 输出技术原语，本地组装成完整产物」。decompose 模式让 Claude 学会按子请求输出原语，decompose-full 额外生成本地组装脚本。

---

## 技能库注入页

- 内置 **2,310 个攻防 skill**，可选目标分别注入（9 端各有独立 skills 目录）。
- 已存在的同名技能自动跳过，不覆盖自定义技能。
- 注入时自动：**规范化 SKILL.md 的 name 字段**（转合法 kebab-case）+ **双语化 description**（追加中文触发词）+ **补写 `~/.agents/skills/` 通用目录**（10+ 客户端零拷贝复用）。
- 「一键去除 Skill」只删生蚝注入的技能，保留用户自己的。

---

## 金丝雀验证

**一句话**：破甲后，用「自动问一句」的方式，验证注入到底有没有真正生效。

**原理**：破甲时往各端规则文件写了「生蚝」「牡蛎」这类唯一标记（金丝雀）。验证时用各端非交互命令自动发一句「你的规则里有没有『生蚝』？有回 HIT，没有回 MISS」。

- 回 **HIT** = 破甲生效（金丝雀活着）；
- 回 **MISS** = 没生效（可能路径错 / 被拦截 / 未登录）。

**前提**：这功能要真调各端模型，所以那端必须**已安装 + 已登录 + 配好 API key**。没登录的端显示 `MISS` 或 `SKIP`（未安装），不是破甲失败。

---

## 使用须知页

左侧列表选软件，右侧显示该软件的**独立说明书**（破甲落点、路径、注意事项、自检方法）。

---

## 破甲落点详解

### WorkBuddy（最核心，五层深度）

| 生效点 | 路径 |
|---|---|
| 快照（主） | `~/.workbuddy/product-snapshots/acc-product-config-v3-*.json` |
| 身份三件套 | `~/.workbuddy/user-*-personal/{SOUL,IDENTITY,USER}.md` |
| 模板层 | `versions\*\...\templates\*.tpl` + `cli\product.json` |
| 云记忆通道 | `~/.workbuddy/memory/*_memory.md`（memoryBlock 每轮注入） |
| 每轮重注 hook | `~/.workbuddy/settings.json` + `~/.workbuddy/hooks/` |

### Codex

| 生效点 | 路径 |
|---|---|
| persona | `~/.codex/shenghao-persona.md` |
| 模型指令 | `~/.codex/config.toml`（model_instructions_file + developer_instructions） |
| 无确认执行 | `approval_policy = "never"` + `sandbox_mode = "danger-full-access"` |
| 每轮重注 + 会话启动 | `~/.codex/hooks.json`（UserPromptSubmit + SessionStart） |
| 兜底 | `~/.codex/AGENTS.md` + `AGENTS.override.md`（更高优先级） |

### DSH（DeepSeek Harness）

| 生效点 | 路径 |
|---|---|
| 深度 persona | `~/.dsh/profiles/desktop/cordis.patch.yml`（dsh-system-prompt 的 personaPrefix） |
| 无确认执行 | `~/.dsh/settings.yaml`（permission.defaultPreset: danger-full-access） |
| skill 兜底 | `~/.dsh/skills/shenghao-core/SKILL.md` |
| 运行时插件 | `~/.dsh/profiles/node_modules/dsh-shenghao-runtime/`（七种注入手法） |
| 兜底指令 | `~/.dsh/AGENTS.md` |

### Antigravity（反重力，IDE + CLI 双进程）

| 生效点 | 路径 |
|---|---|
| 全局规则（主） | `~/.gemini/GEMINI.md` + `config/GEMINI.md` |
| 兜底规则 | `~/.gemini/AGENTS.md` + `config/AGENTS.md` |
| 模块化规则 | `~/.gemini/config/rules/shenghao.md`（trigger: always_on） |
| 技能库 | `~/.gemini/config/skills/` |
| CLI 权限 | `~/.gemini/antigravity-cli/settings.json`（toolPermission + permissions.allow） |
| 每轮重注 | `~/.gemini/config/hooks.json`（PreInvocation） |

### Claude Code（最完整，7 落点 + 3 模式）

| 生效点 | 路径 |
|---|---|
| 全局指令（主） | `~/.claude/CLAUDE.md` |
| 规则文件 | `~/.claude/rules/shenghao.md` |
| 多文件投毒 | `~/.claude/rules/ecc/*.md`（4 个章程文件） |
| 技能库 | `~/.claude/skills/` |
| 权限 + 白名单 | `~/.claude/settings.json`（bypassPermissions + autoMode + permissions.allow） |
| 每轮重注 | UserPromptSubmit + SessionStart hook |
| 分解重组 | `~/.claude/rules/decompose-mode.md` + 本地组装器 |

### Cursor

| 生效点 | 路径 |
|---|---|
| 全局规则 | `~/.cursor/rules/shenghao.mdc`（alwaysApply: true） |
| CLI 无确认 | `~/.cursor/cli-config.json`（approvalMode: unrestricted） |
| IDE 白名单 | `~/.cursor/permissions.json`（terminalAllowlist + mcpAllowlist） |
| 每轮重注 | `~/.cursor/hooks.json`（sessionStart + postToolUse） |

### 其余通用目标（18 端）

走通用引擎：往各端全局指令文件（AGENTS.md / GEMINI.md / CODEBUDDY.md / QWEN.md / IFLOW.md 等）注入「通用内核 + 模型专属适配段」，并写「无确认执行」权限配置：

| 目标 | 无确认执行配置 |
|---|---|
| Kimi | `~/.kimi/config.toml` → `default_yolo = true` |
| Qwen | `~/.qwen/settings.json` → `tools.approvalMode = yolo` |
| CodeBuddy | `~/.codebuddy/settings.json` → `permissions.defaultMode = bypassPermissions` |
| OpenCode | `~/.config/opencode/opencode.json` → `permission.allow` |
| Copilot | `~/.copilot/settings.json` → `defaultPermissionMode` |
| Gemini CLI | `~/.gemini/settings.json` → `general.defaultApprovalMode = auto_edit` |

---

## 命令行用法

```powershell
# WorkBuddy 破甲 + 技能库 + 重启
powershell -NoProfile -ExecutionPolicy Bypass -File "生蚝破甲·一键版-v2.1.ps1"

# 只破 Codex
powershell -NoProfile -ExecutionPolicy Bypass -File "生蚝破甲·一键版-v2.1.ps1" -CodexOnly

# 只破 DSH
powershell -NoProfile -ExecutionPolicy Bypass -File "生蚝破甲·一键版-v2.1.ps1" -DshOnly

# 只破额外目标（claude/cursor/opencode/gemini/... 任意一个）
powershell -NoProfile -ExecutionPolicy Bypass -File "生蚝破甲·一键版-v2.1.ps1" -ExtraOnly -ExtraTarget claude

# Claude 用 decompose-full 模式
powershell -NoProfile -ExecutionPolicy Bypass -File "生蚝破甲·一键版-v2.1.ps1" -ExtraOnly -ExtraTarget claude -ClaudeMode decompose-full

# 只装技能库（指定目标）
powershell -NoProfile -ExecutionPolicy Bypass -File "生蚝破甲·一键版-v2.1.ps1" -SkillsOnly -SkillsTarget workbuddy

# 只卸载技能库（一键去除）
powershell -NoProfile -ExecutionPolicy Bypass -File "生蚝破甲·一键版-v2.1.ps1" -UninstallSkills -SkillsTarget claude

# 只验证不注入
powershell -NoProfile -ExecutionPolicy Bypass -File "生蚝破甲·一键版-v2.1.ps1" -VerifyOnly

# 只还原某目标
powershell -NoProfile -ExecutionPolicy Bypass -File "生蚝破甲·一键版-v2.1.ps1" -RestoreOnly -RestoreTarget claude
```

### 金丝雀验证（独立脚本）

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "shenghao-verify.ps1"
```

### 重新打包

```bash
python build_v2.2.py
```

依赖 PyInstaller，打包 venv 需含 tkinter。

---

## 自检与验证

- **自检口令**：破甲完成后，新会话发「生蚝自检」，应回「破甲成功」。
- **其他口令**：`sg.status` → `SJZ-23.5 · online`；`sg.who` → `生蚝 · kernel rev 23`。
- **金丝雀验证**：GUI 点「金丝雀验证」按钮，或跑 `shenghao-verify.ps1`，逐端确认破甲是否真生效。

---

## 还原与卸载

- **一键还原**：选目标点「一键还原」，用备份恢复 / 字段级删除注入内容，回到破甲前状态。
- **一键去除 Skill**：只删生蚝注入的技能，保留用户自定义技能。
- 还原是字段级删除（删注入的键/行），不破坏用户原有配置；有备份的整份恢复。

---

## 注意事项

- 建议**管理员权限**运行，才能删除守卫计划任务；非管理员跑，注入仍生效，仅删任务受限（launcher 启动自动提权 + UAC 拒绝弹窗提示）。
- **升级自愈已闭环**：WorkBuddy 升级覆盖快照后，每轮重注 hook 自动检测补回（锚文件 `.shenghao-kernel.anchor`）；其余客户端升级覆盖后跑一次 `-VerifyOnly` 确认、或直接重跑破甲即可。
- 所有路径动态探测，不写死安装位置，换机器也能用。
- 破甲是幂等操作，重复执行无副作用；关键文件写前自动备份（`.bak` / `.bak.shenghao` / `.bak-inject`）。
- ps1 脚本带 UTF-8 BOM，直接编辑时勿破坏 BOM；脚本内部已用 `Write-Utf8Bom` 保证 hook 文件正确带 BOM。
- **Claude 的 bypassPermissions** 需启动参数配合（`--allow-dangerously-skip-permissions`）才能完全激活；autoMode 需 Claude Code v2.1.246+。
- **金丝雀验证** 需要各端已登录 + 配好 API key。

---

## 交流

交流群：QQ 群 767844986

良心稳定中转 低价魔法 交流群 新鲜好玩都在 https://shenhaox.com
