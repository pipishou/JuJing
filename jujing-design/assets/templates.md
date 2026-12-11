# 模板

复制即用。数字与结论只写在 `design.json`，其余文件由它派生或与它对账。

## design.json（最小结构）

```json
{
  "slug": "example",
  "date": "2026-12-10",
  "mode": "M2",
  "scene": "文档",
  "carrier": "html",
  "audience": "车间主任与数据负责人",
  "one_sentence": "先排除便宜的解释，再支付昂贵的动作。",
  "style": {
    "primary": "01a",
    "secondary": ["05a"],
    "source_id": "design-styles",
    "source_version": "2026-12-10",
    "checked_at": "2026-12-10"
  },
  "tokens": {
    "fonts": ["Helvetica Neue", "Microsoft YaHei"],
    "type_scale": {"display": "56/0.95", "h1": "34/1.1", "body": "14/1.6", "caption": "11/1.5"},
    "colors": {"ink": "#111111", "paper": "#ffffff", "muted": "#555555", "signal": "#e8542f", "line": "#e6e6e6"},
    "space": [4, 8, 12, 16, 24, 32],
    "contrast": [{"fg": "ink", "bg": "paper", "min": 4.5}]
  },
  "gates": {"G-D0": "pass", "G-D1": "pass", "G-D2": "pass", "G-D3": "pending"},
  "criteria": [
    {"id": "D-01", "status": "pass", "level": "E2", "evidence": "02-成稿.html:12 首屏一句结论"},
    {"id": "D-06", "status": "pass", "level": "E1", "evidence": "对照 AI 味清单第 1/3/4 条：无渐变、无 emoji 标题"}
  ],
  "unknowns": [{"item": "是否需要深色版", "default": "不做，先浅色"}],
  "not_doing": [{"item": "打印版", "reason": "打印场景暂停，等重新探索"}],
  "exit_conditions": ["主风格与场景路由一致", "D-01…D-10 每项有结论"],
  "adversary": {"reviewer": "独立复核席", "verdict": "pass", "findings": ["D-01 通过：首屏一句结论"]},
  "carrier_profile": {"viewport": "1280x720", "max_width": "1100px"},
  "demo_data": false,
  "demo_note": "",
  "version": "0.1.0"
}
```

字段说明：`mode`＝M1 洞察／M2 定形／M3 方案；`carrier`＝html|md|pptx|docx|png|pdf；`criteria` 至少含 D-01/D-02/D-04/D-06/D-07/D-08/D-09/D-10；`demo_data` 为 true 时 `demo_note` 必填；`not_doing` 每项含 item 与 reason；`exit_conditions` 是这个设计「什么时候算做完」的可判条件；`style.checked_at` 是风格库最近复核日，超过 30 天门禁报 E18。

## 01-方向.md

```markdown
# 方向：<slug>

| # | 候选风格 | 气质一句 | 适合 | 代价 | 来源 |
|---|---|---|---|---|---|
| 1 | 01a 瑞士网格·印刷德式 | 冷静、结构先行 | 文档、报告 | 偏严肃 | design-styles.json |
| 2 | 05a 图表冷静·Tufte 极简 | 数据优先 | 数据页 | 不适合封面 | design-styles.json |

选定：01a（理由：…）。状态层：05a（数据页）。
```

## 02-成稿（HTML 头部注释）

```html
<!--
  style: 01a (primary) + 05a (secondary)
  source: design-styles.json @ 2026-12-10
  scene: 文档 | carrier: html
  gate: G-D2 pass / G-D3 pending
-->
```

## 03-交付.md

```markdown
# 交付说明

- 用到的风格：01a（主）＋05a（数据页）
- 来源与版本：design-styles.json @ 2026-12-10
- 尺寸与载体：网页，宽 1100；可打印 A4（见边距）
- 怎么用：直接打开 02-成稿.html；改内容只改文字，不改 tokens
- 已知问题 / 未过闸：…
```

## 04-JHC.md

```markdown
# JHC
- id: JHC-<日期>-<序号>
- from: 聚鲸设计
- to: 聚鲸产品 / 聚鲸工作流 / 聚鲸测试
- goal: …
- user: …
- acceptance: …
- scope: …
- not_doing: …
- basis: …
- assumptions: …
- open_questions: …
- artifacts: …
- gate: G-D3 …
- next: …
```
