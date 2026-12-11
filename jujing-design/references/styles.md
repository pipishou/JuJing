# 风格库模型

## 三个概念

1. **风格条目**（style entry）：一款风格的全部定义——气质、字体栈、字阶、色板、间距、组件配方、做/不做、来源。
2. **场景路由**（routing）：场景 → 主风格 + 辅风格/状态层。只登记已选定的组合；没选定的场景不写路由。
3. **来源登记**（sources）：每个外部素材的 `id / pinned 版本 / 场景 / 来源 URL / 登记日期`。

风格库的判定源是项目里的 `design-styles.json`；本文件只写模型与规则，不复制条目正文（防双写漂移）。

## 条目字段（缺一不算条目）

| 字段 | 内容 |
|---|---|
| id | 编号（如 `01a`、`25`） |
| name | 名称（如「瑞士网格 · 印刷德式」） |
| family | 家族（grid / editorial / paper / mono / data / poster / minimal / geo …） |
| temperament | 气质一句（冷静、热闹、严肃…） |
| fonts | 字体栈（中文优先项＋英文） |
| type_scale | 字阶（级名、字号、行高、用途） |
| colors | 颜色 token（底/字/弱/信号/线，含语义色） |
| space | 间距档 |
| components | 组件配方（按钮、表、卡、提示…） |
| do | 该做的 3 条 |
| dont | 不该做的 3 条（比 do 更重要） |
| source | 来源（项目名＋pin 版本＋URL） |
| registered_at | 登记日期（新鲜度从这天算） |

## 路由规则

- 一个场景一个主风格；辅风格只用于明确的次级页型（如幻灯片的数据页）。
- 状态层（如 28 内联校验）可叠加，不占主位。
- 新场景先给 4–10 个候选（用户拍的数：以后都是十个），初筛后由用户选；选定才写路由。
- 不复用上一场景的已选风格做新场景候选（用户令）。

## 新鲜度与同步

- 30 天复核一次；上游更新时标 `stale` 并在交付里明示「未确认最新」。
- 未确认最新的素材不得当最新版用。
- 风格库随项目走：换机器时拷贝 `design-styles.json` 与 `docs/设计/` 即可带走。

## 条目 schema（风格条目统一结构）

每条风格条目至少含：`id`（如 01a）、`name`、`fonts`（字体栈）、`type_scale`、`colors`、`space`、`components`（组件配方）、`do` / `dont`、`source`（来源与版本）、`checked_at`。

design.json 若带 `style.entry` 快照，必须含 `id` / `name` / `fonts` / `colors` / `checked_at`（门禁 E25）。
