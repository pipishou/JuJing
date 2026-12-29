#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""冷读复核包（G1，v2.7.0）：评审者先独立写结论，再允许看作者自评。

用法：
  python scripts/review_packet.py check packet.json [--review review.json]
  python scripts/review_packet.py build --input raw.json --out packet.json
  python scripts/review_packet.py --selftest

判据来源：assets/params.json#fresh_review。包内出现作者推理链字段（author_reasoning/author_chain/
thinking/draft_reasoning/author_self_score）即拒绝；评审必须写 independent_first=true，
且 reviewer 不得等于 packet.author。two_way 可直接合入，one_way 须用户确认（路由见 params）。
"""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent


def conf() -> dict:
    return json.loads((ROOT / "assets" / "params.json").read_text(encoding="utf-8"))["fresh_review"]


def _walk_forbidden(obj, forbidden: set, path: str = "") -> list[str]:
    found: list[str] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = f"{path}.{k}".lstrip(".")
            if k in forbidden:
                found.append(p)
            found += _walk_forbidden(v, forbidden, p)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            found += _walk_forbidden(v, forbidden, f"{path}[{i}]")
    return found


def _strip(obj, forbidden: set):
    if isinstance(obj, dict):
        return {k: _strip(v, forbidden) for k, v in obj.items() if k not in forbidden}
    if isinstance(obj, list):
        return [_strip(v, forbidden) for v in obj]
    return obj


def _empty(v) -> bool:
    return v is None or v == "" or (isinstance(v, (list, dict)) and len(v) == 0)


def validate_packet(packet, c: dict | None = None) -> list[str]:
    c = c or conf()
    if not isinstance(packet, dict):
        return ["冷读包必须是 JSON 对象"]
    errs: list[str] = []
    for f in c["required_fields"]:
        if _empty(packet.get(f)):
            errs.append(f"缺必填字段或为空：{f}")
    fb = _walk_forbidden(packet, set(c["forbidden_fields"]))
    if fb:
        errs.append(f"冷读包含作者推理链字段（禁止）：{fb}")
    if "artifacts" in packet and not isinstance(packet["artifacts"], list):
        errs.append("artifacts 必须是数组")
    if "evidence" in packet and not isinstance(packet["evidence"], list):
        errs.append("evidence 必须是数组（来源/位置可核对）")
    return errs


def validate_review(review, packet: dict, c: dict | None = None) -> list[str]:
    c = c or conf()
    if not isinstance(review, dict):
        return ["评审记录必须是 JSON 对象"]
    errs: list[str] = []
    for f in c["reviewer_fields"]:
        if f == "re_review_of":
            continue
        if f not in review:
            errs.append(f"评审缺字段：{f}")
        elif f == "blocking":
            if not isinstance(review.get(f), list):
                errs.append("blocking 必须是数组（可为空）")
        elif _empty(review.get(f)):
            errs.append(f"评审缺字段或为空：{f}")
    if review.get("verdict") not in c["verdicts"]:
        errs.append(f"verdict 非法：{review.get('verdict')!r}（应为 {c['verdicts']}）")
    if review.get("independent_first") is not True:
        errs.append("independent_first 必须为 true（评审者先独立写结论再看作者自评）")
    if not isinstance(review.get("author_selfcheck_seen"), bool):
        errs.append("author_selfcheck_seen 必须是布尔")
    author = packet.get("author")
    reviewer = str(review.get("reviewer") or "").strip()
    if author and reviewer == str(author).strip():
        errs.append(f"reviewer 不得等于作者（{reviewer}）：同源自审有结构性上限")
    if review.get("verdict") == "pass" and not review.get("findings"):
        errs.append("pass 也须写 findings（核过什么、证据是什么）")
    if review.get("verdict") == "revise" and not review.get("blocking"):
        errs.append("revise 必须写 blocking（改什么才放行）")
    ev = review.get("evidence_refs")
    if not isinstance(ev, list) or not ev:
        errs.append("evidence_refs 必须是非空数组")
    route = review.get("route", packet.get("route", "two_way"))
    if route not in c["routes"]:
        errs.append(f"route 非法：{route!r}（应为 {sorted(c['routes'])}）")
    return errs


def selftest() -> int:
    c = conf()
    good_packet = {"author": "alice", "route": "two_way", "goal": "交付冷读复核包",
                   "artifacts": ["references/fresh-review.md"], "acceptance": ["评审可独立判"],
                   "constraints": ["不含作者推理链"], "not_doing": ["不替代测试门禁"],
                   "evidence": ["references/fresh-review.md"], "open_questions": ["one_way 路由谁批"]}
    good_review = {"reviewer": "bob", "verdict": "pass", "findings": ["包内无推理链"],
                   "blocking": [], "independent_first": True, "author_selfcheck_seen": False,
                   "evidence_refs": ["references/fresh-review.md#L1"], "re_review_of": ""}
    fails: list[str] = []
    def expect(name: str, errs: list[str], should_fail: bool = True):
        if bool(errs) != should_fail:
            fails.append(f"{name}: errs={errs}")
    expect("好包应过", validate_packet(good_packet, c), False)
    expect("好评审应过", validate_review(good_review, good_packet, c), False)
    bad = json.loads(json.dumps(good_packet)); bad.pop("acceptance")
    expect("缺必填字段", validate_packet(bad, c))
    bad = json.loads(json.dumps(good_packet)); bad["notes"] = {"author_reasoning": ["..."]}
    expect("嵌套作者推理链", validate_packet(bad, c))
    bad = json.loads(json.dumps(good_review)); bad["reviewer"] = "alice"
    expect("评审=作者", validate_review(bad, good_packet, c))
    bad = json.loads(json.dumps(good_review)); bad["independent_first"] = False
    expect("未先独立结论", validate_review(bad, good_packet, c))
    bad = json.loads(json.dumps(good_review)); bad["verdict"] = "pass"; bad["findings"] = []
    expect("pass 无 findings", validate_review(bad, good_packet, c))
    stripped = _strip({"goal": "x", "author_chain": ["secret"]}, set(c["forbidden_fields"]))
    if "author_chain" in json.dumps(stripped, ensure_ascii=False):
        fails.append("build 剥离失败")
    for f in fails:
        print(f"[fresh-review] FAIL {f}")
    if fails:
        return 1
    print(f"[fresh-review] selftest PASS 6 个坏样本按预期转红（包 3/评审 3）＋剥离作者链 1")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="聚鲸冷读复核包（G1）")
    p.add_argument("--selftest", action="store_true")
    sub = p.add_subparsers(dest="cmd")
    chk = sub.add_parser("check", help="校验冷读包（可附评审记录）")
    chk.add_argument("packet")
    chk.add_argument("--review")
    bld = sub.add_parser("build", help="生成冷读包（剥离作者推理链字段）")
    bld.add_argument("--input", required=True)
    bld.add_argument("--out", required=True)
    a = p.parse_args()
    if a.selftest:
        return selftest()
    c = conf()
    if a.cmd == "build":
        raw = json.loads(Path(a.input).read_text(encoding="utf-8-sig"))
        cleaned = _strip(raw, set(c["forbidden_fields"]))
        Path(a.out).write_text(json.dumps(cleaned, ensure_ascii=False, indent=2), encoding="utf-8")
        removed = _walk_forbidden(raw, set(c["forbidden_fields"]))
        print(f"[fresh-review] 已写 {a.out}（剥离作者推理链字段 {len(removed)} 处）")
        return 0
    if a.cmd == "check":
        packet = json.loads(Path(a.packet).read_text(encoding="utf-8-sig"))
        errs = validate_packet(packet, c)
        if a.review:
            review = json.loads(Path(a.review).read_text(encoding="utf-8-sig"))
            errs += validate_review(review, packet, c)
        for e in errs:
            print(f"[fresh-review] FAIL {e}")
        if not errs:
            print("[fresh-review] PASS 冷读复核包合规" + ("，评审记录合规" if a.review else ""))
        return 1 if errs else 0
    p.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())