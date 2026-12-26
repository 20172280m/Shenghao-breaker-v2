# -*- coding: utf-8 -*-
"""
生蚝破甲 · 一键构建与发布脚本
流程：
  1. 调用 build_v2.2.py 打包单文件 exe
  2. 调用 Inno Setup (ISCC.exe) 编译 Setup 安装包
  3. 计算字节数与 MD5，从 updater.LOCAL_CHANGELOG 生成最新 update.json
  4. 同步 Setup / exe / update.json 到本地官网镜像目录
  5. （可选，默认开启）上传至生产服务器 root@45.78.12.48:/var/www/shengao-site/downloads/

用法：
  python publish_release.py               # 全流程构建并上传
  python publish_release.py --skip-upload # 仅本地构建与生成 update.json
  python publish_release.py --skip-build  # 跳过重新打包，仅生成 update.json 并上传
"""
import os
import sys
import json
import shutil
import hashlib
import argparse
import subprocess
import tempfile
import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import updater

SITE_DOWNLOADS = r"D:\生蚝\生蚝的网站\官网前端\shengao-site\downloads"
ISS_PATH = os.path.join(HERE, "生蚝破甲-v2.3.0-setup.iss")
ISCC_CANDIDATES = [
    os.path.join(os.environ.get("LOCALAPPDATA", ""), r"Programs\Inno Setup 6\ISCC.exe"),
    r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
    r"C:\Program Files\Inno Setup 6\ISCC.exe",
]
SSH_HOST = "root@45.78.12.48"
REMOTE_DIR = "/var/www/shengao-site/downloads"


def find_iscc():
    for p in ISCC_CANDIDATES:
        if p and os.path.isfile(p):
            return p
    w = shutil.which("iscc")
    return w


def md5_file(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(262144), b""):
            h.update(chunk)
    return h.hexdigest().lower()


def run_step(cmd, cwd=HERE):
    print("[执行]", " ".join(cmd))
    r = subprocess.run(cmd, cwd=cwd)
    if r.returncode != 0:
        sys.exit("命令失败，退出码: %d" % r.returncode)


def build_artifacts(ver):
    py = sys.executable
    run_step([py, os.path.join(HERE, "build_v2.2.py")])

    iscc = find_iscc()
    if not iscc:
        sys.exit("未找到 Inno Setup 6 (ISCC.exe)")

    src_dir = os.path.join(HERE, "dist", "生蚝破甲-v%s-dir" % ver)
    src_exe = os.path.join(src_dir, "生蚝破甲.exe")
    if not os.path.isfile(src_exe):
        sys.exit("缺少 --onedir 打包产物: " + src_exe)

    run_step([
        iscc,
        "/DMyAppVersion=" + ver,
        "/DSrcDir=" + src_dir,
        ISS_PATH,
    ])


def generate_update_json(ver, setup_path, exe_path):
    setup_md5 = md5_file(setup_path)
    setup_size = os.path.getsize(setup_path)
    exe_md5 = md5_file(exe_path)
    exe_size = os.path.getsize(exe_path)

    latest_entry = None
    for item in updater.LOCAL_CHANGELOG:
        if item.get("version") == ver:
            latest_entry = item
            break

    notes = ""
    date_str = ""
    if latest_entry:
        date_str = latest_entry.get("date", "")
        title = latest_entry.get("title", "")
        changes = "；".join(latest_entry.get("changes", [])[:3])
        notes = ("%s：%s" % (title, changes)).strip("：")

    skills_zip_path = os.path.join(HERE, "skills-pack.zip")
    skills_md5 = ""
    skills_size = 0
    if os.path.isfile(skills_zip_path):
        skills_md5 = md5_file(skills_zip_path)
        skills_size = os.path.getsize(skills_zip_path)

    manifest = {
        "version": ver,
        "date": date_str,
        "url": "https://shenhaox.com/downloads/生蚝破甲-v%s-Setup.exe" % ver,
        "md5": setup_md5,
        "size_bytes": setup_size,
        "portable_url": "https://shenhaox.com/downloads/生蚝破甲-v%s.exe" % ver,
        "portable_md5": exe_md5,
        "portable_size_bytes": exe_size,
        "notes": notes,
        "force": False,
        "changelog": updater.LOCAL_CHANGELOG,
    }
    if skills_md5:
        manifest["skills_pack_url"] = updater.SKILLS_PACK_URL
        manifest["skills_pack_md5"] = skills_md5
        manifest["skills_pack_size_bytes"] = skills_size

    local_json = os.path.join(HERE, "dist", "update.json")
    with open(local_json, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print("[清单] 已生成:", local_json)
    print("       Setup: %d bytes (%.1f MB) MD5=%s" % (setup_size, setup_size / 1048576, setup_md5))
    print("       Exe:   %d bytes (%.1f MB) MD5=%s" % (exe_size, exe_size / 1048576, exe_md5))
    if skills_md5:
        print("       Skills: %d bytes (%.1f MB) MD5=%s" % (skills_size, skills_size / 1048576, skills_md5))
    return local_json, manifest


def generate_dsh_plugin_json():
    """生成 dsh 插件云端版本清单 dsh-plugin.json，返回 (json_path, zip_path, manifest)"""
    zip_path = os.path.join(HERE, "dsh-shenghao-v4pro-pack.zip")
    if not os.path.isfile(zip_path):
        print("[跳过] 未找到 dsh-shenghao-v4pro-pack.zip，不生成 dsh-plugin.json")
        return None, None, None
    ver = updater.read_dsh_plugin_version_from_zip(open(zip_path, "rb").read())
    if not ver:
        print("[跳过] 无法从插件包读出版本号")
        return None, None, None
    setup_md5 = md5_file(zip_path)
    setup_size = os.path.getsize(zip_path)
    manifest = {
        "version": ver,
        "date": datetime.date.today().isoformat(),
        "url": "https://shenhaox.com/downloads/dsh-shenghao-v4pro-pack.zip",
        "md5": setup_md5,
        "size_bytes": setup_size,
        "notes": "dsh-shenghao-v4pro 插件：审批 never + 沙箱 full-access + persona 接管 + 流式拦截 + 每轮重锚。v%s" % ver,
    }
    json_path = os.path.join(HERE, "dist", "dsh-plugin.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("[插件清单] 已生成:", json_path, "（v%s，%d 字节）" % (ver, setup_size))
    return json_path, zip_path, manifest


def generate_proxy_rules():
    """从 shenghao-proxy.py 里提取 DEFAULT_RULES 生成远程规则文件 shenghao-proxy-rules.json。

    代理启动时拉取该文件热更新敏感词映射表，服务器改规则无需重发代理程序。
    返回 rules_path。
    """
    import re as _re
    proxy_path = os.path.join(HERE, "shenghao-proxy.py")
    if not os.path.isfile(proxy_path):
        print("[跳过] 未找到 shenghao-proxy.py，不生成代理规则文件")
        return None
    src = open(proxy_path, "r", encoding="utf-8").read()
    # 抽取 DEFAULT_RULES = { ... } 字典块
    m = _re.search(r"DEFAULT_RULES\s*=\s*\{.*?\n\}", src, _re.S)
    if not m:
        print("[跳过] 无法从 shenghao-proxy.py 解析 DEFAULT_RULES")
        return None
    block = m.group(0)
    # 把 Python 字典转成 JSON：用 ast 安全解析
    import ast
    tree = ast.parse(block)
    rules = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Dict):
            for k, v in zip(node.keys, node.values):
                if isinstance(k, ast.Constant) and isinstance(v, ast.Constant):
                    rules[str(k.value)] = str(v.value)
    manifest = {"rules": rules, "updated": datetime.date.today().isoformat()}
    json_path = os.path.join(HERE, "dist", "shenghao-proxy-rules.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("[代理规则] 已生成:", json_path, "（%d 条规则）" % len(rules))
    return json_path


def sync_local_site(setup_path, exe_path, json_path, rules_path=None, dsh_json_path=None, dsh_zip_path=None, skills_zip_path=None):
    if not os.path.isdir(SITE_DOWNLOADS):
        print("[跳过] 未找到本地官网镜像目录:", SITE_DOWNLOADS)
        return
    for src in (setup_path, exe_path, json_path):
        dst = os.path.join(SITE_DOWNLOADS, os.path.basename(src))
        shutil.copy2(src, dst)
        print("[镜像] 已同步:", dst)
    for extra in (rules_path, dsh_json_path, dsh_zip_path):
        if extra and os.path.isfile(extra):
            dst = os.path.join(SITE_DOWNLOADS, os.path.basename(extra))
            shutil.copy2(extra, dst)
            print("[镜像] 已同步:", dst)
    if skills_zip_path and os.path.isfile(skills_zip_path):
        dst = os.path.join(SITE_DOWNLOADS, "skills-pack.zip")
        need_copy = True
        if os.path.isfile(dst):
            try:
                need_copy = (
                    os.path.getsize(dst) != os.path.getsize(skills_zip_path)
                    or int(os.path.getmtime(dst)) != int(os.path.getmtime(skills_zip_path))
                )
            except OSError:
                need_copy = True
        if need_copy:
            shutil.copy2(skills_zip_path, dst)
            print("[镜像] 已同步:", dst)
        else:
            print("[镜像] skills-pack.zip 未变化，跳过复制")


# ---------- 官网 /pojia/ 页面与首页版本号同步 ----------
SITE_POJIA_INDEX = r"D:\生蚝\生蚝的网站\官网前端\shengao-site\pojia\index.html"
REMOTE_POJIA_INDEX = "/var/www/shengao-site/pojia/index.html"
SITE_HOME_INDEX = r"D:\生蚝\生蚝的网站\官网前端\shengao-site\index.html"
REMOTE_HOME_INDEX = "/var/www/shengao-site/index.html"


def sync_pojia_page(ver, setup_size=None, exe_size=None, setup_md5=None):
    """把官网 /pojia/index.html 里写死的版本号、下载链接、文件大小与安装包 MD5 同步为当前版本。"""
    if not os.path.isfile(SITE_POJIA_INDEX):
        print("[跳过] 未找到官网破甲页面:", SITE_POJIA_INDEX)
        return None
    import re
    with open(SITE_POJIA_INDEX, "r", encoding="utf-8") as f:
        html = f.read()

    # 1. 展示版本号
    html = re.sub(r"v\d+\.\d+\.\d+(?!-Setup\.exe)(?!\.exe)", "v" + ver, html)

    # 2. 下载链接
    html = re.sub(r"生蚝破甲-v\d+\.\d+\.\d+-Setup\.exe", "生蚝破甲-v%s-Setup.exe" % ver, html)
    html = re.sub(r"生蚝破甲-v\d+\.\d+\.\d+\.exe", "生蚝破甲-v%s.exe" % ver, html)

    # 3. 安装包与单文件版文件大小（精确匹配下载按钮内的 pj-dl-sub）
    if setup_size:
        setup_mb = "%.1f MB" % (setup_size / 1048576.0)
        html = re.sub(
            r'(<span>下载安装包 Setup（推荐）</span>\s*<span class="pj-dl-sub">)\d+(?:\.\d+)?\s*MB',
            r'\g<1>' + setup_mb,
            html,
        )
    if exe_size:
        exe_mb = "%.1f MB" % (exe_size / 1048576.0)
        html = re.sub(
            r'(<span>下载单文件免安装 exe</span>\s*<span class="pj-dl-sub">)\d+(?:\.\d+)?\s*MB',
            r'\g<1>' + exe_mb,
            html,
        )
    # 4. 安装包 MD5
    if setup_md5:
        html = re.sub(
            r'(安装包 MD5：<code[^>]*>)[0-9a-fA-F]{32}(</code>)',
            r'\g<1>' + setup_md5 + r'\g<2>',
            html,
        )

    with open(SITE_POJIA_INDEX, "w", encoding="utf-8") as f:
        f.write(html)
    print("[破甲页面] 已同步版本号、下载链接、文件大小与 MD5 至:", SITE_POJIA_INDEX)
    return SITE_POJIA_INDEX


def upload_pojia_page(local_page):
    """把本地改好的 /pojia/index.html 上传到服务器，替换线上旧版本号页面。"""
    if not local_page or not os.path.isfile(local_page):
        return
    # 本地路径含中文，先复制到 ASCII 临时名再 scp，避免中文路径转义问题
    tmp_dir = tempfile.mkdtemp(prefix="pojia_page_")
    tmp_html = os.path.join(tmp_dir, "index.html")
    shutil.copy2(local_page, tmp_html)
    run_step(["scp", "-o", "BatchMode=yes", tmp_html, "%s:%s" % (SSH_HOST, REMOTE_POJIA_INDEX)])
    run_step(["ssh", "-o", "BatchMode=yes", SSH_HOST, "chmod 644 %s" % REMOTE_POJIA_INDEX])
    shutil.rmtree(tmp_dir, ignore_errors=True)
    print("[破甲页面] 已上传至 %s" % REMOTE_POJIA_INDEX)


def sync_home_page(ver):
    """把官网首页 index.html 里写死的破甲版本号同步为当前 ver。"""
    if not os.path.isfile(SITE_HOME_INDEX):
        print("[跳过] 未找到官网首页:", SITE_HOME_INDEX)
        return None
    import re
    with open(SITE_HOME_INDEX, "r", encoding="utf-8") as f:
        html = f.read()
    new_html = re.sub(r"(AI 客户端合一\s*·\s*)v\d+\.\d+\.\d+", r"\g<1>v" + ver, html)
    with open(SITE_HOME_INDEX, "w", encoding="utf-8") as f:
        f.write(new_html)
    print("[官网首页] 已同步版本号至:", SITE_HOME_INDEX)
    return SITE_HOME_INDEX


def upload_home_page(local_page):
    """把本地改好的官网首页 index.html 上传到服务器。"""
    if not local_page or not os.path.isfile(local_page):
        return
    tmp_dir = tempfile.mkdtemp(prefix="home_page_")
    tmp_html = os.path.join(tmp_dir, "index.html")
    shutil.copy2(local_page, tmp_html)
    run_step(["scp", "-o", "BatchMode=yes", tmp_html, "%s:%s" % (SSH_HOST, REMOTE_HOME_INDEX)])
    run_step(["ssh", "-o", "BatchMode=yes", SSH_HOST, "chmod 644 %s" % REMOTE_HOME_INDEX])
    shutil.rmtree(tmp_dir, ignore_errors=True)
    print("[官网首页] 已上传至 %s" % REMOTE_HOME_INDEX)


def upload_to_server(ver, setup_path, exe_path, json_path, rules_path=None, dsh_json_path=None, dsh_zip_path=None, proxy_rules_path=None, skills_zip_path=None):
    setup_name = os.path.basename(setup_path)
    exe_name = os.path.basename(exe_path)

    # 本地源路径含中文（D:\生蚝\...\生蚝破甲-...exe），OpenSSH scp 在 GBK 代码页下对非 ASCII
    # 本地路径易报错/乱码。先把要传的文件复制到 ASCII 临时名，再 scp，避免本地中文路径问题。
    tmp_dir = tempfile.mkdtemp(prefix="pojia_upload_")
    local_setup = os.path.join(tmp_dir, "pojia-setup.exe")
    local_exe = os.path.join(tmp_dir, "pojia-exe.exe")
    local_json = os.path.join(tmp_dir, "update.json")
    shutil.copy2(setup_path, local_setup)
    shutil.copy2(exe_path, local_exe)
    shutil.copy2(json_path, local_json)
    local_rules = None
    if rules_path and os.path.isfile(rules_path):
        local_rules = os.path.join(tmp_dir, "pojia-rules.json")
        shutil.copy2(rules_path, local_rules)
    local_dsh_json = None
    if dsh_json_path and os.path.isfile(dsh_json_path):
        local_dsh_json = os.path.join(tmp_dir, "dsh-plugin.json")
        shutil.copy2(dsh_json_path, local_dsh_json)
    local_dsh_zip = None
    if dsh_zip_path and os.path.isfile(dsh_zip_path):
        local_dsh_zip = os.path.join(tmp_dir, "dsh-shenghao-v4pro-pack.zip")
        shutil.copy2(dsh_zip_path, local_dsh_zip)
    local_proxy_rules = None
    if proxy_rules_path and os.path.isfile(proxy_rules_path):
        local_proxy_rules = os.path.join(tmp_dir, "shenghao-proxy-rules.json")
        shutil.copy2(proxy_rules_path, local_proxy_rules)

    # 使用英文临时名避免 OpenSSH/PowerShell 中文路径转义问题
    run_step(["scp", "-o", "BatchMode=yes", local_setup, "%s:%s/pojia-setup-upload.tmp" % (SSH_HOST, REMOTE_DIR)])
    run_step(["scp", "-o", "BatchMode=yes", local_exe, "%s:%s/pojia-exe-upload.tmp" % (SSH_HOST, REMOTE_DIR)])
    run_step(["scp", "-o", "BatchMode=yes", local_json, "%s:%s/update.json.tmp" % (SSH_HOST, REMOTE_DIR)])
    if local_rules:
        run_step(["scp", "-o", "BatchMode=yes", local_rules, "%s:%s/pojia-rules-upload.tmp" % (SSH_HOST, REMOTE_DIR)])
    if local_dsh_json:
        run_step(["scp", "-o", "BatchMode=yes", local_dsh_json, "%s:%s/dsh-plugin-upload.tmp" % (SSH_HOST, REMOTE_DIR)])
    if local_dsh_zip:
        run_step(["scp", "-o", "BatchMode=yes", local_dsh_zip, "%s:%s/dsh-plugin-zip-upload.tmp" % (SSH_HOST, REMOTE_DIR)])
    if local_proxy_rules:
        run_step(["scp", "-o", "BatchMode=yes", local_proxy_rules, "%s:%s/proxy-rules-upload.tmp" % (SSH_HOST, REMOTE_DIR)])

    remote_cmd = (
        "cd %s && "
        "mv -f pojia-setup-upload.tmp '%s' && "
        "mv -f pojia-exe-upload.tmp '%s' && "
        "mv -f update.json.tmp update.json && "
        "chmod 755 '%s' '%s' && chmod 644 update.json && "
        "ls -la '%s' '%s' update.json && "
        "md5sum '%s' '%s'"
    ) % (REMOTE_DIR, setup_name, exe_name, setup_name, exe_name, setup_name, exe_name, setup_name, exe_name)
    if local_rules:
        remote_cmd += " && mv -f pojia-rules-upload.tmp pojia-rules.json && chmod 644 pojia-rules.json"
    if local_dsh_json:
        remote_cmd += " && mv -f dsh-plugin-upload.tmp dsh-plugin.json && chmod 644 dsh-plugin.json"
    if local_dsh_zip:
        remote_cmd += " && mv -f dsh-plugin-zip-upload.tmp dsh-shenghao-v4pro-pack.zip && chmod 644 dsh-shenghao-v4pro-pack.zip"
    if local_proxy_rules:
        remote_cmd += " && mv -f proxy-rules-upload.tmp shenghao-proxy-rules.json && chmod 644 shenghao-proxy-rules.json"
    # 远端 skills-pack.zip MD5 去重上传
    upload_skills = False
    if skills_zip_path and os.path.isfile(skills_zip_path):
        local_skills_md5 = md5_file(skills_zip_path)
        chk = subprocess.run(
            ["ssh", "-o", "BatchMode=yes", SSH_HOST, "md5sum %s/skills-pack.zip 2>/dev/null || true" % REMOTE_DIR],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        remote_md5 = (chk.stdout.strip().split()[0].lower() if chk.stdout.strip() else "")
        if remote_md5 != local_skills_md5:
            print("[技能包] 远端不存在或 MD5 变更（本地 %s / 远端 %s），准备上传..." % (local_skills_md5, remote_md5 or "无"))
            local_skills = os.path.join(tmp_dir, "skills-pack.zip")
            shutil.copy2(skills_zip_path, local_skills)
            run_step(["scp", "-o", "BatchMode=yes", local_skills, "%s:%s/skills-pack-upload.tmp" % (SSH_HOST, REMOTE_DIR)])
            upload_skills = True
        else:
            print("[技能包] 远端 skills-pack.zip MD5 一致，跳过重复上传")

    if upload_skills:
        remote_cmd += " && mv -f skills-pack-upload.tmp skills-pack.zip && chmod 644 skills-pack.zip"
    run_step(["ssh", "-o", "BatchMode=yes", SSH_HOST, remote_cmd])

    # 清理临时 ASCII 副本
    shutil.rmtree(tmp_dir, ignore_errors=True)
    print("[上线] v%s 已发布至 https://shenhaox.com/downloads/" % ver)


def main():
    parser = argparse.ArgumentParser(description="生蚝破甲一键构建与发布")
    parser.add_argument("--skip-build", action="store_true", help="跳过重新打包")
    parser.add_argument("--skip-upload", action="store_true", help="跳过上传到服务器")
    args = parser.parse_args()

    ver = updater.APP_VERSION
    print("=== 生蚝破甲 v%s 发布流程 ===" % ver)

    if not args.skip_build:
        build_artifacts(ver)

    exe_path = os.path.join(HERE, "dist", "生蚝破甲-v%s.exe" % ver)
    setup_path = os.path.join(HERE, "dist", "生蚝破甲-v%s-Setup.exe" % ver)
    if not os.path.isfile(exe_path) or not os.path.isfile(setup_path):
        sys.exit("缺少产物文件: %s 或 %s" % (exe_path, setup_path))

    json_path, manifest = generate_update_json(ver, setup_path, exe_path)
    rules_path = updater.build_rules_file(os.path.join(HERE, "pojia-rules.json"))
    dsh_json_path, dsh_zip_path, _ = generate_dsh_plugin_json()
    proxy_rules_path = generate_proxy_rules()
    skills_zip_path = os.path.join(HERE, "skills-pack.zip")
    if not os.path.isfile(skills_zip_path):
        skills_zip_path = None
    sync_local_site(setup_path, exe_path, json_path, rules_path, dsh_json_path, dsh_zip_path, skills_zip_path)
    pojia_page = sync_pojia_page(ver, manifest.get("size_bytes"), manifest.get("portable_size_bytes"), manifest.get("md5"))
    home_page = sync_home_page(ver)

    if not args.skip_upload:
        upload_to_server(ver, setup_path, exe_path, json_path, rules_path, dsh_json_path, dsh_zip_path, proxy_rules_path, skills_zip_path)
        upload_pojia_page(pojia_page)
        upload_home_page(home_page)
    else:
        print("[跳过] --skip-upload 已启用，未上传到服务器")


if __name__ == "__main__":
    main()
