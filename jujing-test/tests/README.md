# 反证测试

门禁必须能被证伪。`scripts/test_gate.py --selftest` 在临时目录生成 1 个好样本（schema 3，含 3 条用例 pass/fail/partial，release=fail）与 49 个坏样本（v0.3.0 新增 15 条），逐一断言：

| # | 坏样本 | 必须报 |
|---|---|---|
| 1 | run.json 非法 JSON | E01 |
| 2 | 缺 `release` | E02 |
| 3 | `mode=T9` | E03 |
| 4 | G-T1 未过却标 G-T2=pass | E04 |
| 5 | 条目缺 `channels` | E05 |
| 6 | S1 只有一条通道 | E06 |
| 7 | `blocked` 没写原因 | E07 |
| 8 | summary 与 run.json 数字不一致 | E08 |
| 9 | 还有 S1 却 `release=pass` | E09 |
| 10 | 归属对象形缺 evidence | E10 |
| 11 | 失败项没有重放 | E11 |
| 12 | flaky 只观察 1 次 | E12 |
| 13 | 用了 C12 判官但没有校准 | E13 |
| 14 | numbers 与实际条数不符 | E14 |
| 15 | `evidence` 是字符串（不是数组） | E06 |
| 16 | 校准 `tpr=2.0` 越界 | E13 |
| 17 | `G-T3=pass` 但缺 `03-验收.md`/`04-JHC.md` | E15 |
| 18 | schema 2 没写退出条件 | E16 |
| 19 | schema 2 的不测项缺理由 | E17 |
| 20 | 归属字符串非法（如 dev） | E05 |
| 21 | schema 3 缺授权载体 | E18 |
| 22 | 授权 `forbid` 为空 | E18 |
| 23 | 授权 `valid_rounds=0` | E18 |
| 24 | 缺被测版本 `object.build` | E19 |
| 25 | schema 3 缺 `executor` | E20 |
| 26 | 二次校验员 = 执行者 | E21 |
| 27 | 二次校验 basis 缺 raw | E21 |
| 28 | 遗留项豁免无 owner | E22 |
| 29 | 仍有未复测 S1 却 pass | E22 |
| 30 | 用例角色不在 roles | E23 |
| 31 | partial 缺 partial_reason | E24 |
| 32 | 记忆账本缺失 | E31 |
| 33 | 回执到期未复盘 | E32 |
| 34 | 棘轮断档（登记版本 ≠ `data/VERSION`） | E33 |
| 35 | 覆盖账本引用未知需求 | E25 |
| 36 | 需求既无覆盖也无缺口 | E25 |
| 37 | 缺口缺 owner | E25 |
| 38 | 覆盖指向未执行用例 | E25 |
| 39 | 复跑记录缺输出指纹 | E25 |
| 40 | 负样本校验为空 | E26 |
| 41 | 负样本未被拒 | E26 |
| 42 | 恒真扫描 checked=0 | E26 |
| 43 | 恒真扫描计数不符 | E26 |
| 44 | 恒真断言未清零却放行 | E26 |
| 45 | 降标无批准人 | E26 |
| 46 | 交互预算为空 | E27 |
| 47 | 交互预算判定非法 | E27 |
| 48 | 未测无 reason | E27 |
| 49 | 未达无去向 | E27 |

好样本必须全绿。新增检查项的顺序：**先加坏样本（必须先红）→ 再实现检查 → 跑 selftest**。

## 手工反证（外部评审用）

```bash
python scripts/test_gate.py examples/self-check      # 应 PASS
python scripts/test_gate.py examples/self-check --report   # 只报告
python scripts/test_review.py --check                # 账本与棘轮
python scripts/compat_view.py examples/self-check    # 派生 run.pms.json 兼容视图
```

改坏任意一个数字再跑，必须变红并指出位置。


v0.3.0 增补：`run.json` 可选块 `coverage_ledger`（E25）、`test_quality`（E26）、`ux_budget`（E27）；带三块的好样本亦须全绿。
