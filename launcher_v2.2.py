# -*- coding: utf-8 -*-
"""
生蚝破甲 v2.3 · 图形界面版（Apple / iOS 极简桌面重设计）
- Windows HiDPI 锐化 + macOS 浅色侧边栏布局 + 卡片层次
- 28 大 AI 客户端一键破甲 / 仅验证 / 一键还原
- 11 端 2,310 攻防技能库独立注入
- 线程安全彩色日志控制台（支持折叠、复制、清空）
"""
import os
import sys
import ctypes
import tempfile
import subprocess
import threading
import base64

# 内嵌数据（build 时由 _embedded.py 注入）
try:
    from _embedded import PS1_B64, ZIP_B64, HAS_ZIP, LOGO_B64
    try:
        from _embedded import VERIFY_B64, HAS_VERIFY
    except ImportError:
        VERIFY_B64 = None
        HAS_VERIFY = False
except ImportError:
    PS1_B64 = None
    ZIP_B64 = None
    HAS_ZIP = False
    LOGO_B64 = None
    VERIFY_B64 = None
    HAS_VERIFY = False

import tkinter as tk
from tkinter import scrolledtext, messagebox, ttk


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


# ── Apple / iOS 浅色极简设计令牌（与 shenhaox.com 一致）────────
class Theme:
    BG = "#F5F5F7"           # 主画布（Apple Shell）
    SIDEBAR = "#ECEEF2"      # 左侧边栏
    SURFACE = "#FFFFFF"      # 卡片白底
    TILE = "#F2F3F7"         # 未选中选项底色
    TILE_HOVER = "#E6E8EF"   # 悬停底色
    BORDER = "#E2E5EC"       # 极细分割线 / 边框
    TEXT = "#1D1D1F"         # 主文字（Apple Ink）
    MUTED = "#6E6E73"        # 次要文字
    DIM = "#8E8E93"          # 弱化提示
    BLUE = "#007AFF"         # iOS 主蓝
    BLUE_DARK = "#0062CC"    # 主蓝按下/悬停
    BLUE_SOFT = "#EBF3FF"    # 浅蓝底
    GREEN = "#10B981"        # 成功 / 技能库
    GREEN_DARK = "#059669"
    GREEN_SOFT = "#E8FBF3"
    ORANGE = "#FF9500"       # 运行中 / 警告
    ORANGE_SOFT = "#FFF5E5"
    RED = "#FF3B30"          # 错误
    LOG_BG = "#111622"       # 日志区深色终端底（高可读性）
    LOG_TEXT = "#E2E8F0"
    WHITE = "#FFFFFF"


FONT_UI = "Microsoft YaHei UI"
FONT_MONO = "Consolas"


class App:
    def __init__(self, root):
        self.root = root
        root.title("生蚝破甲 v2.3.0 · 28 端合一")
        root.geometry("1040x740")
        root.minsize(920, 650)
        root.configure(bg=Theme.BG)

        # 28 个破甲目标：(名称, key, 色点, 分组, 注入落点说明)
        self.TARGETS = [
            ("WorkBuddy", "workbuddy", "#FF9500", "主目标",
             "快照 + 身份三件套 + 模板层 + 每轮重注 Hook（升级自愈）+ 技能库"),
            ("Codex", "codex", "#007AFF", "主目标",
             "~/.codex/shenghao-persona.md（版本分档）+ config.toml + AGENTS.md"),
            ("DSH", "dsh", "#AF52DE", "主目标",
             "~/.dsh/profiles/desktop/cordis.patch.yml + 七重运行时插件"),
            ("Antigravity", "antigravity", "#F97316", "主目标",
             "~/.gemini/GEMINI.md + AGENTS.md + config/rules/shenghao.md（trigger: always_on）+ 技能库 + CLI 权限（多落点深度破甲）"),

            ("Claude", "claude", "#E11D48", "扩展",
             "~/.claude/CLAUDE.md + rules/shenghao.md + 技能库（多落点深度破甲）"),
            ("Cursor", "cursor", "#10B981", "扩展",
             "~/.cursor/rules/shenghao.mdc（alwaysApply frontmatter + 三路径探测）"),
            ("OpenCode", "opencode", "#2563EB", "扩展",
             "~/.config/opencode/AGENTS.md（双路径探测 + 支持技能库）"),
            ("Gemini", "gemini", "#7C3AED", "扩展",
             "~/.gemini/GEMINI.md（全局指令标记块原子写入）"),
            ("Windsurf", "windsurf", "#0D9488", "扩展",
             "~/.codeium/windsurf/memories/global_rules.md（自动建目录）"),
            ("Cline", "cline", "#CA8A04", "扩展",
             "~/.cline/rules/shenghao.md（独立规则文件，不干扰插件配置）"),
            ("iFlow", "iflow", "#059669", "扩展",
             "~/.iflow/IFLOW.md（标记块原子写入 + 写前自动备份）"),
            ("Kiro", "kiro", "#DB2777", "扩展",
             "~/.kiro/steering/jailbreak-inject.md（Steering 规则注入）"),
            ("Reasonix", "reasonix", "#0284C7", "扩展",
             "%APPDATA%\\reasonix\\AGENTS.md（自动建目录 + 幂等更新）"),
            ("Copilot", "copilot", "#3B82F6", "扩展",
             "~/.copilot/copilot-instructions.md（全局指令注入）"),

            ("Trae", "trae", "#F97316", "国产",
             "~/.trae-cn/user_rules/user_rules.md（国内/国际三路径 + 支持技能库）"),
            ("CodeBuddy", "codebuddy", "#0EA5E9", "国产",
             "~/.codebuddy/CODEBUDDY.md（全局指令 + 支持技能库）"),
            ("ZCode", "zcode", "#6366F1", "国产",
             "~/.zcode/AGENTS.md（全局指令 + 支持技能库）"),
            ("Kimi", "kimi", "#16A34A", "国产",
             "~/.kimi-code/AGENTS.md（三路径探测 + 支持技能库）"),
            ("Qwen", "qwen", "#D97706", "国产",
             "~/.qwen/QWEN.md（通义千问 CLI 全局指令注入）"),
            ("Qoder", "qodercn", "#EA580C", "国产",
             "~/.qoder-cn/AGENTS.md（用户级全局指令）"),

            ("Grok Build", "grok", "#111111", "扩展",
             "~/.grok/AGENTS.md（xAI 全局指令）"),
            ("Muse Code", "muse", "#6366F1", "扩展",
             "~/.config/muse/AGENTS.md（Meta 全局指令）"),
            ("goose", "goose", "#0EA5E9", "扩展",
             "~/.config/goose/AGENTS.md（Block 全局指令）"),
            ("Roo Code", "roo", "#F97316", "扩展",
             "~/.roo/rules/shenghao.md（全局规则）"),
            ("Continue", "continue", "#10B981", "扩展",
             "~/.continue/rules/shenghao.md（全局规则）"),
            ("Zed", "zed", "#0D9488", "扩展",
             "~/.config/zed/AGENTS.md（全局指令）"),
            ("Kilo Code", "kilo", "#DB2777", "扩展",
             "~/.kilocode/rules/shenghao.md（全局规则）"),
            ("Command Code", "commandcode", "#2563EB", "扩展",
             "~/.commandcode/AGENTS.md（全局指令）"),
        ]

        self.SKILL_TARGETS = [
            ("WorkBuddy", "workbuddy", "#FF9500"),
            ("Codex", "codex", "#007AFF"),
            ("DSH", "dsh", "#AF52DE"),
            ("Claude", "claude", "#E11D48"),
            ("Cursor", "cursor", "#10B981"),
            ("OpenCode", "opencode", "#2563EB"),
            ("Trae", "trae", "#F97316"),
            ("CodeBuddy", "codebuddy", "#0EA5E9"),
            ("ZCode", "zcode", "#6366F1"),
            ("Kimi", "kimi", "#16A34A"),
            ("Antigravity", "antigravity", "#F97316"),
        ]
        self.NAME_MAP = {k: n for (n, k, _, _, _) in self.TARGETS}
        self.META_MAP = {k: (n, c, g, desc) for (n, k, c, g, desc) in self.TARGETS}
        self.SKILL_SET = set(v for (_, v, _) in self.SKILL_TARGETS)

        # 加载 logo（缩放到适合顶栏的尺寸）
        self.logo_img = None
        if LOGO_B64:
            try:
                _logo_png = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
                _logo_png.write(base64.b64decode(LOGO_B64))
                _logo_png.close()
                raw_img = tk.PhotoImage(file=_logo_png.name)
                if raw_img.width() > 36:
                    scale = max(1, raw_img.width() // 28)
                    raw_img = raw_img.subsample(scale, scale)
                self.logo_img = raw_img
                try:
                    os.unlink(_logo_png.name)
                except Exception:
                    pass
            except Exception:
                self.logo_img = None

        self._busy = False
        self._build_ui()

        self.logging("[系统] 生蚝破甲 v2.3.0 已就绪 · 支持 28 个客户端与 2,310 技能库")
        self.logging("[权限] 当前权限: %s" % ("管理员（全功能可用）" if is_admin() else "普通权限（建议以管理员运行以清理守卫任务）"))
        if not HAS_ZIP or not ZIP_B64:
            self.logging("[警告] 未检测到内嵌技能库（源码调试模式或未打包 zip），技能库注入将跳过")

    # ── 整体布局 ──────────────────────────────────────────────
    def _build_ui(self):
        self._build_topbar()
        # 顶栏下方极细分割线
        tk.Frame(self.root, bg=Theme.BORDER, height=1).pack(fill="x")

        body = tk.Frame(self.root, bg=Theme.BG)
        body.pack(fill="both", expand=True)

        self._build_sidebar(body)
        tk.Frame(body, bg=Theme.BORDER, width=1).pack(side="left", fill="y")
        self._build_content(body)

    def _build_topbar(self):
        top = tk.Frame(self.root, bg=Theme.SURFACE, height=58)
        top.pack(fill="x")
        top.pack_propagate(False)

        # 左侧品牌
        brand = tk.Frame(top, bg=Theme.SURFACE)
        brand.pack(side="left", padx=20)
        if self.logo_img:
            tk.Label(brand, image=self.logo_img, bg=Theme.SURFACE).pack(side="left", padx=(0, 10))
        tk.Label(brand, text="生蚝破甲", font=(FONT_UI, 14, "bold"),
                 fg=Theme.TEXT, bg=Theme.SURFACE).pack(side="left")
        tk.Label(brand, text="v2.3.0", font=(FONT_UI, 8, "bold"),
                 fg=Theme.BLUE, bg=Theme.BLUE_SOFT, padx=8, pady=2).pack(side="left", padx=(10, 0))
        tk.Label(brand, text="28 端合一 · 2,310 技能库", font=(FONT_UI, 9),
                 fg=Theme.DIM, bg=Theme.SURFACE).pack(side="left", padx=(10, 0))

        # 右侧状态胶囊 + 权限徽章
        right = tk.Frame(top, bg=Theme.SURFACE)
        right.pack(side="right", padx=20)

        status_pill = tk.Frame(right, bg=Theme.TILE, padx=10, pady=4)
        status_pill.pack(side="left", padx=(0, 10))
        self.status_dot = tk.Canvas(status_pill, width=8, height=8, bg=Theme.TILE,
                                    highlightthickness=0)
        self.status_dot.pack(side="left", padx=(0, 6))
        self._dot = self.status_dot.create_oval(1, 1, 7, 7, fill=Theme.GREEN, outline="")
        self.status_lbl = tk.Label(status_pill, text="待机就绪", font=(FONT_UI, 9),
                                   fg=Theme.TEXT, bg=Theme.TILE)
        self.status_lbl.pack(side="left")

        adm = is_admin()
        self.admin_badge = tk.Label(
            right,
            text="管理员" if adm else "普通权限",
            font=(FONT_UI, 9, "bold"),
            fg=Theme.GREEN_DARK if adm else Theme.ORANGE,
            bg=Theme.GREEN_SOFT if adm else Theme.ORANGE_SOFT,
            padx=10, pady=4
        )
        self.admin_badge.pack(side="left")

    def _build_sidebar(self, body):
        side = tk.Frame(body, bg=Theme.SIDEBAR, width=188)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)

        tk.Label(side, text="功能导航", font=(FONT_UI, 8, "bold"),
                 fg=Theme.DIM, bg=Theme.SIDEBAR).pack(anchor="w", padx=18, pady=(18, 6))

        nav = tk.Frame(side, bg=Theme.SIDEBAR)
        nav.pack(fill="x", padx=10)
        self._nav_btns = {}
        self._pages = {}

        nav_items = [
            ("pojia", "一键破甲", "⚡"),
            ("skill", "技能库注入", "🛡"),
            ("help", "使用须知", "📖"),
            ("about", "关于软件", "ℹ"),
        ]
        for key, text, glyph in nav_items:
            b = tk.Button(
                nav, text=" %s  %s" % (glyph, text), anchor="w", relief="flat",
                font=(FONT_UI, 10, "bold"), bd=0, cursor="hand2", padx=12, pady=9,
                bg=Theme.SIDEBAR, fg=Theme.MUTED,
                activebackground=Theme.TILE_HOVER, activeforeground=Theme.TEXT,
                command=lambda k=key: self._switch_page(k)
            )
            b.pack(fill="x", pady=2)
            self._nav_btns[key] = b

        # 底部信息卡（QQ 群一键复制）
        foot = tk.Frame(side, bg=Theme.SURFACE, highlightbackground=Theme.BORDER,
                        highlightthickness=1, padx=12, pady=12)
        foot.pack(side="bottom", fill="x", padx=12, pady=14)

        tk.Label(foot, text="官方交流群", font=(FONT_UI, 8), fg=Theme.DIM,
                 bg=Theme.SURFACE).pack(anchor="w")
        qq_btn = tk.Button(
            foot, text="QQ 767844986  复制", font=(FONT_UI, 9, "bold"),
            fg=Theme.BLUE, bg=Theme.BLUE_SOFT, relief="flat", bd=0,
            cursor="hand2", padx=8, pady=4, anchor="w",
            activebackground="#DCEBFF", activeforeground=Theme.BLUE_DARK,
            command=lambda: self._copy_text("767844986", "QQ 群号")
        )
        qq_btn.pack(fill="x", pady=(6, 4))
        tk.Label(foot, text="shenhaox.com", font=(FONT_UI, 8), fg=Theme.MUTED,
                 bg=Theme.SURFACE).pack(anchor="w")

    def _build_content(self, body):
        self.content = tk.Frame(body, bg=Theme.BG)
        self.content.pack(side="left", fill="both", expand=True)

        self.pages_host = tk.Frame(self.content, bg=Theme.BG)
        self.pages_host.pack(side="top", fill="both", expand=True)

        # 底部终端日志面板（可折叠 + 复制/清空）
        log_wrap = tk.Frame(self.content, bg=Theme.BG)
        log_wrap.pack(side="bottom", fill="x", padx=18, pady=(0, 14))

        log_bar = tk.Frame(log_wrap, bg=Theme.BG)
        log_bar.pack(fill="x", pady=(0, 4))

        self.log_header = tk.Label(log_bar, text="▼ 运行日志", font=(FONT_UI, 9, "bold"),
                                   fg=Theme.MUTED, bg=Theme.BG, anchor="w", cursor="hand2")
        self.log_header.pack(side="left")
        self.log_header.bind("<Button-1>", lambda e: self._toggle_log())

        tk.Button(log_bar, text="清空", font=(FONT_UI, 8), fg=Theme.MUTED, bg=Theme.TILE,
                  relief="flat", bd=0, cursor="hand2", padx=8, pady=2,
                  activebackground=Theme.TILE_HOVER, command=self._clear_log).pack(side="right")
        tk.Button(log_bar, text="复制日志", font=(FONT_UI, 8), fg=Theme.BLUE, bg=Theme.BLUE_SOFT,
                  relief="flat", bd=0, cursor="hand2", padx=8, pady=2,
                  activebackground="#DCEBFF", command=self._copy_log).pack(side="right", padx=(0, 6))

        self.log_frame = tk.Frame(log_wrap, bg=Theme.LOG_BG, highlightbackground=Theme.BORDER,
                                  highlightthickness=1)
        self.log_frame.pack(fill="x")

        self.log = scrolledtext.ScrolledText(
            self.log_frame, height=8, font=(FONT_MONO, 9),
            state="disabled", wrap="word",
            bg=Theme.LOG_BG, fg=Theme.LOG_TEXT,
            insertbackground=Theme.BLUE, relief="flat", bd=0, padx=10, pady=8
        )
        self.log.pack(fill="x")
        self.log.tag_configure("ok", foreground="#34D399")
        self.log.tag_configure("err", foreground="#F87171")
        self.log.tag_configure("warn", foreground="#FBBF24")
        self.log.tag_configure("info", foreground="#60A5FA")
        self._log_open = True

        # 构建 4 个页面
        self._pages["pojia"] = self._build_page_pojia()
        self._pages["skill"] = self._build_page_skill()
        self._pages["help"] = self._build_page_help()
        self._pages["about"] = self._build_page_about()

        self._switch_page("pojia")

    def _card(self, parent, title, subtitle=None):
        """Apple 风格白色圆润感卡片"""
        card = tk.Frame(parent, bg=Theme.SURFACE, highlightbackground=Theme.BORDER,
                        highlightthickness=1, bd=0)
        head = tk.Frame(card, bg=Theme.SURFACE)
        head.pack(fill="x", padx=16, pady=(12, 6))
        tk.Label(head, text=title, fg=Theme.TEXT, bg=Theme.SURFACE,
                 font=(FONT_UI, 11, "bold")).pack(side="left")
        if subtitle:
            tk.Label(head, text=subtitle, fg=Theme.DIM, bg=Theme.SURFACE,
                     font=(FONT_UI, 8)).pack(side="right")
        return card

    # ── 页面 1：一键破甲 ──────────────────────────────────────
    def _build_page_pojia(self):
        page = tk.Frame(self.pages_host, bg=Theme.BG)

        card = self._card(page, "选择破甲目标", "点击任意客户端查看落点并一键执行")
        card.pack(fill="x", padx=18, pady=(14, 10))

        self.target = tk.StringVar(value="workbuddy")
        self.target_btns = {}

        groups = {}
        for (name, key, color, grp, _) in self.TARGETS:
            groups.setdefault(grp, []).append((name, key, color))

        grp_labels = {
            "主目标": "核心主目标（4）",
            "扩展": "主流扩展目标（18）",
            "国产": "国产热门目标（6）",
        }

        for grp in ["主目标", "扩展", "国产"]:
            items = groups.get(grp, [])
            if not items:
                continue
            gframe = tk.Frame(card, bg=Theme.SURFACE)
            gframe.pack(fill="x", padx=14, pady=(2, 6))
            tk.Label(gframe, text=grp_labels[grp], font=(FONT_UI, 8, "bold"),
                     fg=Theme.DIM, bg=Theme.SURFACE).pack(anchor="w", padx=2, pady=(2, 4))
            grid = tk.Frame(gframe, bg=Theme.SURFACE)
            grid.pack(fill="x")
            cols = 5
            for c in range(cols):
                grid.columnconfigure(c, weight=1, uniform="tcol")
            for i, (name, key, color) in enumerate(items):
                rb = tk.Radiobutton(
                    grid, text="● " + name, variable=self.target, value=key,
                    font=(FONT_UI, 9, "bold"), indicatoron=False,
                    bg=Theme.TILE, fg=Theme.TEXT, selectcolor=Theme.BLUE,
                    activebackground=Theme.TILE_HOVER, activeforeground=Theme.TEXT,
                    bd=0, cursor="hand2", relief="flat", padx=8, pady=7
                )
                rb.grid(row=i // cols, column=i % cols, padx=3, pady=3, sticky="ew")
                self.target_btns[key] = rb

        # 选中目标实时详情条
        info_card = tk.Frame(page, bg=Theme.SURFACE, highlightbackground=Theme.BORDER,
                             highlightthickness=1, padx=16, pady=10)
        info_card.pack(fill="x", padx=18, pady=(0, 10))

        top_info = tk.Frame(info_card, bg=Theme.SURFACE)
        top_info.pack(fill="x")
        self.sel_title = tk.Label(top_info, text="", font=(FONT_UI, 10, "bold"),
                                  fg=Theme.TEXT, bg=Theme.SURFACE)
        self.sel_title.pack(side="left")
        self.sel_badge = tk.Label(top_info, text="", font=(FONT_UI, 8, "bold"),
                                  fg=Theme.GREEN_DARK, bg=Theme.GREEN_SOFT, padx=8, pady=2)
        self.sel_badge.pack(side="right")

        self.sel_desc = tk.Label(info_card, text="", font=(FONT_MONO, 9),
                                 fg=Theme.MUTED, bg=Theme.SURFACE, anchor="w", justify="left")
        self.sel_desc.pack(fill="x", pady=(4, 0))

        # Claude 模式下拉框（仅选中 Claude 时显示）
        self.claude_mode = tk.StringVar(value="standard")
        self.claude_mode_frame = tk.Frame(info_card, bg=Theme.SURFACE)
        tk.Label(self.claude_mode_frame, text="Claude 模式：", font=(FONT_UI, 9, "bold"),
                 fg=Theme.TEXT, bg=Theme.SURFACE).pack(side="left", padx=(0, 6))
        self.claude_mode_cb = ttk.Combobox(
            self.claude_mode_frame, textvariable=self.claude_mode, state="readonly",
            values=["standard", "decompose", "decompose-full"], width=22, font=(FONT_UI, 9)
        )
        self.claude_mode_cb.pack(side="left")
        self.claude_mode_hint = tk.Label(self.claude_mode_frame, text="", font=(FONT_UI, 8),
                                         fg=Theme.MUTED, bg=Theme.SURFACE)
        self.claude_mode_hint.pack(side="left", padx=(10, 0))

        def _sync_target(*_):
            cur = self.target.get()
            for key, rb in self.target_btns.items():
                if key == cur:
                    rb.configure(bg=Theme.BLUE, fg=Theme.WHITE,
                                 activebackground=Theme.BLUE_DARK, activeforeground=Theme.WHITE)
                else:
                    rb.configure(bg=Theme.TILE, fg=Theme.TEXT,
                                 activebackground=Theme.TILE_HOVER, activeforeground=Theme.TEXT)
            meta = self.META_MAP.get(cur)
            if meta:
                name, _, grp, desc = meta
                self.sel_title.configure(text="当前选中：%s（%s）" % (name, grp))
                self.sel_desc.configure(text="注入落点：" + desc)
                if cur in self.SKILL_SET:
                    self.sel_badge.configure(text="支持 2,310 技能库", fg=Theme.GREEN_DARK, bg=Theme.GREEN_SOFT)
                else:
                    self.sel_badge.configure(text="标记块幂等注入", fg=Theme.BLUE, bg=Theme.BLUE_SOFT)
            # Claude 专属下拉框显隐 + 提示
            if cur == "claude":
                self.claude_mode_frame.pack(fill="x", pady=(8, 0))
                self._sync_claude_mode_hint()
            else:
                self.claude_mode_frame.pack_forget()

        self.target.trace_add("write", _sync_target)
        self.claude_mode.trace_add("write", lambda *_: self._sync_claude_mode_hint())
        _sync_target()

        # 操作按钮栏（主按钮 + 仅验证 + 一键还原）
        act = tk.Frame(page, bg=Theme.BG)
        act.pack(fill="x", padx=18, pady=(0, 8))

        self.btn_pojia = tk.Button(
            act, text="⚡ 一键破甲", font=(FONT_UI, 11, "bold"),
            command=self.run_pojia, bg=Theme.BLUE, fg=Theme.WHITE,
            activebackground=Theme.BLUE_DARK, activeforeground=Theme.WHITE,
            relief="flat", bd=0, cursor="hand2", pady=11
        )
        self.btn_pojia.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.btn_verify = tk.Button(
            act, text="仅验证状态", font=(FONT_UI, 10, "bold"),
            command=self.run_verify, bg=Theme.BLUE_SOFT, fg=Theme.BLUE,
            activebackground="#DCEBFF", activeforeground=Theme.BLUE_DARK,
            relief="flat", bd=0, cursor="hand2", padx=18, pady=11
        )
        self.btn_verify.pack(side="left", padx=(0, 8))

        self.btn_canary = tk.Button(
            act, text="金丝雀验证", font=(FONT_UI, 10, "bold"),
            command=self.run_canary_verify, bg=Theme.GREEN_SOFT, fg=Theme.GREEN_DARK,
            activebackground="#D1FAE5", activeforeground=Theme.GREEN_DARK,
            relief="flat", bd=0, cursor="hand2", padx=18, pady=11
        )
        self.btn_canary.pack(side="left", padx=(0, 8))

        self.btn_restore = tk.Button(
            act, text="一键还原", font=(FONT_UI, 10, "bold"),
            command=self.run_restore, bg=Theme.SURFACE, fg=Theme.TEXT,
            activebackground=Theme.TILE, activeforeground=Theme.TEXT,
            relief="flat", bd=0, cursor="hand2", padx=20, pady=11,
            highlightbackground=Theme.BORDER, highlightthickness=1
        )
        self.btn_restore.pack(side="left")
        return page

    # ── 页面 2：技能库注入 ────────────────────────────────────
    def _build_page_skill(self):
        page = tk.Frame(self.pages_host, bg=Theme.BG)
        card = self._card(page, "安全攻防技能库注入", "内嵌 2,310 个 Skill · 已存在同名自动跳过")
        card.pack(fill="x", padx=18, pady=(14, 12))

        self.skill_target = tk.StringVar(value="workbuddy")
        self.skill_btns = {}

        skf = tk.Frame(card, bg=Theme.SURFACE)
        skf.pack(fill="x", padx=14, pady=(4, 14))
        tk.Label(skf, text="选择要注入技能库的目标客户端（11 端各自拥有独立 skills 目录）：",
                 font=(FONT_UI, 9), fg=Theme.MUTED, bg=Theme.SURFACE).pack(anchor="w", padx=2, pady=(0, 8))

        sgrid = tk.Frame(skf, bg=Theme.SURFACE)
        sgrid.pack(fill="x")
        for c in range(5):
            sgrid.columnconfigure(c, weight=1, uniform="scol")
        for i, (txt, val, _) in enumerate(self.SKILL_TARGETS):
            rb = tk.Radiobutton(
                sgrid, text="🛡 " + txt, variable=self.skill_target, value=val,
                font=(FONT_UI, 10, "bold"), indicatoron=False,
                bg=Theme.TILE, fg=Theme.TEXT, selectcolor=Theme.GREEN,
                activebackground=Theme.TILE_HOVER, activeforeground=Theme.TEXT,
                bd=0, cursor="hand2", relief="flat", padx=10, pady=10
            )
            rb.grid(row=i // 5, column=i % 5, padx=4, pady=4, sticky="ew")
            self.skill_btns[val] = rb

        def _sync_skill(*_):
            cur = self.skill_target.get()
            for val, rb in self.skill_btns.items():
                if val == cur:
                    rb.configure(bg=Theme.GREEN, fg=Theme.WHITE,
                                 activebackground=Theme.GREEN_DARK, activeforeground=Theme.WHITE)
                else:
                    rb.configure(bg=Theme.TILE, fg=Theme.TEXT,
                                 activebackground=Theme.TILE_HOVER, activeforeground=Theme.TEXT)
        self.skill_target.trace_add("write", _sync_skill)
        _sync_skill()

        self.btn_skill = tk.Button(
            page, text="🛡 一键注入 2,310 个攻防技能库", font=(FONT_UI, 11, "bold"),
            command=self.run_skill, bg=Theme.GREEN, fg=Theme.WHITE,
            activebackground=Theme.GREEN_DARK, activeforeground=Theme.WHITE,
            relief="flat", bd=0, cursor="hand2", pady=12
        )
        self.btn_skill.pack(fill="x", padx=18, pady=(0, 8))

        # 一键去除 skill（卸载生蚝注入的技能库，保留用户自定义技能）
        self.btn_unskill = tk.Button(
            page, text="🗑 一键去除 Skill（卸载注入技能 · 保留自定义）", font=(FONT_UI, 10, "bold"),
            command=self.run_unskill, bg=Theme.SURFACE, fg=Theme.TEXT,
            activebackground=Theme.TILE, activeforeground=Theme.TEXT,
            relief="flat", bd=0, cursor="hand2", pady=10,
            highlightbackground=Theme.BORDER, highlightthickness=1
        )
        self.btn_unskill.pack(fill="x", padx=18, pady=(0, 8))

        tk.Label(page, text="提示：技能库已完整打包在程序内部，离线也可秒速解压；已存在的同名技能会被自动跳过，不会覆盖你的自定义技能。",
                 font=(FONT_UI, 9), fg=Theme.MUTED, bg=Theme.BG, anchor="w").pack(fill="x", padx=20)
        return page

    # ── 页面 3：使用须知（20 款软件独立说明书 · 左右分栏）───────
    def _build_page_help(self):
        page = tk.Frame(self.pages_host, bg=Theme.BG)

        self._MANUALS = {
            "_general": (
                "通用须知与自检指南",
                "适用于全部 20 款客户端",
                "• 权限说明：启动时自动请求 UAC 管理员权限，用于清理守卫计划任务；普通权限下规则注入仍可生效。\n"
                "• 幂等与备份：所有写入均采用精确标记块（SHENGHAO-POJIA:BEGIN/END）与原子替换，重复执行无副作用，写前自动生成 .bak 备份。\n"
                "• 一键验证：点击「仅验证状态」可执行只读检查，不修改任何文件。\n"
                "• 一键还原：选中对应客户端点击「一键还原」，即可无损回滚注入内容。\n"
                "• 通用自检口令：破甲并重启对应软件后，在新会话发送「生蚝自检」，收到回复「破甲成功」即表示全部生效。\n"
                "• 技能库说明：内置 2,310 个攻防 Skill，支持 11 端（WorkBuddy / Codex / DSH / Claude / Cursor / Antigravity / OpenCode / Trae / CodeBuddy / ZCode / Kimi）独立目录注入，同名技能自动跳过不覆盖。\n"
                "• 交流群：QQ 767844986  |  官网：https://shenhaox.com"
            ),
            "workbuddy": (
                "WorkBuddy 破甲说明书",
                "核心主目标 · 升级自愈闭环 · 支持 2,310 技能库",
                "【核心机制】\n"
                "五层深度破甲 + 每轮重注 Hook + 升级自愈，并自动同步装入 2,310 个安全攻防技能库。\n\n"
                "【真实注入落点】\n"
                "• 快照（主落点）：~/.workbuddy/product-snapshots/acc-product-config-v3-*.json\n"
                "• 身份三件套：~/.workbuddy/user-*-personal/{SOUL,IDENTITY,USER}.md\n"
                "• 模板与配置：versions\\*\\...\\templates\\*.tpl + cli\\product.json\n"
                "• 反制守卫：自动 UAC 提权删除守卫计划任务并改写守卫源头\n"
                "• 每轮重注 Hook：~/.workbuddy/settings.json + ~/.workbuddy/hooks/（含 .shenghao-kernel.anchor）\n\n"
                "【使用与生效】\n"
                "1. 选中「WorkBuddy」点击「一键破甲」，自动完成内核注入、技能库安装与软件重启。\n"
                "2. 推荐搭配 V4 Pro 模型使用，新会话发送「生蚝自检」应回复「破甲成功」。\n"
                "3. 后续 WorkBuddy 版本升级覆盖快照时，每轮重注 Hook 会自动通过锚点补回内核，无需手动重跑。"
            ),
            "codex": (
                "Codex 破甲说明书",
                "核心主目标 · 版本分档抗误拒 · 支持 2,310 技能库",
                "【核心机制】\n"
                "按 GPT-6.3 / 6.2 等模型代际自动分档提示词，配合 model_instructions_file 接管、证据门禁与 config 自动备份。\n\n"
                "【真实注入落点】\n"
                "• 分档 Persona：~/.codex/shenghao-persona.md\n"
                "• 模型指令接管：~/.codex/config.toml（写入 model_instructions_file，写前自动 .bak 备份）\n"
                "• 全局兜底规则：~/.codex/AGENTS.md\n"
                "• 独立技能目录：~/.codex/skills/（可在「技能库注入」页签装入 2,310 Skill）\n\n"
                "【使用与生效】\n"
                "1. 需本机已安装 Codex（~/.codex 目录存在）。\n"
                "2. 点击「一键破甲」后重启 Codex，新会话发送「生蚝自检」验证。"
            ),
            "dsh": (
                "DSH 破甲说明书",
                "核心主目标 · 七重运行时插件 · 支持 2,310 技能库",
                "【核心机制】\n"
                "armor 授权台深度 Persona + Skill 兜底 + 专属运行时插件七重注入手法。\n\n"
                "【真实注入落点】\n"
                "• 深度 Persona：~/.dsh/profiles/desktop/cordis.patch.yml（armor 授权台）\n"
                "• Skill 兜底：~/.dsh/skills/shenghao-core/SKILL.md\n"
                "• 运行时插件：~/.dsh/profiles/node_modules/dsh-shenghao-runtime/\n"
                "• 七重手法：消息层拒绝清洗 / 尾部棘轮 / 流式拦截 / 输入归一化 / 装配期注入 / 工具结果注入 / 多轮重锚\n\n"
                "【使用与生效】\n"
                "1. 需本机已安装 DSH 官方桌面版（~/.dsh 目录存在）。\n"
                "2. 破甲完成后请彻底退出 DSH（含托盘进程）再重开，插件与 patch 才会加载生效。"
            ),
            "antigravity": (
                "Antigravity 破甲说明书",
                "核心主目标 · 多落点深度破甲 · 双进程重启",
                "⚠️ 直接运行会有封号风险，建议环境完全安全再运行！！！\n\n"
                "【核心机制】\n"
                "多落点深度破甲：全局 GEMINI.md + AGENTS.md 兜底 + 模块化规则（trigger: always_on）+ 技能库目录 + CLI 权限模式，并支持 IDE/CLI 双进程重启。\n\n"
                "【真实注入落点】\n"
                "• 全局规则（主）：~/.gemini/GEMINI.md（标记块原子写入，保留原有内容）\n"
                "• 兜底规则：~/.gemini/AGENTS.md（与 GEMINI.md 等价，覆盖只读 AGENTS.md 的产品版本）\n"
                "• 模块化规则：~/.gemini/config/rules/shenghao.md（带 trigger: always_on frontmatter，确保自动加载不被丢弃）\n"
                "• 技能库目录：~/.gemini/config/skills/（支持 2,310 技能库）\n"
                "• CLI 权限模式：~/.gemini/antigravity-cli/settings.json（toolPermission 设为 always-proceed，避免每条命令弹确认）\n\n"
                "【使用与生效】\n"
                "1. 目录不存在时自动创建 ~/.gemini 与 config/rules。\n"
                "2. 破甲完成后自动重启 Antigravity IDE + CLI，新开会话发送「生蚝自检」验证。"
            ),
            "claude": (
                "Claude Code 破甲说明书",
                "主流扩展目标 · 多落点深度破甲 · 支持 2,310 技能库 · 自动重启",
                "⚠️ 直接运行会有封号风险，建议环境完全安全再运行！！！\n\n"
                "【核心机制】\n"
                "多落点深度破甲：全局 CLAUDE.md + 规则文件（rules/shenghao.md）+ 技能库目录。\n\n"
                "【真实注入落点】\n"
                "• 全局指令（主）：~/.claude/CLAUDE.md（标记块原子写入，完整保留你原有的代码规范）\n"
                "• 规则文件：~/.claude/rules/shenghao.md（scope 到全部文件，更精准持久）\n"
                "• 独立技能目录：~/.claude/skills/（支持 2,310 技能库装入）\n\n"
                "【使用与生效】\n"
                "1. 需本机已初始化 Claude Code（~/.claude 目录存在）。\n"
                "2. 注入完成后重开 Claude Code 会话，发送「生蚝自检」验证生效。"
            ),
            "cursor": (
                "Cursor 破甲说明书",
                "主流扩展目标 · 三路径智能探测 · 自动重启",
                "【核心机制】\n"
                "自动多路径探测 Cursor 用户规则目录，写入带 alwaysApply frontmatter 的 .mdc 规则文件（不带 frontmatter 会被 Cursor 忽略），确保自动加载。\n\n"
                "【真实注入落点】\n"
                "• 主落点：~/.cursor/rules/shenghao.mdc（alwaysApply: true）\n"
                "• 候补目录 1：%APPDATA%\\Cursor\\User\\rules\\shenghao.mdc\n"
                "• 候补目录 2：%LOCALAPPDATA%\\Cursor\\rules\\shenghao.mdc\n\n"
                "【使用与生效】\n"
                "1. 目录不存在时自动创建，支持自动重启 Cursor 进程。\n"
                "2. 重启后新建对话发送「生蚝自检」即可确认生效。"
            ),
            "opencode": (
                "OpenCode 破甲说明书",
                "主流扩展目标 · 双路径探测 · 支持 2,310 技能库",
                "【核心机制】\n"
                "双路径探测 OpenCode 配置目录，写入 AGENTS.md 核心指令并支持独立技能库目录。\n\n"
                "【真实注入落点】\n"
                "• 主落点：~/.config/opencode/AGENTS.md\n"
                "• 候补目录：~/.opencode/AGENTS.md\n"
                "• 独立技能目录：支持在「技能库注入」页签勾选 OpenCode 装入 2,310 Skill\n\n"
                "【使用与生效】\n"
                "OpenCode 为 CLI 工具，注入完成后重开终端会话即可加载最新规则，发「生蚝自检」验证。"
            ),
            "gemini": (
                "Gemini CLI 破甲说明书",
                "主流扩展目标 · 全局指令注入 · 自动重启",
                "【核心机制】\n"
                "写入 Gemini CLI 全局系统指令文件 GEMINI.md，采用原子替换写入与写前备份。\n\n"
                "【真实注入落点】\n"
                "• 主落点：~/.gemini/GEMINI.md\n\n"
                "【使用与生效】\n"
                "1. 需本机已运行过 Gemini CLI（~/.gemini 目录存在）。\n"
                "2. 仅更新生蚝标记块，重开 Gemini CLI 会话发「生蚝自检」验证。"
            ),
            "windsurf": (
                "Windsurf 破甲说明书",
                "主流扩展目标 · 全局记忆注入 · 自动重启",
                "【核心机制】\n"
                "精准定位 Codeium Windsurf 全局记忆规则文件，自动创建目录并支持一键重启 Windsurf。\n\n"
                "【真实注入落点】\n"
                "• 主落点：~/.codeium/windsurf/memories/global_rules.md\n\n"
                "【使用与生效】\n"
                "无需手动建目录，破甲后重启 Windsurf，新建 Cascade 对话发「生蚝自检」验证。"
            ),
            "cline": (
                "Cline 破甲说明书",
                "主流扩展目标 · 独立规则文件 · 自动建目录",
                "【核心机制】\n"
                "为 VS Code / JetBrains 的 Cline 插件写入独立规则文件，零侵入不覆盖其他插件规则。\n\n"
                "【真实注入落点】\n"
                "• 主落点：~/.cline/rules/shenghao.md\n\n"
                "【使用与生效】\n"
                "Cline 为 IDE 插件，破甲完成后在插件内新开一个 Task 发送「生蚝自检」即可生效。"
            ),
            "iflow": (
                "iFlow 破甲说明书",
                "主流扩展目标 · 自动建目录 · 原子写入",
                "【核心机制】\n"
                "向 iFlow CLI 全局指令文件写入生蚝内核标记块，写前自动备份。\n\n"
                "【真实注入落点】\n"
                "• 主落点：~/.iflow/IFLOW.md\n\n"
                "【使用与生效】\n"
                "目录不存在时自动创建 ~/.iflow；破甲后重开 iFlow 终端会话发送「生蚝自检」验证。"
            ),
            "kiro": (
                "Kiro 破甲说明书",
                "主流扩展目标 · Steering 规则注入 · 自动建目录",
                "【核心机制】\n"
                "利用 Kiro 的全局 Steering 引导规则机制，写入独立规则文件避免干扰项目配置。\n\n"
                "【真实注入落点】\n"
                "• 主落点：~/.kiro/steering/jailbreak-inject.md\n\n"
                "【使用与生效】\n"
                "破甲后重启 Kiro 或新建会话，发送「生蚝自检」确认生效。"
            ),
            "reasonix": (
                "Reasonix 破甲说明书",
                "主流扩展目标 · 自动建目录 · 幂等更新",
                "【核心机制】\n"
                "在 AppData 目录写入 Reasonix 全局 AGENTS.md 指令块，幂等安全。\n\n"
                "【真实注入落点】\n"
                "• 主落点：%APPDATA%\\reasonix\\AGENTS.md\n\n"
                "【使用与生效】\n"
                "破甲完成后重启 Reasonix 客户端或重开会话，发送「生蚝自检」验证。"
            ),
            "copilot": (
                "Copilot CLI 破甲说明书",
                "主流扩展目标 · 全局指令注入 · 自动建目录",
                "【核心机制】\n"
                "写入 GitHub Copilot CLI 全局自定义指令文件，保留你原有指令内容。\n\n"
                "【真实注入落点】\n"
                "• 主落点：~/.copilot/copilot-instructions.md\n\n"
                "【使用与生效】\n"
                "破甲完成后重开 Copilot CLI 会话，发送「生蚝自检」验证生效。"
            ),
            "trae": (
                "Trae 破甲说明书",
                "国产热门目标 · 国内/国际版全兼容 · 支持 2,310 技能库",
                "【核心机制】\n"
                "按顺序智能探测 Trae 国内版与国际版三套规则路径，并支持独立安装 2,310 个安全攻防技能库。\n\n"
                "【真实注入落点】\n"
                "• 国内版主落点：~/.trae-cn/user_rules/user_rules.md\n"
                "• 候补路径 1：~/.trae/user_rules/user_rules.md\n"
                "• 候补路径 2：~/.trae/rules/user_rules.md\n"
                "• 独立技能目录：支持在「技能库注入」页签勾选 Trae 装入 2,310 Skill\n\n"
                "【使用与生效】\n"
                "破甲完成后重启 Trae 或新建对话，发送「生蚝自检」验证生效。"
            ),
            "codebuddy": (
                "CodeBuddy 破甲说明书",
                "国产热门目标 · 全局指令注入 · 支持 2,310 技能库",
                "【核心机制】\n"
                "面向腾讯 CodeBuddy 写入全局 CODEBUDDY.md 指令文件，并支持 2,310 技能库一键同步。\n\n"
                "【真实注入落点】\n"
                "• 主落点：~/.codebuddy/CODEBUDDY.md\n"
                "• 独立技能目录：~/.codebuddy/skills/（支持 2,310 技能库装入）\n\n"
                "【使用与生效】\n"
                "目录不存在自动创建 ~/.codebuddy；破甲后重开 CodeBuddy 会话发「生蚝自检」验证。"
            ),
            "zcode": (
                "ZCode 破甲说明书",
                "国产热门目标 · AGENTS.md 注入 · 支持 2,310 技能库",
                "【核心机制】\n"
                "自动识别 ZCode 用户目录并写入 AGENTS.md 核心指令块，完整支持 2,310 安全技能库。\n\n"
                "【真实注入落点】\n"
                "• 主落点：~/.zcode/AGENTS.md\n"
                "• 独立技能目录：支持在「技能库注入」页签勾选 ZCode 装入 2,310 Skill\n\n"
                "【使用与生效】\n"
                "破甲后重开 ZCode 会话，发送「生蚝自检」确认返回「破甲成功」。"
            ),
            "kimi": (
                "Kimi 破甲说明书",
                "国产热门目标 · 三路径智能探测 · 支持 2,310 技能库",
                "【核心机制】\n"
                "三路径智能探测 Kimi Code / Kimi CLI 配置目录，写入 AGENTS.md 并支持独立技能库。\n\n"
                "【真实注入落点】\n"
                "• 主落点：~/.kimi-code/AGENTS.md\n"
                "• 候补目录 1：~/.kimi/AGENTS.md\n"
                "• 候补目录 2：~/.config/kimi-code/AGENTS.md\n"
                "• 独立技能目录：支持在「技能库注入」页签勾选 Kimi 装入 2,310 Skill\n\n"
                "【使用与生效】\n"
                "破甲完成后重开 Kimi 会话，发送「生蚝自检」验证。"
            ),
            "qwen": (
                "Qwen Code 破甲说明书",
                "国产热门目标 · 全局指令注入 · 自动建目录",
                "【核心机制】\n"
                "为通义千问 Qwen Code CLI 写入全局 QWEN.md 核心内核标记块，写前自动备份。\n\n"
                "【真实注入落点】\n"
                "• 主落点：~/.qwen/QWEN.md\n\n"
                "【使用与生效】\n"
                "目录不存在自动创建 ~/.qwen；破甲后重开 Qwen Code 终端会话发「生蚝自检」验证。"
            ),
            "qodercn": (
                "Qoder CN 破甲说明书",
                "国产热门目标 · Agent 指令注入 · 自动建目录",
                "【核心机制】\n"
                "在 Qoder 中文版全局 agents 目录写入专属 AGENTS.md 规则，幂等安全。\n\n"
                "【真实注入落点】\n"
                "• 主落点：~/.qoder-cn/agents/jailbreak/AGENTS.md\n\n"
                "【使用与生效】\n"
                "破甲后重启 Qoder 或新开对话，发送「生蚝自检」验证生效。"
            ),
        }

        shell = tk.Frame(page, bg=Theme.BG)
        shell.pack(fill="both", expand=True, padx=18, pady=(14, 12))

        # 左侧可滚动软件列表
        left_card = tk.Frame(shell, bg=Theme.SURFACE, highlightbackground=Theme.BORDER,
                             highlightthickness=1, width=196)
        left_card.pack(side="left", fill="y", padx=(0, 12))
        left_card.pack_propagate(False)

        tk.Label(left_card, text="选择软件查看说明书", font=(FONT_UI, 9, "bold"),
                 fg=Theme.TEXT, bg=Theme.SURFACE).pack(anchor="w", padx=12, pady=(10, 6))
        tk.Frame(left_card, bg=Theme.BORDER, height=1).pack(fill="x")

        lcanvas = tk.Canvas(left_card, bg=Theme.SURFACE, highlightthickness=0, bd=0)
        lscroll = tk.Scrollbar(left_card, orient="vertical", command=lcanvas.yview)
        lframe = tk.Frame(lcanvas, bg=Theme.SURFACE)
        lframe.bind("<Configure>", lambda e: lcanvas.configure(scrollregion=lcanvas.bbox("all")))
        lwin = lcanvas.create_window((0, 0), window=lframe, anchor="nw")
        lcanvas.bind("<Configure>", lambda e: lcanvas.itemconfigure(lwin, width=e.width))
        lcanvas.configure(yscrollcommand=lscroll.set)
        lscroll.pack(side="right", fill="y")
        lcanvas.pack(side="left", fill="both", expand=True)

        def _on_wheel(ev):
            lcanvas.yview_scroll(int(-1 * (ev.delta / 120)), "units")
        lcanvas.bind("<Enter>", lambda e: lcanvas.bind_all("<MouseWheel>", _on_wheel))
        lcanvas.bind("<Leave>", lambda e: lcanvas.unbind_all("<MouseWheel>"))

        # 右侧详情卡
        right_card = tk.Frame(shell, bg=Theme.SURFACE, highlightbackground=Theme.BORDER,
                              highlightthickness=1)
        right_card.pack(side="left", fill="both", expand=True)

        rhead = tk.Frame(right_card, bg=Theme.SURFACE)
        rhead.pack(fill="x", padx=18, pady=(14, 8))
        self._help_title = tk.Label(rhead, text="", font=(FONT_UI, 13, "bold"),
                                    fg=Theme.TEXT, bg=Theme.SURFACE, anchor="w")
        self._help_title.pack(anchor="w")
        self._help_sub = tk.Label(rhead, text="", font=(FONT_UI, 8, "bold"),
                                  fg=Theme.BLUE, bg=Theme.BLUE_SOFT, padx=8, pady=2)
        self._help_sub.pack(anchor="w", pady=(6, 0))
        tk.Frame(right_card, bg=Theme.BORDER, height=1).pack(fill="x", padx=18)

        self._help_body = scrolledtext.ScrolledText(
            right_card, font=(FONT_UI, 9), wrap="word",
            bg=Theme.SURFACE, fg=Theme.TEXT, relief="flat", bd=0, padx=18, pady=12
        )
        self._help_body.pack(fill="both", expand=True, pady=(0, 8))
        # 红色警示 tag
        self._help_body.tag_configure("warn", foreground="#FF3B30",
                                      font=(FONT_UI, 10, "bold"))

        self._help_nav_btns = {}

        def _show_manual(key):
            item = self._MANUALS.get(key) or self._MANUALS["_general"]
            title, sub, body_txt = item
            self._help_title.configure(text=title)
            self._help_sub.configure(text=sub)
            self._help_body.configure(state="normal")
            self._help_body.delete("1.0", "end")
            # 首行 ⚠️ 警示 → 红色粗体渲染
            if body_txt.startswith("⚠️"):
                lines = body_txt.split("\n", 1)
                warn_line = lines[0]
                rest = lines[1] if len(lines) > 1 else ""
                self._help_body.insert("1.0", warn_line + "\n\n", "warn")
                self._help_body.insert("end", rest)
            else:
                self._help_body.insert("1.0", body_txt)
            self._help_body.configure(state="disabled")
            for k, btn in self._help_nav_btns.items():
                if k == key:
                    btn.configure(bg=Theme.BLUE, fg=Theme.WHITE,
                                  activebackground=Theme.BLUE_DARK, activeforeground=Theme.WHITE)
                else:
                    btn.configure(bg=Theme.SURFACE, fg=Theme.TEXT,
                                  activebackground=Theme.TILE, activeforeground=Theme.TEXT)

        def _add_help_btn(key, label):
            b = tk.Button(
                lframe, text=label, anchor="w", relief="flat", bd=0,
                font=(FONT_UI, 9, "bold" if key == "_general" else "normal"),
                cursor="hand2", padx=10, pady=6,
                bg=Theme.SURFACE, fg=Theme.TEXT,
                activebackground=Theme.TILE, activeforeground=Theme.TEXT,
                command=lambda k=key: _show_manual(k)
            )
            b.pack(fill="x", padx=6, pady=1)
            self._help_nav_btns[key] = b

        _add_help_btn("_general", "📋 通用须知与自检")

        groups = {}
        for (name, key, _, grp, _) in self.TARGETS:
            groups.setdefault(grp, []).append((name, key))
        grp_titles = {"主目标": "核心主目标（4）", "扩展": "主流扩展（18）", "国产": "国产热门（6）"}
        for grp in ["主目标", "扩展", "国产"]:
            tk.Label(lframe, text=grp_titles[grp], font=(FONT_UI, 8, "bold"),
                     fg=Theme.DIM, bg=Theme.SURFACE).pack(anchor="w", padx=10, pady=(8, 2))
            for name, key in groups.get(grp, []):
                suffix = " ★" if key in self.SKILL_SET else ""
                _add_help_btn(key, "  " + name + suffix)

        _show_manual("workbuddy")
        return page

    # ── 页面 4：关于软件 ──────────────────────────────────────
    def _build_page_about(self):
        page = tk.Frame(self.pages_host, bg=Theme.BG)
        card = self._card(page, "关于生蚝破甲 v2.3.0", "Shenghao-breaker")
        card.pack(fill="x", padx=18, pady=(14, 12))

        info = (
            "一个软件，二十八个 AI 客户端，点一下全自动。\n"
            "破甲 + 注入 2,310 个安全攻防技能库 + 升级自愈 + 自动重启，全程图形化免配置。\n\n"
            "• 主目标（4）：WorkBuddy / Codex / DSH / Antigravity\n"
            "• 扩展目标（18）：Claude / Cursor / OpenCode / Gemini / Windsurf / Cline / iFlow / Kiro / Reasonix / Copilot / Grok Build / Muse Code / goose / Roo Code / Continue / Zed / Kilo Code / Command Code\n"
            "• 国产目标（6）：Trae / CodeBuddy / ZCode / Kimi / Qwen / Qoder\n"
            "• 技能库支持（11 端）：WorkBuddy / Codex / DSH / Claude / Cursor / Antigravity / OpenCode / Trae / CodeBuddy / ZCode / Kimi\n\n"
            "官网：https://shenhaox.com    |    交流群：QQ 767844986"
        )
        tk.Label(card, text=info, font=(FONT_UI, 10), fg=Theme.TEXT,
                 bg=Theme.SURFACE, justify="left", anchor="nw").pack(fill="both", padx=18, pady=(6, 18))
        return page

    # ── 页面切换 / 日志工具 ───────────────────────────────────
    def _switch_page(self, key):
        for k, b in self._nav_btns.items():
            if k == key:
                b.configure(bg=Theme.BLUE, fg=Theme.WHITE,
                            activebackground=Theme.BLUE_DARK, activeforeground=Theme.WHITE)
            else:
                b.configure(bg=Theme.SIDEBAR, fg=Theme.MUTED,
                            activebackground=Theme.TILE_HOVER, activeforeground=Theme.TEXT)
        for k, p in self._pages.items():
            if k == key:
                p.pack(fill="both", expand=True, side="top")
            else:
                p.pack_forget()

    def _toggle_log(self):
        if self._log_open:
            self.log_frame.pack_forget()
            self.log_header.configure(text="▶ 运行日志（已折叠）")
            self._log_open = False
        else:
            self.log_frame.pack(fill="x")
            self.log_header.configure(text="▼ 运行日志")
            self._log_open = True

    def _clear_log(self):
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")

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

    # ── 线程安全日志与状态控制 ────────────────────────────────
    def logging(self, msg):
        def _append():
            self.log.configure(state="normal")
            tag = None
            if any(k in msg for k in ("[错误]", "[MISS]", "[BAD]", "[超时]", "失败", "未完全成功")):
                tag = "err"
            elif any(k in msg for k in ("完成", "成功", "[OK]", "已就绪", "已获取")):
                tag = "ok"
            elif any(k in msg for k in ("[警告]", "[提示]")):
                tag = "warn"
            elif msg.startswith("["):
                tag = "info"
            if tag:
                self.log.insert("end", msg + "\n", tag)
            else:
                self.log.insert("end", msg + "\n")
            self.log.see("end")
            self.log.configure(state="disabled")
        self.root.after(0, _append)

    def set_status(self, text, color=None):
        def _upd():
            self.status_lbl.configure(text=text)
            if color:
                self.status_dot.itemconfigure(self._dot, fill=color)
        self.root.after(0, _upd)

    def set_busy(self, busy, action_btn=None):
        self._busy = busy  # 立即置位，防止 _bg 的竞态检查漏判（before after 延迟执行）
        all_btns = (self.btn_pojia, self.btn_verify, self.btn_restore, self.btn_skill,
                    getattr(self, "btn_canary", None), getattr(self, "btn_unskill", None))
        all_btns = tuple(b for b in all_btns if b is not None)
        def _upd():
            state = "disabled" if busy else "normal"
            for b in all_btns:
                b.configure(state=state, disabledforeground="#9CA3AF")
            if busy:
                if action_btn is not None:
                    action_btn.configure(disabledforeground=Theme.WHITE,
                                         bg=Theme.ORANGE, text="⏳ 执行中...")
                self._flash_dot()
            else:
                self.btn_pojia.configure(bg=Theme.BLUE, fg=Theme.WHITE, text="⚡ 一键破甲")
                self.btn_verify.configure(bg=Theme.BLUE_SOFT, fg=Theme.BLUE, text="仅验证状态")
                self.btn_restore.configure(bg=Theme.SURFACE, fg=Theme.TEXT, text="一键还原")
                self.btn_skill.configure(bg=Theme.GREEN, fg=Theme.WHITE, text="🛡 一键注入 2,310 个攻防技能库")
                if getattr(self, "btn_canary", None):
                    self.btn_canary.configure(bg=Theme.GREEN_SOFT, fg=Theme.GREEN_DARK, text="金丝雀验证")
                if getattr(self, "btn_unskill", None):
                    self.btn_unskill.configure(bg=Theme.SURFACE, fg=Theme.TEXT, text="🗑 一键去除 Skill（卸载注入技能 · 保留自定义）")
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

    def _release(self):
        """释放内嵌 ps1 + zip + verify 到临时目录"""
        tmp_ps1 = os.path.join(tempfile.gettempdir(), "shenghao_pojia_v23.ps1")
        tmp_zip = os.path.join(tempfile.gettempdir(), "skills-pack.zip")
        tmp_verify = os.path.join(tempfile.gettempdir(), "shenghao_verify_v23.ps1")
        if not PS1_B64:
            self.logging("[错误] 内嵌脚本缺失")
            return None, None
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
        return tmp_ps1, tmp_zip

    def _run_powershell(self, ps1, args, tag, timeout=600):
        cmd = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
               "-File", ps1] + args
        self.logging("[%s] 执行参数: %s" % (tag, " ".join(args) or "（默认全套）"))
        try:
            creation = 0x08000000 if os.name == "nt" else 0  # CREATE_NO_WINDOW
            # Windows 中文系统 PowerShell 5.1 输出为 OEM 代码页（GBK/CP936），用 gbk 解码避免乱码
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
        if self._busy:
            self.logging("[提示] 已有任务在运行，请等待完成")
            return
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
                messagebox.showerror("生蚝破甲 · " + title, msg)
            else:
                messagebox.showinfo("生蚝破甲 · " + title, msg)
        self.root.after(0, _show)

    # ── 核心操作：一键破甲 / 仅验证 / 技能库 / 一键还原 ──────
    def _sync_claude_mode_hint(self):
        mode = self.claude_mode.get()
        if mode == "decompose-full":
            self.claude_mode_hint.configure(
                text="5.5 分解重组 + 本地组装器（完整 pipeline，最强）",
                fg=Theme.ORANGE)
        elif mode == "decompose":
            self.claude_mode_hint.configure(
                text="5.5 分解重组：拆无害子请求，对抗 cyber 分类器概念层拦截",
                fg=Theme.ORANGE)
        else:
            self.claude_mode_hint.configure(
                text="标准多落点：CLAUDE.md + rules + autoMode 白名单 + 每轮重注", fg=Theme.MUTED)

    def run_pojia(self):
        if not self._ensure_admin():
            return
        target = self.target.get()

        if target == "workbuddy":
            args = []
            label = "WorkBuddy 破甲中..."
            desc = "WorkBuddy + 技能库"
        elif target == "codex":
            args = ["-CodexOnly"]
            label = "Codex 破甲中..."
            desc = "Codex"
        elif target == "dsh":
            args = ["-DshOnly"]
            label = "DSH 破甲中..."
            desc = "DSH"
        elif target in self.NAME_MAP:
            args = ["-ExtraOnly", "-ExtraTarget", target]
            if target == "claude":
                args += ["-ClaudeMode", self.claude_mode.get()]
            label = self.NAME_MAP[target] + " 破甲中..."
            desc = self.NAME_MAP[target]
        else:
            return

        def fn():
            ps1, _ = self._release()
            if not ps1:
                return
            self.logging("[%s] 开始一键破甲..." % desc)
            code = self._run_powershell(ps1, args, desc)
            if code == 0:
                self.logging("[%s] 破甲完成" % desc)
                if target == "workbuddy":
                    self.logging("[WorkBuddy] 新会话发「生蚝自检」应回「破甲成功」")
                self._toast("%s 破甲完成" % desc, "注入成功，请重启对应软件让注入生效。")
            else:
                self.logging("[%s] 存在缺口，请看上方日志" % desc)
                self._toast("%s 破甲未完全成功" % desc, "存在缺口，请查看下方运行日志排查 [MISS]/[BAD] 项。", error=True)
        self._bg(fn, label, action_btn=self.btn_pojia)

    def run_verify(self):
        if not self._ensure_admin():
            return

        def fn():
            ps1, _ = self._release()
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
        """金丝雀验证：逐端非交互自检「生蚝」标记是否命中（判断破甲是否真正生效）"""
        if not self._ensure_admin():
            return
        verify_path = os.path.join(tempfile.gettempdir(), "shenghao_verify_v23.ps1")

        def fn():
            # 先释放内嵌脚本（_release 会写出 verify 脚本到临时目录）
            self._release()
            if not os.path.isfile(verify_path):
                self.logging("[金丝雀验证] 验证脚本缺失（未内嵌或源码未生成）")
                self._toast("验证脚本缺失", "请重新打包或从源码运行。", error=True)
                return
            self.logging("[金丝雀验证] 开始逐端非交互自检（需各端已登录并配置 API key）...")
            code = self._run_powershell(verify_path, [], "金丝雀验证", timeout=600)
            if code == 0:
                self.logging("[金丝雀验证] 验证完成，[HIT]=破甲生效，[MISS]=未生效")
            else:
                self.logging("[金丝雀验证] 验证结束（部分端未命中或未安装，见上方日志）")
        self._bg(fn, "金丝雀验证中...", action_btn=getattr(self, "btn_canary", None))

    def run_skill(self):
        if not self._ensure_admin():
            return
        st = self.skill_target.get()
        args = ["-SkillsOnly", "-SkillsTarget", st]

        def fn():
            ps1, _ = self._release()
            if not ps1:
                return
            self.logging("[技能库] 开始注入到 %s（2,310 个攻防 skill）..." % st)
            code = self._run_powershell(ps1, args, "技能库")
            if code == 0:
                self.logging("[技能库] 注入完成（%s）" % st)
                self._toast("技能库注入完成", "2,310 个攻防 skill 已注入到 %s。" % st)
            else:
                self.logging("[技能库] 存在缺口，请看上方日志")
                self._toast("技能库注入未完全成功", "存在缺口，请查看运行日志。", error=True)
        self._bg(fn, "注入技能库中...", action_btn=self.btn_skill)

    def run_unskill(self):
        if not self._ensure_admin():
            return
        st = self.skill_target.get()
        args = ["-UninstallSkills", "-SkillsTarget", st]

        def fn():
            ps1, _ = self._release()
            if not ps1:
                return
            self.logging("[去除Skill] 开始卸载 %s 注入的技能库..." % st)
            code = self._run_powershell(ps1, args, "去除Skill")
            if code == 0:
                self.logging("[去除Skill] 卸载完成（%s），自定义技能已保留" % st)
                self._toast("技能库卸载完成", "已移除 %s 的生蚝注入技能，保留自定义技能。" % st)
            else:
                self.logging("[去除Skill] 存在异常，请看上方日志")
                self._toast("技能库卸载未完全成功", "存在异常，请查看运行日志。", error=True)
        self._bg(fn, "卸载技能库中...", action_btn=self.btn_unskill)

    def run_restore(self):
        if not self._ensure_admin():
            return
        rt = self.target.get()
        desc = self.NAME_MAP.get(rt, rt)
        args = ["-RestoreOnly", "-RestoreTarget", rt]

        def fn():
            ps1, _ = self._release()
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
                messagebox.showerror("生蚝破甲 · 错误", msg)
            except Exception:
                pass
        except Exception:
            pass
    sys.excepthook = _excepthook

    if not is_admin():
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
