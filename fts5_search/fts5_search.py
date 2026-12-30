#!/usr/bin/env python3
"""SQLite FTS5 本地检索实验，使用人工构造的会话数据。"""
import difflib, json, os, sqlite3, time
from pathlib import Path

EXP_DIR = Path("results") / "fts5_search"
EXP_DIR.mkdir(parents=True, exist_ok=True)

# ============================================================
# EXPERIMENT 3: SQLite FTS5 Thinking Chain Search & Workspace Schema v2->v3
# ============================================================
os.makedirs(EXP_DIR / "workspace/rust-core/src", exist_ok=True)
os.makedirs(EXP_DIR / "workspace/ts-extension/src", exist_ok=True)
Path(EXP_DIR / "workspace/rust-core/src/blend.rs").write_text("pub fn clamp_alpha(a: f32) -> f32 { a.clamp(0.0, 1.0) }\n")
Path(EXP_DIR / "workspace/ts-extension/src/index.ts").write_text("export const EXT_NAME = 'blend-inspector';\n")
db_path = EXP_DIR / "dsh_sessions_fts.db"
if db_path.exists(): db_path.unlink()
conn = sqlite3.connect(str(db_path))
cur = conn.cursor()
cur.execute("CREATE VIRTUAL TABLE sessions_fts USING fts5(session_id UNINDEXED, created_at UNINDEXED, title, message_text, tool_calls, thinking)")
sample_sessions = [
    ("sess_20261223_01", "2026-12-23T14:22:09+08:00", "修复图片合成边缘黑边", "已修复边界条件，所有单元测试通过。", "str_replace_editor(path='workspace/rust-core/src/blend.rs', old='a * 255.0', new='a.clamp(0.0, 1.0) * 255.0')", "检查 premultiplied alpha 混合路径：怀疑触发了 reverse_alpha_clamp_overflow 导致高光边缘回卷为负值，先在 blend.rs 加 clamp 边界保护再跑 cargo test 验证。"),
    ("sess_20261224_02", "2026-12-24T10:05:11+08:00", "TS 插件热重载排查", "已更新 webpack watch 配置。", "bash(cmd='pnpm --filter ts-extension test')", "确认 file watcher 在多目录工作区下只监听了主目录，需要把 workspace/ts-extension 加入 watch root。"),
    ("sess_20261225_03", "2026-12-25T19:41:30+08:00", "SQLite WAL 锁竞争优化", "已开启 busy_timeout=5000。", "str_replace_editor(path='storage/sqlite.ts', old='WAL', new='WAL + busy_timeout')", "并发写入 session log 时出现 SQLITE_BUSY，调大 busy_timeout 后重试归零。"),
]
cur.executemany("INSERT INTO sessions_fts VALUES (?, ?, ?, ?, ?, ?)", sample_sessions)
conn.commit()
t0 = time.perf_counter()
hits = cur.execute("SELECT session_id, created_at, title, message_text, snippet(sessions_fts, 5, '[MATCH]', '[/MATCH]', '...', 18), tool_calls FROM sessions_fts WHERE sessions_fts MATCH 'reverse_alpha_clamp_overflow'").fetchall()
elapsed_ms = round((time.perf_counter() - t0) * 1000, 3)
conn.close()

ws_v2 = {"schemaVersion": 2, "id": "ws_default", "name": "blend-monorepo", "path": "workspace/rust-core"}
ws_v3 = {"schemaVersion": 3, "id": "ws_default", "name": "blend-monorepo", "environments": [{"id": "env_main", "hostId": "local", "path": "workspace/rust-core", "role": "primary"}, {"id": "env_ext", "hostId": "local", "path": "workspace/ts-extension", "role": "attached"}]}
ws_diff = "".join(difflib.unified_diff(json.dumps(ws_v2, indent=2).splitlines(True), json.dumps(ws_v3, indent=2).splitlines(True), fromfile="storages/workspace.json (v0.3 Schema v2)", tofile="storages/workspace.json (v0.4 Schema v3)"))
rollback_error = "UnknownSessionEventError: Unsupported event type 'environment/change' at seq=1 (DSH 0.3.0-rc.5 cannot mount Schema v3 workspace)"
exp3_out = {"experiment": "Exp 3: SQLite FTS5 Thinking Chain Search & Workspace Schema v2->v3", "mounted_dirs": ["workspace/rust-core", "workspace/ts-extension"], "fts_query": "reverse_alpha_clamp_overflow", "elapsed_ms": elapsed_ms, "hits": [{"session_id": h[0], "created_at": h[1], "title": h[2], "message_text": h[3], "thinking_hit": h[4], "tool_calls": h[5]} for h in hits], "workspace_diff": ws_diff, "v03_rollback_error": rollback_error}
(EXP_DIR / "exp3_fts_workspace.json").write_text(json.dumps(exp3_out, ensure_ascii=False, indent=2), encoding="utf-8")
print("[OK] Exp 3: FTS5 hit in %.3f ms" % elapsed_ms)
for h in exp3_out["hits"]:
    print(h["session_id"], h["title"], h["thinking_hit"])
