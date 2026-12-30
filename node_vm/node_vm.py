#!/usr/bin/env python3
"""Node.js vm 上下文测试：比较连续执行时的顶层 const 声明与块级作用域。"""
import json, subprocess
from pathlib import Path

EXP_DIR = Path("results") / "node_vm"
EXP_DIR.mkdir(parents=True, exist_ok=True)

# ============================================================
# EXPERIMENT 4: Cordis 0.4 Breaking API & Node PTC scoped-repl
# ============================================================
node_classic = subprocess.run(["node", "-e", "const vm=require('vm'); const ctx=vm.createContext({}); const out=[]; for(let t=1;t<=2;t++){try{out.push({turn:t,ok:true,value:vm.runInContext('const probe = 1; probe + 1;',ctx)})}catch(e){out.push({turn:t,ok:false,error:e.name+': '+e.message})}} console.log(JSON.stringify(out));"], capture_output=True, text=True, check=True)
node_scoped = subprocess.run(["node", "-e", "const vm=require('vm'); const ctx=vm.createContext({shared:{}}); const out=[]; for(let t=1;t<=2;t++){try{out.push({turn:t,ok:true,value:vm.runInContext('{ const probe = 1; shared.v = probe + 1; shared.v; }',ctx)})}catch(e){out.push({turn:t,ok:false,error:e.name+': '+e.message})}} console.log(JSON.stringify(out));"], capture_output=True, text=True, check=True)
exp4_out = {"experiment": "Exp 4: Cordis 0.4 Breaking Changes & Node PTC scoped-repl", "classic_repl_runs": json.loads(node_classic.stdout), "scoped_repl_runs": json.loads(node_scoped.stdout)}
(EXP_DIR / "exp4_plugin_ptc.json").write_text(json.dumps(exp4_out, ensure_ascii=False, indent=2), encoding="utf-8")
print("[OK] Node vm classic:", json.dumps(exp4_out["classic_repl_runs"], ensure_ascii=False))
print("[OK] Node vm scoped:", json.dumps(exp4_out["scoped_repl_runs"], ensure_ascii=False))
