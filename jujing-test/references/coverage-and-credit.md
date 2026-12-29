# 覆盖账本 · 测试可信度 · 交互预算对账（v0.3.0 起）

> 来源：46 号文 G3（对标 bugx/ponder 等覆盖账本与可复跑命令指纹）、G13（Trystan-SA/agent-skills 测试可信度：负样本校验/降标留痕/恒真断言扫描）、G14（click budget/KLM/上线对账）。三块均为 `run.json` 的可选块，不写不判；写了由 `test_gate.py` 校验（E25/E26/E27）。

## 1. coverage_ledger（E25）

```json
"coverage_ledger": {
  "requirements": ["REQ-01", "REQ-02", "REQ-03"],
  "covered": [{"req": "REQ-01", "item": "IT-001", "channel": "C1"}],
  "gaps": [{"req": "REQ-02", "reason": "无测试账号", "owner": "业务负责人"}],
  "runs": [{"cmd": "pytest -q", "exit_code": 0, "output_fingerprint": "sha256:…"}]
}
```

- 每个 requirement 必须有去处：被 `covered` 指向，或进 `gaps` 并写 `reason` + `owner`；两者都没有 → E25。
- `covered.item` 必须存在且状态不是 `not_run`/`blocked`（未执行的用例不算覆盖）。
- `runs` 写了就必须每条有复跑命令、退出码、输出指纹（≥8 字符）——断点续跑与复算靠它。
- 需求/风险源清单在 T1 计划里与用例同源；覆盖率可算 `covered 需求数 / requirements 数`，但不设百分比门槛，缺口有主即可。

## 2. test_quality（E26）

```json
"test_quality": {
  "negative_checks": [{"id": "N1", "scenario": "注入错数应判 fail", "expected_verdict": "fail", "observed_verdict": "fail", "evidence": "neg-01.txt"}],
  "tautology_scan": {"checked": 12, "found": 0, "findings": []},
  "lowered_bar": []
}
```

- `negative_checks`：至少一条「注入坏值应被拒」的负样本；`observed_verdict` 必须等于 `expected_verdict`（fail/blocked），否则说明测试过松/恒真。
- `tautology_scan`：恒真断言扫描（`expect(x).toBe(x)`、永远成立的条件）：`checked>0`、`found == len(findings)`；`release=pass` 时不允许有 `fixed != true` 的发现。
- `lowered_bar`：任何降低原标准的记录必须写 `from/to/reason/approved_by` 四件；空数组＝没有降标。
- 恒真断言未清零不得放行；临时降标无批准人不得记入台账。

## 3. ux_budget（E27）

```json
"ux_budget": {
  "commitments": [{"id": "UX-1", "metric": "主任务点击数", "target": "≤3", "measured": "3", "source": "埋点", "verdict": "hit"}]
}
```

- 每条含 id/metric/target/measured/source/verdict；verdict 只能是 hit/miss/unverified。
- `unverified` 必须写 `reason`（为什么未测＋补测时间）；`miss` 必须写 `disposition`（接受/退回/backlog）。未测不得当达标。
- 指标口径与产品侧 `references/ux-budget.md` 一致（主任务点击数/时长/首屏/等待阈值）；实测来源写明埋点、日志或计时。
