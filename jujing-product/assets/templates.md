# 模板：聚鲸产品的四份产物

> 用法：复制对应段落到 `docs/产品/<slug>/`，按门填写。所有 `<>` 是占位，`[待补充]` 必须写清缺什么、影响什么、默认假设是什么。
> 唯一判定源是 `product.json`；三份 md 与 JHC 与它一致，不一致时以它为准并重算。

## product.json

```json
{
  "slug": "<kebab-case 项目名>",
  "title": "<中文标题>",
  "version": "0.1.0",
  "updated": "YYYY-MM-DD",
  "scene_type": "0-1 | feature | iteration",
  "mode": "M1 | M2 | M3",
  "gates": { "G-P0": "pass", "G-P1": "pending", "G-P2": "pending", "G-P3": "pending" },
  "evidence": [
    {
      "id": "E1",
      "claim": "<这条证据支持/反对什么判断>",
      "source": "local | web | interview | data",
      "locator": "<路径#行号 或 URL>",
      "date": "YYYY-MM-DD",
      "hand": "primary | secondary",
      "quote": "<最短原文，不超过 80 字>"
    }
  ],
  "unknowns": [
    { "gap": "<缺什么>", "impact": "<影响哪个结论>", "default": "<我先假设什么>" }
  ],
  "not_doing": [
    { "item": "<不做的事>", "why": "<理由>" }
  ],
  "acceptance": [
    { "item": "<验收项>", "check": "<照着做能判过/不过的方法>" }
  ],
  "baseline": { "value": "<数 或 待测>", "how": "<没有基线时的测法>", "source": "<E id>" },
  "ai_powered": true,
  "business": {
    "buyers": [{ "role": "<谁付钱>", "pays": "<预算从哪出>", "signs": "<谁签字>" }],
    "users": [{ "role": "<谁真的用>", "job": "<他要用它完成什么活>" }],
    "blockers": [{ "role": "<谁会挡>", "why": "<为什么>" }],
    "readiness": {
      "data_level": "A | B | C",
      "permitted": true,
      "permit_basis": "<书面凭据/找谁谈；无许可时必填>",
      "change_risk": { "canary": "<能否灰度>", "rollback": "<多久回滚>", "last_incident": "<上次事故 或 无>" },
      "disposition": "<C 级时必填：先按数据采集立项>"
    },
    "value": { "formula": "<可算的式子>", "unit": "<元/月 或 人时/周>", "metric": "<哪个指标会变>", "current": "<现值>", "target": "<目标>", "money": "<换成多少钱；算不出写 待补：原因>" },
    "unit_economics": { "price": "<售价>", "cost_per_unit": "<单件成本>", "payback": "<回收期>" },
    "process": [
      { "step": "<第 1 步>", "actor": "<谁做>", "pain": "<卡在哪>", "workaround": "<现在怎么绕>" }
    ],
    "exceptions": [{ "case": "<真实异常>", "handling": "<现在怎么处理>" }],
    "constraints": { "compliance": "<合规/审计 或 无>", "org": "<组织阻力>", "data": "<数据分级：红/黄/绿>" },
    "complexity": { "level": "low | mid | high", "split": "<高复杂度时的最小可端到端单元>" },
    "measurement": { "who": "<谁测>", "how": "<怎么测>", "pass_line": "<多少算过>", "owner_if_flat": "<指标没动谁负责>" },
    "depth": { "level": "D1 | D2 | D3 | D4 | D5 | D6", "evidence": ["E1"] }
  },
  "ai": {
    "eval_set": { "size": 12, "source": "真实请求（匿名）| 合成 | 混合", "held_out": true, "held_out_note": "<held_out=false 时必填：为什么没有>" },
    "failure_taxonomy": [
      { "code": "F1", "desc": "<失败长什么样>", "severity": "S0 | S1 | S2", "threshold": "<允许几次或零容忍>" }
    ],
    "autonomy": {
      "level": "draft | act_notify | approve | never",
      "irreversible_actions": ["<动作>"],
      "gate_in_code": true,
      "escalation_rate_target": "<如 5-15% 或 不适用>"
    },
    "cost_latency": { "p95_ms": "<数 或 待测>", "cost_per_outcome": "<每正确结果成本>", "basis": "<怎么算的>" }
  },
  "numbers": {
    "<口径名>": { "value": "<如 5.1%>", "source": "<docs/…:行 或 E id>" }
  }
}
```

非 AI 产品写 `"ai_powered": false` 并省略 `ai`；AI 产品上述四块缺一即红。

规则：

- `gates` 只有四键；值为 `pass | fail | pending`。`pass` 必须满足下一节的门条件，门禁脚本会复算。
- `evidence` 每条必须有 `claim/source/locator/date/hand`；`source=web` 时 `locator` 必须是 http(s) URL；`hand=primary` 只给一手材料（原文、系统、访谈原声）。
- `unknowns` 不许为空数组以外的省略：没有未知就写 `[]`；有就每条带 `impact` 与 `default`。
- `not_doing` 每条带 `why`；空数组或占位（「无」「暂定」「待定」）判红。
- `acceptance` 每条必须有可执行的 `check`；写「测试通过」「符合预期」判红。
- `baseline.value` 为「待测」时 `how` 必填。
- `numbers` 是百分数/金额的唯一出处；md 里出现的同类数字必须能在 `numbers` 里找到同值。
- `business` 必填：`buyers`（谁付钱/谁签字）、`users`、`process` ≥3 步（含现状替代）、`exceptions` ≥1、`value`（含指标/现值/目标/钱）、`unit_economics`、`readiness`（在不在/给不给/能不能动）、`complexity`、`measurement`（G-P2 起）、`constraints` 三键、`depth`（级别＋证据 id）。G-P1 至少 D3，G-P3 至少 D5；判断方法见 `references/business-depth.md`。

## 01-洞察.md

```markdown
# 01 洞察：<标题>

## 一句话问题
<谁> 在 <什么场景> 卡在 <哪一步>，因为 <原因>。

## 目标用户（只选一个最痛的）
- 是谁：<具体到角色与场景>
- 现在怎么解决：<替代方案，含手工办法>
- 为什么不满意：<代价：时间/钱/错误/情绪>

## 业务洞察
- 三角：买家 <谁付钱/谁签字>；用户 <谁用>；挡路者 <谁会挡>。
- 价值公式：<式子>，单位 <元/月>。
- 流程与瓶颈：<步骤1（角色，痛点）> → <步骤2> → <步骤3>。
- 例外：<最常见的异常与现有处理>。
- 约束：合规 <…>；组织 <…>；数据 <红/黄/绿>。
- 深度：<D1–D6>（依据 <E1/E2>）。

## 证据
| # | 证据 | 来源 | 一手/二手 | 支持或反对 |
|---|---|---|---|---|
| E1 | <最短原文> | <路径#行 或 URL> | <一手/二手> | <支持/反对> |

## 反证信号（什么情况说明我错了）
- 如果 <观察>，则本判断不成立，回到 <哪一步>。

## 未知项
- [待补充: <缺什么>｜影响: <哪个结论>｜默认: <我先假设什么>]
```

## 02-定形.md

```markdown
# 02 定形：<标题>

## 范围（这一版做什么）
- <一条一个可验收的切片>

## 不做什么（not_doing）
| 不做 | 理由 |
|---|---|
| <事> | <为什么现在不做> |

## 验收（逐条可判）
| # | 验收项 | 怎么检查（过/不过） |
|---|---|---|
| A1 | <行为> | <命令/步骤/看哪里> |

## 优先级
| 项 | 价值 | 成本 | 依据 | 排序 |
|---|---|---|---|---|

## 基线
- 现状：<数 或 待测>
- 没有基线时的测法：<怎么测>
```

## 03-方案.md

```markdown
# 03 方案：<标题>

## 拍板件（≤500 字＋图 ≤2）
- **做不做**：<做 / 不做 / 有条件做>
- **先做哪块**：<一块>
- **谁签字**：<角色>
- 是什么：<一句>｜卖给谁：<…>｜凭什么值：<…>｜护城河：<…>
- 这一版只做：<…>｜资源：<人×时间×钱>
- 还没解决：<…>

## 架构
- 分层与边界：<…>
- 与现有系统的关系：<新增/替换/旁路>

## 数据
- 从哪来：<…>
- 存哪：<…>
- 谁有权限：<…>
- 数据分级：<红/黄/绿 + 出口>

## 接口
| 接口 | 输入 | 输出 | 失败语义 |
|---|---|---|---|

## 里程碑（每个切片可验收）
| 里程碑 | 内容 | 验收 | 依赖 |
|---|---|---|---|

## 成本
- 人力：<…>
- 外部成本：<…>

## 风险与退出条件
| 风险 | 信号 | 应对 | 退出条件 |
|---|---|---|---|
```

## 交互预算卡与上线对账（v0.5.0 起，可选）

```markdown
### 交互预算卡（方案阶段）
| 指标 | 预算（上限） | 测量法 | 依据 |
|---|---|---|---|
| 主任务点击数 | ≤<N> 次 | <埋点/回放/计时> | <基线/竞品/自报> |
| 主任务时长 | ≤<T> 秒 | KLM 估计或真人计时 | <…> |
| 首屏可交互 | ≤<S> 秒 | 实测 p75 | <…> |
| 等待反馈阈值 | ><W> ms 须反馈 | 接口 p95 实测 | <…> |

### 上线对账表（验收后）
| 承诺（出处） | 目标 | 实测 | 判定 | 差异原因 | 去向 |
|---|---|---|---|---|---|
| <拍板件/里程碑条目> | <目标> | <实测＋来源> | 达标/未达/未测 | <根因> | 接受/退回/backlog |
```

细则见 `references/ux-budget.md`。预算写进 `product.json#baseline`；未测不得当达标。
## 04-JHC.md（交接件）

```yaml
id: JHC-<YYYYMMDD>-<slug>
version: 0.1
date: YYYY-MM-DD
from: 聚鲸产品
to: <聚鲸设计 | 聚鲸工作流 | 聚鲸测试>
goal: <一句话>
user: <谁用>
acceptance:
  - <可判定的验收项>
scope:
  - <这一版包含什么>
not_doing:
  - <不包含什么>
basis:
  - <E1 路径#行 / URL>
assumptions:
  - <推断及理由>
open_questions:
  - <还需要谁回答什么>
artifacts:
  - docs/产品/<slug>/product.json
  - docs/产品/<slug>/03-方案.md
gate: G-P3 <pass|fail>
next: <接收方先做什么>
```
