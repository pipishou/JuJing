# 聚鲸测试模板

## run.json（判定源，schema 3）

```json
{
  "id": "RUN-20261208-001",
  "mode": "T2",
  "schema": 3,
  "executor": "tester-A",
  "authorization": {"by": "业务负责人", "scope": "被测环境，读写测试数据",
                    "allow": ["模拟点击", "只读查库"], "forbid": ["删除数据", "改配置"],
                    "granted_at": "2026-12-08", "valid_rounds": 3},
  "object": {"name": "被测对象", "profile": "P1", "build": "v0.12.13", "scope": "登录与导出"},
  "started_at": "2026-12-08T10:00:00+08:00",
  "fact_sources": ["Project 基准", "缺陷回归"],
  "exit_conditions": ["什么时候停：例如 S0/S1 清零，或出现不可逆风险"],
  "not_doing": [{"item": "不测什么", "reason": "为什么这次不测"}],
  "gates": {"G-T0": "pass", "G-T1": "pass", "G-T2": "pass", "G-T3": "pending"},
  "roles": [{"id": "admin", "role": "管理员"}, {"id": "approver", "role": "审批人"}],
  "items": [
    {
      "id": "IT-001", "title": "一句话用例", "method": "UI 点击 / 接口 / 落库比对", "role": "admin",
      "channels": ["C1", "C3"],
      "expected": "期望", "actual": "实际",
      "status": "pass|fail|partial|blocked|not_run|flaky",
      "severity": "S0|S1|S2|S3",
      "attribution": "product|impl|spec|test|env|data|unknown",
      "attribution_evidence": "归属依据（非 unknown 必填；也可写成 attribution:{type, evidence}）",
      "block_reason": "blocked 必填",
      "partial_reason": "partial 必填：哪部分验过、哪部分未验",
      "observed": 1, "total": 3,
      "evidence": [
        {"level": "E0|E1|E2|E3", "kind": "截图/响应/日志/SQL/轨迹", "ref": "文件路径或 URL",
         "replay": "重放命令（非通过项或 E2+ 必填）"}
      ]
    }
  ],
  "recheck": {"reviewer": "tester-B", "basis": ["raw", "gate", "business"], "verdict": "pass", "findings": []},
  "carryover": [{"from_run": "RUN-20261130-000", "item_id": "IT-009", "severity": "S2", "status": "fail", "disposition": "retest"}],
  "numbers": {"items_total": 1, "pass": 1, "fail": 0, "partial": 0, "blocked": 0, "not_run": 0, "flaky": 0,
              "S0": 0, "S1": 0, "S2": 1, "S3": 0},
  "release": {"verdict": "pass|conditional|fail", "reason": "为什么", "owner": "conditional 必填"},
  "assessment": {"calibration": {"tpr": 0.9, "tnr": 0.85, "sample": 40}}
}
```

字段纪律：`numbers` 必须能从 items 数出来（含 partial）；`evidence.ref` 指向可打开的东西；`replay` 是命令或文件路径，不写「见上」；`assessment` 只在用了 C12 时必填。
schema 3 必填：`authorization`、`executor`、`object.build`；可选 `roles` / `recheck` / `carryover`（写了就校验）。schema 2 旧 run 仍可复算，不追溯。

## run.json 可选块：coverage_ledger / test_quality / ux_budget（v0.3.0 起）

```json
"coverage_ledger": {
  "requirements": ["REQ-01", "REQ-02"],
  "covered": [{"req": "REQ-01", "item": "IT-001", "channel": "C1"}],
  "gaps": [{"req": "REQ-02", "reason": "<为什么没覆盖>", "owner": "<谁认领>"}],
  "runs": [{"cmd": "<复跑命令>", "exit_code": 0, "output_fingerprint": "<sha256 前 8+ 位>"}]
},
"test_quality": {
  "negative_checks": [{"id": "N1", "scenario": "<注入坏值>", "expected_verdict": "fail", "observed_verdict": "fail", "evidence": "<文件>"}],
  "tautology_scan": {"checked": 12, "found": 0, "findings": []},
  "lowered_bar": []
},
"ux_budget": {
  "commitments": [{"id": "UX-1", "metric": "主任务点击数", "target": "≤3", "measured": "<实测>", "source": "<埋点/计时>", "verdict": "hit|miss|unverified", "reason": "<unverified 必填>", "disposition": "<miss 必填>"}]
}
```

三块都可选；写了即判：E25 覆盖账本、E26 测试可信度、E27 交互预算对账。细则见 `references/coverage-and-credit.md`。
## run.pms.json（兼容视图，派生）

给只认五态的下游工具用：`python scripts/compat_view.py <run 目录>` → 同目录 `run.pms.json`（cases + counts + release）。不要手改，也不当判定源。

## summary.json（派生）

```json
{"run_id": "RUN-20261208-001", "mode": "T2",
 "numbers": {"items_total": 1, "pass": 1, "fail": 0, "partial": 0, "blocked": 0, "not_run": 0, "flaky": 0, "S0": 0, "S1": 0, "S2": 1, "S3": 0},
 "release": {"verdict": "pass"},
 "generated_from": "run.json"}
```

只允许脚本从 `run.json` 生成；手改数字视为破坏判定源。

## 01-计划.md

```markdown
# 计划：<对象> <run-id>
## 对象与范围
## 事实来源
## 退出条件
## 授权与角色（authorization / roles）
## 通道与工具
## 用例清单
| id | 用例 | 角色 | 通道 | 期望 | 严重度预估 |
```

## 03-验收.md

```markdown
# 验收：<对象> <run-id>
## 结论（一行）
## 数字（从 run.json 复算）
## 未收敛项（S0/S1）
## 已放行但带风险
## 归属统计
## 二次校验（recheck 结论与发现）
## 重放与证据位置
## 反证信号（什么情况说明本次结论错了）
```

## 04-JHC.md（交接件）

```markdown
# JHC
- id:
- from: 聚鲸测试
- to: <工作流/产品/设计/开发>
- goal:
- user:
- acceptance: <可判的验收>
- scope:
- not_doing:
- basis: <run.json 摘要与证据路径>
- assumptions:
- open_questions:
- artifacts:
- gate: G-T3 <pass/fail/pending>
- next:
```
