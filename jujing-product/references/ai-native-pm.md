# AI 时代的产品管理（不是传统 IT PM）

> 采集：2026-12-07。每条给来源与一手/二手。核心变化一句话：**规格从静态文档变成可运行、可判定的证据。**

## 一、共识（多来源互证）

| # | 原则 | 一句判据 | 来源 |
|---|---|---|---|
| A1 | 规格可运行 | AI 功能的「好」要写成能反复跑的评估，而不只是散文验收 | Braintrust《Evals are the new PRD》[二手/厂商]、Mind the Product [二手]、Anthropic 产品负责人 Dianne Penn（经 BigGo 转述）[二手] |
| A2 | 评估不是全部规格 | 歧义、跨团队对齐、法律与安全共识仍需 PRD；评估是质量闸不是愿景 | Dianne Penn [二手]、Lovelaice [二手]、Gemini 产品负责人 Tulsee Doshi 对口号的反驳 [二手] |
| A3 | 先错误分析，再选指标 | 亲自读 ≥30 条真实轨迹，聚成失败分类，直到不再出现新类型；一个领域专家做质量决策人 | Hamel Husain / Shreya Shankar（经 HoneyHive、Lenny's Newsletter 转述）[二手] |
| A4 | 一个判官只判一个失败 | 「这条回答有没有这个具体错误？」可校准；「好不好？」不可 | HoneyHive [二手]、PMSkills Substack [二手] |
| A5 | 判官要被人校准 | 人工标签是基准，用 TPR/TNR 或 kappa 验证，不用原始一致率 | alexandre-darmon `ai-pm-skills` README [一手]、HoneyHive [二手] |
| A6 | 数字要带分母与严重度 | 单一准确率不合格；要样本数、区间、最差切片、严重失败单列 | ChanMeng AI-PM skill [一手]、Zealsight [二手] |
| A7 | AI 会「合理地错」 | 输出必须可核验（引用、证据、置信度），关键结论有兜底或人工复核 | SVPG（Cagan）[一手]、Northeastern AI PM 面试指南 [二手] |
| A8 | 确定性轴 | 规则 → 工作流 → RAG → agent；能用简单结构解决就不上 agent | ChanMeng AI-PM skill [一手] |
| A9 | 切片是覆盖不是深度 | MVP＝一条端到端垂直切片，跑在真实数据与用户已有工具里 | ChanMeng [一手]、SVPG build-to-learn [一手] |
| A10 | 不可逆动作不进工具列表 | 门在代码层（hooks、前置条件、权限），提示词只是建议 | ChanMeng [一手]、HITL 设计指南（Institutepm/agen.co）[二手] |
| A11 | 自主按动作分级 | 只读 / 草稿 / 可逆写 / 对外 / 不可逆；超时失败关闭；升级率与改判率是健康指标；自主是挣来的且有降级触发 | Institutepm HITL [二手]、agen.co Tier 0–3 [二手] |
| A12 | 成本-质量-延迟三角 | p95 延迟而不是平均；单次成本与「每正确结果成本」都要算 | Dexity AI PM 招聘分析 [二手]、pylon12345 `product-manager-os` [一手] |
| A13 | 先写失败标准与止损 | 花钱之前写下什么算失败、什么条件下停 | ChanMeng [一手]、Cagan（product model）[一手] |

## 二、分歧（不要当共识）

| 议题 | 一方 | 另一方 | 聚鲸取法 |
|---|---|---|---|
| 评估能否取代 PRD | Braintrust/Kevin Weil/Expedia CAIO：「评估就是新 PRD」 | Penn、Doshi、Lovelaice：评估是 QA，PRD 管歧义与对齐 | 两层都留：`product.json` 判定源＋拍板件（愿景与对齐） |
| 要不要先建大黄金集 | 传统：先建数据集 | Braintrust：先用 5–10 条开跑 | 从 5 条起，随失败增长 |
| 多 agent 是否更好 | 平台派：agent 编排 | Cagan/ChanMeng：一个 agent 少工具，按证据拆 | 默认单技能三视角，有证据再拆 |

## 三、AI 时代的产品经理在做什么

- 值不值：价值、可用、可行、可卖（Cagan 四险）＋概率性产品的错误率与单位经济。
- 定义「好」：成功标准、失败分类、严重度、发布门槛（PM 拥有；工程师建测试、领域专家标注）。
- 读轨迹：在 token 级读真实对话，而不是只看仪表盘。
- 定边界：哪些动作永不交给 AI，哪些要审批，哪些可自主。
- 交付判断而不是文档：AI 能生成 PRD，不能替你决定做不做（Cagan、Doshi）。

## 四、汇报格式（吸收自 AI-PM skill 的共同点）

1. 先给结论（可签 / 不可签 / 做 / 不做）。
2. 红旗按代价排序，每条带证据。
3. 一页产物：问题、用户、证据、选项、推荐、风险、未覆盖。
4. 结尾一个下一步动作和一个责任人。
