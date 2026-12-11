```yaml
id: JHC-20261207-jujing-product
version: 0.1
date: 2026-12-07
from: 聚鲸产品
to: 聚鲸测试
goal: 验证聚鲸产品 v0.1 的四门、判定源与门禁是否真实可用
user: 同时做产品、业务与方案的个人开发者
acceptance:
  - product_gate.py --selftest 输出 PASS
  - self-bootstrap 案例过门且退出码 0
  - 另一个会话只读 SKILL.md 能走完 M1–M3
scope:
  - 三视角、三模式、四门、判定源、JHC
not_doing:
  - 不写业务代码
  - 不判定 AI 味
  - 不同时建设计与测试技能
basis:
  - E1 需求拆解第 4 节
  - E3 deanpeters/Product-Manager-Skills README
  - E4 agency:product-manager
assumptions:
  - 素材库规模按 INDEX.md 记录，未逐个复核
  - 95 个技能只按名称分簇，未读正文
open_questions:
  - AI 味/人味样例什么时候给
  - 首个真实产品任务用哪一个
artifacts:
  - skills/jujing-product/SKILL.md
  - skills/jujing-product/examples/self-bootstrap/product.json
gate: G-P3 pass
next: 先跑门禁与自举，再拿一个真实任务做 A3
```
