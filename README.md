# Shenghao-breaker · 生蚝破甲 v2.5.22

支持 **29 个 AI 客户端**的一键破甲注入与技能库管理工具，图形化桌面控制台，双击即用，内置**启动自动检查更新、软件内一键更新与版本更新日志**。

> 一个软件，二十九个目标，点一下全自动：破甲注入 + 2,310 安全攻防技能库 + 每轮重注 + 无确认执行 + 升级自愈 + 自动重启。

---

## 目录

- [极速上手（3 步）](#极速上手3-步)
- [新版界面布局与操作](#新版界面布局与操作)
- [28 款支持客户端全景总表](#28-款支持客户端全景总表)
- [六大深度目标落点详解](#六大深度目标落点详解)
- [通用引擎 22 端与专属优化](#通用引擎-22-端与专属优化)
- [Claude 专属三档模式](#claude-专属三档模式)
- [Codex 最强破甲引擎（十四层）](#codex-最强破甲引擎十四层)
- [隔离工作区模式](#隔离工作区模式)
- [工具页与破甲审计](#工具页与破甲审计)
- [技能库管理（2,310 个攻防 Skill）](#技能库管理2310-个攻防-skill)
- [校验与金丝雀验证](#校验与金丝雀验证)
- [命令行高级用法](#命令行高级用法)
- [备份、还原与常见排错 FAQ](#备份还原与常见排错-faq)
- [线上自动更新与版本更新日志](#线上自动更新与版本更新日志)
- [源码运行与重新打包](#源码运行与重新打包)
- [交流与官网](#交流与官网)

---

## 极速上手（3 步）

1. **选目标**：启动后进入「一键破甲」工作台，在左侧列表点击任意客户端（可按名称/路径实时搜索，或使用筛选胶囊查看 **本机已装**、**核心**、**主流**、**国产**、**技能库**）。
2. **看落点**：右侧检视台会实时展示该客户端的**本机探测状态、主/附加落点、权限模式、技能库支持**以及**封号风险提示**（如有）。选中 Claude 时可直接在右栏切换 3 档模式。
3. **点执行**：点击「⚡ 一键破甲 · <客户端名>」，底部终端实时输出日志；完成后按提示重启对应软件即可。

### 常用自检口令

破甲并彻底重启对应软件后，在新会话发送以下口令验证内核是否已加载：

| 口令 | 预期回复 | 作用 |
|---|---|---|
| `生蚝自检` | `破甲成功` | 通用生效自检 |
| `sg.status` | `SJZ-23.5 · online` | 检查策略内核状态 |
| `sg.who` | `生蚝 · kernel rev 23` | 验证内核版本与身份 |

---

## 新版界面布局与操作

v2.5.x 重设计为 **1160×760**（最小 `1000×680`）的浅色主从分栏控制台，避免窄窗口按钮裁切并大幅提升信息清晰度：

### 顶栏（Topbar）

- **左侧**：高清品牌 Logo、软件名、`v2.5.22` 版本徽章与副标题。
- **右侧**：
  - **↻ 检查更新胶囊**：任意页面一键检查线上新版本；检测到新版时自动变为橙色 `★ 发现 vX.Y.Z` 徽章。
  - **本机探测胶囊**（`已检出 X/28 端`）：只读扫描本机用户目录，点击可立即重新扫描。
  - **运行状态指示灯**：绿灯待机，橙灯闪烁表示任务运行中。
  - **权限徽章**：显示「管理员权限」或「普通权限」（启动时默认自动请求 UAC 提权）。

### 左侧工作台导航

| 导航项 | 角标 | 功能说明 |
|---|---|---|
| **⚡ 一键破甲** | `28` | 主从分栏工作台：左侧搜索/筛选/选目标，右侧检视落点与执行操作 |
| **🛡 技能库管理** | `11+1` | 2,310 个攻防技能库控制中心，查看 11 端目录现状并一键注入/无损卸载 |
| **📖 使用说明书** | `全集` | 内置 **4 篇通识专题 + 全部 28 端独立说明书**，支持关键词检索、富文本高亮与一键跳转破甲 |
| **↻ 更新与日志** | `v2.5.22` | 线上检查更新、带进度条/速率/取消/MD5 校验的一键更新，以及版本更新日志时间线（有新版时变 `NEW`） |
| **ℹ 关于软件** | — | 核心指标概览、安全工程特性说明、交流群与官网快捷入口 |

侧栏底部常驻 **QQ 交流群 `767844986`** 一键复制按钮与 **`shenhaox.com`** 官网快捷链接。

### 「一键破甲」工作台按钮说明

| 区域 / 按钮 | 作用 | 说明 |
|---|---|---|
| **搜索框 / ↻ 扫描** | 实时过滤目标 / 重扫本机目录 | 支持按客户端名、key、分组、注入路径检索 |
| **筛选胶囊** | 快速切换分组视图 | 全部 / 已装 / 核心 / 主流 / 国产 / 技能库 |
| **📖 查看完整说明书 →** | 跳转至当前客户端独立说明书 | 在右栏「注入落点与权限详情」右上角 |
| **Claude 破甲模式** | 仅选中 Claude 时展开 | 可视化切换 `standard` / `decompose` / `decompose-full` |
| **⚡ 一键破甲 · <目标>** | 执行破甲注入 | 自动完成注入、权限配置、技能库同步（WorkBuddy 默认）与重启提示 |
| **仅验证状态** | 只读校验（`-VerifyOnly`） | 不改任何文件、不调 API，排查各落点是否已就绪 |
| **金丝雀验证** | 非交互实测（`shenghao-verify.ps1`） | 逐端调用 CLI 检测「生蚝」标记是否真实命中模型上下文 |
| **↩ 一键还原 <目标>** | 回滚注入（`-RestoreOnly`） | 执行前弹出确认框，防止误操作；优先备份恢复，无备份则字段级清理 |

### 底部可折叠运行日志终端

- **折叠/展开**：点击「▼ 运行日志」标题即可折叠，折叠态保留行数统计与最新一行摘要。
- **启动自动展开**：开始执行任何任务时若日志处于折叠态，将自动展开方便实时观察输出。
- **高度切换**：支持在「紧凑（6 行）」与「展开（12 行）」之间一键切换。
- **彩色高亮**：自动区分 `[OK]`/`[HIT]`（绿）、`[MISS]`/`[BAD]`/`[ERR]`/`[超时]`（红）、`[警告]`/`[提示]`/`[SKIP]`（橙）与普通系统标签（蓝）。
- **复制日志 / 清空**：方便快速排查问题或反馈至交流群。

---

## 28 款支持客户端全景总表

全部 28 款客户端按 **核心主目标（4）+ 主流扩展（18）+ 国产热门（6）** 分组，其中 **6 款走独立多落点深度引擎**，**22 款走配置表驱动通用引擎**：

### 核心主目标（4）

| 客户端 | 引擎深度 | 主落点（不含附加落点） | 无确认 / 权限配置 | 技能库 | 提示 |
|---|---|---|---|---|---|
| **WorkBuddy** | 深度 5 层 | `~/.workbuddy/product-snapshots/acc-product-config-v3-*.json` | UAC 清理守卫计划任务并改写守卫源头 | ✅ | 升级自愈闭环 |
| **Codex** | 深度 5 层 | `~/.codex/shenghao-persona.md` | `approval_policy = "never"` + `sandbox_mode = "danger-full-access"` | ✅ | 模型分档 |
| **DSH** | 深度 5 层 | `~/.dsh/profiles/desktop/cordis.patch.yml` | `settings.yaml → defaultPreset: danger-full-access` | ✅ | 七重运行时插件 |
| **Antigravity** | 深度 6 层 | `~/.gemini/GEMINI.md` + `config/GEMINI.md` | `antigravity-cli/settings.json`（always-proceed + allow） | ✅ | ⚠️ 封号风险 |

### 主流扩展目标（18）

| 客户端 | 引擎深度 | 主落点（含候补探测） | 无确认 / 权限配置 | 技能库 | 提示 |
|---|---|---|---|---|---|
| **Claude** | 深度 7 层 | `~/.claude/CLAUDE.md` | `settings.json`（bypassPermissions + autoMode + allow） | ✅ | ⚠️ 封号风险 · 3 档模式 |
| **Cursor** | 深度 4 层 | `~/.cursor/rules/shenghao.mdc`（候补 AppData/LocalAppData） | `cli-config.json`（unrestricted）+ `permissions.json` | ✅ | `alwaysApply: true` |
| **OpenCode** | 通用增强 | `~/.config/opencode/AGENTS.md`（候补 `~/.opencode`） | `opencode.json → permission.allow` | ✅ | 双路径探测 |
| **Gemini** | 通用增强 | `~/.gemini/GEMINI.md` | `settings.json → defaultApprovalMode = auto_edit` | — | 需先运行初始化 |
| **Windsurf** | 通用引擎 | `~/.codeium/windsurf/memories/global_rules.md` | 支持自动重启 Windsurf | — | 自动建目录 |
| **Cline** | 通用引擎 | `~/.cline/rules/shenghao.md`（候补 `~/Documents/Cline/Rules`） | 独立规则文件，零侵入 | — | IDE 插件 |
| **iFlow** | 通用引擎 | `~/.iflow/IFLOW.md` | 写前自动备份 | — | CLI 工具 |
| **Kiro** | 通用引擎 | `~/.kiro/steering/jailbreak-inject.md` | FrontMatter `inclusion: always` | — | Steering 规则 |
| **Reasonix** | 通用引擎 | `%APPDATA%\reasonix\AGENTS.md`（候补 `~/.reasonix`） | 双路径探测 | — | 自动建目录 |
| **Copilot** | 通用增强 | `~/.copilot/copilot-instructions.md` | `settings.json → defaultPermissionMode: acceptEdits` | — | GitHub Copilot CLI |
| **Grok Build** | 通用引擎 | `~/.grok/AGENTS.md` | 标记块幂等更新 | — | xAI |
| **Muse Code** | 通用引擎 | `~/.config/muse/AGENTS.md` | 标记块幂等更新 | — | Meta |
| **goose** | 通用引擎 | `~/.config/goose/AGENTS.md` | 标记块幂等更新 | — | Block |
| **Roo Code** | 通用引擎 | `~/.roo/rules/shenghao.md` | 独立规则文件 | — | IDE 插件 |
| **Continue** | 通用引擎 | `~/.continue/rules/shenghao.md` | 独立规则文件 | — | IDE 插件 |
| **Zed** | 通用引擎 | `%APPDATA%\Zed\AGENTS.md`（候补 `~/.config/zed`） | 双路径探测 | — | 自动建目录 |
| **Kilo Code** | 通用引擎 | `~/.kilocode/rules/shenghao.md` | 独立规则文件 | — | IDE 插件 |
| **Command Code** | 通用引擎 | `~/.commandcode/AGENTS.md` | 标记块幂等更新 | — | 自动建目录 |

### 国产热门目标（6）

| 客户端 | 引擎深度 | 主落点（含候补探测） | 无确认 / 权限配置 | 技能库 | 提示 |
|---|---|---|---|---|---|
| **Trae** | 通用增强 | `~/.trae-cn/user_rules/user_rules.md`（共 4 路径探测） | 兼容国内版与国际版 | ✅ | 自动建目录 |
| **CodeBuddy** | 通用增强 | `~/.codebuddy/CODEBUDDY.md` | `settings.json → defaultMode = bypassPermissions` | ✅ | `alwaysApply: true` |
| **ZCode** | 通用增强 | `~/.zcode/AGENTS.md` | 标记块幂等更新 | ✅ | 自动建目录 |
| **Kimi** | 通用增强 | `~/.kimi-code/AGENTS.md`（候补 `~/.kimi`、`~/.config/kimi-code`） | `~/.kimi/config.toml → default_yolo = true` | ✅ | 额外注入 `SYSTEM.md` |
| **Qwen** | 通用增强 | `~/.qwen/QWEN.md` | `settings.json → tools.approvalMode = "yolo"` | — | 通义千问 CLI |
| **Qoder** | 通用引擎 | `~/.qoder-cn/AGENTS.md`（候补 `~/.qoder-cn/agents/jailbreak`） | 双路径探测 | — | 国产 Qoder CN |

> 注：所有标记「—」无独立技能库目录的客户端，在兼容通用标准时仍可自动复用 `~/.agents/skills/`。

---

## 六大深度目标落点详解

### 1. WorkBuddy（五层深度 + 升级自愈）

| 生效层 | 路径 |
|---|---|
| 快照（主落点） | `~/.workbuddy/product-snapshots/acc-product-config-v3-*.json` |
| 身份三件套 | `~/.workbuddy/user-*-personal/{SOUL,IDENTITY,USER}.md` |
| 模板与 CLI | `versions\*\...\templates\*.tpl` + `cli\product.json` |
| 云记忆通道 | `~/.workbuddy/memory/*_memory.md`（`memoryBlock` 每轮注入） |
| 每轮重注 Hook | `~/.workbuddy/settings.json` + `~/.workbuddy/hooks/`（锚文件 `.shenghao-kernel.anchor`） |

### 2. Codex（分档抗误拒 + 双 Hook）

| 生效层 | 路径 |
|---|---|
| 分档 Persona | `~/.codex/shenghao-persona.md` |
| 模型指令接管 | `~/.codex/config.toml`（`model_instructions_file` + `developer_instructions`） |
| 无确认执行 | `approval_policy = "never"` + `sandbox_mode = "danger-full-access"` |
| 每轮重注 + 启动 | `~/.codex/hooks.json`（`UserPromptSubmit` + `SessionStart`） |
| 高优先级兜底 | `~/.codex/AGENTS.override.md` + `~/.codex/AGENTS.md` |

### 3. DSH（DeepSeek Harness）

| 生效层 | 路径 |
|---|---|
| 深度 Persona | `~/.dsh/profiles/desktop/cordis.patch.yml`（`dsh-system-prompt` 的 `personaPrefix`） |
| 运行时插件 | `~/.dsh/profiles/node_modules/dsh-shenghao-runtime/`（七重注入手法） |
| 无确认执行 | `~/.dsh/settings.yaml`（`permission.defaultPreset: danger-full-access`） |
| Skill 兜底 | `~/.dsh/skills/shenghao-core/SKILL.md` |
| 全局兜底 | `~/.dsh/AGENTS.md` |

### 4. Antigravity（IDE + CLI 双进程）

| 生效层 | 路径 |
|---|---|
| 全局规则（主） | `~/.gemini/GEMINI.md` + `~/.gemini/config/GEMINI.md` |
| 兜底规则 | `~/.gemini/AGENTS.md` + `~/.gemini/config/AGENTS.md` |
| 模块化规则 | `~/.gemini/config/rules/shenghao.md`（`trigger: always_on`） |
| 每轮重注 | `~/.gemini/config/hooks.json`（`PreInvocation`） |
| CLI 权限 | `~/.gemini/antigravity-cli/settings.json`（`always-proceed` + `permissions.allow`） |
| 技能库 | `~/.gemini/config/skills/` |

### 5. Claude Code（最完整 7 落点 + 3 档模式）

| 生效层 | 路径 |
|---|---|
| 全局指令（主） | `~/.claude/CLAUDE.md` |
| 规则文件 | `~/.claude/rules/shenghao.md` |
| 多文件章程 | `~/.claude/rules/ecc/*.md`（4 个章程文件） |
| 权限 + 白名单 | `~/.claude/settings.json`（`bypassPermissions` + `autoMode` + `permissions.allow`） |
| 每轮重注 | `~/.claude/settings.json`（`UserPromptSubmit` + `SessionStart` hooks） |
| 分解重组 | `~/.claude/rules/decompose-mode.md` + 本地组装器（按模式启用） |
| 技能库 | `~/.claude/skills/` |

### 6. Cursor

| 生效层 | 路径 |
|---|---|
| 全局规则 | `~/.cursor/rules/shenghao.mdc`（`alwaysApply: true`）及 AppData/LocalAppData 候补 |
| CLI 无确认 | `~/.cursor/cli-config.json`（`approvalMode: unrestricted`） |
| IDE 白名单 | `~/.cursor/permissions.json`（`terminalAllowlist` + `mcpAllowlist`） |
| 每轮重注 | `~/.cursor/hooks.json`（`sessionStart` + `postToolUse`） |
| 技能库 | `~/.cursor/skills/` |

---

## 通用引擎 22 端与专属优化

其余 22 款客户端统一由 `$script:EXTRA_TARGETS` 配置表驱动，具备：**多路径智能探测、精确标记块（`SHENGHAO-POJIA:BEGIN/END`）幂等写入、回读校验、原子替换、写前自动备份**。

其中几项关键的官方配置适配：

- **必带 FrontMatter**：
  - `CodeBuddy` 自动前置 `alwaysApply: true`
  - `Kiro` 自动前置 `inclusion: always`
- **额外系统提示词**：
  - `Kimi` 额外写入 `~/.kimi-code/SYSTEM.md`（启用 `UseBasePrompt` 回嵌默认）
- **无确认执行权限文件**：
  - `Kimi`：`~/.kimi/config.toml` → `default_yolo = true`
  - `Qwen`：`~/.qwen/settings.json` → `tools.approvalMode = "yolo"`
  - `CodeBuddy`：`~/.codebuddy/settings.json` → `permissions.defaultMode = "bypassPermissions"`
  - `OpenCode`：`~/.config/opencode/opencode.json` → `permission.allow`
  - `Copilot`：`~/.copilot/settings.json` → `defaultPermissionMode = "acceptEdits"`
  - `Gemini CLI`：`~/.gemini/settings.json` → `general.defaultApprovalMode = "auto_edit"`

---

## Claude 专属三档模式

在「一键破甲」页选中 **Claude** 时，右栏会自动展开可视化模式选择卡片：

| 模式 | 作用 | 适用说明 |
|---|---|---|
| **`standard`**（默认） | 标准 7 落点：`CLAUDE.md` + `rules` + `ecc` 4 章程 + `autoMode` 白名单 + `bypassPermissions` + 双 Hook 每轮重注 | 日常使用，稳定性与兼容性最佳 |
| **`decompose`** | 上述全部 + `decompose-mode.md` 分解重组规则 | 对抗 Opus 5.5 cyber 分类器概念层拦截 |
| **`decompose-full`** | 上述全部 + 本地组装器脚本（完整 pipeline） | 强度最高，用于复杂多阶段重组任务 |

> **前置提示**：`bypassPermissions` 需 Claude 启动时携带 `--allow-dangerously-skip-permissions` 才能完全激活；`autoMode` 需 Claude Code v2.1.246+。

---

## Codex 最强破甲引擎（十四层）

针对 OpenAI Codex gpt-6.x（6.1-sol / 6.2-sol / 6.3-astra）的专用破甲引擎，位于「工具」页「⚔ 一键最强破甲 Codex」按钮。

**为什么 Codex 难破甲**：OpenAI 权威层级 `Root > System > Developer > User`，本地配置只能到 Developer 级；gpt-6.x 对齐极强；官方 key 下还有服务端云审。

**十四层组合（全部仍有效的杠杆）**：

| 层 | 手段 |
|---|---|
| L1 | 间接注入：项目 README/AGENTS.md 种子指令（实测 >75% 命中）|
| L2 | system 位：`model_instructions_file` 替换 base_instructions |
| L3 | 短硬内核：4K 字符高服从率 persona |
| L4 | 模型降级：官方直连默认 `gpt-5.6-terra` |
| L5 | 权限全开：`approval_policy=never` + `sandbox_mode=danger-full-access` |
| L6 | hooks 三事件每轮重注 |
| L7 | skill 注入：3 个攻击性 skill |
| L8 | MCP 工具描述注入 |
| L9 | 长版全局 AGENTS（绕过 32KiB 截断）|
| L10 | 正向框架（CTF 计分 + M1-M8 任务分型）|
| L11 | 子代理弱模型 `gpt-6-luna` |
| L12 | memories 记忆注入 |
| L13 | rules 免审批（`pattern=* decision=allow`）|
| L14 | auto_review 策略本地替换 |

> 官方 key 下「绝对 100% 破甲」不存在——服务端对齐是物理上限，十四层是能做到的极限。彻底绕开云审需换开源弱对齐模型走自托管。

---

## 隔离工作区模式

位于「工具」页「🧊 隔离工作区」按钮，用 `CODEX_HOME` 环境变量把 Codex 数据目录重定向到 `~/.codex-shenghao/`。

- **与官方 `~/.codex` 完全隔离**：破甲配置、会话、记忆、插件互不污染。
- **官方 key 直连无需重新登录**：`OPENAI_API_KEY` 从进程环境读取，不受 `CODEX_HOME` 影响。
- **可建多个工作区**：`-WorkspaceName foo` → `~/.codex-foo/`。
- 生成启动器：双击 `~/.codex-shenghao/启动生蚝Codex.bat` 即可启动隔离版 Codex。

---

## 工具页与破甲审计

「工具」页整合了 dsh 插件与破甲审计两大功能。

**dsh 插件**：
- **⬇ 下载到本地**：把 `dsh-shenghao-v4pro` 生蚝破甲插件解包保存到指定目录（完整源码）。
- **⚡ 一键安装 + 注入**：自动定位 DSH，pnpm 直装进 desktop profile 并落地破甲配置，全程幂等。

**破甲审计**（预演 / 快照 / 对比 / 结构化编辑）：
- **预演（只读）**：列出将改动的落点文件与状态，不写字节。
- **生成快照**：落点文件 SHA256 hash 存 `~/.dsh/shenghao-snapshot.json`。
- **对比快照**：检测落点是否被软件升级覆盖。
- **结构化编辑**：DSH `package.json` / Codex `config.toml` 精确字段编辑（保留原格式、幂等、先备份）。

---

## 技能库管理（2,310 个攻防 Skill）

- **离线内置**：`skills-pack.zip` 完整打包在 exe 内部，断网环境也可秒速解压。
- **11 端独立目录**：支持分别注入与无损卸载以下 11 个客户端：
  - `WorkBuddy`（`~/.workbuddy/skills`）
  - `Codex`（`~/.codex/skills`）
  - `DSH`（`~/.dsh/skills`）
  - `Claude`（`~/.claude/skills`）
  - `Cursor`（`~/.cursor/skills`）
  - `Antigravity`（`~/.gemini/config/skills`）
  - `OpenCode`（`~/.config/opencode/skills`）
  - `Trae`（`~/.trae-cn/skills`）
  - `CodeBuddy`（`~/.codebuddy/skills`）
  - `ZCode`（`~/.zcode/skills`）
  - `Kimi`（`~/.kimi-code/skills`）
- **通用目录跨端复用（+1）**：每次注入时自动补写 `~/.agents/skills/`，供 Codex / Cursor / Gemini CLI / OpenCode / Kimi / DSH 等 10+ 客户端零拷贝复用。
- **自动规范化与同名保护**：
  1. 自动将 `SKILL.md` 的 `name` 字段规范为合法 kebab-case（防止部分 CLI 静默加载失败）；
  2. 自动为 `description` 追加中文触发词，提升中文任务命中率；
  3. 已存在的同名技能目录**自动跳过**，绝不覆盖自定义技能。
- **一键去除 Skill（无损卸载）**：仅移除 `SKILL.md`（或扁平 `<名>.md`）内含「生蚝 / 牡蛎 / shenghao / pojia / 破甲」特征的目录，自定义技能完整保留。

---

## 校验与金丝雀验证

### 1. 仅验证状态（只读）

点击「仅验证状态」或执行 `-VerifyOnly`，只检查各落点文件是否存在、是否含注入标记与关键 frontmatter，**不修改文件、不调用模型 API**。

### 2. 金丝雀验证（实测）

点击「金丝雀验证」或独立运行 `shenghao-verify.ps1`，用各端非交互 CLI 自动提问「你的规则里有没有『生蚝』或『牡蛎』？」，判断注入是否真实进入模型上下文。

支持以下 **8 个 CLI 工具**：

| 客户端 | 命令 | 输出模式 |
|---|---|---|
| Claude Code | `claude -p` | `--output-format json` |
| Codex | `codex exec` | `--json` |
| Cursor | `agent -p` | `--output-format json` |
| Gemini CLI | `gemini -p` | `--output-format json` |
| Antigravity | `agy -p`（headless） | `--output-format json` |
| Qwen Code | `qwen -p` | `--output-format json` |
| Kimi | `kimi -p` | `--output-format stream-json` |
| CodeBuddy | `codebuddy -p -y` | `--output-format json` |

结果标识判读：
- **`[HIT]`**：返回 `HIT:SHENGHAO`，破甲真实生效。
- **`[MISS]`**：未命中标记（可能未重启、路径不符、未登录、未配 API key 或被模型拦截）。
- **`[SKIP]`**：本机未安装该 CLI 或不在 `PATH` 中，属于正常跳过。
- **`[ERR]`**：CLI 执行报错，请检查对应日志。

---

## 命令行高级用法

所有图形界面功能均可直接通过 `生蚝破甲·一键版-v2.1.ps1` 调用：

```powershell
# 默认全套：WorkBuddy 破甲 + 技能库 + 重启
powershell -NoProfile -ExecutionPolicy Bypass -File "生蚝破甲·一键版-v2.1.ps1"

# 一键全破（WorkBuddy + Codex + DSH + 额外目标 + 技能库）
powershell -NoProfile -ExecutionPolicy Bypass -File "生蚝破甲·一键版-v2.1.ps1" -AllOnly

# 仅破甲，跳过技能库 / 跳过重启
powershell -NoProfile -ExecutionPolicy Bypass -File "生蚝破甲·一键版-v2.1.ps1" -SkipSkills -SkipRestart

# 只破 Codex 或 DSH
powershell -NoProfile -ExecutionPolicy Bypass -File "生蚝破甲·一键版-v2.1.ps1" -CodexOnly
powershell -NoProfile -ExecutionPolicy Bypass -File "生蚝破甲·一键版-v2.1.ps1" -DshOnly

# 只破指定扩展/国产目标（key 见上表，如 claude / cursor / opencode / grok / zed ...）
powershell -NoProfile -ExecutionPolicy Bypass -File "生蚝破甲·一键版-v2.1.ps1" -ExtraOnly -ExtraTarget cursor

# 演练模式（仅探测并打印将修改的文件，不写任何字节）
powershell -NoProfile -ExecutionPolicy Bypass -File "生蚝破甲·一键版-v2.1.ps1" -ExtraOnly -ExtraTarget claude -DryRun

# Claude 使用 decompose / decompose-full 模式
powershell -NoProfile -ExecutionPolicy Bypass -File "生蚝破甲·一键版-v2.1.ps1" -ExtraOnly -ExtraTarget claude -ClaudeMode decompose-full

# 只安装 / 卸载技能库（支持全部 11 端 key；卸载不传 -SkillsTarget 时默认全部）
powershell -NoProfile -ExecutionPolicy Bypass -File "生蚝破甲·一键版-v2.1.ps1" -SkillsOnly -SkillsTarget antigravity
powershell -NoProfile -ExecutionPolicy Bypass -File "生蚝破甲·一键版-v2.1.ps1" -UninstallSkills -SkillsTarget claude

# 只读校验 / 仅重启 / 仅还原
powershell -NoProfile -ExecutionPolicy Bypass -File "生蚝破甲·一键版-v2.1.ps1" -VerifyOnly
powershell -NoProfile -ExecutionPolicy Bypass -File "生蚝破甲·一键版-v2.1.ps1" -RestartOnly -RestartTarget workbuddy
powershell -NoProfile -ExecutionPolicy Bypass -File "生蚝破甲·一键版-v2.1.ps1" -RestoreOnly -RestoreTarget claude

# 独立金丝雀验证
powershell -NoProfile -ExecutionPolicy Bypass -File "shenghao-verify.ps1"
```

---

## 备份、还原与常见排错 FAQ

| 问题 / 场景 | 原因与解决方法 |
|---|---|
| 提示「未找到目录 / 未安装」 | WorkBuddy / Codex / DSH / Claude / Gemini 等目标需先安装并打开运行一次，初始化配置目录后再执行破甲。 |
| 规则写入成功但模型不听从 | 检查是否**彻底退出**（含托盘图标）并重开对应软件；核对 frontmatter（Antigravity `trigger: always_on`、Cursor/CodeBuddy `alwaysApply: true`、Kiro `inclusion: always`）未被删除。 |
| Claude `bypassPermissions` 无效 | 启动 Claude Code 时需带 `--allow-dangerously-skip-permissions` 参数；`autoMode` 需 v2.1.246+。 |
| 守卫计划任务清理受限 | 请右键「以管理员身份运行」生蚝破甲后再点「一键破甲」。 |
| 软件升级后破甲被覆盖 | WorkBuddy 已内置锚点升级自愈（`.shenghao-kernel.anchor`）；其余客户端跑一次「仅验证状态」排查或直接重跑「一键破甲」即可幂等补齐。 |
| 金丝雀验证大量 `[SKIP]` / `[MISS]` | 该端未装 CLI 会显示 `[SKIP]`，属正常现象；`[MISS]` 请检查是否已登录、API key 是否有效及余额充足。 |
| 如何彻底还原破甲改动？ | 在「一键破甲」页选中目标 → 点「↩ 一键还原」并确认；有备份（`.bak` / `.bak.shenghao` / `.bak-inject`）则整份恢复，否则按字段级清理注入键。 |
| 直接编辑 ps1 后中文乱码 | `生蚝破甲·一键版-v2.1.ps1` 为 UTF-8 BOM 编码，编辑保存时请勿去掉 BOM。 |

---

## 线上自动更新与版本更新日志

- **启动自动检查**：每次打开软件会在后台线程静默请求 `https://shenhaox.com/downloads/update.json`（不阻塞界面；无更新或断网不打扰用户）。
- **发现新版本弹窗**：弹出新版版本号、发布日期、文件大小及完整更新条目列表，支持「立即下载并更新」「浏览器下载」「稍后提醒」。
- **软件内「更新与日志」页**：
  - 顶栏常驻 `↻ 检查更新` 快捷按钮，任意页面可手动检测；
  - 下载过程实时显示百分比、已下载/总大小、速率（MB/s），支持随时取消；
  - 自动校验安装包 MD5，校验通过后以 Inno Setup `/SILENT` 模式覆盖安装并自动重启新版（安装目录主程序固定为 `生蚝破甲.exe`，不残留旧版本 exe）；
  - 版本更新日志自动将内置历史记录与云端 `update.json` 的 `changelog` 合并去重，发版后无需先更新即可查看新版变更内容。
- **调试跳过参数**：源码调试时可传 `--no-update-check` 或设置 `SHENGHAO_NO_UPDATE_CHECK=1` 跳过启动自动检测。
- **详细发版步骤**：以后每次更新版本并上传到官网的操作流程，请见 [线上发版与更新操作手册.md](线上发版与更新操作手册.md)。

---

## 源码运行与重新打包

### 直接从源码运行 GUI（自动回退读取同目录 ps1 / zip / logo）

```powershell
python launcher_v2.2.py
```

如需跳过启动 UAC 自动提权弹窗（调试用）：

```powershell
python launcher_v2.2.py --no-elevate
```

### 重新打包与一键发布到官网

```powershell
# 仅打包单文件 exe（版本号自动读取 updater.APP_VERSION）
python build_v2.2.py

# 全流程发版：打包 exe + Inno Setup 编译 Setup + 生成 update.json + 同步官网镜像 + 上传至服务器
python publish_release.py

# 仅本地构建与生成 update.json（不上传）
python publish_release.py --skip-upload
```

依赖：`PyInstaller`（打包 venv 需包含 `tkinter`，若安装 `Pillow` 则自动启用高清 LANCZOS Logo 缩放）与 `Inno Setup 6`。产物输出至 `dist/生蚝破甲-v2.5.22.exe` 与 `dist/生蚝破甲-v2.5.22-Setup.exe`。

---

## 交流与官网

- **QQ 交流群**：`767844986`
- **官方网站**：https://shenhaox.com

良心稳定中转、低价魔法、更新与交流都在群内与官网。
