#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""规格增量（G2，v2.7.0）：spec 改动落 delta 条目并挂 work package 状态道；归档出 mission 复盘。

用法：
  python scripts/spec_delta.py check delta.json
  python scripts/spec_delta.py status delta.json approved
  python scripts/spec_delta.py archive delta.json --dir data/spec-delta/archive
  python scripts/spec_delta.py --selftest
判据：assets/params.json#spec_delta。
"""
from __future__ import annotations
import argparse, json, shutil, sys
from datetime import date
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent


def conf() -> dict:
    return json.loads((ROOT / "assets" / "params.json").read_text(encoding="utf-8"))["spec_delta"]


def _empty(v) -> bool:
    return v is None or v == "" or (isinstance(v, (list, dict)) and len(v) == 0)


def validate(delta, c: dict | None = None) -> list[str]:
    c = c or conf()
    if not isinstance(delta, dict):
        return ["delta 必须是 JSON 对象"]
    errs: list[str] = []
    for f in c["required_fields"]:
        if _empty(delta.get(f)):
            errs.append(f"缺必填字段或为空：{f}")
    st = delta.get("status")
    if st not in c["statuses"]:
        errs.append(f"status 非法：{st!r}（应为 {c['statuses']}）")
    changes = delta.get("changes")
    if not isinstance(changes, list) or not changes:
        errs.append("changes 必须是非空数组（删/改/增/改名逐条登记）")
    else:
        for i, ch in enumerate(changes):
            if not isinstance(ch, dict):
                errs.append(f"changes[{i}] 不是对象")
                continue
            for k in ("kind", "path", "summary"):
                if _empty(ch.get(k)):
                    errs.append(f"changes[{i}] 缺 {k}")
            if ch.get("kind") is not None and ch.get("kind") not in c["change_kinds"]:
                errs.append(f"changes[{i}].kind 非法：{ch.get('kind')!r}（应为 {c['change_kinds']}）")
    packages = delta.get("packages")
    if not isinstance(packages, list) or not packages:
        errs.append("packages 必须是非空数组（挂 work package）")
    else:
        seen: set = set()
        for i, pk in enumerate(packages):
            if not isinstance(pk, dict):
                errs.append(f"packages[{i}] 不是对象")
                continue
            for k in ("id", "title", "status"):
                if _empty(pk.get(k)):
                    errs.append(f"packages[{i}] 缺 {k}")
            pid = pk.get("id")
            if pid in seen:
                errs.append(f"packages[{i}] id 重复：{pid}")
            seen.add(pid)
            if pk.get("status") is not None and pk.get("status") not in c["statuses"]:
                errs.append(f"packages[{i}].status 非法：{pk.get('status')!r}（应为 {c['statuses']}）")
        if st == "done":
            open_pk = [p.get("id") for p in packages if isinstance(p, dict) and p.get("status") != "done"]
            if open_pk:
                errs.append(f"delta 标 done 但 package 未全部 done：{open_pk}")
    return errs


def selftest() -> int:
    c = conf()
    good = {"id": "SD-20261229-01", "title": "示例增量", "status": "for_review", "base": "v2.7.0",
            "created": "2026-12-29",
            "changes": [{"kind": "added", "path": "scripts/skill_lint.py", "summary": "新增静态检查"}],
            "packages": [{"id": "WP-1", "title": "静态检查", "status": "for_review", "owner": "lead"}]}
    fails: list[str] = []
    def expect(name: str, errs: list[str], should_fail: bool = True):
        if bool(errs) != should_fail:
            fails.append(f"{name}: errs={errs}")
    expect("好样本应过", validate(good, c), False)
    d = json.loads(json.dumps(good)); d.pop("base")
    expect("缺 base", validate(d, c))
    d = json.loads(json.dumps(good)); d["status"] = "shipped"
    expect("status 非法", validate(d, c))
    d = json.loads(json.dumps(good)); d["changes"][0]["kind"] = "moved"
    expect("change kind 非法", validate(d, c))
    d = json.loads(json.dumps(good)); d["packages"].append(dict(d["packages"][0]))
    expect("package id 重复", validate(d, c))
    d = json.loads(json.dumps(good)); d["status"] = "done"
    expect("done 但有未完成 package", validate(d, c))
    for f in fails:
        print(f"[spec-delta] FAIL {f}")
    if fails:
        return 1
    print("[spec-delta] selftest PASS 好样本 1 绿＋5 个坏样本按预期转红")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="聚鲸规格增量（G2）")
    p.add_argument("--selftest", action="store_true")
    sub = p.add_subparsers(dest="cmd")
    chk = sub.add_parser("check"); chk.add_argument("file")
    st = sub.add_parser("status"); st.add_argument("file"); st.add_argument("new_status")
    ar = sub.add_parser("archive"); ar.add_argument("file"); ar.add_argument("--dir")
    nw = sub.add_parser("new"); nw.add_argument("--id", required=True); nw.add_argument("--title", required=True)
    nw.add_argument("--base", default=""); nw.add_argument("--out", required=True)
    a = p.parse_args()
    if a.selftest:
        return selftest()
    c = conf()
    if a.cmd == "new":
        delta = {"id": a.id, "title": a.title, "status": "planned", "base": a.base or "TBD",
                 "created": date.today().isoformat(), "changes": [], "packages": []}
        Path(a.out).write_text(json.dumps(delta, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[spec-delta] 已写骨架 {a.out}（changes/packages 待填）")
        return 0
    if a.cmd == "check":
        errs = validate(json.loads(Path(a.file).read_text(encoding="utf-8-sig")), c)
        for e in errs:
            print(f"[spec-delta] FAIL {e}")
        if not errs:
            print("[spec-delta] PASS 规格增量合规")
        return 1 if errs else 0
    if a.cmd == "status":
        fp = Path(a.file)
        d = json.loads(fp.read_text(encoding="utf-8-sig"))
        if a.new_status not in c["statuses"]:
            print(f"[spec-delta] FAIL status 非法：{a.new_status!r}")
            return 1
        old = d.get("status")
        if old in c["statuses"] and c["statuses"].index(a.new_status) < c["statuses"].index(old):
            print(f"[spec-delta] FAIL 状态不得回退：{old} → {a.new_status}")
            return 1
        d["status"] = a.new_status
        d["updated"] = date.today().isoformat()
        errs = validate(d, c)
        if errs:
            for e in errs:
                print(f"[spec-delta] FAIL {e}")
            return 1
        fp.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[spec-delta] {d['id']} 状态 {old} → {a.new_status}")
        return 0
    if a.cmd == "archive":
        fp = Path(a.file)
        d = json.loads(fp.read_text(encoding="utf-8-sig"))
        errs = validate(d, c)
        if errs:
            for e in errs:
                print(f"[spec-delta] FAIL {e}")
            return 1
        if d.get("status") != "done":
            print(f"[spec-delta] FAIL 只能归档 done 的 delta（当前 {d.get('status')}）")
            return 1
        outdir = Path(a.dir) if a.dir else ROOT / c["archive_dir"]
        outdir.mkdir(parents=True, exist_ok=True)
        dst = outdir / f"{d['id']}.json"
        shutil.copyfile(fp, dst)
        review = outdir / f"{d['id']}-mission-review.md"
        lines = [f"# Mission 复盘 · {d['id']} {d['title']}", "",
                 f"- base: {d.get('base')}", f"- archived: {date.today().isoformat()}", "",
                 "## 变更", ""] + [f"- [{x.get('kind')}] {x.get('path')} — {x.get('summary')}" for x in d.get("changes", [])]
        lines += ["", "## Work Packages", ""] + [f"- {x.get('id')} {x.get('title')} — {x.get('status')}" for x in d.get("packages", [])]
        lines += ["", "## 复盘", "", "- 完成情况："]
        review.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"[spec-delta] 已归档 {dst}；复盘 {review}")
        return 0
    p.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())