---
name: jujing-product
description: |
  聚鲸产品 v0.5.0：产品经理 + 业务专家 + 方案制定三视角合一的产品工作流。
  输入一个念头、需求或项目，输出可验收、可交接的产品方案（洞察 → 定形 → 方案 → JHC）。
  触发词：「聚鲸产品」「产品方案」「产品设计」「需求洞察」「业务洞察」「方案制定」「产品经理」「业务专家」「PRD」「产品三视角」「帮我想清楚这个产品」「这个功能要不要做」。
  English triggers: "product plan", "product manager workflow", "business insight", "product discovery", "shape a feature".
metadata:
  version: "0.5.0"
---

# 聚鲸产品 v0.5.0 · 三视角产品工作流

## 定位卡（本技能是什么）

- **一句话**：把「产品经理 / 业务专家 / 方案制定」三个视角压进一个工作流，只出判据与结构，不写业务代码、不替用户拍板。
- **管**：需求洞察、产品定形、方案成文、交接件（JHC）。
- **不管**：代码实现（交聚鲸工作流）、界面与版式（交聚鲸设计；设计技能未建期间：给草图级界面建议并标「待设计确认」，最终由用户拍板）、实测验收（交聚鲸测试）、要不要做的大方向（交聚鲸军师）。
- **默认值**：任务明确时给默认值继续，不拿问题卡进度；信息缺失标 `[待补充:……]` 并给默认假设。
- **结果口径**：三份 md 只是展示件，**`product.json` 是唯一判定源**；门状态不一致时以 `product.json` 为准并重算。


## 三视角（每次输出都必须三栏齐全）

| 视角 | 你要回答 | 不允许的答法 |
|---|---|---|
| 产品经理 | 谁、在什么场景、卡在哪一步、现在怎么替代、价值多大、先做什么 | 只有功能列表，没有用户与难处 |
| 业务专家 | 谁付钱/谁签字、流程与例外、单位经济、成本、合规/权限、组织阻力、外部市场证据（方法见 `references/business-depth.md`） | 只有「市场很大」这种无源判断；只有行业名词不落流程 |
| 方案制定 | 架构、数据、接口、里程碑、依赖、风险与退出条件 | 只有架构图，没有数据与接口 |

每个视角都给「结论 + 证据 + 未知」三段；未知写 `[待补充]`，不许拿推断填空。


## 入口分流

| 你手上有什么 | 走哪 |
|---|---|
| 只有念头、抱怨、模糊需求 | M1 洞察（P0→P1） |
| 有方向，要定范围、验收、优先级 | M2 定形（P1→P2） |
| 已定形，要交接给设计/工作流/测试 | M3 方案（P2→P3） |
| 一个完整项目要做方案 | M1→M2→M3（默认全流程） |
| 已有项目要接入 | 读 `references/adopt.md`：先定位既有判定源与文档，不另起一套 |
| 只是问一个概念 | 直接回答，不启动技能 |

**先判场景类型**（决定严格度）：`0-1 新产品`（最严：无基线必须显式「待测」）／`新功能`（中）／`迭代`（最轻：可引用旧版判定源）。


## 相位与门

### P0 入口（G-P0）

必须写清四件：一句话问题、目标用户、场景类型、已有证据（至少 1 条；零证据就明确写「零证据，先做 M1」）。
不满足 → 回军师拆念头，不进 P1。

### P1 洞察（G-P1）

动作：列候选用户 → 选一个最痛的具体用户 → 写「他现在在哪一步费劲、怎么替代」→ 业务洞察（三角/流程至少三步/例外/价值公式/单位经济/约束，按 `references/business-depth.md`）→ 找 ≥3 条证据 → 写反证信号（什么情况说明我判断错了）。
门：证据 ≥3 且每条带来源；有现状替代；有反证信号；未知项已标。

### P2 定形（G-P2）

动作：定范围 → 定 `not_doing`（非空，逐条给理由）→ 逐条写验收（每条必须带「怎么检查」）→ 排优先级 → 定基线（没有就写「待测」＋测法）。
门：`not_doing` 非空；验收逐条可判；优先级有依据；基线或「待测＋测法」。

### P3 方案（G-P3）

动作：架构（分层与边界）→ 数据（从哪来、存哪、谁有权限）→ 接口（输入/输出/失败语义）→ 里程碑（按可验收切片）→ 成本（人力与外部成本）→ 风险与退出条件。
门：六段齐全；JHC 完整；推断全部自报；`scripts/product_gate.py` 绿。


## 产物与目录

```text
docs/产品/<slug>/
├─ product.json            # 判定源：模式、门状态、证据、未知项、版本
├─ 01-洞察.md
├─ 02-定形.md
├─ 03-方案.md
└─ 04-JHC.md               # 交接件：给设计/工作流/测试
```

`product.json` 的最小结构见 `assets/templates.md#product-json`；三份 md 与 JHC 由它生成或与之对账，**不许手改数字**。


## 判据

- 通用对抗判据：`jujing-agent-workflow/references/judges.md`（K/J），需要对抗时引用 ID＋证据。
- 本技能新增 `P-01…P-17`，写在 `references/criteria.md`，每条可判、带反例与失效边界；新增判据必须被门禁消费，否则视为休眠字段（P-15 编排→E34、P-16 对标→E35、P-17 截图→E36，均为写 `product.json` 对应块才判的可选块）。


## 方案逻辑（M3）

写 `03-方案.md` 时按 `references/solution-logic.md`（从你自己的方案组提炼）：

- 两层交付：**拍板件**一页（≤500 字＋图 ≤2，只回「做不做 / 先做哪块 / 谁签字」）＋方案组多篇。
- 先检索成熟产品做对标，每条带来源；对标只补盲区，不改方向（写 `## 参考与对标` 表）。
- 图文并茂：一图一结论，按 `references/solution-design.md` 选图型；方案必须有表格与 Mermaid 图，洞察有 3 条以上证据，接口段用表格（门禁 E22）。
- 先立尺子再选工具；关键设计决策单列并带「不得……」铁律。
- 数字可复算、单源；未覆盖面登记，不得当通过；账本同步一行。


## AI 时代的产品（不是传统 IT PM）

按 `references/ai-native-pm.md` 执行。最小必做：

- **规格可运行**：AI 能力先有评估集、失败分类与严重度，门槛在跑之前定（P-07）。
- **边界在代码**：不可逆动作必须批准后执行，门在代码层不在提示词（P-08）。
- **三角显式**：p95 延迟、单次成本、每正确结果成本（P-09）。
- 汇报格式：先结论 → 红旗按代价排序 → 一页产物 → 一个下一步动作和责任人。


## 证据规则（外部检索）

1. 先查本机（项目库、素材库、`.junshi`），再查外网。
2. 外网每条标：`[来源: URL | 日期 | 一手/二手]`；社媒、论坛、GitHub issue 一律二手。
3. 两源冲突：并列，说明哪个更可信及理由，不取平均。
4. 查不到：写「未取得」，不编；工具不可用时降级「待补充」，不假装搜过。
5. 引用项目库：给路径与行号。


## 门禁与反证

- `python scripts/product_gate.py <项目目录>`：检查四门、证据格式、`not_doing`、验收可判、数字单源、推断自报、JHC 字段；写了 `orchestration`/`benchmarks`/`screenshots` 时增查 E34/E35/E36。
- `python scripts/product_gate.py --selftest`：60 个坏样本必须全红，另有一只「G-P1 通过、G-P2 未过」的诚实卡必须全绿、自举好样本必须全绿；改错必须变红。
- 反证用例内置在 `product_gate.py --selftest`（清单见 `tests/README.md`），新增检查项必须同步新增反证。


## 记忆（飞轮）

全局账本在 `data/`，append-only，一行一条 JSON，不删改历史行：

- `data/wal.jsonl`：判断与教训（`date/clause/text/case`）。
- `data/sessions.jsonl`：每次任务回执（`date/project/review_due/outcome/note`）。
- `data/version-log.jsonl`：版本棘轮（`version/date/change/case`，版本只升不降）。

项目层：`<项目>/.junshi/ledger.md`（决策）、`<项目>/docs/产品/`（产物）。

每次任务收尾：先写一行「可复用判断」进 wal，再写一行回执（`review_due` 定在 14 天后，`outcome` 先留空）；到期未复盘，门禁 E32 变红。

复盘与棘轮（靠命令，不靠估）：

- `python scripts/product_review.py`：命中率＝hit/(hit+falsified) 与待复盘数。
- `python scripts/product_review.py --due`：列到期未复盘，逐条回看后把 `outcome` 改 `hit`/`falsified` 并写 `note`。
- `python scripts/product_review.py --check`：账本结构、到期、棘轮三项检查（与门禁 E31–E33 同源）。
- 棘轮：每次改判据或门禁，在 version-log 记一行并写「催生案例」；版本只升不降。


## 协作编排与外部对标（v0.4.0 起）

- 系统间协作/打通/编排：先读 `references/integration-orchestration.md`。四层分开（能力地图名词／协作契约／编排泳道／三流合一）、四视图 V1–V4、六线 L1–L6、四把尺（耦合/一致/可追溯/弹性）、反模式 10 条。会写到 `product.json#orchestration`（capabilities/interfaces/flows/scales[/views]）的，E34 要求：回写前必须有人签字、有回写必须有补偿、接口有主数据归属与诚实状态。
- 外部对标与截图证据：先读 `references/benchmark-and-evidence.md`。对标四类对象（标准/国标/厂商/案例）只扩能力目录、不扩本轮系统清单、不自评等级；按厂商模块清单建系统＝反模式。截图是 E-S 类证据：能证明界面存在，不能证明谁在用、用得多不多、数据准不准、是否已废弃；有≠用得好。`benchmarks`→E35、`screenshots`→E36。

## 交互预算与上线对账（G14 · v0.5.0 起，可选）

- **预算卡**：方案阶段给主任务点击数、主任务时长（KLM 估计或真人计时）、首屏可交互、等待反馈阈值——每项带测量法与依据；写不出测法写 `[待测]`，不得编造。预算/目标进 `product.json#baseline`。
- **上线对账**：上线/验收后逐条对「承诺（出处）→ 目标 → 实测 → 判定（达标/未达/未测）→ 去向」；未测不得当达标；核心路径未达退回收口。
- 模板见 `assets/templates.md`「交互预算卡与上线对账」；细则 `references/ux-budget.md`。本块不进门禁。
## 承重盘问（Grill）指针（v0.3.3 起）

要问人收敛（方向、需求、验收口径）时，按聚鲸工作流 `jujing-agent-workflow/references/grill-protocol.md` 的四件产物（A 复述／B 承重问题／C 收敛表／D 一句话共识）与确认闸（frontier 轮次、每题带推荐、用户确认才往下）执行；本技能判定源里记 `grill.confirmed`（布尔：用户是否确认「一句话共识」）。本技能门禁本轮不检查该字段（待各自改版再入门禁）。

## 铁律（负边界）

1. 不替用户拍板：给选项、权衡、推荐与置信度，决定归用户。
2. 无出处不进证据；推断必须自报。
3. 判定源唯一：同一结论不写两处。
4. 门可以红：如实写「未过闸」，不许改门或删需求来变绿。
5. 不写业务代码；需要实现时交工作流。
6. 不把「文档写完」当完成：五件套齐全且被真实任务用过才算 v0.1 完成。


## JHC 最小共用字段

与其他聚鲸技能交接时，`04-JHC.md` 的字段清单**不在本文件重复**：以聚鲸工作流 `jujing-agent-workflow/assets/templates.md`「JHC 最小共用契约」为唯一源（字段清单以该节表格为准），接收方先读 `acceptance` 与 `not_doing` 再动手，缺任一键视为未交接。

完整契约以聚鲸工作流的 `assets/templates.md`「JHC 最小共用契约」一节为唯一源；本技能只引用，不复制正文。接收方先读 `acceptance` 与 `not_doing` 再动手，缺任一键视为未交接。


## 线下模式

用户说「线下 / 纸质 / 现场 / 没有系统」时：默认纸质填写＋拍照回传＋事后结构化；判定与签字仍要落在纸上留痕，不因没有系统就跳过证据。不可逆动作（停线、删数据、对外发布）仍须人工确认。


## 参考文件与脚本（入口）

正文提到的判据、方法与脚本都在这里；用到再读。

参考（正文用到时再读）：`references/adopt.md`、`references/ai-native-pm.md`、`references/benchmark-and-evidence.md`、`references/business-depth.md`、`references/criteria.md`、`references/integration-orchestration.md`、`references/solution-design.md`、`references/solution-logic.md`、`references/ux-budget.md`、`references/voices.md`

模板：`assets/templates.md`

脚本：`scripts/product_gate.py`、`scripts/product_review.py`


## 版本

- 当前 v0.5.0（2026-12-29）。版本位四处：本文件 H1、frontmatter `version`、frontmatter description 首句「聚鲸产品 v<版本>」（技能列表可见）、`data/VERSION`；四处必须同值。
- 变更走「发现 → 判据 → 反证 → 台账」，不做无记录的修改。
