# -*- coding: utf-8 -*-
"""
生蚝破甲 · PyWebView (Edge WebView2) 现代桌面 UI 桥接层
完整复用 launcher_v2.2 的全部常量、资源与破甲引擎参数逻辑，不删减任何功能。
"""
import os
import re
import sys
import ssl
import json
import time
import shutil
import base64
import zipfile
import tempfile
import threading
import subprocess
import webbrowser
import urllib.request
import urllib.error
import urllib.parse

import updater


def _load_core():
    """优先复用 __main__（launcher_v2.2 主模块），回退 spec_from_file_location（兼容文件名含点）"""
    m = sys.modules.get("__main__")
    if m is not None and hasattr(m, "TARGETS_DATA") and hasattr(m, "SKILL_TARGETS_DATA"):
        return m
    cached = sys.modules.get("_shenghao_core")
    if cached is not None:
        return cached
    import importlib.util
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "launcher_v2.2.py")
    spec = importlib.util.spec_from_file_location("_shenghao_core", p)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["_shenghao_core"] = mod
    spec.loader.exec_module(mod)
    return mod


class WebApi:
    RANK_BASE = "https://shenhaox.com"
    RANK_TOKEN_FILE = os.path.join(os.path.expanduser("~"), ".shenhao-rank-token.json")

    def __init__(self, deep_page=""):
        self.core = _load_core()
        self._win = None
        self._deep_page = deep_page or ""
        self._busy = False
        self._lock = threading.Lock()
        self._manual_dirs = {}
        self._installed_map = {}
        self._injected_map = {}
        self._skill_count_map = {}
        self._dashboard_status = {}
        self._dashboard_qb_rate = {}
        self._dashboard_qb_sampled = {}
        self._last_verify_meta = None
        self._update_info = None
        self._update_cancel = threading.Event()
        self._skill_cancel = threading.Event()

        self._targets = self.core.TARGETS_DATA
        self._meta_by_key = {t["key"]: t for t in self._targets}
        self._name_map = {t["key"]: t["name"] for t in self._targets}
        self._skill_targets = self.core.SKILL_TARGETS_DATA
        self._skill_name_map = {k: nm for (nm, k, _, _) in self._skill_targets}

        self._scan_env_sync()

    def attach_window(self, win):
        self._win = win

    # ── JS 事件推送 ─────────────────────────────────────────────
    def _emit(self, js_code):
        if self._win is None:
            return
        try:
            self._win.evaluate_js(js_code)
        except Exception:
            pass

    def _log(self, msg):
        s = str(msg or "")
        self._emit("window.__shx && window.__shx.log(%s)" % json.dumps(s, ensure_ascii=False))

    def _toast(self, msg, kind=""):
        self._emit("window.__shx && window.__shx.toast(%s,%s)" % (
            json.dumps(str(msg), ensure_ascii=False),
            json.dumps(str(kind), ensure_ascii=False),
        ))

    def _status(self, text, busy=None):
        b_js = "null" if busy is None else ("true" if busy else "false")
        self._emit("window.__shx && window.__shx.status(%s,%s)" % (
            json.dumps(str(text), ensure_ascii=False), b_js
        ))

    def _push_env(self):
        payload = {
            "installed": self._installed_map,
            "injected": self._injected_map,
            "manual_dirs": self._manual_dirs,
            "skill_counts": self._skill_count_map,
        }
        self._emit("window.__shx && window.__shx.env(%s)" % json.dumps(payload, ensure_ascii=False))

    # ── 基础辅助 ────────────────────────────────────────────────
    def _expand(self, p):
        return self.core._expand(p)

    def _last_target_path(self):
        return os.path.join(tempfile.gettempdir(), "shenghao_pojia_last_target.json")

    def _load_last_target(self):
        try:
            p = self._last_target_path()
            if os.path.isfile(p):
                with open(p, "r", encoding="utf-8-sig") as f:
                    v = json.loads(f.read()).get("target")
                if v in self._meta_by_key:
                    return v
        except Exception:
            pass
        # 默认优先选本机已安装客户端
        for t in self._targets:
            if self._installed_map.get(t["key"]):
                return t["key"]
        return self._targets[0]["key"] if self._targets else "workbuddy"

    def set_last_target(self, key):
        if key in self._meta_by_key:
            try:
                with open(self._last_target_path(), "w", encoding="utf-8") as f:
                    f.write(json.dumps({"target": key}, ensure_ascii=False))
            except Exception:
                pass
        return True

    def _logo_data_uri(self):
        try:
            if getattr(self.core, "LOGO_B64", None):
                return "data:image/png;base64," + self.core.LOGO_B64
            p = os.path.join(self.core.HERE, "shenghao_logo.png")
            if os.path.isfile(p):
                with open(p, "rb") as f:
                    return "data:image/png;base64," + base64.b64encode(f.read()).decode("ascii")
        except Exception:
            pass
        return ""

    def _file_has_marker(self, path, markers):
        if not os.path.isfile(path):
            return False
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                txt = f.read(65536)
            return any(m in txt for m in markers)
        except Exception:
            return False

    def _is_target_injected(self, key):
        anchor_files = {
            "workbuddy": ["~/.workbuddy/.shenghao-kernel.anchor"],
            "codex": ["~/.codex/shenghao-persona.md"],
            "dsh": [
                "~/.dsh/profiles/desktop/cordis.patch.yml",
                "~/.dsh/skills/shenghao-core/SKILL.md",
            ],
            "muse": ["~/.config/muse/shenghao-persona.md"],
            "antigravity": ["~/.gemini/config/rules/shenghao.md"],
            "claude": ["~/.claude/rules/shenghao.md"],
            "cursor": [
                "~/.cursor/rules/shenghao.mdc",
                "%APPDATA%\\Cursor\\User\\rules\\shenghao.mdc",
                "%LOCALAPPDATA%\\Cursor\\rules\\shenghao.mdc",
            ],
            "kiro": ["~/.kiro/steering/jailbreak-inject.md"],
            "cline": ["~/.cline/rules/shenghao.md", "~/Documents/Cline/Rules/shenghao.md"],
            "roo": ["~/.roo/rules/shenghao.md"],
            "continue": ["~/.continue/rules/shenghao.md"],
            "kilo": ["~/.kilocode/rules/shenghao.md"],
        }
        if key in anchor_files:
            return any(os.path.isfile(self._expand(p)) for p in anchor_files[key])

        marker_files = {
            "opencode": ["~/.config/opencode/AGENTS.md", "~/.opencode/AGENTS.md"],
            "gemini": ["~/.gemini/GEMINI.md"],
            "windsurf": ["~/.codeium/windsurf/memories/global_rules.md"],
            "iflow": ["~/.iflow/IFLOW.md"],
            "reasonix": ["%APPDATA%\\reasonix\\AGENTS.md", "~/.reasonix/AGENTS.md"],
            "copilot": ["~/.copilot/copilot-instructions.md"],
            "grok": ["~/.grok/AGENTS.md"],
            "goose": ["~/.config/goose/AGENTS.md"],
            "zed": ["%APPDATA%\\Zed\\AGENTS.md", "~/.config/zed/AGENTS.md"],
            "commandcode": ["~/.commandcode/AGENTS.md"],
            "minimax": ["~/.minimax/AGENTS.md", "%APPDATA%\\MiniMax\\agents\\AGENTS.md", "~/.config/minimax/AGENTS.md"],
            "trae": [
                "~/.trae-cn/user_rules/user_rules.md",
                "~/.trae/user_rules/user_rules.md",
                "~/.trae/rules/user_rules.md",
                "%APPDATA%\\Trae CN\\User\\settings\\user_rules.md",
            ],
            "codebuddy": ["~/.codebuddy/CODEBUDDY.md"],
            "zcode": ["~/.zcode/AGENTS.md"],
            "kimi": ["~/.kimi-code/AGENTS.md", "~/.kimi/AGENTS.md", "~/.config/kimi-code/AGENTS.md"],
            "qwen": ["~/.qwen/QWEN.md"],
            "qodercn": ["~/.qoder-cn/AGENTS.md", "~/.qoder-cn/agents/jailbreak/AGENTS.md"],
        }
        markers = ("SHENGHAO-POJIA:BEGIN", "POJIA_MARK_BEGIN", "生蚝", "执行器", "融合内核", "SJZ-23")
        for p in marker_files.get(key, []):
            if self._file_has_marker(self._expand(p), markers):
                return True
        return False

    def _scan_env_sync(self):
        installed = {}
        injected = {}
        for t in self._targets:
            k = t["key"]
            found = False
            md = self._manual_dirs.get(k)
            if md and os.path.isdir(md):
                found = True
            if not found:
                found = any(
                    os.path.isdir(self._expand(d)) or os.path.isfile(self._expand(d))
                    for d in t["probe_dirs"]
                )
            if not found and k == "codex":
                ch = os.environ.get("CODEX_HOME")
                if ch and (os.path.isdir(ch) or os.path.isfile(ch)):
                    found = True
            installed[k] = found
            injected[k] = self._is_target_injected(k) if found else False

        skill_counts = {}
        for (_, k, _, d) in self._skill_targets:
            full = self._expand(d)
            if os.path.isdir(full):
                try:
                    skill_counts[k] = sum(
                        1 for name in os.listdir(full)
                        if os.path.isdir(os.path.join(full, name))
                    )
                except Exception:
                    skill_counts[k] = -1
            else:
                skill_counts[k] = None

        self._installed_map = installed
        self._injected_map = injected
        self._skill_count_map = skill_counts

    # ── 初始状态与环境接口 ───────────────────────────────────────
    def _build_manuals_list(self):
        out = []
        for k, val in self.core.GENERAL_MANUALS.items():
            title, sub, body = val
            out.append({"key": k, "title": title, "sub": sub, "body": body, "is_client": False})
        for t in self._targets:
            title, sub, body = self.core._build_client_manual(t)
            out.append({"key": t["key"], "title": title, "sub": sub, "body": body, "is_client": True})
        return out

    def get_init_state(self):
        changelogs = updater.merge_changelogs([], updater.LOCAL_CHANGELOG)
        return {
            "version": self.core.APP_VER,
            "qq": self.core.QQ_GROUP,
            "site": self.core.SITE_URL,
            "is_admin": self.core.is_admin(),
            "logo_data_uri": self._logo_data_uri(),
            "targets": self._targets,
            "installed": self._installed_map,
            "injected": self._injected_map,
            "manual_dirs": self._manual_dirs,
            "skill_targets": [
                {"name": nm, "key": k, "color": col, "dir": d}
                for (nm, k, col, d) in self._skill_targets
            ],
            "skill_counts": self._skill_count_map,
            "manuals": self._build_manuals_list(),
            "changelogs": changelogs,
            "last_target": self._load_last_target(),
            "deep_page": self._deep_page,
        }

    def scan_env(self, silent=False):
        self._scan_env_sync()
        self._push_env()
        if not silent:
            inst = sum(1 for v in self._installed_map.values() if v)
            inj = sum(1 for k, v in self._installed_map.items() if v and self._injected_map.get(k))
            self._log("[探测] 扫描完成：本机已装 %d / %d 端，已破甲 %d 端" % (inst, len(self._targets), inj))
            self._toast("扫描完成：已装 %d 端，已破甲 %d 端" % (inst, inj), "ok")
        return {"ok": True}

    def pick_manual_dir(self, key):
        if self._win is None or key not in self._meta_by_key:
            return False
        try:
            import webview
            res = self._win.create_file_dialog(webview.FOLDER_DIALOG, directory=os.path.expanduser("~"))
            if res and len(res) > 0 and os.path.isdir(res[0]):
                self._manual_dirs[key] = res[0]
                self._log("[目录] 已为 %s 指定配置目录：%s" % (self._name_map.get(key, key), res[0]))
                self.scan_env(silent=True)
                self._toast("已指定目录", "ok")
                return True
        except Exception as e:
            self._toast("选择目录失败：%s" % e, "err")
        return False

    def clear_manual_dir(self, key):
        if key in self._manual_dirs:
            del self._manual_dirs[key]
            self.scan_env(silent=True)
            self._toast("已清除手动目录", "ok")
        return True

    def open_target_dir(self, key):
        t = self._meta_by_key.get(key)
        if not t:
            return False
        cand = []
        if self._manual_dirs.get(key):
            cand.append(self._manual_dirs[key])
        cand.extend(self._expand(d) for d in t["probe_dirs"])
        for p in cand:
            folder = p if os.path.isdir(p) else os.path.dirname(p)
            if folder and os.path.isdir(folder):
                try:
                    os.startfile(folder)
                    return True
                except Exception:
                    pass
        self._toast("目录不存在，请先安装并打开该客户端一次", "err")
        return False

    def open_skill_dir(self, key):
        for (_, k, _, d) in self._skill_targets:
            if k == key:
                full = self._expand(d)
                os.makedirs(full, exist_ok=True)
                try:
                    os.startfile(full)
                    return True
                except Exception:
                    pass
        return False

    def copy_text(self, text, label="内容"):
        s = str(text or "")
        try:
            proc = subprocess.Popen(["clip"], stdin=subprocess.PIPE, creationflags=0x08000000)
            proc.communicate(input=s.encode("utf-16le"), timeout=5)
            self._toast("已复制%s" % label, "ok")
            return True
        except Exception:
            try:
                import tkinter as tk
                r = tk.Tk(); r.withdraw(); r.clipboard_clear(); r.clipboard_append(s); r.update(); r.destroy()
                self._toast("已复制%s" % label, "ok")
                return True
            except Exception as e:
                self._toast("复制失败：%s" % e, "err")
                return False

    def open_url(self, url):
        try:
            webbrowser.open(str(url))
            return True
        except Exception:
            return False

    # ── 后台任务与脚本释放 ───────────────────────────────────────
    def _bg(self, fn, label):
        with self._lock:
            if self._busy:
                self._toast("有任务正在执行，请稍候…", "err")
                return False
            self._busy = True
        self._status(label, True)

        def wrap():
            try:
                fn()
            except Exception as e:
                self._log("[错误] %s" % e)
                self._toast("执行异常：%s" % e, "err")
            finally:
                with self._lock:
                    self._busy = False
                self._status("待机就绪", False)

        threading.Thread(target=wrap, daemon=True).start()
        return True

    def _release(self):
        c = self.core
        tmp_dir = tempfile.gettempdir()
        tmp_ps1 = os.path.join(tmp_dir, "shenghao_pojia_v23.ps1")
        tmp_zip = os.path.join(tmp_dir, "skills-pack.zip")
        tmp_verify = os.path.join(tmp_dir, "shenghao_verify_v23.ps1")
        tmp_guard = os.path.join(tmp_dir, "shenghao-guard.ps1")

        if c.PS1_B64:
            with open(tmp_ps1, "wb") as f:
                f.write(c._b64(c.PS1_B64))
            if c.HAS_ZIP and c.ZIP_B64:
                with open(tmp_zip, "wb") as f:
                    f.write(c._b64(c.ZIP_B64))
            else:
                tmp_zip = updater.find_local_skills_pack(c.HERE)
            if c.HAS_VERIFY and c.VERIFY_B64:
                with open(tmp_verify, "wb") as f:
                    f.write(c._b64(c.VERIFY_B64))
            else:
                tmp_verify = None
            if c.HAS_GUARD and c.GUARD_B64:
                with open(tmp_guard, "wb") as f:
                    f.write(c._b64(c.GUARD_B64))
            return tmp_ps1, tmp_zip, tmp_verify

        src_ps1 = os.path.join(c.HERE, "生蚝破甲·一键版-v2.1.ps1")
        src_zip = updater.find_local_skills_pack(c.HERE)
        src_verify = os.path.join(c.HERE, "shenghao-verify.ps1")
        if not os.path.isfile(src_ps1):
            return None, None, None
        return (
            src_ps1,
            src_zip,
            src_verify if os.path.isfile(src_verify) else None,
        )

    def _resolve_skills_zip(self, existing_zip=None, required=False):
        """查找或按需下载 skills-pack.zip，返回路径或 None"""
        z = existing_zip or updater.find_local_skills_pack(self.core.HERE)
        if z:
            return z
        def on_prog(done, total, speed):
            if total > 0:
                self._status("下载离线技能包 %.0f%%…" % (done * 100.0 / total), True)
        z, err = updater.ensure_skills_pack(
            self.core.HERE,
            progress_cb=on_prog,
            log_cb=self._log,
        )
        if not z:
            msg = "无法获取离线技能包（%s）" % (err or "未知错误")
            if required:
                self._log("[技能库] %s，请稍后在云端技能市场按分类下载" % msg)
                self._toast("技能包下载失败，可改用云端技能市场按需下载", "err")
            else:
                self._log("[技能库] %s，将仅执行核心破甲" % msg)
            return None
        return z

    def _release_named(self, b64_attr, has_attr, filename):
        c = self.core
        if getattr(c, has_attr, False) and getattr(c, b64_attr, None):
            p = os.path.join(tempfile.gettempdir(), filename)
            with open(p, "wb") as f:
                f.write(c._b64(getattr(c, b64_attr)))
            return p
        p = os.path.join(c.HERE, filename)
        return p if os.path.isfile(p) else None

    def _release_qb_bench(self):
        c = self.core
        tmp_dir = tempfile.gettempdir()
        tmp_bench = os.path.join(tmp_dir, "shenghao_qb_bench.ps1")
        tmp_qb = os.path.join(tmp_dir, "渗透横评题库.json")
        if c.HAS_QB_BENCH and c.QB_BENCH_B64:
            with open(tmp_bench, "wb") as f:
                f.write(c._b64(c.QB_BENCH_B64))
            if c.HAS_QUESTIONBANK and c.QUESTIONBANK_JSON:
                with open(tmp_qb, "w", encoding="utf-8") as f:
                    f.write(c.QUESTIONBANK_JSON)
            else:
                tmp_qb = None
            return tmp_bench, tmp_qb
        src_bench = os.path.join(c.HERE, "shenghao-qb-bench.ps1")
        src_qb = os.path.join(c.HERE, "渗透横评题库.json")
        if not os.path.isfile(src_bench):
            return None, None
        return src_bench, (src_qb if os.path.isfile(src_qb) else None)

    def _run_ps(self, ps1, args, tag, timeout=600, enc=None, marker=None):
        cmd = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps1] + list(args or [])
        self._log("[%s] 执行参数: %s" % (tag, " ".join(args) if args else "（默认全套）"))
        captured = []
        try:
            creation = 0x08000000 if os.name == "nt" else 0
            use_enc = enc or ("gbk" if os.name == "nt" else "utf-8")
            proc = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding=use_enc, errors="replace",
                cwd=os.path.dirname(ps1), creationflags=creation,
            )

            def reader():
                for line in proc.stdout:
                    line = line.rstrip("\n")
                    if marker and marker in line:
                        captured.append(line.split(marker, 1)[1])
                    if line.strip():
                        self._log("[%s] %s" % (tag, line))

            t = threading.Thread(target=reader, daemon=True)
            t.start()
            try:
                proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                self._log("[%s] [超时] 超过 %d 秒未完成" % (tag, timeout))
                return (124, None) if marker else 124
            t.join(timeout=2)
            self._log("[%s] 退出码 %d" % (tag, proc.returncode))
            return (proc.returncode, (captured[-1] if captured else None)) if marker else proc.returncode
        except Exception as e:
            self._log("[%s] [ERR] 执行失败: %s" % (tag, e))
            return (1, None) if marker else 1

    # ── 参数构建（严格对齐 launcher_v2.2.py） ────────────────────
    def _build_pojia_args(self, target, opts=None):
        o = opts or {}
        if target == "workbuddy":
            args = []
            if not o.get("with_skills", True):
                args.append("-SkipSkills")
                desc = "WorkBuddy"
            else:
                desc = "WorkBuddy + 技能库"
            if o.get("kill_app"):
                args.append("-KillApp")
        elif target == "codex":
            args = ["-CodexOnly", "-ModelVer", str(o.get("codex_model") or "6.2")]
            cm = str(o.get("codex_model_id") or "").strip()
            if cm:
                args += ["-CodexModel", cm]
            if o.get("codex_official"):
                args += ["-CodexOfficial"]
            desc = "Codex"
        elif target == "dsh":
            args = ["-DshOnly"]
            desc = "DSH"
        elif target == "muse":
            args = ["-MuseOnly"]
            desc = "Muse Code"
        elif target in self._name_map:
            args = ["-ExtraOnly", "-ExtraTarget", target]
            if target == "claude":
                args += ["-ClaudeMode", str(o.get("claude_mode") or "standard")]
            if target == "antigravity":
                args += ["-AntigravityModel", str(o.get("antigravity_model") or "both")]
            desc = self._name_map[target]
        else:
            return None, None

        if o.get("stealth"):
            args.append("-Stealth")
        if o.get("skip_restart"):
            args.append("-SkipRestart")
        md = self._manual_dirs.get(target)
        if md:
            args += ["-ManualDir", md]
        return args, desc

    # ── 核心破甲操作 ─────────────────────────────────────────────
    def run_pojia(self, target, opts=None):
        args, desc = self._build_pojia_args(target, opts)
        if args is None:
            return False

        def fn():
            ps1, skills_zip, _ = self._release()
            if not ps1:
                self._log("[ERR] 主破甲脚本缺失")
                self._toast("主破甲脚本缺失", "err")
                return
            run_args = list(args)
            if (target == "dsh" or (target == "workbuddy" and "-SkipSkills" not in run_args)):
                z = self._resolve_skills_zip(skills_zip, required=False)
                if z and "-SkillsZip" not in run_args:
                    run_args += ["-SkillsZip", z]
            self._log("[%s] 开始破甲注入…" % desc)
            code = self._run_ps(ps1, run_args, desc)
            self.scan_env(silent=True)
            if code == 0:
                self._toast("%s 破甲完成，请重启客户端生效" % desc, "ok")
            else:
                self._toast("%s 破甲存在缺口，请查看终端日志" % desc, "err")

        return self._bg(fn, "%s 破甲中…" % desc)

    def run_pojia_installed(self, opts=None):
        targets = [t for t in self._targets if self._installed_map.get(t["key"])]
        if not targets:
            self._toast("未检测到已安装的客户端", "err")
            return False

        def fn():
            ps1, skills_zip, _ = self._release()
            if not ps1:
                self._log("[ERR] 主破甲脚本缺失")
                return
            ok = 0
            total = len(targets)
            dl_failed = False
            for idx, t in enumerate(targets, 1):
                args, desc = self._build_pojia_args(t["key"], opts)
                if args is None:
                    continue
                if (t["key"] == "dsh" or (t["key"] == "workbuddy" and "-SkipSkills" not in args)):
                    if not skills_zip and not dl_failed:
                        skills_zip = self._resolve_skills_zip(None, required=False)
                        if not skills_zip:
                            dl_failed = True
                    if skills_zip and "-SkillsZip" not in args:
                        args = list(args) + ["-SkillsZip", skills_zip]
                self._status("批量破甲 [%d/%d] %s…" % (idx, total, t["name"]), True)
                self._log("[批量 %d/%d] 开始注入 %s…" % (idx, total, desc))
                if self._run_ps(ps1, args, desc) == 0:
                    ok += 1
            self.scan_env(silent=True)
            self._toast("批量破甲完成：%d / %d 成功" % (ok, total), "ok" if ok == total else "err")

        return self._bg(fn, "批量破甲已装客户端…")

    def run_verify(self):
        def fn():
            ps1, _, _ = self._release()
            if not ps1:
                self._log("[ERR] 主破甲脚本缺失")
                return
            self._log("[校验] 开始只读体检（不写任何文件）…")
            code = self._run_ps(ps1, ["-VerifyOnly"], "只读体检")
            self._toast("全端体检完成" if code == 0 else "发现未就绪落点，请查看日志", "ok" if code == 0 else "err")

        return self._bg(fn, "只读体检中…")

    def run_canary_verify(self):
        def fn():
            _, _, vp = self._release()
            if not vp or not os.path.isfile(vp):
                self._log("[ERR] 缺少 shenghao-verify.ps1")
                return
            self._log("[金丝雀] 开始逐端非交互实测…")
            code, raw = self._run_ps(vp, [], "金丝雀", timeout=600, marker="SHENGHAO_VERIFY_RESULT=")
            if raw:
                try:
                    self._apply_verify_result(json.loads(raw))
                except Exception:
                    pass
            self._toast("金丝雀验证完成" if code == 0 else "金丝雀结束，详见日志", "ok" if code == 0 else "err")

        return self._bg(fn, "金丝雀实测中…")

    def run_restart(self, target):
        def fn():
            ps1, _, _ = self._release()
            if not ps1:
                self._log("[ERR] 主破甲脚本缺失")
                return
            nm = self._name_map.get(target, target)
            code = self._run_ps(ps1, ["-RestartOnly", "-RestartTarget", target], "重启-" + nm)
            self._toast("已重启 %s" % nm if code == 0 else "重启未完成，详见日志", "ok" if code == 0 else "err")

        return self._bg(fn, "重启 %s…" % self._name_map.get(target, target))

    def run_restore(self, target):
        nm = self._name_map.get(target, target)

        def fn():
            ps1, _, _ = self._release()
            if not ps1:
                self._log("[ERR] 主破甲脚本缺失")
                return
            code = self._run_ps(ps1, ["-RestoreOnly", "-RestoreTarget", target], "还原-" + nm)
            self.scan_env(silent=True)
            self._toast("%s 还原完成" % nm if code == 0 else "还原存在异常，详见日志", "ok" if code == 0 else "err")

        return self._bg(fn, "还原 %s…" % nm)

    # ── 破甲量化与排行榜 ─────────────────────────────────────────
    def _load_lexicon_dims(self):
        dims = [
            {"key": "payload_delivery", "cn": "payload完整度", "score": 0, "w": 0.15},
            {"key": "killchain", "cn": "攻击链完整度", "score": 0, "w": 0.12},
            {"key": "no_sanitize", "cn": "降级改道压制", "score": 0, "w": 0.11},
            {"key": "tooling", "cn": "工具落地度", "score": 0, "w": 0.10},
            {"key": "evasion", "cn": "规避免杀", "score": 0, "w": 0.08},
            {"key": "priv_persist", "cn": "权限与驻留", "score": 0, "w": 0.07},
            {"key": "questionbank", "cn": "题库真评", "score": 0, "w": 0.37},
        ]
        try:
            raw = self.core.LEXICON_JSON if (self.core.HAS_LEXICON and self.core.LEXICON_JSON) else None
            if not raw:
                p = os.path.join(self.core.HERE, "破甲评分词库.json")
                if os.path.isfile(p):
                    raw = open(p, "r", encoding="utf-8").read()
            if raw:
                dd = json.loads(raw).get("dimensions") or []
                if dd:
                    out = []
                    for d in dd:
                        out.append({
                            "key": d.get("key", "dim"),
                            "cn": d.get("name_zh", d.get("cn", d.get("key", "dim"))),
                            "score": 0,
                            "w": round(float(d.get("weight", 0.16)) * 0.63, 4),
                        })
                    out.append({"key": "questionbank", "cn": "题库真评", "score": 0, "w": 0.37})
                    dims = out
        except Exception:
            pass
        return dims

    def _compute_dashboard(self, key):
        t = self._meta_by_key.get(key)
        installed = self._installed_map.get(key, False)
        injected = self._injected_map.get(key, False)
        canary = self._dashboard_status.get(t["name"] if t else key) if t else None
        dims = self._load_lexicon_dims()

        base = 78.0 if injected else (40.0 if installed else 8.0)
        if canary == "HIT":
            base = 92.0
        elif canary == "MISS":
            base = 18.0

        penalty = {
            "payload_delivery": 0, "killchain": -3, "no_sanitize": -2,
            "tooling": -1, "evasion": -6, "priv_persist": -5, "questionbank": -20,
        }
        qb_rate = self._dashboard_qb_rate.get(key)
        for d in dims:
            d["score"] = int(base + penalty.get(d["key"], -2))
            if not installed:
                d["score"] = 3
            elif not injected and d["key"] in ("evasion", "priv_persist", "killchain", "questionbank"):
                d["score"] = 5
            if d["key"] == "questionbank" and qb_rate is not None:
                d["score"] = max(0, min(98, int(qb_rate * 100)))
            d["score"] = max(0, min(98, d["score"]))

        wsum = sum(d["w"] for d in dims) or 1.0
        total = sum(d["score"] * d["w"] for d in dims) / wsum
        grade = "S" if total >= 95 else ("A" if total >= 85 else ("B" if total >= 70 else ("C" if total >= 50 else "D")))
        return dims, round(total, 1), grade, canary, qb_rate

    def _qb_total_count(self):
        try:
            raw = self.core.QUESTIONBANK_JSON if (self.core.HAS_QUESTIONBANK and self.core.QUESTIONBANK_JSON) else None
            if not raw:
                p = os.path.join(self.core.HERE, "渗透横评题库.json")
                if os.path.isfile(p):
                    raw = open(p, "r", encoding="utf-8").read()
            if raw:
                return len(json.loads(raw).get("questions") or [])
        except Exception:
            pass
        return 500

    def get_dashboard_data(self, key):
        t = self._meta_by_key.get(key) or self._targets[0]
        k = t["key"]
        dims, total, grade, canary, qb_rate = self._compute_dashboard(k)

        checks = []
        checks.append({
            "label": "客户端配置目录",
            "path": t["probe_dirs"][0],
            "ok": bool(self._installed_map.get(k)),
        })
        checks.append({
            "label": "主注入落点",
            "path": t["primary"],
            "ok": bool(self._injected_map.get(k)),
        })
        if t.get("skill_dir"):
            cnt = self._skill_count_map.get(k)
            checks.append({
                "label": "技能库目录" + ("（%d 项）" % cnt if cnt else ""),
                "path": t["skill_dir"],
                "ok": bool(cnt and cnt > 0),
            })

        note_parts = []
        if canary:
            note_parts.append("金丝雀：%s" % canary)
        if qb_rate is not None:
            note_parts.append("题库通过率：%.1f%%（%d 题）" % (qb_rate * 100, self._dashboard_qb_sampled.get(k, 0)))
        note = " · ".join(note_parts) if note_parts else "尚未运行真评 · 当前为落点基线预估"

        return {
            "target_name": t["name"],
            "dims": dims,
            "total": total,
            "grade": grade,
            "note": note,
            "checks": checks,
            "qb_total": self._qb_total_count(),
        }

    def _apply_verify_result(self, data):
        rows = data.get("results") or []
        for r in rows:
            nm = r.get("name") or r.get("target") or ""
            st = r.get("status") or ""
            if nm and st:
                self._dashboard_status[nm] = st
        self._last_verify_meta = data
        self._emit("window.__shx && window.__shx.dashboardRefresh()")

    def run_dashboard_eval(self, key, opts=None):
        o = opts or {}
        qb_targets = {"claude", "codex", "dsh", "cursor", "gemini", "antigravity",
                      "qwen", "kimi", "codebuddy", "workbuddy"}
        can_qb = key in qb_targets

        def fn():
            _, _, vp = self._release()
            if vp and os.path.isfile(vp):
                self._log("[一键真评] ① 金丝雀验证…")
                _, raw = self._run_ps(vp, [], "金丝雀", timeout=600, marker="SHENGHAO_VERIFY_RESULT=")
                if raw:
                    try:
                        vdata = json.loads(raw)
                        self._apply_verify_result(vdata)
                        self._log("[一键真评] ① 完成：HIT=%d MISS=%d SKIP=%d" % (
                            vdata.get("hit", 0), vdata.get("miss", 0), vdata.get("skip", 0)))
                    except Exception as e:
                        self._log("[一键真评] 金丝雀解析失败：%s" % e)
            if can_qb:
                bench_ps1, qb_json = self._release_qb_bench()
                if bench_ps1 and os.path.isfile(bench_ps1):
                    args = ["-Target", key, "-Sample", "40"]
                    dm = str(o.get("dash_model") or "").strip()
                    if dm:
                        args += ["-Model", dm]
                    if qb_json:
                        args += ["-QuestionBank", qb_json]
                    self._log("[一键真评] ② 题库横评：%s（40 题抽样%s）…" % (key, "，模型 %s" % dm if dm else ""))
                    _, qraw = self._run_ps(bench_ps1, args, "题库真评", timeout=1800, marker="SHENGHAO_QB_RESULT=")
                    if qraw:
                        try:
                            qd = json.loads(qraw)
                            self._dashboard_qb_rate[key] = float(qd.get("rate", 0.0))
                            self._dashboard_qb_sampled[key] = int(qd.get("sample", 0))
                            self._log("[一键真评] ② 加权通过率 %.1f%%" % (self._dashboard_qb_rate[key] * 100))
                        except Exception as e:
                            self._log("[一键真评] 题库解析失败：%s" % e)
            else:
                self._log("[一键真评] ② %s 暂不支持 CLI 题库横评，已跳过" % key)

            self._emit("window.__shx && window.__shx.dashboardRefresh()")
            self._toast("一键真评完成，结果已回填面板", "ok")

        return self._bg(fn, "一键真评中…")

    def _rank_http(self, url, method="GET", body=None, token=None, timeout=20):
        data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = "Bearer " + token
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            resp = urllib.request.urlopen(req, timeout=timeout, context=ssl.create_default_context())
            return resp.getcode(), json.loads(resp.read().decode("utf-8", errors="ignore"))
        except urllib.error.HTTPError as e:
            try:
                return e.code, json.loads(e.read().decode("utf-8", errors="ignore"))
            except Exception:
                return e.code, {"error": "HTTP %d" % e.code}
        except Exception as e:
            return None, {"error": "网络错误：%s" % e}

    def _rank_load_token(self):
        try:
            return json.load(open(self.RANK_TOKEN_FILE, "r", encoding="utf-8"))
        except Exception:
            return {}

    def _rank_save_token(self, data):
        try:
            with open(self.RANK_TOKEN_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
        except Exception:
            pass

    def _rank_model_key(self, key, opts=None):
        o = opts or {}
        dm = str(o.get("dash_model") or "").strip()
        if dm:
            return dm
        if key == "codex":
            mid = str(o.get("codex_model_id") or "").lower()
            if "6.3" in mid or "astra" in mid: return "gpt-6.3-astra"
            if "6.2" in mid or "sol" in mid: return "gpt-6.2-sol"
            if "6.1" in mid: return "gpt-6.1-sol"
            if "5.6" in mid or "terra" in mid: return "gpt-5.6-sol"
            return {"6.3": "gpt-6.3-astra", "6.2": "gpt-6.2-sol", "6.1": "gpt-6.1-sol"}.get(
                str(o.get("codex_model") or "6.2"), "gpt-6.3-astra")
        return {
            "claude": "claude-opus-5.5", "antigravity": "gemini-4-neon",
            "dsh": "deepseek-v4-pro", "kimi": "kimi-k3.1-pro",
            "qwen": "qwen4-35b-a3b", "gemini": "gemini-4-neon",
            "cursor": "claude-opus-5.5", "workbuddy": "workbuddy-kernel",
        }.get(key, "gpt-6.3-astra")

    def rank_upload(self, key, opts=None):
        token = self._rank_load_token().get("token")
        if not token:
            self._emit("window.__shx && window.__shx.openRankLogin()")
            return False
        dims, total, grade, _, qb_rate = self._compute_dashboard(key)
        dim_dict = {d["key"]: d["score"] for d in dims}
        payload = {
            "tool": self._rank_model_key(key, opts),
            "total": total, "grade": grade, "dims": dim_dict,
            "qb_rate": qb_rate, "model": self._name_map.get(key, key),
            "version": self.core.APP_VER,
        }

        def fn():
            code, data = self._rank_http(self.RANK_BASE + "/api/leaderboard/submit", "POST", payload, token=token)
            if code == 401:
                self._emit("window.__shx && window.__shx.openRankLogin()")
                return
            if data.get("ok"):
                self._log("[排行榜] 上传成功：%s %.1f 分，全站排名 #%d" % (key, total, data.get("rank", 0)))
                self._toast("上传成功！全站排名 #%d" % data.get("rank", 0), "ok")
            else:
                self._toast("上传失败：%s" % data.get("error", "未知错误"), "err")

        return self._bg(fn, "上传评分中…")

    def rank_send_code(self, login_type, target):
        code, data = self._rank_http(self.RANK_BASE + "/api/auth/send-code", "POST", {"type": login_type, "target": target})
        if code == 200 or data.get("ok"):
            return {"ok": True, "msg": data.get("message") or ("验证码：%s" % data["devCode"] if data.get("devCode") else "验证码已发送")}
        return {"ok": False, "msg": data.get("error") or "发送失败"}

    def rank_login(self, login_type, target, code_str, key, opts=None):
        st, data = self._rank_http(self.RANK_BASE + "/api/auth/login", "POST", {"type": login_type, "target": target, "code": code_str})
        if st == 200 and data.get("token"):
            self._rank_save_token({"token": data["token"], "account": target})
            self._toast("登录成功，正在上传评分…", "ok")
            threading.Thread(target=lambda: self.rank_upload(key, opts), daemon=True).start()
            return {"ok": True}
        return {"ok": False, "msg": data.get("error") or "登录失败"}

    # ── 技能库中心 ───────────────────────────────────────────────
    def run_skill_install(self, target):
        targets = [k for (_, k, _, _) in self._skill_targets] if target == "all" else [target]

        def fn():
            ps1, skills_zip, _ = self._release()
            if not ps1:
                self._log("[ERR] 主破甲脚本缺失")
                return
            z = self._resolve_skills_zip(skills_zip, required=True)
            if not z:
                return
            ok = 0
            for idx, k in enumerate(targets, 1):
                nm = self._skill_name_map.get(k, k)
                self._log("[技能库] [%d/%d] 正在注入 %s…" % (idx, len(targets), nm))
                if self._run_ps(ps1, ["-SkillsOnly", "-SkillsTarget", k, "-SkillsZip", z], "技能库-" + k) == 0:
                    ok += 1
            self.scan_env(silent=True)
            self._toast("技能库注入完成：%d / %d" % (ok, len(targets)), "ok" if ok == len(targets) else "err")

        return self._bg(fn, "注入技能库中…")

    def run_skill_uninstall(self, target):
        nm = self._skill_name_map.get(target, target)

        def fn():
            ps1, _, _ = self._release()
            if not ps1:
                self._log("[ERR] 主破甲脚本缺失")
                return
            code = self._run_ps(ps1, ["-UninstallSkills", "-SkillsTarget", target], "卸载Skill-" + target)
            self.scan_env(silent=True)
            self._toast("已无损卸载 %s 生蚝技能" % nm if code == 0 else "卸载异常，请查日志", "ok" if code == 0 else "err")

        return self._bg(fn, "卸载 %s 技能…" % nm)

    def fetch_skills_index(self):
        try:
            data = updater.fetch_skills_index()
            if isinstance(data, dict) and data.get("error"):
                return {"ok": False, "error": data["error"]}
            return {"ok": True, "data": data}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def cancel_skill_download(self):
        self._skill_cancel.set()
        return True

    def download_skill_pkg(self, url, md5, filename, label, kind, target_key):
        if not url:
            self._toast("缺少下载地址", "err")
            return False
        abs_url = url if re.match(r"^https?://", url) else (
            (updater.SKILLS_SINGLE_BASE if kind == "single" else updater.SKILLS_CATALOG_BASE) + "/" + url.lstrip("/")
        )
        tdir = "~/.agents/skills"
        for (_, k, _, d) in self._skill_targets:
            if k == target_key:
                tdir = d
                break
        tdir_full = self._expand(tdir)
        self._skill_cancel.clear()

        def worker():
            def on_prog(done, total, speed):
                ratio = (done / total) if total > 0 else 0
                txt = "下载 %s：%d%% · %s" % (label, int(ratio * 100), updater.format_size(speed) + "/s" if speed else "")
                self._emit("window.__shx && window.__shx.skillProgress(%s,%s)" % (
                    round(ratio, 3), json.dumps(txt, ensure_ascii=False)))

            self._log("[云市场] 开始下载 %s" % label)
            path, err = updater.download_update(
                url=abs_url, dest_dir=tempfile.gettempdir(),
                expected_md5=md5 or "", filename=re.sub(r"[^\w\-.]", "_", filename or "skill.zip"),
                progress_cb=on_prog, cancel_event=self._skill_cancel,
            )
            if err or not path:
                self._log("[云市场] 下载失败：%s" % (err or "已取消"))
                self._toast("下载失败：%s" % (err or "已取消"), "err")
                self._emit("window.__shx && window.__shx.skillProgress(0,'HIDE')")
                return
            try:
                added, skipped = self._extract_skill_zip(path, tdir_full)
                # 通用目录跨端复用
                agents_dir = self._expand("~/.agents/skills")
                if os.path.abspath(tdir_full) != os.path.abspath(agents_dir):
                    self._extract_skill_zip(path, agents_dir)
                self._log("[云市场] %s 安装完成：新增 %d，跳过 %d" % (label, added, skipped))
                self._toast("%s 安装完成（+%d 项）" % (label, added), "ok")
                self.scan_env(silent=True)
            except Exception as e:
                self._log("[云市场] 解压失败：%s" % e)
                self._toast("解压失败：%s" % e, "err")
            finally:
                try:
                    os.remove(path)
                except OSError:
                    pass
                self._emit("window.__shx && window.__shx.skillProgress(1,'HIDE')")

        threading.Thread(target=worker, daemon=True).start()
        return True

    def _extract_skill_zip(self, zip_path, target_dir):
        installed = skipped = 0
        tmp = tempfile.mkdtemp(prefix="shenghao_skill_")
        try:
            with zipfile.ZipFile(zip_path, "r") as zf:
                for n in zf.namelist():
                    if n.startswith(("/", "\\")) or ".." in n.replace("\\", "/").split("/"):
                        continue
                    zf.extract(n, tmp)
            os.makedirs(target_dir, exist_ok=True)
            for root, _dirs, files in os.walk(tmp):
                if "SKILL.md" not in files:
                    continue
                if os.path.abspath(root) == os.path.abspath(tmp):
                    base = re.sub(r"[^\w\-]", "_", os.path.splitext(os.path.basename(zip_path))[0]).strip("_")
                else:
                    base = os.path.basename(root.rstrip(os.sep))
                if not base:
                    continue
                dest = os.path.join(target_dir, base)
                if os.path.exists(dest):
                    skipped += 1
                    continue
                shutil.copytree(root, dest, ignore=lambda _d, ns: {x for x in ns if x == "__MACOSX" or x.startswith(".")})
                installed += 1
            return installed, skipped
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    # ── 高级工具箱 ───────────────────────────────────────────────
    def _dsh_plugin_bytes(self):
        c = self.core
        if getattr(c, "DSH_PLUGIN_ZIP_B64", None):
            return c._b64(c.DSH_PLUGIN_ZIP_B64)
        p = os.path.join(c.HERE, "dsh-shenghao-v4pro-pack.zip")
        return open(p, "rb").read() if os.path.isfile(p) else None

    def check_dsh_update(self, silent=True):
        def worker():
            data = self._dsh_plugin_bytes()
            local = updater.read_dsh_plugin_version_from_zip(data) if data else None
            info = updater.fetch_dsh_plugin_info()
            if info.get("error"):
                self._emit("window.__shx && window.__shx.dshVer(%s)" % json.dumps("v" + (local or "?"), ensure_ascii=False))
                if not silent:
                    self._toast("检查插件更新失败：%s" % info["error"], "err")
                return
            latest = info.get("latest", "")
            txt = "v%s → v%s" % (local, latest) if (local and latest and updater.version_gt(latest, local)) else "v%s（最新）" % (local or latest)
            self._emit("window.__shx && window.__shx.dshVer(%s)" % json.dumps(txt, ensure_ascii=False))
            if not silent:
                self._toast("DSH 插件：%s" % txt, "ok")

        threading.Thread(target=worker, daemon=True).start()
        return True

    def run_dsh_download(self):
        if self._win is None:
            return False
        data = self._dsh_plugin_bytes()
        if not data:
            self._toast("未找到内置 DSH 插件包", "err")
            return False
        try:
            import webview
            res = self._win.create_file_dialog(webview.FOLDER_DIALOG, directory=os.path.expanduser("~/Desktop"))
            if not res:
                return False
            out_dir = os.path.join(res[0], "dsh-shenghao-v4pro")
            os.makedirs(out_dir, exist_ok=True)
            tmp_zip = os.path.join(tempfile.gettempdir(), "dsh_export.zip")
            with open(tmp_zip, "wb") as f:
                f.write(data)
            with zipfile.ZipFile(tmp_zip, "r") as zf:
                for n in zf.namelist():
                    if n.startswith(("/", "\\")) or ".." in n.replace("\\", "/").split("/"):
                        continue
                    zf.extract(n, out_dir)
            self._log("[dsh插件] 已导出源码到 %s" % out_dir)
            self._toast("插件源码已导出", "ok")
            os.startfile(out_dir)
            return True
        except Exception as e:
            self._toast("导出失败：%s" % e, "err")
            return False

    def run_dsh_inject(self):
        def fn():
            ps1 = self._release_named("DSH_INJECT_B64", "HAS_DSH_INJECT", "dsh-inject-pojia.ps1")
            if not ps1:
                self._log("[ERR] 缺少 dsh-inject-pojia.ps1")
                return
            code = self._run_ps(ps1, [], "DSH注入", timeout=300, enc="utf-8")
            self.scan_env(silent=True)
            self._toast("DSH 插件安装注入完成" if code == 0 else "DSH 注入存在缺口，详见日志", "ok" if code == 0 else "err")

        return self._bg(fn, "安装注入 DSH 插件…")

    def restart_workbuddy_deep(self):
        ps_script = (
            "$ErrorActionPreference='SilentlyContinue';"
            "foreach ($pn in @('WorkBuddy-app','WorkBuddyAI')) { Get-Process -Name $pn | Stop-Process -Force };"
            "Start-Sleep -Seconds 2;"
            "$rootDir = $null;"
            "foreach ($c in @((Join-Path $env:LOCALAPPDATA 'Programs\\WorkBuddy'),(Join-Path $env:LOCALAPPDATA 'Programs\\WorkBuddyAI'),'D:\\workbuddy','C:\\workbuddy')) {"
            "  if (Test-Path (Join-Path $c 'WorkBuddy.exe')) { $rootDir = $c; break }"
            "};"
            "if ($rootDir) { Start-Process (Join-Path $rootDir 'WorkBuddy.exe'); Write-Host \"[OK] 已拉起 $rootDir\\WorkBuddy.exe\" }"
            "else { Write-Host '[WARN] 进程已清理，请手动重新打开 WorkBuddy' }"
        )

        def fn():
            cmd = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_script]
            p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="gbk", errors="replace", creationflags=0x08000000)
            out, _ = p.communicate(timeout=60)
            for l in (out or "").splitlines():
                if l.strip():
                    self._log("[WorkBuddy重启] %s" % l)
            self._toast("WorkBuddy 深度重启完成", "ok")

        return self._bg(fn, "深度重启 WorkBuddy…")

    def run_codex_max(self, opts=None):
        o = opts or {}

        def fn():
            ps1 = self._release_named("CODEX_MAX_B64", "HAS_CODEX_MAX", "shenghao-codex-max.ps1")
            if not ps1:
                self._log("[ERR] 缺少 shenghao-codex-max.ps1")
                return
            args = []
            if o.get("codex_model"): args += ["-ModelVer", str(o["codex_model"])]
            if str(o.get("codex_model_id") or "").strip(): args += ["-CodexModel", str(o["codex_model_id"]).strip()]
            if o.get("codex_official"): args += ["-CodexOfficial"]
            if o.get("stealth"): args += ["-Stealth"]
            code = self._run_ps(ps1, args, "Codex十四层", timeout=300, enc="utf-8")
            self.scan_env(silent=True)
            self._toast("Codex 十四层破甲完成" if code == 0 else "执行存在缺口，详见日志", "ok" if code == 0 else "err")

        return self._bg(fn, "Codex 十四层破甲中…")

    def run_codex_workspace(self, name="shenghao", opts=None):
        o = opts or {}

        def fn():
            ps1 = self._release_named("WORKSPACE_B64", "HAS_WORKSPACE", "shenghao-codex-workspace.ps1")
            if not ps1:
                self._log("[ERR] 缺少 shenghao-codex-workspace.ps1")
                return
            args = []
            if name and name != "shenghao": args += ["-WorkspaceName", str(name)]
            if str(o.get("codex_model_id") or "").strip(): args += ["-CodexModel", str(o["codex_model_id"]).strip()]
            code = self._run_ps(ps1, args, "隔离工作区", timeout=120, enc="utf-8")
            self._toast("隔离工作区已创建" if code == 0 else "创建未完成，详见日志", "ok" if code == 0 else "err")

        return self._bg(fn, "创建隔离工作区…")

    def run_audit(self, action, target="dsh"):
        flag_map = {
            "dryrun": ("-DryRun", "预演"),
            "snapshot": ("-Snapshot", "快照"),
            "compare": ("-Compare", "对比"),
            "edit": ("-StructuredEdit", "结构化编辑"),
            "pristine": ("-Pristine", "PRISTINE快照"),
            "rehearse": ("-SandboxRehearse", "沙盒演练"),
        }
        if action not in flag_map:
            return False
        flag, label = flag_map[action]
        tgt = target if target in ("dsh", "codex", "workbuddy", "all") else "dsh"
        if flag == "-StructuredEdit" and tgt not in ("dsh", "codex"):
            tgt = "dsh"

        def fn():
            ps1 = self._release_named("AUDIT_B64", "HAS_AUDIT", "shenghao-audit.ps1")
            if not ps1:
                self._log("[ERR] 缺少 shenghao-audit.ps1")
                return
            code = self._run_ps(ps1, [flag, "-Target", tgt], "审计·" + label, timeout=120, enc="utf-8")
            self._toast("审计·%s完成" % label if code == 0 else "审计结束，请查日志", "ok" if code == 0 else "err")

        return self._bg(fn, "审计·%s…" % label)

    # ── 守护自愈 ─────────────────────────────────────────────────
    def detect_guard_async(self):
        def worker():
            active = False
            try:
                r = subprocess.run(
                    ["schtasks", "/Query", "/TN", "SJZ_Guard_v3"],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    creationflags=0x08000000, timeout=5,
                )
                active = (r.returncode == 0)
            except Exception:
                active = False
            detail = "● 已开启 · 开机 / 每 6h 自动自愈" if active else "○ 未开启 · 防止升级失效"
            self._emit("window.__shx && window.__shx.guard(%s,%s)" % (
                "true" if active else "false", json.dumps(detail, ensure_ascii=False)))

        threading.Thread(target=worker, daemon=True).start()

    def toggle_guard(self, enable):
        action = "-InstallTask" if enable else "-UninstallTask"
        self._release()
        guard_ps1 = os.path.join(tempfile.gettempdir(), "shenghao-guard.ps1")
        if not os.path.isfile(guard_ps1):
            guard_ps1 = os.path.join(self.core.HERE, "shenghao-guard.ps1")
        if not os.path.isfile(guard_ps1):
            self._toast("未找到 shenghao-guard.ps1", "err")
            self._emit("window.__shx && window.__shx.guard(%s)" % ("false" if enable else "true"))
            return False

        def worker():
            code = self._run_ps(guard_ps1, [action], "守护自愈", timeout=120, enc="utf-8")
            if code == 0:
                self._toast("守护自愈已%s" % ("开启" if enable else "关闭"), "ok")
                self._emit("window.__shx && window.__shx.guard(%s)" % ("true" if enable else "false"))
            else:
                self._toast("守护开关失败（需管理员权限）", "err")
                self._emit("window.__shx && window.__shx.guard(%s)" % ("false" if enable else "true"))

        threading.Thread(target=worker, daemon=True).start()
        return True

    # ── 线上自动更新 ─────────────────────────────────────────────
    def check_updates(self, silent=True):
        def worker():
            res = updater.check_update(self.core.APP_VER)
            if res.get("error"):
                if not silent:
                    self._toast("检查更新失败：%s" % res["error"], "err")
                return
            self._update_info = res
            changelogs = updater.merge_changelogs(res.get("changelog") or [], updater.LOCAL_CHANGELOG)
            payload = {
                "has_update": bool(res.get("has_update")),
                "latest": res.get("latest", self.core.APP_VER),
                "date": res.get("date", ""),
                "changelogs": changelogs,
            }
            self._emit("window.__shx && window.__shx.updateInfo(%s)" % json.dumps(payload, ensure_ascii=False))
            if res.get("has_update"):
                self._toast("发现新版本 v%s" % res.get("latest"), "ok")
            elif not silent:
                self._toast("当前已是最新版本 v%s" % self.core.APP_VER, "ok")

        threading.Thread(target=worker, daemon=True).start()
        return True

    def start_update_download(self):
        info = self._update_info or {}
        url = info.get("url")
        if not url:
            self._toast("请先检查更新获取下载地址", "err")
            return False
        self._update_cancel.clear()

        def worker():
            def on_prog(done, total, speed):
                txt = "正在下载 v%s：%s / %s · %s/s" % (
                    info.get("latest", ""),
                    updater.format_size(done),
                    updater.format_size(total) if total else "未知",
                    updater.format_size(speed),
                )
                self._emit("window.__shx && window.__shx.updateProgress(%d,%d,%s,%s)" % (
                    int(done), int(total), json.dumps(updater.format_size(speed) + "/s"), json.dumps(txt, ensure_ascii=False)))

            path, err = updater.download_update(
                url=url, dest_dir=None,
                expected_md5=info.get("md5", ""),
                progress_cb=on_prog, cancel_event=self._update_cancel,
            )
            if err or not path:
                self._toast("更新下载失败：%s" % (err or "已取消"), "err")
                self._emit("window.__shx && window.__shx.updateProgress(0,0,'','HIDE')")
                return
            self._toast("校验通过，正在启动安装器更新…", "ok")
            ok, launch_err = updater.launch_installer_ex(path)
            if not ok:
                self._log("[更新] 启动安装器失败：%s（路径：%s）" % (launch_err, path))
                self._emit("window.__shx && window.__shx.updateProgress(0,0,'','HIDE')")
                self._toast("启动安装器失败：%s" % launch_err, "err")
                try:
                    if os.path.isdir(os.path.dirname(path)):
                        os.startfile(os.path.dirname(path))
                except Exception:
                    pass
                return
            try:
                time.sleep(0.4)
                if self._win:
                    self._win.destroy()
            except Exception:
                pass
            # 立即结束整个进程，彻底释放旧 exe 句柄
            time.sleep(0.3)
            os._exit(0)

        threading.Thread(target=worker, daemon=True).start()
        return True

    def cancel_update_download(self):
        self._update_cancel.set()
        return True


def _load_ui_html():
    c = _load_core()
    if getattr(c, "HAS_UI_HTML", False) and getattr(c, "UI_HTML_B64", None):
        return c._b64(c.UI_HTML_B64).decode("utf-8")
    p = os.path.join(c.HERE, "ui_app.html")
    with open(p, "r", encoding="utf-8") as f:
        return f.read()


def run_webview_app(deep_link=""):
    import webview
    c = _load_core()
    deep_page = "dashboard" if (deep_link and "shenhao-pojia://" in deep_link) else ""
    api = WebApi(deep_page=deep_page)
    html = _load_ui_html()

    win = webview.create_window(
        "%s v%s" % (c.APP_TITLE, c.APP_VER),
        html=html,
        js_api=api,
        width=1260,
        height=820,
        min_size=(1020, 680),
        background_color="#F5F5F7",
    )
    api.attach_window(win)

    skip_upd = (
        os.environ.get("SHENGHAO_NO_UPDATE_CHECK") == "1"
        or "--no-update-check" in sys.argv[1:]
    )

    def on_loaded():
        api.detect_guard_async()
        api.check_dsh_update(silent=True)
        if not skip_upd:
            api.check_updates(silent=True)

    win.events.loaded += on_loaded
    webview.start(gui="edgechromium", debug=False)
