#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""决策卡元数据校验（jujing-junshi v0.9.2 起，G2）。

检查拍板件 .junshi/decision-cards/*.md 内嵌的 fenced json decision-card-meta 块
（或独立 .json）是否带齐 machine-readable 字段（model / trigger / timestamp ...）。

用法：
  python scripts/decision_card_check.py <卡片.md|json> ...   # 显式文件
  python scripts/decision_card_check.py --dir .junshi/decision-cards
  python scripts/decision_card_check.py --selftest
退出码：0 全绿；1 有 FAIL；2 用法错。
"""
from __future__ import annotations

import argparse
import copy
import datetime as _dt
import json
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

TRIGGERS = ("grill", "phase3", "early-stop", "user-request", "review")
CONFIDENCES = ("HIGH", "MED", "LOW", "UNKNOWN")
VERDICTS = ("adopted", "rejected", "undecided")
SCHEMA_ID = "jujing-decision-card/1"
REQUIRED = ("schema", "id", "timestamp", "model", "trigger", "topic", "recommendation",
            "confidence", "decided_by", "options", "evidence")
_FENCE = re.compile(r"\x60\x60\x60[^\n]*decision-card-meta[^\n]*\n(.*?)\x60\x60\x60", re.S)


def _nonempty_str(v) -> bool:
    return isinstance(v, str) and bool(v.strip())


def validate(card) -> list[str]:
    errs: list[str] = []
    if not isinstance(card, dict):
        return ["元数据不是 JSON 对象"]
    for k in REQUIRED:
        if k not in card:
            errs.append("缺字段 " + k)
    if "schema" in card and card.get("schema") != SCHEMA_ID:
        errs.append("schema 必须为 " + SCHEMA_ID)
    for k in ("id", "model", "topic", "recommendation", "decided_by"):
        if k in card and not _nonempty_str(card.get(k)):
            errs.append(k + " 必须是非空字符串")
    ts = card.get("timestamp")
    if "timestamp" in card:
        ok = False
        if isinstance(ts, str) and ts.strip():
            try:
                dt = _dt.datetime.fromisoformat(ts.strip().replace("Z", "+00:00"))
                ok = dt.tzinfo is not None
            except ValueError:
                ok = False
        if not ok:
            errs.append("timestamp 必须是带时区的 ISO 8601 时间（如 2026-12-29T12:10:00+08:00）")
    if "trigger" in card and card.get("trigger") not in TRIGGERS:
        errs.append("trigger 必须属于 " + "/".join(TRIGGERS))
    if "confidence" in card and card.get("confidence") not in CONFIDENCES:
        errs.append("confidence 必须属于 " + "/".join(CONFIDENCES))
    if "options" in card:
        opts = card.get("options")
        if not isinstance(opts, list) or not opts:
            errs.append("options 必须是非空数组")
        else:
            seen = set()
            for i, o in enumerate(opts):
                if not isinstance(o, dict):
                    errs.append(f"options[{i}] 不是对象")
                    continue
                for k in ("id", "title"):
                    if not _nonempty_str(o.get(k)):
                        errs.append(f"options[{i}].{k} 必须是非空字符串")
                if o.get("verdict") not in VERDICTS:
                    errs.append(f"options[{i}].verdict 必须属于 " + "/".join(VERDICTS))
                oid = o.get("id")
                if isinstance(oid, str) and oid.strip():
                    if oid in seen:
                        errs.append("options id 重复: " + oid)
                    seen.add(oid)
    if "evidence" in card:
        ev = card.get("evidence")
        if not isinstance(ev, list) or not ev:
            errs.append("evidence 必须是非空数组")
        else:
            for i, e in enumerate(ev):
                if isinstance(e, str):
                    if not e.strip():
                        errs.append(f"evidence[{i}] 为空字符串")
                elif isinstance(e, dict):
                    if not any((_nonempty_str(v) if isinstance(v, str) else v not in (None, "", [], {})) for v in e.values()):
                        errs.append(f"evidence[{i}] 对象无任何非空字段")
                else:
                    errs.append(f"evidence[{i}] 必须是字符串或对象")
    return errs


def extract_from_markdown(text: str):
    m = _FENCE.search(text)
    if not m:
        return None, "缺少 decision-card-meta 元数据块（fenced json decision-card-meta）"
    try:
        return json.loads(m.group(1)), None
    except Exception as ex:
        return None, "decision-card-meta 不是合法 JSON: " + str(ex)[:120]


def check_file(path: Path) -> list[str]:
    suffix = path.suffix.lower()
    try:
        raw = path.read_text(encoding="utf-8-sig")
    except Exception as ex:
        return ["读取失败: " + str(ex)[:120]]
    if suffix == ".json":
        try:
            card = json.loads(raw)
        except Exception as ex:
            return ["JSON 解析失败: " + str(ex)[:120]]
    else:
        card, err = extract_from_markdown(raw)
        if err:
            return [err]
    return validate(card)


GOOD = {
    "schema": SCHEMA_ID, "id": "DC-20261229-demo", "timestamp": "2026-12-29T12:10:00+08:00",
    "model": "deepseek-v3", "trigger": "phase3", "topic": "示例", "recommendation": "选 A",
    "confidence": "MED", "decided_by": "用户",
    "options": [{"id": "A", "title": "方案 A", "verdict": "adopted"},
                {"id": "B", "title": "方案 B", "verdict": "rejected"}],
    "evidence": ["E1 https://example.com/x"],
}


def _mut(**kw):
    c = copy.deepcopy(GOOD)
    c.update(kw)
    return c


def selftest() -> int:
    bad = {
        "缺 model": {k: v for k, v in GOOD.items() if k != "model"},
        "缺 trigger": {k: v for k, v in GOOD.items() if k != "trigger"},
        "缺 timestamp": {k: v for k, v in GOOD.items() if k != "timestamp"},
        "timestamp 无时区": _mut(timestamp="2026-12-29T12:10:00"),
        "timestamp 非 ISO": _mut(timestamp="2026-12-29 12:10"),
        "trigger 非法": _mut(trigger="auto"),
        "confidence 非法": _mut(confidence="high"),
        "options 空": _mut(options=[]),
        "options id 重复": _mut(options=[{"id": "A", "title": "x", "verdict": "adopted"},
                                         {"id": "A", "title": "y", "verdict": "rejected"}]),
        "verdict 非法": _mut(options=[{"id": "A", "title": "x", "verdict": "maybe"}]),
        "evidence 空": _mut(evidence=[]),
        "schema 错": _mut(schema="other/1"),
        "model 空串": _mut(model="  "),
    }
    failed = 0
    if validate(GOOD):
        failed += 1
        print("[selftest] FAIL 好样本: " + "; ".join(validate(GOOD)))
    for name, card in bad.items():
        if not validate(card):
            failed += 1
            print("[selftest] FAIL 坏样本未变红: " + name)
    fence = "\x60\x60\x60"
    md_good = "# 决策简报\n\n" + fence + "json decision-card-meta\n" + json.dumps(GOOD, ensure_ascii=False) + "\n" + fence + "\n"
    c, err = extract_from_markdown(md_good)
    if err or validate(c):
        failed += 1
        print("[selftest] FAIL md 好样本: " + str(err))
    c, err = extract_from_markdown("# 决策简报\n无元数据\n")
    if not err:
        failed += 1
        print("[selftest] FAIL md 缺块未报错")
    c, err = extract_from_markdown(fence + "json decision-card-meta\n{bad json\n" + fence + "\n")
    if not err:
        failed += 1
        print("[selftest] FAIL md 坏 JSON 未报错")
    total = len(bad) + 3
    if failed:
        print(f"[selftest] FAIL {failed}/{total}")
        return 1
    print(f"[selftest] PASS 好样本 1 全绿；{len(bad)} 个字段坏样本 + 3 个 md 提取样本全部按预期变红")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="聚鲸军师决策卡元数据校验")
    ap.add_argument("paths", nargs="*", help="决策卡 .md 或 .json 文件")
    ap.add_argument("--dir", default="", help="目录：检查其下全部 .md 中含 decision-card-meta 的文件")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    files = [Path(p) for p in args.paths]
    if args.dir:
        d = Path(args.dir)
        if not d.is_dir():
            print(f"[decision-card] FAIL 目录不存在: {d}")
            return 1
        files += sorted(d.glob("*.md"))
    if not files:
        print("用法：decision_card_check.py <卡片.md|json> ... | --dir <目录> | --selftest")
        return 2
    bad = 0
    checked = 0
    for f in files:
        if not f.exists():
            print(f"[decision-card] FAIL 文件不存在: {f}")
            bad += 1
            continue
        if args.dir and not args.paths and f.suffix.lower() == ".md":
            if "decision-card-meta" not in f.read_text(encoding="utf-8-sig", errors="replace"):
                continue
        checked += 1
        errs = check_file(f)
        if errs:
            bad += 1
            print(f"[decision-card] FAIL {f}")
            for e in errs:
                print("  - " + e)
        else:
            print(f"[decision-card] OK {f}")
    if checked == 0:
        print("[decision-card] FAIL 未找到任何决策卡")
        return 1
    print(f"[decision-card] 共 {checked} 张，{checked - bad} 张通过，{bad} 张失败")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
