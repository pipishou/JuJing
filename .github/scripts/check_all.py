#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_all.py —— 五个技能的仓库级自检

默认（门，非 0 即失败）：
  1. 三套门禁 selftest 全绿：design_gate / product_gate / test_gate
  2. 版本位一致：data/VERSION == frontmatter version == H1 的 vX.Y.Z == description 里的 vX.Y.Z
  3. 每个技能都有 SKILL.md 与 evals/test-prompts.json

--review（观测，恒 0）：
  打印各技能待复盘/到期数（调用各技能自带 review 脚本，缺脚本则跳过）

用法：python .github/scripts/check_all.py [--review]
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILLS = [
    "jujing-agent-workflow",
    "jujing-design",
    "jujing-junshi",
    "jujing-product",
    "jujing-test",
]
GATES = [
    ("jujing-design", "scripts/design_gate.py"),
    ("jujing-product", "scripts/product_gate.py"),
    ("jujing-test", "scripts/test_gate.py"),
]
REVIEWS = [
    ("jujing-design", "scripts/design_review.py"),
    ("jujing-product", "scripts/product_review.py"),
    ("jujing-junshi", "scripts/junshi_review.py"),
    ("jujing-test", "scripts/test_review.py"),
]

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

fail: list[str] = []


def frontmatter(text: str) -> dict:
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    fm, key = {}, None
    for line in text[3:end].splitlines():
        if re.match(r"^\s+", line) and key:
            fm[key] = (fm.get(key, "") + " " + line.strip()).strip()
            continue
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if m:
            key, fm[key] = m.group(1), m.group(2).strip()
    return fm


def check_versions(name: str) -> None:
    pkg = ROOT / name
    sk = pkg / "SKILL.md"
    ver_file = pkg / "data" / "VERSION"
    if not sk.exists():
        fail.append(f"{name}: SKILL.md 缺失")
        return
    if not ver_file.exists():
        fail.append(f"{name}: data/VERSION 缺失")
        return
    want = ver_file.read_text(encoding="utf-8").strip()
    text = sk.read_text(encoding="utf-8")
    fm = frontmatter(text)
    body = text.split("\n---", 1)[1] if "\n---" in text else text

    seen = {"data/VERSION": want}
    if fm.get("version"):
        seen["frontmatter"] = fm["version"].strip('"')
    h1 = next((l for l in body.splitlines() if l.startswith("# ")), "")
    m = re.search(r"v(\d+\.\d+(?:\.\d+)?)", h1)
    if m:
        seen["H1"] = m.group(1)
    m = re.search(r"v(\d+\.\d+(?:\.\d+)?)", fm.get("description", ""))
    if m:
        seen["description"] = m.group(1)
    if len(set(seen.values())) > 1:
        fail.append(f"{name}: 版本位不一致 " + "；".join(f"{k}={v}" for k, v in seen.items()))
    else:
        print(f"  {name:<24} v{want}  版本位 {len(seen)} 处一致")


def check_files(name: str) -> None:
    pkg = ROOT / name
    for rel in ("SKILL.md", "evals/test-prompts.json"):
        if not (pkg / rel).exists():
            fail.append(f"{name}: 缺 {rel}")
    ev = pkg / "evals" / "test-prompts.json"
    if ev.exists():
        try:
            data = json.loads(ev.read_text(encoding="utf-8"))
            tests = data.get("tests") or data.get("cases") or []
            if len(tests) < 4:
                fail.append(f"{name}: evals 只有 {len(tests)} 条（要求 ≥4）")
            elif not any(t.get("set") == "holdout" for t in tests):
                fail.append(f"{name}: evals 没有 holdout 集")
            else:
                print(f"  {name:<24} evals {len(tests)} 条（含 holdout）")
        except json.JSONDecodeError as e:
            fail.append(f"{name}: evals/test-prompts.json 不是合法 JSON（{e}）")


def run_gates() -> None:
    for pkg, script in GATES:
        p = ROOT / pkg / script
        if not p.exists():
            fail.append(f"{pkg}/{script} 缺失")
            continue
        r = subprocess.run([sys.executable, str(p), "--selftest"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        tail = (r.stdout or r.stderr).strip().splitlines()
        last = tail[-1] if tail else ""
        if r.returncode != 0 or "PASS" not in r.stdout:
            fail.append(f"{pkg}/{script} --selftest 未通过：{last}")
        else:
            print(f"  {pkg:<24} {script} --selftest PASS  {last}")


def review() -> None:
    print("\n== 复盘观测（--review，恒 exit 0）")
    for pkg, script in REVIEWS:
        p = ROOT / pkg / script
        if not p.exists():
            print(f"  {pkg:<24} 无 {script}，跳过")
            continue
        r = subprocess.run([sys.executable, str(p), "--due"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        out = ((r.stdout or "") + (r.stderr or "")).strip().replace("\n", " | ")
        print(f"  {pkg:<24} {out[:200]}")


def main() -> int:
    print("== 版本位")
    for n in SKILLS:
        check_versions(n)
    print("\n== 必备文件与测试集")
    for n in SKILLS:
        check_files(n)
    print("\n== 门禁 selftest")
    run_gates()

    if "--review" in sys.argv:
        review()
        return 0

    if fail:
        print("\n== 失败项")
        for f in fail:
            print("  FAIL", f)
        return 1
    print("\n全部检查通过（5 技能 / 3 门禁 / 版本位一致）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
