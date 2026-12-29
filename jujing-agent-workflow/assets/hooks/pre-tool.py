#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PreToolUse 强制钩子（G5，v2.7.0）：拦危险 shell 命令；四档 shadow(默认观测)<warn<ask<enforce。

接入（任一支持 stdin JSON 的 PreToolUse 机制；未确认宿主协议前先保持 shadow）：
  echo '{"tool_name":"pwsh","tool_input":{"command":"rm -rf /"}}' | python assets/hooks/pre-tool.py
  JUJING_HOOK_LEVEL=enforce python assets/hooks/pre-tool.py   # 升级后真正 deny
每次 shadow/warn 命中写 data/hook-log.jsonl（含 fix 建议），用于按 params#enforcement.promote_criteria 评估后再升档。
判据：assets/params.json#enforcement。
"""
from __future__ import annotations
import json, os, sys
from datetime import datetime
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]


def conf() -> dict:
    return json.loads((ROOT / "assets" / "params.json").read_text(encoding="utf-8"))["enforcement"]


def _input_of(payload: dict):
    name = payload.get("tool_name") or payload.get("toolName") or payload.get("name") or ""
    inp = payload.get("tool_input", payload.get("toolInput", payload.get("input", payload.get("arguments", {}))))
    if isinstance(inp, str):
        try:
            inp = json.loads(inp)
        except json.JSONDecodeError:
            inp = {"command": inp}
    return str(name), inp if isinstance(inp, dict) else {}


def evaluate(payload: dict, c: dict, level: str | None = None) -> dict:
    name, inp = _input_of(payload)
    lvl = level or os.environ.get("JUJING_HOOK_LEVEL") or c.get("default_level", "shadow")
    if lvl not in c.get("levels", []):
        lvl = c.get("default_level", "shadow")
    cmd = " ".join(str(v) for v in (inp.get("command"), inp.get("cmd")) if v)
    low = cmd.lower()
    hit = next((p for p in c.get("deny_patterns", []) if p.lower() in low), None)
    if not hit:
        return {"decision": "allow", "reason": "", "hit": None, "level": lvl, "tool": name}
    rule = next((r for r in c.get("rules", []) if r.get("mechanism") == "hook"), {})
    fix = rule.get("fix") or "改在隔离目录执行或请用户确认"
    reason = f"命中危险命令模式 {hit!r}（{rule.get('id', 'ENF-02')}）；{fix}"
    if lvl == "shadow":
        decision = "allow"
    elif lvl == "warn":
        decision = "allow"
    elif lvl == "ask":
        decision = "ask"
    else:
        decision = "deny"
    return {"decision": decision, "reason": reason, "hit": hit, "level": lvl, "tool": name}


def _log(res: dict, c: dict) -> None:
    try:
        p = ROOT / "data" / "hook-log.jsonl"
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"ts": datetime.now().isoformat(timespec="seconds"), **res}, ensure_ascii=False) + "\n")
    except OSError:
        pass


def selftest() -> int:
    c = conf()
    payload = {"tool_name": "pwsh", "tool_input": {"command": "git push --force origin main"}}
    fails = []
    r = evaluate(payload, c, "shadow")
    if r["decision"] != "allow" or not r["hit"]: fails.append("shadow 应放行但记录命中")
    r = evaluate(payload, c, "ask")
    if r["decision"] != "ask": fails.append("ask 档应返回 ask")
    r = evaluate(payload, c, "enforce")
    if r["decision"] != "deny": fails.append("enforce 档应返回 deny")
    if "git push --force" not in r["reason"]: fails.append("reason 应含命中模式与 fix")
    r = evaluate({"tool_name": "pwsh", "tool_input": {"command": "ls -la"}}, c, "enforce")
    if r["decision"] != "allow": fails.append("正常命令应放行")
    if fails:
        for f in fails: print("[hook] FAIL " + f)
        return 1
    print("[hook] selftest PASS 5 断言（shadow 放行记录/ask 询问/enforce 拒绝/含 fix/正常放行）")
    return 0


def main() -> int:
    if "--selftest" in sys.argv:
        return selftest()
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw or "{}")
    except json.JSONDecodeError:
        print("[hook] 输入不是 JSON，按 allow 处理", file=sys.stderr)
        return 0
    c = conf()
    res = evaluate(payload, c)
    if res["hit"]:
        _log(res, c)
        print(f"[hook:{res['level']}] {res['reason']}", file=sys.stderr)
    out = {}
    if res["decision"] in ("ask", "deny"):
        out = {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": res["decision"],
                                      "permissionDecisionReason": res["reason"]}}
    if out:
        print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())