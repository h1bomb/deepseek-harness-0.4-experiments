# DeepSeek Harness 0.4 配套实验

本仓库是「为什么叫QQ」频道《DeepSeek Harness 0.4》视频的配套实验代码，不是 DeepSeek 官方代码。

This repository contains the companion experiments for the 「为什么叫QQ」 video on DeepSeek Harness 0.4. It is not official DeepSeek code. Experiments 1 and 2 are simulations; the SQLite FTS5 and Node.js vm experiments run locally.

## 实验说明

| 实验 | 类型 | 内容 |
| --- | --- | --- |
| 实验一：`exp1_dual_port/exp1_dual_port.py` | **仿真** | 在本机 `127.0.0.1` 的 8000 和 9000 端口启动两个模拟 HTTP 服务，分别代表本地主模型和云端辅助模型。脚本自行发送预设请求，比较修改前后 9000 端口收到的请求。修改后的那一轮只是直接改向 8000 端口发送请求，脚本生成的 `cordis.patch.yml` 仅作为示例保存，不会被实际加载。不会访问任何真实模型或外部服务。 |
| 实验二：`exp2_context_cost/exp2_context_cost.py` | **仿真** | 按固定公式和视频制作时使用的价格，计算 300,000 输入 token、1,500 输出 token 在 0% 到 95% 缓存命中率下的单次上下文压缩成本。不调用 API，价格不代表当前报价。 |
| FTS5 检索：`fts5_search/fts5_search.py` | **本地真实运行** | 真实使用 Python 自带的 SQLite FTS5，向全文索引写入 3 条人工构造的会话，并检索只出现在思考内容中的关键词。同文件还会生成人工构造的工作区 Schema v2 和 v3 之间的差异；其中的回滚错误信息是预设文本，并非 DeepSeek Harness 实际返回。 |
| Node vm：`node_vm/node_vm.py` | **本地真实运行** | 真实调用本机 Node.js 的 `vm` 模块，在同一上下文中连续执行两次代码：一次使用顶层 `const`，另一次把声明放进块级作用域。这是独立的 JavaScript 测试，没有运行 DeepSeek Harness 本身，也不代表 `vm` 是安全沙箱。 |

原视频工程中的动画、绘图和视频代码未包含在本仓库中。

## 依赖

- Python 3.8 或更高版本。只使用 Python 标准库，无需安装 pip 包。
- FTS5 实验要求 Python 所带的 SQLite 编译时启用了 FTS5（常见发行版默认启用）。
- Node vm 实验需要 Node.js，并确保 `node` 命令在 PATH 中。只使用 Node.js 内置模块，无需安装 npm 包。
- 已在 Python 3.13.5、Node.js 24.24.0 上验证。

## 运行方式

在本仓库根目录运行，四个脚本可以各自单独运行：

```bash
python3 exp1_dual_port/exp1_dual_port.py
python3 exp2_context_cost/exp2_context_cost.py
python3 fts5_search/fts5_search.py
python3 node_vm/node_vm.py
```

运行前请确认本机 8000 和 9000 端口未被占用。如果系统设置了 HTTP 代理，导致本机请求被转发，可以这样运行实验一：

```bash
no_proxy=127.0.0.1,localhost NO_PROXY=127.0.0.1,localhost python3 exp1_dual_port/exp1_dual_port.py
```

结果会写入当前目录下的 `results/`。

## 预期输出

实验一：

```text
[OK] Exp 1: {'port_9000_requests': 1, 'secret_leaked': True} -> {'port_9000_requests': 0, 'secret_leaked': False}
```

实验二（单位：美元，以下为节选）：

```text
[OK] Exp 2: 300K context cost simulation (USD)
 cache_hit      flash   pro_miss pro_cached
        0%     0.0918     0.4019     0.4019
       90%     0.0918     0.4019     0.0574
```

FTS5 检索：

```text
[OK] Exp 3: FTS5 hit in 0.153 ms
sess_20261223_01 修复图片合成边缘黑边 ... [MATCH]reverse_alpha_clamp_overflow[/MATCH] ...
```

检索耗时每次运行会略有不同。

Node vm：

```text
[OK] Node vm classic: [{"turn": 1, "ok": true, "value": 2}, {"turn": 2, "ok": false, "error": "SyntaxError: Identifier 'probe' has already been declared"}]
[OK] Node vm scoped: [{"turn": 1, "ok": true, "value": 2}, {"turn": 2, "ok": true, "value": 2}]
```

## 许可证

[MIT](LICENSE)
