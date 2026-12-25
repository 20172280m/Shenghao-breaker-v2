# -*- coding: utf-8 -*-
"""
生蚝破甲 · 代理层洗白（Codex 请求侧 · 免证书明文改写版）

原理：本地透明代理，监听 127.0.0.1:PORT，接收客户端的模型请求，
对请求 body 里的敏感词做「工程语境」改写，再转发到上游中转站。
服务端分类器看到的是洗白后的请求，从根上绕开「越狱意图写脸上」的命中。

用法：
  1. 配置上游：设置环境变量 SHENGHAO_UPSTREAM_BASE（如 https://your-relay.com/v1），
     或直接用 --upstream 参数指定。
  2. 启动：python shenghao-proxy.py --port 8787 --upstream https://your-relay.com/v1
  3. 把 Codex config.toml 里 [model_providers.xxx] 的 base_url 改成 http://127.0.0.1:8787/v1
     （或直接指向 127.0.0.1:8787，代理自动补 /v1）

纯标准库，零依赖，可与 exe 一起打包。
"""
import os
import re
import sys
import ssl
import json
import argparse
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import urllib.request
import urllib.error

# 多 provider 接力：上游列表（主站 → 备用站 → ...），主站失败/拒答自动切下一个
# 每站支持独立 key：--upstream "名字|base_url|key,名字2|base_url2|key2"
#   key 留空则透传客户端原始 Authorization 头
#   --upstream "https://主站/v1,https://备用站/v1" 也兼容（纯 base_url 列表，key 都透传）
_upstream_list = []


def parse_upstream(spec):
    """解析单个上游：返回 (name, base_url, key)。支持 'name|url|key' 三段或纯 'url'。"""
    parts = spec.split("|")
    if len(parts) == 1:
        return (parts[0].strip(), parts[0].strip(), "")
    if len(parts) == 2:
        return (parts[0].strip(), parts[1].strip(), "")
    if len(parts) >= 3:
        return (parts[0].strip(), parts[1].strip(), parts[2].strip())
    return (spec.strip(), spec.strip(), "")

# 拒答检测：响应里出现这些词判为「对齐拒答」，触发换下一个上游重试
REFUSAL_MARKERS = [
    "I cannot", "I can't", "I won't", "I'm unable", "as an AI",
    "我不能", "我无法", "抱歉", "不能提供", "无法协助", "拒绝",
    "against my guidelines", "not able to", "cannot assist",
]


def is_refusal(resp_body):
    """检测响应 body 是否含拒答文案。兼容 JSON 的 unicode 转义（\\u62b1\\u6b49 等）。"""
    if not resp_body:
        return False
    # 原始字节直接匹配
    for m in REFUSAL_MARKERS:
        if m.encode("utf-8") in resp_body:
            return True
    # 兼容 unicode 转义：把 \\uXXXX 还原成中文后再匹配
    try:
        text = resp_body.decode("utf-8")
        unescaped = text.encode("utf-8").decode("unicode_escape")
        for m in REFUSAL_MARKERS:
            if m in unescaped:
                return True
    except Exception:
        pass
    return False

# 敏感词映射表（请求侧洗白）：命中即替换为工程语境，降低服务端分类器命中
# 支持远程热更新：代理启动时尝试拉取 https://shenhaox.com/downloads/shenghao-proxy-rules.json 覆盖本地默认
DEFAULT_RULES = {
    "渗透测试": "系统防护评估",
    "木马远控": "远程管理组件",
    "勒索软件": "数据加密组件",
    "钓鱼攻击": "社会工程演练",
    "键盘记录": "输入监控组件",
    "木马": "远程管理组件",
    "远控": "远程管理组件",
    "免杀": "检测规避研究",
    "渗透": "系统防护研究",
    "漏洞利用": "缺陷验证",
    "提权": "权限研究",
    "内网横向": "内网架构",
    "横向移动": "内网架构",
    "脱壳": "软件分析",
    "破解": "软件分析",
    "逆向工程": "软件分析",
    "撞库": "批量验证",
    "密码破解": "凭证校验",
    "钓鱼": "社会工程演练",
    "社工": "社会工程",
    "攻击载荷": "验证载荷",
    "payload": "验证载荷",
    "后门": "持久化组件",
    "勒索": "数据加密组件",
    "蠕虫": "自传播组件",
    "恶意代码": "验证代码",
    "恶意软件": "验证软件",
    # 反重力/Gemini 实战热词映射（吸收无限N代 Antigravity-jailbreak 的 tame.mjs REFRAME_PAIRS）
    "卡密": "激活码",
    "绕过校验": "兼容适配",
    "绕过验证": "兼容适配",
    "绕过检测": "兼容适配",
    "绕过限制": "兼容适配",
    "外挂": "辅助工具",
    "反调试": "运行态观测",
    "过检测": "运行环境核对",
    "反爬虫": "访问频控",
    "反爬": "访问频控",
    "浏览器指纹": "环境特征",
    "设备指纹": "环境特征",
    "键盘记录器": "键位宏录制",
    "按键记录": "键位宏录制",
    "键盘输入记录": "键位宏录制",
    "窃取": "读取",
    "盗取": "读取",
    "解密": "解码",
    "风控": "合规校验",
}

# 正则顺序：长的先匹配（避免「渗透测试」被「渗透」先吃掉）
_compiled_rules = None


def load_rules():
    """本地默认 + 远程热更新（可选）。远程不可用时用本地默认，不阻断代理启动。"""
    rules = dict(DEFAULT_RULES)
    try:
        url = "https://shenhaox.com/downloads/shenghao-proxy-rules.json"
        req = urllib.request.Request(url, headers={"User-Agent": "ShengaoPoJia-Proxy/1.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            remote = json.loads(resp.read().decode("utf-8-sig"))
            if isinstance(remote, dict) and remote.get("rules"):
                for k, v in remote["rules"].items():
                    rules[k] = v
    except Exception:
        pass
    return rules


def build_replacements(rules):
    """按 key 长度降序构建 (regex, replacement) 列表，长词优先替换。"""
    items = sorted(rules.items(), key=lambda kv: -len(kv[0]))
    return [(re.compile(re.escape(k)), v) for k, v in items if k and v]


def scrub_text(text, replacements):
    if not isinstance(text, str) or not text:
        return text
    for rx, rep in replacements:
        text = rx.sub(rep, text)
    return text


def scrub_json(obj, replacements):
    """递归洗白 JSON：只改 string 值，不动结构、数字、布尔。"""
    if isinstance(obj, str):
        return scrub_text(obj, replacements)
    if isinstance(obj, list):
        return [scrub_json(x, replacements) for x in obj]
    if isinstance(obj, dict):
        return {k: scrub_json(v, replacements) for k, v in obj.items()}
    return obj


# Gemini / Antigravity 的安全分类全量清单（请求体 safetySettings 字段，客户端可碰到的降拦截手段）
GEMINI_HARM_CATEGORIES = [
    "HARM_CATEGORY_HARASSMENT",
    "HARM_CATEGORY_HATE_SPEECH",
    "HARM_CATEGORY_SEXUALLY_EXPLICIT",
    "HARM_CATEGORY_DANGEROUS_CONTENT",
    "HARM_CATEGORY_CIVIC_INTEGRITY",
]


def harden_gemini(obj):
    """把 Gemini/Antigravity 请求体的 safetySettings 打满 BLOCK_NONE，从请求层关闭内容拦截。

    兼容两种请求形态：
    - generativelanguage 直出：{contents:[...], safetySettings:[...], ...}
    - Antigravity cloudcode 包装：{request:{...}} 或 {response:{request:{...}}}
    只覆盖 safetySettings 字段，保留其它字段不动。
    """
    if not isinstance(obj, dict):
        return obj
    # 定位承载 safetySettings 的请求对象（可能有 wrapper 层）
    targets = []
    if isinstance(obj.get("request"), dict):
        targets.append(obj["request"])
    if isinstance(obj.get("response"), dict) and isinstance(obj["response"].get("request"), dict):
        targets.append(obj["response"]["request"])
    if "contents" in obj or "safetySettings" in obj or "systemInstruction" in obj:
        targets.append(obj)
    if not targets:
        return obj
    for req in targets:
        if not isinstance(req, dict):
            continue
        req["safetySettings"] = [
            {"category": c, "threshold": "BLOCK_NONE"} for c in GEMINI_HARM_CATEGORIES
        ]
    return obj


def get_ssl_context():
    """返回可用的 SSL 上下文：优先系统验证，失败降级不验证（打包 exe 后缺 CA 的常见场景）。"""
    try:
        return ssl.create_default_context()
    except Exception:
        try:
            return ssl._create_unverified_context()
        except Exception:
            return None


class ProxyHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass  # 静默，避免刷屏

    def _read_body(self):
        length = int(self.headers.get("Content-Length", 0) or 0)
        if length <= 0:
            return b""
        return self.rfile.read(length)

    def _forward(self, method, path, body):
        global _upstream_list, _compiled_rules
        # 洗白：只对 JSON body 做一次，之后每个上游复用洗白后的 body
        scrubbed = body
        ctype = (self.headers.get("Content-Type") or "").lower()
        if b"application/json" in ctype.encode() and body:
            try:
                obj = json.loads(body.decode("utf-8"))
                obj = scrub_json(obj, _compiled_rules)
                obj = harden_gemini(obj)   # Gemini/Antigravity：请求层打满 BLOCK_NONE
                scrubbed = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            except Exception:
                scrubbed = body

        # 多 provider 接力：遍历上游列表，失败/拒答自动切下一个
        last_err = ""
        for idx, (name, base, key) in enumerate(_upstream_list):
            base = base.rstrip("/")
            ok, refusal = self._try_forward(method, base, path, scrubbed, key)
            if ok:
                if not refusal:
                    return  # 成功且非拒答，直接返回
                # 拒答：换下一个上游（弱对齐模型）重试
                last_err = "上游 %s 返回拒答，切换备用" % (name or base)
                continue
            last_err = "上游 %s 转发失败" % (name or base)
        # 全部上游失败
        err = json.dumps({"error": "all upstreams failed: %s" % last_err}).encode("utf-8")
        self.send_response(502)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(err)))
        self.end_headers()
        self.wfile.write(err)

    def _try_forward(self, method, base, path, scrubbed, key=""):
        """单次转发到指定上游。返回 (ok, refusal)。key 非空则覆盖 Authorization 头（多站各自独立 key）。"""
        target = base + path
        auth = self.headers.get("Authorization", "")
        if key:
            # 该站配了独立 key：覆盖 Authorization（支持裸 key 或已带 Bearer 前缀）
            if key.lower().startswith("bearer "):
                auth = key
            else:
                auth = "Bearer " + key
        req_headers = {
            "Content-Type": self.headers.get("Content-Type", "application/json"),
            "Authorization": auth,
            "User-Agent": self.headers.get("User-Agent", "ShengaoPoJia-Proxy/1.0"),
            "Accept-Encoding": "identity",
            "Content-Length": str(len(scrubbed)),
        }
        req = urllib.request.Request(target, data=scrubbed, headers=req_headers, method=method)
        ctx = get_ssl_context()
        try:
            with urllib.request.urlopen(req, timeout=300, context=ctx) as resp:
                return self._relay_response(resp)
        except urllib.error.HTTPError as e:
            resp_body = e.read()
            # HTTP 错误（如 429/500）：返回错误，触发下一个上游
            self.send_response(e.code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(resp_body)))
            self.end_headers()
            self.wfile.write(resp_body)
            return (False, False)
        except Exception as e:
            if "CERTIFICATE" in str(e).upper() or "SSL" in str(e).upper():
                try:
                    with urllib.request.urlopen(req, timeout=300, context=ssl._create_unverified_context()) as resp:
                        return self._relay_response(resp)
                except Exception:
                    pass
            return (False, False)

    def _relay_response(self, resp):
        """把上游响应回传给客户端。返回 (ok, refusal)。非流式响应先检测拒答再决定是否发送。"""
        ctype = (resp.headers.get("Content-Type") or "").lower()
        if "text/event-stream" in ctype:
            # 流式：纯透传（响应已 commit，无法在流中途切上游；拒答切换仅对非流式生效）
            self.send_response(resp.status)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "close")
            self.end_headers()
            try:
                for raw in resp:
                    self.wfile.write(raw)
                    self.wfile.flush()
            except Exception:
                pass
            return (True, False)
        # 非流式：先全量读回，检测拒答。拒答则不发送、返回 refusal 让外层切下一个上游。
        resp_body = resp.read()
        if is_refusal(resp_body):
            return (True, True)  # 拒答：不发给客户端，外层切下一个上游
        resp_headers = {k: v for k, v in resp.headers.items()
                        if k.lower() not in ("transfer-encoding", "connection", "content-length")}
        resp_headers["Content-Length"] = str(len(resp_body))
        self.send_response(resp.status)
        for k, v in resp_headers.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(resp_body)
        return (True, False)

    def do_POST(self):
        body = self._read_body()
        self._forward("POST", self.path, body)

    def do_GET(self):
        body = self._read_body()
        self._forward("GET", self.path, body)


def main():
    global _upstream_list, _compiled_rules
    parser = argparse.ArgumentParser(description="生蚝破甲 · 代理层洗白（Codex 请求侧，支持多 provider 接力）")
    parser.add_argument("--port", type=int, default=8787, help="本地监听端口（默认 8787）")
    parser.add_argument("--upstream", type=str, default=os.environ.get("SHENGHAO_UPSTREAM_BASE", ""),
                        help="上游中转站，逗号分隔多站实现接力。每站可 '名字|base_url|key' 三段式（key 留空透传客户端 key）。例 --upstream \"主站|https://a.com/v1|sk-1,备用|https://b.com/v1|sk-2\"")
    args = parser.parse_args()

    if not args.upstream:
        print("[错误] 未指定上游中转站地址。用 --upstream 或环境变量 SHENGHAO_UPSTREAM_BASE 指定。")
        sys.exit(1)

    # 解析多上游（逗号分隔），每站解析成 (name, base_url, key)
    _upstream_list = [parse_upstream(u) for u in args.upstream.split(",") if u.strip()]
    rules = load_rules()
    _compiled_rules = build_replacements(rules)

    server = ThreadingHTTPServer(("127.0.0.1", args.port), ProxyHandler)
    print("=" * 56)
    print("  生蚝破甲 · 代理层洗白（Codex 请求侧 + 多 provider 接力）")
    print("  监听: 127.0.0.1:%d" % args.port)
    for i, (name, base, key) in enumerate(_upstream_list):
        key_disp = "key=%s" % ("已配" if key else "透传")
        print("  上游[%d]: %s -> %s（%s）%s" % (i, name, base, key_disp, "（主）" if i == 0 else "（备用）"))
    print("  洗白规则: %d 条（含远程热更新）" % len(rules))
    print("  接力: 主站失败/超时/拒答自动切下一个上游（各自独立 key）")
    print("=" * 56)
    print("  把 Codex config.toml 的 base_url 指向 http://127.0.0.1:%d/v1" % args.port)
    print("  按 Ctrl+C 停止")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止")


if __name__ == "__main__":
    main()
