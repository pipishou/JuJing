# 规格增量（Spec Delta，G2，v2.7.0）

> 目的：让「改了什么」相对已批准的基线可机读、可推进、可归档；不让规格在聊天里偷偷漂移。
> 判据：`assets/params.json#spec_delta`；模板：`assets/spec-delta-template.json`；执行器：`scripts/spec_delta.py`。

## 1. 数据形状

```json
{
  "id": "SD-2026-12-29-01",
  "title": "一句话说明这次改什么",
  "status": "planned",
  "base": "被改的基线版本或文件",
  "changes": [{"kind": "changed", "path": "references/x.md", "summary": "…"}],
  "packages": ["垂直切片/工单 id"],
  "created": "2026-12-29"
}
```

- `status` ∈ `planned` → `in_progress` → `for_review` → `approved` → `done`，**只进不退**。
- `changes[].kind` ∈ `added` / `changed` / `removed` / `renamed`。
- 增量文件放 `data/spec-delta/<id>.json`；归档在 `data/spec-delta/archive/`。

## 2. 命令

```bash
python scripts/spec_delta.py new --id SD-... --title "…" --base main      # 新建 planned 增量
python scripts/spec_delta.py check data/spec-delta/SD-....json           # 校验
python scripts/spec_delta.py status data/spec-delta/SD-....json approved  # 只能前进
python scripts/spec_delta.py archive data/spec-delta/SD-....json          # 仅 done 可归档
```

归档会写 `<id>.json` 与 `<id>-mission-review.md`（每 mission 复盘）。

## 3. 与阶段的关系

- 需求/方案阶段产出增量；开发按 `packages` 拆卡；测试按增量核对覆盖；版本记录指向增量 id。
- **未批准的增量不得进入发布**；已归档增量不可再改（只读历史）。