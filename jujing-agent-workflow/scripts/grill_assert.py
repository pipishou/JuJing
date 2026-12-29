#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""grill_assert.py — Grill＋钻石收敛记录机检（零依赖；判据源 references/grill-protocol.md）。

用法：
  python scripts/grill_assert.py <grill-*.md>        # 检查记录（四件产物＋收敛表）
  python scripts/grill_assert.py <sessions.jsonl>    # 检查会话字段（confirmed 等）
  python scripts/grill_assert.py --selftest          # 负样本自检（坏样本必须全红，好样本必须全绿）

退出码：0=绿，1=红，2=用法错。
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PARAMS = ROOT / "assets" / "params.json"


def load_cfg():
    """读 assets/params.json#grill；缺键即红（不设兜底默认，防隐藏硬编码）。"""
    try:
        data = json.loads(PARAMS.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        raise SystemExit("[grill_assert] 红：读不到 assets/params.json：%s" % e)
    g = data.get("grill")
    if not isinstance(g, dict):
        raise SystemExit("[grill_assert] 红：assets/params.json 缺 grill 节（值域唯一事实源）")
    need = ("sections", "verdicts", "confidences", "placeholders",
            "min_questions", "min_decisions", "min_rounds")
    miss = [k for k in need if k not in g]
    if miss:
        raise SystemExit("[grill_assert] 红：params#grill 缺键 %s" % miss)
    return g


def _clean(s):
    return re.sub(r"[*\x60_\s]", "", s or "")


def _split_sections(text):
    secs = {}
    cur = None
    buf = []
    for line in text.splitlines():
        if line.startswith("## ") and not line.startswith("### "):
            if cur is not None:
                secs[cur] = "\n".join(buf)
            cur = line[3:].strip()
            buf = []
        elif cur is not None:
            buf.append(line)
    if cur is not None:
        secs[cur] = "\n".join(buf)
    return secs


def _find(secs, key):
    for k, v in secs.items():
        if key in k:
            return v
    return None


def _tables(body):
    lines = (body or "").splitlines()
    i = 0
    while i < len(lines):
        if lines[i].strip().startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(lines[i].strip())
                i += 1
            yield rows
        else:
            i += 1


def _cells(row):
    s = row.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [c.strip() for c in s.split("|")]


def _is_sep(cells):
    return bool(cells) and all(re.fullmatch(r":?-{2,}:?", c or "") for c in cells)


def _data_rows(rows):
    out = []
    for r in rows[1:]:
        c = _cells(r)
        if _is_sep(c):
            continue
        out.append(c)
    return out


def check_md(text, cfg):
    errs = []
    secs = _split_sections(text)
    bodies = {}
    for kw in cfg["sections"]:
        b = _find(secs, kw)
        if b is None:
            errs.append("缺「%s」节（四件产物缺一不算做完）" % kw)
        else:
            bodies[kw] = b
    k_fs = cfg["sections"][0]
    k_cq = cfg["sections"][1]
    k_sl = cfg["sections"][2]
    k_gj = cfg["sections"][3]

    # A 复述：表头含 你的点/我的理解，至少一行数据
    if k_fs in bodies:
        ok = False
        for rows in _tables(bodies[k_fs]):
            hdr = "".join(_cells(rows[0]))
            if "你的点" in hdr and "我的理解" in hdr and _data_rows(rows):
                ok = True
                break
        if not ok:
            errs.append("复述节缺表（表头要含 你的点／我的理解）或数据行为空")

    # B 承重问题：至少一条 Qn
    if k_cq in bodies:
        if not re.search(r"Q\s*\d+", bodies[k_cq]):
            errs.append("承重问题节没有 Qn（至少一条）")

    # C 收敛表：表头五要素齐；结论/置信在值域；成立行证据非空非占位
    if k_sl in bodies:
        target = None
        for rows in _tables(bodies[k_sl]):
            hdr = [_clean(c) for c in _cells(rows[0])]
            if any(h.startswith("假设") for h in hdr) and any(h.startswith("结论") for h in hdr) \
               and any(h.startswith("置信") for h in hdr) and any(h.startswith("证据") for h in hdr):
                target = rows
                break
        if target is None:
            errs.append("收敛表缺表头（需 假设｜结论｜置信｜证据 四列）")
        else:
            verdicts = cfg["verdicts"]
            confs = cfg["confidences"]
            ph = set(cfg["placeholders"])
            for i, c in enumerate(_data_rows(target), 1):
                if len(c) < 4:
                    errs.append("收敛表第%s行不足四列" % i)
                    continue
                v = _clean(c[1])
                cf = _clean(c[2])
                ev_raw = c[3].strip()
                ev = _clean(ev_raw)
                if not any(v.startswith(x) for x in verdicts):
                    errs.append("收敛表第%s行结论不在值域（%s）：%s" % (i, "/".join(verdicts), v))
                if cf not in confs:
                    errs.append("收敛表第%s行置信不在值域（%s）：%s" % (i, "/".join(confs), cf))
                if v.startswith("成立"):
                    if ev == "" or ev in ph or ev_raw in ph or re.match(r"^(待|缺口|未知|无)", ev):
                        errs.append("收敛表第%s行「成立」缺证据（空或占位词）" % i)

    # D 一句话共识：三项齐全且非空
    if k_gj in bodies:
        for label in ("根问题", "成功判据", "不做"):
            m = re.search(label + r"\s*[:：]\s*(\S.*)$", bodies[k_gj], re.M)
            if not m or not m.group(1).strip("。.;； "):
                errs.append("一句话共识缺「%s」或为空" % label)
    return errs


def _num(v):
    try:
        return int(float(v))
    except Exception:  # noqa: BLE001
        return 0


def check_sessions(text, cfg):
    errs = []
    for i, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if not s:
            continue
        try:
            r = json.loads(s)
        except Exception:  # noqa: BLE001
            errs.append("第%s行不是合法 JSON" % i)
            continue
        if not isinstance(r, dict):
            continue
        if not any(k in r for k in ("grill_rounds", "confirmed", "confirmed_at")):
            continue  # 旧会话行（无 Grill 字段）不判
        q = _num(r.get("questions"))
        d = _num(r.get("decisions"))
        gr = _num(r.get("grill_rounds"))
        conf = r.get("confirmed")
        if conf is True:
            if q < int(cfg["min_questions"]):
                errs.append("第%s行 confirmed=true 但 questions=%s（需≥%s）" % (i, q, cfg["min_questions"]))
            if d < int(cfg["min_decisions"]):
                errs.append("第%s行 confirmed=true 但 decisions=%s（需≥%s）" % (i, d, cfg["min_decisions"]))
            if gr < int(cfg["min_rounds"]):
                errs.append("第%s行 confirmed=true 但 grill_rounds=%s（需≥%s）" % (i, gr, cfg["min_rounds"]))
            if not str(r.get("confirmed_at") or "").strip():
                errs.append("第%s行 confirmed=true 但 confirmed_at 为空" % i)
        elif gr > 0 or d > 0:
            errs.append("第%s行有产出但 confirmed≠true（未确认就产出）" % i)
    return errs


GOOD_MD = """# Grill 记录 · 自测样例 · 2026-01-01

## A 复述
| 你的点 | 我的理解 | 我可能听错的地方 |
|---|---|---|
| 做一个新功能 | 用统一流程做需求收敛 | 也可能只要方案 |

## B 承重问题
- Q1 先动哪块：自答 A（证据：样例）；推荐 A。

## C 收敛表
| 假设 | 结论 | 置信 | 证据或缺口 |
|---|---|---|---|
| H1 先方法后飞轮 | 成立 | 高 | Q1 选 A |
| H2 记忆层统一 | 未定 | 低 | 未问 |

## D 一句话共识
- 根问题：流程被跳过
- 成功判据：确认闸生效
- 不做：不动内核
"""

GOOD_SESSION = {"date": "2026-01-01", "project": "selftest", "questions": 4, "decisions": 4,
                "grill_rounds": 1, "confirmed": True, "confirmed_at": "2026-01-01T10:00:00",
                "outcome": "", "review_due": "2026-01-15"}


def _mut(transform):
    """把 GOOD_MD 按行改一下（负样本构造）。"""
    return transform(GOOD_MD)


def selftest(cfg):
    import copy
    bad_md = [
        ("缺复述节", lambda t: t.replace("## A 复述", "## 备注")),
        ("无承重问题", lambda t: t.replace("- Q1 先动哪块：自答 A（证据：样例）；推荐 A。", "无")),
        ("收敛表缺置信列", lambda t: t.replace("| 假设 | 结论 | 置信 | 证据或缺口 |", "| 假设 | 结论 | 证据或缺口 |").replace("|---|---|---|---|", "|---|---|---|")),
        ("成立行证据为空", lambda t: t.replace("| H1 先方法后飞轮 | 成立 | 高 | Q1 选 A |", "| H1 先方法后飞轮 | 成立 | 高 |  |")),
        ("结论不在值域", lambda t: t.replace("| H1 先方法后飞轮 | 成立 | 高 | Q1 选 A |", "| H1 先方法后飞轮 | 通过 | 高 | Q1 选 A |")),
        ("置信不在值域", lambda t: t.replace("| H1 先方法后飞轮 | 成立 | 高 | Q1 选 A |", "| H1 先方法后飞轮 | 成立 | 中高 | Q1 选 A |")),
        ("缺共识项", lambda t: t.replace("- 不做：不动内核", "- 其他：无")),
    ]
    bad_sess = [
        ("confirmed但questions=0", {"questions": 0, "decisions": 2, "grill_rounds": 1, "confirmed": True, "confirmed_at": "x"}),
        ("confirmed但decisions=0", {"questions": 2, "decisions": 0, "grill_rounds": 1, "confirmed": True, "confirmed_at": "x"}),
        ("confirmed但rounds=0", {"questions": 2, "decisions": 2, "grill_rounds": 0, "confirmed": True, "confirmed_at": "x"}),
        ("未确认就产出", {"questions": 2, "decisions": 2, "grill_rounds": 1}),
        ("confirmed缺confirmed_at", {"questions": 2, "decisions": 2, "grill_rounds": 1, "confirmed": True}),
    ]
    fails = 0
    total = 0
    # good md
    total += 1
    e = check_md(GOOD_MD, cfg)
    if e:
        fails += 1
        print("  [NG] 好样本 md 应绿却红：%s" % e)
    else:
        print("  [OK] 好样本 md 绿")
    for name, fn in bad_md:
        total += 1
        e = check_md(fn(GOOD_MD), cfg)
        if e:
            print("  [OK] 坏样本（md）%s → 红：%s" % (name, e[0]))
        else:
            fails += 1
            print("  [NG] 坏样本（md）%s 应红却绿" % name)
    # good session
    total += 1
    e = check_sessions(json.dumps(dict(GOOD_SESSION, confirmed=True, confirmed_at="2026-01-01T10:00:00"), ensure_ascii=False), cfg)
    if e:
        fails += 1
        print("  [NG] 好样本会话应绿却红：%s" % e)
    else:
        print("  [OK] 好样本会话绿")
    for name, patch in bad_sess:
        total += 1
        row = {"date": "2026-01-01", "project": "selftest"}
        row.update(patch)
        e = check_sessions(json.dumps(row, ensure_ascii=False), cfg)
        if e:
            print("  [OK] 坏样本（会话）%s → 红：%s" % (name, e[0]))
        else:
            fails += 1
            print("  [NG] 坏样本（会话）%s 应红却绿" % name)
    print("[grill_assert] selftest: %d/%d 通过" % (total - fails, total))
    return 0 if fails == 0 else 1


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    if argv[0] == "--selftest":
        return selftest(load_cfg())
    p = Path(argv[0])
    if not p.exists():
        print("[grill_assert] 红：文件不存在：%s" % p)
        return 2
    cfg = load_cfg()
    text = p.read_text(encoding="utf-8")
    errs = check_sessions(text, cfg) if p.suffix.lower() == ".jsonl" else check_md(text, cfg)
    for e in errs:
        print("[grill_assert] FAIL " + e)
    if errs:
        print("[grill_assert] 红：%s 未过（%d 项）" % (p.name, len(errs)))
        return 1
    print("[grill_assert] 绿：%s 通过" % p.name)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
