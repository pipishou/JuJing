# 冷读复核包（Fresh-Review Packet，G1，v2.7.0）

> 目的：作者自评不是复核。复核者只拿到「结论要用的输入」，拿不到作者的推理链与草稿。
> 判据：`assets/params.json#fresh_review`；执行器：`scripts/review_packet.py`。

## 1. 什么时候用

- G2.5 双视角对抗之外，需要**独立上下文**（新会话/另一模型/未读草稿的人）复核时：先产出冷读包，再让复核者只读包。
- 适合：高风险设计、要对外交付的规范、自优化改动（配合 `references/skill-edits.md`）。
- 低风险单点改动可用作者自检，但证据里要写明为何不冷读。

## 2. 包里只放什么（required_fields）

| 字段 | 含义 |
|---|---|
| goal | 一句话目标 |
| artifacts | 产物路径或清单（复核者自己去读） |
| acceptance | 逐条可判的验收 |
| constraints | 约束（不得做什么） |
| not_doing | 明确不做什么 |
| evidence | 证据（命令、输出、文件行号） |
| open_questions | 未决问题（不遮掩） |

**禁止进包（forbidden_fields）**：`author_reasoning`、`author_chain`、`thinking`、`draft_reasoning`、`author_self_score`（递归剥离，嵌套对象也剥）。

## 3. 复核者只回什么（reviewer_fields）

`reviewer`、`verdict`、`findings`、`blocking`、`independent_first`、`author_selfcheck_seen`、`evidence_refs`、`re_review_of`。

- `verdict` ∈ `pass` / `revise` / `reject`。
- `pass` 必须带 `findings`（写清查了什么、看到什么，不得空泛「没问题」）。
- `revise` 必须带 `blocking`（阻断项）。
- `evidence_refs` 非空：文件:行或命令输出。
- `reviewer` 不得等于包作者；`independent_first` 必须为真（先独立看包，后看作者自检）。
- 重审带 `re_review_of` 指回上一次复核记录。

## 4. 命令

```bash
python scripts/review_packet.py build packet.json --selftest   # 自检
python scripts/review_packet.py check packet.json             # 校验包
python scripts/review_packet.py check review.json --review    # 校验复核意见
```

## 5. 两类门（routes）

- `two_way`（可逆决定）：一次冷读 + 记录即可推进。
- `one_way`（难逆决定）：冷读 + 重审（`re_review_of` 链）后方可推进。

**常见误读**：把作者自检贴进冷读包。规则是剥离而不是改写——改写仍是作者链；见 `review_packet.py` 的递归剥离测试。