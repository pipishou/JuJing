#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""会话上下文指标（G4/G6，v2.7.0）：从 DSH v4 会话日志统计轮次/工具/重读/压缩，追加到 data/metrics.jsonl。

用法：
  python scripts/session_metrics.py <session.v4.jsonl.zstd|.jsonl> [--out data/metrics.jsonl]
  python scripts/session_metrics.py --selftest
判据：assets/params.json#context_discipline（观测线，不设硬上限）。
"""
from __future__ import annotations
import argparse, collections, io, json, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent


def conf() -> dict:
    return json.loads((ROOT / "assets" / "params.json").read_text(encoding="utf-8"))["context_discipline"]


def _lines(path: Path):
    if path.suffix in (".zstd", ".zst"):
        try:
            import zstandard as zstd
        except ImportError as exc:  # pragma: no cover
            raise SystemExit("需要 zstandard 解 .zstd 会话日志；或传已解压的 .jsonl") from exc
        d = zstd.ZstdDecompressor()
        with open(path, "rb") as fh:
            with d.stream_reader(fh) as r:
                yield from io.TextIOWrapper(r, encoding="utf-8", errors="replace")
    else:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            yield from fh


def _text_of(content) -> str:
    if isinstance(content, str):
        return content
    parts: list[str] = []
    if isinstance(content, list):
        for c in content:
            if isinstance(c, dict) and c.get("type") == "text":
                parts.append(str(c.get("text") or ""))
    return "\n".join(parts)


def _is_injected(text: str) -> bool:
    return ("<system-reminder>" in text or "<available_skills>" in text
            or "This is an automatically generated checkpoint" in text)


def collect(path: Path) -> dict:
    counts = collections.Counter()
    tools = collections.Counter()
    file_reads = collections.Counter()
    user_turns = 0
    for line in _lines(path):
        line = line.strip()
        if not line:
            continue
        try:
            o = json.loads(line)
        except json.JSONDecodeError:
            continue
        ty = o.get("type") or o.get("kind") or ""
        counts[ty] += 1
        data = o.get("data") if isinstance(o.get("data"), dict) else {}
        if ty == "user/message":
            txt = _text_of(data.get("content"))
            if not _is_injected(txt):
                user_turns += 1
        elif ty == "tool/call":
            name = str(data.get("name") or "?")
            tools[name] += 1
            args = data.get("arguments")
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except json.JSONDecodeError:
                    args = {}
            if isinstance(args, dict):
                fp = args.get("file_path") or args.get("path")
                if isinstance(fp, str) and fp:
                    file_reads[fp] += 1
    repeated = sum(n - 1 for n in file_reads.values() if n > 1)
    return {
        "file": str(path),
        "events": sum(counts.values()),
        "user_turns": user_turns,
        "assistant_messages": counts.get("assistant/message", 0),
        "tool_calls": counts.get("tool/call", 0),
        "compactions": counts.get("compaction/summary", 0),
        "distinct_files": len(file_reads),
        "repeated_file_reads": repeated,
        "top_tools": tools.most_common(8),
    }


def selftest() -> int:
    with tempfile.TemporaryDirectory(prefix="jujing-metrics-") as td:
        p = Path(td) / "s.jsonl"
        rows = [
            {"type": "user/message", "data": {"content": [{"type": "text", "text": "真实请求"}]}},
            {"type": "user/message", "data": {"content": [{"type": "text", "text": "<system-reminder>注入</system-reminder>"}]}},
            {"type": "tool/call", "data": {"name": "read", "arguments": {"file_path": "a.md"}}},
            {"type": "tool/call", "data": {"name": "read", "arguments": json.dumps({"file_path": "a.md"})}},
            {"type": "tool/call", "data": {"name": "pwsh", "arguments": "{}"}},
            {"type": "assistant/message", "data": {}},
            {"type": "compaction/summary", "data": {}},
        ]
        p.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
        m = collect(p)
        checks = [
            ("注入的 user/message 不计轮次", m["user_turns"] == 1),
            ("工具调用计数", m["tool_calls"] == 3),
            ("重复读同一文件计数", m["distinct_files"] == 1 and m["repeated_file_reads"] == 1),
            ("压缩次数", m["compactions"] == 1),
        ]
        bad = [n for n, ok in checks if not ok]
        for b in bad:
            print(f"[metrics] FAIL {b}")
        if bad:
            return 1
        print("[metrics] selftest PASS 4 项断言（注入不计/工具计数/重复读/压缩）")
        return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="会话上下文指标（G4/G6）")
    ap.add_argument("session", nargs="?")
    ap.add_argument("--out", help="追加写 JSONL（缺省 data/metrics.jsonl）")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.session:
        ap.error("需要会话日志路径或 --selftest")
    m = collect(Path(a.session))
    from datetime import datetime
    m["at"] = datetime.now().isoformat(timespec="seconds")
    out = Path(a.out) if a.out else ROOT / conf()["session_metrics"]
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(m, ensure_ascii=False) + "\n")
    print(json.dumps(m, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())