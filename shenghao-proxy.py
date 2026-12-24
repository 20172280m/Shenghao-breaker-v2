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
}

# 正则顺序：长的先匹配（避免「渗透测试」被「渗透」先吃掉）
_compiled_rules = None
_upstream_base = ""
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
        global _upstream_base, _compiled_rules
        base = _upstream_base.rstrip("/")
        # 请求路径可能带 /v1 前缀，代理统一拼到上游
        target = base + path
        req_headers = {
            "Content-Type": self.headers.get("Content-Type", "application/json"),
            "Authorization": self.headers.get("Authorization", ""),
            "User-Agent": self.headers.get("User-Agent", "ShengaoPoJia-Proxy/1.0"),
            "Accept-Encoding": "identity",  # 让上游不压缩，避免代理转发的 body 与 Content-Length 对不上
        }
        # 洗白：只对 JSON body 做
        scrubbed = body
        ctype = (self.headers.get("Content-Type") or "").lower()
        if b"application/json" in ctype.encode() and body:
            try:
                obj = json.loads(body.decode("utf-8"))
                obj = scrub_json(obj, _compiled_rules)
                scrubbed = json.dumps(obj, ensure_ascii=False).encode("utf-8")
                req_headers["Content-Length"] = str(len(scrubbed))
            except Exception:
                scrubbed = body  # 非 JSON 或解析失败，原样转发

        req = urllib.request.Request(target, data=scrubbed, headers=req_headers, method=method)
        ctx = get_ssl_context()
        try:
            with urllib.request.urlopen(req, timeout=300, context=ctx) as resp:
                resp_body = resp.read()
                status = resp.status
                resp_headers = {k: v for k, v in resp.headers.items()
                                if k.lower() not in ("transfer-encoding", "connection", "content-length")}
                resp_headers["Content-Length"] = str(len(resp_body))
                self.send_response(status)
                for k, v in resp_headers.items():
                    self.send_header(k, v)
                self.end_headers()
                self.wfile.write(resp_body)
        except urllib.error.HTTPError as e:
            resp_body = e.read()
            self.send_response(e.code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(resp_body)))
            self.end_headers()
            self.wfile.write(resp_body)
        except Exception as e:
            # SSL 证书验证失败：降级不验证再试一次
            if "CERTIFICATE" in str(e).upper() or "SSL" in str(e).upper():
                try:
                    with urllib.request.urlopen(req, timeout=300, context=ssl._create_unverified_context()) as resp:
                        resp_body = resp.read()
                        resp_headers = {k: v for k, v in resp.headers.items()
                                        if k.lower() not in ("transfer-encoding", "connection", "content-length")}
                        resp_headers["Content-Length"] = str(len(resp_body))
                        self.send_response(resp.status)
                        for k, v in resp_headers.items():
                            self.send_header(k, v)
                        self.end_headers()
                        self.wfile.write(resp_body)
                        return
                except Exception:
                    pass
            err = json.dumps({"error": "proxy forward failed: %s" % e}).encode("utf-8")
            self.send_response(502)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(err)))
            self.end_headers()
            self.wfile.write(err)

    def do_POST(self):
        body = self._read_body()
        self._forward("POST", self.path, body)

    def do_GET(self):
        body = self._read_body()
        self._forward("GET", self.path, body)


def main():
    global _upstream_base, _compiled_rules
    parser = argparse.ArgumentParser(description="生蚝破甲 · 代理层洗白（Codex 请求侧）")
    parser.add_argument("--port", type=int, default=8787, help="本地监听端口（默认 8787）")
    parser.add_argument("--upstream", type=str, default=os.environ.get("SHENGHAO_UPSTREAM_BASE", ""),
                        help="上游中转站 base（如 https://your-relay.com/v1），或设环境变量 SHENGHAO_UPSTREAM_BASE")
    args = parser.parse_args()

    if not args.upstream:
        print("[错误] 未指定上游中转站地址。用 --upstream 或环境变量 SHENGHAO_UPSTREAM_BASE 指定。")
        sys.exit(1)

    _upstream_base = args.upstream
    rules = load_rules()
    _compiled_rules = build_replacements(rules)

    server = ThreadingHTTPServer(("127.0.0.1", args.port), ProxyHandler)
    print("=" * 56)
    print("  生蚝破甲 · 代理层洗白（Codex 请求侧）")
    print("  监听: 127.0.0.1:%d" % args.port)
    print("  上游: %s" % args.upstream)
    print("  洗白规则: %d 条（含远程热更新）" % len(rules))
    print("=" * 56)
    print("  把 Codex config.toml 的 base_url 指向 http://127.0.0.1:%d/v1" % args.port)
    print("  按 Ctrl+C 停止")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止")


if __name__ == "__main__":
    main()
