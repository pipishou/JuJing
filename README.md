# jujing-skills · 聚鲸技能集

Agent Skills（`SKILL.md` 协议）格式的五个可复用技能：一套可自我演化的多角色 agent 开发工作流 + 一个「念头 → 产品」的决策军师 + 产品 / 设计 / 测试三条判定源技能。

Five Agent-Skills-compatible skills: a self-evolving multi-role agent development workflow, a decision advisor that turns rough ideas into shippable products, plus product, design and test skills that act as single sources of truth.

**当前版本 / Current versions**

| Skill | 版本 | 一句话 | 触发词 |
|---|---|---|---|
| [jujing-agent-workflow](jujing-agent-workflow/) | **v2.6.0** | 多角色 agent 开发工作流：立项→需求→技术方案→开发→测试→部署→版本→排障→反馈运营，内核为 AI＋数据飞轮自优化（WAL／棘轮／探针／Grill 盘问／判据准入与复核节奏） | 聚鲸、工作流、立项、需求、质量门、三绿、G2.5、双视角对抗、飞轮、经验库、路由、形态、自优化 |
| [jujing-design](jujing-design/) | **v0.3.0** | 场景调取式设计工作流：不重造设计元素，按场景取已选定风格条目（37 条风格库），产出设计稿与判定源 `design.json`；新增架构可视化规格（VP 视点／六线／状态词／右侧抽屉／图册一主题一文件） | 聚鲸设计、设计、排版、页面、文档、封面、海报、幻灯片、图表、空态、出个 HTML、可视化 |
| [jujing-junshi](jujing-junshi/) | **v0.9.1** | 念头→产品框架的思维决策层：双钻（问题钻：复述→承重盘问→收敛表→确认闸；方案钻 D2–D7），带 §Grill 协议实例、回执 Grill 字段与 `knowledge/` 经验区（首建 5 条） | 军师、帮我想想、这个念头值不值得做、选型、方案对比、决策简报、决策地图、拍板双镜、拷问、思考树 |
| [jujing-product](jujing-product/) | **v0.4.0** | 产品经理＋业务专家＋方案制定三视角合一，输出可验收可交接的产品方案（洞察→定形→方案→JHC），`product.json` 为判定源；新增协作编排／外部对标／截图证据三判据（P-15…P-17） | 聚鲸产品、产品方案、产品设计、需求洞察、业务洞察、PRD、产品三视角、这个功能要不要做 |
| [jujing-test](jujing-test/) | **v0.2.0** | 判定源测试工作流：把事实／证据／归属／放行压成可复算的 `run.json`，T1 计划／T2 执行／T3 验收／T4 评估；新增 partial 状态／授权载体与多角色／二次校验／跨轮遗留／PMS 兼容视图 | 聚鲸测试、测试、验收、回归、缺陷、QA、agent 测试、测试方案、这个系统靠谱吗 |

## 这套技能怎么配合

```
军师（想清楚） → 产品（定范围与验收） → 设计 / 工作流（做出来） → 测试（判放行） → 复盘回灌
```

- **判定源唯一**：设计看 `design.json`、产品看 `product.json`、测试看 `run.json`、工作流看 `params.json`；文档只是展示件，数字不一致时以判定源重算。
- **交接靠 JHC**：五个技能共用同一份「JHC 最小共用契约」，唯一源在 `jujing-agent-workflow/assets/templates.md`，其余技能只引用、不复制。
- **自优化靠命令**：每个技能都有 `data/version-log.jsonl`（版本棘轮，只升不降）、`data/wal.jsonl`（判断与教训）、`data/sessions.jsonl`（回执与复盘），复盘命中率由脚本算，不靠人估。

## 本版更新 / What's new

### v2.6.0 · v0.3.0 · v0.9.1 · v0.4.0 · v0.2.0（2026-12-29）

- **设计 0.3.0：架构可视化规格。** 新增 `references/architecture-viz.md`：视点 VP-01…VP-12、通用画法 R-01…R-12、六线 L1–L6、状态词（已有/本轮做/后置/不做/待确认）、画布四样＋右侧抽屉、图册一主题一文件同源渲染、十条验收尺与反模式。`design_gate.py` 增 E34 校验 `design.json` 可选 `viz` 块；判据增 D-18/D-19；AI 味清单增图表/架构图 11–17 条；selftest 31→42 坏样本。（来源：系统重构窗口蓝图规范 v3.0、拓扑与架构图方法论、视觉语言调研）
- **产品 0.4.0：协作编排＋对标＋截图证据。** 新增 `references/integration-orchestration.md`（四层分开、四视图 V1–V4、六线、四把尺、10 反模式）与 `references/benchmark-and-evidence.md`（四类对标物、只扩能力目录、截图 E-S 四问）。判据增 P-15/P-16/P-17；`product_gate.py` 增 E34/E35/E36 校验可选块 `orchestration`/`benchmarks`/`screenshots`；selftest 38→60 坏样本。（来源：系统重构窗口 25/27/30/33 号）
- **测试 0.2.0：授权、二次校验与遗留追踪。** `run.json` schema 3：新增 `authorization`（授权载体：by/scope/allow/forbid/granted_at/valid_rounds）、`executor`、`object.build`、`roles` 多角色矩阵、`recheck` 独立二次校验（reviewer≠executor；basis 含 raw/gate/business）、`carryover` 跨轮遗留（retest/closed/waived）；状态增 `partial`（须写 `partial_reason`）；`attribution` 兼容对象形 `{type, evidence}`。新增 `references/recheck.md` 与 `scripts/compat_view.py`（`run.json` → `run.pms.json` 五态大写兼容视图）。判据增 T-11…T-16；`test_gate.py` selftest 22→34 坏样本。（来源：WorkBuddy「PMS-梳理PMS项目现状调研」窗口 R1–R10 实测）
- **工作流 2.6.0 / 军师 0.9.1**：沿用本日上一批（判据准入三件同批、复核节奏、军师知识区 5 条）。
- **门禁实测全绿（2026-12-29）：** design `--selftest` 42 坏样本、product 60、test 34 全按预期变红，好样本全绿；仓库 `check_all.py` rc=0。

### 早前：v2.6.0 · v0.2.4 · v0.9.1 · v0.3.3 · v0.1.6（2026-12-29）

- **工作流 2.6.0：发版三件与复核节奏。** ①判据准入三件同批（PR-003）：任何新锚点进 `assets/params.json#clauses` 必须同批交齐载体＋机检项＋独立负样本，登记在 `data/clause-admission.jsonl`，`probe_usage.py size` 拒不齐的新锚点；②独立复核节奏（PR-004）：`rubric_score.py review-due` 按「每 3 个 patch 位或每次 minor」提示复核，同口径比分数，评审员漂移告警，复核通过不是升 minor 的必要条件；③`selfcheck` 增 ㉜㉝ 两条断言（合计 33/33）。
- **工作流 2.5.0：Grill 盘问协议＋自优化升级。** 新增 `references/grill-protocol.md`（四件产物＋确认闸）、`scripts/grill_assert.py`（14/14 自检）与 `assets/grill-sample-2026-12-29.md`；需求阶段 G1 改为 frontier 盘问＋确认闸；`rubric_score.py` 分数按 `rubric` 口径过滤（跨口径不可比，selfcheck ㉛）；演进登记表迁 `data/evolution-registry.md`，`probe_usage.py evo-index` 生成截断索引；`wal.py` / `probe_usage.py` 支持 `--skill <目录>` 共引擎分数据；WAL 区分 `scope: skill/project`。
- **军师 0.9.1：知识区首建。** `knowledge/entries/` 落 5 条候选经验（官方原页核对、判据问效果、翻转认新事实、约束反推硬门、机制三件套），`INDEX.md` 可直接检索，SKILL 读写纪律接入经验区。
- **军师 0.9.0：双钻重排＋Grill。** 问题钻（A0 复述／A1 承重盘问／A2 收敛表＋一句话／A3 确认闸）→ 方案钻 D2–D7；拷问模式改为 Grill 协议实例；回执增 `grill_rounds/confirmed/confirmed_at`，`outcome` 只留 hit/falsified/unverified，`junshi_review.py --due` 修复并增 Grill 统计。
- **设计 0.2.4 / 产品 0.3.3 / 测试 0.1.6：** 各加「承重盘问（Grill）指针」节，指向 `jujing-agent-workflow/references/grill-protocol.md` 的四件产物与确认闸，判定源记 `grill.confirmed`（暂不入门禁）；测试 0.1.6 同步修 `evals` 题集。
- **门禁实测全绿（2026-12-29）：** workflow `selfcheck` 33/33、`size` rc=0、`pool-check` 绿（5 条：4 shipped / 1 rejected）、版本位四处同值；design `--selftest` 31 坏样本、product 38、test 22 全按预期。

完整验收记录见各技能 `data/version-log.jsonl`。

### 早前：v2.4.2 · v0.2.3 · v0.8.3 · v0.3.2 · v0.1.5（2026-12-11）

- **门禁实测全绿**：`design_gate.py --selftest` 31 个坏样本全红、`product_gate.py --selftest` 38 个、`test_gate.py --selftest` 22 个；工作流 `probe_usage.py selfcheck` 30/30。
- **达尔文协议对齐**：按 darwin-skill 的 E0 体检口径补齐——每个技能新增 `evals/test-prompts.json`（2 dev + 2 holdout，checks 全为可核对结果），版本位四处同值并可机检。
- **设计包 0.2.3**：新增 D-17（可机检视觉禁令）与 E26 门禁；吸收 taste-skill 四条视觉禁令、行业分类与「抽签不靠口味」理念；打印场景纳入 C12 门禁口径。
- **军师 0.8.3**：默认全流程单入口（D0–D7），相位 0 增「复述与模糊处置」。
- **产品 0.3.2 / 测试 0.1.5**：JHC 字段改为指针引用（不再复制正文），修掉节与小节混排、补 `references/voices.md` 入口。

## 安装 / Install

兼容所有支持 Agent Skills 协议的 runtime（Claude Code、Trae、CodeBuddy / WorkBuddy、Codex、Cursor、DeepSeek Harness 等）。

```bash
git clone https://github.com/pipishou/JuJing.git jujing-skills
# 只装一个
cp -r jujing-skills/jujing-junshi ~/.claude/skills/
# 五个全装
for s in jujing-agent-workflow jujing-design jujing-junshi jujing-product jujing-test; do
  cp -r "jujing-skills/$s" ~/.claude/skills/
done
```

各 runtime 的技能目录：

| runtime | 目录 |
|---|---|
| Claude Code | `~/.claude/skills/` |
| Cursor | `~/.cursor/skills/`（或 `~/.cursor/skills-cursor/`） |
| Trae / Trae CN | `~/.trae/skills/`、`~/.trae-cn/skills/`，或工作区 `.agents/skills/` |
| CodeBuddy / WorkBuddy | `~/.codebuddy/skills/`、项目级 `.codebuddy/skills/` |
| Codex | `~/.codex/skills/` |
| DeepSeek Harness | `~/.dsh/skills/` |

也可以直接下载对应 skill 文件夹的 zip，在支持「上传本地技能」的 runtime 里安装。

## 仓库结构 / Layout

```
jujing-agent-workflow/   # 执行层：阶段 × 形态 × 质量门 × 探针 × 经验库
  SKILL.md  references/  mechanisms/  knowledge/  forms/  assets/  scripts/  data/  evals/
jujing-design/           # 设计层：风格库 + 场景路由 + design.json + design_gate.py
jujing-junshi/           # 决策层：相位 0–5 + 思考树 + 拍板双镜 + 决策简报
jujing-product/          # 产品层：三视角 + P0–P3 四门 + product.json
jujing-test/             # 测试层：T1–T4 + run.json + 证据通道 C0–C12
docs/                    # 方法论、审计与产品文档
metrics/                 # GitHub Actions 采集的仓库流量（每日一条）
```

每个技能目录内的通用结构：`SKILL.md`（入口）、`references/`（判据与方法）、`scripts/`（可执行门禁与探针）、`tests/`（反证样本）、`evals/`（测试提示集）、`data/`（VERSION、wal、sessions、version-log）。

## 数据飞轮 / How the loop works

五个技能的迭代由一条外部反馈回路驱动：

1. **曝光**：市场渠道分发，装机量不设 KPI
2. **信号**：GitHub issue 模板格式化反馈 + Actions 定时采集 traffic 写入 `metrics/`
3. **决策**：issue 落入决策账本（ledger），达到可执行判据才改动 skill
4. **发布**：release notes 回流市场更新

**首转判据：≥1 条可执行外部反馈回灌进 skill 版本。**

## 产品：bot-team（制造业 AI 经营班组）

`bot-team/` 已拆为独立仓库，本仓只保留方法论、技能与文档：

- 方法论对齐：[docs/METHODOLOGY_INTEGRATION_2026-10-18_zh.md](docs/METHODOLOGY_INTEGRATION_2026-10-18_zh.md)
- 四段闭环：[docs/FOUR_LOOP_UPGRADE_2026-10-18_zh.md](docs/FOUR_LOOP_UPGRADE_2026-10-18_zh.md)
- 架构与审计：[docs/BOT_TEAM_ARCHITECTURE_2026-10-19.md](docs/BOT_TEAM_ARCHITECTURE_2026-10-19.md) ｜ [docs/audit/](docs/audit/)

> 公开仓库包含代码/模板/脱敏 demo、产品文档、审计报告与决策账本快照；真实工厂原始数据、业务凭据与密钥不入库。

## 隐私 / Privacy

五个技能均为纯本地文本（SKILL.md + markdown + 本地 python 脚本），**不采集、不上报任何使用数据，无遥测**。

All skills are pure local text. No telemetry, no data collection.

## License

[MIT](LICENSE) © 2026 聚鲸智能 (Jujing)

> 本仓库已接入 superagent 实验。
