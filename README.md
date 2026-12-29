# jujing-skills · 聚鲸技能集

Agent Skills（`SKILL.md` 协议）格式的五个可复用技能：一套可自我演化的多角色 agent 开发工作流 + 一个「念头 → 产品」的决策军师 + 产品 / 设计 / 测试三条判定源技能。

Five Agent-Skills-compatible skills: a self-evolving multi-role agent development workflow, a decision advisor that turns rough ideas into shippable products, plus product, design and test skills that act as single sources of truth.

**当前版本 / Current versions**

| Skill | 版本 | 一句话 | 触发词 |
|---|---|---|---|
| [jujing-agent-workflow](jujing-agent-workflow/) | **v2.7.0** | 多角色 agent 开发工作流：阶段×形态×质量门，内核为 AI＋数据飞轮自优化；v2.7 增协作与信任扩展（冷读复核包／规格增量／上下文纪律／安全引入清单／强制钩子／留出门／静态检查／会话度量） | 聚鲸、工作流、立项、需求、质量门、三绿、G2.5、双视角对抗、飞轮、经验库、路由、形态、自优化 |
| [jujing-design](jujing-design/) | **v0.4.0** | 场景调取式设计工作流：按场景取已选定风格条目（37 条风格库），产出设计稿与判定源 `design.json`；v0.3 架构可视化规格，v0.4 渲染过线（R01–R11）与 WCAG AA 无障碍 | 聚鲸设计、设计、排版、页面、文档、封面、海报、幻灯片、图表、空态、出个 HTML、可视化 |
| [jujing-junshi](jujing-junshi/) | **v0.9.2** | 念头→产品框架的思维决策层：双钻（问题钻＋方案钻 D2–D7）＋Grill 协议＋`knowledge/` 经验区；v0.9.2 决策卡带机器可读元数据（model/trigger/timestamp）与 schema 校验 | 军师、帮我想想、这个念头值不值得做、选型、方案对比、决策简报、决策地图、拍板双镜、拷问、思考树 |
| [jujing-product](jujing-product/) | **v0.5.0** | 产品经理＋业务专家＋方案制定三视角合一，输出可验收可交接的产品方案（洞察→定形→方案→JHC），`product.json` 为判定源；v0.4 协作编排／外部对标／截图证据，v0.5 交互预算卡与上线对账 | 聚鲸产品、产品方案、产品设计、需求洞察、业务洞察、PRD、产品三视角、这个功能要不要做 |
| [jujing-test](jujing-test/) | **v0.3.0** | 判定源测试工作流：把事实／证据／归属／放行压成可复算的 `run.json`，T1 计划／T2 执行／T3 验收／T4 评估；v0.3 覆盖账本（E25）／测试可信度（E26）／交互预算对账（E27） | 聚鲸测试、测试、验收、回归、缺陷、QA、agent 测试、测试方案、这个系统靠谱吗 |

## 这套技能怎么配合

```
军师（想清楚） → 产品（定范围与验收） → 设计 / 工作流（做出来） → 测试（判放行） → 复盘回灌
```

- **判定源唯一**：设计看 `design.json`、产品看 `product.json`、测试看 `run.json`、工作流看 `params.json`；文档只是展示件，数字不一致时以判定源重算。
- **交接靠 JHC**：五个技能共用同一份「JHC 最小共用契约」，唯一源在 `jujing-agent-workflow/assets/templates.md`，其余技能只引用、不复制。
- **自优化靠命令**：每个技能都有 `data/version-log.jsonl`（版本棘轮，只升不降）、`data/wal.jsonl`（判断与教训）、`data/sessions.jsonl`（回执与复盘），复盘命中率由脚本算，不靠人估。

## 本版更新 / What's new

### v2.7.0 · v0.4.0 · v0.9.2 · v0.5.0 · v0.3.0（2026-12-29）

- **工作流 2.7.0（G1/G4/G5/G6/G7/G10/G11/G12）**：冷读复核包 `review_packet.py`、规格增量 `spec_delta.py`（状态道＋归档 mission 复盘）、上下文纪律、安全引入清单、`assets/hooks/pre-tool.py` 四档钩子（shadow/warn/ask/enforce）、`session_metrics.py` / `routing_eval.py` / `skill_eval.py`（holdout 严格提升才 ACCEPT）、`skill_lint.py`（L01–L05）、`pipeline_check.py`；selfcheck 41/41。
- **设计 0.4.0（G8）**：`render_lint.py`（R01–R08 静态 + R10 横向溢出、R11 pageerror 需 Playwright，缺则降级 static）；`design_gate` 新增可选 `render` 块 E27（46 坏样本）；判据 D-20 渲染过线、D-21 WCAG AA；`references/render-gate.md`。
- **军师 0.9.2（G2）**：决策卡机器可读元数据 `decision-card-meta`（schema/id/timestamp 带时区/model/trigger/topic/recommendation/confidence/decided_by/options[].verdict/evidence）；`assets/decision-card.schema.json`＋`scripts/decision_card_check.py`（selftest 13 字段坏样本＋3 个 md 提取样本）；模板页脚接入。
- **产品 0.5.0（G14）**：`references/ux-budget.md` 交互预算卡（点击数/KLM 时长/首屏可交互/主操作数/反馈阈值，写不出测法标 `[待测]`）＋上线对账表（承诺｜目标｜实测｜判定｜差异｜去向）；未测不得当达标；可选，不增加门禁。
- **测试 0.3.0（G3/G13/G14）**：`test_gate` 新增三可选块 E25 覆盖账本 `coverage_ledger`、E26 测试可信度 `test_quality`（负样本实测＋同义反复扫描＋降栅留痕）、E27 交互预算对账 `ux_budget`；坏样本 49；判据 T-17–T-19；模板与 `references/coverage-and-credit.md`。
- **分发（G9）**：五个技能各带 `.claude-plugin/plugin.json`，仓库根 `.claude-plugin/marketplace.json`；`check_all.py` 校验清单版本 == `data/VERSION`；README 增加三行插件市场安装。

完整验收记录见各技能 `data/version-log.jsonl` 与 `AI工作流体系/47. 聚鲸五技能补强回执（2026-12-29）.md`。

### 早前：v2.6.0 · v0.2.4 · v0.9.1 · v0.3.3 · v0.1.6（2026-12-29）
## 安装 / Install

兼容所有支持 Agent Skills 协议的 runtime（Claude Code、Trae、CodeBuddy / WorkBuddy、Codex、Cursor、DeepSeek Harness 等）。

**Claude Code 插件市场（2026-12-29 起，G9）**：

```text
/plugin marketplace add pipishou/JuJing
/plugin install jujing-agent-workflow@jujing-skills
/plugin install jujing-junshi@jujing-skills
```

其余三个同理：`jujing-design@jujing-skills`、`jujing-product@jujing-skills`、`jujing-test@jujing-skills`。清单在仓库根 `.claude-plugin/marketplace.json` 与各技能 `.claude-plugin/plugin.json`，版本字段由 CI 校验等于 `data/VERSION`；zip 与本地目录安装方式保留不变。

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
