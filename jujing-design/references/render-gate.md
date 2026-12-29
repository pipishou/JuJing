# 渲染过线细则（G8 · v0.4.0 起）

判定源字段：`design.json#render = {"lint": true, "level": "static"|"rendered", "wcag": "AA"|"AAA"}`（可选块；不写不判）。

| 码 | 级别 | 规则 | 修法 |
|---|---|---|---|
| R01 | static | 缺 `<!doctype html>` | 补 doctype |
| R02 | static | `<html>` 缺 `lang` | 补 `lang="zh-CN"` |
| R03 | static | 缺非空 `<title>` | 写一句结论式标题 |
| R04 | static | 缺 viewport meta | 补 `<meta name="viewport" content="width=device-width, initial-scale=1">` |
| R05 | static | `<img>` 缺 `alt` | 语义图写描述，装饰图写 `alt=""` |
| R06 | static | 站外 `src/href/url()` | 内联资源，保持单文件离线 |
| R07 | static | `:root` 之外或内联 style 的原始色值 | 全部换 `var(--token)` |
| R08 | static | 首个标题非 h1 或标题跳级 | 按 h1→h2→h3 连续 |
| R10 | rendered | 1280 视口横向溢出 | 修布局或改响应式；Playwright 不可用则降级并打印 warning |
| R11 | rendered | 页面未捕获异常 | 修脚本 |

命令：`python scripts/render_lint.py <file.html|dir> [--level static|rendered] [--json] [--strict]`。
分级：默认只报告 exit 0；`--strict` 时有问题 exit 1。门禁 `design_gate.py` 对写了 `render.lint=true` 的项目以 static 规则拉红 E27；`rendered` 仅手动/交付前跑。

WCAG AA 基线（D-21）与 D-10 的关系：D-10 是人工判据，D-21 把其中可机检的四项（lang/alt/标题层级/对比度）落到 lint 与 tokens.contrast（E20）。
