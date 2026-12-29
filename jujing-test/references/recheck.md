# 二次校验与授权协议（recheck / authorization，v0.2.0 起）

> 来源：PMS 项目 12 轮黑盒实测复盘（WorkBuddy「PMS-梳理PMS项目现状调研」）。
> 定位：T3 验收不是「读 run.json 说 pass」，而是对一轮 run 的独立复核。本文件补三件事：二次校验（独立性）、授权载体（G-T0 前置）、多角色与遗留项（跨轮）。

## 一、二次校验（recheck）

**定义**：由一个不是本轮 executor 的复核员，对已产出的 run 做独立复算，结论写入 `run.json.recheck`。

```json
{
  "recheck": {
    "reviewer": "reviewer-B",
    "basis": ["raw", "gate", "business"],
    "verdict": "pass",
    "findings": ["抽 3 条 Pass 回读原始证据，未发现放宽"]
  }
}
```

| 字段 | 要求 | 门禁 |
|---|---|---|
| `reviewer` | 复核员标识，**不得等于 `executor`** | E21 |
| `basis` | 至少含 `raw`（原始证据回读）与 `gate`（门禁复算）；业务视角写 `business` | E21 |
| `verdict` | `pass`（本轮到验收线）或 `revise`（打回重审） | E21 |
| `findings` | 复核发现，逐条可指回 item id 或原始文件 | 建议 |

**三重口径（缺一不可）**：
1. **原始证据回读**：不看 run.json 的转述，直接打开 evidence.ref（截图/响应/日志/库表）核对事实。
2. **门禁复算**：重跑 `test_gate.py <run 目录>`，并重数 numbers（总数、状态、严重度）；跨章节数字对账。
3. **Pass 审计**：抽 S0/S1 与已标 pass 的条目，问「判 pass 的证据够不够格」——过宽的 Pass 要降 partial 或打回。

**不算二次校验的做法**：只读 run.json 说「一致」；复核员与执行者是同一人或同一会话；只跑门禁不读原始证据。

**怎么用**：
- 二次校验曾是选做，v0.2.0 起建议对所有 S0/S1 与 `release.verdict=pass` 必做（门禁只在写了 `recheck` 时校验其合格；未做不算错，但验收结论要人写明「未做二次校验」）。
- 复核发现过宽 Pass：改条目 status 并记原因，或标 `partial`＋`partial_reason`，不删条目。

## 二、授权载体（authorization，G-T0 前置）

**定义**：进入被测环境前，把授权写成结构化字段，一次授权可复用 `valid_rounds` 轮。

```json
{
  "authorization": {
    "by": "业务负责人",
    "scope": "PMS 测试环境，读写测试数据",
    "allow": ["模拟点击", "只读查库"],
    "forbid": ["删除数据", "改系统配置"],
    "granted_at": "2026-12-08",
    "valid_rounds": 3
  }
}
```

- `allow` / `forbid` 都必须是非空数组；破坏性写（删除、重置、改配置）默认进 `forbid`，要放开须写进 `allow` 并有人签字。
- 授权过期（超过 `valid_rounds`）或遇到 `forbid` 里的动作：停下问，不默认允许。
- 实测教训：授权范围与账号锁定是黑盒测试的最大瓶颈——登录提示与实测口令矛盾时先做单次精确诊断，不批量试登录；多角色并发会互相挤掉会话，需登记并发保护。

## 三、多角色矩阵（roles）

```json
{"roles": [{"id": "admin", "role": "管理员"}, {"id": "approver", "role": "审批人"}]}
```

- 每条用例可挂 `role`（必须在 `roles` 里，否则 E23）；角色不同结论可能相反，**单角色快照不得推断跨角色差异**。
- 复核时按角色重登一次再抽验界面可达性。

## 四、状态诚实：partial 与 blocked

| 状态 | 含义 | 必填 |
|---|---|---|
| `pass` | 完整验过，期望与实际一致 | 证据 |
| `fail` | 完整验过，不一致 | 证据＋归属（若已知） |
| `partial` | 只验了一部分（验了 A 面、没验 B 面） | `partial_reason`（E24）＋证据 |
| `blocked` | 被前置条件挡住，无法执行 | `block_reason`（E07） |
| `not_run` | 在范围内但未跑 | 退出条件/原因 |
| `flaky` | 不稳定 | `observed/total`（E12） |

- 缺前置数据（比如审批流定义表为空、没有可测流程实例）：记 `blocked` 并写 `block_reason`，**不造数污染环境，也不写成产品缺陷**。
- `partial` 计为未收敛：S0/S1 为 partial 时 release 不得 pass。

## 五、跨轮遗留（carryover）

上一轮未收敛的 S0/S1 进本轮 `carryover`，每条给去向；这是把每轮重测变成回归资产的入口。

```json
{"carryover": [{"from_run": "RUN-20261201-000", "item_id": "IT-009", "severity": "S2",
                "status": "fail", "disposition": "retest"}]}
```

- `disposition`：`retest`（本轮复测）｜`closed`（已确认修复/失效）｜`waived`（豁免，必须写 `owner` 谁接受风险，E22）。
- `release.verdict=pass` 时，carryover 里不得还有 `S0/S1` 且 `disposition=retest`（E22）。
- 被标 `closed` 的条目也要能指回修复证据（commit/版本号或复审记录）。

## 六、判据锚在可达入口

- 「记录里有加签字样」≠「审批页有加签按钮」：能力存在但入口藏在别处（如流程设计器）就不算验收通过；判据锚在**实测可达入口**与**实际效果**，不是接口或数据字段存在。
- 通过率不是成绩单：看遗留 S0/S1 是否收敛，不跨轮直接比通过率（范围与用例数每轮不同）。
- 机器只判对错：复核结论与放行权仍在人（`release.owner`）。

## 七、与门禁对应

| 错误码 | 防线 |
|---|---|
| E18 | authorization 缺失或不全 |
| E19 | object.build 缺失 |
| E20 | schema≥3 缺 executor |
| E21 | recheck 不合格 |
| E22 | carryover 不合格 / 仍有开放 S0/S1 却 pass |
| E23 | roles 不合格或用例角色不在矩阵 |
| E24 | partial 缺 partial_reason |