# 反证测试

门禁必须能被证伪。`scripts/product_gate.py --selftest` 在临时目录里生成 2 个好样本（四门全通过与「G-P1 通过、G-P2 未过」的诚实卡）与 35 个坏样本，逐一断言：

| # | 坏样本 | 必须报 |
|---|---|---|
| 1 | product.json 缺 `acceptance` | E02 |
| 2 | `scene_type=sprint` | E03 |
| 3 | web 证据的 locator 不是 URL | E05 |
| 4 | G-P1=pass 但只有 2 条证据 | E06 |
| 5 | `not_doing` 为空 | E07 |
| 6 | 验收的 check 是「测试通过」这类空话 | E08 |
| 7 | 基线为「待测」但没有测法 | E10 |
| 8 | 洞察 md 出现没有出处的百分数 | E11 |
| 9 | G-P3=pass 但 JHC 缺字段 | E14 |
| 10 | G-P1 未过却标 G-P2=pass | E16 |
| 11 | AI 产品（ai_powered=true）缺 ai 块 | E18 |
| 12 | 评估集只有 2 条 | E19 |
| 13 | 有不可逆动作却只设 act_notify | E20 |
| 14 | 成本延迟缺 p95 | E21 |
| 15 | 方案没有任何表格或 Mermaid 图 | E22 |
| 16 | 买家列表为空 | E23 |
| 17 | 业务流程不足三步 | E24 |
| 18 | 单位经济缺回收期 | E25 |
| 19 | 约束缺数据分级 | E26 |
| 20 | 业务深度级别非法 | E27 |
| 21 | G-P1 已通过但业务深度只有 D2 | E27 |
| 22 | 流程某步缺现状替代 | E24 |
| 23 | 业务深度 D4 却只有二手文档证据 | E27 |
| 24 | 无许可却不写凭据 | E28 |
| 25 | C 级数据没有处置 | E28 |
| 26 | 价值没有指标名 | E29 |
| 27 | 高复杂度没有拆法 | E29 |
| 28 | G-P2 通过但没有测量方案 | E30 |
| 29 | 门不全（缺 G-P2） | E04 |
| 30 | 未知缺默认值 | E12 |
| 31 | [待补充] 没写缺什么 | E15 |
| 32 | 记忆账本缺 `sessions.jsonl` | E31 |
| 33 | 回执到期未复盘（`review_due` 已过、`outcome` 为空） | E32 |
| 34 | 棘轮断档（最新登记版本 ≠ `data/VERSION`） | E33 |
| 35 | 版本登记没写催生案例 | E33 |

好样本必须全绿。新增检查项时：先加一个坏样本（必须先红），再实现检查，最后跑 selftest。

## 手工反证（外部评审用）

```bash
python scripts/product_gate.py examples/self-bootstrap        # 应 PASS
python scripts/product_gate.py examples/self-bootstrap --report  # 只报告
```

改坏任意一份产物再跑，必须变红并指出位置。
