---
name: jujing-design
description: "聚鲸设计 v0.4.0：场景调取式设计工作流。不重造设计元素，按场景调取已选定的风格条目（风格库），产出可交付的设计稿与判定源 design.json。 触发词：「聚鲸设计」「设计」「排版」「做个页面」「写个文档」「封面」「海报」「幻灯片」「图表」「空态」「出个 HTML」「可视化」。 English triggers: design a page, layout, visual design, style system."
version: "0.4.0"
metadata:
  family: jujing
---

# 聚鲸设计 v0.4.0 · 场景调取式设计工作流

## 定位卡（本技能是什么）

- **一句话**：把「场景」翻译成「该用哪款风格 + 具体规格」，只出设计判定与可交付工件，不重造设计元素。
- **管**：文档/幻灯片/网页/封面海报/消息/图表/表单/状态空态等展示载体的版式、字阶、配色、组件配方、可访问性、文案口吻。
- **不管**：产品要不要做（军师）、需求范围与验收（产品）、代码实现（工作流）、实测验收（测试）、打印场景（暂停）。
- **默认值**：任务明确时给默认值继续，不拿问题卡进度；信息缺失标 `[待补充:……]` 并给默认假设。
- **结果口径**：**`design.json` 是唯一判定源**；HTML/PDF/MD 是展示件，与它不一致时以 design.json 为准。


## 三原则（来自用户，不可改）

1. **收集，不重造**：不新建一套设计元素；风格来自风格库（`design-styles.json`，37 条起）。
2. **按场景调取**：碰到什么载体，自动取该场景已登记的主风格；没有登记就先探索、选定后再写路由。
3. **可判定**：每条风格都要能落到字号、色值、间距、组件做法与「做/不做」，否则只是形容词。


## 入口分流

| 你手上有什么 | 走哪 |
|---|---|
| 一个展示需求（页面/文档/图） | D0 接单 → D1 方向 → D2 成稿 |
| 已有稿，要检查 | D2 成稿 → G-D2 复核 |
| 要交付给别人 | D3 交付（JHC） |
| 只是问一个设计概念 | 直接回答，不启动技能 |
| 已有项目里做过设计 | 读项目 `docs/设计/` 与 `.junshi/ledger.md`，续做不重起 |


## 场景路由（调取表）

| 场景 | 主风格 | 辅/状态层 | 规格文档 |
|---|---|---|---|
| 文档 | 01a 瑞士网格 | 05a 图表冷静 | 27 |
| 幻灯片 | 01a | 02 编辑部 / 05a | 30 |
| 网页 | 11 高定极简 | 10 技术蓝图 / 07 新粗野 / 09 报纸 | 31 |
| 封面/海报 | 16 霓虹深色 | 06 海报粗野 / 04 终端等宽 | 32 |
| 消息 | 03 温暖纸感 | 12 风格派 / 15 手绘笔触 | 33 |
| 图表 | 20 数据墨水 | 21/24/08/18/23 | 34 |
| 表单/交互 | 25 极简表单 | 28 内联校验（状态层）/ 26/27/14/30 | 35 |
| 状态/空态 | 34 提示条 | 32 空态 / 36 无权限 / 08 便当格 | 36 |
| 架构图/拓扑/能力地图/图册 | 01a 瑞士网格 | 10 技术蓝图（仅线型语汇） | `references/architecture-viz.md`（须写 `viz` 块，E34） |
| 打印 | 暂停 | 2026-12-10 十款全否，待重新探索；不写路由，design.json 用打印场景会被门禁报 E04 | — |

规则：一次一个主风格，最多叠加一个状态层；路由表与风格条目的完整定义在风格库，不在本文件复制。


## 三种模式

| 模式 | 何时 | 产物重点 |
|---|---|---|
| M1 洞察 | 只有念头，还不知道做成什么 | 01-方向（候选＋选定理由） |
| M2 定形 | 方向已定，要出稿 | 02-成稿＋design.json |
| M3 方案 | 要给别人看的设计方案 | 02-成稿＋03-交付＋04-JHC |


## 对抗席（G-D3 前）

G-D3 通过前必须有一次独立视角复核，写在 `adversary`：`reviewer`（另一个会话／另一个 agent／自检清单）、`verdict`、`findings`（至少一条，指到判据 ID 或文件行）。门禁 E21 检查：没有对抗记录，G-D3 不得 pass。对抗只找问题，不改结论；结论由人拍板。


## 载体 profile

每个载体有自己的必要参数，写在 `carrier_profile`，门禁 E24 按载体检查：html → `viewport`／`max_width`；md → `max_width`；pptx → `slide_size`；docx/pdf → `page_size`；png → `size`。


## 证据等级与缺陷记录

- 判据通过必须写 `level`：E0 声称／E1 单源观察／E2 可复算／E3 双通道（门禁 E22）。
- 判据不通过必须写 `severity`（S0–S3）与 `attribution`（spec／impl／data／env／test／unknown），门禁 E23；没有归属的缺陷只算抱怨。
- 去 AI 味的执行细则见 `references/ai-flavor.md`（十条识别信号与替代做法）。


## 相位与四门

### G-D0 接单
必须写清四件：**给谁看**、**载体**（网页/文档/幻灯片/封面/消息/图表/表单/状态）、**一眼要看到什么**（一句结论）、**局限**（不能做什么、是否打印）。不满足 → 先回去问场景。

### G-D1 方向
至少两款候选（含路由主风格），每款给：气质一句、适合、代价、参考来源。用户选定一款才进 D2；选定后写回路由。

### G-D2 成稿
按该风格的条目（字体栈、字阶、色板、间距、组件配方）出稿；每条 D 判据给结论＋证据；不确定的标未知。

### G-D3 交付
产物齐全（02-成稿、03-交付说明、04-JHC）；`scripts/design_gate.py` 绿；来源与新鲜度已登记。


## 产物与目录

```text
docs/设计/<slug>/
├─ design.json          # 判定源：场景、风格、tokens、门、判据、未知项、版本
├─ 01-方向.md            # G-D1：候选与选定理由
├─ 02-成稿.html          # 或 .md / .pptx 等，按载体
├─ 03-交付.md            # 给使用者的说明：怎么用、尺寸、来源
└─ 04-JHC.md             # 交接件：给产品/工作流/测试
```

各场景的详细规格（文档、幻灯片、网页、封面、消息、图表、表单、状态）与风格库 `design-styles.json` 放在项目的聚鲸工作目录里；换环境没有这些文件时，按本技能 SKILL.md 的判据、路由表与 design.json 执行，不因缺文件停工。


## 判据

本技能判据 `D-01…D-19` 在 `references/criteria.md`，每条可判、带反例与失效边界；通用对抗判据引用 `jujing-agent-workflow/references/judges.md`（K/J）。新增判据必须被门禁消费，否则视为休眠字段。


## 调用清单与同步

外部素材按「调用＋吸收」管理（见 `references/toolbox.md`）：判据吸收进 D 判据，风格内容与重型工具用时调用最新版，不复制正文，只登记 `id＋pinned 版本＋场景＋来源`。新鲜度 30 天，过期标 stale 并明示。


## 架构可视化（v0.3.0 起）

画架构图、拓扑图、能力地图或带下钻的图册时，先读 `references/architecture-viz.md`：先立问题再选图型（拓扑/架构/能力地图不混一张图）；一图一个抽象层；视点 VP-01…VP-12；节点稳定 ID 可回链；六线 L1–L6 带标签；状态词统一（已有/本轮做/后置/不做/待确认）；颜色不是唯一编码；一屏 ≤30 主元素；画布只留页眉/主图/图例/一行提示，解释进右侧抽屉；图册一主题一文件。
`design.json` 写 `viz` 块（viewpoint/layer/diagram_type/stakeholder/question/conclusion/nodes/edges/unlabeled_edges/states/legend/color_not_only/offline/drawer/one_theme_per_file），门禁 E34 校验；十条验收尺见 `references/architecture-viz.md#十`。


## 渲染过线与无障碍（G8 · v0.4.0 起）

- **两级门**：`static` 默认（零依赖确定性规则）；`rendered` 用 Playwright 真渲染查 1280 视口横向溢出与页面异常，环境无 Playwright 时降级 static 并打印 warning（不许假装跑过 rendered）。
- **过线条件**：`render_lint` 零问题（R01–R08、R10/R11），并满足 WCAG AA 基线（D-21：lang/alt/title/标题层级/对比度）。
- **写进判定源**：`design.json` 写 `render` 块 `{"lint": true, "level": "static", "wcag": "AA"}`；门禁 E27 以 static 规则拉红；不写 render 块不判（存量稿不追溯）。
- **token 旁路**：`:root` 之外的原始色值与内联 style 色值均记 R07，应改为 `var(--token)`。
- 细则与规则表见 `references/render-gate.md`；判据 D-20/D-21。

## 门禁与反证

- `python scripts/design_gate.py <项目目录>`：检查 design.json 必填、风格存在、场景路由一致、来源已钉、判据证据、产物存在、版本与记忆账本；写 `viz` 块时增查 E34（架构可视化合规）；写 `render` 块且 `lint:true` 时调 `render_lint` 增查 E27。
- `python scripts/render_lint.py <html|目录> [--level static|rendered] [--strict]`：静态规则 R01–R08（doctype/lang/title/viewport/img alt/外链/原始色值绕过 token/标题层级），`rendered` 追加 Playwright 1280 视口横向溢出 R10 与页面异常 R11（不可用则降级 static）。细则见 `references/render-gate.md`。
- `python scripts/design_gate.py --selftest`：坏样本必须全红、好样本必须全绿；改错必须变红。
- 反证清单在 `tests/README.md`；新增检查项必须同步新增坏样本。


## 记忆（飞轮）

全局账本在 `data/`，append-only：`wal.jsonl` 判断与教训｜`sessions.jsonl` 任务回执（带 `review_due/outcome`）｜`version-log.jsonl` 版本棘轮（只升不降，带催生案例）。项目层：`<项目>/.junshi/ledger.md`、`<项目>/docs/设计/`。

每次收尾先写一行可复用判断，再写一行回执（`review_due` 定 14 天后）；到期未复盘门禁变红。


## 承重盘问（Grill）指针（v0.2.4 起）

要问人收敛（方向、需求、验收口径）时，按聚鲸工作流 `jujing-agent-workflow/references/grill-protocol.md` 的四件产物（A 复述／B 承重问题／C 收敛表／D 一句话共识）与确认闸（frontier 轮次、每题带推荐、用户确认才往下）执行；本技能判定源里记 `grill.confirmed`（布尔：用户是否确认「一句话共识」）。本技能门禁本轮不检查该字段（待各自改版再入门禁）。

## 铁律（负边界）

1. 不重造设计元素：先查风格库，有则调取。
2. 不替用户拍板：候选、权衡、推荐，决定归用户。
3. 来源不钉不登记：每个素材带 id＋版本＋场景。
4. 门可以红：如实写「未过闸」，不改判据来过。
5. 不写业务代码；需要实现时交工作流。
6. 演示数据必须标明，不当真实数据用。


## 打印（独立命名空间）

打印场景不用风格 id，用打印件型 `P-01…P-10`。三轴＝现场填写＋单色激光＋A4 竖；默认四件：P-02 交接单、P-04 验收单、P-01 点检表、P-10 决策卡。
登记在项目 `design-styles.json#print_forms`，规格见 `37. 聚鲸设计：打印场景设计规格 V1.md`，A4 成品见 `print-forms-a4.html`。门禁不检查打印件型（它不是风格路由）。
**门禁口径（唯一）**：打印件型 `P-01…P-10` 不是风格路由——`design_gate.py` 的 `CATALOG` 无「打印」场景、`CARRIERS` 无 a4/print。打印稿 `carrier` 一律写 `pdf`（或 `docx`），场景按内容最接近的现有场景登记，并在 `design.json` 的 `unknowns` 记一条「打印件型未纳入门禁（C12）」。这样既不触发 E04/E11，也不假装门禁覆盖了它。


## JHC 最小共用字段

与其他聚鲸技能交接时，`04-JHC.md` 至少含：`id / from / to / goal / user / acceptance / scope / not_doing / basis / assumptions / open_questions / artifacts / gate / next`。

完整契约以聚鲸工作流的 `assets/templates.md`「JHC 最小共用契约」一节为唯一源；本技能只引用，不复制正文。接收方先读 `acceptance` 与 `not_doing` 再动手，缺任一键视为未交接。


## 风格库缺失时的兜底

项目里没有 `design-styles.json` 时，用本技能的只读快照 `data/styles.snapshot.json`（可能过期：先核对 `sources` 的 `checked_at`，超过 30 天要明示「未确认最新」）。快照与项目库冲突时以项目库为准。


## 参考文件与脚本（入口）

正文提到的判据、规则与脚本都在这里；用到再读，不要一次全读。

参考（正文用到时再读）：`references/ai-flavor.md`、`references/architecture-viz.md`、`references/criteria.md`、`references/known-gaps.md`、`references/render-gate.md`、`references/styles.md`、`references/toolbox.md`

模板：`assets/templates.md`

脚本：`scripts/design_gate.py`、`scripts/design_review.py`、`scripts/render_lint.py`


## 版本

- 当前 v0.4.0（2026-12-29）。版本位四处：本文件 H1、frontmatter `version`、frontmatter description 首句「聚鲸设计 v<版本>」、`data/VERSION`；四处必须同值。
