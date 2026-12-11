# 已知缺口（查漏补缺记录）

- 2026-12-10 · v0.1.0 建成后的自检：以下已修项与未修项都写清证据。

## 本轮已修

| # | 缺口 | 修法 |
|---|---|---|
| G1 | design.json 没有「不做什么」与「退出条件」 | 加 `not_doing`（item＋reason）与 `exit_conditions`，门禁 E16/E17 |
| G2 | 版本位说是四处，门禁只查三处 | E12 增查 description 首句的 `v<版本>` |
| G3 | 新鲜度（D-15）只能靠人 | `style.checked_at`＋E18（>30 天报红） |
| G4 | 打印场景被静默排除 | 路由表写明「打印：暂停」，用打印场景报 E04 |
| G5 | 没有可读的好样本 | `examples/self-bootstrap/`，门禁实测 PASS |
| G6 | 规格文档是隐性依赖 | SKILL 写明「缺文件仍按判据与路由执行」 |
| G7 | 坏样本表与实际不符 | `tests/README.md` 按实际 20 个坏样本重写 |

## 未修（按优先级）

| # | 缺口 | 为什么暂不做 | 建议 |
|---|---|---|---|
| P1-1 | 没有复盘命令（命中率、`--due`） | 记忆账本与门禁已在，命令可后补 | 照 `product_review.py` 加 `design_review.py` |
| P1-2 | 风格库不在技能内 | 用户定的库在项目里，复制会双写 | 需要便携时导出快照 `data/styles.snapshot.json` |
| P1-3 | 三模式没有各自产物清单 | SKILL 只给了模式表 | M1/M2/M3 各写一段必产物 |
| P2-1 | D-03 状态齐全对 html 不强制 | 取决于载体 | html 载体时把 D-03 加入必做 |
| P2-2 | D-08 文案口吻无机器检查 | 属主观判断 | 建黑名单词表，只提示不打回 |
| P2-3 | 门禁只强制 8 条判据 | 其余靠人 | 按场景逐步加进 MUST |
| P2-4 | 门禁查不出乱码（U+FFFD） | 试跑时真出现两处替换字符，门禁仍 PASS | 加 E19：扫描 design.json 与成稿文本，出现 U+FFFD 报红 |
| P2-5 | `design.json.version` 语义是「技能版本」，容易被当成「设计版本」 | 试跑时差点写错 | 字段改名 `skill_version`，或文档写清 |

## 素材库对照后的新增缺口（2026-12-10）

| # | 缺口 | 素材/证据 | 优先级 | 建议 |
|---|---|---|---|---|
| P0-1 | 风格条目没有统一 schema | design-styles.json 各条目字段不一（fonts/scale/colors 混用） | P0 | styles.md 定义条目 schema（id/name/family/fonts/type_scale/colors/space/components/do/dont/source/version/checked_at） |
| P0-2 | D-10 可访问性无机器检查 | 没有对比度计算 | P0 | 加 contrast_check.py：tokens 每对前景/背景 ≥4.5:1 |
| P1-1 | G-D3 没有独立对抗席 | 工作流 G2.5 双镜、Agency design-ui-finish-gate-reviewer | P1 | 复用 judges.md K/J 或起设计评审席 |
| P1-2 | 判据证据没有等级 | 测试/产品用 E0–E3 | P1 | criteria.evidence 加 level |
| P1-3 | JHC 没有消费方 | 产品/测试的接收协议 | P1 | JHC 写清 to 与接收方所需字段 |
| P1-4 | 去 AI 味没有清单 | 25 号文档十条，技能内没有 | P1 | 收进 references/ai-flavor.md |
| P2-1 | 设计缺陷无严重度/归属 | 测试有 S0–S3 与归属 | P2 | 按影响面分级 |
| P2-2 | 载体 profile 未分 | templates 只有一种 | P2 | html/pptx/docx 各自检查 |

## 2026-12-10 P0–P2 落地

- P0-1 风格条目 schema：`references/styles.md` 增「条目 schema」节；`style.entry` 快照由门禁 E25 校验。
- P0-2 对比度机检：`tokens.contrast` 前景/背景对，门禁 E20（WCAG 比值，低于 min 报红）。
- P1-1 G-D3 对抗席：`adversary` 必填（verdict=pass 且 findings 非空），门禁 E21。
- P1-2 证据等级：通过判据必须写 `level`（E0–E3），门禁 E22。
- P1-3 JHC 消费方：`to` / `acceptance` 为必填键，交付说明须写消费方与验收方式。
- P1-4 去 AI 味清单：`references/ai-flavor.md`（十条识别信号与替代做法）。
- P2-1 缺陷严重度/归属：不通过判据必须写 `severity` / `attribution`，门禁 E23。
- P2-2 载体 profile：`carrier_profile` 按载体检查，门禁 E24。
