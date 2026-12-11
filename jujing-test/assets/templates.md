# 聚鲸测试模板

## run.json（判定源）

```json
{
  "id": "RUN-20261208-001",
  "mode": "T2",
  "object": {"name": "被测对象", "profile": "P1", "build": "2026-12-08", "scope": "登录与导出"},
  "started_at": "2026-12-08T10:00:00+08:00",
  "fact_sources": ["Project 基准", "缺陷回归"],
  "schema": 2,
  "exit_conditions": ["什么时候停：例如 P0 用例全绿，或出现不可逆风险"],
  "not_doing": [{"item": "不测什么", "reason": "为什么这次不测"}],
  "gates": {"G-T0": "pass", "G-T1": "pass", "G-T2": "pass", "G-T3": "pending"},
  "items": [
    {
      "id": "IT-001", "title": "一句话用例", "method": "UI 点击 / 接口 / 落库比对",
      "channels": ["C1", "C3"],
      "expected": "期望", "actual": "实际",
      "status": "pass|fail|blocked|not_run|flaky",
      "severity": "S0|S1|S2|S3",
      "attribution": "product|impl|spec|test|env|data|unknown",
      "attribution_evidence": "归属依据（非 unknown 必填）",
      "block_reason": "blocked 必填",
      "observed": 1, "total": 3,
      "evidence": [
        {"level": "E0|E1|E2|E3", "kind": "截图/响应/日志/SQL/轨迹", "ref": "文件路径或 URL",
         "replay": "重放命令（失败/阻塞/flaky 或 E2+ 必填）"}
      ]
    }
  ],
  "numbers": {"items_total": 1, "pass": 1, "fail": 0, "blocked": 0, "not_run": 0, "flaky": 0,
              "S0": 0, "S1": 0, "S2": 1, "S3": 0},
  "release": {"verdict": "pass|conditional|fail", "reason": "为什么", "owner": "conditional 必填"},
  "assessment": {"calibration": {"tpr": 0.9, "tnr": 0.85, "sample": 40}}
}
```

字段纪律：`numbers` 必须能从 items 数出来；`evidence.ref` 指向可打开的东西；`replay` 是命令或文件路径，不写「见上」；`assessment` 只在用了 C12 时必填。

## summary.json（派生）

```json
{"run_id": "RUN-20261208-001", "mode": "T2",
 "numbers": {"items_total": 1, "pass": 1, "fail": 0, "blocked": 0, "not_run": 0, "flaky": 0, "S0": 0, "S1": 0, "S2": 1, "S3": 0},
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
## 通道与工具
## 用例清单
| id | 用例 | 通道 | 期望 | 严重度预估 |
```

## 03-验收.md

```markdown
# 验收：<对象> <run-id>
## 结论（一行）
## 数字（从 run.json 复算）
## 未收敛项（S0/S1）
## 已放行但带风险
## 归属统计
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
