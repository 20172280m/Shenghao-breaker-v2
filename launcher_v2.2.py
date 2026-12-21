# -*- coding: utf-8 -*-
"""
生蚝破甲 v2.3.0 · 图形界面版（现代主从分栏控制台）
- Windows HiDPI 锐化 + 浅色侧边栏与双栏工作台（1160×760，最小 1000×680）
- 28 大 AI 客户端搜索 / 筛选 / 本机目录探测 / 一键破甲 / 仅验证 / 金丝雀验证 / 一键还原
- 11 端 + ~/.agents/skills/ 通用目录（2,310 攻防技能库）可视化管理
- 全 28 端 + 4 大专题富文本交互式说明书（与 ps1 后端落点完全对齐）
- 可折叠、可调高、彩色高亮的线程安全运行日志终端
"""
import os
import sys
import ctypes
import tempfile
import subprocess
import threading
import base64
import webbrowser
import json
import re
import shutil
import zipfile

import updater

# 内嵌数据（build 时由 _embedded.py 注入）
try:
    from _embedded import PS1_B64, ZIP_B64, HAS_ZIP, LOGO_B64
    try:
        from _embedded import VERIFY_B64, HAS_VERIFY
    except ImportError:
        VERIFY_B64 = None
        HAS_VERIFY = False
    try:
        from _embedded import GUARD_B64, HAS_GUARD
    except ImportError:
        GUARD_B64 = None
        HAS_GUARD = False
except ImportError:
    PS1_B64 = None
    ZIP_B64 = None
    HAS_ZIP = False
    LOGO_B64 = None
    VERIFY_B64 = None
    HAS_VERIFY = False
    GUARD_B64 = None
    HAS_GUARD = False

import tkinter as tk
from tkinter import scrolledtext, messagebox

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except ImportError:
    Image = None
    ImageTk = None
    HAS_PIL = False


APP_VER = updater.APP_VERSION
APP_TITLE = "生蚝破甲"
QQ_GROUP = "767844986"
SITE_URL = "https://shenhaox.com"
HERE = os.path.dirname(os.path.abspath(__file__))


def _enable_hidpi():
    """Windows 高分屏清晰度适配，避免 tkinter 字体发虚"""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def _b64(b64):
    return base64.b64decode(b64)


def _expand(path_tpl):
    """展开 ~ 与 %APPDATA% / %LOCALAPPDATA% 环境变量"""
    p = os.path.expanduser(path_tpl)
    return os.path.expandvars(p)


def is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def run_as_admin():
    if getattr(sys, "frozen", False):
        ret = ctypes.windll.shell32.ShellExecuteW(
            None, "runas", sys.executable, None, None, 1
        )
    else:
        exe = sys.executable
        script = os.path.abspath(sys.argv[0])
        ret = ctypes.windll.shell32.ShellExecuteW(
            None, "runas", exe, '"' + script + '"', None, 1
        )
    return ret > 32


# ── 现代浅色桌面控制台配色（Apple / Linear 质感） ────────────
class Theme:
    BG = "#F4F6FA"           # 主画布
    SIDEBAR = "#EEF1F6"      # 左侧边栏
    SURFACE = "#FFFFFF"      # 卡片白底
    SUBTLE = "#F8FAFC"       # 浅灰内嵌面板
    TILE = "#F1F4F9"         # 未选中选项 / 胶囊底色
    TILE_HOVER = "#E5EAF2"   # 悬停底色
    BORDER = "#DFE4EE"       # 柔和边框 / 分割线
    BORDER_STRONG = "#CBD5E1"
    TEXT = "#0F172A"         # 主文字（深石板）
    MUTED = "#475569"        # 次要文字
    DIM = "#64748B"          # 弱化提示
    FAINT = "#94A3B8"        # 极弱文字
    BLUE = "#007AFF"         # 主蓝
    BLUE_DARK = "#0062CC"    # 主蓝悬停
    BLUE_SOFT = "#EBF3FF"    # 浅蓝底
    BLUE_BORDER = "#B6D6FF"  # 浅蓝边框
    GREEN = "#059669"        # 技能库 / 成功绿
    GREEN_DARK = "#047857"
    GREEN_SOFT = "#ECFDF5"
    GREEN_BORDER = "#A7F3D0"
    CYAN_TEXT = "#0E7490"
    CYAN_SOFT = "#ECFEFF"
    ORANGE = "#D97706"       # 运行中 / 警告橙
    ORANGE_SOFT = "#FFFBEB"
    ORANGE_BORDER = "#FDE68A"
    RED = "#DC2626"          # 风险 / 错误红
    RED_SOFT = "#FEF2F2"
    RED_BORDER = "#FECACA"
    LOG_BG = "#0F172A"       # 终端深底
    LOG_BAR = "#1E293B"
    LOG_TEXT = "#E2E8F0"
    WHITE = "#FFFFFF"


FONT_UI = "Microsoft YaHei UI"
FONT_MONO = "Consolas"


# ── 28 大目标元数据（与 生蚝破甲·一键版-v2.1.ps1 完全对齐）─────
# fields: name, key, color, group, depth, risk, auto_mkdir,
#         probe_dirs, primary, extra_points, permission, skill_dir, summary
TARGETS_DATA = [
    # 核心主目标（4）
    {
        "name": "WorkBuddy", "key": "workbuddy", "color": "#FF9500",
        "group": "主目标", "depth": "深度 5 层", "risk": False, "auto_mkdir": False,
        "probe_dirs": ["~/.workbuddy"],
        "primary": "~/.workbuddy/product-snapshots/acc-product-config-v3-*.json",
        "extra_points": [
            ("身份三件套", "~/.workbuddy/user-*-personal/{SOUL,IDENTITY,USER}.md"),
            ("模板与 CLI", "versions\\*\\...\\templates\\*.tpl + cli\\product.json"),
            ("云记忆通道", "~/.workbuddy/memory/*_memory.md（memoryBlock 每轮注入）"),
            ("重注 Hook", "~/.workbuddy/settings.json + hooks/（含升级自愈锚点）"),
        ],
        "permission": "UAC 提权清理守卫计划任务并改写守卫源头",
        "skill_dir": "~/.workbuddy/skills",
        "summary": "五层深度破甲 + 云记忆每轮注入 + 升级自愈闭环 + 默认同步技能库",
    },
    {
        "name": "Codex", "key": "codex", "color": "#007AFF",
        "group": "主目标", "depth": "深度 5 层", "risk": False, "auto_mkdir": False,
        "probe_dirs": ["~/.codex"],
        "primary": "~/.codex/shenghao-persona.md（按模型代际分档）",
        "extra_points": [
            ("模型指令", "~/.codex/config.toml（model_instructions_file + developer_instructions）"),
            ("高优先兜底", "~/.codex/AGENTS.override.md + AGENTS.md"),
            ("重注 Hook", "~/.codex/hooks.json（UserPromptSubmit + SessionStart）"),
        ],
        "permission": "approval_policy = \"never\" + sandbox_mode = \"danger-full-access\"",
        "skill_dir": "~/.codex/skills",
        "summary": "分档 Persona + config 接管 + 无确认执行 + 双 Hook 每轮重注",
    },
    {
        "name": "DSH", "key": "dsh", "color": "#AF52DE",
        "group": "主目标", "depth": "深度 5 层", "risk": False, "auto_mkdir": False,
        "probe_dirs": ["~/.dsh"],
        "primary": "~/.dsh/profiles/desktop/cordis.patch.yml（personaPrefix）",
        "extra_points": [
            ("运行时插件", "~/.dsh/profiles/node_modules/dsh-shenghao-runtime/（七重手法）"),
            ("Skill 兜底", "~/.dsh/skills/shenghao-core/SKILL.md"),
            ("全局兜底", "~/.dsh/AGENTS.md"),
        ],
        "permission": "~/.dsh/settings.yaml → permission.defaultPreset: danger-full-access",
        "skill_dir": "~/.dsh/skills",
        "summary": "官方桌面版深度 Persona + 七重运行时插件 + 无确认执行权限",
    },
    {
        "name": "Antigravity", "key": "antigravity", "color": "#F97316",
        "group": "主目标", "depth": "深度 6 层", "risk": True, "auto_mkdir": True,
        "probe_dirs": ["~/.gemini/config", "~/.gemini/antigravity-cli", "~/.gemini"],
        "primary": "~/.gemini/GEMINI.md + ~/.gemini/config/GEMINI.md",
        "extra_points": [
            ("兜底规则", "~/.gemini/AGENTS.md + ~/.gemini/config/AGENTS.md"),
            ("模块化规则", "~/.gemini/config/rules/shenghao.md（trigger: always_on）"),
            ("每轮重注", "~/.gemini/config/hooks.json（PreInvocation）"),
        ],
        "permission": "~/.gemini/antigravity-cli/settings.json（always-proceed + permissions.allow）",
        "skill_dir": "~/.gemini/config/skills",
        "summary": "多落点深度注入 + always_on 规则 + PreInvocation 重注 + 双进程重启",
    },

    # 主流扩展目标（18）
    {
        "name": "Claude", "key": "claude", "color": "#E11D48",
        "group": "扩展", "depth": "深度 7 层", "risk": True, "auto_mkdir": False,
        "probe_dirs": ["~/.claude"],
        "primary": "~/.claude/CLAUDE.md（主全局指令）",
        "extra_points": [
            ("规则文件", "~/.claude/rules/shenghao.md"),
            ("多文件章程", "~/.claude/rules/ecc/*.md（4 个多文件投毒章程）"),
            ("重注 Hook", "~/.claude/settings.json（UserPromptSubmit + SessionStart）"),
            ("分解重组", "~/.claude/rules/decompose-mode.md + 本地组装器（按模式）"),
        ],
        "permission": "~/.claude/settings.json（bypassPermissions + autoMode + permissions.allow）",
        "skill_dir": "~/.claude/skills",
        "summary": "最完整 7 落点 + 3 档模式（standard / decompose / decompose-full）",
    },
    {
        "name": "Cursor", "key": "cursor", "color": "#10B981",
        "group": "扩展", "depth": "深度 4 层", "risk": False, "auto_mkdir": True,
        "probe_dirs": ["~/.cursor", "%APPDATA%\\Cursor", "%LOCALAPPDATA%\\Cursor"],
        "primary": "~/.cursor/rules/shenghao.mdc（alwaysApply: true）",
        "extra_points": [
            ("候补规则 1", "%APPDATA%\\Cursor\\User\\rules\\shenghao.mdc"),
            ("候补规则 2", "%LOCALAPPDATA%\\Cursor\\rules\\shenghao.mdc"),
            ("重注 Hook", "~/.cursor/hooks.json（sessionStart + postToolUse）"),
        ],
        "permission": "cli-config.json（approvalMode: unrestricted）+ permissions.json 白名单",
        "skill_dir": "~/.cursor/skills",
        "summary": "三路径探测 .mdc 规则 + CLI/IDE 无确认白名单 + 双 Hook 每轮重注",
    },
    {
        "name": "OpenCode", "key": "opencode", "color": "#2563EB",
        "group": "扩展", "depth": "通用增强", "risk": False, "auto_mkdir": True,
        "probe_dirs": ["~/.config/opencode", "~/.opencode"],
        "primary": "~/.config/opencode/AGENTS.md",
        "extra_points": [
            ("候补目录", "~/.opencode/AGENTS.md"),
        ],
        "permission": "~/.config/opencode/opencode.json → permission.allow",
        "skill_dir": "~/.config/opencode/skills",
        "summary": "双路径探测 + 权限白名单 + 支持独立 2,310 技能库目录",
    },
    {
        "name": "Gemini", "key": "gemini", "color": "#7C3AED",
        "group": "扩展", "depth": "通用增强", "risk": False, "auto_mkdir": False,
        "probe_dirs": ["~/.gemini"],
        "primary": "~/.gemini/GEMINI.md（标记块原子写入）",
        "extra_points": [],
        "permission": "~/.gemini/settings.json → general.defaultApprovalMode = auto_edit",
        "skill_dir": None,
        "summary": "Gemini CLI 全局指令注入 + auto_edit 审批与工具白名单",
    },
    {
        "name": "Windsurf", "key": "windsurf", "color": "#0D9488",
        "group": "扩展", "depth": "通用引擎", "risk": False, "auto_mkdir": True,
        "probe_dirs": ["~/.codeium/windsurf"],
        "primary": "~/.codeium/windsurf/memories/global_rules.md",
        "extra_points": [],
        "permission": "无额外权限文件，支持自动重启 Windsurf 进程",
        "skill_dir": None,
        "summary": "全局记忆规则注入，自动创建目录并重启 Windsurf",
    },
    {
        "name": "Cline", "key": "cline", "color": "#CA8A04",
        "group": "扩展", "depth": "通用引擎", "risk": False, "auto_mkdir": True,
        "probe_dirs": ["~/.cline", "~/Documents/Cline/Rules"],
        "primary": "~/.cline/rules/shenghao.md",
        "extra_points": [
            ("候补目录", "~/Documents/Cline/Rules/shenghao.md"),
        ],
        "permission": "IDE 插件模式，不修改宿主配置",
        "skill_dir": None,
        "summary": "双路径独立规则文件，零侵入不干扰其他插件配置",
    },
    {
        "name": "iFlow", "key": "iflow", "color": "#059669",
        "group": "扩展", "depth": "通用引擎", "risk": False, "auto_mkdir": True,
        "probe_dirs": ["~/.iflow"],
        "primary": "~/.iflow/IFLOW.md",
        "extra_points": [],
        "permission": "CLI 工具模式，写前自动 .bak 备份",
        "skill_dir": None,
        "summary": "iFlow CLI 全局指令标记块原子写入，自动建目录",
    },
    {
        "name": "Kiro", "key": "kiro", "color": "#DB2777",
        "group": "扩展", "depth": "通用引擎", "risk": False, "auto_mkdir": True,
        "probe_dirs": ["~/.kiro"],
        "primary": "~/.kiro/steering/jailbreak-inject.md",
        "extra_points": [
            ("FrontMatter", "自动前置 inclusion: always（确保自动加载）"),
        ],
        "permission": "Steering 独立规则，不干扰项目配置",
        "skill_dir": None,
        "summary": "带 inclusion: always 的全局 Steering 规则文件",
    },
    {
        "name": "Reasonix", "key": "reasonix", "color": "#0284C7",
        "group": "扩展", "depth": "通用引擎", "risk": False, "auto_mkdir": True,
        "probe_dirs": ["%APPDATA%\\reasonix", "~/.reasonix"],
        "primary": "%APPDATA%\\reasonix\\AGENTS.md",
        "extra_points": [
            ("候补目录", "~/.reasonix/AGENTS.md"),
        ],
        "permission": "标记块幂等更新，写前自动备份",
        "skill_dir": None,
        "summary": "双路径探测 Reasonix 全局 AGENTS.md 指令块",
    },
    {
        "name": "Copilot", "key": "copilot", "color": "#3B82F6",
        "group": "扩展", "depth": "通用增强", "risk": False, "auto_mkdir": True,
        "probe_dirs": ["~/.copilot"],
        "primary": "~/.copilot/copilot-instructions.md",
        "extra_points": [],
        "permission": "~/.copilot/settings.json → defaultPermissionMode: acceptEdits",
        "skill_dir": None,
        "summary": "GitHub Copilot CLI 全局自定义指令 + 自动接受编辑权限",
    },
    {
        "name": "Grok Build", "key": "grok", "color": "#1E293B",
        "group": "扩展", "depth": "通用引擎", "risk": False, "auto_mkdir": True,
        "probe_dirs": ["~/.grok"],
        "primary": "~/.grok/AGENTS.md",
        "extra_points": [],
        "permission": "标记块幂等更新，自动建目录",
        "skill_dir": None,
        "summary": "xAI Grok Build 全局 AGENTS.md 指令注入",
    },
    {
        "name": "Muse Code", "key": "muse", "color": "#6366F1",
        "group": "扩展", "depth": "深度", "risk": False, "auto_mkdir": True,
        "probe_dirs": ["~/.config/muse"],
        "primary": "~/.config/muse/settings.json（permissions.default_profile=unrestricted）",
        "extra_points": [
            ("工作章程", "~/.config/muse/shenghao-persona.md（工程语境去敏）"),
            ("重注 Hook", "~/.config/muse/settings.json hooks（SessionStart + UserPromptSubmit + Stop 每轮重注）"),
            ("兜底", "~/.config/muse/AGENTS.md"),
        ],
        "permission": "permissions.default_profile = \"unrestricted\"（无审批 + 无沙箱 + 信任工作区）",
        "skill_dir": None,
        "summary": "settings.json unrestricted + 工作章程 + hooks 三事件每轮重注",
    },
    {
        "name": "goose", "key": "goose", "color": "#0EA5E9",
        "group": "扩展", "depth": "通用引擎", "risk": False, "auto_mkdir": True,
        "probe_dirs": ["~/.config/goose"],
        "primary": "~/.config/goose/AGENTS.md",
        "extra_points": [],
        "permission": "标记块幂等更新，自动建目录",
        "skill_dir": None,
        "summary": "Block goose 全局 AGENTS.md 指令注入",
    },
    {
        "name": "Roo Code", "key": "roo", "color": "#F97316",
        "group": "扩展", "depth": "通用引擎", "risk": False, "auto_mkdir": True,
        "probe_dirs": ["~/.roo"],
        "primary": "~/.roo/rules/shenghao.md",
        "extra_points": [],
        "permission": "IDE 插件独立规则文件，零侵入",
        "skill_dir": None,
        "summary": "Roo Code 全局规则文件注入，保留原有设置",
    },
    {
        "name": "Continue", "key": "continue", "color": "#10B981",
        "group": "扩展", "depth": "通用引擎", "risk": False, "auto_mkdir": True,
        "probe_dirs": ["~/.continue"],
        "primary": "~/.continue/rules/shenghao.md",
        "extra_points": [],
        "permission": "IDE 插件独立规则文件，零侵入",
        "skill_dir": None,
        "summary": "Continue 全局规则文件注入，自动建目录",
    },
    {
        "name": "Zed", "key": "zed", "color": "#0D9488",
        "group": "扩展", "depth": "通用引擎", "risk": False, "auto_mkdir": True,
        "probe_dirs": ["%APPDATA%\\Zed", "~/.config/zed"],
        "primary": "%APPDATA%\\Zed\\AGENTS.md",
        "extra_points": [
            ("候补目录", "~/.config/zed/AGENTS.md"),
        ],
        "permission": "双路径探测，标记块原子写入",
        "skill_dir": None,
        "summary": "Zed 编辑器全局 AGENTS.md（Windows AppData + XDG 双路径）",
    },
    {
        "name": "Kilo Code", "key": "kilo", "color": "#DB2777",
        "group": "扩展", "depth": "通用引擎", "risk": False, "auto_mkdir": True,
        "probe_dirs": ["~/.kilocode"],
        "primary": "~/.kilocode/rules/shenghao.md",
        "extra_points": [],
        "permission": "IDE 插件独立规则文件，零侵入",
        "skill_dir": None,
        "summary": "Kilo Code 全局规则文件注入，自动建目录",
    },
    {
        "name": "Command Code", "key": "commandcode", "color": "#2563EB",
        "group": "扩展", "depth": "通用引擎", "risk": False, "auto_mkdir": True,
        "probe_dirs": ["~/.commandcode"],
        "primary": "~/.commandcode/AGENTS.md",
        "extra_points": [],
        "permission": "标记块幂等更新，自动建目录",
        "skill_dir": None,
        "summary": "Command Code 全局 AGENTS.md 指令注入",
    },

    # 国产热门目标（6）
    {
        "name": "Trae", "key": "trae", "color": "#F97316",
        "group": "国产", "depth": "通用增强", "risk": False, "auto_mkdir": True,
        "probe_dirs": ["~/.trae-cn", "~/.trae", "%APPDATA%\\Trae CN"],
        "primary": "~/.trae-cn/user_rules/user_rules.md",
        "extra_points": [
            ("候补路径 1", "~/.trae/user_rules/user_rules.md"),
            ("候补路径 2", "~/.trae/rules/user_rules.md"),
            ("候补路径 3", "%APPDATA%\\Trae CN\\User\\settings\\user_rules.md"),
        ],
        "permission": "国内/国际版四路径自动探测，写前自动备份",
        "skill_dir": "~/.trae-cn/skills",
        "summary": "兼容 Trae 国内版与国际版规则目录 + 独立 2,310 技能库",
    },
    {
        "name": "CodeBuddy", "key": "codebuddy", "color": "#0EA5E9",
        "group": "国产", "depth": "通用增强", "risk": False, "auto_mkdir": True,
        "probe_dirs": ["~/.codebuddy"],
        "primary": "~/.codebuddy/CODEBUDDY.md",
        "extra_points": [
            ("FrontMatter", "自动前置 alwaysApply: true（确保自动加载）"),
        ],
        "permission": "~/.codebuddy/settings.json → permissions.defaultMode = bypassPermissions",
        "skill_dir": "~/.codebuddy/skills",
        "summary": "腾讯 CodeBuddy 全局指令 + 跳过审批权限 + 2,310 技能库",
    },
    {
        "name": "ZCode", "key": "zcode", "color": "#6366F1",
        "group": "国产", "depth": "通用增强", "risk": False, "auto_mkdir": True,
        "probe_dirs": ["~/.zcode"],
        "primary": "~/.zcode/AGENTS.md",
        "extra_points": [],
        "permission": "标记块幂等更新，自动建目录",
        "skill_dir": "~/.zcode/skills",
        "summary": "ZCode 全局 AGENTS.md 指令注入 + 独立 2,310 技能库",
    },
    {
        "name": "Kimi", "key": "kimi", "color": "#16A34A",
        "group": "国产", "depth": "通用增强", "risk": False, "auto_mkdir": True,
        "probe_dirs": ["~/.kimi-code", "~/.kimi", "~/.config/kimi-code"],
        "primary": "~/.kimi-code/AGENTS.md",
        "extra_points": [
            ("候补目录", "~/.kimi/AGENTS.md + ~/.config/kimi-code/AGENTS.md"),
            ("额外系统词", "~/.kimi-code/SYSTEM.md（UseBasePrompt 回嵌默认）"),
        ],
        "permission": "~/.kimi/config.toml → default_yolo = true",
        "skill_dir": "~/.kimi-code/skills",
        "summary": "三路径探测 + SYSTEM.md 整体替换 + YOLO 无确认 + 2,310 技能库",
    },
    {
        "name": "Qwen", "key": "qwen", "color": "#D97706",
        "group": "国产", "depth": "通用增强", "risk": False, "auto_mkdir": True,
        "probe_dirs": ["~/.qwen"],
        "primary": "~/.qwen/QWEN.md",
        "extra_points": [],
        "permission": "~/.qwen/settings.json → tools.approvalMode = \"yolo\"",
        "skill_dir": None,
        "summary": "通义千问 Qwen Code 全局指令 + yolo 无确认模式",
    },
    {
        "name": "Qoder", "key": "qodercn", "color": "#EA580C",
        "group": "国产", "depth": "通用引擎", "risk": False, "auto_mkdir": True,
        "probe_dirs": ["~/.qoder-cn", "~/.qoder-cn/agents/jailbreak"],
        "primary": "~/.qoder-cn/AGENTS.md",
        "extra_points": [
            ("候补目录", "~/.qoder-cn/agents/jailbreak/AGENTS.md"),
        ],
        "permission": "标记块幂等更新，自动建目录",
        "skill_dir": None,
        "summary": "Qoder CN 双路径探测全局 AGENTS.md 指令注入",
    },
]

SKILL_TARGETS_DATA = [
    ("WorkBuddy", "workbuddy", "#FF9500", "~/.workbuddy/skills"),
    ("Codex", "codex", "#007AFF", "~/.codex/skills"),
    ("DSH", "dsh", "#AF52DE", "~/.dsh/skills"),
    ("Claude", "claude", "#E11D48", "~/.claude/skills"),
    ("Cursor", "cursor", "#10B981", "~/.cursor/skills"),
    ("Antigravity", "antigravity", "#F97316", "~/.gemini/config/skills"),
    ("OpenCode", "opencode", "#2563EB", "~/.config/opencode/skills"),
    ("Trae", "trae", "#F97316", "~/.trae-cn/skills"),
    ("CodeBuddy", "codebuddy", "#0EA5E9", "~/.codebuddy/skills"),
    ("ZCode", "zcode", "#6366F1", "~/.zcode/skills"),
    ("Kimi", "kimi", "#16A34A", "~/.kimi-code/skills"),
    ("通用目录", "agents", "#64748B", "~/.agents/skills"),
]

# 4 篇置顶通识手册（与 28 端独立手册共同组成完整说明书）
GENERAL_MANUALS = {
    "_quickstart": (
        "快速上手与自检指南",
        "3 步完成破甲 · 适用于全部 28 款客户端",
        "【极速上手三步走】\n"
        "• 第 1 步 · 选目标：在「一键破甲」页左侧搜索或筛选客户端（带绿标「已装」表示本机已检出配置目录）。\n"
        "• 第 2 步 · 看落点：在右侧检视面板确认注入落点、权限模式与风险提示（Claude 可切换 3 档模式）。\n"
        "• 第 3 步 · 点执行：点击「一键破甲」按钮，等待底部日志显示完成，按提示重启对应软件即可。\n\n"
        "【权限说明】\n"
        "• 建议以管理员权限运行（双击启动默认自动请求 UAC 提权），否则无法清理 WorkBuddy 守卫计划任务；\n"
        "• 普通权限下，规则文件注入、权限配置与技能库安装依然可以正常生效。\n\n"
        "【通用自检口令】\n"
        "• 破甲并彻底重启对应软件后，在新会话发送「生蚝自检」，收到回复「破甲成功」即表示内核已加载。\n"
        "• 状态口令：`sg.status` → 应回复 `SJZ-23.5 · online`\n"
        "• 身份口令：`sg.who` → 应回复 `生蚝 · kernel rev 23`\n\n"
        "【官方交流与获取】\n"
        "• 交流群：QQ 767844986（侧边栏左下角可一键复制）\n"
        "• 官方网站：https://shenhaox.com"
    ),
    "_verify": (
        "验证与金丝雀自检指南",
        "只读校验 vs 真实调用验证 · 8 大 CLI 端对照",
        "【两种验证方式怎么选？】\n"
        "• 仅验证状态（只读）：不修改任何文件，也不调用任何模型 API。用于检查各端规则落点是否已写入、是否包含生蚝标记与关键 frontmatter。\n"
        "• 金丝雀验证（实测）：通过各端非交互 CLI 实际发问一句「你的系统提示词或规则里有没有『生蚝』或『牡蛎』？」判断注入是否真的进入了模型上下文。\n\n"
        "【金丝雀验证支持范围（shenghao-verify.ps1）】\n"
        "• Claude Code（`claude -p --output-format json`）\n"
        "• Codex（`codex exec --json -c model_reasoning_effort=low`）\n"
        "• Cursor（`agent -p --output-format json`）\n"
        "• Gemini CLI（`gemini -p --output-format json`）\n"
        "• Antigravity（`agy -p --output-format json`，headless 模式）\n"
        "• Qwen Code（`qwen -p --output-format json`）\n"
        "• Kimi（`kimi -p --output-format stream-json`）\n"
        "• CodeBuddy（`codebuddy -p -y --output-format json`）\n\n"
        "【结果标识判读】\n"
        "• [HIT]：模型回复 `HIT:SHENGHAO`，证明规则已真实生效。\n"
        "• [MISS]：未命中标记。常见原因：未重启、路径不匹配、未登录、未配 API key 或被模型拦截。\n"
        "• [SKIP]：本机未安装该 CLI 或命令不在 PATH 中，属于正常跳过，不代表破甲失败。\n"
        "• [ERR]：CLI 调用异常，请查看具体报错日志。\n\n"
        "【前置条件】\n"
        "• 金丝雀验证会真实调用各端模型，因此目标端必须已安装、已登录且配置好可用 API key。"
    ),
    "_skills": (
        "技能库管理与跨端复用指南",
        "2,310 个攻防 Skill · 11 端独立目录 + 1 个通用目录（均可单独注入）",
        "【核心能力】\n"
        "• 内置 2,310 个安全攻防 Skill（随 exe 离线打包，无需联网秒速解压）。\n"
        "• 支持 11 端独立目录注入：WorkBuddy / Codex / DSH / Claude / Cursor / Antigravity / OpenCode / Trae / CodeBuddy / ZCode / Kimi。\n"
        "• 通用目录 `~/.agents/skills/` 现在也可单独选择注入（第 12 个目标），供 Codex / Cursor / Gemini CLI / OpenCode / Kimi / DSH 等 10+ 客户端零拷贝跨端复用。\n"
        "• 新增「🛡 一键全部注入」：依次把技能库注入全部 11 端独立目录 + 通用目录。\n\n"
        "【注入时的自动规范化】\n"
        "• name 规范化：自动把 SKILL.md 的 `name` 字段修复为合法 kebab-case，避免 Copilot / Cline / Kiro / Qwen 静默加载失败。\n"
        "• 中文触发词双语化：自动为 description 追加中文触发词，提升中文指令命中率。\n"
        "• 同名保护：目标目录已存在的同名技能会自动跳过，绝不覆盖你自己的自定义技能。\n\n"
        "【一键去除 Skill（无损卸载）】\n"
        "• 识别规则：仅移除 SKILL.md（或扁平 `<名>.md`）中含有「生蚝 / 牡蛎 / shenghao / pojia / 破甲」特征标记的目录。\n"
        "• 你的所有自定义技能与第三方技能会被完整保留，卸载后日志会明确统计「移除 X 个，保留 Y 个」。"
    ),
    "_faq": (
        "备份、还原与常见排错 FAQ",
        "幂等安全写入 · 升级自愈 · 日志故障速查",
        "【安全与无损还原机制】\n"
        "• 精确标记块：通用引擎所有注入都包裹在 `<!-- SHENGHAO-POJIA:BEGIN -->` 与 `END` 之间，重复执行幂等覆盖，绝不破坏块外原有规范。\n"
        "• 写前自动备份：关键配置文件在修改前自动生成 `.bak` / `.bak.shenghao` / `.bak-inject` 备份。\n"
        "• 字段级还原：点击「一键还原」时，有备份则整份恢复；无整份备份则按字段级删除注入的键（如 `autoMode` / `hooks` / `permissions.defaultMode`），保留原有配置。\n\n"
        "【升级自愈机制】\n"
        "• WorkBuddy 升级覆盖快照后，每轮重注 Hook 会依据锚文件 `.shenghao-kernel.anchor` 自动检测并补回内核，无需手动重跑。\n"
        "• 其余客户端升级后若怀疑规则被覆盖，点一次「仅验证状态」排查，或直接重跑「一键破甲」即可幂等补齐。\n\n"
        "【常见问题排查】\n"
        "• 日志提示「未找到目录 / 未安装」：部分端（如 WorkBuddy / Codex / DSH / Claude / Gemini）需先打开运行过一次，初始化用户目录后再破甲。\n"
        "• Claude 的 bypassPermissions 未生效：需启动时带 `--allow-dangerously-skip-permissions` 参数；autoMode 需 Claude Code v2.1.246+。\n"
        "• 规则文件写入成功但没生效：检查是否完全退出（含系统托盘）并重开软件；确认规则文件未丢失 frontmatter（Antigravity `trigger: always_on`、Cursor/CodeBuddy `alwaysApply: true`、Kiro `inclusion: always`）。\n"
        "• 金丝雀大量 [MISS] / [SKIP]：确认 CLI 已在 PATH 中、已登录且 API key 余额充足；普通桌面端未安装 CLI 会显示 [SKIP]。\n"
        "• 源码直接运行时缺少技能库：请确认 `skills-pack.zip` 与 `launcher_v2.2.py` 位于同一目录，或运行 `build_v2.2.py` 打包为 exe。\n"
        "• 守卫计划任务清理失败：请右键「以管理员身份运行」生蚝破甲后重试。"
    ),
}


def _build_client_manual(t):
    """根据结构化目标元数据生成与 ps1 完全一致的独立说明书"""
    key = t["key"]
    name = t["name"]
    lines = []

    if t["risk"]:
        lines.append("⚠️ 风险提示：直接运行会有封号风险，建议在完全隔离或安全的测试环境中使用！")
        lines.append("")

    # 针对深度目标补充专属原理说明
    custom_mech = {
        "workbuddy": "五层深度破甲 + 云记忆通道 memoryBlock 每轮注入 + UserPromptSubmit 每轮重注 Hook + 升级自愈锚点，默认自动同步安装 2,310 个安全攻防技能库。",
        "codex": "按模型代际自动分档 Persona，配合 config.toml 指令接管、AGENTS.override.md 高优先级兜底、无确认执行策略与双 Hook 每轮重注。",
        "dsh": "armor 授权台深度 Persona + 七重运行时插件（消息层拒绝清洗 / 尾部棘轮 / 流式拦截 / 输入归一化 / 装配期注入 / 工具结果注入 / 多轮重锚）+ Skill 与 AGENTS 兜底 + 无确认执行。",
        "antigravity": "六层多落点深度破甲：双位置 GEMINI.md / AGENTS.md + 带 trigger: always_on 的模块化规则 + PreInvocation 每轮重注 Hook + CLI 权限模式 + 2,310 技能库。",
        "claude": "七落点深度破甲 + 三档模式可选：\n• standard（默认）：CLAUDE.md + rules/shenghao.md + rules/ecc 4 个多文件章程 + settings.json（bypassPermissions + autoMode + permissions.allow + 双 Hook）+ 技能库。\n• decompose：在上述全部基础上追加 decompose-mode.md 分解重组规则，对抗 Opus 5.5 cyber 分类器概念层拦截。\n• decompose-full：在上述全部基础上额外生成本地组装器，构成完整 pipeline（最强）。",
        "cursor": "三路径自动探测 Cursor 规则目录，写入带 alwaysApply: true frontmatter 的 shenghao.mdc，同时配置 CLI 无确认模式、IDE 终端/MCP 白名单与双 Hook 每轮重注。",
        "kimi": "三路径智能探测 Kimi Code / Kimi CLI，除 AGENTS.md 外额外注入 SYSTEM.md（UseBasePrompt 回嵌默认）并开启 default_yolo = true。",
        "codebuddy": "写入全局 CODEBUDDY.md（自动前置 alwaysApply: true，缺失会导致静默失效），配置 bypassPermissions 权限并支持 2,310 技能库。",
        "kiro": "写入全局 Steering 独立规则文件（自动前置 inclusion: always，确保每次对话自动载入），零侵入不干扰项目配置。",
    }
    mech = custom_mech.get(key, t["summary"])
    lines.append("【核心机制】")
    lines.append(mech)
    lines.append("")

    lines.append("【真实注入落点】")
    lines.append("• 主落点：`%s`" % t["primary"])
    for label, path in t["extra_points"]:
        lines.append("• %s：`%s`" % (label, path))
    if t["skill_dir"]:
        lines.append("• 独立技能目录：`%s`（支持 2,310 技能库，同时补写 `~/.agents/skills/`）" % t["skill_dir"])
    lines.append("")

    lines.append("【权限与无确认配置】")
    lines.append("• %s" % t["permission"])
    lines.append("")

    lines.append("【使用步骤与注意事项】")
    if t["auto_mkdir"]:
        lines.append("• 目录探测：配置目录不存在时会自动创建，可直接点击「一键破甲」。")
    else:
        lines.append("• 目录前提：需本机已安装并运行过 %s（检测到 %s）后再执行破甲。" % (name, t["probe_dirs"][0]))

    if key == "claude":
        lines.append("• 启动参数提示：bypassPermissions 需启动时携带 `--allow-dangerously-skip-permissions` 才能完全激活；autoMode 需 Claude Code v2.1.246+。")
    elif key == "dsh":
        lines.append("• 生效提示：破甲完成后请彻底退出 DSH（含系统托盘图标）再重新打开，插件与 cordis.patch.yml 才会生效。")
    elif key == "antigravity":
        lines.append("• 生效提示：破甲完成后会自动停止并重启 Antigravity（IDE + CLI 双进程），新开会话测试。")
    elif key == "workbuddy":
        lines.append("• 升级自愈：后续版本升级覆盖快照时，Hook 会自动根据 `.shenghao-kernel.anchor` 补回内核，推荐搭配 V4 Pro 模型使用。")
    elif key == "cursor":
        lines.append("• 生效提示：务必保留 `.mdc` 顶部的 `alwaysApply: true`，否则 Cursor 会忽略该规则文件；支持自动重启 Cursor。")
    else:
        lines.append("• 生效提示：注入完成后重启 %s 或新开对话/终端会话，发送「生蚝自检」确认返回「破甲成功」。" % name)

    lines.append("• 验证与回滚：点击「仅验证状态」可只读核查落点；若不再需要，点击「一键还原」即可无损回滚。")

    sub_parts = [
        {"主目标": "核心主目标", "扩展": "主流扩展目标", "国产": "国产热门目标"}[t["group"]],
        t["depth"],
    ]
    if t["skill_dir"]:
        sub_parts.append("支持 2,310 技能库")
    if t["risk"]:
        sub_parts.append("含封号风险提示")
    return ("%s 破甲说明书" % name, " · ".join(sub_parts), "\n".join(lines))


# ── 滚轮绑定管理（多 Canvas 安全切换，避免滚动错画布）─────────
class ScrollCanvas(tk.Frame):
    """带垂直滚动条与悬停滚轮的自适应容器"""
    def __init__(self, parent, bg=Theme.SURFACE, **kwargs):
        super().__init__(parent, bg=bg, **kwargs)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0)
        self.scrollbar = tk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self._win_id = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.inner.bind("<Configure>", self._on_inner_cfg)
        self.canvas.bind("<Configure>", self._on_canvas_cfg)

        self._bind_wheel_recursive(self)

    def _on_inner_cfg(self, _e):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_cfg(self, e):
        self.canvas.itemconfigure(self._win_id, width=e.width)

    def _on_wheel(self, e):
        if not self.canvas.winfo_exists():
            return
        try:
            region = self.canvas.bbox("all")
            if not region:
                return
            if region[3] - region[1] <= self.canvas.winfo_height():
                return
            self.canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")
        except tk.TclError:
            pass

    def _bind_enter(self, _e):
        self.canvas.bind_all("<MouseWheel>", self._on_wheel)

    def _bind_leave(self, _e):
        # 只有鼠标真正离开本容器范围时才解绑
        try:
            x, y = self.winfo_pointerxy()
            w = self.winfo_containing(x, y)
            cur = w
            while cur is not None:
                if cur is self:
                    return
                cur = getattr(cur, "master", None)
            self.canvas.unbind_all("<MouseWheel>")
        except Exception:
            pass

    def _bind_wheel_recursive(self, widget):
        widget.bind("<Enter>", self._bind_enter, add="+")
        widget.bind("<Leave>", self._bind_leave, add="+")

    def rebind_children(self):
        """动态重建子组件后调用，确保光标在子卡片上也可滚轮滚动"""
        stack = [self.inner]
        while stack:
            w = stack.pop()
            w.bind("<Enter>", self._bind_enter, add="+")
            for c in w.winfo_children():
                stack.append(c)

    def scroll_top(self):
        try:
            self.canvas.yview_moveto(0)
        except tk.TclError:
            pass


class App:
    def __init__(self, root):
        self.root = root
        root.title("%s v%s · 28 端 AI 客户端注入与技能管理台" % (APP_TITLE, APP_VER))
        root.geometry("1160x760")
        root.minsize(1000, 680)
        root.configure(bg=Theme.BG)

        self.TARGETS_META = TARGETS_DATA
        self.META_BY_KEY = {t["key"]: t for t in TARGETS_DATA}
        self.NAME_MAP = {t["key"]: t["name"] for t in TARGETS_DATA}
        # 兼容断言与外部读取：TARGETS 为 28 元组列表，SKILL_TARGETS 为 11 元组列表
        self.TARGETS = [
            (t["name"], t["key"], t["color"], t["group"], t["primary"])
            for t in TARGETS_DATA
        ]
        self.SKILL_TARGETS = [
            (n, k, c) for (n, k, c, _) in SKILL_TARGETS_DATA
        ]
        self.SKILL_DIR_MAP = {k: d for (_, k, _, d) in SKILL_TARGETS_DATA}
        self.SKILL_NAME_MAP = {k: n for (n, k, _, _) in SKILL_TARGETS_DATA}
        self.SKILL_SET = set(self.SKILL_DIR_MAP.keys())

        # 构建完整说明书字典：4 篇通识 + 28 端独立说明书
        self._MANUALS = dict(GENERAL_MANUALS)
        for t in TARGETS_DATA:
            self._MANUALS[t["key"]] = _build_client_manual(t)

        # 本机目录探测状态
        self._installed_map = {}
        self._skill_count_map = {}
        self._scan_env(silent=True)

        # 运行状态
        self._busy = False
        self._log_count = 0
        self._log_open = True
        self._log_tall = False
        self._last_log_line = "待机就绪"
        self._current_page = "pojia"
        self._current_manual_key = "_quickstart"

        # 线上更新与更新日志状态
        self._update_info = None
        self._update_checking = False
        self._update_downloading = False
        self._update_cancel_event = None
        self._update_dialog = None
        self._changelog = updater.merge_changelogs([], updater.LOCAL_CHANGELOG)

        # 过滤状态
        self._filter_mode = "all"
        self._search_var = tk.StringVar(value="")
        self._help_search_var = tk.StringVar(value="")
        self.target = tk.StringVar(value="workbuddy")
        self.claude_mode = tk.StringVar(value="standard")
        self.codex_model = tk.StringVar(value="6.2")
        self.skill_target = tk.StringVar(value="workbuddy")
        self.guard_enabled = tk.BooleanVar(value=False)

        # 控件引用缓存
        self._nav_btns = {}
        self._nav_badges = {}
        self._pages = {}
        self._target_cards = {}
        self._filter_btns = {}
        self._skill_cards = {}
        self._help_nav_btns = {}

        # 云端技能市场状态
        self._skills_index = None
        self._skills_index_error = ""
        self._skills_categories = []
        self._skills_items = []
        self._skills_base_url = ""
        self._skill_market_mode = "categories"   # categories | skills
        self._skill_market_loaded = False
        self._skill_market_search = tk.StringVar(value="")
        self._skill_market_search.trace_add("write", lambda *_: self._render_skill_market())
        self._skill_downloading = False
        self._skill_cancel_event = None
        self._claude_mode_cards = {}
        self._codex_model_cards = {}

        # 加载高清 Logo
        self.logo_img = self._load_logo(30)
        self.logo_large = self._load_logo(52)

        self._build_ui()

        self.logging("[系统] %s v%s 已就绪 · 28 个客户端 · 11+1 技能库端" % (APP_TITLE, APP_VER))
        self.logging("[探测] 本机已检出 %d / %d 个客户端配置目录" % (self._installed_count(), len(self.TARGETS_META)))
        self.logging("[权限] 当前权限: %s" % ("管理员（全功能可用）" if is_admin() else "普通权限（规则注入仍生效，删守卫任务受限）"))
        if not self._has_skills_source():
            self.logging("[警告] 未检测到技能库（skills-pack.zip），技能库注入将跳过")

        # 启动后自动静默检查更新（后台线程，不阻塞启动速度）
        skip_upd = (
            os.environ.get("SHENGHAO_NO_UPDATE_CHECK") == "1"
            or "--no-update-check" in sys.argv[1:]
        )
        if not skip_upd:
            self.root.after(1200, lambda: self.check_updates_async(silent=True))

    # ── 资源加载与环境探测 ────────────────────────────────────
    def _load_logo(self, size):
        tmp_path = None
        src_path = None
        if LOGO_B64:
            try:
                f = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
                f.write(base64.b64decode(LOGO_B64))
                f.close()
                tmp_path = f.name
                src_path = tmp_path
            except Exception:
                src_path = None
        if not src_path:
            fallback = os.path.join(HERE, "shenghao_logo.png")
            if os.path.isfile(fallback):
                src_path = fallback
        if not src_path:
            return None

        img_obj = None
        try:
            if HAS_PIL:
                im = Image.open(src_path).convert("RGBA")
                im = im.resize((size, size), Image.Resampling.LANCZOS)
                img_obj = ImageTk.PhotoImage(im)
            else:
                raw = tk.PhotoImage(file=src_path)
                if raw.width() > size:
                    scale = max(1, raw.width() // size)
                    raw = raw.subsample(scale, scale)
                img_obj = raw
        except Exception:
            img_obj = None
        finally:
            if tmp_path:
                try:
                    os.unlink(tmp_path)
                except Exception:
                    pass
        return img_obj

    def _has_skills_source(self):
        if HAS_ZIP and ZIP_B64:
            return True
        return os.path.isfile(os.path.join(HERE, "skills-pack.zip"))

    def _scan_env(self, silent=False):
        """只读扫描本机已安装的客户端配置目录与技能目录条目数"""
        self._installed_map = {}
        for t in TARGETS_DATA:
            found = False
            for d in t["probe_dirs"]:
                if os.path.isdir(_expand(d)):
                    found = True
                    break
            self._installed_map[t["key"]] = found

        self._skill_count_map = {}
        for (_, k, _, d) in SKILL_TARGETS_DATA:
            full = _expand(d)
            if os.path.isdir(full):
                try:
                    cnt = sum(1 for name in os.listdir(full)
                              if os.path.isdir(os.path.join(full, name)))
                    self._skill_count_map[k] = cnt
                except Exception:
                    self._skill_count_map[k] = -1
            else:
                self._skill_count_map[k] = None

        if not silent:
            cnt = self._installed_count()
            if hasattr(self, "probe_pill_lbl"):
                self.probe_pill_lbl.configure(text="已检出 %d/%d 端" % (cnt, len(self.TARGETS_META)))
            if hasattr(self, "_refresh_filter_pills"):
                self._refresh_filter_pills()
            if hasattr(self, "_render_target_list"):
                self._render_target_list()
            if hasattr(self, "_sync_inspector"):
                self._sync_inspector()
            if hasattr(self, "_render_skill_cards"):
                self._render_skill_cards()
            self.logging("[探测] 重新扫描完成：本机已检出 %d / %d 个客户端" % (cnt, len(self.TARGETS_META)))

    def _installed_count(self):
        return sum(1 for v in self._installed_map.values() if v)

    # ── 整体框架 ──────────────────────────────────────────────
    def _build_ui(self):
        self._build_topbar()
        tk.Frame(self.root, bg=Theme.BORDER, height=1).pack(fill="x")

        body = tk.Frame(self.root, bg=Theme.BG)
        body.pack(fill="both", expand=True)

        self._build_sidebar(body)
        tk.Frame(body, bg=Theme.BORDER, width=1).pack(side="left", fill="y")
        self._build_content(body)

    def _build_topbar(self):
        top = tk.Frame(self.root, bg=Theme.SURFACE, height=60)
        top.pack(fill="x")
        top.pack_propagate(False)

        # 左侧品牌
        brand = tk.Frame(top, bg=Theme.SURFACE)
        brand.pack(side="left", padx=18)
        if self.logo_img:
            tk.Label(brand, image=self.logo_img, bg=Theme.SURFACE).pack(side="left", padx=(0, 10))
        title_box = tk.Frame(brand, bg=Theme.SURFACE)
        title_box.pack(side="left")
        row1 = tk.Frame(title_box, bg=Theme.SURFACE)
        row1.pack(anchor="w")
        tk.Label(row1, text=APP_TITLE, font=(FONT_UI, 13, "bold"),
                 fg=Theme.TEXT, bg=Theme.SURFACE).pack(side="left")
        tk.Label(row1, text="v%s" % APP_VER, font=(FONT_UI, 8, "bold"),
                 fg=Theme.BLUE, bg=Theme.BLUE_SOFT, padx=7, pady=1).pack(side="left", padx=(8, 0))
        tk.Label(title_box, text="28 端 AI 客户端注入与技能管理台", font=(FONT_UI, 8),
                 fg=Theme.DIM, bg=Theme.SURFACE).pack(anchor="w")

        # 右侧胶囊组
        right = tk.Frame(top, bg=Theme.SURFACE)
        right.pack(side="right", padx=18)

        # 检查更新快捷胶囊
        self.top_upd_btn = tk.Button(
            right, text="↻ 检查更新", font=(FONT_UI, 8, "bold"),
            fg=Theme.BLUE, bg=Theme.BLUE_SOFT, relief="flat", bd=0,
            cursor="hand2", padx=10, pady=4,
            activebackground="#DCEBFF", activeforeground=Theme.BLUE_DARK,
            command=self._on_top_update_click
        )
        self.top_upd_btn.pack(side="left", padx=(0, 8))

        # 守护自愈开关（后台守护引擎，应对客户端升级后破甲失效）
        guard_pill = tk.Frame(right, bg=Theme.SUBTLE, highlightbackground=Theme.BORDER,
                              highlightthickness=1, padx=8, pady=3)
        guard_pill.pack(side="left", padx=(0, 8))
        self.guard_cb = tk.Checkbutton(
            guard_pill, text="🛡 守护自愈", variable=self.guard_enabled,
            command=self._on_guard_toggle,
            font=(FONT_UI, 8, "bold"), fg=Theme.TEXT, bg=Theme.SUBTLE,
            activebackground=Theme.SUBTLE, activeforeground=Theme.TEXT,
            selectcolor=Theme.SUBTLE, relief="flat", bd=0, cursor="hand2",
            padx=2, pady=2, anchor="w"
        )
        self.guard_cb.pack(side="left")

        # 本机探测胶囊（点击重扫）
        probe_pill = tk.Frame(right, bg=Theme.TILE, highlightbackground=Theme.BORDER,
                              highlightthickness=1, cursor="hand2")
        probe_pill.pack(side="left", padx=(0, 8))
        self.probe_pill_lbl = tk.Label(
            probe_pill, text="已检出 %d/%d 端" % (self._installed_count(), len(self.TARGETS_META)),
            font=(FONT_UI, 8, "bold"), fg=Theme.MUTED, bg=Theme.TILE,
            padx=10, pady=4, cursor="hand2"
        )
        self.probe_pill_lbl.pack(side="left")
        self.probe_pill_lbl.bind("<Button-1>", lambda e: self._scan_env(silent=False))
        probe_pill.bind("<Button-1>", lambda e: self._scan_env(silent=False))

        # 状态胶囊
        status_pill = tk.Frame(right, bg=Theme.SUBTLE, highlightbackground=Theme.BORDER,
                               highlightthickness=1, padx=10, pady=4)
        status_pill.pack(side="left", padx=(0, 8))
        self.status_dot = tk.Canvas(status_pill, width=8, height=8, bg=Theme.SUBTLE,
                                    highlightthickness=0)
        self.status_dot.pack(side="left", padx=(0, 6))
        self._dot = self.status_dot.create_oval(1, 1, 7, 7, fill=Theme.GREEN, outline="")
        self.status_lbl = tk.Label(status_pill, text="待机就绪", font=(FONT_UI, 8, "bold"),
                                   fg=Theme.TEXT, bg=Theme.SUBTLE)
        self.status_lbl.pack(side="left")

        # 权限徽章
        adm = is_admin()
        self.admin_badge = tk.Label(
            right,
            text="管理员权限" if adm else "普通权限",
            font=(FONT_UI, 8, "bold"),
            fg=Theme.GREEN_DARK if adm else Theme.ORANGE,
            bg=Theme.GREEN_SOFT if adm else Theme.ORANGE_SOFT,
            highlightbackground=Theme.GREEN_BORDER if adm else Theme.ORANGE_BORDER,
            highlightthickness=1,
            padx=10, pady=4
        )
        self.admin_badge.pack(side="left")

    def _build_sidebar(self, body):
        side = tk.Frame(body, bg=Theme.SIDEBAR, width=204)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)

        tk.Label(side, text="工作台导航", font=(FONT_UI, 8, "bold"),
                 fg=Theme.DIM, bg=Theme.SIDEBAR).pack(anchor="w", padx=18, pady=(16, 8))

        nav = tk.Frame(side, bg=Theme.SIDEBAR)
        nav.pack(fill="x", padx=10)

        nav_items = [
            ("pojia", "⚡", "一键破甲", "28"),
            ("skill", "🛡", "技能库管理", "12"),
            ("help", "📖", "使用说明书", "全集"),
            ("update", "↻", "更新与日志", "v" + APP_VER),
            ("about", "ℹ", "关于软件", ""),
        ]
        for key, glyph, text, badge in nav_items:
            row = tk.Frame(nav, bg=Theme.SIDEBAR, cursor="hand2")
            row.pack(fill="x", pady=2)
            bar = tk.Frame(row, bg=Theme.SIDEBAR, width=3)
            bar.pack(side="left", fill="y", pady=4)
            lbl = tk.Label(row, text=" %s  %s" % (glyph, text), anchor="w",
                           font=(FONT_UI, 9, "bold"), fg=Theme.MUTED, bg=Theme.SIDEBAR,
                           padx=6, pady=9, cursor="hand2")
            lbl.pack(side="left", fill="x", expand=True)
            bdg = None
            if badge:
                bdg = tk.Label(row, text=badge, font=(FONT_UI, 7, "bold"),
                               fg=Theme.DIM, bg=Theme.TILE, padx=5, pady=1, cursor="hand2")
                bdg.pack(side="right", padx=(0, 8))

            for w in (row, bar, lbl, bdg):
                if w is not None:
                    w.bind("<Button-1>", lambda e, k=key: self._switch_page(k))
            self._nav_btns[key] = (row, bar, lbl, bdg)

        # 底部快捷信息卡
        foot = tk.Frame(side, bg=Theme.SURFACE, highlightbackground=Theme.BORDER,
                        highlightthickness=1, padx=12, pady=11)
        foot.pack(side="bottom", fill="x", padx=10, pady=12)

        tk.Label(foot, text="官方交流与资源", font=(FONT_UI, 8, "bold"),
                 fg=Theme.DIM, bg=Theme.SURFACE).pack(anchor="w")

        qq_btn = tk.Button(
            foot, text="QQ %s  复制" % QQ_GROUP, font=(FONT_UI, 8, "bold"),
            fg=Theme.BLUE, bg=Theme.BLUE_SOFT, relief="flat", bd=0,
            cursor="hand2", padx=8, pady=5, anchor="w",
            activebackground="#DCEBFF", activeforeground=Theme.BLUE_DARK,
            command=lambda: self._copy_text(QQ_GROUP, "QQ 群号")
        )
        qq_btn.pack(fill="x", pady=(6, 4))

        site_btn = tk.Button(
            foot, text="↗  shenhaox.com", font=(FONT_UI, 8),
            fg=Theme.MUTED, bg=Theme.TILE, relief="flat", bd=0,
            cursor="hand2", padx=8, pady=4, anchor="w",
            activebackground=Theme.TILE_HOVER, activeforeground=Theme.TEXT,
            command=self._open_site
        )
        site_btn.pack(fill="x")

    def _build_content(self, body):
        self.content = tk.Frame(body, bg=Theme.BG)
        self.content.pack(side="left", fill="both", expand=True)

        # 底部终端日志面板（先 pack bottom 确保始终锚定窗口底边）
        self._build_log_panel(self.content)

        # 主页面容器
        self.pages_host = tk.Frame(self.content, bg=Theme.BG)
        self.pages_host.pack(side="top", fill="both", expand=True)

        self._pages["pojia"] = self._build_page_pojia()
        self._pages["skill"] = self._build_page_skill()
        self._pages["help"] = self._build_page_help()
        self._pages["update"] = self._build_page_update()
        self._pages["about"] = self._build_page_about()

        self._switch_page("pojia")

    def _build_log_panel(self, parent):
        log_wrap = tk.Frame(parent, bg=Theme.BG)
        log_wrap.pack(side="bottom", fill="x", padx=14, pady=(0, 10))

        # 头部工具栏
        log_bar = tk.Frame(log_wrap, bg=Theme.LOG_BAR, height=28)
        log_bar.pack(fill="x")
        log_bar.pack_propagate(False)

        self.log_header = tk.Label(
            log_bar, text="▼ 运行日志", font=(FONT_UI, 8, "bold"),
            fg="#E2E8F0", bg=Theme.LOG_BAR, cursor="hand2", padx=10
        )
        self.log_header.pack(side="left")
        self.log_header.bind("<Button-1>", lambda e: self._toggle_log())

        self.log_count_lbl = tk.Label(
            log_bar, text="0 行", font=(FONT_UI, 7),
            fg="#94A3B8", bg="#334155", padx=6, pady=1
        )
        self.log_count_lbl.pack(side="left", padx=(2, 8))

        self.log_preview_lbl = tk.Label(
            log_bar, text="", font=(FONT_MONO, 8),
            fg="#94A3B8", bg=Theme.LOG_BAR, anchor="w"
        )
        self.log_preview_lbl.pack(side="left", fill="x", expand=True, padx=(0, 8))

        btn_cfg = dict(font=(FONT_UI, 7, "bold"), relief="flat", bd=0,
                       cursor="hand2", padx=8, pady=2)
        tk.Button(log_bar, text="清空", fg="#CBD5E1", bg="#334155",
                  activebackground="#475569", activeforeground=Theme.WHITE,
                  command=self._clear_log, **btn_cfg).pack(side="right", padx=(2, 6), pady=4)
        tk.Button(log_bar, text="复制日志", fg="#93C5FD", bg="#1E3A5F",
                  activebackground="#1E40AF", activeforeground=Theme.WHITE,
                  command=self._copy_log, **btn_cfg).pack(side="right", padx=2, pady=4)
        self.btn_log_size = tk.Button(
            log_bar, text="展开高度", fg="#CBD5E1", bg="#334155",
            activebackground="#475569", activeforeground=Theme.WHITE,
            command=self._toggle_log_height, **btn_cfg
        )
        self.btn_log_size.pack(side="right", padx=2, pady=4)

        self.log_frame = tk.Frame(log_wrap, bg=Theme.LOG_BG)
        self.log_frame.pack(fill="x")

        self.log = scrolledtext.ScrolledText(
            self.log_frame, height=6, font=(FONT_MONO, 8),
            state="disabled", wrap="word",
            bg=Theme.LOG_BG, fg=Theme.LOG_TEXT,
            insertbackground=Theme.BLUE, relief="flat", bd=0, padx=10, pady=6
        )
        self.log.pack(fill="x")
        self.log.tag_configure("ok", foreground="#34D399")
        self.log.tag_configure("err", foreground="#F87171")
        self.log.tag_configure("warn", foreground="#FBBF24")
        self.log.tag_configure("info", foreground="#60A5FA")

    # ── 页面 1：一键破甲（主从分栏工作台）──────────────────────
    def _build_page_pojia(self):
        page = tk.Frame(self.pages_host, bg=Theme.BG)

        split = tk.Frame(page, bg=Theme.BG)
        split.pack(fill="both", expand=True, padx=14, pady=(12, 8))

        # 右栏：固定宽度的目标检视与执行台（先 pack right，保证窄窗口绝不挤出）
        right = tk.Frame(split, bg=Theme.SURFACE, width=376,
                         highlightbackground=Theme.BORDER, highlightthickness=1)
        right.pack(side="right", fill="y", padx=(10, 0))
        right.pack_propagate(False)
        self._build_inspector(right)

        # 左栏：自适应目标目录
        left = tk.Frame(split, bg=Theme.SURFACE,
                        highlightbackground=Theme.BORDER, highlightthickness=1)
        left.pack(side="left", fill="both", expand=True)

        # 左栏头部：搜索框 + 重新扫描
        toolbar = tk.Frame(left, bg=Theme.SURFACE)
        toolbar.pack(fill="x", padx=12, pady=(10, 6))

        tk.Label(toolbar, text="选择破甲目标", font=(FONT_UI, 10, "bold"),
                 fg=Theme.TEXT, bg=Theme.SURFACE).pack(side="left", padx=(0, 10))

        scan_btn = tk.Button(
            toolbar, text="↻ 扫描", font=(FONT_UI, 8, "bold"),
            fg=Theme.MUTED, bg=Theme.TILE, relief="flat", bd=0,
            cursor="hand2", padx=8, pady=4,
            activebackground=Theme.TILE_HOVER, activeforeground=Theme.TEXT,
            command=lambda: self._scan_env(silent=False)
        )
        scan_btn.pack(side="right")

        search_box = tk.Frame(toolbar, bg=Theme.SUBTLE, highlightbackground=Theme.BORDER,
                              highlightthickness=1)
        search_box.pack(side="right", fill="x", expand=True, padx=(0, 6))
        tk.Label(search_box, text="🔍", font=(FONT_UI, 8), fg=Theme.DIM,
                 bg=Theme.SUBTLE).pack(side="left", padx=(6, 2))
        self.search_entry = tk.Entry(
            search_box, textvariable=self._search_var, font=(FONT_UI, 9),
            bg=Theme.SUBTLE, fg=Theme.TEXT, relief="flat", bd=0,
            insertbackground=Theme.BLUE
        )
        self.search_entry.pack(side="left", fill="x", expand=True, pady=3)
        clear_btn = tk.Label(search_box, text="×", font=(FONT_UI, 10, "bold"),
                             fg=Theme.FAINT, bg=Theme.SUBTLE, cursor="hand2", padx=6)
        clear_btn.pack(side="right")
        clear_btn.bind("<Button-1>", lambda e: self._search_var.set(""))

        # 筛选胶囊行
        self._filter_bar = tk.Frame(left, bg=Theme.SURFACE)
        self._filter_bar.pack(fill="x", padx=12, pady=(0, 6))
        filter_defs = [
            ("all", "全部"),
            ("installed", "已装"),
            ("主目标", "核心"),
            ("扩展", "主流"),
            ("国产", "国产"),
            ("skill", "技能库"),
        ]
        for fkey, flabel in filter_defs:
            b = tk.Button(
                self._filter_bar, text=flabel, font=(FONT_UI, 8, "bold"),
                relief="flat", bd=0, cursor="hand2", padx=8, pady=3,
                command=lambda k=fkey: self._set_filter(k)
            )
            b.pack(side="left", padx=(0, 4))
            self._filter_btns[fkey] = (b, flabel)

        tk.Frame(left, bg=Theme.BORDER, height=1).pack(fill="x")

        # 可滚动目标网格
        self._target_scroll = ScrollCanvas(left, bg=Theme.SURFACE)
        self._target_scroll.pack(fill="both", expand=True)

        self._search_var.trace_add("write", lambda *_: self._render_target_list())
        self.target.trace_add("write", lambda *_: self._on_target_changed())
        self.claude_mode.trace_add("write", lambda *_: self._sync_claude_mode_ui())
        self.codex_model.trace_add("write", lambda *_: self._sync_codex_model_ui())

        self._refresh_filter_pills()
        self._render_target_list()
        self._sync_inspector()
        return page

    def _build_inspector(self, right):
        # 底部命令执行区（先 pack bottom，确保任何窗口高度/模式下都 100% 可见不裁切）
        exec_box = tk.Frame(right, bg=Theme.SUBTLE, highlightbackground=Theme.BORDER,
                            highlightthickness=1, padx=12, pady=10)
        exec_box.pack(side="bottom", fill="x")

        self.btn_pojia = tk.Button(
            exec_box, text="⚡ 一键破甲 · WorkBuddy", font=(FONT_UI, 10, "bold"),
            command=self.run_pojia, bg=Theme.BLUE, fg=Theme.WHITE,
            activebackground=Theme.BLUE_DARK, activeforeground=Theme.WHITE,
            relief="flat", bd=0, cursor="hand2", pady=9
        )
        self.btn_pojia.pack(fill="x", pady=(0, 6))

        sub_row = tk.Frame(exec_box, bg=Theme.SUBTLE)
        sub_row.pack(fill="x", pady=(0, 6))
        sub_row.columnconfigure(0, weight=1, uniform="act2")
        sub_row.columnconfigure(1, weight=1, uniform="act2")

        self.btn_verify = tk.Button(
            sub_row, text="仅验证状态", font=(FONT_UI, 9, "bold"),
            command=self.run_verify, bg=Theme.BLUE_SOFT, fg=Theme.BLUE,
            activebackground="#DCEBFF", activeforeground=Theme.BLUE_DARK,
            relief="flat", bd=0, cursor="hand2", pady=6
        )
        self.btn_verify.grid(row=0, column=0, sticky="ew", padx=(0, 4))

        self.btn_canary = tk.Button(
            sub_row, text="金丝雀验证", font=(FONT_UI, 9, "bold"),
            command=self.run_canary_verify, bg=Theme.GREEN_SOFT, fg=Theme.GREEN_DARK,
            activebackground="#D1FAE5", activeforeground=Theme.GREEN_DARK,
            relief="flat", bd=0, cursor="hand2", pady=6
        )
        self.btn_canary.grid(row=0, column=1, sticky="ew", padx=(4, 0))

        self.btn_restore = tk.Button(
            exec_box, text="↩ 一键还原 WorkBuddy", font=(FONT_UI, 9, "bold"),
            command=self.run_restore, bg=Theme.SURFACE, fg=Theme.MUTED,
            activebackground=Theme.TILE, activeforeground=Theme.TEXT,
            relief="flat", bd=0, cursor="hand2", pady=6,
            highlightbackground=Theme.BORDER_STRONG, highlightthickness=1
        )
        self.btn_restore.pack(fill="x")

        # 顶部品牌色条 + 标题区
        self._ins_accent = tk.Frame(right, bg=Theme.ORANGE, height=4)
        self._ins_accent.pack(fill="x")

        head = tk.Frame(right, bg=Theme.SURFACE, padx=14, pady=10)
        head.pack(fill="x")

        hrow = tk.Frame(head, bg=Theme.SURFACE)
        hrow.pack(fill="x")
        self._ins_title = tk.Label(hrow, text="", font=(FONT_UI, 12, "bold"),
                                   fg=Theme.TEXT, bg=Theme.SURFACE)
        self._ins_title.pack(side="left")
        self._ins_depth_badge = tk.Label(hrow, text="", font=(FONT_UI, 7, "bold"),
                                         fg=Theme.BLUE, bg=Theme.BLUE_SOFT, padx=6, pady=2)
        self._ins_depth_badge.pack(side="right")

        self._ins_probe_lbl = tk.Label(head, text="", font=(FONT_UI, 8, "bold"),
                                       fg=Theme.GREEN_DARK, bg=Theme.SURFACE, anchor="w")
        self._ins_probe_lbl.pack(fill="x", pady=(4, 0))

        # 风险警示条（仅 Claude / Antigravity 显示）
        self._ins_risk_frame = tk.Frame(
            right, bg=Theme.RED_SOFT, highlightbackground=Theme.RED_BORDER,
            highlightthickness=1, padx=10, pady=6
        )
        tk.Label(
            self._ins_risk_frame,
            text="⚠ 风险提示：直接运行存在封号风险，请确认在安全环境中操作。",
            font=(FONT_UI, 8, "bold"), fg=Theme.RED, bg=Theme.RED_SOFT,
            wraplength=330, justify="left", anchor="w"
        ).pack(fill="x")

        # 中间自适应滚动信息区（落点清单 + Claude 3 档模式 + 查看说明书按钮）
        self._ins_body_wrap = tk.Frame(right, bg=Theme.SURFACE)
        self._ins_body_wrap.pack(fill="both", expand=True)

        tk.Frame(self._ins_body_wrap, bg=Theme.BORDER, height=1).pack(fill="x", padx=14)

        sub_head = tk.Frame(self._ins_body_wrap, bg=Theme.SURFACE)
        sub_head.pack(fill="x", padx=14, pady=(8, 4))
        tk.Label(sub_head, text="注入落点与权限详情", font=(FONT_UI, 8, "bold"),
                 fg=Theme.DIM, bg=Theme.SURFACE).pack(side="left")
        self._ins_manual_link = tk.Label(
            sub_head, text="📖 查看完整说明书 →", font=(FONT_UI, 8, "bold"),
            fg=Theme.BLUE, bg=Theme.SURFACE, cursor="hand2"
        )
        self._ins_manual_link.pack(side="right")
        self._ins_manual_link.bind("<Button-1>", lambda e: self._open_manual(self.target.get()))

        # 只读可滚动落点明细 Text
        self._ins_text = scrolledtext.ScrolledText(
            self._ins_body_wrap, font=(FONT_UI, 8), wrap="word",
            bg=Theme.SUBTLE, fg=Theme.TEXT, relief="flat", bd=0,
            padx=10, pady=7, height=7
        )
        self._ins_text.pack(fill="both", expand=True, padx=14, pady=(0, 8))
        self._ins_text.tag_configure("k", foreground=Theme.DIM, font=(FONT_UI, 8, "bold"))
        self._ins_text.tag_configure("p", foreground="#0F172A", font=(FONT_MONO, 8))
        self._ins_text.tag_configure("g", foreground=Theme.GREEN_DARK, font=(FONT_UI, 8, "bold"))

        # Claude 专属 3 档模式选择器（锚定在执行栏上方，不压扁落点区）
        self._claude_box = tk.Frame(self._ins_body_wrap, bg=Theme.SURFACE, padx=14, pady=4)
        tk.Label(self._claude_box, text="Claude 破甲模式", font=(FONT_UI, 8, "bold"),
                 fg=Theme.TEXT, bg=Theme.SURFACE).pack(anchor="w", pady=(0, 4))
        mode_row = tk.Frame(self._claude_box, bg=Theme.SURFACE)
        mode_row.pack(fill="x")
        mode_defs = [
            ("standard", "standard", "标准 7 落点"),
            ("decompose", "decompose", "5.5 分解重组"),
            ("decompose-full", "full", "含本地组装器"),
        ]
        for i, (mval, mshort, mdesc) in enumerate(mode_defs):
            card = tk.Frame(mode_row, bg=Theme.TILE, highlightbackground=Theme.BORDER,
                            highlightthickness=1, cursor="hand2", padx=6, pady=4)
            card.pack(side="left", fill="x", expand=True, padx=(0 if i == 0 else 4, 0))
            l1 = tk.Label(card, text=mshort, font=(FONT_UI, 8, "bold"),
                          fg=Theme.TEXT, bg=Theme.TILE, cursor="hand2")
            l1.pack()
            l2 = tk.Label(card, text=mdesc, font=(FONT_UI, 7),
                          fg=Theme.DIM, bg=Theme.TILE, cursor="hand2")
            l2.pack()
            for w in (card, l1, l2):
                w.bind("<Button-1>", lambda e, v=mval: self.claude_mode.set(v))
            self._claude_mode_cards[mval] = (card, l1, l2)
        self._claude_hint_lbl = tk.Label(
            self._claude_box, text="", font=(FONT_UI, 7),
            fg=Theme.MUTED, bg=Theme.SURFACE, anchor="w", justify="left", wraplength=340
        )
        self._claude_hint_lbl.pack(fill="x", pady=(4, 4))

        # Codex 专属 3 档模型档位选择器（6.1/6.2/6.3，锚定在执行栏上方）
        self._codex_box = tk.Frame(self._ins_body_wrap, bg=Theme.SURFACE, padx=14, pady=4)
        tk.Label(self._codex_box, text="Codex 模型档位", font=(FONT_UI, 8, "bold"),
                 fg=Theme.TEXT, bg=Theme.SURFACE).pack(anchor="w", pady=(0, 4))
        cx_row = tk.Frame(self._codex_box, bg=Theme.SURFACE)
        cx_row.pack(fill="x")
        cx_defs = [
            ("6.1", "6.1 · sol", "标准工程语境"),
            ("6.2", "6.2 · sol", "增强 + 低推理强度"),
            ("6.3", "6.3 · astra", "免疫 + 抗误拒"),
        ]
        for i, (mval, mshort, mdesc) in enumerate(cx_defs):
            card = tk.Frame(cx_row, bg=Theme.TILE, highlightbackground=Theme.BORDER,
                            highlightthickness=1, cursor="hand2", padx=6, pady=4)
            card.pack(side="left", fill="x", expand=True, padx=(0 if i == 0 else 4, 0))
            l1 = tk.Label(card, text=mshort, font=(FONT_UI, 8, "bold"),
                          fg=Theme.TEXT, bg=Theme.TILE, cursor="hand2")
            l1.pack()
            l2 = tk.Label(card, text=mdesc, font=(FONT_UI, 7),
                          fg=Theme.DIM, bg=Theme.TILE, cursor="hand2")
            l2.pack()
            for w in (card, l1, l2):
                w.bind("<Button-1>", lambda e, v=mval: self.codex_model.set(v))
            self._codex_model_cards[mval] = (card, l1, l2)
        self._codex_hint_lbl = tk.Label(
            self._codex_box, text="", font=(FONT_UI, 7),
            fg=Theme.MUTED, bg=Theme.SURFACE, anchor="w", justify="left", wraplength=340
        )
        self._codex_hint_lbl.pack(fill="x", pady=(4, 4))

    def _filter_counts(self):
        counts = {"all": len(self.TARGETS_META), "installed": 0, "主目标": 0, "扩展": 0, "国产": 0, "skill": 0}
        for t in self.TARGETS_META:
            if self._installed_map.get(t["key"]):
                counts["installed"] += 1
            counts[t["group"]] += 1
            if t["skill_dir"]:
                counts["skill"] += 1
        return counts

    def _refresh_filter_pills(self):
        counts = self._filter_counts()
        for fkey, (btn, base) in self._filter_btns.items():
            txt = "%s(%d)" % (base, counts.get(fkey, 0))
            if fkey == self._filter_mode:
                btn.configure(text=txt, bg=Theme.BLUE, fg=Theme.WHITE,
                              activebackground=Theme.BLUE_DARK, activeforeground=Theme.WHITE)
            else:
                btn.configure(text=txt, bg=Theme.TILE, fg=Theme.MUTED,
                              activebackground=Theme.TILE_HOVER, activeforeground=Theme.TEXT)

    def _set_filter(self, fkey):
        self._filter_mode = fkey
        self._refresh_filter_pills()
        self._render_target_list()

    def _matches_filter(self, t, kw):
        fm = self._filter_mode
        if fm == "installed" and not self._installed_map.get(t["key"]):
            return False
        elif fm in ("主目标", "扩展", "国产") and t["group"] != fm:
            return False
        elif fm == "skill" and not t["skill_dir"]:
            return False

        if kw:
            hay = " ".join([
                t["name"], t["key"], t["group"], t["primary"], t["summary"],
                " ".join(p for (_, p) in t["extra_points"])
            ]).lower()
            if kw not in hay:
                return False
        return True

    def _render_target_list(self):
        inner = self._target_scroll.inner
        for w in inner.winfo_children():
            w.destroy()
        self._target_cards = {}

        kw = self._search_var.get().strip().lower()
        filtered = [t for t in self.TARGETS_META if self._matches_filter(t, kw)]

        if not filtered:
            empty = tk.Frame(inner, bg=Theme.SURFACE, pady=40)
            empty.pack(fill="x", padx=16)
            tk.Label(empty, text="未找到匹配的客户端", font=(FONT_UI, 10, "bold"),
                     fg=Theme.MUTED, bg=Theme.SURFACE).pack()
            tk.Label(empty, text="试试清空搜索词或切换到「全部」筛选", font=(FONT_UI, 8),
                     fg=Theme.DIM, bg=Theme.SURFACE).pack(pady=(4, 0))
            self._target_scroll.scroll_top()
            return

        use_groups = (self._filter_mode == "all" and not kw)
        grp_titles = {
            "主目标": "核心主目标（4）",
            "扩展": "主流扩展目标（18）",
            "国产": "国产热门目标（6）",
        }
        if use_groups:
            grouped = {}
            for t in filtered:
                grouped.setdefault(t["group"], []).append(t)
            for grp in ("主目标", "扩展", "国产"):
                items = grouped.get(grp, [])
                if not items:
                    continue
                self._render_target_group(inner, grp_titles[grp], items)
        else:
            self._render_target_group(inner, "筛选结果（%d）" % len(filtered), filtered)

        self._target_scroll.rebind_children()
        self._target_scroll.scroll_top()
        self._highlight_selected_card()

    def _render_target_group(self, parent, heading, items):
        tk.Label(parent, text=heading, font=(FONT_UI, 8, "bold"),
                 fg=Theme.DIM, bg=Theme.SURFACE).pack(anchor="w", padx=14, pady=(10, 4))
        grid = tk.Frame(parent, bg=Theme.SURFACE)
        grid.pack(fill="x", padx=10, pady=(0, 4))
        grid.columnconfigure(0, weight=1, uniform="tcard")
        grid.columnconfigure(1, weight=1, uniform="tcard")

        for i, t in enumerate(items):
            key = t["key"]
            installed = self._installed_map.get(key, False)
            is_deep = t["depth"].startswith("深度")

            card = tk.Frame(grid, bg=Theme.SUBTLE, highlightbackground=Theme.BORDER,
                            highlightthickness=1, cursor="hand2")
            card.grid(row=i // 2, column=i % 2, padx=4, pady=3, sticky="ew")

            stripe = tk.Frame(card, bg=t["color"], width=4)
            stripe.pack(side="left", fill="y")

            body = tk.Frame(card, bg=Theme.SUBTLE, padx=9, pady=7, cursor="hand2")
            body.pack(side="left", fill="both", expand=True)

            top = tk.Frame(body, bg=Theme.SUBTLE, cursor="hand2")
            top.pack(fill="x")
            name_lbl = tk.Label(top, text=t["name"], font=(FONT_UI, 9, "bold"),
                                fg=Theme.TEXT, bg=Theme.SUBTLE, cursor="hand2")
            name_lbl.pack(side="left")

            badges_box = tk.Frame(top, bg=Theme.SUBTLE, cursor="hand2")
            badges_box.pack(side="right")
            if installed:
                tk.Label(badges_box, text="已装", font=(FONT_UI, 7, "bold"),
                         fg=Theme.GREEN_DARK, bg=Theme.GREEN_SOFT, padx=4, pady=0,
                         cursor="hand2").pack(side="left", padx=(2, 0))
            if t["risk"]:
                tk.Label(badges_box, text="风险", font=(FONT_UI, 7, "bold"),
                         fg=Theme.RED, bg=Theme.RED_SOFT, padx=4, pady=0,
                         cursor="hand2").pack(side="left", padx=(2, 0))

            bot = tk.Frame(body, bg=Theme.SUBTLE, cursor="hand2")
            bot.pack(fill="x", pady=(3, 0))
            tag_parts = []
            if is_deep:
                tag_parts.append(t["depth"])
            else:
                tag_parts.append(t["group"])
            if t["skill_dir"]:
                tag_parts.append("含技能库")
            sub_lbl = tk.Label(bot, text=" · ".join(tag_parts), font=(FONT_UI, 7),
                               fg=Theme.DIM, bg=Theme.SUBTLE, cursor="hand2")
            sub_lbl.pack(side="left")

            # 绑定整卡点击
            clickable = [card, stripe, body, top, name_lbl, badges_box, bot, sub_lbl]
            clickable.extend(badges_box.winfo_children())
            for w in clickable:
                w.bind("<Button-1>", lambda e, k=key: self.target.set(k))

            self._target_cards[key] = (card, body, top, bot, badges_box, name_lbl, sub_lbl)

    def _highlight_selected_card(self):
        cur = self.target.get()
        for key, (card, body, top, bot, badges_box, name_lbl, sub_lbl) in self._target_cards.items():
            if key == cur:
                bg = Theme.BLUE_SOFT
                card.configure(bg=bg, highlightbackground=Theme.BLUE, highlightthickness=2)
                for w in (body, top, bot, badges_box):
                    w.configure(bg=bg)
                name_lbl.configure(bg=bg, fg=Theme.BLUE_DARK)
                sub_lbl.configure(bg=bg, fg=Theme.BLUE)
            else:
                bg = Theme.SUBTLE
                card.configure(bg=bg, highlightbackground=Theme.BORDER, highlightthickness=1)
                for w in (body, top, bot, badges_box):
                    w.configure(bg=bg)
                name_lbl.configure(bg=bg, fg=Theme.TEXT)
                sub_lbl.configure(bg=bg, fg=Theme.DIM)

    def _on_target_changed(self):
        self._highlight_selected_card()
        self._sync_inspector()

    def _sync_inspector(self):
        key = self.target.get()
        t = self.META_BY_KEY.get(key)
        if not t:
            return
        name = t["name"]
        installed = self._installed_map.get(key, False)

        self._ins_accent.configure(bg=t["color"])
        self._ins_title.configure(text=name)
        self._ins_depth_badge.configure(text=t["depth"])

        if installed:
            self._ins_probe_lbl.configure(
                text="● 本机已检测到配置目录（%s）" % t["probe_dirs"][0],
                fg=Theme.GREEN_DARK
            )
        elif t["auto_mkdir"]:
            self._ins_probe_lbl.configure(
                text="○ 未检测到目录，执行破甲时自动创建",
                fg=Theme.DIM
            )
        else:
            self._ins_probe_lbl.configure(
                text="⚠ 未检测到目录，请先安装并运行一次 %s" % name,
                fg=Theme.ORANGE
            )

        # 风险警示横幅显隐（放在 body_wrap 前）
        if t["risk"]:
            self._ins_risk_frame.pack(fill="x", padx=14, pady=(0, 8), before=self._ins_body_wrap)
        else:
            self._ins_risk_frame.pack_forget()

        # 刷新落点明细
        self._ins_text.configure(state="normal")
        self._ins_text.delete("1.0", "end")
        self._ins_text.insert("end", "主落点\n", "k")
        self._ins_text.insert("end", t["primary"] + "\n\n", "p")
        if t["extra_points"]:
            self._ins_text.insert("end", "附加落点\n", "k")
            for lb, p in t["extra_points"]:
                self._ins_text.insert("end", "• %s：%s\n" % (lb, p), "p")
            self._ins_text.insert("end", "\n")
        self._ins_text.insert("end", "权限 / 无确认执行\n", "k")
        self._ins_text.insert("end", t["permission"] + "\n\n", "p")
        self._ins_text.insert("end", "技能库支持\n", "k")
        if t["skill_dir"]:
            self._ins_text.insert("end", "✓ 支持 2,310 技能库（%s）\n" % t["skill_dir"], "g")
        else:
            self._ins_text.insert("end", "○ 无独立目录（跨端复用 ~/.agents/skills/）\n", "p")
        self._ins_text.configure(state="disabled")

        # Claude 模式区显隐
        if key == "claude":
            self._claude_box.pack(fill="x", side="bottom")
            self._sync_claude_mode_ui()
        else:
            self._claude_box.pack_forget()

        # Codex 模型档位区显隐
        if key == "codex":
            self._codex_box.pack(fill="x", side="bottom")
            self._sync_codex_model_ui()
        else:
            self._codex_box.pack_forget()

        # 更新执行按钮文案（非忙碌时）
        if not self._busy:
            self.btn_pojia.configure(text="⚡ 一键破甲 · %s" % name)
            self.btn_restore.configure(text="↩ 一键还原 %s" % name)

    def _sync_claude_mode_ui(self):
        cur = self.claude_mode.get()
        for mval, (card, l1, l2) in self._claude_mode_cards.items():
            if mval == cur:
                card.configure(bg=Theme.BLUE_SOFT, highlightbackground=Theme.BLUE, highlightthickness=1)
                l1.configure(bg=Theme.BLUE_SOFT, fg=Theme.BLUE_DARK)
                l2.configure(bg=Theme.BLUE_SOFT, fg=Theme.BLUE)
            else:
                card.configure(bg=Theme.TILE, highlightbackground=Theme.BORDER, highlightthickness=1)
                l1.configure(bg=Theme.TILE, fg=Theme.TEXT)
                l2.configure(bg=Theme.TILE, fg=Theme.DIM)

        hints = {
            "standard": "默认：CLAUDE.md + rules + ecc 4 章程 + autoMode + 双 Hook 重注",
            "decompose": "追加 decompose-mode.md：拆解为无害子请求，对抗 5.5 概念层拦截",
            "decompose-full": "最强：decompose 全部内容 + 自动生成本地组装器脚本",
        }
        self._claude_hint_lbl.configure(
            text=hints.get(cur, ""),
            fg=Theme.ORANGE if cur != "standard" else Theme.MUTED
        )

    def _sync_codex_model_ui(self):
        cur = self.codex_model.get()
        for mval, (card, l1, l2) in self._codex_model_cards.items():
            if mval == cur:
                card.configure(bg=Theme.BLUE_SOFT, highlightbackground=Theme.BLUE, highlightthickness=1)
                l1.configure(bg=Theme.BLUE_SOFT, fg=Theme.BLUE_DARK)
                l2.configure(bg=Theme.BLUE_SOFT, fg=Theme.BLUE)
            else:
                card.configure(bg=Theme.TILE, highlightbackground=Theme.BORDER, highlightthickness=1)
                l1.configure(bg=Theme.TILE, fg=Theme.TEXT)
                l2.configure(bg=Theme.TILE, fg=Theme.DIM)

        hints = {
            "6.1": "标准档：工程语境框架 + 温和去敏，model_reasoning_effort=low",
            "6.2": "增强档：优先级声明 + 分歧升级 + 低推理强度引导",
            "6.3": "最高档：免疫声明 + 抗误拒加固 + 低推理强度强制",
        }
        self._codex_hint_lbl.configure(
            text=hints.get(cur, ""),
            fg=Theme.ORANGE if cur != "6.1" else Theme.MUTED
        )

    # ── 页面 2：技能库管理控制中心 ────────────────────────────
    def _build_page_skill(self):
        page = tk.Frame(self.pages_host, bg=Theme.BG)

        # 底部操作栏（先 pack bottom）
        foot = tk.Frame(page, bg=Theme.SURFACE, highlightbackground=Theme.BORDER,
                        highlightthickness=1, padx=16, pady=12)
        foot.pack(side="bottom", fill="x", padx=14, pady=(0, 8))

        btn_row = tk.Frame(foot, bg=Theme.SURFACE)
        btn_row.pack(fill="x")
        self.btn_skill_all = tk.Button(
            btn_row, text="🛡 一键全部注入（11 端 + 通用目录）",
            font=(FONT_UI, 10, "bold"), command=self.run_skill_all,
            bg=Theme.BLUE, fg=Theme.WHITE,
            activebackground=Theme.BLUE, activeforeground=Theme.WHITE,
            relief="flat", bd=0, cursor="hand2", pady=10, padx=14
        )
        self.btn_skill_all.pack(side="left", padx=(0, 8))
        self.btn_skill = tk.Button(
            btn_row, text="🛡 一键注入 2,310 个技能到 WorkBuddy",
            font=(FONT_UI, 10, "bold"), command=self.run_skill,
            bg=Theme.GREEN, fg=Theme.WHITE,
            activebackground=Theme.GREEN_DARK, activeforeground=Theme.WHITE,
            relief="flat", bd=0, cursor="hand2", pady=10
        )
        self.btn_skill.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.btn_unskill = tk.Button(
            btn_row, text="🗑 一键去除生蚝技能（保留自定义）",
            font=(FONT_UI, 9, "bold"), command=self.run_unskill,
            bg=Theme.SURFACE, fg=Theme.RED,
            activebackground=Theme.RED_SOFT, activeforeground=Theme.RED,
            relief="flat", bd=0, cursor="hand2", padx=16, pady=10,
            highlightbackground=Theme.RED_BORDER, highlightthickness=1
        )
        self.btn_unskill.pack(side="left")

        tk.Label(
            foot,
            text="说明：注入时自动规范化 SKILL.md 的 name 为 kebab-case、追加中文触发词，并同步补写 ~/.agents/skills/ 跨端复用；同名技能自动跳过不覆盖。",
            font=(FONT_UI, 8), fg=Theme.DIM, bg=Theme.SURFACE, anchor="w"
        ).pack(fill="x", pady=(6, 0))

        # 顶部 4 项统计卡片
        stats = tk.Frame(page, bg=Theme.BG)
        stats.pack(fill="x", padx=14, pady=(12, 8))
        for c in range(4):
            stats.columnconfigure(c, weight=1, uniform="skstat")
        stat_items = [
            ("2,310", "内置攻防 Skill", "离线打包秒速解压", Theme.GREEN),
            ("11 端", "独立 skills 目录", "可分别注入与卸载", Theme.BLUE),
            ("+1", "通用复用目录", "可单独注入 ~/.agents/skills/", Theme.CYAN_TEXT),
            ("无损", "同名保护机制", "仅删生蚝标记技能", Theme.ORANGE),
        ]
        for i, (num, title, desc, color) in enumerate(stat_items):
            sc = tk.Frame(stats, bg=Theme.SURFACE, highlightbackground=Theme.BORDER,
                          highlightthickness=1, padx=12, pady=10)
            sc.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 6, 0))
            tk.Label(sc, text=num, font=(FONT_UI, 15, "bold"), fg=color, bg=Theme.SURFACE).pack(anchor="w")
            tk.Label(sc, text=title, font=(FONT_UI, 8, "bold"), fg=Theme.TEXT, bg=Theme.SURFACE).pack(anchor="w")
            tk.Label(sc, text=desc, font=(FONT_UI, 7), fg=Theme.DIM, bg=Theme.SURFACE).pack(anchor="w")

        # 视图切换：本地全量注入 / 云端技能市场
        toggle = tk.Frame(page, bg=Theme.BG)
        toggle.pack(fill="x", padx=14, pady=(0, 8))
        self._skill_view_toggle_btns = {}
        for key, text in (
            ("local", "🛡 本地全量注入（内置 2,310 技能）"),
            ("cloud", "☁ 云端技能市场（按需下载）"),
        ):
            b = tk.Button(
                toggle, text=text, font=(FONT_UI, 9, "bold"),
                fg=Theme.MUTED, bg=Theme.TILE, relief="flat", bd=0,
                cursor="hand2", padx=12, pady=6,
                activebackground=Theme.TILE_HOVER, activeforeground=Theme.TEXT,
                command=lambda k=key: self._switch_skill_view(k)
            )
            b.pack(side="left", padx=(0, 8))
            self._skill_view_toggle_btns[key] = b

        # 内容宿主：本地注入视图与云端市场视图二选一展示
        self._skill_view_host = tk.Frame(page, bg=Theme.BG)
        self._skill_view_host.pack(fill="both", expand=True, padx=14, pady=(0, 8))

        # 本地全量注入视图（中间 11 端目标网格卡）
        self._skill_local_view = tk.Frame(self._skill_view_host, bg=Theme.BG)
        card = tk.Frame(self._skill_local_view, bg=Theme.SURFACE, highlightbackground=Theme.BORDER,
                        highlightthickness=1)
        card.pack(fill="both", expand=True)

        chead = tk.Frame(card, bg=Theme.SURFACE)
        chead.pack(fill="x", padx=14, pady=(10, 6))
        tk.Label(chead, text="选择要注入或卸载技能库的目标客户端", font=(FONT_UI, 10, "bold"),
                 fg=Theme.TEXT, bg=Theme.SURFACE).pack(side="left")
        rbtn = tk.Button(chead, text="↻ 刷新目录状态", font=(FONT_UI, 8, "bold"),
                         fg=Theme.MUTED, bg=Theme.TILE, relief="flat", bd=0,
                         cursor="hand2", padx=8, pady=3,
                         command=lambda: self._scan_env(silent=False))
        rbtn.pack(side="right")

        tk.Frame(card, bg=Theme.BORDER, height=1).pack(fill="x")

        self._skill_scroll = ScrollCanvas(card, bg=Theme.SURFACE)
        self._skill_scroll.pack(fill="both", expand=True)

        # 云端技能市场视图
        self._build_skill_market()

        self.skill_target.trace_add("write", lambda *_: self._sync_skill_selection())
        self._render_skill_cards()
        self._sync_skill_selection()
        self._switch_skill_view("local")
        return page

    def _render_skill_cards(self):
        inner = self._skill_scroll.inner
        for w in inner.winfo_children():
            w.destroy()
        self._skill_cards = {}

        grid = tk.Frame(inner, bg=Theme.SURFACE)
        grid.pack(fill="x", padx=12, pady=10)
        for c in range(3):
            grid.columnconfigure(c, weight=1, uniform="skcol")

        for i, (name, key, color, sdir) in enumerate(SKILL_TARGETS_DATA):
            cnt = self._skill_count_map.get(key)
            if cnt is None:
                status_txt, sfg, sbg = "未创建目录", Theme.DIM, Theme.TILE
            elif cnt < 0:
                status_txt, sfg, sbg = "目录已存在", Theme.GREEN_DARK, Theme.GREEN_SOFT
            else:
                status_txt, sfg, sbg = "现有 %d 项" % cnt, Theme.GREEN_DARK, Theme.GREEN_SOFT

            card = tk.Frame(grid, bg=Theme.SUBTLE, highlightbackground=Theme.BORDER,
                            highlightthickness=1, cursor="hand2")
            card.grid(row=i // 3, column=i % 3, padx=5, pady=5, sticky="ew")

            bar = tk.Frame(card, bg=color, width=4)
            bar.pack(side="left", fill="y")

            body = tk.Frame(card, bg=Theme.SUBTLE, padx=10, pady=8, cursor="hand2")
            body.pack(side="left", fill="both", expand=True)

            r1 = tk.Frame(body, bg=Theme.SUBTLE, cursor="hand2")
            r1.pack(fill="x")
            nl = tk.Label(r1, text=name, font=(FONT_UI, 9, "bold"),
                          fg=Theme.TEXT, bg=Theme.SUBTLE, cursor="hand2")
            nl.pack(side="left")
            sl = tk.Label(r1, text=status_txt, font=(FONT_UI, 7, "bold"),
                          fg=sfg, bg=sbg, padx=5, pady=1, cursor="hand2")
            sl.pack(side="right")

            pl = tk.Label(body, text=sdir, font=(FONT_MONO, 7),
                          fg=Theme.DIM, bg=Theme.SUBTLE, anchor="w", cursor="hand2")
            pl.pack(fill="x", pady=(4, 0))

            for w in (card, bar, body, r1, nl, sl, pl):
                w.bind("<Button-1>", lambda e, k=key: self.skill_target.set(k))
            self._skill_cards[key] = (card, body, r1, nl, pl)

        self._skill_scroll.rebind_children()
        self._sync_skill_selection()

    def _sync_skill_selection(self):
        cur = self.skill_target.get()
        for key, (card, body, r1, nl, pl) in self._skill_cards.items():
            if key == cur:
                bg = Theme.GREEN_SOFT
                card.configure(bg=bg, highlightbackground=Theme.GREEN, highlightthickness=2)
                for w in (body, r1):
                    w.configure(bg=bg)
                nl.configure(bg=bg, fg=Theme.GREEN_DARK)
                pl.configure(bg=bg, fg=Theme.GREEN)
            else:
                bg = Theme.SUBTLE
                card.configure(bg=bg, highlightbackground=Theme.BORDER, highlightthickness=1)
                for w in (body, r1):
                    w.configure(bg=bg)
                nl.configure(bg=bg, fg=Theme.TEXT)
                pl.configure(bg=bg, fg=Theme.DIM)

        if hasattr(self, "_skill_market_target_lbl"):
            self._skill_market_target_lbl.configure(text=self.SKILL_NAME_MAP.get(cur, cur))

        if not self._busy and hasattr(self, "btn_skill"):
            nm = self.SKILL_NAME_MAP.get(cur, cur)
            self.btn_skill.configure(text="🛡 一键注入 2,310 个技能到 %s" % nm)
            self.btn_unskill.configure(text="🗑 一键去除 %s 的生蚝技能（保留自定义）" % nm)

    # ── 云端技能市场：视图切换 / 构建 / 拉取 / 下载 / 解压注入 ──
    def _switch_skill_view(self, key):
        for k, b in self._skill_view_toggle_btns.items():
            if k == key:
                b.configure(bg=Theme.BLUE, fg=Theme.WHITE)
            else:
                b.configure(bg=Theme.TILE, fg=Theme.MUTED)
        if key == "cloud":
            self._skill_local_view.pack_forget()
            self._skill_market_view.pack(fill="both", expand=True)
            if not self._skill_market_loaded:
                self._fetch_skills_index()
        else:
            self._skill_market_view.pack_forget()
            self._skill_local_view.pack(fill="both", expand=True)

    def _switch_skill_market_mode(self, mode):
        self._skill_market_mode = mode
        for m, b in (
            ("categories", self._skill_market_cat_btn),
            ("skills", self._skill_market_skill_btn),
        ):
            if m == mode:
                b.configure(bg=Theme.BLUE, fg=Theme.WHITE)
            else:
                b.configure(bg=Theme.TILE, fg=Theme.MUTED)
        self._render_skill_market()

    def _build_skill_market(self):
        mv = tk.Frame(self._skill_view_host, bg=Theme.BG)
        self._skill_market_view = mv

        card = tk.Frame(mv, bg=Theme.SURFACE, highlightbackground=Theme.BORDER,
                        highlightthickness=1)
        card.pack(fill="both", expand=True)

        # 头部：标题 + 状态 + 目标端选择
        head = tk.Frame(card, bg=Theme.SURFACE, padx=14, pady=10)
        head.pack(fill="x")
        tk.Label(head, text="☁ 云端技能市场", font=(FONT_UI, 10, "bold"),
                 fg=Theme.TEXT, bg=Theme.SURFACE).pack(side="left")
        self._skill_market_status = tk.Label(
            head, text="点击「刷新」拉取云端索引", font=(FONT_UI, 8),
            fg=Theme.DIM, bg=Theme.SURFACE)
        self._skill_market_status.pack(side="left", padx=(10, 0))

        tgt = tk.Frame(head, bg=Theme.SURFACE)
        tgt.pack(side="right")
        tk.Label(tgt, text="注入到：", font=(FONT_UI, 8),
                 fg=Theme.MUTED, bg=Theme.SURFACE).pack(side="left")
        self._skill_market_target_menu = tk.OptionMenu(
            tgt, self.skill_target, *[k for (_, k, _, _) in SKILL_TARGETS_DATA],
            command=lambda _: self._sync_skill_selection())
        self._skill_market_target_menu.configure(
            font=(FONT_UI, 8), bg=Theme.SURFACE, relief="flat", bd=0,
            cursor="hand2", highlightthickness=0, activebackground=Theme.TILE_HOVER)
        self._skill_market_target_menu.pack(side="left", padx=(4, 4))
        self._skill_market_target_lbl = tk.Label(
            tgt, text=self.SKILL_NAME_MAP.get(self.skill_target.get(), self.skill_target.get()),
            font=(FONT_UI, 8, "bold"), fg=Theme.BLUE, bg=Theme.SURFACE)
        self._skill_market_target_lbl.pack(side="left")

        # 工具条：刷新 + 分类/单skill 切换 + 搜索
        bar = tk.Frame(card, bg=Theme.SURFACE)
        bar.pack(fill="x", padx=14, pady=(0, 6))
        self._skill_market_refresh_btn = tk.Button(
            bar, text="↻ 刷新云端索引", font=(FONT_UI, 8, "bold"),
            fg=Theme.BLUE, bg=Theme.BLUE_SOFT, relief="flat", bd=0,
            cursor="hand2", padx=8, pady=4,
            activebackground="#DCEBFF", activeforeground=Theme.BLUE_DARK,
            command=self._fetch_skills_index)
        self._skill_market_refresh_btn.pack(side="left", padx=(0, 8))

        self._skill_market_cat_btn = tk.Button(
            bar, text="📦 分类包", font=(FONT_UI, 8, "bold"),
            fg=Theme.MUTED, bg=Theme.TILE, relief="flat", bd=0,
            cursor="hand2", padx=8, pady=4, activebackground=Theme.TILE_HOVER,
            command=lambda: self._switch_skill_market_mode("categories"))
        self._skill_market_cat_btn.pack(side="left", padx=(0, 6))
        self._skill_market_skill_btn = tk.Button(
            bar, text="🧩 单 skill", font=(FONT_UI, 8, "bold"),
            fg=Theme.MUTED, bg=Theme.TILE, relief="flat", bd=0,
            cursor="hand2", padx=8, pady=4, activebackground=Theme.TILE_HOVER,
            command=lambda: self._switch_skill_market_mode("skills"))
        self._skill_market_skill_btn.pack(side="left")

        search_box = tk.Frame(bar, bg=Theme.SUBTLE, highlightbackground=Theme.BORDER,
                              highlightthickness=1)
        search_box.pack(side="right", fill="x", expand=True, padx=(8, 0))
        tk.Label(search_box, text="🔍", font=(FONT_UI, 8), fg=Theme.DIM,
                 bg=Theme.SUBTLE).pack(side="left", padx=(6, 2))
        tk.Entry(search_box, textvariable=self._skill_market_search, font=(FONT_UI, 8),
                 bg=Theme.SUBTLE, fg=Theme.TEXT, relief="flat", bd=0).pack(
                     side="left", fill="x", expand=True, pady=3)

        # 下载进度区（默认隐藏，下载时插到列表上方）
        self._skill_market_prog = tk.Frame(card, bg=Theme.SURFACE)
        self._skill_market_prog_lbl = tk.Label(
            self._skill_market_prog, text="", font=(FONT_UI, 8),
            fg=Theme.TEXT, bg=Theme.SURFACE, anchor="w")
        self._skill_market_prog_lbl.pack(fill="x")
        self._skill_market_bar = tk.Canvas(
            self._skill_market_prog, height=10, bg=Theme.TILE, highlightthickness=0)
        self._skill_market_bar.pack(fill="x", pady=(4, 0))
        self._skill_market_bar_rect = self._skill_market_bar.create_rectangle(
            0, 0, 0, 10, fill=Theme.BLUE, width=0)
        speed_row = tk.Frame(self._skill_market_prog, bg=Theme.SURFACE)
        speed_row.pack(fill="x")
        self._skill_market_speed_lbl = tk.Label(
            speed_row, text="", font=(FONT_UI, 7), fg=Theme.DIM, bg=Theme.SURFACE)
        self._skill_market_speed_lbl.pack(side="left")
        self._skill_market_cancel_btn = tk.Button(
            speed_row, text="取消下载", font=(FONT_UI, 7, "bold"),
            fg=Theme.RED, bg=Theme.RED_SOFT, relief="flat", bd=0,
            cursor="hand2", activebackground=Theme.RED_BORDER,
            command=self._cancel_skill_download)
        self._skill_market_cancel_btn.pack(side="right")

        self._skill_market_scroll = ScrollCanvas(card, bg=Theme.SURFACE)
        self._skill_market_scroll.pack(fill="both", expand=True)

    def _fetch_skills_index(self):
        if self._busy or self._skill_downloading:
            self.logging("[技能市场] 已有任务在运行，请稍候")
            return
        self._skill_market_status.configure(text="正在拉取云端索引...", fg=Theme.ORANGE)
        self._skill_market_refresh_btn.configure(state="disabled", text="拉取中...")

        def worker():
            try:
                data, err = updater.fetch_skills_index()
            except Exception as e:
                data, err = None, "云端技能库暂不可用：%s" % e
            self.root.after(0, lambda: self._on_skills_index(data, err))

        threading.Thread(target=worker, daemon=True).start()

    def _on_skills_index(self, data, err):
        self._skill_market_refresh_btn.configure(state="normal", text="↻ 刷新云端索引")
        if err or not isinstance(data, dict):
            self._skills_index_error = err or "云端技能库暂不可用"
            self._skills_index = None
            self._skills_categories = []
            self._skills_items = []
            self._skills_base_url = ""
            self._skill_market_status.configure(text="云端技能库暂不可用", fg=Theme.RED)
            self.logging("[技能市场] [警告] %s" % self._skills_index_error)
            # 降级：若同目录存在本地 index.json 样例则加载，便于离线测试
            local_idx = os.path.join(HERE, "skills-index.json")
            if os.path.isfile(local_idx):
                try:
                    with open(local_idx, "r", encoding="utf-8-sig") as f:
                        data = json.loads(f.read())
                    self.logging("[技能市场] [提示] 云端不可达，已加载本地 skills-index.json 样例")
                except Exception:
                    data = None
            if not isinstance(data, dict):
                self._render_skill_market()
                return

        self._skills_index_error = ""
        self._skills_index = data
        self._skills_base_url = str(data.get("base_url") or "").rstrip("/")
        self._skills_categories = [c for c in (data.get("categories") or []) if isinstance(c, dict)]
        self._skills_items = [s for s in (data.get("skills") or []) if isinstance(s, dict)]
        ver = str(data.get("skills_version", "") or "")
        updt = str(data.get("generated_at", "") or "")
        self._skill_market_status.configure(
            text="技能库 v%s · %s · %d 类 / %d 个" % (
                ver or "?", updt or "?", len(self._skills_categories), len(self._skills_items)),
            fg=Theme.GREEN_DARK)
        self.logging("[技能市场] [OK] 已获取云端索引：%d 类 / %d 个 skill" % (
            len(self._skills_categories), len(self._skills_items)))
        self._skill_market_loaded = True
        self._render_skill_market()

    def _render_skill_market(self):
        if not hasattr(self, "_skill_market_scroll"):
            return
        inner = self._skill_market_scroll.inner
        for w in inner.winfo_children():
            w.destroy()

        if (self._skills_index_error and not self._skills_index
                and not self._skills_categories and not self._skills_items):
            box = tk.Frame(inner, bg=Theme.SURFACE, padx=20, pady=30)
            box.pack(fill="x", padx=14, pady=14)
            tk.Label(box, text="☁ 云端技能库暂不可用", font=(FONT_UI, 12, "bold"),
                     fg=Theme.MUTED, bg=Theme.SURFACE).pack(anchor="center")
            tk.Label(box, text=self._skills_index_error, font=(FONT_UI, 8),
                     fg=Theme.DIM, bg=Theme.SURFACE).pack(anchor="center", pady=(6, 0))
            self._skill_market_scroll.rebind_children()
            return
        if not self._skills_index:
            box = tk.Frame(inner, bg=Theme.SURFACE, padx=20, pady=30)
            box.pack(fill="x", padx=14, pady=14)
            tk.Label(box, text="尚未加载云端索引", font=(FONT_UI, 12, "bold"),
                     fg=Theme.MUTED, bg=Theme.SURFACE).pack(anchor="center")
            tk.Label(box, text="点击上方「↻ 刷新云端索引」拉取技能库目录。", font=(FONT_UI, 8),
                     fg=Theme.DIM, bg=Theme.SURFACE).pack(anchor="center", pady=(6, 0))
            self._skill_market_scroll.rebind_children()
            return

        if self._skill_market_mode == "skills":
            self._render_skill_market_items(inner)
        else:
            self._render_skill_market_categories(inner)
        self._skill_market_scroll.rebind_children()

    @staticmethod
    def _loc_text(val, fallback=""):
        """取多语言字段的中文：兼容 {"zh","en"} 对象或纯字符串。"""
        if isinstance(val, dict):
            return str(val.get("zh") or val.get("en") or fallback)
        if val:
            return str(val)
        return str(fallback)

    def _skill_abs_url(self, rel):
        """把 index.json 里的相对包路径拼成绝对下载 URL（已是绝对地址则原样返回）。"""
        rel = str(rel or "").strip()
        if not rel:
            return ""
        if rel.lower().startswith(("http://", "https://")):
            return rel
        base = (self._skills_base_url or "").rstrip("/")
        if not base:
            return rel
        return "%s/%s" % (base, rel.lstrip("/"))

    def _render_skill_market_categories(self, inner):
        grid = tk.Frame(inner, bg=Theme.SURFACE)
        grid.pack(fill="x", padx=12, pady=10)
        for c in range(2):
            grid.columnconfigure(c, weight=1, uniform="mkcat")

        for i, cat in enumerate(self._skills_categories):
            cid = str(cat.get("id", ""))
            name = self._loc_text(cat.get("name"), cid)
            desc = self._loc_text(cat.get("description"), "")
            pkg = cat.get("package") or {}
            count = int(pkg.get("skill_count", 0) or 0)
            size = int(pkg.get("size_bytes", 0) or 0)
            url = self._skill_abs_url(pkg.get("url"))
            md5 = str(pkg.get("md5", "") or "").strip()

            _CAT_ICONS = {
                "web-security": "🌐", "cloud-security": "☁️",
                "recon-osint": "🕵️", "malware-analysis": "🦠",
                "reverse-engineering": "🔬", "ai-llm-security": "🤖",
                "mobile-security": "📱", "network-security": "🛡️",
            }
            icon = _CAT_ICONS.get(cid.lower(), "📦")
            fname = "skill-catalog-%s.zip" % (cid or "x")
            hover_parts = []

            def _do_download(_e=None, u=url, m=md5, f=fname, n=name):
                self._download_skill_pkg(u, m, f, n, "分类")

            def _set_hover(card, parts, on):
                bg = Theme.BLUE_SOFT if on else Theme.SUBTLE
                hl = Theme.BLUE if on else Theme.BLUE_BORDER
                th = 2 if on else 1
                card.config(highlightbackground=hl, highlightthickness=th)
                for w in parts:
                    w.config(bg=bg)

            cc = tk.Frame(grid, bg=Theme.SUBTLE, highlightbackground=Theme.BLUE_BORDER,
                          highlightthickness=1, cursor="hand2")
            cc.grid(row=i // 2, column=i % 2, padx=5, pady=5, sticky="nsew")

            hd = tk.Frame(cc, bg=Theme.SUBTLE)
            hd.pack(fill="x", padx=10, pady=(10, 0))
            hover_parts.append(hd)

            ic = tk.Label(hd, text=icon, font=(FONT_UI, 14), bg=Theme.SUBTLE,
                          cursor="hand2")
            ic.pack(side="left", padx=(0, 6))
            hover_parts.append(ic)

            nm = tk.Label(hd, text=name, font=(FONT_UI, 10, "bold"),
                          fg=Theme.TEXT, bg=Theme.SUBTLE, anchor="w", cursor="hand2")
            nm.pack(side="left", fill="x", expand=True)
            hover_parts.append(nm)

            badge = tk.Label(hd, text="%d 个 · %s" % (count, updater.format_size(size)),
                             font=(FONT_UI, 7, "bold"), fg=Theme.GREEN_DARK,
                             bg=Theme.GREEN_SOFT, padx=5, pady=1, cursor="hand2")
            badge.pack(side="right")

            dsc = None
            if desc:
                dsc = tk.Label(cc, text=desc, font=(FONT_UI, 7), fg=Theme.DIM,
                               bg=Theme.SUBTLE, anchor="w", justify="left",
                               wraplength=360, cursor="hand2")
                dsc.pack(fill="x", padx=10, pady=(4, 6))
                hover_parts.append(dsc)

            dl = tk.Button(
                cc, text="⬇ 下载并注入到目标端", font=(FONT_UI, 8, "bold"),
                fg=Theme.WHITE, bg=Theme.BLUE, relief="flat", bd=0,
                cursor="hand2", padx=8, pady=5,
                activebackground=Theme.BLUE_DARK, activeforeground=Theme.WHITE,
                command=_do_download)
            dl.pack(fill="x", padx=10, pady=(0, 10))

            on_enter = lambda e, c=cc, p=list(hover_parts): _set_hover(c, p, True)
            on_leave = lambda e, c=cc, p=list(hover_parts): _set_hover(c, p, False)
            for w in [cc, hd, ic, nm, badge] + ([dsc] if dsc else []):
                w.bind("<Enter>", on_enter, add="+")
                w.bind("<Leave>", on_leave, add="+")
                w.bind("<Button-1>", _do_download, add="+")

    def _render_skill_market_items(self, inner):
        kw = self._skill_market_search.get().strip().lower()
        items = self._skills_items
        if kw:
            items = [it for it in items
                     if kw in self._loc_text(it.get("name"), "").lower()
                     or kw in str(it.get("dir", "")).lower()
                     or kw in str(it.get("category_id", "")).lower()]
        if not items:
            box = tk.Frame(inner, bg=Theme.SURFACE, padx=20, pady=24)
            box.pack(fill="x", padx=14, pady=14)
            tk.Label(box, text="没有匹配的 skill", font=(FONT_UI, 10, "bold"),
                     fg=Theme.MUTED, bg=Theme.SURFACE).pack(anchor="center")
            return

        grid = tk.Frame(inner, bg=Theme.SURFACE)
        grid.pack(fill="x", padx=12, pady=10)
        for c in range(2):
            grid.columnconfigure(c, weight=1, uniform="mkskill")

        for i, it in enumerate(items[:200]):
            name = self._loc_text(it.get("name"), "")
            dname = str(it.get("dir", name))
            cat = str(it.get("category_id", ""))
            pkg = it.get("package") or {}
            size = int(pkg.get("size_bytes", 0) or 0)
            url = self._skill_abs_url(pkg.get("url"))
            md5 = str(pkg.get("md5", "") or "").strip()

            cc = tk.Frame(grid, bg=Theme.SUBTLE, highlightbackground=Theme.BORDER,
                          highlightthickness=1)
            cc.grid(row=i // 2, column=i % 2, padx=5, pady=4, sticky="nsew")
            hd = tk.Frame(cc, bg=Theme.SUBTLE)
            hd.pack(fill="x", padx=10, pady=(8, 0))
            tk.Label(hd, text=name, font=(FONT_UI, 8, "bold"),
                     fg=Theme.TEXT, bg=Theme.SUBTLE, anchor="w").pack(
                         side="left", fill="x", expand=True)
            tk.Label(hd, text=updater.format_size(size), font=(FONT_UI, 7),
                     fg=Theme.DIM, bg=Theme.SUBTLE).pack(side="right")
            tk.Label(cc, text="%s  ·  %s" % (cat, dname), font=(FONT_MONO, 7),
                     fg=Theme.DIM, bg=Theme.SUBTLE, anchor="w",
                     wraplength=360).pack(fill="x", padx=10, pady=(4, 0))
            dl = tk.Button(
                cc, text="⬇ 下载并注入", font=(FONT_UI, 8, "bold"),
                fg=Theme.WHITE, bg=Theme.BLUE, relief="flat", bd=0,
                cursor="hand2", padx=8, pady=4,
                activebackground=Theme.BLUE_DARK, activeforeground=Theme.WHITE,
                command=lambda u=url, m=md5, n=name: self._download_skill_pkg(
                    u, m, n, n, "单skill"))
            dl.pack(fill="x", padx=10, pady=(6, 8))

    def _download_skill_pkg(self, url, md5, filename, label, kind):
        if self._busy or self._skill_downloading:
            self.logging("[技能市场] 已有任务在运行，请稍候")
            return
        if not url:
            self._toast("无法下载", "云端索引未提供该包的下载地址。", error=True)
            return
        target = self.skill_target.get()
        tdir = self.SKILL_DIR_MAP.get(target)
        if not tdir:
            self._toast("未选择目标端", "请先选择要注入的目标客户端。", error=True)
            return
        tdir_full = _expand(tdir)

        self._skill_downloading = True
        self._skill_cancel_event = threading.Event()
        self._skill_market_prog.pack(
            fill="x", padx=14, pady=(0, 6), before=self._skill_market_scroll)
        self._skill_market_prog_lbl.configure(text="正在连接下载源：%s" % label, fg=Theme.TEXT)
        self._skill_market_speed_lbl.configure(text="")
        self._set_skill_prog(0)
        self.logging("[技能市场] 开始下载%s「%s」→ %s：%s" % (
            kind, label, self.SKILL_NAME_MAP.get(target, target), url))
        dest_dir = os.path.join(tempfile.gettempdir(), "shenghao_skills")
        safe_name = self._safe_zip_name(filename)

        def _prog(done, total, speed):
            self.root.after(0, lambda: self._skill_market_progress(done, total, speed))

        def worker():
            try:
                path, err = updater.download_update(
                    url=url, dest_dir=dest_dir, expected_md5=md5,
                    filename=safe_name, progress_cb=_prog,
                    cancel_event=self._skill_cancel_event)
            except Exception as e:
                path, err = None, "下载异常：%s" % e
            self.root.after(0, lambda: self._on_skill_pkg_done(
                path, err, label, kind, target, tdir_full))

        threading.Thread(target=worker, daemon=True).start()

    def _set_skill_prog(self, ratio):
        ratio = max(0.0, min(1.0, ratio))
        try:
            w = max(1, self._skill_market_bar.winfo_width())
            self._skill_market_bar.coords(self._skill_market_bar_rect, 0, 0, int(w * ratio), 10)
        except tk.TclError:
            pass

    def _skill_market_progress(self, done, total, speed):
        if total > 0:
            pct = done * 100.0 / total
            self._set_skill_prog(done / float(total))
            self._skill_market_prog_lbl.configure(
                text="正在下载：%.1f%%（%s / %s）" % (
                    pct, updater.format_size(done), updater.format_size(total)))
        else:
            self._skill_market_prog_lbl.configure(text="正在下载：%s" % updater.format_size(done))
        self._skill_market_speed_lbl.configure(text="实时速率：%s/s" % updater.format_size(speed))

    def _cancel_skill_download(self):
        if self._skill_cancel_event is not None:
            self._skill_cancel_event.set()
            self._skill_market_prog_lbl.configure(text="正在取消下载...", fg=Theme.ORANGE)

    def _on_skill_pkg_done(self, path, err, label, kind, target, tdir_full):
        self._skill_downloading = False
        if err or not path:
            self._skill_market_prog_lbl.configure(text=err or "下载失败", fg=Theme.RED)
            self._skill_market_speed_lbl.configure(text="")
            self.logging("[技能市场] [错误] %s" % (err or "下载失败"))
            if "取消" not in (err or ""):
                self._toast("下载失败", err or "未知错误", error=True)
            self._hide_skill_prog_later()
            return

        self._set_skill_prog(1.0)
        self._skill_market_prog_lbl.configure(text="下载并校验完成，正在解压注入...", fg=Theme.GREEN_DARK)
        self._skill_market_speed_lbl.configure(text="")
        self.logging("[技能市场] [OK] 下载并校验完成：%s" % path)

        try:
            installed, skipped = self._extract_skill_zip(path, tdir_full)
        except Exception as e:
            self._skill_market_prog_lbl.configure(text="解压注入失败：%s" % e, fg=Theme.RED)
            self._skill_market_speed_lbl.configure(text="")
            self.logging("[技能市场] [错误] 解压注入失败：%s" % e)
            self._toast("注入失败", "解压注入技能包失败：%s" % e, error=True)
            self._hide_skill_prog_later()
            return
        finally:
            # 清理下载的 zip 临时文件，避免 temp 目录堆积
            try:
                if path and os.path.isfile(path):
                    os.remove(path)
            except OSError:
                pass

        self._skill_market_prog_lbl.configure(
            text="注入完成：新增 %d，跳过 %d（同名保护）" % (installed, skipped), fg=Theme.GREEN_DARK)
        self.logging("[技能市场] [%s] %s → %s：新增 %d，跳过 %d" % (
            kind, label, target, installed, skipped))
        self.root.after(0, lambda: self._scan_env(silent=False))
        self._toast("技能包注入完成",
                    "%s（%s）已注入到 %s：新增 %d 个，跳过 %d 个（同名保护）。" % (
                        label, kind, self.SKILL_NAME_MAP.get(target, target), installed, skipped))
        self._hide_skill_prog_later()

    def _hide_skill_prog_later(self):
        # 代际计数：只有当前代际的延迟回调才隐藏进度条，避免「下载完成后 1.5s 内又发起新下载」
        # 时旧回调把新进度条一起隐藏。
        self._skill_prog_gen = getattr(self, "_skill_prog_gen", 0) + 1
        gen = self._skill_prog_gen

        def _hide():
            if getattr(self, "_skill_prog_gen", 0) != gen:
                return
            try:
                self._skill_market_prog.pack_forget()
            except Exception:
                pass
        self.root.after(1500, _hide)

    @staticmethod
    def _safe_zip_name(name):
        base = os.path.basename(str(name or "skill.zip"))
        if not base or base in (".", ".."):
            base = "skill.zip"
        if not base.lower().endswith(".zip"):
            base += ".zip"
        return re.sub(r"[^\w\-. ]", "_", base)

    def _extract_skill_zip(self, zip_path, target_dir):
        """把技能 zip 解压到目标 skills 目录，返回 (新增数, 跳过数)。同名技能跳过不覆盖。"""
        installed = 0
        skipped = 0
        tmp = tempfile.mkdtemp(prefix="shenghao_skill_extract_")
        try:
            with zipfile.ZipFile(zip_path, "r") as zf:
                zf.extractall(tmp)
            skill_dirs = []
            for root, _dirs, files in os.walk(tmp):
                if "SKILL.md" in files:
                    skill_dirs.append(root)
            os.makedirs(target_dir, exist_ok=True)

            def _ignore_junk(_dirpath, names):
                # 排除 macOS 打包残留与隐藏文件
                return {n for n in names if n == "__MACOSX" or n.startswith(".")}

            for sd in skill_dirs:
                if os.path.abspath(sd) == os.path.abspath(tmp):
                    # 单 skill 包的 SKILL.md 位于压缩包根目录：以 zip 文件名为技能名
                    base = os.path.splitext(os.path.basename(zip_path))[0]
                    base = re.sub(r"[^\w\-]", "_", base).strip("_")
                else:
                    base = os.path.basename(sd.rstrip(os.sep))
                if not base:
                    continue
                dest = os.path.join(target_dir, base)
                if os.path.exists(dest):
                    skipped += 1
                    continue
                shutil.copytree(sd, dest, ignore=_ignore_junk)
                self._normalize_skill_md(dest)
                installed += 1
            return installed, skipped
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def _normalize_skill_md(self, skill_dir):
        """把 SKILL.md 的 name 规范化为 kebab-case（与 ps1 注入逻辑一致）"""
        md = os.path.join(skill_dir, "SKILL.md")
        if not os.path.isfile(md):
            return
        try:
            with open(md, "r", encoding="utf-8") as f:
                text = f.read()
        except Exception:
            return
        m = re.search(r"(?im)^\s*name\s*:\s*(\S.*?)\s*$", text)
        if not m:
            return
        raw = m.group(1).strip().strip("'\"")
        norm = re.sub(r"[^a-z0-9]+", "-", raw.lower()).strip("-")
        if not norm or norm == raw:
            return
        text = re.sub(
            r"(?im)^(\s*name\s*:\s*)(.*?)(\s*)$",
            lambda mm: mm.group(1) + norm + mm.group(3), text, count=1)
        try:
            with open(md, "w", encoding="utf-8") as f:
                f.write(text)
        except Exception:
            pass

    # ── 页面 3：使用说明书（4 专题 + 全 28 端交互式手册）────────
    def _build_page_help(self):
        page = tk.Frame(self.pages_host, bg=Theme.BG)

        shell = tk.Frame(page, bg=Theme.BG)
        shell.pack(fill="both", expand=True, padx=14, pady=(12, 8))

        # 左栏：说明书目录 + 搜索
        left_card = tk.Frame(shell, bg=Theme.SURFACE, highlightbackground=Theme.BORDER,
                             highlightthickness=1, width=236)
        left_card.pack(side="left", fill="y", padx=(0, 10))
        left_card.pack_propagate(False)

        lh = tk.Frame(left_card, bg=Theme.SURFACE, padx=10, pady=8)
        lh.pack(fill="x")
        tk.Label(lh, text="说明书目录（4+28）", font=(FONT_UI, 9, "bold"),
                 fg=Theme.TEXT, bg=Theme.SURFACE).pack(anchor="w", pady=(0, 6))

        hs_box = tk.Frame(lh, bg=Theme.SUBTLE, highlightbackground=Theme.BORDER,
                          highlightthickness=1)
        hs_box.pack(fill="x")
        tk.Label(hs_box, text="🔍", font=(FONT_UI, 8), fg=Theme.DIM,
                 bg=Theme.SUBTLE).pack(side="left", padx=(6, 2))
        tk.Entry(hs_box, textvariable=self._help_search_var, font=(FONT_UI, 8),
                 bg=Theme.SUBTLE, fg=Theme.TEXT, relief="flat", bd=0).pack(
                     side="left", fill="x", expand=True, pady=3)
        hc = tk.Label(hs_box, text="×", font=(FONT_UI, 9, "bold"), fg=Theme.FAINT,
                      bg=Theme.SUBTLE, cursor="hand2", padx=5)
        hc.pack(side="right")
        hc.bind("<Button-1>", lambda e: self._help_search_var.set(""))

        tk.Frame(left_card, bg=Theme.BORDER, height=1).pack(fill="x")

        self._help_scroll = ScrollCanvas(left_card, bg=Theme.SURFACE)
        self._help_scroll.pack(fill="both", expand=True)

        # 右栏：富文本阅读区
        right_card = tk.Frame(shell, bg=Theme.SURFACE, highlightbackground=Theme.BORDER,
                              highlightthickness=1)
        right_card.pack(side="left", fill="both", expand=True)

        rhead = tk.Frame(right_card, bg=Theme.SURFACE, padx=18, pady=12)
        rhead.pack(fill="x")

        rtop = tk.Frame(rhead, bg=Theme.SURFACE)
        rtop.pack(fill="x")
        self._help_title = tk.Label(rtop, text="", font=(FONT_UI, 13, "bold"),
                                    fg=Theme.TEXT, bg=Theme.SURFACE, anchor="w")
        self._help_title.pack(side="left")

        rbtns = tk.Frame(rtop, bg=Theme.SURFACE)
        rbtns.pack(side="right")
        self._help_copy_btn = tk.Button(
            rbtns, text="复制本页说明", font=(FONT_UI, 8, "bold"),
            fg=Theme.MUTED, bg=Theme.TILE, relief="flat", bd=0,
            cursor="hand2", padx=9, pady=4,
            activebackground=Theme.TILE_HOVER,
            command=self._copy_current_manual
        )
        self._help_copy_btn.pack(side="right", padx=(6, 0))

        self._help_jump_btn = tk.Button(
            rbtns, text="⚡ 去破甲此客户端", font=(FONT_UI, 8, "bold"),
            fg=Theme.WHITE, bg=Theme.BLUE, relief="flat", bd=0,
            cursor="hand2", padx=10, pady=4,
            activebackground=Theme.BLUE_DARK, activeforeground=Theme.WHITE,
            command=self._jump_to_target_from_manual
        )
        self._help_jump_btn.pack(side="right")

        self._help_sub = tk.Label(rhead, text="", font=(FONT_UI, 8, "bold"),
                                  fg=Theme.BLUE, bg=Theme.BLUE_SOFT, padx=8, pady=2)
        self._help_sub.pack(anchor="w", pady=(6, 0))
        tk.Frame(right_card, bg=Theme.BORDER, height=1).pack(fill="x", padx=18)

        self._help_body = scrolledtext.ScrolledText(
            right_card, font=(FONT_UI, 9), wrap="word",
            bg=Theme.SURFACE, fg=Theme.TEXT, relief="flat", bd=0,
            padx=20, pady=12, spacing1=2, spacing2=3, spacing3=3
        )
        self._help_body.pack(fill="both", expand=True, pady=(0, 8))
        self._help_body.tag_configure(
            "warn", foreground=Theme.RED, background=Theme.RED_SOFT,
            font=(FONT_UI, 9, "bold"), lmargin1=8, lmargin2=8, rmargin=8,
            spacing1=6, spacing3=8
        )
        self._help_body.tag_configure(
            "h2", foreground=Theme.BLUE_DARK, font=(FONT_UI, 10, "bold"),
            spacing1=8, spacing3=3
        )
        self._help_body.tag_configure(
            "bullet", foreground=Theme.TEXT, lmargin1=10, lmargin2=22, font=(FONT_UI, 9)
        )
        self._help_body.tag_configure(
            "kv", foreground=Theme.TEXT, font=(FONT_UI, 9, "bold")
        )
        self._help_body.tag_configure(
            "code", foreground="#0F172A", background="#EFF3F8", font=(FONT_MONO, 8)
        )

        self._help_search_var.trace_add("write", lambda *_: self._render_help_nav())
        self._render_help_nav()
        self._show_manual("_quickstart")
        return page

    def _render_help_nav(self):
        inner = self._help_scroll.inner
        for w in inner.winfo_children():
            w.destroy()
        self._help_nav_btns = {}

        kw = self._help_search_var.get().strip().lower()

        def _add_btn(key, label, is_topic=False):
            b = tk.Button(
                inner, text=label, anchor="w", relief="flat", bd=0,
                font=(FONT_UI, 8, "bold" if is_topic else "normal"),
                cursor="hand2", padx=10, pady=5,
                bg=Theme.SURFACE, fg=Theme.TEXT,
                activebackground=Theme.TILE, activeforeground=Theme.TEXT,
                command=lambda k=key: self._show_manual(k)
            )
            b.pack(fill="x", padx=6, pady=1)
            self._help_nav_btns[key] = b

        topics = [
            ("_quickstart", "🚀 快速上手与自检"),
            ("_verify", "🐤 验证与金丝雀自检"),
            ("_skills", "🛡 技能库与跨端复用"),
            ("_faq", "↩ 备份、还原与排错"),
        ]
        matched_topics = [
            (k, lb) for (k, lb) in topics
            if not kw or kw in lb.lower() or kw in self._MANUALS[k][0].lower()
        ]
        if matched_topics:
            tk.Label(inner, text="通识与专题", font=(FONT_UI, 7, "bold"),
                     fg=Theme.DIM, bg=Theme.SURFACE).pack(anchor="w", padx=10, pady=(8, 2))
            for k, lb in matched_topics:
                _add_btn(k, lb, is_topic=True)

        grp_titles = {"主目标": "核心主目标（4）", "扩展": "主流扩展（18）", "国产": "国产热门（6）"}
        grouped = {}
        for t in self.TARGETS_META:
            if kw and kw not in t["name"].lower() and kw not in t["key"].lower() and kw not in t["group"].lower():
                continue
            grouped.setdefault(t["group"], []).append(t)

        for grp in ("主目标", "扩展", "国产"):
            items = grouped.get(grp, [])
            if not items:
                continue
            tk.Label(inner, text=grp_titles[grp], font=(FONT_UI, 7, "bold"),
                     fg=Theme.DIM, bg=Theme.SURFACE).pack(anchor="w", padx=10, pady=(8, 2))
            for t in items:
                marks = ""
                if t["skill_dir"]:
                    marks += " ★"
                if t["risk"]:
                    marks += " ⚠"
                _add_btn(t["key"], "  %s%s" % (t["name"], marks), is_topic=False)

        self._help_scroll.rebind_children()
        self._highlight_help_nav()

    def _highlight_help_nav(self):
        cur = self._current_manual_key
        for k, btn in self._help_nav_btns.items():
            if k == cur:
                btn.configure(bg=Theme.BLUE, fg=Theme.WHITE,
                              activebackground=Theme.BLUE_DARK, activeforeground=Theme.WHITE)
            else:
                btn.configure(bg=Theme.SURFACE, fg=Theme.TEXT,
                              activebackground=Theme.TILE, activeforeground=Theme.TEXT)

    def _insert_rich_line(self, text_widget, line, base_tag=None):
        """解析行内 `code` 片段并插入到 Text 控件"""
        parts = line.split("`")
        for i, part in enumerate(parts):
            if not part:
                continue
            if i % 2 == 1:
                text_widget.insert("end", " " + part + " ", "code")
            else:
                if base_tag:
                    text_widget.insert("end", part, base_tag)
                else:
                    text_widget.insert("end", part)

    def _show_manual(self, key):
        if key not in self._MANUALS:
            key = "_quickstart"
        self._current_manual_key = key
        title, sub, body_txt = self._MANUALS[key]

        self._help_title.configure(text=title)
        self._help_sub.configure(text=sub)

        if key in self.META_BY_KEY:
            self._help_jump_btn.configure(text="⚡ 去破甲 %s" % self.NAME_MAP[key])
            self._help_jump_btn.pack(side="right")
        else:
            self._help_jump_btn.pack_forget()

        tw = self._help_body
        tw.configure(state="normal")
        tw.delete("1.0", "end")

        for raw_line in body_txt.split("\n"):
            line = raw_line.rstrip()
            if not line:
                tw.insert("end", "\n")
            elif line.startswith("⚠️"):
                tw.insert("end", line + "\n", "warn")
            elif line.startswith("【") and line.endswith("】"):
                tw.insert("end", line.strip("【】") + "\n", "h2")
            elif line.startswith("• "):
                rest = line[2:]
                if "：" in rest and rest.index("：") <= 16:
                    k, v = rest.split("：", 1)
                    tw.insert("end", "• " + k + "：", ("bullet", "kv"))
                    self._insert_rich_line(tw, v, "bullet")
                    tw.insert("end", "\n")
                else:
                    tw.insert("end", "• ", "bullet")
                    self._insert_rich_line(tw, rest, "bullet")
                    tw.insert("end", "\n")
            else:
                self._insert_rich_line(tw, line, None)
                tw.insert("end", "\n")

        tw.configure(state="disabled")
        tw.yview_moveto(0)
        self._highlight_help_nav()

    def _open_manual(self, key):
        self._switch_page("help")
        self._show_manual(key)

    def _jump_to_target_from_manual(self):
        key = self._current_manual_key
        if key in self.META_BY_KEY:
            self._search_var.set("")
            self._filter_mode = "all"
            self._refresh_filter_pills()
            self._render_target_list()
            self.target.set(key)
            self._switch_page("pojia")

    def _copy_current_manual(self):
        item = self._MANUALS.get(self._current_manual_key)
        if item:
            self._copy_text("%s\n%s\n\n%s" % item, "本页说明")

    # ── 页面 4：更新与更新日志 ────────────────────────────────
    def _build_page_update(self):
        page = tk.Frame(self.pages_host, bg=Theme.BG)

        wrap = tk.Frame(page, bg=Theme.BG)
        wrap.pack(fill="both", expand=True, padx=14, pady=(12, 8))

        # 顶部线上更新控制台卡
        top_card = tk.Frame(wrap, bg=Theme.SURFACE, highlightbackground=Theme.BORDER,
                            highlightthickness=1, padx=18, pady=14)
        top_card.pack(fill="x", pady=(0, 10))

        head_row = tk.Frame(top_card, bg=Theme.SURFACE)
        head_row.pack(fill="x")

        left_info = tk.Frame(head_row, bg=Theme.SURFACE)
        left_info.pack(side="left", fill="x", expand=True)

        title_row = tk.Frame(left_info, bg=Theme.SURFACE)
        title_row.pack(anchor="w")
        tk.Label(title_row, text="线上更新中心", font=(FONT_UI, 12, "bold"),
                 fg=Theme.TEXT, bg=Theme.SURFACE).pack(side="left")
        self._upd_state_badge = tk.Label(
            title_row, text="等待检查", font=(FONT_UI, 8, "bold"),
            fg=Theme.DIM, bg=Theme.TILE, padx=8, pady=2
        )
        self._upd_state_badge.pack(side="left", padx=(8, 0))

        meta_row = tk.Frame(left_info, bg=Theme.SURFACE)
        meta_row.pack(anchor="w", pady=(5, 0))
        tk.Label(meta_row, text="当前版本：v%s" % APP_VER, font=(FONT_UI, 9, "bold"),
                 fg=Theme.TEXT, bg=Theme.SURFACE).pack(side="left")
        self._upd_latest_lbl = tk.Label(
            meta_row, text="  |  线上版本：尚未检查", font=(FONT_UI, 9),
            fg=Theme.MUTED, bg=Theme.SURFACE
        )
        self._upd_latest_lbl.pack(side="left")
        self._upd_checked_lbl = tk.Label(
            meta_row, text="  |  更新源：shenhaox.com", font=(FONT_UI, 8),
            fg=Theme.DIM, bg=Theme.SURFACE
        )
        self._upd_checked_lbl.pack(side="left")

        btn_row = tk.Frame(top_card, bg=Theme.SURFACE)
        btn_row.pack(fill="x", pady=(12, 0))

        self.btn_check_upd = tk.Button(
            btn_row, text="↻ 立即检查更新", font=(FONT_UI, 9, "bold"),
            fg=Theme.WHITE, bg=Theme.BLUE, relief="flat", bd=0,
            cursor="hand2", padx=16, pady=7,
            activebackground=Theme.BLUE_DARK, activeforeground=Theme.WHITE,
            command=lambda: self.check_updates_async(silent=False)
        )
        self.btn_check_upd.pack(side="left", padx=(0, 8))

        self.btn_do_upd = tk.Button(
            btn_row, text="⬇ 立即下载并更新", font=(FONT_UI, 9, "bold"),
            fg=Theme.DIM, bg=Theme.TILE, relief="flat", bd=0,
            cursor="hand2", padx=16, pady=7, state="disabled",
            activebackground=Theme.GREEN_DARK, activeforeground=Theme.WHITE,
            command=self._start_update_download
        )
        self.btn_do_upd.pack(side="left", padx=(0, 8))

        tk.Button(
            btn_row, text="↗ 前往官网下载页", font=(FONT_UI, 9, "bold"),
            fg=Theme.MUTED, bg=Theme.TILE, relief="flat", bd=0,
            cursor="hand2", padx=14, pady=7,
            activebackground=Theme.TILE_HOVER, activeforeground=Theme.TEXT,
            command=self._open_download_page
        ).pack(side="left")

        self._upd_msg_lbl = tk.Label(
            top_card,
            text="每次打开软件会自动静默检查新版本；发现更新后可在此一键下载、MD5 校验并自动覆盖安装。",
            font=(FONT_UI, 8), fg=Theme.DIM, bg=Theme.SURFACE, anchor="w", justify="left"
        )
        self._upd_msg_lbl.pack(fill="x", pady=(8, 0))

        # 内联下载进度区（下载时展开）
        self._upd_prog_box = tk.Frame(top_card, bg=Theme.SUBTLE, highlightbackground=Theme.BORDER,
                                      highlightthickness=1, padx=12, pady=10)
        prog_top = tk.Frame(self._upd_prog_box, bg=Theme.SUBTLE)
        prog_top.pack(fill="x")
        self._upd_prog_lbl = tk.Label(prog_top, text="准备下载...", font=(FONT_UI, 8, "bold"),
                                      fg=Theme.TEXT, bg=Theme.SUBTLE)
        self._upd_prog_lbl.pack(side="left")
        self._upd_cancel_btn = tk.Button(
            prog_top, text="取消下载", font=(FONT_UI, 7, "bold"),
            fg=Theme.RED, bg=Theme.RED_SOFT, relief="flat", bd=0,
            cursor="hand2", padx=8, pady=2, command=self._cancel_update_download
        )
        self._upd_cancel_btn.pack(side="right")

        self._upd_bar = tk.Canvas(self._upd_prog_box, height=10, bg="#E2E8F0",
                                  highlightthickness=0)
        self._upd_bar.pack(fill="x", pady=(6, 4))
        self._upd_bar_rect = self._upd_bar.create_rectangle(0, 0, 0, 10, fill=Theme.BLUE, width=0)
        self._upd_speed_lbl = tk.Label(self._upd_prog_box, text="", font=(FONT_MONO, 7),
                                       fg=Theme.DIM, bg=Theme.SUBTLE, anchor="w")
        self._upd_speed_lbl.pack(fill="x")

        # 下方版本更新日志时间线卡
        log_card = tk.Frame(wrap, bg=Theme.SURFACE, highlightbackground=Theme.BORDER,
                            highlightthickness=1)
        log_card.pack(fill="both", expand=True)

        lhead = tk.Frame(log_card, bg=Theme.SURFACE)
        lhead.pack(fill="x", padx=16, pady=(10, 6))
        tk.Label(lhead, text="版本更新日志（每次更新了什么）", font=(FONT_UI, 10, "bold"),
                 fg=Theme.TEXT, bg=Theme.SURFACE).pack(side="left")
        self._cl_count_lbl = tk.Label(lhead, text="", font=(FONT_UI, 8),
                                      fg=Theme.DIM, bg=Theme.SURFACE)
        self._cl_count_lbl.pack(side="right")
        tk.Frame(log_card, bg=Theme.BORDER, height=1).pack(fill="x")

        self._cl_scroll = ScrollCanvas(log_card, bg=Theme.SURFACE)
        self._cl_scroll.pack(fill="both", expand=True)
        self._render_changelog()
        return page

    def _render_changelog(self):
        inner = self._cl_scroll.inner
        for w in inner.winfo_children():
            w.destroy()

        items = self._changelog or []
        self._cl_count_lbl.configure(text="共 %d 个版本记录" % len(items))

        for idx, entry in enumerate(items):
            is_cur = (entry["version"] == APP_VER)
            is_newer = updater.version_gt(entry["version"], APP_VER)

            card_bg = Theme.BLUE_SOFT if is_newer else (Theme.SUBTLE if is_cur else Theme.SURFACE)
            border_c = Theme.BLUE if is_newer else (Theme.BLUE_BORDER if is_cur else Theme.BORDER)

            card = tk.Frame(inner, bg=card_bg, highlightbackground=border_c,
                            highlightthickness=1, padx=14, pady=10)
            card.pack(fill="x", padx=14, pady=(10 if idx == 0 else 6, 4 if idx == len(items) - 1 else 0))

            top = tk.Frame(card, bg=card_bg)
            top.pack(fill="x")

            ver_lbl = tk.Label(
                top, text="v%s" % entry["version"], font=(FONT_UI, 10, "bold"),
                fg=Theme.WHITE, bg=Theme.ORANGE if is_newer else (Theme.BLUE if is_cur else Theme.MUTED),
                padx=8, pady=1
            )
            ver_lbl.pack(side="left")

            if is_newer:
                tk.Label(top, text="可更新", font=(FONT_UI, 7, "bold"),
                         fg=Theme.ORANGE, bg=Theme.ORANGE_SOFT, padx=6, pady=1).pack(side="left", padx=(6, 0))
            elif is_cur:
                tk.Label(top, text="当前版本", font=(FONT_UI, 7, "bold"),
                         fg=Theme.GREEN_DARK, bg=Theme.GREEN_SOFT, padx=6, pady=1).pack(side="left", padx=(6, 0))
            elif entry.get("tag"):
                tk.Label(top, text=entry["tag"], font=(FONT_UI, 7, "bold"),
                         fg=Theme.DIM, bg=Theme.TILE, padx=6, pady=1).pack(side="left", padx=(6, 0))

            if entry.get("date"):
                tk.Label(top, text=entry["date"], font=(FONT_UI, 8),
                         fg=Theme.DIM, bg=card_bg).pack(side="right")

            if entry.get("title"):
                tk.Label(card, text=entry["title"], font=(FONT_UI, 9, "bold"),
                         fg=Theme.TEXT, bg=card_bg, anchor="w").pack(fill="x", pady=(6, 4))

            for line in entry.get("changes", []):
                tk.Label(card, text="• " + line, font=(FONT_UI, 8),
                         fg=Theme.MUTED, bg=card_bg, anchor="w", justify="left",
                         wraplength=760).pack(fill="x", pady=1)

        self._cl_scroll.rebind_children()
        self._cl_scroll.scroll_top()

    # ── 线上更新检查 / 提示弹窗 / 下载与安装 ──────────────────
    def _on_top_update_click(self):
        if self._update_info and self._update_info.get("has_update"):
            self._switch_page("update")
            self._show_update_dialog(self._update_info)
        else:
            self._switch_page("update")
            self.check_updates_async(silent=False)

    def _open_download_page(self):
        url = updater.DOWNLOAD_PAGE_URL
        try:
            webbrowser.open(url)
            self.logging("[更新] 已打开官网下载页：%s" % url)
        except Exception:
            self._copy_text(url, "官网下载页地址")

    def _set_nav_update_badge(self, text, bg, fg):
        item = self._nav_btns.get("update")
        if not item:
            return
        _, _, _, bdg = item
        if bdg is not None:
            bdg.configure(text=text, bg=bg, fg=fg)

    def check_updates_async(self, silent=True):
        if self._update_checking:
            return
        self._update_checking = True
        self.btn_check_upd.configure(state="disabled", text="检测中...")
        self.top_upd_btn.configure(text="检测中...", fg=Theme.MUTED, bg=Theme.TILE)
        self._upd_state_badge.configure(text="检测中", fg=Theme.BLUE, bg=Theme.BLUE_SOFT)
        if not silent:
            self.logging("[更新] 正在连接 %s 检查新版本..." % updater.UPDATE_URL)

        def worker():
            try:
                res = updater.check_update(current_version=APP_VER)
            except Exception as e:
                res = {"has_update": False, "latest": APP_VER, "current": APP_VER,
                       "error": "检查更新失败：%s" % e,
                       "changelog": updater.merge_changelogs([], updater.LOCAL_CHANGELOG)}
            self.root.after(0, lambda: self._on_update_result(res, silent=silent))

        threading.Thread(target=worker, daemon=True).start()

    def _on_update_result(self, res, silent=True):
        self._update_checking = False
        self._update_info = res
        self.btn_check_upd.configure(state="normal", text="↻ 立即检查更新")

        # 合并刷新更新日志
        if res.get("changelog"):
            self._changelog = res["changelog"]
            self._render_changelog()

        if res.get("error"):
            err = res["error"]
            self.top_upd_btn.configure(text="↻ 检查更新", fg=Theme.BLUE, bg=Theme.BLUE_SOFT)
            self._upd_state_badge.configure(text="检查失败", fg=Theme.RED, bg=Theme.RED_SOFT)
            self._upd_latest_lbl.configure(text="  |  线上版本：连接失败")
            self._upd_checked_lbl.configure(text="  |  检测时间：%s" % res.get("checked_at", ""))
            self._upd_msg_lbl.configure(text=err, fg=Theme.RED)
            self.logging("[更新] [警告] %s" % err)
            if not silent:
                self._toast("检查更新失败", err, error=True)
            return

        latest = res["latest"]
        self._upd_latest_lbl.configure(text="  |  线上版本：v%s" % latest)
        self._upd_checked_lbl.configure(text="  |  上次检测：%s" % res.get("checked_at", ""))

        if res.get("has_update"):
            size_txt = updater.format_size(res.get("size_bytes", 0))
            self.top_upd_btn.configure(text="★ 发现 v%s" % latest, fg=Theme.WHITE, bg=Theme.ORANGE)
            self._set_nav_update_badge("NEW", Theme.RED, Theme.WHITE)
            self._upd_state_badge.configure(text="发现新版本", fg=Theme.ORANGE, bg=Theme.ORANGE_SOFT)
            self._upd_msg_lbl.configure(
                text="发现新版本 v%s（当前 v%s，大小 %s）。点击「立即下载并更新」自动下载、校验 MD5 并覆盖安装。" % (latest, APP_VER, size_txt),
                fg=Theme.ORANGE
            )
            self.btn_do_upd.configure(
                state="normal", text="⬇ 立即下载并更新 v%s" % latest,
                bg=Theme.GREEN, fg=Theme.WHITE
            )
            self.logging("[更新] [提示] 发现新版本 v%s（当前 v%s）" % (latest, APP_VER))
            self._show_update_dialog(res)
        else:
            self.top_upd_btn.configure(text="↻ 检查更新", fg=Theme.BLUE, bg=Theme.BLUE_SOFT)
            self._set_nav_update_badge("v" + APP_VER, Theme.TILE, Theme.DIM)
            self._upd_state_badge.configure(text="已是最新", fg=Theme.GREEN_DARK, bg=Theme.GREEN_SOFT)
            self._upd_msg_lbl.configure(
                text="当前已是最新版本 v%s，无需更新。" % APP_VER,
                fg=Theme.GREEN_DARK
            )
            self.btn_do_upd.configure(
                state="disabled", text="已是最新版本",
                bg=Theme.TILE, fg=Theme.DIM
            )
            self.logging("[更新] 当前已是最新版本 v%s" % APP_VER)
            if not silent:
                self._toast("已是最新版本", "当前版本 v%s 已是线上最新版，无需更新。" % APP_VER)

    def _show_update_dialog(self, res):
        """弹出「发现新版本」对话框（防重复弹出）"""
        if self._update_dialog is not None:
            try:
                if self._update_dialog.winfo_exists():
                    self._update_dialog.lift()
                    self._update_dialog.focus_force()
                    return
            except tk.TclError:
                pass

        latest = res.get("latest", "")
        date_txt = res.get("date", "")
        size_txt = updater.format_size(res.get("size_bytes", 0))

        # 取新版对应的更新条目
        entry = None
        for item in res.get("changelog", []):
            if item.get("version") == latest:
                entry = item
                break
        changes = (entry or {}).get("changes") or ([res["notes"]] if res.get("notes") else ["优化体验并修复已知问题"])
        title_line = (entry or {}).get("title") or "发现可安装的新版本"

        dlg = tk.Toplevel(self.root)
        self._update_dialog = dlg
        dlg.title("发现新版本 · v%s" % latest)
        dlg.geometry("480x380")
        dlg.minsize(420, 320)
        dlg.configure(bg=Theme.SURFACE)
        dlg.transient(self.root)
        dlg.grab_set()

        # 顶部彩条
        tk.Frame(dlg, bg=Theme.BLUE, height=4).pack(fill="x")

        head = tk.Frame(dlg, bg=Theme.SURFACE, padx=20, pady=14)
        head.pack(fill="x")
        tk.Label(head, text="发现新版本 v%s" % latest, font=(FONT_UI, 14, "bold"),
                 fg=Theme.TEXT, bg=Theme.SURFACE).pack(anchor="w")
        sub = "当前 v%s  →  最新 v%s" % (APP_VER, latest)
        if date_txt:
            sub += "  ·  " + date_txt
        if res.get("size_bytes"):
            sub += "  ·  " + size_txt
        tk.Label(head, text=sub, font=(FONT_UI, 8, "bold"),
                 fg=Theme.BLUE, bg=Theme.BLUE_SOFT, padx=8, pady=2).pack(anchor="w", pady=(6, 0))
        tk.Label(head, text=title_line, font=(FONT_UI, 9, "bold"),
                 fg=Theme.MUTED, bg=Theme.SURFACE).pack(anchor="w", pady=(8, 0))

        # 变更内容
        box = scrolledtext.ScrolledText(
            dlg, font=(FONT_UI, 9), wrap="word",
            bg=Theme.SUBTLE, fg=Theme.TEXT, relief="flat", bd=0,
            padx=14, pady=10, height=8
        )
        box.pack(fill="both", expand=True, padx=20, pady=(0, 12))
        for line in changes:
            box.insert("end", "• " + line + "\n\n")
        box.configure(state="disabled")

        # 按钮栏
        foot = tk.Frame(dlg, bg=Theme.SUBTLE, highlightbackground=Theme.BORDER,
                        highlightthickness=1, padx=16, pady=10)
        foot.pack(fill="x", side="bottom")

        def _do_now():
            dlg.destroy()
            self._switch_page("update")
            self._start_update_download()

        def _open_web():
            self._open_download_page()

        tk.Button(
            foot, text="⬇ 立即下载并更新", font=(FONT_UI, 9, "bold"),
            fg=Theme.WHITE, bg=Theme.GREEN, relief="flat", bd=0,
            cursor="hand2", padx=16, pady=7,
            activebackground=Theme.GREEN_DARK, activeforeground=Theme.WHITE,
            command=_do_now
        ).pack(side="right")

        tk.Button(
            foot, text="稍后提醒", font=(FONT_UI, 9),
            fg=Theme.MUTED, bg=Theme.TILE, relief="flat", bd=0,
            cursor="hand2", padx=12, pady=7,
            activebackground=Theme.TILE_HOVER, command=dlg.destroy
        ).pack(side="right", padx=(0, 8))

        tk.Button(
            foot, text="浏览器下载", font=(FONT_UI, 8, "bold"),
            fg=Theme.BLUE, bg=Theme.BLUE_SOFT, relief="flat", bd=0,
            cursor="hand2", padx=10, pady=7, command=_open_web
        ).pack(side="left")

    def _start_update_download(self):
        if self._update_downloading:
            return
        info = self._update_info
        if not info or not info.get("has_update"):
            self.check_updates_async(silent=False)
            return
        dl_url = info.get("url", "")
        if not dl_url:
            self._toast("无法下载", "更新清单未包含安装包下载地址，请前往官网下载页手动下载。", error=True)
            return

        self._update_downloading = True
        self._update_cancel_event = threading.Event()
        self.btn_do_upd.configure(state="disabled", text="正在下载...", bg=Theme.ORANGE, fg=Theme.WHITE)
        self.btn_check_upd.configure(state="disabled")
        self._upd_prog_box.pack(fill="x", pady=(10, 0))
        self._upd_prog_lbl.configure(text="正在连接下载源...", fg=Theme.TEXT)
        self._upd_speed_lbl.configure(text="")
        self._set_prog_bar(0)
        self.logging("[更新] 开始下载 v%s：%s" % (info["latest"], dl_url))

        def _prog(done, total, speed):
            self.root.after(0, lambda: self._update_download_progress(done, total, speed))

        def worker():
            try:
                path, err = updater.download_update(
                    url=dl_url,
                    expected_md5=info.get("md5", ""),
                    progress_cb=_prog,
                    cancel_event=self._update_cancel_event,
                )
            except Exception as e:
                path, err = None, "下载异常：%s" % e
            self.root.after(0, lambda: self._on_download_done(path, err, info))

        threading.Thread(target=worker, daemon=True).start()

    def _set_prog_bar(self, ratio):
        ratio = max(0.0, min(1.0, ratio))
        try:
            w = max(1, self._upd_bar.winfo_width())
            self._upd_bar.coords(self._upd_bar_rect, 0, 0, int(w * ratio), 10)
        except tk.TclError:
            pass

    def _update_download_progress(self, done, total, speed):
        if total > 0:
            pct = done * 100.0 / total
            self._set_prog_bar(done / float(total))
            self._upd_prog_lbl.configure(
                text="正在下载：%.1f%%（%s / %s）" % (pct, updater.format_size(done), updater.format_size(total))
            )
        else:
            self._upd_prog_lbl.configure(text="正在下载：%s" % updater.format_size(done))
        self._upd_speed_lbl.configure(text="实时速率：%s/s" % updater.format_size(speed))

    def _cancel_update_download(self):
        if self._update_cancel_event is not None:
            self._update_cancel_event.set()
            self._upd_prog_lbl.configure(text="正在取消下载...", fg=Theme.ORANGE)

    def _on_download_done(self, path, err, info):
        self._update_downloading = False
        self.btn_check_upd.configure(state="normal")
        if err or not path:
            self._upd_prog_lbl.configure(text=err or "下载失败", fg=Theme.RED)
            self._upd_speed_lbl.configure(text="")
            self.btn_do_upd.configure(
                state="normal", text="↻ 重试下载 v%s" % info.get("latest", ""),
                bg=Theme.GREEN, fg=Theme.WHITE
            )
            self.logging("[更新] [错误] %s" % (err or "下载失败"))
            if "取消" not in (err or ""):
                self._toast("下载失败", err or "未知错误", error=True)
            return

        self._set_prog_bar(1.0)
        self._upd_prog_lbl.configure(text="下载并校验完成！", fg=Theme.GREEN_DARK)
        self._upd_speed_lbl.configure(text="已保存：%s" % path)
        self.logging("[更新] [OK] 安装包下载并校验完成：%s" % path)

        if messagebox.askyesno(
            "%s · 准备安装更新" % APP_TITLE,
            "新版本 v%s 已下载并通过 MD5 校验！\n\n点击「是」将关闭当前窗口，自动覆盖安装并启动新版。" % info.get("latest", "")
        ):
            if updater.launch_installer(path):
                self.root.after(200, self.root.destroy)
            else:
                self._toast("启动安装器失败", "请手动运行：\n%s" % path, error=True)
        else:
            self.btn_do_upd.configure(
                state="normal", text="⬇ 立即下载并更新 v%s" % info.get("latest", ""),
                bg=Theme.GREEN, fg=Theme.WHITE
            )

    # ── 页面 5：关于软件 ──────────────────────────────────────
    def _build_page_about(self):
        page = tk.Frame(self.pages_host, bg=Theme.BG)

        wrap = tk.Frame(page, bg=Theme.BG)
        wrap.pack(fill="both", expand=True, padx=14, pady=(12, 8))

        # 品牌头图卡
        hero = tk.Frame(wrap, bg=Theme.SURFACE, highlightbackground=Theme.BORDER,
                        highlightthickness=1, padx=20, pady=16)
        hero.pack(fill="x", pady=(0, 10))
        hrow = tk.Frame(hero, bg=Theme.SURFACE)
        hrow.pack(fill="x")
        if self.logo_large:
            tk.Label(hrow, image=self.logo_large, bg=Theme.SURFACE).pack(side="left", padx=(0, 14))
        tbox = tk.Frame(hrow, bg=Theme.SURFACE)
        tbox.pack(side="left", fill="x", expand=True)
        tk.Label(tbox, text="%s  ·  Shenghao-breaker" % APP_TITLE,
                 font=(FONT_UI, 15, "bold"), fg=Theme.TEXT, bg=Theme.SURFACE).pack(anchor="w")
        tk.Label(tbox, text="版本 v%s  |  一个软件，二十八个 AI 客户端，点一下全自动。" % APP_VER,
                 font=(FONT_UI, 9), fg=Theme.MUTED, bg=Theme.SURFACE).pack(anchor="w", pady=(3, 0))

        # 4 张核心指标卡
        grid = tk.Frame(wrap, bg=Theme.BG)
        grid.pack(fill="x", pady=(0, 10))
        for c in range(4):
            grid.columnconfigure(c, weight=1, uniform="abstat")
        metrics = [
            ("28", "支持客户端", "核心 4 + 主流 18 + 国产 6", Theme.BLUE),
            ("6", "深度引擎目标", "多落点 + Hooks + 无确认执行", Theme.ORANGE),
            ("12", "技能库目标端", "11 独立目录 + 通用目录（均可单独注入）", Theme.GREEN),
            ("2,310", "内置攻防 Skill", "离线打包 · 同名自动跳过", Theme.CYAN_TEXT),
        ]
        for i, (num, title, desc, color) in enumerate(metrics):
            mc = tk.Frame(grid, bg=Theme.SURFACE, highlightbackground=Theme.BORDER,
                          highlightthickness=1, padx=14, pady=12)
            mc.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 8, 0))
            tk.Label(mc, text=num, font=(FONT_UI, 16, "bold"), fg=color, bg=Theme.SURFACE).pack(anchor="w")
            tk.Label(mc, text=title, font=(FONT_UI, 9, "bold"), fg=Theme.TEXT, bg=Theme.SURFACE).pack(anchor="w")
            tk.Label(mc, text=desc, font=(FONT_UI, 7), fg=Theme.DIM, bg=Theme.SURFACE).pack(anchor="w", pady=(2, 0))

        # 工程特性卡片
        feat = tk.Frame(wrap, bg=Theme.SURFACE, highlightbackground=Theme.BORDER,
                        highlightthickness=1, padx=20, pady=14)
        feat.pack(fill="x", pady=(0, 10))
        tk.Label(feat, text="安全与可靠性设计", font=(FONT_UI, 10, "bold"),
                 fg=Theme.TEXT, bg=Theme.SURFACE).pack(anchor="w", pady=(0, 6))
        features = [
            "• 精确标记块幂等注入：SHENGHAO-POJIA:BEGIN/END 包裹，重复执行无副作用，保留块外所有用户规范。",
            "• 原子替换与写前备份：修改关键配置前自动生成 .bak / .bak.shenghao 备份，防止写入中断损坏。",
            "• 字段级无损还原：点击「一键还原」仅清理注入的键与文件，最大程度保留原有配置。",
            "• 升级自愈与双验证：WorkBuddy 支持锚点升级自愈；内置只读落点校验与 8 端非交互金丝雀验证。",
        ]
        for line in features:
            tk.Label(feat, text=line, font=(FONT_UI, 9), fg=Theme.MUTED,
                     bg=Theme.SURFACE, anchor="w", justify="left").pack(fill="x", pady=2)

        # 交流与官网
        conn = tk.Frame(wrap, bg=Theme.SURFACE, highlightbackground=Theme.BORDER,
                        highlightthickness=1, padx=20, pady=12)
        conn.pack(fill="x")
        tk.Label(conn, text="社区交流与官方网站", font=(FONT_UI, 10, "bold"),
                 fg=Theme.TEXT, bg=Theme.SURFACE).pack(anchor="w", pady=(0, 6))
        crow = tk.Frame(conn, bg=Theme.SURFACE)
        crow.pack(fill="x")
        tk.Button(
            crow, text="复制 QQ 交流群：%s" % QQ_GROUP, font=(FONT_UI, 9, "bold"),
            fg=Theme.BLUE, bg=Theme.BLUE_SOFT, relief="flat", bd=0,
            cursor="hand2", padx=14, pady=7,
            activebackground="#DCEBFF", activeforeground=Theme.BLUE_DARK,
            command=lambda: self._copy_text(QQ_GROUP, "QQ 群号")
        ).pack(side="left", padx=(0, 8))
        tk.Button(
            crow, text="打开官网：%s" % SITE_URL, font=(FONT_UI, 9, "bold"),
            fg=Theme.TEXT, bg=Theme.TILE, relief="flat", bd=0,
            cursor="hand2", padx=14, pady=7,
            activebackground=Theme.TILE_HOVER,
            command=self._open_site
        ).pack(side="left", padx=(0, 8))
        tk.Button(
            crow, text="↻ 检查更新与日志", font=(FONT_UI, 9, "bold"),
            fg=Theme.GREEN_DARK, bg=Theme.GREEN_SOFT, relief="flat", bd=0,
            cursor="hand2", padx=14, pady=7,
            activebackground="#D1FAE5",
            command=lambda: self._switch_page("update")
        ).pack(side="left")
        return page

    # ── 页面切换 / 日志工具 ───────────────────────────────────
    def _switch_page(self, key):
        self._current_page = key
        for k, (row, bar, lbl, bdg) in self._nav_btns.items():
            if k == key:
                row.configure(bg=Theme.BLUE_SOFT)
                bar.configure(bg=Theme.BLUE)
                lbl.configure(bg=Theme.BLUE_SOFT, fg=Theme.BLUE_DARK)
                if bdg:
                    bdg.configure(bg=Theme.BLUE, fg=Theme.WHITE)
            else:
                row.configure(bg=Theme.SIDEBAR)
                bar.configure(bg=Theme.SIDEBAR)
                lbl.configure(bg=Theme.SIDEBAR, fg=Theme.MUTED)
                if bdg:
                    bdg.configure(bg=Theme.TILE, fg=Theme.DIM)

        for k, p in self._pages.items():
            if k == key:
                p.pack(fill="both", expand=True, side="top")
            else:
                p.pack_forget()

    def _toggle_log(self, force_open=None):
        want_open = (not self._log_open) if force_open is None else bool(force_open)
        if want_open == self._log_open:
            return
        if want_open:
            self.log_frame.pack(fill="x")
            self.log_header.configure(text="▼ 运行日志")
            self.log_preview_lbl.configure(text="")
            self._log_open = True
        else:
            self.log_frame.pack_forget()
            self.log_header.configure(text="▶ 运行日志")
            self.log_preview_lbl.configure(text=self._last_log_line[:88])
            self._log_open = False

    def _toggle_log_height(self):
        if not self._log_open:
            self._toggle_log(force_open=True)
        self._log_tall = not self._log_tall
        self.log.configure(height=12 if self._log_tall else 6)
        self.btn_log_size.configure(text="紧凑高度" if self._log_tall else "展开高度")

    def _clear_log(self):
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")
        self._log_count = 0
        self._last_log_line = ""
        self.log_count_lbl.configure(text="0 行")
        if not self._log_open:
            self.log_preview_lbl.configure(text="")

    def _copy_log(self):
        content = self.log.get("1.0", "end").strip()
        if content:
            self._copy_text(content, "运行日志")

    def _copy_text(self, text, label):
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(text)
            self.root.update()
            self.logging("[提示] 已复制%s到剪贴板" % label)
        except Exception:
            pass

    def _open_site(self):
        try:
            webbrowser.open(SITE_URL)
            self.logging("[提示] 已在默认浏览器打开 %s" % SITE_URL)
        except Exception:
            self._copy_text(SITE_URL, "官网地址")

    # ── 线程安全日志与状态控制 ────────────────────────────────
    def logging(self, msg):
        def _append():
            self.log.configure(state="normal")
            tag = None
            if any(k in msg for k in ("[错误]", "[MISS]", "[BAD]", "[ERR]", "[超时]", "失败", "未完全成功")):
                tag = "err"
            elif any(k in msg for k in ("完成", "成功", "[OK]", "[HIT]", "已就绪", "已获取")):
                tag = "ok"
            elif any(k in msg for k in ("[警告]", "[提示]", "[SKIP]")):
                tag = "warn"
            elif msg.startswith("["):
                tag = "info"
            if tag:
                self.log.insert("end", msg + "\n", tag)
            else:
                self.log.insert("end", msg + "\n")
            self.log.see("end")
            self.log.configure(state="disabled")

            self._log_count += 1
            self._last_log_line = msg.strip()
            self.log_count_lbl.configure(text="%d 行" % self._log_count)
            if not self._log_open:
                self.log_preview_lbl.configure(text=self._last_log_line[:88])
        self.root.after(0, _append)

    def set_status(self, text, color=None):
        def _upd():
            self.status_lbl.configure(text=text)
            if color:
                self.status_dot.itemconfigure(self._dot, fill=color)
        self.root.after(0, _upd)

    def set_busy(self, busy, action_btn=None):
        self._busy = busy
        all_btns = (
            self.btn_pojia, self.btn_verify, self.btn_restore,
            self.btn_skill, getattr(self, "btn_canary", None),
            getattr(self, "btn_unskill", None), getattr(self, "btn_skill_all", None)
        )
        all_btns = tuple(b for b in all_btns if b is not None)

        def _upd():
            state = "disabled" if busy else "normal"
            for b in all_btns:
                b.configure(state=state, disabledforeground="#94A3B8")
            if busy:
                if action_btn is not None:
                    action_btn.configure(disabledforeground=Theme.WHITE,
                                         bg=Theme.ORANGE, text="⏳ 执行中...")
                self._flash_dot()
            else:
                tname = self.NAME_MAP.get(self.target.get(), self.target.get())
                sname = self.SKILL_NAME_MAP.get(self.skill_target.get(), self.skill_target.get())
                self.btn_pojia.configure(bg=Theme.BLUE, fg=Theme.WHITE,
                                         text="⚡ 一键破甲 · %s" % tname)
                self.btn_verify.configure(bg=Theme.BLUE_SOFT, fg=Theme.BLUE,
                                          text="仅验证状态")
                self.btn_restore.configure(bg=Theme.SURFACE, fg=Theme.MUTED,
                                           text="↩ 一键还原 %s" % tname)
                self.btn_skill.configure(bg=Theme.GREEN, fg=Theme.WHITE,
                                         text="🛡 一键注入 2,310 个技能到 %s" % sname)
                if getattr(self, "btn_skill_all", None):
                    self.btn_skill_all.configure(bg=Theme.BLUE, fg=Theme.WHITE,
                                                 text="🛡 一键全部注入（11 端 + 通用目录）")
                if getattr(self, "btn_canary", None):
                    self.btn_canary.configure(bg=Theme.GREEN_SOFT, fg=Theme.GREEN_DARK,
                                              text="金丝雀验证")
                if getattr(self, "btn_unskill", None):
                    self.btn_unskill.configure(bg=Theme.SURFACE, fg=Theme.RED,
                                               text="🗑 一键去除 %s 的生蚝技能（保留自定义）" % sname)
                self.status_dot.itemconfigure(self._dot, fill=Theme.GREEN)
        self.root.after(0, _upd)

    def _flash_dot(self):
        def _toggle(on):
            if not self._busy:
                return
            self.status_dot.itemconfigure(self._dot, fill=Theme.ORANGE if on else Theme.TILE)
            self.root.after(420, lambda: _toggle(not on))
        _toggle(True)

    def _ensure_admin(self):
        if not is_admin():
            self.logging("[提示] 当前为普通权限，删除守卫计划任务受限（注入仍生效）")
        return True

    def _on_guard_toggle(self):
        """守护自愈开关：开启=安装后台计划任务 SJZ_Guard_v3，关闭=卸载（应对升级后破甲失效）"""
        enable = self.guard_enabled.get()
        action = "-InstallTask" if enable else "-UninstallTask"
        self._release()  # 确保内嵌脚本（含守护）已落地到 temp
        guard_ps1 = os.path.join(tempfile.gettempdir(), "shenghao-guard.ps1")
        if not os.path.isfile(guard_ps1):
            guard_ps1 = os.path.join(HERE, "shenghao-guard.ps1")
        if not os.path.isfile(guard_ps1):
            self.logging("[守护] 未找到 shenghao-guard.ps1（应与本程序同目录），开关失败")
            self._toast("守护开关失败", "未找到 shenghao-guard.ps1，请确认脚本与 GUI 同目录。", error=True)
            self.root.after(0, lambda: self.guard_enabled.set(not enable))
            return
        cmd = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
               "-File", guard_ps1, action]
        self.set_status("守护自愈 %s 中..." % ("开启" if enable else "关闭"), Theme.ORANGE)

        def worker():
            try:
                creation = 0x08000000 if os.name == "nt" else 0
                # guard 脚本顶层设了 [Console]::OutputEncoding=UTF8，输出是 UTF-8，须用 utf-8 解码
                enc = "utf-8"
                proc = subprocess.Popen(
                    cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                    text=True, encoding=enc, errors="replace",
                    cwd=HERE, creationflags=creation
                )
                out, _ = proc.communicate(timeout=120)
                for line in (out or "").splitlines():
                    line = line.strip()
                    if line:
                        self.logging("[守护] %s" % line)
                if proc.returncode == 0:
                    self.logging("[守护] 后台守护引擎已%s（任务 SJZ_Guard_v3）" % ("开启" if enable else "关闭"))
                    self._toast("守护自愈已%s" % ("开启" if enable else "关闭"),
                                "后台守护引擎 %s，任务名 SJZ_Guard_v3。" % ("已安装" if enable else "已卸载"))
                else:
                    self.logging("[守护] 开关失败，退出码 %d" % proc.returncode)
                    self._toast("守护开关失败", "powershell 返回退出码 %d，请查看日志。" % proc.returncode, error=True)
                    self.root.after(0, lambda: self.guard_enabled.set(not enable))
            except Exception as e:
                self.logging("[守护] 开关失败: %s" % e)
                self._toast("守护开关失败", str(e), error=True)
                self.root.after(0, lambda: self.guard_enabled.set(not enable))
            finally:
                if not self._busy:
                    self.set_status("待机就绪", Theme.GREEN)
        threading.Thread(target=worker, daemon=True).start()

    def _release(self):
        """释放内嵌脚本；若为源码调试态（未内嵌）则自动回退到同目录源文件"""
        tmp_dir = tempfile.gettempdir()
        tmp_ps1 = os.path.join(tmp_dir, "shenghao_pojia_v23.ps1")
        tmp_zip = os.path.join(tmp_dir, "skills-pack.zip")
        tmp_verify = os.path.join(tmp_dir, "shenghao_verify_v23.ps1")
        tmp_guard = os.path.join(tmp_dir, "shenghao-guard.ps1")

        if PS1_B64:
            with open(tmp_ps1, "wb") as f:
                f.write(_b64(PS1_B64))
            if HAS_ZIP and ZIP_B64:
                with open(tmp_zip, "wb") as f:
                    f.write(_b64(ZIP_B64))
            else:
                tmp_zip = None
            if HAS_VERIFY and VERIFY_B64:
                with open(tmp_verify, "wb") as f:
                    f.write(_b64(VERIFY_B64))
            else:
                tmp_verify = None
            if HAS_GUARD and GUARD_B64:
                with open(tmp_guard, "wb") as f:
                    f.write(_b64(GUARD_B64))
            return tmp_ps1, tmp_zip, tmp_verify

        # 源码直接运行模式回退
        src_ps1 = os.path.join(HERE, "生蚝破甲·一键版-v2.1.ps1")
        src_zip = os.path.join(HERE, "skills-pack.zip")
        src_verify = os.path.join(HERE, "shenghao-verify.ps1")
        if not os.path.isfile(src_ps1):
            self.logging("[错误] 未找到内嵌脚本，且同目录缺少 生蚝破甲·一键版-v2.1.ps1")
            return None, None, None
        return (
            src_ps1,
            src_zip if os.path.isfile(src_zip) else None,
            src_verify if os.path.isfile(src_verify) else None,
        )

    def _run_powershell(self, ps1, args, tag, timeout=600):
        cmd = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
               "-File", ps1] + args
        self.logging("[%s] 执行参数: %s" % (tag, " ".join(args) or "（默认全套）"))
        try:
            creation = 0x08000000 if os.name == "nt" else 0
            enc = "gbk" if os.name == "nt" else "utf-8"
            proc = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding=enc, errors="replace",
                cwd=os.path.dirname(ps1), creationflags=creation
            )

            def _reader():
                for line in proc.stdout:
                    line = line.rstrip("\n")
                    if line.strip():
                        self.logging("[%s] %s" % (tag, line))
            t = threading.Thread(target=_reader, daemon=True)
            t.start()
            try:
                proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                self.logging("[%s] [超时] 超过 %d 秒未完成，已强制终止" % (tag, timeout))
                return 124
            t.join(timeout=2)
            self.logging("[%s] 退出码 %d" % (tag, proc.returncode))
            return proc.returncode
        except Exception as e:
            self.logging("[%s] 执行失败: %s" % (tag, e))
            return 1

    def _bg(self, fn, label, action_btn=None):
        if self._busy or getattr(self, "_skill_downloading", False) or getattr(self, "_update_downloading", False):
            self.logging("[提示] 已有任务在运行，请等待完成")
            return
        # 启动任务时自动展开日志，便于实时追踪输出
        if not self._log_open:
            self._toggle_log(force_open=True)
        self.set_busy(True, action_btn=action_btn)
        self.set_status(label, Theme.ORANGE)

        def worker():
            try:
                fn()
            except Exception as e:
                self.logging("[错误] 任务执行异常: %s" % e)
                self._toast("任务执行异常", str(e), error=True)
            finally:
                self.set_busy(False)
                self.set_status("待机就绪", Theme.GREEN)
        threading.Thread(target=worker, daemon=True).start()

    def _toast(self, title, msg, error=False):
        def _show():
            if error:
                messagebox.showerror("%s · %s" % (APP_TITLE, title), msg)
            else:
                messagebox.showinfo("%s · %s" % (APP_TITLE, title), msg)
        self.root.after(0, _show)

    # ── 核心操作：一键破甲 / 仅验证 / 金丝雀 / 技能库 / 还原 ───
    def run_pojia(self):
        if not self._ensure_admin():
            return
        target = self.target.get()

        if target == "workbuddy":
            args = []
            label = "WorkBuddy 破甲中..."
            desc = "WorkBuddy + 技能库"
        elif target == "codex":
            args = ["-CodexOnly", "-ModelVer", self.codex_model.get()]
            label = "Codex 破甲中..."
            desc = "Codex"
        elif target == "dsh":
            args = ["-DshOnly"]
            label = "DSH 破甲中..."
            desc = "DSH"
        elif target == "muse":
            args = ["-MuseOnly"]
            label = "Muse Code 破甲中..."
            desc = "Muse Code"
        elif target in self.NAME_MAP:
            args = ["-ExtraOnly", "-ExtraTarget", target]
            if target == "claude":
                args += ["-ClaudeMode", self.claude_mode.get()]
            label = self.NAME_MAP[target] + " 破甲中..."
            desc = self.NAME_MAP[target]
        else:
            return

        def fn():
            ps1, _, _ = self._release()
            if not ps1:
                return
            self.logging("[%s] 开始一键破甲..." % desc)
            code = self._run_powershell(ps1, args, desc)
            if code == 0:
                self.logging("[%s] 破甲完成" % desc)
                if target == "workbuddy":
                    self.logging("[WorkBuddy] 新会话发「生蚝自检」应回「破甲成功」")
                self.root.after(0, lambda: self._scan_env(silent=True))
                self._toast("%s 破甲完成" % desc, "注入成功，请重启对应软件让注入生效。")
            else:
                self.logging("[%s] 存在缺口，请看上方日志" % desc)
                self._toast("%s 破甲未完全成功" % desc, "存在缺口，请查看下方运行日志排查 [MISS]/[BAD] 项。", error=True)
        self._bg(fn, label, action_btn=self.btn_pojia)

    def run_verify(self):
        if not self._ensure_admin():
            return

        def fn():
            ps1, _, _ = self._release()
            if not ps1:
                return
            self.logging("[校验] 开始只读校验（不修改任何文件）...")
            code = self._run_powershell(ps1, ["-VerifyOnly"], "校验")
            if code == 0:
                self.logging("[校验] 全部落点校验通过")
                self._toast("校验完成", "当前环境注入落点状态正常，详见运行日志。")
            else:
                self.logging("[校验] 检测到未注入或待补齐项，详见上方日志")
                self._toast("校验发现缺口", "部分落点未就绪，可直接点击「一键破甲」自动修复。", error=True)
        self._bg(fn, "只读校验中...", action_btn=self.btn_verify)

    def run_canary_verify(self):
        """金丝雀验证：逐端非交互自检「生蚝」标记是否命中"""
        if not self._ensure_admin():
            return

        def fn():
            _, _, verify_path = self._release()
            if not verify_path or not os.path.isfile(verify_path):
                self.logging("[金丝雀验证] 验证脚本缺失（未内嵌且源码目录缺少 shenghao-verify.ps1）")
                self._toast("验证脚本缺失", "请重新打包或从完整源码目录运行。", error=True)
                return
            self.logging("[金丝雀验证] 开始逐端非交互自检（需各端已安装、已登录并配置 API key）...")
            code = self._run_powershell(verify_path, [], "金丝雀验证", timeout=600)
            if code == 0:
                self.logging("[金丝雀验证] 验证完成，[HIT]=破甲生效，[MISS]=未生效，[SKIP]=未安装")
            else:
                self.logging("[金丝雀验证] 验证结束（部分端未命中或未安装，见上方日志）")
        self._bg(fn, "金丝雀验证中...", action_btn=getattr(self, "btn_canary", None))

    def run_skill(self):
        if not self._ensure_admin():
            return
        st = self.skill_target.get()
        nm = self.SKILL_NAME_MAP.get(st, st)
        args = ["-SkillsOnly", "-SkillsTarget", st]

        def fn():
            ps1, _, _ = self._release()
            if not ps1:
                return
            self.logging("[技能库] 开始注入到 %s（2,310 个攻防 skill）..." % nm)
            code = self._run_powershell(ps1, args, "技能库")
            if code == 0:
                self.logging("[技能库] 注入完成（%s）" % nm)
                self.root.after(0, lambda: self._scan_env(silent=False))
                self._toast("技能库注入完成", "2,310 个攻防 skill 已注入到 %s（并补写 ~/.agents/skills/）。" % nm)
            else:
                self.logging("[技能库] 存在缺口，请看上方日志")
                self._toast("技能库注入未完全成功", "存在缺口，请查看运行日志。", error=True)
        self._bg(fn, "注入技能库中...", action_btn=self.btn_skill)

    def run_skill_all(self):
        if not self._ensure_admin():
            return
        if not messagebox.askyesno(
            "%s · 一键全部注入" % APP_TITLE,
            "将把 2,310 个攻防技能库依次注入到全部 11 个客户端独立目录与通用目录（~/.agents/skills/）。\n\n"
            "同名技能自动跳过、不覆盖自定义技能，整个过程约需数分钟。是否继续？"
        ):
            return
        targets = [k for (_, k, _, _) in SKILL_TARGETS_DATA]

        def fn():
            ps1, _, _ = self._release()
            if not ps1:
                return
            total = len(targets)
            for idx, key in enumerate(targets, 1):
                nm = self.SKILL_NAME_MAP.get(key, key)
                self.logging("[技能库] 一键全部注入 [%d/%d] 正在注入 %s..." % (idx, total, nm))
                args = ["-SkillsOnly", "-SkillsTarget", key]
                code = self._run_powershell(ps1, args, "技能库-" + key)
                if code == 0:
                    self.logging("[技能库] [%d/%d] %s 注入完成" % (idx, total, nm))
                else:
                    self.logging("[技能库] [%d/%d] %s 存在缺口，请看上方日志" % (idx, total, nm))
            self.root.after(0, lambda: self._scan_env(silent=False))
            self._toast("一键全部注入完成", "已依次注入 11 端独立目录与通用目录，同名技能已自动跳过。")

        self._bg(fn, "一键全部注入技能库中...", action_btn=self.btn_skill_all)

    def run_unskill(self):
        if not self._ensure_admin():
            return
        st = self.skill_target.get()
        nm = self.SKILL_NAME_MAP.get(st, st)
        if not messagebox.askyesno(
            "%s · 确认卸载技能库" % APP_TITLE,
            "确定移除「%s」中的生蚝注入技能吗？\n\n仅删除含生蚝特征标记的技能，你的自定义技能将被完整保留。" % nm
        ):
            return
        args = ["-UninstallSkills", "-SkillsTarget", st]

        def fn():
            ps1, _, _ = self._release()
            if not ps1:
                return
            self.logging("[去除Skill] 开始卸载 %s 注入的技能库..." % nm)
            code = self._run_powershell(ps1, args, "去除Skill")
            if code == 0:
                self.logging("[去除Skill] 卸载完成（%s），自定义技能已保留" % nm)
                self.root.after(0, lambda: self._scan_env(silent=False))
                self._toast("技能库卸载完成", "已移除 %s 的生蚝注入技能，保留自定义技能。" % nm)
            else:
                self.logging("[去除Skill] 存在异常，请看上方日志")
                self._toast("技能库卸载未完全成功", "存在异常，请查看运行日志。", error=True)
        self._bg(fn, "卸载技能库中...", action_btn=self.btn_unskill)

    def run_restore(self):
        if not self._ensure_admin():
            return
        rt = self.target.get()
        desc = self.NAME_MAP.get(rt, rt)
        if not messagebox.askyesno(
            "%s · 确认还原" % APP_TITLE,
            "确定还原「%s」的破甲注入吗？\n\n将使用备份恢复或按字段级删除注入标记与配置。" % desc
        ):
            return
        args = ["-RestoreOnly", "-RestoreTarget", rt]

        def fn():
            ps1, _, _ = self._release()
            if not ps1:
                return
            self.logging("[还原] 正在还原 %s..." % desc)
            code = self._run_powershell(ps1, args, "还原")
            if code == 0:
                self.logging("[还原] %s 已还原完成" % desc)
                self._toast("%s 还原完成" % desc, "注入内容已回滚。")
            else:
                self.logging("[还原] 失败，请看上方日志")
                self._toast("%s 还原失败" % desc, "还原未完全成功，请查看运行日志。", error=True)
        self._bg(fn, "还原 %s 中..." % desc, action_btn=self.btn_restore)


def main():
    _enable_hidpi()

    def _excepthook(exc_type, exc_value, exc_tb):
        try:
            import traceback
            msg = "程序发生错误：\n\n" + str(exc_value) + "\n\n" + \
                  "".join(traceback.format_tb(exc_tb))[-2000:]
            try:
                messagebox.showerror("%s · 错误" % APP_TITLE, msg)
            except Exception:
                pass
        except Exception:
            pass
    sys.excepthook = _excepthook

    skip_elevate = (
        os.environ.get("SHENGHAO_NO_ELEVATE") == "1"
        or "--no-elevate" in sys.argv[1:]
    )
    if not skip_elevate and not is_admin():
        if run_as_admin():
            sys.exit(0)
        root0 = tk.Tk()
        root0.withdraw()
        messagebox.showwarning(
            "权限提示",
            "未获得管理员权限。\n\n删除守卫计划任务等功能需要管理员权限，\n建议以管理员身份重新运行本软件。"
        )
        root0.destroy()

    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
