#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""聚鲸测试门禁：复算 run.json 与 summary.json 的一致性、证据与放行。

用法:
  python scripts/test_gate.py <run 目录或 run.json>          # 检查，红则 exit 1
  python scripts/test_gate.py <...> --report                  # 只报告不改退出码
  python scripts/test_gate.py --selftest                      # 坏样本必须全红、好样本必须全绿

判定源: <run 目录>/run.json。summary.json 与 03-验收.md 是派生件，与它不一致就报错，不自动改。

错误码（v0.2.0 增 E18–E24）:
  E18 schema 3 授权载体 authorization 缺失/不全（T2/T3 一次授权多轮复用）
  E19 object.build 缺失（被测系统版本/构建号）
  E20 schema 3 缺 executor（执行者标识，二次校验据此判独立性）
  E21 recheck 二次校验记录无效（复核员=执行者、未回读原始证据或未门禁复算）
  E22 carryover 跨轮遗留项无效（waived 无 owner；仍有未复测 S0/S1 却 pass）
  E23 roles 多角色矩阵无效（用例挂的角色不在矩阵里）
  E24 partial 缺 partial_reason（哪部分验过、哪部分未验）
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

MODES = {"T1", "T2", "T3", "T4"}
PROFILES = {"P1", "P2", "P3", "P4", "P5", "P6", "P7"}
GATES = ("G-T0", "G-T1", "G-T2", "G-T3")
GATE_VALUES = {"pass", "fail", "pending"}
STATUSES = {"pass", "fail", "partial", "blocked", "not_run", "flaky"}
SEVERITIES = {"S0", "S1", "S2", "S3"}
ATTRIBUTIONS = {"product", "impl", "spec", "test", "env", "data", "unknown"}
LEVELS = {"E0", "E1", "E2", "E3"}
CHANNELS = {"C0", "C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8", "C9", "C10", "C11", "C12"}
ITEM_KEYS = ("id", "title", "method", "channels", "expected", "actual", "status",
             "severity", "attribution", "evidence")
REQUIRED = ("id", "mode", "object", "started_at", "fact_sources", "gates", "items", "numbers", "release")
PLACEHOLDERS = {"", "-", "无", "暂无", "待定", "todo", "tbd", "xxx", "n/a", "na", "待补充"}


def bad(value: object) -> bool:
    return value is None or str(value).strip().lower() in PLACEHOLDERS


def check(target: Path) -> list[str]:
    errors: list[str] = []

    def err(code: str, message: str) -> None:
        errors.append(f"{code} {message}")

    run_file = target if target.is_file() else target / "run.json"
    if not run_file.exists():
        err("E01", f"run.json 不存在：{run_file}")
        return errors
    try:
        run = json.loads(run_file.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        err("E01", f"run.json 不是合法 JSON（行 {exc.lineno}）：{exc.msg}")
        return errors
    if not isinstance(run, dict):
        err("E01", "run.json 顶层必须是对象")
        return errors

    for key in REQUIRED:
        if key not in run or (key not in ("numbers", "release", "object", "gates", "items", "fact_sources") and bad(run.get(key))):
            err("E02", f"缺字段或为空：{key}")

    if run.get("mode") not in MODES:
        err("E03", f"mode 非法：{run.get('mode')!r}（应为 {sorted(MODES)}）")
    obj = run.get("object") or {}
    if not isinstance(obj, dict) or obj.get("profile") not in PROFILES:
        err("E03", f"object.profile 非法：{(obj or {}).get('profile')!r}（应为 {sorted(PROFILES)}）")
    if not isinstance(run.get("fact_sources"), list) or not run.get("fact_sources"):
        err("E03", "fact_sources 必须是非空数组（Project 基准/缺陷回归/探索）")

    schema = run.get("schema", 1)
    if not isinstance(schema, int) or schema < 1:
        err("E01", f"schema 必须是 ≥1 的整数：{schema!r}")
    elif schema >= 2:
        exits = run.get("exit_conditions")
        if not isinstance(exits, list) or not exits or not all(isinstance(x, str) and x.strip() for x in exits):
            err("E16", "schema 2 必须写 exit_conditions（非空字符串数组：什么时候停）")
        not_doing = run.get("not_doing")
        if not isinstance(not_doing, list) or not not_doing:
            err("E17", "schema 2 必须写 not_doing（非空数组：这次不测什么）")
        else:
            for index, entry in enumerate(not_doing):
                if not isinstance(entry, dict) or bad(entry.get("item")) or bad(entry.get("reason")):
                    err("E17", f"not_doing[{index}] 必须是 {{item, reason}} 且两者非空")

    gates = run.get("gates") or {}
    for gate in GATES:
        if gate not in gates:
            err("E04", f"门缺失：{gate}")
        elif gates[gate] not in GATE_VALUES:
            err("E04", f"{gate} 值非法：{gates[gate]!r}")
    order = [gates.get(g) for g in GATES]
    for index in range(1, len(order)):
        if order[index] == "pass" and order[index - 1] != "pass":
            err("E04", f"{GATES[index]} 标 pass，但 {GATES[index - 1]} 仍是 {order[index - 1]!r}（门不得跳过）")

    items = run.get("items")
    if not isinstance(items, list) or not items:
        err("E05", "items 必须是非空数组")
        items = []
    seen: set[str] = set()
    for index, item in enumerate(items):
        tag = f"items[{index}]"
        if not isinstance(item, dict):
            err("E05", f"{tag} 不是对象")
            continue
        for key in ITEM_KEYS:
            if key not in item:
                err("E05", f"{tag} 缺字段：{key}")
        rid = item.get("id")
        if bad(rid):
            err("E05", f"{tag} id 为空")
        elif rid in seen:
            err("E05", f"id 重复：{rid}")
        else:
            seen.add(rid)
        if item.get("status") not in STATUSES:
            err("E05", f"{tag} status 非法：{item.get('status')!r}")
        if item.get("severity") not in SEVERITIES:
            err("E05", f"{tag} severity 非法：{item.get('severity')!r}")
        attr = item.get("attribution")
        if isinstance(attr, dict):
            if attr.get("type") not in ATTRIBUTIONS:
                err("E05", f"{tag} attribution.type 非法：{attr.get('type')!r}")
            if bad(attr.get("evidence")):
                err("E10", f"{tag} attribution 对象缺 evidence（归属依据）")
            attr_type = attr.get("type")
        else:
            attr_type = attr
            if attr not in ATTRIBUTIONS:
                err("E05", f"{tag} attribution 非法：{attr!r}（应为归属字符串或含 type/evidence 的对象）")
        channels = item.get("channels") or []
        if not isinstance(channels, list) or not channels:
            err("E05", f"{tag} channels 必须是非空数组")
            channels = []
        for channel in channels:
            if channel not in CHANNELS:
                err("E05", f"{tag} 通道未知：{channel!r}")

        evidence = item.get("evidence")
        if not isinstance(evidence, list) or not evidence:
            err("E06", f"{tag} evidence 必须是非空数组：{type(evidence).__name__}")
            evidence = []
        levels = []
        for ev in evidence if isinstance(evidence, list) else []:
            if not isinstance(ev, dict) or ev.get("level") not in LEVELS:
                err("E06", f"{tag} 证据缺等级（E0–E3）：{ev!r}")
                continue
            levels.append(ev["level"])
            if bad(ev.get("ref")):
                err("E06", f"{tag} 证据缺 ref（文件/日志/URL）")
        if item.get("severity") in ("S0", "S1"):
            distinct = {c for c in channels}
            if len(distinct) < 2:
                err("E06", f"{tag} {item.get('severity')} 只有 {len(distinct)} 条通道，至少 2 条独立通道")
            if not any(level in ("E2", "E3") for level in levels):
                err("E06", f"{tag} {item.get('severity')} 证据最高只到 {levels or '无'}，需 E2（可复算）以上")

        if item.get("status") == "blocked" and bad(item.get("block_reason")):
            err("E07", f"{tag} blocked 必须写 block_reason（未测与阻塞不得省略）")
        has_attr_evidence = isinstance(attr, dict) and not bad(attr.get("evidence"))
        if attr_type != "unknown" and bad(item.get("attribution_evidence")) and not has_attr_evidence:
            err("E10", f"{tag} 归属给了 {attr_type!r} 却没有 attribution_evidence")
        if item.get("status") in ("fail", "blocked", "flaky") or any(level in ("E2", "E3") for level in levels):
            replays = [ev.get("replay") for ev in evidence if isinstance(ev, dict)]
            if not any(not bad(r) for r in replays):
                err("E11", f"{tag} 失败/阻塞/flaky 或 E2+ 证据必须写重放命令或文件路径")
        if item.get("status") == "partial" and bad(item.get("partial_reason")):
            err("E24", f"{tag} partial 必须写 partial_reason（哪部分验过、哪部分未验）")
        if item.get("status") == "flaky":
            observed, total = item.get("observed"), item.get("total")
            if not isinstance(observed, int) or not isinstance(total, int) or total < 3 or not 0 <= observed <= total:
                err("E12", f"{tag} flaky 必须记 observed/total 且 total ≥ 3（观察 {observed}/{total}）")
        if "C12" in channels:
            cal = (run.get("assessment") or {}).get("calibration") or {}
            ranged = all(isinstance(cal.get(k), (int, float)) and 0 <= cal.get(k) <= 1 for k in ("tpr", "tnr"))
            if not ranged or not isinstance(cal.get("sample"), (int, float)) or cal.get("sample", 0) < 20:
                err("E13", f"{tag} 用了判官通道 C12，但没有有效校准记录（tpr/tnr 需 0–1，sample≥20）：{cal!r}")

    statuses = {s: 0 for s in STATUSES}
    severities = {s: 0 for s in SEVERITIES}
    for item in items:
        if isinstance(item, dict):
            if item.get("status") in statuses:
                statuses[item["status"]] += 1
            if item.get("severity") in severities:
                severities[item["severity"]] += 1
    numbers = run.get("numbers") or {}
    if numbers.get("items_total") != len(items):
        err("E14", f"numbers.items_total={numbers.get('items_total')!r} ≠ 实际 {len(items)}")
    for status in STATUSES:
        if numbers.get(status) != statuses[status]:
            err("E14", f"numbers.{status}={numbers.get(status)!r} ≠ 实际 {statuses[status]}")
    for severity in SEVERITIES:
        if numbers.get(severity) != severities[severity]:
            err("E14", f"numbers.{severity}={numbers.get(severity)!r} ≠ 实际 {severities[severity]}")

    release = run.get("release") or {}
    verdict = release.get("verdict")
    if verdict not in ("pass", "conditional", "fail"):
        err("E09", f"release.verdict 非法：{verdict!r}")
    open_blockers = [i.get("id") for i in items if isinstance(i, dict)
                     and i.get("severity") in ("S0", "S1") and i.get("status") in ("fail", "partial", "blocked", "not_run", "flaky")]
    if verdict == "pass" and open_blockers:
        err("E09", f"还有未收敛的 S0/S1（{open_blockers}），release 不得 pass")
    if verdict == "conditional" and bad(release.get("owner")):
        err("E09", "conditional 放行必须写 owner（谁负责收敛）")
    if bad(release.get("reason")):
        err("E09", "release.reason 为空")

    schema_no = schema if isinstance(schema, int) else 1
    if schema_no >= 3:
        auth = run.get("authorization")
        if not isinstance(auth, dict):
            err("E18", "schema 3 必须写 authorization 授权载体（by/scope/allow/forbid/granted_at/valid_rounds）")
        else:
            for key in ("by", "scope", "granted_at"):
                if bad(auth.get(key)):
                    err("E18", f"authorization 缺 {key}")
            for key in ("allow", "forbid"):
                value = auth.get(key)
                if not isinstance(value, list) or not value or not all(isinstance(x, str) and x.strip() for x in value):
                    err("E18", f"authorization.{key} 必须是非空字符串数组（allow 允许动作／forbid 禁止动作如破坏性写）")
            if not isinstance(auth.get("valid_rounds"), int) or isinstance(auth.get("valid_rounds"), bool) or auth.get("valid_rounds") < 1:
                err("E18", "authorization.valid_rounds 必须是 ≥1 的整数（一次授权可复用的轮数）")
        if bad(run.get("executor")):
            err("E20", "schema 3 必须写 executor（本轮执行者标识，二次校验据此判独立性）")

    if isinstance(obj, dict) and bad(obj.get("build")):
        err("E19", "object.build 缺失：被测系统版本/构建号必填（跨轮对照与遗留追踪的锚点）")

    recheck = run.get("recheck")
    if recheck is not None:
        if not isinstance(recheck, dict):
            err("E21", "recheck 必须是对象")
        else:
            if bad(recheck.get("reviewer")):
                err("E21", "recheck.reviewer 缺失（独立复核员）")
            elif not bad(run.get("executor")) and recheck.get("reviewer") == run.get("executor"):
                err("E21", "recheck.reviewer 不得等于 executor（二次校验必须独立）")
            basis = recheck.get("basis")
            if not isinstance(basis, list) or not {"raw", "gate"} <= {str(b) for b in basis}:
                err("E21", "recheck.basis 至少含 raw（原始证据回读）与 gate（门禁复算）")
            if recheck.get("verdict") not in ("pass", "revise"):
                err("E21", "recheck.verdict 必须为 pass 或 revise")

    carry = run.get("carryover")
    if carry is not None:
        if not isinstance(carry, list):
            err("E22", "carryover 必须是数组（上一轮遗留项）")
        else:
            for i, entry in enumerate(carry):
                if not isinstance(entry, dict):
                    err("E22", f"carryover[{i}] 不是对象")
                    continue
                for key in ("from_run", "item_id", "severity", "status"):
                    if bad(entry.get(key)):
                        err("E22", f"carryover[{i}] 缺 {key}")
                if entry.get("status") not in STATUSES:
                    err("E22", f"carryover[{i}] status 非法：{entry.get('status')!r}")
                if entry.get("severity") not in SEVERITIES:
                    err("E22", f"carryover[{i}] severity 非法：{entry.get('severity')!r}")
                disp = entry.get("disposition")
                if disp not in ("retest", "closed", "waived"):
                    err("E22", f"carryover[{i}] disposition 必须为 retest/closed/waived")
                elif disp == "waived" and bad(entry.get("owner")):
                    err("E22", f"carryover[{i}] waived 必须写 owner（谁接受这个风险）")
            if verdict == "pass":
                open_carry = [e.get("item_id") for e in carry if isinstance(e, dict)
                              and e.get("severity") in ("S0", "S1") and e.get("disposition") == "retest"]
                if open_carry:
                    err("E22", f"carryover 里还有未复测的 S0/S1（{open_carry}），release 不得 pass")

    roles = run.get("roles")
    if roles is not None:
        if not isinstance(roles, list) or not roles:
            err("E23", "roles 必须是非空数组（多角色实测：角色×账号）")
        else:
            role_ids: set = set()
            for i, role in enumerate(roles):
                if not isinstance(role, dict) or bad(role.get("id")) or bad(role.get("role")):
                    err("E23", f"roles[{i}] 需要 id（角色标识）与 role（业务角色名）")
                    continue
                if role.get("id") in role_ids:
                    err("E23", f"roles[{i}] id 重复：{role.get('id')}")
                role_ids.add(role.get("id"))
            for index, item in enumerate(items):
                if isinstance(item, dict) and item.get("role") is not None and item.get("role") not in role_ids:
                    err("E23", f"items[{index}] role={item.get('role')!r} 不在 roles 里")

    if gates.get("G-T3") == "pass":
        for artifact in ("03-验收.md", "04-JHC.md"):
            if not (run_file.parent / artifact).exists():
                err("E15", f"G-T3 标 pass，但缺少产物 {artifact}（验收件与人读报告不得口头完成）")

    summary_file = run_file.parent / "summary.json"
    if summary_file.exists():
        try:
            summary = json.loads(summary_file.read_text(encoding="utf-8-sig"))
        except json.JSONDecodeError as exc:
            err("E08", f"summary.json 不是合法 JSON：{exc.msg}")
            summary = None
        if isinstance(summary, dict):
            if summary.get("run_id") != run.get("id"):
                err("E08", f"summary.run_id={summary.get('run_id')!r} ≠ run.id={run.get('id')!r}")
            for key, value in (summary.get("numbers") or {}).items():
                if numbers.get(key) != value:
                    err("E08", f"summary.numbers.{key}={value!r} ≠ run.numbers.{key}={numbers.get(key)!r}")
            if (summary.get("release") or {}).get("verdict") != verdict:
                err("E08", f"summary.release={ (summary.get('release') or {}).get('verdict')!r} ≠ run.release={verdict!r}")

    item_ids = {it.get("id") for it in items if isinstance(it, dict) and not bad(it.get("id"))}
    item_status = {it.get("id"): it.get("status") for it in items if isinstance(it, dict)}

    # E25 覆盖账本（可选块 coverage_ledger：需求→用例/通道映射、缺口须有 owner、复跑命令留指纹）
    ledger = run.get("coverage_ledger")
    if ledger is not None:
        if not isinstance(ledger, dict):
            err("E25", "coverage_ledger 必须是对象")
        else:
            reqs = ledger.get("requirements")
            req_set: set = set()
            if not isinstance(reqs, list) or not reqs:
                err("E25", "coverage_ledger.requirements 必须是非空数组（需求/风险源清单）")
            elif any(not isinstance(r, str) or bad(r) for r in reqs):
                err("E25", "coverage_ledger.requirements 每项须为非空字符串")
            else:
                if len(set(reqs)) != len(reqs):
                    err("E25", "coverage_ledger.requirements 有重复 id")
                req_set = set(reqs)
            covered = ledger.get("covered")
            covered_reqs: set = set()
            if not isinstance(covered, list):
                err("E25", "coverage_ledger.covered 必须是数组")
                covered = []
            for i, entry in enumerate(covered):
                if not isinstance(entry, dict):
                    err("E25", f"covered[{i}] 不是对象")
                    continue
                req = entry.get("req")
                if not isinstance(req, str) or bad(req) or req not in req_set:
                    err("E25", f"covered[{i}].req={req!r} 不在 requirements 里")
                else:
                    covered_reqs.add(req)
                item_id = entry.get("item")
                if not isinstance(item_id, str) or item_id not in item_ids:
                    err("E25", f"covered[{i}].item={item_id!r} 不在 items 里")
                elif item_status.get(item_id) in ("not_run", "blocked"):
                    err("E25", f"covered[{i}] 指向未执行用例 {item_id}（status={item_status.get(item_id)}），不得算已覆盖，须列 gap")
                ch = entry.get("channel")
                if not isinstance(ch, str) or ch not in CHANNELS:
                    err("E25", f"covered[{i}].channel={ch!r} 不在通道值域 C0–C12")
            gaps = ledger.get("gaps")
            gap_reqs: set = set()
            if gaps is None:
                gaps = []
            if not isinstance(gaps, list):
                err("E25", "coverage_ledger.gaps 必须是数组")
                gaps = []
            for i, gap in enumerate(gaps):
                if not isinstance(gap, dict):
                    err("E25", f"gaps[{i}] 不是对象")
                    continue
                req = gap.get("req")
                if not isinstance(req, str) or req not in req_set:
                    err("E25", f"gaps[{i}].req={req!r} 不在 requirements 里")
                else:
                    gap_reqs.add(req)
                if bad(gap.get("reason")):
                    err("E25", f"gaps[{i}] 缺 reason（为什么没覆盖）")
                if bad(gap.get("owner")):
                    err("E25", f"gaps[{i}] 缺 owner（谁认领这个缺口）")
            for req in sorted(req_set - covered_reqs - gap_reqs):
                err("E25", f"需求 {req} 既没有被覆盖也没有进 gaps")
            runs_log = ledger.get("runs")
            if runs_log is not None:
                if not isinstance(runs_log, list) or not runs_log:
                    err("E25", "coverage_ledger.runs 写了就必须是非空数组")
                else:
                    for i, entry in enumerate(runs_log):
                        if not isinstance(entry, dict):
                            err("E25", f"runs[{i}] 不是对象")
                            continue
                        if bad(entry.get("cmd")):
                            err("E25", f"runs[{i}] 缺 cmd（复跑命令）")
                        code_rc = entry.get("exit_code")
                        if not isinstance(code_rc, int) or isinstance(code_rc, bool):
                            err("E25", f"runs[{i}].exit_code 必须是整数")
                        fp = entry.get("output_fingerprint")
                        if not isinstance(fp, str) or len(fp.strip()) < 8:
                            err("E25", f"runs[{i}].output_fingerprint 缺失或过短（至少 8 字符哈希/指纹）")

    # E26 测试质量（可选块 test_quality：负样本校验、降标留痕、恒真断言扫描）
    tq = run.get("test_quality")
    if tq is not None:
        if not isinstance(tq, dict):
            err("E26", "test_quality 必须是对象")
        else:
            neg = tq.get("negative_checks")
            if not isinstance(neg, list) or not neg:
                err("E26", "test_quality.negative_checks 必须非空（至少一条注入坏值应被拒的负样本）")
            else:
                for i, entry in enumerate(neg):
                    if not isinstance(entry, dict):
                        err("E26", f"negative_checks[{i}] 不是对象")
                        continue
                    for key in ("id", "scenario", "expected_verdict", "observed_verdict", "evidence"):
                        if bad(entry.get(key)):
                            err("E26", f"negative_checks[{i}] 缺 {key}")
                    exp, obs = entry.get("expected_verdict"), entry.get("observed_verdict")
                    if not bad(exp) and exp not in ("fail", "blocked"):
                        err("E26", f"negative_checks[{i}].expected_verdict 必须是 fail/blocked（负样本应被拒）")
                    if not bad(exp) and not bad(obs) and exp != obs:
                        err("E26", f"negative_checks[{i}] 负样本未被拒：期望 {exp}，实际 {obs}（测试过松/恒真）")
            ts = tq.get("tautology_scan")
            if not isinstance(ts, dict):
                err("E26", "test_quality.tautology_scan 必须是对象 {checked, found, findings}（恒真断言扫描记录）")
            else:
                checked = ts.get("checked")
                found = ts.get("found")
                findings = ts.get("findings")
                if not isinstance(checked, int) or isinstance(checked, bool) or checked <= 0:
                    err("E26", "tautology_scan.checked 必须是正整数（扫了多少条断言）")
                if not isinstance(found, int) or isinstance(found, bool) or found < 0:
                    err("E26", "tautology_scan.found 必须是非负整数")
                if not isinstance(findings, list):
                    err("E26", "tautology_scan.findings 必须是数组（每条 found 一项）")
                elif isinstance(found, int) and not isinstance(found, bool) and found != len(findings):
                    err("E26", f"tautology_scan.found={found} 与 findings 条数 {len(findings)} 不一致")
                elif verdict == "pass" and found:
                    unfixed = [f.get("item") for f in findings if not (isinstance(f, dict) and f.get("fixed") is True)]
                    if unfixed:
                        err("E26", f"恒真断言未清零却放行：{unfixed}（release 不得 pass）")
            lowered = tq.get("lowered_bar")
            if lowered is not None:
                if not isinstance(lowered, list):
                    err("E26", "test_quality.lowered_bar 必须是数组")
                else:
                    for i, entry in enumerate(lowered):
                        if not isinstance(entry, dict):
                            err("E26", f"lowered_bar[{i}] 不是对象")
                            continue
                        for key in ("from", "to", "reason", "approved_by"):
                            if bad(entry.get(key)):
                                err("E26", f"lowered_bar[{i}] 缺 {key}（降标必须留痕：原标准/新标准/原因/批准人）")

    # E27 交互预算对账（可选块 ux_budget：承诺→实测→判定→去向；写不出测法不得当达标）
    ux = run.get("ux_budget")
    if ux is not None:
        if not isinstance(ux, dict):
            err("E27", "ux_budget 必须是对象")
        else:
            commitments = ux.get("commitments")
            if not isinstance(commitments, list) or not commitments:
                err("E27", "ux_budget.commitments 必须非空（逐条承诺×目标×实测×判定）")
            else:
                for i, entry in enumerate(commitments):
                    if not isinstance(entry, dict):
                        err("E27", f"commitments[{i}] 不是对象")
                        continue
                    for key in ("id", "metric", "target", "measured", "source"):
                        if bad(entry.get(key)):
                            err("E27", f"commitments[{i}] 缺 {key}")
                    v = entry.get("verdict")
                    if v not in ("hit", "miss", "unverified"):
                        err("E27", f"commitments[{i}].verdict 必须是 hit/miss/unverified：{v!r}")
                    if v == "unverified" and bad(entry.get("reason")):
                        err("E27", f"commitments[{i}] 未测必须写 reason（为什么未测＋补测时间），不得当达标")
                    if v == "miss" and bad(entry.get("disposition")):
                        err("E27", f"commitments[{i}] 未达必须写 disposition（接受/退回/backlog 去向）")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    try:
        from test_review import memory_errors

        for code, message in memory_errors():
            err(code, message)
    except Exception as exc:  # noqa: BLE001
        err("E31", f"记忆账本检查未能运行：{exc}")
    return errors


# ---------------------------------------------------------------- selftest

def _good(root: Path) -> Path:
    run_dir = root / "good"
    run_dir.mkdir()
    run = {
        "id": "RUN-20261208-001",
        "mode": "T2",
        "schema": 3,
        "executor": "tester-A",
        "authorization": {"by": "业务负责人", "scope": "PMS 测试环境，读写测试数据",
                          "allow": ["模拟点击", "只读查库"], "forbid": ["删除数据", "改配置"],
                          "granted_at": "2026-12-08", "valid_rounds": 3},
        "object": {"name": "demo 系统", "profile": "P1", "build": "v0.12.13", "scope": "登录与导出"},
        "started_at": "2026-12-08T10:00:00+08:00",
        "fact_sources": ["Project 基准", "缺陷回归"],
        "exit_conditions": ["S0/S1 清零或出现不可逆风险即停"],
        "not_doing": [{"item": "压测", "reason": "本轮不测性能"}],
        "gates": {"G-T0": "pass", "G-T1": "pass", "G-T2": "pass", "G-T3": "pending"},
        "roles": [{"id": "admin", "role": "管理员"}, {"id": "approver", "role": "审批人"}],
        "items": [
            {"id": "IT-001", "title": "登录成功", "method": "UI 点击", "role": "admin", "channels": ["C1"],
             "expected": "进入首页", "actual": "进入首页", "status": "pass", "severity": "S2",
             "attribution": "unknown",
             "evidence": [{"level": "E1", "kind": "截图", "ref": "shots/001.png"}]},
            {"id": "IT-002", "title": "导出金额与库不一致", "method": "接口+落库比对", "role": "admin", "channels": ["C2", "C3"],
             "expected": "导出合计=库内合计", "actual": "导出 100，库内 90", "status": "fail", "severity": "S1",
             "attribution": {"type": "impl", "evidence": "接口返回 100，库内 SUM=90（见 evidence ref）"},
             "evidence": [{"level": "E2", "kind": "响应+SQL 结果", "ref": "evidence/it002.json",
                           "replay": "curl -s .../export && sqlite3 db 'select sum(amount) from t'"}]},
            {"id": "IT-003", "title": "审批详情有加签按钮", "method": "多角色 UI 点击", "role": "approver", "channels": ["C1", "C6"],
             "expected": "审批详情操作区可见加签按钮", "actual": "操作区无按钮，仅流程设计器有配置",
             "status": "partial", "severity": "S2", "attribution": "product",
             "attribution_evidence": "需求要求审批页可达，实测入口不在审批详情",
             "partial_reason": "已验审批详情入口不可达；未验流程设计器配置后是否生效",
             "evidence": [{"level": "E1", "kind": "截图", "ref": "shots/003.png"}]},
        ],
        "recheck": {"reviewer": "tester-B", "basis": ["raw", "gate", "business"], "verdict": "pass",
                    "findings": ["回读 raw 截图与库表一致"]},
        "carryover": [{"from_run": "RUN-20261201-000", "item_id": "IT-009", "severity": "S2",
                       "status": "fail", "disposition": "retest"}],
        "numbers": {"items_total": 3, "pass": 1, "fail": 1, "partial": 1, "blocked": 0, "not_run": 0, "flaky": 0,
                    "S0": 0, "S1": 1, "S2": 2, "S3": 0},
        "release": {"verdict": "fail", "reason": "S1 未收敛", "owner": "impl-owner"},
    }
    (run_dir / "run.json").write_text(json.dumps(run, ensure_ascii=False, indent=2), encoding="utf-8")
    summary = {"run_id": run["id"], "mode": run["mode"], "numbers": run["numbers"],
               "release": {"verdict": "fail"}, "generated_from": "run.json"}
    (run_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return run_dir


def _mutate(good: Path, root: Path, name: str, fn) -> Path:
    target = root / name
    shutil.copytree(good, target)
    fn(target)
    return target


def selftest() -> int:
    root = Path(tempfile.mkdtemp(prefix="jujing-test-selftest-"))
    failures: list[str] = []
    try:
        good = _good(root)

        mem = root / "memory"
        mem.mkdir()
        (mem / "VERSION").write_text("0.1.0\n", encoding="utf-8")
        (mem / "wal.jsonl").write_text(json.dumps({"date": "2026-12-08", "text": "教训"}, ensure_ascii=False) + "\n", encoding="utf-8")
        (mem / "sessions.jsonl").write_text(json.dumps({"date": "2026-12-08", "project": "demo", "review_due": "2099-01-01", "outcome": None}, ensure_ascii=False) + "\n", encoding="utf-8")
        (mem / "version-log.jsonl").write_text(json.dumps({"version": "0.1.0", "date": "2026-12-08", "change": "x", "case": "y"}, ensure_ascii=False) + "\n", encoding="utf-8")
        os.environ["JUJING_TEST_DATA"] = str(mem)

        errors = check(good)
        if errors:
            failures.append("好样本应全绿，实际：" + "；".join(errors))

        def edit_run(fn):
            def inner(target: Path) -> None:
                path = target / "run.json"
                run = json.loads(path.read_text(encoding="utf-8"))
                fn(run)
                path.write_text(json.dumps(run, ensure_ascii=False, indent=2), encoding="utf-8")
            return inner

        def _ledger():
            return {"requirements": ["REQ-01", "REQ-02", "REQ-03"],
                    "covered": [{"req": "REQ-01", "item": "IT-001", "channel": "C1"},
                                {"req": "REQ-02", "item": "IT-002", "channel": "C2"},
                                {"req": "REQ-03", "item": "IT-003", "channel": "C1"}],
                    "gaps": [],
                    "runs": [{"cmd": "pytest -q", "exit_code": 0, "output_fingerprint": "sha256:abcdef12"}]}

        def _tq():
            return {"negative_checks": [{"id": "N1", "scenario": "导出合计注入假数应判 fail",
                                         "expected_verdict": "fail", "observed_verdict": "fail",
                                         "evidence": "neg-01.txt"}],
                    "tautology_scan": {"checked": 12, "found": 0, "findings": []},
                    "lowered_bar": []}

        def _ux():
            return {"commitments": [{"id": "UX-1", "metric": "主任务点击数", "target": "≤3",
                                      "measured": "3", "source": "埋点", "verdict": "hit"}]}

        def with_ledger(fn):
            def inner(r):
                ledger_obj = _ledger()
                fn(ledger_obj)
                r["coverage_ledger"] = ledger_obj
            return edit_run(inner)

        def with_tq(fn):
            def inner(r):
                tq_obj = _tq()
                fn(tq_obj)
                r["test_quality"] = tq_obj
            return edit_run(inner)

        def with_ux(fn):
            def inner(r):
                ux_obj = _ux()
                fn(ux_obj)
                r["ux_budget"] = ux_obj
            return edit_run(inner)

        def covered_by_unrun(r):
            r["coverage_ledger"] = _ledger()
            r["items"][0]["status"] = "not_run"

        def tautology_unfixed_but_pass(r):
            q = _tq()
            q["tautology_scan"] = {"checked": 12, "found": 1,
                                   "findings": [{"item": "IT-001 断言 a==a", "fixed": False}]}
            r["test_quality"] = q
            r["release"]["verdict"] = "pass"
        cases = [
            ("E01", "run.json 非法 JSON", lambda t: (t / "run.json").write_text("{oops", encoding="utf-8")),
            ("E02", "缺 release", edit_run(lambda r: r.pop("release"))),
            ("E03", "mode 非法", edit_run(lambda r: r.update(mode="T9"))),
            ("E04", "门跳跃", edit_run(lambda r: r["gates"].update({"G-T1": "pending", "G-T2": "pass"}))),
            ("E05", "条目缺通道", edit_run(lambda r: r["items"][0].pop("channels"))),
            ("E06", "S1 单通道", edit_run(lambda r: r["items"][1].update(channels=["C2"]))),
            ("E07", "blocked 无原因", edit_run(lambda r: r["items"][0].update(status="blocked"))),
            ("E09", "有 S1 却放行", edit_run(lambda r: r["release"].update(verdict="pass"))),
            ("E10", "归属无证据（对象形缺 evidence）", edit_run(lambda r: r["items"][1]["attribution"].update({"evidence": ""}))),
            ("E05", "归属字符串非法", edit_run(lambda r: r["items"][0].update(attribution="dev"))),
            ("E11", "失败无重放", edit_run(lambda r: r["items"][1]["evidence"][0].pop("replay"))),
            ("E12", "flaky 只观察到 1 次", edit_run(lambda r: r["items"][0].update(status="flaky", observed=1, total=1))),
            ("E13", "判官未校准", edit_run(lambda r: r["items"][0]["channels"].append("C12"))),
            ("E14", "数字与实际不符", edit_run(lambda r: r["numbers"].update({"pass": 0}))),
            ("E08", "summary 与 run 不一致", lambda t: (t / "summary.json").write_text(
                json.dumps({"run_id": "RUN-20261208-001", "numbers": {"items_total": 9}, "release": {"verdict": "fail"}}, ensure_ascii=False), encoding="utf-8")),
            ("E06", "证据是字符串", edit_run(lambda r: r["items"][0].update(evidence="see log"))),
            ("E13", "校准值越界", edit_run(lambda r: (r["items"][0]["channels"].append("C12"),
                                                     r.update(assessment={"calibration": {"tpr": 2.0, "tnr": 0.8, "sample": 40}})))),
            ("E15", "G-T3 pass 无验收件", edit_run(lambda r: r["gates"].update({"G-T3": "pass"}))),
            ("E16", "schema 2 没写退出条件", edit_run(lambda r: (r.update(schema=2), r.pop("exit_conditions")))),
            ("E17", "schema 2 的不测项没有理由", edit_run(lambda r: r.update(
                schema=2, exit_conditions=["做完即停"], not_doing=[{"item": "HTML 报告"}]))),
            ("E18", "授权载体缺失", edit_run(lambda r: r.pop("authorization"))),
            ("E18", "禁止动作清单为空", edit_run(lambda r: r["authorization"].update({"forbid": []}))),
            ("E18", "授权复用轮数为 0", edit_run(lambda r: r["authorization"].update({"valid_rounds": 0}))),
            ("E19", "被测版本号缺失", edit_run(lambda r: r["object"].pop("build"))),
            ("E20", "缺执行者", edit_run(lambda r: r.pop("executor"))),
            ("E21", "二次校验员等于执行者", edit_run(lambda r: r["recheck"].update({"reviewer": "tester-A"}))),
            ("E21", "二次校验未回读原始证据", edit_run(lambda r: r["recheck"].update({"basis": ["gate"]}))),
            ("E22", "遗留项豁免无 owner", edit_run(lambda r: r["carryover"][0].update({"disposition": "waived"}))),
            ("E22", "仍有未复测 S1 却 pass", edit_run(lambda r: (
                r["carryover"].clear(),
                r["carryover"].append({"from_run": "RUN-20261201-000", "item_id": "IT-002", "severity": "S1",
                                       "status": "fail", "disposition": "retest"}),
                r["release"].update({"verdict": "pass"})))),
            ("E23", "用例角色不在矩阵", edit_run(lambda r: r["items"][0].update({"role": "ghost"}))),
            ("E24", "partial 缺说明", edit_run(lambda r: r["items"][2].pop("partial_reason"))),
            ("E25", "覆盖账本引用未知需求", with_ledger(lambda l: l["covered"].append({"req": "REQ-99", "item": "IT-001", "channel": "C1"}))),
            ("E25", "需求既无覆盖也无缺口", with_ledger(lambda l: l["covered"].pop())),
            ("E25", "缺口缺 owner", with_ledger(lambda l: l["gaps"].append({"req": "REQ-03", "reason": "未测性能", "owner": ""}))),
            ("E25", "覆盖指向未执行用例", edit_run(covered_by_unrun)),
            ("E25", "复跑记录缺输出指纹", with_ledger(lambda l: l["runs"][0].update({"output_fingerprint": ""}))),
            ("E26", "负样本校验为空", with_tq(lambda q: q.update({"negative_checks": []}))),
            ("E26", "负样本未被拒", with_tq(lambda q: q["negative_checks"][0].update({"observed_verdict": "pass"}))),
            ("E26", "恒真扫描 checked=0", with_tq(lambda q: q["tautology_scan"].update({"checked": 0}))),
            ("E26", "恒真扫描计数不符", with_tq(lambda q: q["tautology_scan"].update({"found": 2}))),
            ("E26", "恒真断言未清零却放行", edit_run(tautology_unfixed_but_pass)),
            ("E26", "降标无批准人", with_tq(lambda q: q.update({"lowered_bar": [{"from": "S1 清零", "to": "S1 可豁免", "reason": "赶上线", "approved_by": ""}]}))),
            ("E27", "交互预算为空", with_ux(lambda u: u.update({"commitments": []}))),
            ("E27", "交互预算判定非法", with_ux(lambda u: u["commitments"][0].update({"verdict": "maybe"}))),
            ("E27", "未测无 reason", with_ux(lambda u: u["commitments"][0].update({"verdict": "unverified"}))),
            ("E27", "未达无去向", with_ux(lambda u: u["commitments"][0].update({"verdict": "miss"}))),
        ]

        full_case = root / "good-full"
        shutil.copytree(good, full_case)
        full_run_path = full_case / "run.json"
        full_run = json.loads(full_run_path.read_text(encoding="utf-8"))
        full_run["coverage_ledger"] = _ledger()
        full_run["test_quality"] = _tq()
        full_run["ux_budget"] = _ux()
        full_run_path.write_text(json.dumps(full_run, ensure_ascii=False, indent=2), encoding="utf-8")
        full_errors = check(full_case)
        if full_errors:
            failures.append("带 coverage_ledger/test_quality/ux_budget 三块的好样本应全绿，实际：" + "；".join(full_errors))
        for index, (expected, name, fn) in enumerate(cases):
            target = _mutate(good, root, f"bad-{index:02d}-{expected}", fn)
            codes = {e.split()[0] for e in check(target)}
            if expected not in codes:
                failures.append(f"坏样本「{name}」应报 {expected}，实际 {sorted(codes) or '全绿'}")

        pristine = {p.name: p.read_text(encoding="utf-8") for p in mem.iterdir()}

        def reset_memory() -> None:
            for name, text in pristine.items():
                (mem / name).write_text(text, encoding="utf-8")

        memory_cases = [
            ("E31", "记忆账本缺失", lambda: (mem / "sessions.jsonl").unlink()),
            ("E32", "到期未复盘", lambda: (mem / "sessions.jsonl").write_text(
                json.dumps({"date": "2026-01-01", "project": "demo", "review_due": "2000-01-01", "outcome": None}, ensure_ascii=False) + "\n", encoding="utf-8")),
            ("E33", "棘轮断档", lambda: (mem / "version-log.jsonl").write_text(
                json.dumps({"version": "0.0.9", "date": "2026-01-01", "change": "x", "case": "y"}, ensure_ascii=False) + "\n", encoding="utf-8")),
        ]
        for expected, name, fn in memory_cases:
            reset_memory()
            fn()
            codes = {e.split()[0] for e in check(good)}
            if expected not in codes:
                failures.append(f"坏样本「{name}」应报 {expected}，实际 {sorted(codes) or '全绿'}")
        reset_memory()
    finally:
        os.environ.pop("JUJING_TEST_DATA", None)
        shutil.rmtree(root, ignore_errors=True)

    if failures:
        for failure in failures:
            print(f"[selftest] FAIL {failure}")
        return 1
    print(f"[selftest] PASS 好样本全绿；{len(cases) + len(memory_cases)} 个坏样本全部按预期变红")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="聚鲸测试门禁")
    parser.add_argument("target", nargs="?", help="run 目录或 run.json")
    parser.add_argument("--report", action="store_true", help="只报告，不改退出码")
    parser.add_argument("--selftest", action="store_true", help="坏样本必须全红、好样本必须全绿")
    args = parser.parse_args()
    if args.selftest:
        return selftest()
    if not args.target:
        parser.error("需要 run 目录或 run.json（或 --selftest）")
    errors = check(Path(args.target))
    for item in errors:
        print(f"[gate] FAIL {item}")
    if not errors:
        print("[gate] PASS run.json 与 summary 一致，证据与放行复算通过")
        return 0
    return 0 if args.report else 1


if __name__ == "__main__":
    raise SystemExit(main())
