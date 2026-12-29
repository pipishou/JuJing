# 上下文纪律（Context Discipline，G4/G6，v2.7.0）

> 目的：长会话里重复读文件、反复压缩、工具刷屏会侵蚀判断；把可观测指标落盘。
> 判据：`assets/params.json#context_discipline`；执行器：`scripts/session_metrics.py`、`scripts/routing_eval.py`。

## 1. 观测线（不是硬上限）

- 同一文件重复读次数超过 `assets/params.json#context_discipline.max_reload_same_file` → 自己停一下，改看已读摘要或检索命中段。
- 压缩（compaction）后必须重载的名单：`compaction_reload`（`SKILL.md`、`assets/params.json`、`references/stages/02b-plan.md`）——摘要可能丢键名/判据。
- 这些是**观测线**：超线只提示，不拦工具；登记在回执里供复盘。

## 2. 会话指标（G6）

```bash
python scripts/session_metrics.py <session.v4.jsonl.zstd> [--out data/metrics.jsonl]
python scripts/session_metrics.py --selftest
```

指标：`user_turns`（剔除 system-reminder/available_skills/checkpoint 注入）、`assistant_messages`、`tool_calls`、`compactions`、`distinct_files`、`repeated_file_reads`、`top_tools`。
每次会话收尾跑一次，追加到 `data/metrics.jsonl`；不造数、不补记历史。

## 3. 路由评估（G6）

`evals/test-prompts.json` 的题目可带 `expected_route` 金标；预测写 JSONL `{id, route}`，跑：

```bash
python scripts/routing_eval.py --skill <dir> --predictions preds.jsonl
```

命中率是**观测非门**（`--strict` 才非零）。没有金标时工具会提示，不假装通过。

## 4. 为什么不做硬上限

上下文是成本不是纪律分；把观测线做成硬门只会逼人绕过。真正要防的是：同一文件读十遍、压缩后凭记忆写键名、把注入当用户指令。