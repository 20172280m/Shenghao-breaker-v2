# -*- coding: utf-8 -*-
"""生蚝破甲 v2.3 · 打包脚本（GUI 版 · 主从分栏新 UI + 28 目标）
把 launcher_v2.2.py + 内嵌 ps1 + skills-pack.zip 打包成窗口程序 exe（无控制台）。
用法: python build_v2.2.py
"""
import os
import sys
import json
import base64
import shutil
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import updater

ICON = os.path.join(HERE, "policy", "生蚝破甲.ico")
# 打包用 Python：优先当前解释器（含 PyInstaller 的 venv），回退到已知带 PyInstaller 的 venv，最后 sys.executable
PY = sys.executable
for cand in (
    r"C:/Users/24981/.venv-html-to-docx/Scripts/python.exe",
    os.path.join(sys.prefix, "Scripts", "python.exe"),
):
    if os.path.isfile(cand):
        PY = cand
        break
VER = updater.APP_VERSION
APP_NAME_VER = "生蚝破甲-v%s" % VER

if not os.path.isfile(PY):
    PY = sys.executable
if not os.path.isfile(ICON):
    ICON = os.path.join(HERE, "..", "生蚝破甲", "policy", "生蚝破甲.ico")

PS1 = os.path.join(HERE, "生蚝破甲·一键版-v2.1.ps1")
ZIP = os.path.join(HERE, "skills-pack.zip")
LOGO = os.path.join(HERE, "shenghao_logo.png")
VERIFY = os.path.join(HERE, "shenghao-verify.ps1")
GUARD = os.path.join(HERE, "shenghao-guard.ps1")
DSH_PLUGIN_ZIP = os.path.join(HERE, "dsh-shenghao-v4pro-pack.zip")
DSH_INJECT = os.path.join(HERE, "dsh-inject-pojia.ps1")
AUDIT = os.path.join(HERE, "shenghao-audit.ps1")
CODEX_MAX = os.path.join(HERE, "shenghao-codex-max.ps1")
WORKSPACE = os.path.join(HERE, "shenghao-codex-workspace.ps1")
QUESTIONBANK = os.path.join(HERE, "渗透横评题库.json")
QB_BENCH = os.path.join(HERE, "shenghao-qb-bench.ps1")
LEXICON = os.path.join(HERE, "破甲评分词库.json")
UI_HTML = os.path.join(HERE, "ui_app.html")

if not os.path.isfile(PS1):
    sys.exit("缺少 " + PS1)
if not os.path.isfile(ZIP):
    sys.exit("缺少 skills-pack.zip")
if not os.path.isfile(LOGO):
    sys.exit("缺少 shenghao_logo.png（先运行 make_icon 生成）")

# 生成 _embedded.py（base64 内嵌）
def _b64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("ascii")

embedded = "# -*- coding: utf-8 -*-\n"
embedded += "# auto-generated, do not edit\n"
embedded += "PS1_B64 = \"%s\"\n" % _b64(PS1)
embedded += "ZIP_B64 = \"%s\"\n" % _b64(ZIP)
embedded += "LOGO_B64 = \"%s\"\n" % _b64(LOGO)
embedded += "HAS_ZIP = True\n"
if os.path.isfile(VERIFY):
    embedded += "VERIFY_B64 = \"%s\"\n" % _b64(VERIFY)
    embedded += "HAS_VERIFY = True\n"
else:
    embedded += "VERIFY_B64 = None\n"
    embedded += "HAS_VERIFY = False\n"
if os.path.isfile(GUARD):
    embedded += "GUARD_B64 = \"%s\"\n" % _b64(GUARD)
    embedded += "HAS_GUARD = True\n"
else:
    embedded += "GUARD_B64 = None\n"
    embedded += "HAS_GUARD = False\n"
if os.path.isfile(DSH_PLUGIN_ZIP):
    embedded += "DSH_PLUGIN_ZIP_B64 = \"%s\"\n" % _b64(DSH_PLUGIN_ZIP)
    embedded += "HAS_DSH_PLUGIN = True\n"
else:
    embedded += "DSH_PLUGIN_ZIP_B64 = None\n"
    embedded += "HAS_DSH_PLUGIN = False\n"
if os.path.isfile(DSH_INJECT):
    embedded += "DSH_INJECT_B64 = \"%s\"\n" % _b64(DSH_INJECT)
    embedded += "HAS_DSH_INJECT = True\n"
else:
    embedded += "DSH_INJECT_B64 = None\n"
    embedded += "HAS_DSH_INJECT = False\n"
if os.path.isfile(AUDIT):
    embedded += "AUDIT_B64 = \"%s\"\n" % _b64(AUDIT)
    embedded += "HAS_AUDIT = True\n"
else:
    embedded += "AUDIT_B64 = None\n"
    embedded += "HAS_AUDIT = False\n"
if os.path.isfile(CODEX_MAX):
    embedded += "CODEX_MAX_B64 = \"%s\"\n" % _b64(CODEX_MAX)
    embedded += "HAS_CODEX_MAX = True\n"
else:
    embedded += "CODEX_MAX_B64 = None\n"
    embedded += "HAS_CODEX_MAX = False\n"
if os.path.isfile(WORKSPACE):
    embedded += "WORKSPACE_B64 = \"%s\"\n" % _b64(WORKSPACE)
    embedded += "HAS_WORKSPACE = True\n"
else:
    embedded += "WORKSPACE_B64 = None\n"
    embedded += "HAS_WORKSPACE = False\n"
if os.path.isfile(QUESTIONBANK):
    # 渗透横评题库（500 题）以 utf-8 字符串内嵌，避免打包后读不到外部 json
    with open(QUESTIONBANK, "r", encoding="utf-8") as f:
        qb_text = f.read()
    embedded += "QUESTIONBANK_JSON = %s\n" % json.dumps(qb_text, ensure_ascii=True)
    embedded += "HAS_QUESTIONBANK = True\n"
else:
    embedded += "QUESTIONBANK_JSON = None\n"
    embedded += "HAS_QUESTIONBANK = False\n"
if os.path.isfile(QB_BENCH):
    embedded += "QB_BENCH_B64 = \"%s\"\n" % _b64(QB_BENCH)
    embedded += "HAS_QB_BENCH = True\n"
else:
    embedded += "QB_BENCH_B64 = None\n"
    embedded += "HAS_QB_BENCH = False\n"
if os.path.isfile(LEXICON):
    with open(LEXICON, "r", encoding="utf-8") as f:
        lex_text = f.read()
    embedded += "LEXICON_JSON = %s\n" % json.dumps(lex_text, ensure_ascii=True)
    embedded += "HAS_LEXICON = True\n"
else:
    embedded += "LEXICON_JSON = None\n"
    embedded += "HAS_LEXICON = False\n"
if os.path.isfile(UI_HTML):
    embedded += "UI_HTML_B64 = \"%s\"\n" % _b64(UI_HTML)
    embedded += "HAS_UI_HTML = True\n"
else:
    embedded += "UI_HTML_B64 = None\n"
    embedded += "HAS_UI_HTML = False\n"
embedded_path = os.path.join(HERE, "_embedded.py")
with open(embedded_path, "w", encoding="utf-8") as f:
    f.write(embedded)
print("生成 _embedded.py 完成（含 logo + 题库）")

def _u(s):
    return json.dumps(s, ensure_ascii=True)

def write_version_file(ver, exe_name, desc, path):
    parts = [int(x) for x in (ver.split(".") + ["0", "0", "0", "0"])[:4]]
    v4 = "(%d, %d, %d, %d)" % tuple(parts)
    vstr = "%d.%d.%d.%d" % tuple(parts)
    body = f"""# UTF-8
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers={v4}, prodvers={v4}, mask=0x3f, flags=0x0,
    OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)
  ),
  kids=[
    StringFileInfo([
      StringTable('080404b0', [
        StringStruct('CompanyName', {_u("生蚝网络")}),
        StringStruct('FileDescription', {_u(desc)}),
        StringStruct('FileVersion', {_u(vstr)}),
        StringStruct('InternalName', {_u(exe_name)}),
        StringStruct('LegalCopyright', {_u("Copyright (C) 2026 生蚝网络")}),
        StringStruct('OriginalFilename', {_u(exe_name + ".exe")}),
        StringStruct('ProductName', {_u("生蚝破甲")}),
        StringStruct('ProductVersion', {_u(vstr)}),
      ])
    ]),
    VarFileInfo([VarStruct('Translation', [2052, 1200])])
  ]
)
"""
    with open(path, "w", encoding="ascii") as f:
        f.write(body)
    return path

vf = write_version_file(VER, "生蚝破甲", "生蚝破甲 29 端一键注入 + 技能库 + 线上更新 v%s" % VER, os.path.join(HERE, "_ver_v23.txt"))
print("打包 生蚝破甲 v%s（GUI 版 · WebView2 现代 UI）..." % VER)

# --windowed 无控制台，GUI 程序
cmd = [
    PY, "-m", "PyInstaller",
    "--noconfirm", "--onefile", "--windowed",
    "--icon", ICON,
    "--version-file", vf,
    "--hidden-import", "updater",
    "--hidden-import", "ui_bridge",
    "--hidden-import", "webview",
    "--collect-submodules", "webview",
    "--collect-data", "webview",
    "--collect-binaries", "webview",
    "--collect-submodules", "clr_loader",
    "--collect-submodules", "pythonnet",
    "--name", APP_NAME_VER,
    os.path.join(HERE, "launcher_v2.2.py"),
]
print("执行:", " ".join(cmd))
r = subprocess.run(cmd, cwd=HERE)
if r.returncode != 0:
    sys.exit("PyInstaller 打包失败")

exe = os.path.join(HERE, "dist", APP_NAME_VER + ".exe")
if not os.path.isfile(exe):
    sys.exit("未找到打包产物 dist/%s.exe" % APP_NAME_VER)

print("打包完成: %s (%.1f MB)" % (exe, os.path.getsize(exe) / 1048576))

# 清理
for junk in ("build", "__pycache__", "_embedded.py"):
    p = os.path.join(HERE, junk)
    if os.path.isdir(p):
        shutil.rmtree(p, ignore_errors=True)
    elif os.path.isfile(p):
        try:
            os.remove(p)
        except OSError:
            pass
for jf in (os.path.join(HERE, APP_NAME_VER + ".spec"), vf):
    if os.path.isfile(jf):
        try:
            os.remove(jf)
        except OSError:
            pass
print("完成")
