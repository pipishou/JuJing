#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""技能静态类型检查（G12，v2.7.0）：规范句/触发可见性/阈值引用/死引用。默认告警非门，--strict 时 ENGINE 错误非零。

用法：
  python scripts/skill_lint.py --skill <dir> [--strict] [--json]
  python scripts/skill_lint.py --selftest
判据：assets/params.json#skill_lint。
"""
from __future__ import annotations
import argparse, json, re, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent


def conf() -> dict:
    return json.loads((ROOT / "assets" / "params.json").read_text(encoding="utf-8"))["skill_lint"]


def _params() -> dict:
    return json.loads((ROOT / "assets" / "params.json").read_text(encoding="utf-8"))


def _frontmatter(text: str) -> dict:
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    out: dict = {}; key = None
    for ln in text[3:end].splitlines():
        if re.match(r"^\s+", ln) and key:
            out[key] = (out.get(key, "") + " " + ln.strip()).strip()
        elif ":" in ln:
            key, val = ln.split(":", 1); key = key.strip(); out[key] = val.strip().strip('"')
    return out


def _get(d: dict, dotted: str):
    cur = d
    for k in dotted.split("."):
        if not isinstance(cur, dict) or k not in cur:
            return None
        cur = cur[k]
    return cur


PATH_RE = re.compile(r"`([^`\s]+\.(?:py|md|json|jsonl|html|css|js|yml|yaml|txt))`")
SKIP_PREFIX = ("~", "http", "www.", "data/", "runs/", "docs/", "examples/self-", "out/", "03-skill")


def lint_skill(skill: Path, c: dict, params: dict) -> list[dict]:
    findings: list[dict] = []
    sk = skill / "SKILL.md"
    if not sk.is_file():
        return [{"code": "L00", "level": "ERROR", "msg": f"缺 SKILL.md: {sk}"}]
    text = sk.read_text(encoding="utf-8")
    fm = _frontmatter(text)
    desc = fm.get("description", "")
    # L01 描述长度（软上限，超过 warning）
    if len(desc) > c["desc_soft_chars"]:
        findings.append({"code": "L01", "level": "WARN", "msg": f"description {len(desc)} 字 > 软上限 {c['desc_soft_chars']}"})
    # L03 场景触发在 description 不可见
    for sc in c["scenarios"]:
        if sc not in desc:
            findings.append({"code": "L03", "level": "WARN", "msg": f"场景词「{sc}」未出现在 description（路由不可见）"})
    # L02 规范句缺检查载体（同一行有规范词但无脚本/文件引用）
    for i, ln in enumerate(text.splitlines(), 1):
        if any(w in ln for w in c["normative_words"]):
            if not any(tok in ln for tok in (".py", ".md", ".json", "scripts", "references", "assets", "gates", "门禁")):
                findings.append({"code": "L02", "level": "WARN", "msg": f"L{i} 规范句未指明检查载体: {ln.strip()[:60]}"})
    # L04 阈值引用可解析
    for ref in c["threshold_refs"]:
        val = _get(params, ref)
        if val is None:
            findings.append({"code": "L04", "level": "ERROR", "msg": f"threshold_refs 指向不存在的键: {ref}"})
    # L05 死引用
    for m in PATH_RE.finditer(text):
        tok = m.group(1)
        if tok.startswith(SKIP_PREFIX) or "<" in tok or "*" in tok or tok.startswith("jujing-"):
            continue
        if not (skill / tok).exists():
            findings.append({"code": "L05", "level": "WARN", "msg": f"SKILL.md 反引号路径不存在: {tok}"})
    return findings


def selftest() -> int:
    c = conf(); p = _params()
    with tempfile.TemporaryDirectory(prefix="jujing-lint-") as td:
        sk = Path(td)
        (sk / "SKILL.md").write_text("---\nname: t\ndescription: 立项 需求 质量门 排障 版本 自优化\n---\n# t\n必须执行。\n见 `references/no.md`\n", encoding="utf-8")
        f = lint_skill(sk, c, p)
        codes = {x["code"] for x in f}
        if "L02" not in codes or "L05" not in codes:
            print(f"[skill-lint] FAIL 应报 L02+L05，实得 {codes}"); return 1
        (sk / "SKILL.md").write_text("---\nname: t\ndescription: " + "x" * (c["desc_soft_chars"] + 5) + "\n---\n必须跑 scripts/a.py。\n", encoding="utf-8")
        f2 = lint_skill(sk, c, p)
        codes2 = {x["code"] for x in f2}
        if "L01" not in codes2 or "L02" in codes2:
            print(f"[skill-lint] FAIL 长描述/带载体规范句 判定异常 {codes2}"); return 1
    print("[skill-lint] selftest PASS 4 断言（规范句无载体/死引用/长描述/规范句带载体）")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="聚鲸技能静态检查（G12）")
    ap.add_argument("--skill", default=str(ROOT))
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    c = conf(); p = _params(); skill = Path(a.skill)
    f = lint_skill(skill, c, p)
    if a.json:
        print(json.dumps(f, ensure_ascii=False, indent=2))
    else:
        w = sum(1 for x in f if x["level"] == "WARN"); e = sum(1 for x in f if x["level"] == "ERROR")
        print(f"[skill-lint] {skill.name}: {e} ERROR / {w} WARN（观测非门）")
        for x in f[:12]:
            print(f"  {x['level']} {x['code']} {x['msg']}")
    err = any(x["level"] == "ERROR" for x in f)
    return 1 if (err or (a.strict and f)) else 0


if __name__ == "__main__":
    raise SystemExit(main())