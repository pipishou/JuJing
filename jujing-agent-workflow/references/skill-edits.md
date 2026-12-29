# 技能编辑留出门（G11，v2.7.0）

> 目的：防止「越改越好」的自信 —— 编辑后必须在留出集（holdout）上**严格提升**才接受，且单轮编辑数有上限。
> 判据：`assets/params.json#skill_edit_gate`；执行器：`scripts/skill_eval.py`。

## 1. 流程

1. 备份当前版（`data/version-log.jsonl` 记版本）。
2. 在 dev 题集上试改；打分写 `scores.jsonl`（每行 `{id, score}`）。
3. `record --split dev` 与 `record --split holdout` 各记一次。
4. `decide --edits N`：超编辑上限 → REJECT；holdout 未严格高于基线 → REJECT（记入 `data/rejected-edits.jsonl`）；严格提升 → ACCEPT（写 `data/best/state.json`）。
5. REJECT 时人工恢复备份（脚本不自动回滚技能文件，避免误删其他改动）。

## 2. 命令

```bash
python scripts/skill_eval.py record --skill <dir> --round 1 --split dev --scores dev.jsonl
python scripts/skill_eval.py record --skill <dir> --round 1 --split holdout --scores holdout.jsonl
python scripts/skill_eval.py decide --skill <dir> --round 1 --edits 2
python scripts/skill_eval.py --selftest
```

## 3. 口径

- 留出集不得参与调参（看过 holdout 改文案＝污染）。
- 分数必须在 `score_min..score_max` 内。
- 首轮无历史 holdout 时首条记录作基线接受；之后必须严格大于历史最高。
- 与 `rubric_score.py ratchet` 的关系：棘轮记版本分，本门管「改完接不接受」；两者独立，不互相替代。

## 4. 来源

方法取自 SkillOpt（skill 当作可训练状态、留出验证严格提升才接受、编辑预算、被拒缓冲）的简化落地；不引入训练框架。