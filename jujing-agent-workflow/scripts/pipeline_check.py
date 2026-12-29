#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""交付节点图校验（G10，v2.7.0）：work package 五态 + 节点种类 + 依赖/环/前置未完成校验。

用法：
  python scripts/pipeline_check.py [--dir data/pipeline] [--file x.json]
  python scripts/pipeline_check.py --selftest
数据：<dir>/*.json，每份一个 pipeline：{id,title,nodes:[{id,kind,status,depends_on}]}。
判据：assets/params.json#pipeline；模板 assets/pipeline-template.md。
"""
from __future__ import annotations
import argparse, json, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent


def conf() -> dict:
    return json.loads((ROOT / "assets" / "params.json").read_text(encoding="utf-8"))["pipeline"]


def check_pipeline(obj: dict, c: dict) -> list[str]:
    errs: list[str] = []
    if not isinstance(obj, dict):
        return ["pipeline 必须是对象"]
    for k in ("id", "title", "nodes"):
        if not obj.get(k):
            errs.append(f"缺字段 {k}")
    nodes = obj.get("nodes")
    if not isinstance(nodes, list) or not nodes:
        return errs + ["nodes 必须是非空数组"]
    ids: dict[str, dict] = {}
    for n in nodes:
        if not isinstance(n, dict) or not n.get("id"):
            errs.append("节点缺 id"); continue
        nid = n["id"]
        if nid in ids:
            errs.append(f"节点 id 重复: {nid}")
        ids[nid] = n
        if n.get("kind") not in c["node_kinds"]:
            errs.append(f"{nid}: kind 非法 {n.get('kind')!r}")
        if n.get("status") not in c["statuses"]:
            errs.append(f"{nid}: status 非法 {n.get('status')!r}")
        for dep in n.get("depends_on") or []:
            if dep == nid:
                errs.append(f"{nid}: 依赖自身")
            elif dep not in ids and not any(isinstance(x, dict) and x.get("id") == dep for x in nodes):
                errs.append(f"{nid}: depends_on 指向不存在节点 {dep}")
    # 依赖环检测
    state: dict[str, int] = {}
    def dfs(nid: str) -> bool:
        if state.get(nid) == 1: return True
        if state.get(nid) == 2: return False
        state[nid] = 1
        n = ids.get(nid, {})
        for dep in n.get("depends_on") or []:
            if dep in ids and dfs(dep): return True
        state[nid] = 2
        return False
    for nid in ids:
        if dfs(nid):
            errs.append(f"依赖环: 涉及 {nid}"); break
    # 前置状态
    for nid, n in ids.items():
        st = n.get("status")
        if st in ("approved", "done"):
            for dep in n.get("depends_on") or []:
                d = ids.get(dep)
                if d and d.get("status") not in ("approved", "done"):
                    errs.append(f"{nid} 为 {st} 但前置 {dep} 仍是 {d.get('status')}")
    return errs


def selftest() -> int:
    c = conf()
    ok = {"id": "p1", "title": "t", "nodes": [
        {"id": "n1", "kind": "build", "status": "approved", "depends_on": []},
        {"id": "n2", "kind": "review", "status": "for_review", "depends_on": ["n1"]},
        {"id": "n3", "kind": "test", "status": "done", "depends_on": ["n2"]},
    ]}
    good = check_pipeline({"id": "p1", "title": "t", "nodes": [
        {"id": "n1", "kind": "build", "status": "done", "depends_on": []},
        {"id": "n2", "kind": "review", "status": "done", "depends_on": ["n1"]},
    ]}, c)
    bad_cases = {
        "坏状态": {"id": "p", "title": "t", "nodes": [{"id": "a", "kind": "build", "status": "weird"}]},
        "坏种类": {"id": "p", "title": "t", "nodes": [{"id": "a", "kind": "deploy", "status": "planned"}]},
        "缺依赖": {"id": "p", "title": "t", "nodes": [{"id": "a", "kind": "build", "status": "planned", "depends_on": ["zz"]}]},
        "环": {"id": "p", "title": "t", "nodes": [{"id": "a", "kind": "build", "status": "planned", "depends_on": ["b"]}, {"id": "b", "kind": "test", "status": "planned", "depends_on": ["a"]}]},
        "前置未完成": {"id": "p", "title": "t", "nodes": [{"id": "a", "kind": "build", "status": "planned"}, {"id": "b", "kind": "test", "status": "done", "depends_on": ["a"]}]},
    }
    fails = []
    if good: fails.append("好样本应无错: " + "; ".join(good))
    for name, obj in bad_cases.items():
        if not check_pipeline(obj, c):
            fails.append(f"{name} 应报错")
    if fails:
        for f in fails: print("[pipeline] FAIL " + f)
        return 1
    print("[pipeline] selftest PASS 1 好样本＋5 坏样本（状态/种类/缺依赖/环/前置未完成）")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="交付节点图校验（G10）")
    ap.add_argument("--dir", default=str(ROOT / "data" / "pipeline"))
    ap.add_argument("--file")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    c = conf()
    files = [Path(a.file)] if a.file else sorted(Path(a.dir).glob("*.json"))
    if not files:
        print("[pipeline] 无 pipeline 文件（可选件，未写不判）")
        return 0
    bad = 0
    for f in files:
        try:
            obj = json.loads(f.read_text(encoding="utf-8"))
        except Exception as e:
            print(f"[pipeline] FAIL {f.name}: JSON 解析失败 {e}"); bad += 1; continue
        errs = check_pipeline(obj, c)
        if errs:
            bad += 1
            print(f"[pipeline] FAIL {f.name}")
            for e in errs[:8]: print("  - " + e)
        else:
            print(f"[pipeline] ok {f.name}")
    print(f"[pipeline] 文件 {len(files)}｜不通过 {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())