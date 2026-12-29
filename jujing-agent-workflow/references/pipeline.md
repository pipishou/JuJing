# 交付节点图（Pipeline，G10，v2.7.0）

> 目的：多 agent/多阶段交付时，把 work package 的状态与依赖画成可校验的图。
> 判据：`assets/params.json#pipeline`；模板：`assets/pipeline-template.md`；执行器：`scripts/pipeline_check.py`。

## 1. 数据形状

`data/pipeline/<name>.json`：

```json
{
  "id": "pipeline-01",
  "title": "交付主线",
  "nodes": [
    {"id": "n1", "kind": "build", "status": "done", "depends_on": []},
    {"id": "n2", "kind": "review", "status": "for_review", "depends_on": ["n1"]}
  ]
}
```

- `status` ∈ `planned` / `in_progress` / `for_review` / `approved` / `done`。
- `node_kinds` ∈ `build` / `review` / `test` / `merge` / `release`。
- 依赖：`depends_on` 必须指向存在的节点；不得成环；`approved`/`done` 节点的前置必须先完成。

## 2. 命令

```bash
python scripts/pipeline_check.py --dir data/pipeline
python scripts/pipeline_check.py --file path.json
python scripts/pipeline_check.py --selftest
```

## 3. 试点范围

- 先用于 ②b 技术方案与 ③ 开发的 work package；一份流水线一个 JSON。
- 可选件：未写不判；写了必须过 `pipeline_check.py`。
- 每 mission 结束对照 `references/spec-delta.md` 的归档复盘一起看。