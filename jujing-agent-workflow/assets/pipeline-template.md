# 交付节点图模板（G10）

一份流水线一个 JSON，放 `data/pipeline/<name>.json`：

```json
{
  "id": "pipeline-01",
  "title": "交付主线",
  "nodes": [
    {"id": "n1", "kind": "build", "status": "done", "depends_on": []},
    {"id": "n2", "kind": "review", "status": "for_review", "depends_on": ["n1"]},
    {"id": "n3", "kind": "test", "status": "planned", "depends_on": ["n2"]},
    {"id": "n4", "kind": "merge", "status": "planned", "depends_on": ["n3"]},
    {"id": "n5", "kind": "release", "status": "planned", "depends_on": ["n4"]}
  ]
}
```

- 状态五态：`planned` → `in_progress` → `for_review` → `approved` → `done`。
- 节点种类：`build` / `review` / `test` / `merge` / `release`。
- `approved`/`done` 节点的前置必须已完成；不得成环、不得指向不存在节点。
- 校验：`python scripts/pipeline_check.py --dir data/pipeline`。