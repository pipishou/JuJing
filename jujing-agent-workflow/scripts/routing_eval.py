#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""路由评估（G6，v2.7.0）：拿 evals 题集的 expected_route 做金标，比预测路由命中率。观测非门。

用法：
  python scripts/routing_eval.py --skill <dir> --predictions preds.jsonl [--strict]
  python scripts/routing_eval.py --selftest
判据：assets/params.json#routing_eval。
"""
from __future__ import annotations
import argparse, json, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent


def conf() -> dict:
    return json.loads((ROOT / "assets" / "params.json").read_text(encoding="utf-8"))["routing_eval"]


def evaluate(cases: list, preds: dict, c: dict) -> dict:
    graded = [x for x in cases if isinstance(x, dict) and x.get("expected_route")]
    hits, miss, unpred = 0, [], []
    for x in graded:
        cid = x.get("id")
        if cid not in preds:
            unpred.append(cid)
            continue
        if str(preds[cid]).strip() == str(x.get("expected_route")).strip():
            hits += 1
        else:
            miss.append({"id": cid, "expected": x.get("expected_route"), "got": preds[cid]})
    n = len(graded)
    return {"graded": n, "hits": hits, "accuracy": (hits / n if n else None), "miss": miss, "unpred": unpred}


def selftest() -> int:
    cases = [{"id": "a", "expected_route": "需求/全新"}, {"id": "b", "expected_route": "排障"}, {"id": "c"}]
    preds = {"a": "需求/全新", "b": "别的"}
    r = evaluate(cases, preds, conf())
    ok = r["graded"] == 2 and r["hits"] == 1 and abs(r["accuracy"] - 0.5) < 1e-9 and r["unpred"] == []
    r2 = evaluate(cases, {"a": "需求/全新"}, conf())
    ok = ok and r2["unpred"] == ["b"]
    if not ok:
        print(f"[routing-eval] FAIL {r} / {r2}")
        return 1
    print("[routing-eval] selftest PASS 金标 2 题/命中 1/漏测 1 逐项正确")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="聚鲸路由评估（G6）")
    ap.add_argument("--skill", default=str(ROOT))
    ap.add_argument("--predictions", help="JSONL：{id, route}")
    ap.add_argument("--strict", action="store_true", help="无金标题或命中率<1 时非零（默认观测非门）")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    c = conf()
    skill = Path(a.skill)
    ev = skill / c["evals"]
    if not ev.is_file():
        print(f"[routing-eval] FAIL 找不到题集 {ev}")
        return 1
    evd = json.loads(ev.read_text(encoding="utf-8-sig"))
    cases = evd.get("cases") if isinstance(evd, dict) else evd
    preds: dict = {}
    if a.predictions:
        for ln in Path(a.predictions).read_text(encoding="utf-8-sig").splitlines():
            if not ln.strip():
                continue
            row = json.loads(ln)
            if row.get("id") is not None:
                preds[row["id"]] = row.get("route")
    r = evaluate(cases or [], preds, c)
    print(f"[routing-eval] 金标题 {r['graded']}｜命中 {r['hits']}｜未预测 {len(r['unpred'])}｜"
          f"命中率 {('%.1f%%' % (r['accuracy'] * 100)) if r['accuracy'] is not None else 'n/a'}（观测非门）")
    for m in r["miss"][:10]:
        print(f"  miss {m['id']}: expected={m['expected']!r} got={m['got']!r}")
    if r["graded"] < c["min_cases"]:
        print(f"[routing-eval] 提示：题集缺 expected_route 金标（需 ≥{c['min_cases']} 题）")
        return 1 if a.strict else 0
    if a.strict and (r["accuracy"] < 1.0 or r["unpred"]):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())