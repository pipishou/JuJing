#!/usr/bin/env python3
"""聚鲸测试飞轮：记忆账本的读取、复盘与棘轮检查。

三个账本（append-only，一行一条 JSON，不删改历史行）：
  data/wal.jsonl          判断与教训（date / clause / text / case）
  data/sessions.jsonl     每次任务回执（date / project / review_due / outcome / note）
  data/version-log.jsonl  版本棘轮（version / date / change / case，版本只升不降）

用法：
  python scripts/test_review.py             # 命中率与状态
  python scripts/test_review.py --due       # 到期未复盘
  python scripts/test_review.py --check     # 结构检查（门禁 E31–E33 同源调用）
  python scripts/test_review.py --today 2026-12-31

环境变量 JUJING_TEST_DATA 可指向另一份 data 目录（自测用）。
"""
from __future__ import annotations

import argparse
import json
import os
import re
from datetime import date
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
OUTCOMES = ("hit", "falsified", "unverified")
REQUIRED = {
    "wal.jsonl": ("date", "text"),
    "sessions.jsonl": ("date", "project", "review_due", "outcome"),
    "version-log.jsonl": ("version", "date", "change", "case"),
}
CODE = {"wal.jsonl": "E31", "sessions.jsonl": "E32", "version-log.jsonl": "E33"}


def memory_dir() -> Path:
    return Path(os.environ.get("JUJING_TEST_DATA") or (SKILL_ROOT / "data"))


def read_jsonl(path: Path) -> tuple[list[tuple[int, dict]], list[str]]:
    rows: list[tuple[int, dict]] = []
    errors: list[str] = []
    if not path.exists():
        return rows, [f"记忆账本缺失：{path}"]
    for no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"{path.name}:{no} 不是合法 JSON（{exc.msg}）")
            continue
        if not isinstance(row, dict):
            errors.append(f"{path.name}:{no} 不是对象")
            continue
        rows.append((no, row))
    return rows, errors


def parse_day(value: object) -> date | None:
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def version_key(value: str) -> tuple[int, ...]:
    return tuple(int(part) for part in re.findall(r"\d+", value)) or (0,)


def memory_errors(today: date | None = None) -> list[tuple[str, str]]:
    """结构 + 到期 + 棘轮。门禁和 --check 共用这一份实现。"""
    today = today or date.today()
    base = memory_dir()
    errors: list[tuple[str, str]] = []

    for name in REQUIRED:
        path = base / name
        if not path.exists():
            errors.append(("E31", f"记忆账本缺失：{path}"))
            continue
        rows, bad = read_jsonl(path)
        for item in bad:
            errors.append((CODE[name], item))
        for no, row in rows:
            missing = [key for key in REQUIRED[name] if key not in row]
            if missing:
                errors.append((CODE[name], f"{name}:{no} 缺字段 {missing}"))
                continue
            if name == "sessions.jsonl":
                due = parse_day(row.get("review_due"))
                outcome = row.get("outcome")
                if due is None:
                    errors.append(("E32", f"{name}:{no} review_due 不是日期：{row.get('review_due')!r}"))
                elif due <= today and outcome not in ("hit", "falsified") and not row.get("verified_at"):
                    errors.append(("E32", f"{name}:{no} 到期未复盘（due {due}，outcome={outcome!r}）"))
                elif outcome not in (None, "", *OUTCOMES):
                    errors.append(("E32", f"{name}:{no} outcome 非法：{outcome!r}"))
            if name == "wal.jsonl" and not str(row.get("text", "")).strip():
                errors.append(("E31", f"{name}:{no} text 为空"))

    version_file = base / "VERSION"
    rows, _ = read_jsonl(base / "version-log.jsonl")
    if version_file.exists():
        current = version_file.read_text(encoding="utf-8").strip()
        seen: list[str] = []
        for no, row in rows:
            version = str(row.get("version", "")).strip()
            if not version:
                continue
            if not str(row.get("case", "")).strip():
                errors.append(("E33", f"version-log.jsonl:{no} 版本 {version} 没写催生案例"))
            if version in seen:
                errors.append(("E33", f"version-log.jsonl:{no} 版本 {version} 重复登记"))
            seen.append(version)
        if seen and seen[-1] != current:
            errors.append(("E33", f"棘轮断档：最新登记 {seen[-1]} ≠ data/VERSION {current}"))
        for older, newer in zip(seen, seen[1:]):
            if version_key(newer) <= version_key(older):
                errors.append(("E33", f"棘轮倒退：{older} → {newer}（版本只升不降）"))
    return errors


def stats(today: date | None = None) -> dict:
    today = today or date.today()
    base = memory_dir()
    rows, _ = read_jsonl(base / "sessions.jsonl")
    counts = {key: 0 for key in ("hit", "falsified", "unverified", "pending")}
    due: list[tuple[date, int, dict]] = []
    for no, row in rows:
        outcome = row.get("outcome")
        if outcome in ("hit", "falsified"):
            counts[outcome] += 1
        elif outcome == "unverified":
            counts["unverified"] += 1
        else:
            counts["pending"] += 1
        day = parse_day(row.get("review_due"))
        if day and day <= today and outcome not in ("hit", "falsified") and not row.get("verified_at"):
            due.append((day, no, row))
    reviewed = counts["hit"] + counts["falsified"]
    rate = f"{counts['hit'] / reviewed:.2f}" if reviewed else "n/a"
    return {"counts": counts, "hit_rate": rate, "due": due, "sessions": len(rows)}


def main() -> int:
    parser = argparse.ArgumentParser(description="聚鲸测试记忆账本复盘")
    parser.add_argument("--due", action="store_true", help="只列到期未复盘")
    parser.add_argument("--check", action="store_true", help="只做结构检查")
    parser.add_argument("--today", help="以某天为今天（YYYY-MM-DD，自测用）")
    args = parser.parse_args()
    today = parse_day(args.today) if args.today else date.today()

    if args.check:
        errors = memory_errors(today)
        for code, msg in errors:
            print(f"[memory] FAIL {code} {msg}")
        if not errors:
            print("[memory] PASS 账本结构、到期复盘与棘轮一致")
        return 1 if errors else 0

    if args.due:
        result = stats(today)
        if not result["due"]:
            print("[due] 没有到期未复盘的会话")
            return 0
        for day, no, row in result["due"]:
            print(f"[due] sessions.jsonl:{no} {day} {row.get('project', '')} outcome={row.get('outcome')!r}")
        return 0

    result = stats(today)
    counts = result["counts"]
    print(f"[flywheel] 回执 {result['sessions']} 行 ｜ 命中 {counts['hit']} ｜ 证伪 {counts['falsified']} ｜ 未复盘 {counts['pending'] + counts['unverified']} ｜ 命中率 {result['hit_rate']}")
    if result["due"]:
        print(f"[flywheel] 到期未复盘 {len(result['due'])} 条：跑 --due 看明细")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
