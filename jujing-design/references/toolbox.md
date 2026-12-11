# 调用清单（素材怎么管）

模型：**调用＋吸收，分工明确**（2026-12-09 拍板）。

- **吸收**：可判定、可复算的规则 → 翻成 D 判据，每条配一个坏样本；吸收后不依赖对方是否安装。
- **调用**：风格内容与重型工具 → 用时取最新版（hallmark 页型、archify 渲染、impeccable 前端实现）。
- **不复制**：只登记 `id＋pinned 版本＋场景＋来源`，不抄正文。

## 当前条目（摘要；机器可读清单在项目的 design-toolbox.json）

| 项目 | 什么场景调 | 怎么用 | 不用于 |
|---|---|---|---|
| Archify | 复杂架构图/数据流、代码库架构分析、Story、PR 走查 | Node 跑 `bin/archify.mjs`，产物 `.archify/<type>-<slug>-<时间戳>/`，candidate.json → finalize | 文档内小流程图（用 Mermaid） |
| Hallmark | 网页/落地页去 AI 味检查 | 调最新版；可判规则翻成 D 判据 | 文档排版 |
| taste-skill（`design-taste-frontend`） | 网页/落地页「像不像人做的」终检：真浏览器四档截图（1440/1024/768/390）、一屏一节、左右边相等、hover 微动效、hero 进场 | **调用**（本机有 Node 22+ 与 Chrome 才调）：`node <skill>/scripts/gate.mjs --hook claude`；**吸收**已落成 D-17（禁图注／边相等／假联系方式／shader 限技术类） | 文档、幻灯片、打印件（无浏览器渲染）；风格内容不抄 |
| impeccable | 真正写前端界面 | 加载技能出代码 | 方案阶段 |
| web-design-engineer | 网页工程化与细节修补 | 与 impeccable 配合 | 纯视觉探索 |
| Agency 设计分部 | 多视角评审（UI/视觉/UX/品牌/无障碍） | `agency_roles_search → get_agent → spawn_member` | 单人小改 |
| DSH 技能管理 | 安装/启用/停用 | `plugin_manager` 或目录操作 | 设计内容本身 |
| Mermaid | 文档内小图 | HTML 里写 mermaid 代码块 | 离线导出 |
| GitHub 设计素材池 | 找风格/参考 | 检索 → 读 README → 登记来源 | 整段复制代码 |

## 五条管理规则

1. 新增前先查重：有同类就改旧，不增新。
2. 每条必须钉版本；没钉＝未登记。
3. 30 天复核；上游更新标 stale，不得当最新。
4. 每次真实调用在项目 `.junshi/ledger.md` 记一行（谁、何时、场景、产物）。
5. 连续两季未用或上游停更 → 退役并写替代。

## 已吸收（不调用也生效）

- **taste-skill `design-taste-frontend` v2.5.1**（pinned 版本，来源 <https://github.com/Leonxlnx/taste-skill>；MIT）
  - 吸收成 **D-17**（机检 E26）：图注禁止／左右内容边相等／演示联系方式只用 `.example` 域与假号码／shader 仅技术类。
  - 理念吸收（并入 D-06 去 AI 味与 M2 结构）：① 先分产业类型再定视觉预算（software/gaming/tech/product/service/place）；
    ② 「抽签不靠口味」——同一场景多次产出要换组合并去重（本技能的补充口径：同一主风格连续两次出现，第二次必须换辅风格）。
  - **不吸收**：九 page type 的三列元数据写法、shader/WebGL 大场景生成、自动采用首个配色（与「不替用户拍板」冲突）。
  - 复核：30 天一次（下次 2027-01-10）；上游超 30 天未动标 `stale`。
