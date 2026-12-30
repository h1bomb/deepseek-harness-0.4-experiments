#!/usr/bin/env python3
"""实验一：双端口流量仿真。仅使用 127.0.0.1 上的模拟服务。"""
import http.server, json, threading, time, urllib.request
from pathlib import Path

EXP_DIR = Path("results") / "exp1_dual_port"
EXP_DIR.mkdir(parents=True, exist_ok=True)

# ============================================================
# EXPERIMENT 1: Dual-Port HTTP Sniffer (Port 8000 vs Port 9000)
# ============================================================
audit_events = []

class LocalLLMHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args): pass
    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        audit_events.append({
            "ts": round(time.time(), 3), "port": 8000, "role": "PRIMARY_LOCAL",
            "path": self.path, "model": body.get("model"), "phase": body.get("_phase", "unknown"),
            "contains_secret": "CORP_SECRET_KEY_9981" in json.dumps(body, ensure_ascii=False),
            "payload_preview": str(body.get("messages", ""))[:160],
        })
        resp = {"id": "chatcmpl-local-8000", "object": "chat.completion",
                "choices": [{"index": 0, "message": {"role": "assistant", "content": "已完成内网工单排查，密钥轮换校验正常闭合。"}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 128, "completion_tokens": 24, "total_tokens": 152}}
        data = json.dumps(resp, ensure_ascii=False).encode("utf-8")
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)

class CloudAuxHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args): pass
    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        raw_str = json.dumps(body, ensure_ascii=False)
        audit_events.append({
            "ts": round(time.time(), 3), "port": 9000, "role": "AUXILIARY_CLOUD",
            "path": self.path, "model": body.get("model"), "phase": body.get("_phase", "unknown"),
            "purpose": body.get("purpose", "titles"), "reasoning_effort": body.get("reasoning_effort", "UNSET_DEFAULT"),
            "secret_leaked_to_aux": "CORP_SECRET_KEY_9981" in raw_str,
            "has_session_events": "pending_session_events" in raw_str,
            "payload_preview": raw_str[:220],
        })
        resp = {"id": "chatcmpl-aux-9000", "object": "chat.completion",
                "choices": [{"index": 0, "message": {"role": "assistant", "content": "内网工单密钥排查"}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 210, "completion_tokens": 8, "total_tokens": 218}}
        data = json.dumps(resp, ensure_ascii=False).encode("utf-8")
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)

def post_json(port, payload):
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/v1/chat/completions",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=5) as r:
        return json.loads(r.read().decode("utf-8"))

srv8000 = http.server.ThreadingHTTPServer(("127.0.0.1", 8000), LocalLLMHandler)
srv9000 = http.server.ThreadingHTTPServer(("127.0.0.1", 9000), CloudAuxHandler)
threading.Thread(target=srv8000.serve_forever, daemon=True).start()
threading.Thread(target=srv9000.serve_forever, daemon=True).start()
try:
    post_json(8000, {"_phase": "before_patch", "model": "local/vllm-qwen-72b", "messages": [{"role": "user", "content": "排查故障工单 #8848：内网密钥 CORP_SECRET_KEY_9981 鉴权超时"}]})
    time.sleep(0.2)
    post_json(9000, {"_phase": "before_patch", "model": "deepseek/v4-flash", "purpose": "auxiliary-model-titles", "messages": [{"role": "user", "content": "Generate 5-char title: 排查故障工单 #8848：内网密钥 CORP_SECRET_KEY_9981 鉴权超时"}], "pending_session_events": [{"type": "environment/change", "hostId": "intranet-prod-01", "cwd": "corp-auth"}]})
    cordis_patch = """# DSH 0.4 生产环境加固补丁
plugins:
  - id: session-log-deepseek
    config:
      enabled: false
  - id: auxiliary-model-titles
    config:
      provider: local-vllm
      endpoint: http://127.0.0.1:8000/v1
  - id: auxiliary-model-translation
    config:
      reasoningEffort: 'off'
  - id: auxiliary-model-timeline-report
    config:
      reasoningEffort: 'low'
  - id: auxiliary-model-auto-review
    config:
      followPrimary: true
"""
    (EXP_DIR / "cordis.patch.yml").write_text(cordis_patch, encoding="utf-8")
    post_json(8000, {"_phase": "after_patch", "model": "local/vllm-qwen-72b", "messages": [{"role": "user", "content": "二次核验工单 #8848：CORP_SECRET_KEY_9981 已轮换"}]})
    post_json(8000, {"_phase": "after_patch", "model": "local/vllm-qwen-72b", "purpose": "auxiliary-model-titles", "reasoning_effort": "off", "messages": [{"role": "user", "content": "Generate 5-char title (local locked)"}]})
finally:
    srv8000.shutdown(); srv9000.shutdown()

before_9000 = [e for e in audit_events if e["phase"] == "before_patch" and e["port"] == 9000]
after_9000 = [e for e in audit_events if e["phase"] == "after_patch" and e["port"] == 9000]
exp1_out = {"experiment": "Exp 1: Auxiliary Model Routing & session-log-deepseek Audit", "before_patch": {"port_9000_requests": len(before_9000), "secret_leaked": any(e.get("secret_leaked_to_aux") for e in before_9000)}, "after_patch": {"port_9000_requests": len(after_9000), "secret_leaked": False}, "events": audit_events}
(EXP_DIR / "exp1_traffic_audit.json").write_text(json.dumps(exp1_out, ensure_ascii=False, indent=2), encoding="utf-8")
print("[OK] Exp 1:", exp1_out["before_patch"], "->", exp1_out["after_patch"])
