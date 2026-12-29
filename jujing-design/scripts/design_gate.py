#!/usr/bin/env python3
"""聚鲸设计 门禁：检查 design.json、产物与记忆账本。

用法：
  python scripts/design_gate.py <项目目录>
  python scripts/design_gate.py --selftest
退出码：0 全绿；1 有错误。
错误码：E01 不可解析｜E02 缺字段/状态无效｜E03 风格不在库｜E04 场景路由不符｜E05 来源未钉｜
E06 判据缺必做｜E07 判据通过无证据｜E08 门通过但产物缺失｜E09 未知项无默认值｜E10 tokens 缺组｜
E11 载体不支持｜E12 版本不一致（含正文版本节）｜E13 主辅风格冲突｜E14 JHC 缺字段｜E15 演示数据未说明｜
E31 记忆账本缺失/不可解析｜E32 到期未复盘｜E26 D-17 视觉禁令｜E33 棘轮断档/倒退/无催生案例｜E34 架构图/图册合规（viz 块）
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CATALOG = {
    "文档": ("01a", ["05a"]),
    "幻灯片": ("01a", ["02", "05a"]),
    "网页": ("11", ["10", "07", "09"]),
    "封面/海报": ("16", ["06", "04"]),
    "消息": ("03", ["12", "15"]),
    "图表": ("20", ["21", "24", "08", "18", "23"]),
    "表单/交互": ("25", ["28", "26", "27", "14", "30"]),
    "状态/空态": ("34", ["32", "36", "08"]),
}
KNOWN = {"01", "01a", "05", "05a", "05b", "02", "03", "04", "06", "07", "08", "09", "10", "11", "12", "13", "14",
         "15", "16", "17", "18", "19", "20", "21", "22", "23", "24", "25", "26", "27", "28", "29", "30", "31",
         "32", "33", "34", "35", "36", "37"}
REQUIRED = ["slug", "date", "mode", "scene", "carrier", "audience", "one_sentence", "style", "tokens",
            "gates", "criteria", "unknowns", "version"]
GATES = ["G-D0", "G-D1", "G-D2", "G-D3"]
MUST = ["D-01", "D-02", "D-04", "D-06", "D-07", "D-08", "D-09", "D-10"]
CARRIERS = ["html", "md", "pptx", "docx", "png", "pdf"]
TOKEN_GROUPS = ["fonts", "type_scale", "colors", "space"]
JHC_KEYS = ["id", "from", "to", "goal", "acceptance", "scope", "not_doing", "basis", "assumptions",
            "open_questions", "artifacts", "gate", "next"]
STATUS = {"pass", "fail", "na"}
VIZ_VIEWPOINTS = {"VP-01", "VP-02", "VP-03", "VP-04", "VP-05", "VP-06", "VP-07", "VP-08", "VP-09", "VP-10", "VP-11", "VP-12"}
VIZ_LAYERS = {"logical", "deployment", "security", "capability", "process", "data", "overview"}
VIZ_TYPES = {"context", "container", "component", "deployment", "zone", "swimlane", "matrix", "capability-map", "roadmap", "dataflow", "knowledge", "overview"}


def _vtuple(version: str) -> tuple:
    parts = []
    for piece in str(version).strip().split("."):
        digits = "".join(ch for ch in piece if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts)


def _data_dir(project: Path) -> Path:
    env = os.environ.get("JUJING_DESIGN_DATA")
    if env:
        return Path(env)
    local = project / "data"
    if (local / "VERSION").exists():
        return local
    return ROOT / "data"


def _rows(path: Path) -> list:
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            rows.append(None)
    return rows


def memory_errors(project: Path) -> list[str]:
    errors: list[str] = []
    data = _data_dir(project)
    for name in ("VERSION", "wal.jsonl", "sessions.jsonl", "version-log.jsonl"):
        if not (data / name).exists():
            errors.append(f"E31 记忆账本缺失 {data / name}")
    if errors:
        return errors
    for name in ("wal.jsonl", "sessions.jsonl", "version-log.jsonl"):
        if any(row is None for row in _rows(data / name)):
            errors.append(f"E31 {name} 有不可解析行")
    today = date.today().isoformat()
    for row in _rows(data / "sessions.jsonl"):
        if row and not row.get("outcome") and str(row.get("review_due", "")) < today:
            errors.append(f"E32 到期未复盘 {row.get('review_due')} {row.get('project')}")
    rows = [r for r in _rows(data / "version-log.jsonl") if r]
    if not rows:
        errors.append("E33 版本账本没有记录")
        return errors
    latest = rows[-1].get("version")
    if latest != (data / "VERSION").read_text(encoding="utf-8").strip():
        errors.append("E33 VERSION 与版本账本最新行不一致")
    if any(_vtuple(r.get("version")) > _vtuple(latest) for r in rows):
        errors.append("E33 版本棘轮倒退：历史行高于最新行")
    if not rows[-1].get("case"):
        errors.append("E33 最新版本行没有催生案例")
    return errors


def _luminance(hex_color: str) -> float:
    value = str(hex_color).strip().lstrip("#")
    if len(value) == 3:
        value = "".join(ch * 2 for ch in value)
    if len(value) != 6:
        raise ValueError(f"不是颜色：{hex_color!r}")
    channels = []
    for i in (0, 2, 4):
        c = int(value[i:i + 2], 16) / 255
        channels.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    r, g, b = channels
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(fg: str, bg: str) -> float:
    a, b = sorted((_luminance(fg), _luminance(bg)), reverse=True)
    return (a + 0.05) / (b + 0.05)


CARRIER_KEYS = {"html": ["viewport", "max_width"], "md": ["max_width"], "pptx": ["slide_size"],
                "docx": ["page_size"], "png": ["size"], "pdf": ["page_size"]}
ENTRY_KEYS = ["id", "name", "fonts", "colors", "checked_at"]


def check(project: Path) -> list[str]:
    errors: list[str] = []
    target = project / "design.json"
    if not target.exists():
        return [f"E01 找不到 {target}"]
    try:
        doc = json.loads(target.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        return [f"E01 design.json 不可解析：{exc}"]

    for key in REQUIRED:
        if doc.get(key) in (None, "", [], {}):
            errors.append(f"E02 缺字段或为空 {key}")

    style = doc.get("style") or {}
    primary = style.get("primary")
    if primary and primary not in KNOWN:
        errors.append(f"E03 风格 {primary} 不在风格库")
    scene = doc.get("scene")
    if scene not in CATALOG:
        errors.append(f"E04 场景 {scene!r} 没有登记路由（新场景先探索再写路由）")
    elif primary and primary != CATALOG[scene][0]:
        errors.append(f"E04 主风格 {primary} 与 {scene} 的路由 {CATALOG[scene][0]} 不一致")
    if not style.get("source_id") or not style.get("source_version"):
        errors.append("E05 来源未钉：style.source_id / source_version 必填")
    if primary and primary in (style.get("secondary") or []):
        errors.append(f"E13 主风格 {primary} 重复出现在辅风格里")

    carrier = doc.get("carrier")
    if carrier and carrier not in CARRIERS:
        errors.append(f"E11 载体 {carrier!r} 不在 {CARRIERS}")

    tokens = doc.get("tokens") or {}
    for group in TOKEN_GROUPS:
        if not tokens.get(group):
            errors.append(f"E10 tokens 缺 {group}")

    gates = doc.get("gates") or {}
    for gate in GATES:
        if gates.get(gate) not in ("pass", "fail", "pending", "blocked"):
            errors.append(f"E02 门 {gate} 状态无效：{gates.get(gate)!r}")

    criteria = [c for c in (doc.get("criteria") or []) if isinstance(c, dict)]
    ids = {c.get("id") for c in criteria}
    for item in MUST:
        if item not in ids:
            errors.append(f"E06 判据 {item} 未给结论")
    for item in criteria:
        if item.get("status") not in STATUS:
            errors.append(f"E02 判据 {item.get('id')} 状态无效")
        if item.get("status") == "pass" and not str(item.get("evidence") or "").strip():
            errors.append(f"E07 判据 {item.get('id')} 标通过但没有证据")

    names = {p.name for p in project.iterdir() if p.is_file()}
    if gates.get("G-D2") == "pass" and not any(n.startswith("02-成稿") for n in names):
        errors.append("E08 G-D2 pass 但没有 02-成稿")
    if gates.get("G-D3") == "pass":
        for name in ("03-交付.md", "04-JHC.md"):
            if name not in names:
                errors.append(f"E08 G-D3 pass 但缺 {name}")

    for item in doc.get("unknowns") or []:
        if not isinstance(item, dict) or not item.get("item") or not str(item.get("default") or "").strip():
            errors.append("E09 未知项必须有 item 与 default")

    not_doing = doc.get("not_doing")
    if not isinstance(not_doing, list) or not not_doing or any(
            not (isinstance(x, dict) and x.get("item") and x.get("reason")) for x in not_doing):
        errors.append("E16 not_doing 必须是非空数组，每项含 item 与 reason")
    exits = doc.get("exit_conditions")
    if not isinstance(exits, list) or not exits or any(not str(x).strip() for x in exits):
        errors.append("E17 exit_conditions 必须是非空字符串数组")
    checked = (doc.get("style") or {}).get("checked_at")
    if not checked:
        errors.append("E18 style.checked_at 缺失（新鲜度未查）")
    else:
        try:
            age = (date.today() - date.fromisoformat(str(checked))).days
        except ValueError:
            errors.append(f"E18 style.checked_at 不是日期：{checked}")
        else:
            if age > 30:
                errors.append(f"E18 风格库已 {age} 天未复核（>30），先同步再交付")

    version = doc.get("version")
    skill_md = ROOT / "SKILL.md"
    if skill_md.exists() and version:
        text = skill_md.read_text(encoding="utf-8")
        first = next((line for line in text.splitlines() if line.startswith("# ")), "")
        if f"v{version}" not in first:
            errors.append("E12 H1 版本与 design.json 不一致")
        fm = text.split("---")[1] if text.count("---") >= 2 else ""
        if f'version: "{version}"' not in fm:
            errors.append("E12 frontmatter version 与 design.json 不一致")
        desc = next((line for line in fm.splitlines() if line.strip().startswith("description:")), "")
        if f"v{version}" not in desc:
            errors.append("E12 description 首句版本与 design.json 不一致")
        vf = ROOT / "data" / "VERSION"
        if vf.exists() and vf.read_text(encoding="utf-8").strip() != version:
            errors.append("E12 data/VERSION 与 design.json 不一致")
        sec = text.split("## 版本", 1)[1].split("\n## ", 1)[0] if "## 版本" in text else ""
        idx = sec.find("当前 v")
        body_ver = ""
        if idx >= 0:
            buf = []
            for ch in sec[idx + len("当前 v"):]:
                if ch.isdigit() or ch == ".":
                    buf.append(ch)
                else:
                    break
            body_ver = "".join(buf).rstrip(".")
        if body_ver and body_ver != str(version):
            errors.append(f"E12 正文版本节 {body_ver} 与 design.json {version} 不一致")

    if gates.get("G-D3") == "pass" and (project / "04-JHC.md").exists():
        jhc = (project / "04-JHC.md").read_text(encoding="utf-8")
        for key in JHC_KEYS:
            if f"{key}:" not in jhc:
                errors.append(f"E14 JHC 缺字段 {key}")

    if doc.get("demo_data") is True and not str(doc.get("demo_note") or "").strip():
        errors.append("E15 演示数据未说明：demo_note 必填")

    colors = tokens.get("colors") or {}
    pairs = tokens.get("contrast") or []
    if not pairs:
        errors.append("E20 tokens.contrast 至少给一对前景/背景（如 ink on paper）")
    for pair in pairs:
        fg, bg = colors.get(pair.get("fg")), colors.get(pair.get("bg"))
        if not fg or not bg:
            errors.append(f"E20 对比色未定义：{pair}")
            continue
        try:
            ratio = contrast_ratio(fg, bg)
        except ValueError as exc:
            errors.append(f"E20 {exc}")
            continue
        need = pair.get("min", 4.5)
        if ratio < need:
            errors.append(f"E20 {pair.get('fg')} on {pair.get('bg')} 对比度 {ratio:.2f} < {need}")

    adversary = doc.get("adversary") or {}
    if gates.get("G-D3") == "pass":
        if adversary.get("verdict") != "pass" or not adversary.get("findings"):
            errors.append("E21 G-D3 通过前须有对抗记录：adversary.verdict=pass 且 findings 非空")

    for item in criteria:
        if item.get("status") == "pass" and item.get("level") not in ("E0", "E1", "E2", "E3"):
            errors.append(f"E22 判据 {item.get('id')} 标通过但没有证据等级 level（E0–E3）")
        if item.get("status") == "fail" and (item.get("severity") not in ("S0", "S1", "S2", "S3")
                                            or not str(item.get("attribution") or "").strip()):
            errors.append(f"E23 判据 {item.get('id')} 不通过时必须给 severity（S0–S3）与 attribution")

    profile = doc.get("carrier_profile") or {}
    missing = [k for k in CARRIER_KEYS.get(carrier, []) if not str(profile.get(k) or "").strip()]
    if missing:
        errors.append(f"E24 载体 {carrier} 的 carrier_profile 缺 {missing}")

    visual = doc.get("visual")
    if isinstance(visual, dict) and visual:
        if visual.get("captions") is True:
            errors.append("E26 D-17 图注禁止：visual.captions 必须为 false")
        if visual.get("edges", "equal") != "equal":
            errors.append(f"E26 D-17 左右内容边须相等：visual.edges={visual.get('edges')}")
        contact = visual.get("contact") or {}
        digits = "".join(ch for ch in str(contact.get("phone") or "") if ch.isdigit())
        if len(digits) == 11 and digits.startswith("1"):
            errors.append("E26 D-17 演示联系方式不得使用真实手机号")
        email = str(contact.get("email") or "")
        if email and not (email.endswith(".example") or ".example." in email):
            errors.append(f"E26 D-17 演示邮箱须用 .example 域：{email}")
        if visual.get("shader") is True and visual.get("sector") != "tech":
            errors.append(f"E26 D-17 shader 仅限技术类：visual.sector={visual.get('sector')}")

    viz = doc.get("viz")
    if isinstance(viz, dict) and viz:
        if viz.get("viewpoint") not in VIZ_VIEWPOINTS:
            errors.append(f"E34 viz.viewpoint 必须是 VP-01…VP-12 之一：{viz.get('viewpoint')!r}")
        if viz.get("layer") not in VIZ_LAYERS:
            errors.append(f"E34 viz.layer 不在值域（{sorted(VIZ_LAYERS)}）：{viz.get('layer')!r}（一图一个抽象层）")
        if viz.get("diagram_type") not in VIZ_TYPES:
            errors.append(f"E34 viz.diagram_type 不在值域：{viz.get('diagram_type')!r}")
        for key in ("stakeholder", "question", "conclusion"):
            if not str(viz.get(key) or "").strip():
                errors.append(f"E34 viz 缺 {key}（一图一问题：答不出就不画）")
        conclusion = str(viz.get("conclusion") or "").strip()
        if conclusion and len(conclusion) > 40:
            errors.append(f"E34 viz.conclusion 应 ≤40 字的结论句（当前 {len(conclusion)} 字）")
        nodes = viz.get("nodes")
        if not isinstance(nodes, int) or isinstance(nodes, bool) or nodes < 1:
            errors.append("E34 viz.nodes 必须是正整数（一屏主图可点主元素计数）")
        elif nodes > 30:
            errors.append(f"E34 viz.nodes={nodes} 超密度线 30（一屏 ≤30 个可读单元，超了拆图或进抽屉）")
        if viz.get("unlabeled_edges") not in (0, None):
            errors.append(f"E34 无标签线必须为 0：unlabeled_edges={viz.get('unlabeled_edges')}")
        if not isinstance(viz.get("states"), list) or not viz.get("states"):
            errors.append("E34 viz.states 必须列出状态词表（如 已有/本轮做/后置/不做）")
        for key, why in (("legend", "图例在图内"), ("color_not_only", "颜色不是唯一编码（形状/位置/线型冗余）"),
                         ("offline", "单文件离线 0 外链")):
            if viz.get(key) is not True:
                errors.append(f"E34 viz.{key} 必须为 true（{why}）")
        if viz.get("drawer") is not None and not isinstance(viz.get("drawer"), bool):
            errors.append("E34 viz.drawer 必须是布尔（解释进右侧抽屉）")
        if viz.get("one_theme_per_file") is not None and not isinstance(viz.get("one_theme_per_file"), bool):
            errors.append("E34 viz.one_theme_per_file 必须是布尔（图册一主题一文件）")

    render = doc.get("render")
    if render is not None:
        if not isinstance(render, dict):
            errors.append("E27 render 必须是对象（{lint, level, wcag}）")
        else:
            if render.get("level", "static") not in ("static", "rendered"):
                errors.append(f"E27 render.level 只能是 static/rendered：{render.get('level')!r}")
            if render.get("wcag", "AA") not in ("AA", "AAA"):
                errors.append(f"E27 render.wcag 只能是 AA/AAA：{render.get('wcag')!r}")
            if render.get("lint") is True:
                import importlib.util as _ilu
                _spec = _ilu.spec_from_file_location("jujing_render_lint", Path(__file__).with_name("render_lint.py"))
                _mod = _ilu.module_from_spec(_spec)
                _spec.loader.exec_module(_mod)
                for _html_path in sorted(project.glob("*.html")):
                    for _code, _msg in _mod.lint_html(_html_path.read_text(encoding="utf-8", errors="replace")):
                        errors.append(f"E27 render {_html_path.name} {_code} {_msg}")
    entry = style.get("entry")
    if entry is not None:
        missing = [k for k in ENTRY_KEYS if not str(entry.get(k) or "").strip()]
        if missing:
            errors.append(f"E25 style.entry 快照缺 {missing}")

    sources = {"design.json": json.dumps(doc, ensure_ascii=False)}
    for path in sorted(project.glob("*")):
        if path.name == "summary.json" or path.suffix.lower() not in {".html", ".md", ".json", ".css"}:
            continue
        try:
            sources.setdefault(path.name, path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            continue
    for name, text in sources.items():
        if "\ufffd" in text:
            errors.append(f"E19 {name} 含替换字符 U+FFFD（编码损坏），先修复再交付")

    errors.extend(memory_errors(project))
    return errors


def _fixture(version: str) -> dict:
    return {
        "slug": "selftest", "date": "2026-12-10", "mode": "M2", "scene": "文档", "carrier": "html",
        "audience": "评审人", "one_sentence": "一屏一结论。",
        "style": {"primary": "01a", "secondary": ["05a"], "source_id": "design-styles",
                  "source_version": "2026-12-10", "checked_at": date.today().isoformat()},
        "tokens": {"fonts": ["Arial"], "type_scale": {"h1": "34/1.1"}, "colors": {"ink": "#111111", "paper": "#ffffff"},
                   "space": [4, 8], "contrast": [{"fg": "ink", "bg": "paper", "min": 4.5}]},
        "gates": {"G-D0": "pass", "G-D1": "pass", "G-D2": "pass", "G-D3": "pending"},
        "criteria": [{"id": i, "status": "pass", "evidence": f"{i} 证据", "level": "E1"} for i in MUST],
        "unknowns": [{"item": "深色版", "default": "不做"}],
        "not_doing": [{"item": "打印载体", "reason": "用户 2026-12-10 否掉十款，暂停"}],
        "exit_conditions": ["主风格与场景路由一致", "D-01…D-10 每项有结论"],
        "adversary": {"reviewer": "self", "verdict": "pass", "findings": ["D-01 首屏一句结论"]},
        "carrier_profile": {"viewport": "1280x720", "max_width": "860px"},
        "demo_data": False, "demo_note": "", "version": version,
        "viz": {"viewpoint": "VP-04", "layer": "logical", "diagram_type": "container",
                "stakeholder": "IT 与业务负责人", "question": "目标系统分几层、谁和谁集成",
                "conclusion": "一套底座、三条主线、旧系统只读接入", "nodes": 18, "edges": 21,
                "unlabeled_edges": 0, "states": ["已有", "本轮做", "后置", "不做"],
                "legend": True, "color_not_only": True, "offline": True,
                "drawer": True, "one_theme_per_file": True},
    }


def _write_case(root: Path, doc: dict) -> Path:
    project = root / "case"
    project.mkdir()
    (project / "design.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    (project / "02-成稿.html").write_text("<html></html>", encoding="utf-8")
    return project


def selftest() -> int:
    version = (ROOT / "data" / "VERSION").read_text(encoding="utf-8").strip()
    root = Path(tempfile.mkdtemp(prefix="jujing-design-selftest-"))
    failures: list[str] = []
    try:
        mem = root / "memory"
        mem.mkdir()
        (mem / "VERSION").write_text(version + "\n", encoding="utf-8")
        (mem / "wal.jsonl").write_text(json.dumps({"date": "2026-12-10", "text": "教训"}, ensure_ascii=False) + "\n", encoding="utf-8")
        (mem / "sessions.jsonl").write_text(json.dumps({"date": "2026-12-10", "project": "demo", "review_due": "2099-01-01", "outcome": None}, ensure_ascii=False) + "\n", encoding="utf-8")
        (mem / "version-log.jsonl").write_text(json.dumps({"version": version, "date": "2026-12-10", "change": "初版", "case": "自举"}, ensure_ascii=False) + "\n", encoding="utf-8")
        os.environ["JUJING_DESIGN_DATA"] = str(mem)

        good = _fixture(version)
        good["visual"] = {"captions": False, "edges": "equal", "sector": "tech", "shader": False,
                          "contact": {"email": "design@jujing.example", "phone": "+86 000 0000"}}
        project = _write_case(root, good)
        errors = check(project)
        if errors:
            failures.append("好样本应全绿，实际：" + "；".join(errors))

        cases = [
            ("E02", "删版本", lambda d: d.pop("version")),
            ("E03", "风格不存在", lambda d: d["style"].update({"primary": "99"})),
            ("E04", "场景与路由不符", lambda d: d.update({"scene": "网页"})),
            ("E05", "来源未钉", lambda d: d["style"].pop("source_version")),
            ("E06", "缺判据", lambda d: d["criteria"].pop()),
            ("E07", "通过无证据", lambda d: d["criteria"][0].update({"evidence": ""})),
            ("E08", "G-D3 通过缺交付", lambda d: d["gates"].update({"G-D3": "pass"})),
            ("E09", "未知项无默认值", lambda d: d["unknowns"][0].update({"default": ""})),
            ("E10", "tokens 缺组", lambda d: d["tokens"].pop("colors")),
            ("E11", "载体不支持", lambda d: d.update({"carrier": "exe"})),
            ("E12", "版本不一致", lambda d: d.update({"version": "9.9.9"})),
            ("E13", "主辅冲突", lambda d: d["style"]["secondary"].append("01a")),
            ("E15", "演示数据未说明", lambda d: d.update({"demo_data": True})),
            ("E16", "not_doing 为空", lambda d: d.update({"not_doing": []})),
            ("E17", "缺退出条件", lambda d: d.pop("exit_conditions")),
            ("E18", "新鲜度过期", lambda d: d["style"].update({"checked_at": "2000-01-01"})),
            ("E19", "文本乱码", lambda d: d.update({"audience": "车间\ufffd主任"})),
            ("E20", "对比度不够", lambda d: d["tokens"]["contrast"][0].update({"min": 21})),
            ("E21", "G-D3 无对抗记录", lambda d: (d["gates"].update({"G-D3": "pass"}), d.pop("adversary"))),
            ("E22", "通过无证据等级", lambda d: d["criteria"][0].pop("level")),
            ("E23", "失败无严重度", lambda d: d["criteria"][1].update({"status": "fail"})),
            ("E24", "载体 profile 缺失", lambda d: d.pop("carrier_profile")),
            ("E25", "风格快照不全", lambda d: d["style"].update({"entry": {"id": "01a"}})),
            ("E26", "图注未禁", lambda d: d["visual"].update({"captions": True})),
            ("E26", "左右边不等", lambda d: d["visual"].update({"edges": "auto"})),
            ("E26", "真实手机号", lambda d: d["visual"]["contact"].update({"phone": "13800138000"})),
            ("E26", "非技术类用 shader", lambda d: d["visual"].update({"shader": True, "sector": "place"})),
            ("E34", "视点号非法", lambda d: d["viz"].update({"viewpoint": "VP-99"})),
            ("E34", "抽象层非法", lambda d: d["viz"].update({"layer": "ops"})),
            ("E34", "图型非法", lambda d: d["viz"].update({"diagram_type": "mindmap"})),
            ("E34", "没有要回答的问题", lambda d: d["viz"].update({"question": ""})),
            ("E34", "结论超 40 字", lambda d: d["viz"].update({"conclusion": "这" * 41})),
            ("E34", "节点超 30", lambda d: d["viz"].update({"nodes": 31})),
            ("E34", "有无标签线", lambda d: d["viz"].update({"unlabeled_edges": 2})),
            ("E34", "没有图例", lambda d: d["viz"].update({"legend": False})),
            ("E34", "只靠颜色编码", lambda d: d["viz"].update({"color_not_only": False})),
            ("E34", "有外链未离线", lambda d: d["viz"].update({"offline": False})),
            ("E34", "没有状态词表", lambda d: d["viz"].update({"states": []})),
        ]
        for index, (code, name, fn) in enumerate(cases):
            doc = json.loads(json.dumps(good))
            fn(doc)
            case_root = root / f"bad-{index:02d}"
            case_root.mkdir()
            target = _write_case(case_root, doc)
            codes = {e.split()[0] for e in check(target)}
            if code not in codes:
                failures.append(f"坏样本「{name}」应报 {code}，实际 {sorted(codes) or '全绿'}")

        jhc_case = root / "bad-jhc"
        jhc_case.mkdir()
        doc = json.loads(json.dumps(good))
        doc["gates"]["G-D3"] = "pass"
        target = _write_case(jhc_case, doc)
        (target / "03-交付.md").write_text("# 交付", encoding="utf-8")
        (target / "04-JHC.md").write_text("- id: 1\n- from: 设计\n- goal: x\n", encoding="utf-8")
        if "E14" not in {e.split()[0] for e in check(target)}:
            failures.append("坏样本「JHC 缺字段」应报 E14")

        RENDER_GOOD = ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>样稿</title>'
                       '<meta name="viewport" content="width=device-width, initial-scale=1">'
                       '<style>:root{--ink:#111;--paper:#fff} body{color:var(--ink);background:var(--paper)}</style>'
                       '</head><body><main><h1>一屏一结论</h1><section><h2>分节</h2></section></main></body></html>')
        good_render_doc = json.loads(json.dumps(good))
        good_render_doc["render"] = {"lint": True, "level": "static", "wcag": "AA"}
        rg_root = root / "render-good"
        rg_root.mkdir()
        rg_target = _write_case(rg_root, good_render_doc)
        (rg_target / "02-成稿.html").write_text(RENDER_GOOD, encoding="utf-8")
        rg_errors = [e for e in check(rg_target) if e.startswith("E27")]
        if rg_errors:
            failures.append("带 render 块的好样本应全绿，实际：" + "；".join(rg_errors))
        render_cases = [
            ("render 缺 alt", RENDER_GOOD.replace("</main>", '<img src="a.png"></main>'), lambda d: None),
            ("render 外链脚本", RENDER_GOOD.replace("</head>", '<script src="https://cdn.example/x.js"></script></head>'), lambda d: None),
            ("render 原始色值", RENDER_GOOD.replace("color:var(--ink)", "color:#ff0000"), lambda d: None),
            ("render 级别非法", RENDER_GOOD, lambda d: d["render"].update({"level": "pixel"})),
        ]
        for index, (name, html_text, fn) in enumerate(render_cases):
            doc = json.loads(json.dumps(good))
            doc["render"] = {"lint": True, "level": "static", "wcag": "AA"}
            fn(doc)
            rr = root / f"render-bad-{index:02d}"
            rr.mkdir()
            rt = _write_case(rr, doc)
            (rt / "02-成稿.html").write_text(html_text, encoding="utf-8")
            rgot = {e.split()[0] for e in check(rt)}
            if "E27" not in rgot:
                failures.append(f"坏样本「{name}」应报 E27，实际 {sorted(rgot) or '全绿'}")
        pristine = {p.name: p.read_text(encoding="utf-8") for p in mem.iterdir()}

        def reset() -> None:
            for name, text in pristine.items():
                (mem / name).write_text(text, encoding="utf-8")

        memory_cases = [
            ("E31", "账本缺失", lambda: (mem / "sessions.jsonl").unlink()),
            ("E32", "到期未复盘", lambda: (mem / "sessions.jsonl").write_text(
                json.dumps({"date": "2026-01-01", "project": "demo", "review_due": "2000-01-01", "outcome": None}, ensure_ascii=False) + "\n", encoding="utf-8")),
            ("E33", "棘轮断档", lambda: (mem / "version-log.jsonl").write_text(
                json.dumps({"version": "0.0.1", "date": "2026-01-01", "change": "x", "case": "y"}, ensure_ascii=False) + "\n", encoding="utf-8")),
        ]
        for code, name, fn in memory_cases:
            reset()
            fn()
            codes = {e.split()[0] for e in check(project)}
            if code not in codes:
                failures.append(f"坏样本「{name}」应报 {code}，实际 {sorted(codes) or '全绿'}")
        reset()
    finally:
        os.environ.pop("JUJING_DESIGN_DATA", None)
        shutil.rmtree(root, ignore_errors=True)

    if failures:
        for failure in failures:
            print("[selftest] FAIL " + failure)
        return 1
    print(f"[selftest] PASS 好样本全绿；{len(cases) + 1 + len(render_cases) + len(memory_cases)} 个坏样本全部按预期变红")
    return 0


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[1] == "--selftest":
        return selftest()
    if len(argv) != 2:
        print(__doc__)
        return 2
    project = Path(argv[1])
    if project.name == "design.json":
        project = project.parent
    errors = check(project)
    if errors:
        for error in errors:
            print("[gate] FAIL " + error)
        return 1
    print("[gate] PASS design.json、产物与记忆账本一致")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
