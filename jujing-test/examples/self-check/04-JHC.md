# JHC

- id: JHC-20261208-EX01
- from: 聚鲸测试
- to: 聚鲸工作流（开发）
- goal: 修掉记忆账本缺失时错误码不一致，并让门禁在真实项目上跑一次
- user: 技能维护者
- acceptance: `product_gate.py --selftest` 35/35 坏样本全红；删除 sessions.jsonl 报 E31；对 docs/产品/jujing-design 跑出门 PASS
- scope: `scripts/product_review.py`、`scripts/product_gate.py`、`tests/README.md`
- not_doing: 不改判据定义；不改坏样本覆盖范围之外的内容
- basis: RUN-20261208-EX01（run.json）与 evidence/it002.txt
- assumptions: 真实项目目录在下一轮可见
- open_questions: 无
- artifacts: examples/self-check/run.json, examples/self-check/03-验收.md
- gate: G-T3 pending
- next: 复跑并回填 outcome
