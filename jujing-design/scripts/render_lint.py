#!/usr/bin/env python3
"""render_lint.py —— 渲染产物静态/渲染两面 lint（G8 · design v0.4.0 起）

用法：
  python render_lint.py <file.html | dir> [--level static|rendered] [--json] [--strict]
  python render_lint.py --selftest

规则（每条一个 R 码；未命中即零问题）：
  R01 缺 <!doctype html>                 R06 外链资源（离线单文件要求 0 外链）
  R02 <html> 缺 lang                     R07 原始色值绕过 token（:root 之外 / 内联 style）
  R03 缺 <title>                         R08 标题层级：首标题非 h1 或跳级
  R04 缺 viewport meta                   R10 rendered：1280 视口横向溢出（仅 Playwright 可用时）
  R05 <img> 缺 alt                       R11 rendered：控制台报错 / 未捕获异常（仅 Playwright 可用时）

分级：--level static 只跑静态规则；--level rendered 追加 Playwright 真渲染（不可用则降级 static 并打印 warning）。
默认只报告 exit 0；--strict 时有问题 exit 1。design_gate 的 render 块（可选）会以 static 规则拉红 E27。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

EXTERNAL = re.compile(r'(?:src|href)\s*=\s*["\'](?:https?:)?//', re.I)
CSS_URL = re.compile(r'url\(\s*["\']?(?:https?:)?//', re.I)
STYLE_BLOCK = re.compile(r'<style[^>]*>(.*?)</style>', re.I | re.S)
ROOT_BLOCK = re.compile(r':root\s*\{[^}]*\}', re.S)
RAW_COLOR = re.compile(r'#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)')


def lint_html(html: str) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    head = html.lstrip()[:200].lower()
    if not head.startswith("<!doctype html"):
        issues.append(("R01", "缺 <!doctype html>"))
    m = re.search(r'<html\b[^>]*>', html, re.I)
    if not m or not re.search(r'\blang\s*=', m.group(0), re.I):
        issues.append(("R02", "<html> 缺 lang 属性"))
    if not re.search(r'<title>\s*\S.*?</title>', html, re.I | re.S):
        issues.append(("R03", "缺非空 <title>"))
    if not re.search(r'<meta[^>]+name\s*=\s*["\']viewport["\']', html, re.I):
        issues.append(("R04", "缺 viewport meta"))
    imgs = re.findall(r'<img\b[^>]*>', html, re.I)
    bad_alt = [t for t in imgs if not re.search(r'\balt\s*=', t, re.I)]
    if bad_alt:
        issues.append(("R05", f"{len(bad_alt)} 个 <img> 缺 alt"))
    if EXTERNAL.search(html) or CSS_URL.search(html):
        issues.append(("R06", "存在外链资源（src/href/url 指向站外），离线单文件要求 0 外链"))
    css = "\n".join(STYLE_BLOCK.findall(html))
    css = ROOT_BLOCK.sub("", css)
    inline = re.findall(r'\bstyle\s*=\s*"([^"]*)"', html, re.I) + re.findall(r"\bstyle\s*=\s*'([^']*)'", html, re.I)
    raw = RAW_COLOR.findall(css + "\n" + "\n".join(inline))
    if raw:
        issues.append(("R07", f":root 之外有 {len(raw)} 处原始色值（{', '.join(raw[:4])}），应走 var(--token)"))
    hs = [int(x.group(1)) for x in re.finditer(r'<h([1-6])\b', html, re.I)]
    if hs:
        if hs[0] != 1:
            issues.append(("R08", f"首个标题是 h{hs[0]}，应为 h1"))
        for prev, cur in zip(hs, hs[1:]):
            if cur > prev + 1:
                issues.append(("R08", f"标题跳级 h{prev} → h{cur}"))
                break
    return issues


def lint_rendered(path: Path) -> tuple[list[tuple[str, str]], list[str]]:
    issues: list[tuple[str, str]] = []
    warns: list[str] = []
    try:
        from playwright.sync_api import sync_playwright  # type: ignore
    except Exception:
        return issues, ["rendered 不可用（未安装 playwright），已降级 static"]
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 720})
            errors: list[str] = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(path.resolve().as_uri(), wait_until="load", timeout=20000)
            overflow = page.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1")
            browser.close()
        if overflow:
            issues.append(("R10", "1280 宽视口出现横向溢出"))
        if errors:
            issues.append(("R11", f"页面异常 {len(errors)} 条：{errors[0][:80]}"))
    except Exception as exc:
        warns.append(f"rendered 启动失败已降级 static：{exc}")
    return issues, warns


def lint_file(path: Path, level: str = "static") -> tuple[list[tuple[str, str]], list[str]]:
    html = path.read_text(encoding="utf-8", errors="replace")
    issues = lint_html(html)
    warns: list[str] = []
    if level == "rendered":
        r_issues, r_warns = lint_rendered(path)
        issues.extend(r_issues)
        warns.extend(r_warns)
    return issues, warns


def _targets(raw: list[str]) -> list[Path]:
    out: list[Path] = []
    for item in raw:
        p = Path(item)
        if p.is_dir():
            out.extend(sorted(p.glob("*.html")))
        elif p.is_file():
            out.append(p)
    return out


def selftest() -> int:
    good = ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>样稿</title>'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<style>:root{--ink:#111111;--paper:#ffffff} body{color:var(--ink);background:var(--paper)}</style>'
            '</head><body><main><h1>一屏一结论</h1><section><h2>分节</h2><p>正文</p></section></main></body></html>')
    if lint_html(good):
        print("[selftest] FAIL 好样本不应报问题：", lint_html(good))
        return 1
    bad = [
        ("R01", good.replace("<!doctype html>", ""), "缺 doctype"),
        ("R02", good.replace(' lang="zh-CN"', ""), "缺 lang"),
        ("R03", good.replace("<title>样稿</title>", "<title></title>"), "空 title"),
        ("R04", good.replace('<meta name="viewport" content="width=device-width, initial-scale=1">', ""), "缺 viewport"),
        ("R05", good.replace("</main>", '<img src="a.png"></main>'), "img 缺 alt"),
        ("R06", good.replace("</head>", '<script src="https://cdn.example/x.js"></script></head>'), "外链脚本"),
        ("R07", good.replace("color:var(--ink)", "color:#ff0000"), "硬编码色值"),
        ("R08", good.replace("<h2>分节</h2>", "<h3>跳级</h3>"), "标题跳级"),
        ("R08", good.replace("<h1>一屏一结论</h1>", "<h2>无 h1</h2>").replace("<h2>分节</h2>", "<h2>分节</h2>"), "首标题非 h1"),
    ]
    failures = 0
    for code, html, name in bad:
        got = {c for c, _ in lint_html(html)}
        if code not in got:
            print(f"[selftest] FAIL 坏样本「{name}」应报 {code}，实际 {sorted(got) or '无'}")
            failures += 1
    if failures:
        return 1
    print(f"[selftest] PASS 好样本零问题；{len(bad)} 个坏样本全部按预期命中")
    return 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="聚鲸设计 渲染 lint")
    ap.add_argument("targets", nargs="*", help="HTML 文件或目录")
    ap.add_argument("--level", choices=["static", "rendered"], default="static")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true", help="有问题时 exit 1")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    files = _targets(args.targets)
    if not files:
        print("[render_lint] 没有找到 HTML 文件")
        return 2
    report = []
    total = 0
    for f in files:
        issues, warns = lint_file(f, args.level)
        total += len(issues)
        report.append({"file": str(f), "level": args.level, "issues": [{"code": c, "msg": m} for c, m in issues], "warnings": warns})
        if not args.json:
            print(f"[render_lint] {f.name}: {'OK' if not issues else str(len(issues)) + ' 个问题'}（level={args.level}）")
            for c, m in issues:
                print(f"  {c} {m}")
            for w in warns:
                print(f"  ! {w}")
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=1))
    return 1 if (args.strict and total) else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
