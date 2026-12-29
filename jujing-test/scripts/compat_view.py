#!/usr/bin/env python3
"""兼容视图：把本技能的 run.json（判定源）派生为下游工具吃的五态视图 run.pms.json。

run.json 永远是唯一判定源；本脚本只读它，不改它，也不放宽门禁。
下游（如 pms-blackbox-qa）的既有脚本若只认 items→cases、状态大写五态，用本视图喂它：
  python scripts/compat_view.py <run 目录或 run.json> [-o 输出.json]

映射（v0.2.0）：
  pass→Pass  fail→Fail  partial→Partial  blocked→Blocked  not_run→NotRun  flaky→Partial（并标 flaky=true）
  归属对象形 {type, evidence} 与字符串形统一成字符串，依据放 attribution_evidence。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

STATUS_MAP = {"pass": "Pass", "fail": "Fail", "partial": "Partial", "blocked": "Blocked",
              "not_run": "NotRun", "flaky": "Partial"}


def attribution_of(item: dict) -> tuple[str, str]:
    attr = item.get("attribution")
    if isinstance(attr, dict):
        return str(attr.get("type", "unknown")), str(attr.get("evidence", ""))
    return str(attr or "unknown"), str(item.get("attribution_evidence", ""))


def to_compat(run: dict) -> dict:
    cases = []
    for item in run.get("items") or []:
        if not isinstance(item, dict):
            continue
        attr, attr_evidence = attribution_of(item)
        status = item.get("status")
        case = {
            "id": item.get("id"),
            "title": item.get("title"),
            "requirement": item.get("requirement") or item.get("req") or None,
            "role": item.get("role"),
            "status": STATUS_MAP.get(status, "NotRun"),
            "raw_status": status,
            "flaky": status == "flaky",
            "severity": item.get("severity"),
            "attribution": attr,
            "attribution_evidence": attr_evidence,
            "evidence": item.get("evidence") or [],
            "defect": item.get("defect"),
        }
        for key in ("block_reason", "partial_reason", "note"):
            if item.get(key):
                case[key] = item.get(key)
        cases.append(case)
    release = run.get("release") or {}
    return {
        "source": "run.json",
        "run_id": run.get("id"),
        "build": (run.get("object") or {}).get("build"),
        "cases": cases,
        "counts": {k: sum(1 for c in cases if c["status"] == k) for k in ("Pass", "Fail", "Partial", "Blocked", "NotRun")},
        "release": {"verdict": release.get("verdict"), "reason": release.get("reason"), "owner": release.get("owner")},
        "_note": "本文件为派生兼容视图，数字以 run.json 为准；不要手改",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="run.json → 下游五态兼容视图")
    parser.add_argument("source", help="run 目录或 run.json 路径")
    parser.add_argument("-o", "--output", help="输出路径（默认写到同目录 run.pms.json）")
    args = parser.parse_args()
    src = Path(args.source)
    run_path = src / "run.json" if src.is_dir() else src
    run = json.loads(run_path.read_text(encoding="utf-8"))
    out = Path(args.output) if args.output else run_path.parent / "run.pms.json"
    out.write_text(json.dumps(to_compat(run), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[compat] wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())