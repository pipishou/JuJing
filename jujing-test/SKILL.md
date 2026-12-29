---
name: jujing-test
description: |
  聚鲸测试 v0.3.0：被测系统与 agent 的判定源技能。把事实、证据、归属、放行压成可复算的 run.json，
  再派生 summary.json 与报告；不做「会点页面的 AI」，机器判对错、人只在争议处拍板。
  四种模式：T1 计划 / T2 执行 / T3 验收 / T4 评估。
  触发词：「聚鲸测试」「测试」「验收」「回归」「缺陷」「QA」「AI 测试」「agent 测试」「测试方案」「跑一遍测试」「这个系统靠谱吗」。
  English triggers: "test plan", "QA run", "verify build", "agent evaluation", "regression".
metadata:
  version: "0.3.0"
---

# 聚鲸测试 v0.3.0 · 判定源测试工作流

## 定位卡（本技能是什么）

- **一句话**：把「事实 / 证据 / 归属 / 放行」压成可复算的 `run.json`，让「测过了」有据可查。
- **管**：测试计划、执行取证、验收判定、对 agent／工作流／提示词的评估归口。
- **不管**：项目交付物的门（归聚鲸工作流 G2.5）、产品要不要做（归聚鲸军师）、产品方案（归聚鲸产品）、界面设计（归聚鲸设计；未建期间由产品给草图级建议、用户拍板）。
- **默认值**：任务明确时给默认值继续，不拿问题卡进度；信息缺失标 `[待补充:……]` 并给默认假设。
- **结果口径**：**`run.json` 是唯一判定源**；`summary.json`、报告、JHC 都是派生件，不一致时以 `run.json` 为准并重算。


## 四种模式

| 模式 | 何时用 | 产物 |
|---|---|---|
| T1 计划 | 有对象、有范围，还没跑 | `01-计划.md`：范围、通道、用例清单、退出条件 |
| T2 执行 | 计划已过 G-T1 | `run.json`（逐条结果＋证据＋归属） |
| T3 验收 | 有一轮 run，要判放行 | `summary.json`＋`03-验收.md`＋放行结论 |
| T4 评估 | 对象是 agent／工作流／提示词质量 | 登记维度（`references/criteria.md`）；二次校验协议见 `references/recheck.md` |


## 入口分流

| 你手上有什么 | 走哪 |
|---|---|
| 只有一句「帮我测测这个」 | 先 T1：问对象、范围、数据、判定标准 |
| 有范围与判定标准 | T1→T2→T3 |
| 已有一轮 run，要结论 | T3 |
| 要评估 agent／工作流质量 | T4（v0.1 只给维度，不出分） |
| 收到聚鲸产品／工作流的 JHC（`04-JHC.md`） | 读 `acceptance` 与 `not_doing`，逐条转成 T1 用例 |
| 只是问一个概念 | 直接回答，不启动技能 |


## 四门与相位

### G-T0 入口
必须写清：被测对象（名称＋profile P1–P7）、范围、事实来源（Project 基准／缺陷回归／探索，至少一项）、能否写测试环境与数据。不满足 → 先回去定对象。
**v0.2.0 起**：能写测试环境时须写 `authorization`（授权载体：by/scope/allow/forbid/granted_at/valid_rounds）与 `executor`；多角色实测写 `roles`（角色×账号）。破坏性动作默认进 `forbid`，越界先停下问（E18/E20/E23）。

### G-T1 计划
每条用例必须可判：`id / title / method / channels / expected / actual(或留空待跑) / severity 预估`。有退出条件（什么时候停）。没有判定标准的用例不进执行。

### G-T2 执行
每条都留下证据：`level(E0–E3) / kind / ref`，且非通过项与 E2+ 证据必须有 `replay`。未测与阻塞显式登记，不省略。**只验了一半写 `partial` 并写 `partial_reason`**（哪部分验过、哪部分未验），不冒充 pass/fail；缺前置数据写 `blocked` 并写 `block_reason`，不造数污染环境（E24/E07）。

### G-T3 验收
`numbers` 能从 items 复算；`release.verdict` 与未收敛 S0/S1 一致（partial 也算未收敛）；归属有证据；JHC 完整；`scripts/test_gate.py` 绿（含 `03-验收.md`、`04-JHC.md` 存在性检查 E15）。
**二次校验（`recheck`）**：由不是 executor 的复核员做三重——原始证据回读（直接开 evidence.ref）＋门禁复算＋Pass 审计（抽 S0/S1 与已标 pass 的条目问够不够格）；结论写 `recheck.reviewer/basis/verdict`（E21）。跨轮遗留 S0/S1 写入 `carryover`（retest/closed/waived，waived 须 owner；还有开放 S0/S1 不得 pass，E22）。详见 `references/recheck.md`。


## 产物链与目录

```text
runs/<run-id>/
├─ run.json          # 判定源：对象、门、items、numbers、release
├─ summary.json      # 派生：只允许从 run.json 复算（不许手改）
├─ 01-计划.md        # T1
├─ 03-验收.md        # T3（人读）
├─ 报告.html         # 派生展示（v0.1 可选）
└─ 04-JHC.md         # 交接件
```

`run.json` 字段规格见 `assets/templates.md#run-json`。


## 证据与通道

- 证据等级：**E0 声称**（文档/口头）＜ **E1 单源观察**（截图/日志）＜ **E2 可复算**（产物＋重放命令）＜ **E3 双独立通道互证**。
- 通道 C0–C12 与独立性规则见 `references/channels.md`：契约、UI、接口、落库、日志、性能、权限、视觉、agent 轨迹、审批动作、工具调用、成本延迟、判官输出。
- **S0/S1 至少两条独立通道，其中至少一条到 E2**；单通道只能记事实，不能定归属。
- AI 判官（C12）必须先用人工标注校准（TPR/TNR/样本≥20），否则只作参考，不计入放行。


## 严重度、归属、放行

- **严重度按影响面四级**：S0 数据/安全/不可逆损失；S1 核心流程断；S2 局部功能错；S3 体验/文案。
- **归属**：product / impl / spec / test / env / data / unknown；非 unknown 必须给 `attribution_evidence`（字符串，或对象形 `attribution: {type, evidence}`，两者门禁都认）。
- **状态**：pass / fail / partial / blocked / not_run / flaky。
- **放行三态**：pass / conditional / fail。无未收敛 S0/S1 才可 pass；conditional 必须写 owner 与收敛清单。
- **判据锚在可达入口**：记录里有加签字段 ≠ 审批页有加签按钮；单角色快照不得推断跨角色差异。


## 覆盖账本、测试可信度与交互预算（v0.3.0 起，可选块）

- **覆盖账本 `coverage_ledger`（E25）**：需求/风险源逐条有去处——covered（req→真实用例→通道）或 gaps（reason＋owner）；未执行（not_run/blocked）的用例不算覆盖；复跑记录 `runs` 每条带 cmd/exit_code/output_fingerprint。
- **测试可信度 `test_quality`（E26）**：`negative_checks` 至少一条注入坏值且 observed=expected（负样本未被拒＝测得太松）；`tautology_scan` 记 checked/found/findings，恒真断言未清零不得 pass；`lowered_bar` 任何降标留 from/to/reason/approved_by 四件。
- **交互预算对账 `ux_budget`（E27）**：承诺→目标→实测→判定 hit/miss/unverified→去向；未测写 reason、未达写 disposition；口径与产品侧 `ux-budget` 一致。
- 三块都是 `run.json` 可选块，不写不判；模板见 `assets/templates.md`，细则见 `references/coverage-and-credit.md`。
## 判据

本技能判据 `T-01…T-19` 在 `references/criteria.md`（T-11…T-16 为二次校验/授权/partial/遗留/多角色/可达入口；T-17 覆盖账本 / T-18 测试可信度 / T-19 交互预算对账为 v0.3.0 增补）；通用对抗判据引用 `jujing-agent-workflow/references/judges.md`（K/J），需要对抗时给 ID＋证据。


## 门禁与反证

- `python scripts/test_gate.py <run 目录>`：复算 run.json、证据、归属、放行与 summary。
- `python scripts/test_gate.py --selftest`：49 个坏样本必须全红、好样本必须全绿；改错必须变红。
- `python scripts/compat_view.py <run>`：派生 `run.pms.json` 五态兼容视图给下游工具用（run.json 仍唯一判定源，不放宽门禁）。
- 反证清单在 `tests/README.md`；新增检查项必须同步新增坏样本。
- 可选块 `coverage_ledger`→E25、`test_quality`→E26、`ux_budget`→E27；不写不判，写了即判。细则见 `references/coverage-and-credit.md`。


## 记忆（飞轮）

全局账本在 `data/`，append-only：

- `data/wal.jsonl` 判断与教训｜`data/sessions.jsonl` 任务回执（带 `review_due/outcome`）｜`data/version-log.jsonl` 版本棘轮（只升不降，带催生案例）。

每次收尾先写一行可复用判断，再写一行回执（`review_due` 定 14 天后）；到期未复盘门禁变红。

- `python scripts/test_review.py`：命中率与待复盘数。
- `python scripts/test_review.py --due`：到期未复盘。
- `python scripts/test_review.py --check`：账本结构、到期、棘轮（与门禁 E31–E33 同源）。


## 二次校验与授权

见 `references/recheck.md`：二次校验三重（原始证据回读＋门禁复算＋Pass 审计）、授权载体（一次授权 `valid_rounds` 轮复用）、多角色矩阵、partial/blocked 口径、跨轮 carryover。

## 承重盘问（Grill）指针（v0.1.6 起）

要问人收敛（方向、需求、验收口径）时，按聚鲸工作流 `jujing-agent-workflow/references/grill-protocol.md` 的四件产物（A 复述／B 承重问题／C 收敛表／D 一句话共识）与确认闸（frontier 轮次、每题带推荐、用户确认才往下）执行；本技能判定源里记 `grill.confirmed`（布尔：用户是否确认「一句话共识」）。本技能门禁本轮不检查该字段（待各自改版再入门禁）。

## 铁律（负边界）

1. 机器不签字：AI 只解释、分组、提假设，结论必须落在可复算的判定上。
2. 没有证据不进 run.json；没跑就写 `not_run`，不写 pass。
3. 判定源唯一：同一结论不写两处；派生件不许手改数字。
4. 门可以红：如实写「未过闸」，不许删用例或改门来变绿。
5. 单通道不定归属；Blocked 不降级。
6. 只在授权的测试环境内操作；不可逆动作必须先批准。


## JHC 最小共用字段

与其他聚鲸技能交接时，`04-JHC.md` 至少含：`id / from / to / goal / user / acceptance / scope / not_doing / basis / assumptions / open_questions / artifacts / gate / next`。

完整契约以聚鲸工作流的 `assets/templates.md`「JHC 最小共用契约」一节为唯一源；本技能只引用，不复制正文。接收方先读 `acceptance` 与 `not_doing` 再动手，缺任一键视为未交接。


## 版本

- 当前 v0.3.0（2026-12-29）。版本位四处：本文件 H1、frontmatter `version`、frontmatter description 首句「聚鲸测试 v<版本>」（技能列表可见）、`data/VERSION`；四处必须同值。
