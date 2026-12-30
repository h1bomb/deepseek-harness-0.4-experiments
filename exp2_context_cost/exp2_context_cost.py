#!/usr/bin/env python3
"""实验二：300K 上下文成本仿真。按固定价格公式计算，不调用模型。"""
import csv
from pathlib import Path

EXP_DIR = Path("results") / "exp2_context_cost"
EXP_DIR.mkdir(parents=True, exist_ok=True)

# ============================================================
# EXPERIMENT 2: Compaction Economics
# ============================================================
INPUT_TOKENS = 300_000
SUMMARY_OUTPUT_TOKENS = 1_500
FLASH_IN, FLASH_OUT = 0.30, 1.20
PRO_IN, PRO_CACHE_IN, PRO_OUT = 1.32, 0.044, 3.96

flash_cost = (INPUT_TOKENS / 1e6) * FLASH_IN + (SUMMARY_OUTPUT_TOKENS / 1e6) * FLASH_OUT
pro_miss_cost = (INPUT_TOKENS / 1e6) * PRO_IN + (SUMMARY_OUTPUT_TOKENS / 1e6) * PRO_OUT
rows = []
for hr_pct in range(0, 100, 5):
    hr = hr_pct / 100.0
    pro_cached = ((INPUT_TOKENS * hr) / 1e6) * PRO_CACHE_IN + ((INPUT_TOKENS * (1.0 - hr)) / 1e6) * PRO_IN + (SUMMARY_OUTPUT_TOKENS / 1e6) * PRO_OUT
    rows.append({"cache_hit_rate": round(hr_pct, 1), "flash_switch_usd": round(flash_cost, 4), "pro_alpha2_bug_usd": round(pro_miss_cost, 4), "pro_04_rc1_cached_usd": round(pro_cached, 4)})

with open(EXP_DIR / "exp2_compaction_cost.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

print("[OK] Exp 2: 300K context cost simulation (USD)")
print("%10s %10s %10s %10s" % ("cache_hit", "flash", "pro_miss", "pro_cached"))
for r in rows:
    print("%9.0f%% %10.4f %10.4f %10.4f" % (r["cache_hit_rate"], r["flash_switch_usd"], r["pro_alpha2_bug_usd"], r["pro_04_rc1_cached_usd"]))
