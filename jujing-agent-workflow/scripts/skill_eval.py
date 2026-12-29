#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""技能编辑留出门（G11，v2.7.0）：编辑后拿留出集（holdout）严格提升才接受；本轮改动数有上限；被拒记入缓冲。

用法：
  python scripts/skill_eval.py record --skill <dir> --round 1 --split dev|holdout --scores scores.jsonl
  python scripts/skill_eval.py decide --skill <dir> --round 1 --edits N
  python scripts/skill_eval.py --selftest
判据：assets/params.json#skill_edit_gate（strict_improve_holdout）。
仅记账与判定，不自动回滚技能文件（回滚由人工保留副本完成）。
"""
from __future__ import annotations
import argparse, hashlib, json, sys, tempfile
from datetime import datetime
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent


def conf() -> dict:
    return json.loads((ROOT / "assets" / "params.json").read_text(encoding="utf-8"))["skill_edit_gate"]


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _skill_fingerprint(skill: Path) -> str:
    h = hashlib.md5()
    for f in (skill / "SKILL.md", skill / "data" / "VERSION"):
        if f.is_file():
            h.update(f.read_bytes())
    return h.hexdigest()[:12]


def _read_scores(path: Path) -> list[float]:
    out: list[float] = []
    for ln in path.read_text(encoding="utf-8-sig").splitlines():
        if not ln.strip():
            continue
        row = json.loads(ln)
        out.append(float(row["score"] if isinstance(row, dict) else row))
    return out


def _rows(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    rows = []
    for ln in path.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            try:
                rows.append(json.loads(ln))
            except json.JSONDecodeError:
                pass
    return rows


def record(skill: Path, rnd: int, split: str, scores_path: Path, c: dict) -> dict:
    scores = _read_scores(scores_path)
    if not scores:
        raise SystemExit("scores 为空")
    mean = sum(scores) / len(scores)
    if any(s < c["score_min"] or s > c["score_max"] for s in scores):
        raise SystemExit(f"分数越界（应在 {c['score_min']}..{c['score_max']}）")
    row = {"ts": _now(), "round": rnd, "split": split, "fingerprint": _skill_fingerprint(skill),
           "n": len(scores), "mean": round(mean, 4), "scores": scores}
    p = skill / c["runs"]
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row


def _best_path(skill: Path, c: dict) -> Path:
    return skill / c["best_dir"] / "state.json"


def decide(skill: Path, rnd: int, edits: int, c: dict) -> tuple[bool, str, dict]:
    runs = _rows(skill / c["runs"])
    hold = [r for r in runs if r.get("split") == "holdout"]
    cur = next((r for r in reversed(hold) if r.get("round") == rnd), None)
    if cur is None:
        return False, "缺本轮 holdout 分（先 record --split holdout）", {}
    bp = _best_path(skill, c)
    best = json.loads(bp.read_text(encoding="utf-8")) if bp.is_file() else None
    base = best.get("holdout") if best else None
    if base is None:
        prior = [r for r in hold if r.get("round", 0) < rnd]
        base = prior[-1].get("mean") if prior else None
    cand = cur.get("mean")
    if edits > c["max_edits_per_round"]:
        return False, f"本轮编辑数 {edits} 超过上限 {c['max_edits_per_round']}", {"base": base, "cand": cand}
    if base is None:
        return True, f"首条基线（无历史 holdout）；cand={cand}", {"base": None, "cand": cand}
    if cand is None or not (float(cand) > float(base)):
        return False, f"holdout 未严格提升：cand={cand} <= base={base}", {"base": base, "cand": cand}
    return True, f"holdout 严格提升：{base} -> {cand}", {"base": base, "cand": cand}


def _decide_and_log(skill: Path, rnd: int, edits: int, c: dict, log: bool = True) -> tuple[bool, str]:
    ok, why, nums = decide(skill, rnd, edits, c)
    if log:
        if ok:
            bp = _best_path(skill, c); bp.parent.mkdir(parents=True, exist_ok=True)
            bp.write_text(json.dumps({"round": rnd, "holdout": nums.get("cand"), "updated": _now()}, ensure_ascii=False), encoding="utf-8")
        else:
            rp = skill / c["rejected_buffer"]; rp.parent.mkdir(parents=True, exist_ok=True)
            with open(rp, "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"ts": _now(), "round": rnd, "edits": edits, "reason": why, **nums}, ensure_ascii=False) + "\n")
    return ok, why


def selftest() -> int:
    c = conf()
    fails: list[str] = []
    with tempfile.TemporaryDirectory(prefix="jujing-skilleval-") as td:
        sk = Path(td); (sk / "data").mkdir()
        (sk / "SKILL.md").write_text("x", encoding="utf-8"); (sk / "data" / "VERSION").write_text("9.9.9", encoding="utf-8")
        def sc(vals):
            p = sk / "s.jsonl"; p.write_text("\n".join(json.dumps({"score": v}) for v in vals), encoding="utf-8"); return p
        record(sk, 1, "holdout", sc([6, 6]), c)
        ok, why = _decide_and_log(sk, 1, 1, c)
        if not ok: fails.append("首条基线应接受: " + why)
        record(sk, 2, "holdout", sc([6, 6]), c)
        ok, why = _decide_and_log(sk, 2, 1, c)
        if ok: fails.append("持分不应接受")
        record(sk, 3, "holdout", sc([7, 7]), c)
        ok, why = _decide_and_log(sk, 3, c["max_edits_per_round"] + 1, c)
        if ok: fails.append("超编辑数不应接受")
        ok, why = _decide_and_log(sk, 3, 2, c)
        if not ok: fails.append("严格提升且编辑数合规应接受: " + why)
        rej = _rows(sk / c["rejected_buffer"])
        if len(rej) != 2: fails.append(f"被拒缓冲应 2 条，实 {len(rej)}")
    if fails:
        for f in fails: print("[skill-eval] FAIL " + f)
        return 1
    print("[skill-eval] selftest PASS 5 断言（首基线/持分拒/超编辑拒/严格提升收/被拒缓冲）")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="技能编辑留出门（G11）")
    ap.add_argument("cmd", nargs="?", choices=["record", "decide"])
    ap.add_argument("--skill", default=str(ROOT))
    ap.add_argument("--round", type=int, default=1)
    ap.add_argument("--split", choices=["dev", "holdout"], default="holdout")
    ap.add_argument("--scores")
    ap.add_argument("--edits", type=int, default=0)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.cmd:
        ap.error("需要 record|decide 或 --selftest")
    c = conf(); skill = Path(a.skill)
    if a.cmd == "record":
        if not a.scores: ap.error("record 需要 --scores")
        row = record(skill, a.round, a.split, Path(a.scores), c)
        print(json.dumps(row, ensure_ascii=False))
        return 0
    ok, why = _decide_and_log(skill, a.round, a.edits, c)
    print(f"[skill-eval] {'ACCEPT' if ok else 'REJECT'} {why}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())