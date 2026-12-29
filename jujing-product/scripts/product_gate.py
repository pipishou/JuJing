#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""聚鲸产品门禁：复算 docs/产品/<slug>/ 的四道门与自己的一致性。

用法:
  python scripts/product_gate.py <项目目录>            # 检查，红则 exit 1
  python scripts/product_gate.py <项目目录> --report    # 只报告不改退出码
  python scripts/product_gate.py --selftest            # 坏样本必须全红、好样本必须全绿

判定源: <项目目录>/product.json。三份 md 与 04-JHC.md 与它一致；不一致时报错，不自动改。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

GATES = ("G-P0", "G-P1", "G-P2", "G-P3")
GATE_VALUES = {"pass", "fail", "pending"}
SCENES = {"0-1", "feature", "iteration"}
MODES = {"M1", "M2", "M3"}
REQUIRED_KEYS = ("slug", "title", "version", "updated", "scene_type", "mode", "gates",
                 "evidence", "unknowns", "not_doing", "acceptance", "baseline", "ai_powered", "numbers", "business")
PLACEHOLDERS = {"", "-", "无", "暂无", "暂定", "待定", "todo", "tbd", "xxx", "n/a", "na", "待补充"}
VACUOUS_CHECK = {"测试通过", "通过测试", "符合预期", "功能正常", "体验流畅", "性能达标", "见文档", "参照文档", "ok", "pass", "按需"}
AI_LEVELS = {"draft", "act_notify", "approve", "never"}
SEVERITIES = {"S0", "S1", "S2"}
INLINE_GAP = re.compile(r"\[待补充([:：]\s*([^\]]*))?\]")
PCT = re.compile(r"(?<![\w.])(\d+(?:\.\d+)?)\s*%")
MONEY = re.compile(r"¥\s*(\d[\d,]*(?:\.\d+)?)")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
URL = re.compile(r"^https?://\S+")
JHC_KEYS = ("id", "version", "date", "from", "to", "goal", "user", "acceptance", "scope",
            "not_doing", "basis", "assumptions", "open_questions", "artifacts", "gate", "next")
PLAN_SECTIONS = ("## 拍板件", "## 参考与对标", "## 架构", "## 数据", "## 接口", "## 里程碑", "## 成本", "## 风险")
INSIGHT_SECTIONS = ("## 目标用户", "## 业务洞察", "## 证据", "## 反证信号")
DEPTH_LEVELS = {"D1", "D2", "D3", "D4", "D5", "D6"}
SHAPE_SECTIONS = ("## 不做什么", "## 验收", "## 基线")
# v0.4.0（P-15/P-16/P-17）可选块：orchestration / benchmarks / screenshots
STAGE_WORDS = {"已有", "本轮做", "后置", "不做", "待确认"}
INTEGRATION_MODES = {"API", "事件", "CDC", "文件"}
STEP_KINDS = {"system", "ai", "human_sign", "writeback", "compensate"}
BENCH_KINDS = {"standard", "national-standard", "vendor", "case"}
BENCH_SOURCE_PREFIX = ("文号:", "标准:", "内部:", "site:")
SHOT_CANNOT = ("谁在用", "用得多不多", "数据准不准", "是否已废弃")
SHOT_REDACTIONS = {"done", "none_needed"}


def bad(value: object) -> bool:
    return str(value or "").strip().lower() in PLACEHOLDERS


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig") if path.exists() else ""


def parse_jhc(text: str) -> dict[str, object]:
    match = re.search(r"```ya?ml\n(.*?)```", text, re.S)
    body = match.group(1) if match else text
    out: dict[str, object] = {}
    key = None
    for line in body.splitlines():
        top = re.match(r"^([a-z_]+):\s*(.*)$", line)
        if top:
            key, value = top.group(1), top.group(2).strip()
            out[key] = value if value else []
            continue
        item = re.match(r"^\s+-\s+(.*)$", line)
        if item and key:
            if not isinstance(out.get(key), list):
                out[key] = []
            out[key].append(item.group(1).strip())
    return out


def _check_extensions(card: dict, err) -> None:
    """v0.4.0 可选块：orchestration（E34）/ benchmarks（E35）/ screenshots（E36）。未写不判，写了即判。"""
    orch = card.get("orchestration")
    if isinstance(orch, dict) and orch:
        caps = orch.get("capabilities")
        if not isinstance(caps, list) or not caps:
            err("E34", "orchestration.capabilities 至少一条（能力地图只画名词：有没有/做不做/谁做）")
        else:
            for i, c in enumerate(caps, 1):
                if not isinstance(c, dict):
                    err("E34", f"orchestration.capabilities[{i}] 不是对象")
                    continue
                for f in ("id", "name", "owner"):
                    if bad(c.get(f)):
                        err("E34", f"orchestration.capabilities[{i}] 缺 {f}")
                if c.get("state") not in STAGE_WORDS:
                    err("E34", f"orchestration.capabilities[{i}].state 须为 {sorted(STAGE_WORDS)} 之一")
        ifs = orch.get("interfaces")
        if not isinstance(ifs, list) or not ifs:
            err("E34", "orchestration.interfaces 至少一条契约（源/目标/对象/方式/主数据归属/状态）")
        else:
            seen: set[str] = set()
            for i, it in enumerate(ifs, 1):
                if not isinstance(it, dict):
                    err("E34", f"orchestration.interfaces[{i}] 不是对象")
                    continue
                for f in ("id", "from", "to", "object", "truth_owner"):
                    if bad(it.get(f)):
                        err("E34", f"orchestration.interfaces[{i}] 缺 {f}")
                if it.get("mode") not in INTEGRATION_MODES:
                    err("E34", f"orchestration.interfaces[{i}].mode 须为 {sorted(INTEGRATION_MODES)} 之一")
                if it.get("status") not in STAGE_WORDS:
                    err("E34", f"orchestration.interfaces[{i}].status 须为 {sorted(STAGE_WORDS)} 之一（待建接口不许画成既有）")
                if not bad(it.get("from")) and it.get("from") == it.get("to"):
                    err("E34", f"orchestration.interfaces[{i}] from 与 to 相同：系统内调用不是系统间契约")
                iid = str(it.get("id") or "")
                if iid and iid in seen:
                    err("E34", f"orchestration.interfaces[{i}] id 重复：{iid}")
                seen.add(iid)
        flows = orch.get("flows")
        if not isinstance(flows, list) or not flows:
            err("E34", "orchestration.flows 至少一条端到端编排（谁驱动、在哪停、谁签字、失败怎么办）")
        else:
            for i, fl in enumerate(flows, 1):
                if not isinstance(fl, dict):
                    err("E34", f"orchestration.flows[{i}] 不是对象")
                    continue
                for f in ("id", "name", "driver"):
                    if bad(fl.get(f)):
                        err("E34", f"orchestration.flows[{i}] 缺 {f}")
                steps = fl.get("steps")
                if not isinstance(steps, list) or len(steps) < 3:
                    err("E34", f"orchestration.flows[{i}].steps 至少 3 步")
                    continue
                signed = False
                wrote = False
                for j, st in enumerate(steps, 1):
                    if not isinstance(st, dict):
                        err("E34", f"orchestration.flows[{i}].steps[{j}] 不是对象")
                        continue
                    kind = st.get("kind")
                    if kind not in STEP_KINDS:
                        err("E34", f"orchestration.flows[{i}].steps[{j}].kind 须为 {sorted(STEP_KINDS)} 之一")
                    for f in ("actor", "what"):
                        if bad(st.get(f)):
                            err("E34", f"orchestration.flows[{i}].steps[{j}] 缺 {f}")
                    if kind == "human_sign":
                        signed = True
                    elif kind == "writeback":
                        wrote = True
                        if not signed:
                            err("E34", f"orchestration.flows[{i}] 第 {j} 步回写之前没有人工签字：AI 或系统跳过人直接写业务库=0")
                        signed = False
                if wrote and bad(fl.get("compensation")):
                    err("E34", f"orchestration.flows[{i}] 有回写就必须写 compensation（失败补偿路径）")
        scales = orch.get("scales")
        if not isinstance(scales, dict):
            err("E34", "orchestration.scales 必填：coupling/consistency/traceability/resilience 四把尺")
        else:
            for k in ("coupling", "consistency", "traceability", "resilience"):
                if bad(scales.get(k)):
                    err("E34", f"orchestration.scales 缺 {k}（耦合/一致/可追溯/弹性）")
        views = orch.get("views")
        if views is not None:
            if not isinstance(views, list) or not views or any(v not in {"V1", "V2", "V3", "V4"} for v in views):
                err("E34", "orchestration.views 只能是 V1/V2/V3/V4 的非空列表")
    elif "orchestration" in card and orch is not None and not isinstance(orch, dict):
        err("E34", "orchestration 必须是对象")

    bench = card.get("benchmarks")
    if isinstance(bench, list) and bench:
        for i, b in enumerate(bench, 1):
            if not isinstance(b, dict):
                err("E35", f"benchmarks[{i}] 不是对象")
                continue
            for f in ("name", "borrow", "boundary"):
                if bad(b.get(f)):
                    err("E35", f"benchmarks[{i}] 缺 {f}（写清抄什么/不抄什么/边界）")
            if b.get("kind") not in BENCH_KINDS:
                err("E35", f"benchmarks[{i}].kind 须为 {sorted(BENCH_KINDS)} 之一（标准/国标/厂商/案例）")
            src = str(b.get("source") or "")
            if bad(src):
                err("E35", f"benchmarks[{i}] 缺 source（URL，或 文号:/标准:/内部:/site: 前缀）")
            elif src.startswith("http") and not URL.match(src):
                err("E35", f"benchmarks[{i}].source 不是合法 URL：{src[:40]}")
            elif not src.startswith("http") and not src.startswith(BENCH_SOURCE_PREFIX):
                err("E35", f"benchmarks[{i}].source 须是 URL 或带 文号:/标准:/内部:/site: 前缀")
            if b.get("scope") == "system_list":
                err("E35", f"benchmarks[{i}].scope=system_list：对标只扩能力目录，不扩本轮系统清单")
            if b.get("maturity_claim"):
                err("E35", f"benchmarks[{i}] 不得写 maturity_claim：没有评估不算级")
    elif "benchmarks" in card and bench is not None and not isinstance(bench, list):
        err("E35", "benchmarks 必须是数组")

    shots = card.get("screenshots")
    if isinstance(shots, list) and shots:
        seen_s: set[str] = set()
        for i, s in enumerate(shots, 1):
            if not isinstance(s, dict):
                err("E36", f"screenshots[{i}] 不是对象")
                continue
            for f in ("id", "file", "system", "module", "screen"):
                if bad(s.get(f)):
                    err("E36", f"screenshots[{i}] 缺 {f}")
            sid = str(s.get("id") or "")
            if sid and sid in seen_s:
                err("E36", f"screenshots[{i}] id 重复：{sid}")
            seen_s.add(sid)
            proves = s.get("proves")
            if not isinstance(proves, list) or not proves or any(bad(p) for p in proves):
                err("E36", f"screenshots[{i}].proves 至少一条：这张截图能证明什么")
            cannot = s.get("cannot")
            joined = " ".join(str(x) for x in cannot) if isinstance(cannot, list) else ""
            missing = [q for q in SHOT_CANNOT if q not in joined]
            if missing:
                err("E36", f"screenshots[{i}].cannot 必须写明不能证明：{missing}（有≠用得好）")
            if not DATE.match(str(s.get("captured") or "")):
                err("E36", f"screenshots[{i}].captured 须为 YYYY-MM-DD")
            if s.get("redaction") not in SHOT_REDACTIONS:
                err("E36", f"screenshots[{i}].redaction 须为 {sorted(SHOT_REDACTIONS)} 之一")
    elif "screenshots" in card and shots is not None and not isinstance(shots, list):
        err("E36", "screenshots 必须是数组")


def check(proj: Path) -> list[str]:
    errors: list[str] = []

    def err(code: str, msg: str) -> None:
        errors.append(f"{code} {msg}")

    source = proj / "product.json"
    if not source.exists():
        return ["E01 product.json 不存在（判定源缺失）"]
    try:
        card = json.loads(source.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        return [f"E01 product.json 不是合法 JSON：{exc}"]

    missing = [k for k in REQUIRED_KEYS if k not in card]
    if missing:
        err("E02", f"product.json 缺键：{missing}")
    if card.get("scene_type") not in SCENES:
        err("E03", f"scene_type 非法：{card.get('scene_type')!r}（应为 {sorted(SCENES)}）")
    if card.get("mode") not in MODES:
        err("E03", f"mode 非法：{card.get('mode')!r}")

    gates = card.get("gates") or {}
    if set(gates) != set(GATES):
        err("E04", f"gates 必须恰好是 {GATES}，实际 {sorted(gates)}")
    for name, value in gates.items():
        if value not in GATE_VALUES:
            err("E04", f"{name} 的值非法：{value!r}")

    evidence = card.get("evidence") or []
    for i, item in enumerate(evidence, 1):
        if not isinstance(item, dict):
            err("E05", f"evidence[{i}] 不是对象")
            continue
        for field in ("claim", "source", "locator", "date", "hand"):
            if bad(item.get(field)):
                err("E05", f"evidence[{i}] 缺 {field}")
        if item.get("source") == "web" and not URL.match(str(item.get("locator", ""))):
            err("E05", f"evidence[{i}] source=web 但 locator 不是 http(s) URL")
        if not DATE.match(str(item.get("date", ""))):
            err("E05", f"evidence[{i}] date 不是 YYYY-MM-DD")
        if item.get("hand") not in ("primary", "secondary"):
            err("E05", f"evidence[{i}] hand 必须是 primary/secondary")

    for i, item in enumerate(card.get("unknowns") or [], 1):
        if not isinstance(item, dict) or any(bad(item.get(k)) for k in ("gap", "impact", "default")):
            err("E12", f"unknowns[{i}] 必须写清 gap/impact/default（推断要自报）")

    business = card.get("business")
    if not isinstance(business, dict) or not business:
        err("E23", "business 为空：业务视角至少要写买家、用户、流程与例外（见 references/business-depth.md）")
    else:
        buyers = business.get("buyers") or []
        if not buyers or any(not isinstance(b, dict) or any(bad(b.get(k)) for k in ("role", "pays", "signs")) for b in buyers):
            err("E23", "business.buyers 至少一条，每条写 role/pays/signs（谁付钱、谁签字）")
        users = business.get("users") or []
        if not users or any(not isinstance(u, dict) or any(bad(u.get(k)) for k in ("role", "job")) for u in users):
            err("E23", "business.users 至少一条，每条写 role/job")
        steps = business.get("process") or []
        if len(steps) < 3 or any(not isinstance(s, dict) or any(bad(s.get(k)) for k in ("step", "actor", "pain", "workaround")) for s in steps):
            err("E24", "business.process 至少 3 步，每步写 step/actor/pain/workaround（现状替代）")
        exceptions = business.get("exceptions") or []
        if not exceptions or any(not isinstance(x, dict) or any(bad(x.get(k)) for k in ("case", "handling")) for x in exceptions):
            err("E24", "business.exceptions 至少一条，写 case/handling（例外是业务深度的试金石）")
        value = business.get("value") or {}
        if any(bad(value.get(k)) for k in ("formula", "unit")):
            err("E25", "business.value 要写 formula/unit（价值公式与单位）")
        economics = business.get("unit_economics") or {}
        if any(bad(economics.get(k)) for k in ("price", "cost_per_unit", "payback")):
            err("E25", "business.unit_economics 要写 price/cost_per_unit/payback")
        constraints = business.get("constraints")
        if not isinstance(constraints, dict) or any(k not in constraints for k in ("compliance", "org", "data")):
            err("E26", "business.constraints 三键 compliance/org/data 必填（无则写「无」并说明）")
        depth = business.get("depth") or {}
        if depth.get("level") not in DEPTH_LEVELS:
            err("E27", f"business.depth.level 应为 {sorted(DEPTH_LEVELS)}")
        ids = depth.get("evidence") or []
        known = {e.get("id") for e in evidence if isinstance(e, dict)}
        if not ids or any(i not in known for i in ids):
            err("E27", "business.depth.evidence 必须是已登记的 evidence id")
        if gates.get("G-P1") == "pass" and depth.get("level") in ("D1", "D2"):
            err("E27", "G-P1=pass 但业务深度只有 D1/D2：至少到 D3（流程与例外被验证）")
        if gates.get("G-P2") == "pass" and depth.get("level") == "D1":
            err("E27", "G-P2=pass 但业务深度只有 D1：定形前至少 D2（流程与例外成形）")
        if gates.get("G-P3") == "pass" and depth.get("level") in ("D1", "D2"):
            err("E27", "G-P3=pass 但业务深度只有 D1/D2：方案阶段至少 D3（流程与例外被验证）")
        if depth.get("level") in ("D4", "D5", "D6"):
            by_id = {e.get("id"): e.get("source") for e in evidence if isinstance(e, dict)}
            if not any(by_id.get(i) in ("interview", "data") for i in ids):
                err("E27", "业务深度 D4 以上至少一条 interview/data 证据（例外与口径不能只靠文档）")

        readiness = business.get("readiness")
        if not isinstance(readiness, dict):
            err("E28", "business.readiness 缺失：数据在不在、给不给你、能不能动 三件都要答")
        else:
            if readiness.get("data_level") not in ("A", "B", "C"):
                err("E28", "readiness.data_level 应为 A/B/C")
            if not isinstance(readiness.get("permitted"), bool):
                err("E28", "readiness.permitted 必须是布尔（有许可＝true）")
            elif readiness.get("permitted") is False and bad(readiness.get("permit_basis")):
                err("E28", "readiness.permitted=false 必须写 permit_basis（凭据/找谁谈），先谈许可再谈技术")
            risk = readiness.get("change_risk") or {}
            if any(k not in risk or risk.get(k) in (None, "") for k in ("canary", "rollback", "last_incident")):
                err("E28", "readiness.change_risk 要写 canary/rollback/last_incident（能不能灰度、回滚多久、上次出过什么事）")
            if readiness.get("data_level") == "C" and bad(readiness.get("disposition")):
                err("E28", "数据在纸上/Excel/人脑里（C 级）时写 disposition：先按「数据采集」立项，不按 AI 效果立项")

        value = business.get("value") or {}
        if any(bad(value.get(k)) for k in ("metric", "current", "target")):
            err("E29", "business.value 要写 metric/current/target（哪个指标、现值、目标）；答不出就按中等价值封顶")
        if bad(value.get("money")):
            err("E29", "business.value.money 要写换成多少钱；实在算不出写「待补：<原因>」并按中等价值处理")

        complexity = business.get("complexity") or {}
        if complexity.get("level") not in ("low", "mid", "high"):
            err("E29", "business.complexity.level 应为 low/mid/high")
        if complexity.get("level") == "high" and bad(complexity.get("split")):
            err("E29", "复杂度高时必须写 split（最小可端到端单元）：拆，不是毙")

        if gates.get("G-P2") == "pass":
            measurement = business.get("measurement") or {}
            if any(bad(measurement.get(k)) for k in ("who", "how", "pass_line", "owner_if_flat")):
                err("E30", "G-P2=pass 时 business.measurement 要写 who/how/pass_line/owner_if_flat（谁测、怎么测、多少算过、没动谁负责）")

    not_doing = card.get("not_doing") or []
    if not not_doing:
        err("E07", "not_doing 为空")
    for i, item in enumerate(not_doing, 1):
        if not isinstance(item, dict) or bad(item.get("item")) or bad(item.get("why")):
            err("E07", f"not_doing[{i}] 缺 item/why 或为占位")

    acceptance = card.get("acceptance") or []
    if not acceptance:
        err("E08", "acceptance 为空")
    for i, item in enumerate(acceptance, 1):
        if not isinstance(item, dict) or bad(item.get("item")) or bad(item.get("check")):
            err("E08", f"acceptance[{i}] 缺 item/check 或 check 是占位")
        elif str(item.get("check", "")).strip().lower() in VACUOUS_CHECK:
            err("E08", f"acceptance[{i}] check 是空话「{item.get('check')}」，要写怎么检查")

    baseline = card.get("baseline") or {}
    if not baseline:
        err("E10", "baseline 缺失")
    elif str(baseline.get("value", "")).strip() in ("待测", "pending"):
        if bad(baseline.get("how")):
            err("E10", "baseline=待测 但没有测法 how")

    if gates.get("G-P1") == "pass" and len(evidence) < 3:
        err("E06", f"G-P1=pass 但证据只有 {len(evidence)} 条（<3）")

    if card.get("ai_powered") is True:
        ai = card.get("ai")
        if not isinstance(ai, dict):
            err("E18", "ai_powered=true 但缺 ai 块")
            ai = {}
        for key in ("eval_set", "failure_taxonomy", "autonomy", "cost_latency"):
            if not ai.get(key):
                err("E18", f"ai.{key} 缺失或为空")
        es = ai.get("eval_set")
        if not isinstance(es, dict):
            err("E19", "ai.eval_set 不是对象")
        else:
            if not isinstance(es.get("size"), int) or es["size"] < 5:
                err("E19", "评估集 size 必须是整数且 ≥5（先从 5–10 条真实样本起）")
            if bad(es.get("source")):
                err("E19", "评估集要写来源（真实/合成/混合）")
            if not isinstance(es.get("held_out"), bool):
                err("E19", "eval_set.held_out 必须是布尔")
            elif es["held_out"] is False and bad(es.get("held_out_note")):
                err("E19", "held_out=false 必须写 held_out_note 说明为什么没有独立集")
        taxonomy = ai.get("failure_taxonomy")
        if not isinstance(taxonomy, list) or not taxonomy:
            err("E19", "失败分类为空：先读轨迹，再分类")
        else:
            for i, item in enumerate(taxonomy, 1):
                if (not isinstance(item, dict) or bad(item.get("code")) or bad(item.get("desc"))
                        or item.get("severity") not in SEVERITIES):
                    err("E19", f"failure_taxonomy[{i}] 缺 code/desc 或 severity 不在 {sorted(SEVERITIES)}")
        autonomy = ai.get("autonomy") or {}
        if autonomy.get("level") not in AI_LEVELS:
            err("E20", f"autonomy.level 非法：{autonomy.get('level')!r}（{sorted(AI_LEVELS)}）")
        irreversible = autonomy.get("irreversible_actions") or []
        if irreversible:
            if autonomy.get("level") not in ("approve", "never"):
                err("E20", "存在不可逆动作时 autonomy.level 必须是 approve 或 never")
            if autonomy.get("gate_in_code") is not True:
                err("E20", "存在不可逆动作时 gate_in_code 必须为 true（门在代码层，不在提示词）")
        cost = ai.get("cost_latency") or {}
        for key in ("p95_ms", "cost_per_outcome", "basis"):
            if cost.get(key) in (None, "") or bad(cost.get(key)):
                err("E21", f"cost_latency 缺 {key}（p95 延迟、每正确结果成本、算法依据）")
    if gates.get("G-P2") == "pass" and (not not_doing or not acceptance):
        err("E09", "G-P2=pass 但 not_doing/acceptance 不达标")
    order = [gates.get(g) for g in GATES]
    for i in range(1, 4):
        if order[i] == "pass" and order[i - 1] != "pass":
            err("E16", f"{GATES[i]}=pass 但 {GATES[i-1]} 未 pass（门不可跳）")
    if order[0] != "pass":
        err("E17", "G-P0 未 pass：入口未对齐，不进 P1")

    texts = {name: read(proj / name) for name in
             ("01-洞察.md", "02-定形.md", "03-方案.md", "04-JHC.md")}
    if gates.get("G-P1") == "pass":
        if not texts["01-洞察.md"]:
            err("E13", "G-P1=pass 但缺 01-洞察.md")
        for section in INSIGHT_SECTIONS:
            if section not in texts["01-洞察.md"]:
                err("E13", f"01-洞察.md 缺小节 {section}")
    if gates.get("G-P2") == "pass":
        if not texts["02-定形.md"]:
            err("E13", "G-P2=pass 但缺 02-定形.md")
        for section in SHAPE_SECTIONS:
            if section not in texts["02-定形.md"]:
                err("E13", f"02-定形.md 缺小节 {section}")
    if gates.get("G-P3") == "pass":
        if not texts["03-方案.md"]:
            err("E13", "G-P3=pass 但缺 03-方案.md")
        for section in PLAN_SECTIONS:
            if section not in texts["03-方案.md"]:
                err("E13", f"03-方案.md 缺小节 {section}")
        plan_text = texts["03-方案.md"]
        has_table = any(line.strip().startswith("|") for line in plan_text.splitlines())
        has_mermaid = "```mermaid" in plan_text
        if not has_table:
            err("E22", "03-方案.md 没有表格：结论与接口必须能一行一行核对")
        if not has_mermaid:
            err("E22", "03-方案.md 没有 Mermaid 图：架构/流程/决策至少一张图")
        insight_rows = [line for line in texts["01-洞察.md"].splitlines()
                        if line.strip().startswith("|") and not set(line.strip()) <= set("|-: ")]
        if len(insight_rows) < 4:
            err("E22", f"01-洞察.md 证据表只有 {max(len(insight_rows) - 1, 0)} 行：产品视角至少 3 条证据（表头另计）")
        iface_lines, in_iface = [], False
        for line in plan_text.splitlines():
            if line.startswith("## "):
                in_iface = line.strip().startswith("## 接口")
                continue
            if in_iface:
                iface_lines.append(line)
        if not any(line.strip().startswith("|") for line in iface_lines):
            err("E22", "03-方案.md 的接口段没有表格：输入/输出/失败语义要逐接口写")
        jhc = parse_jhc(texts["04-JHC.md"])
        for key in JHC_KEYS:
            value = jhc.get(key)
            if value is None or (isinstance(value, list) and not value) or bad(value):
                err("E14", f"04-JHC.md 缺字段或为空：{key}")
        if not str(jhc.get("gate", "")).startswith("G-P3"):
            err("E14", "04-JHC.md 的 gate 必须以 G-P3 开头")

    allowed = set()
    for value in (card.get("numbers") or {}).values():
        raw = str((value or {}).get("value", "")) if isinstance(value, dict) else str(value)
        allowed.add(raw.replace("%", "").replace("¥", "").replace(",", "").strip())
    for name, text in texts.items():
        for lineno, line in enumerate(text.splitlines(), 1):
            if line.lstrip().startswith(("```", "|", ">")) or "[来源" in line or "来源:" in line:
                continue
            for match in PCT.finditer(line):
                if match.group(1) not in allowed:
                    err("E11", f"{name}:{lineno} 百分数 {match.group(0)} 不在 product.json#numbers")
            for match in MONEY.finditer(line):
                if match.group(1).replace(",", "") not in allowed:
                    err("E11", f"{name}:{lineno} 金额 {match.group(0)} 不在 product.json#numbers")

    for name, text in texts.items():
        for lineno, line in enumerate(text.splitlines(), 1):
            if line.lstrip().startswith("```"):
                continue
            for gap in INLINE_GAP.finditer(line):
                if not (gap.group(2) or "").strip():
                    err("E15", f"{name}:{lineno} [待补充] 没有写缺什么")
            if re.search(r"\b(TODO|TBD|FIXME)\b", line):
                err("E15", f"{name}:{lineno} 残留占位 {line.strip()[:40]}")
    _check_extensions(card, err)

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    try:
        from product_review import memory_errors

        for code, message in memory_errors():
            err(code, message)
    except Exception as exc:  # noqa: BLE001
        err("E31", f"记忆账本检查未能运行：{exc}")
    return errors


# ---------------------------------------------------------------- selftest

def _good(root: Path) -> Path:
    proj = root / "good"
    proj.mkdir(parents=True)
    card = {
        "slug": "demo", "title": "演示", "version": "0.1.0", "updated": "2026-12-07",
        "scene_type": "0-1", "mode": "M3",
        "gates": {"G-P0": "pass", "G-P1": "pass", "G-P2": "pass", "G-P3": "pass"},
        "evidence": [
            {"id": "E1", "claim": "用户每天手工抄表", "source": "interview", "locator": "纪要1", "date": "2026-12-01", "hand": "primary", "quote": "每天抄 2 小时"},
            {"id": "E2", "claim": "错误率 4%", "source": "data", "locator": "台账.csv#3", "date": "2026-12-02", "hand": "primary", "quote": "120 条错 5 条"},
            {"id": "E3", "claim": "同类工具存在", "source": "web", "locator": "https://example.com/x", "date": "2026-12-03", "hand": "secondary", "quote": "同类工具"},
        ],
        "unknowns": [{"gap": "预算", "impact": "范围", "default": "先做最小版"}],
        "not_doing": [{"item": "移动端", "why": "本期只验证桌面"}],
        "acceptance": [{"item": "抄表 10 分钟内完成", "check": "用 3 份历史表计时"}],
        "baseline": {"value": "待测", "how": "先计时 3 次取中位", "source": "E1"},
        "ai_powered": True,
        "ai": {
            "eval_set": {"size": 12, "source": "真实请求样本（匿名）", "held_out": True},
            "failure_taxonomy": [
                {"code": "F1", "desc": "编造引用", "severity": "S0", "threshold": "零容忍"},
                {"code": "F2", "desc": "答非所问", "severity": "S1", "threshold": "≤1/10"},
            ],
            "autonomy": {"level": "approve", "irreversible_actions": ["发送客户邮件"],
                          "gate_in_code": True, "escalation_rate_target": "5-15%"},
            "cost_latency": {"p95_ms": 2500, "cost_per_outcome": "0.02 元", "basis": "3 次实测中位"},
        },
        "business": {
            "buyers": [{"role": "厂长", "pays": "年度预算", "signs": "采购单"}],
            "users": [{"role": "抄表员", "job": "每天抄 40 块表并回填"}],
            "blockers": [{"role": "财务", "why": "要对账差异"}],
            "value": {"formula": "(抄表人时 + 错漏返工) × 单价", "unit": "元/月", "metric": "抄表工时", "current": "2 小时/天", "target": "0.5 小时/天", "money": "约 1.2 万元/年"},
            "readiness": {"data_level": "B", "permitted": True, "permit_basis": "厂长口头同意", "change_risk": {"canary": "可灰度", "rollback": "10 分钟", "last_incident": "无"}},
            "complexity": {"level": "mid", "split": "不适用"},
            "measurement": {"who": "班长", "how": "连续 5 天计时", "pass_line": "中位 ≤30 分钟", "owner_if_flat": "产品负责人"},
            "unit_economics": {"price": "3 万元/年", "cost_per_unit": "0.5 人天/月", "payback": "6 个月"},
            "process": [
                {"step": "领表", "actor": "抄表员", "pain": "纸质表易丢", "workaround": "班长代领"},
                {"step": "现场抄写", "actor": "抄表员", "pain": "手写慢", "workaround": "先拍照再抄"},
                {"step": "录入", "actor": "文员", "pain": "二次录入易错", "workaround": "Excel 二次录入"},
            ],
            "exceptions": [{"case": "表箱上锁", "handling": "拍照后回补"}],
            "constraints": {"compliance": "无", "org": "需班长配合", "data": "黄：含客户信息"},
            "depth": {"level": "D4", "evidence": ["E1", "E2"]},
        },
        "numbers": {"错误率": {"value": "4%", "source": "E2"}},
        "orchestration": {
            "views": ["V1", "V2", "V3", "V4"],
            "capabilities": [
                {"id": "CAP-01", "name": "抄表记录", "owner": "抄表App", "state": "已有"},
                {"id": "CAP-02", "name": "异常自动校验", "owner": "抄表App", "state": "本轮做"},
                {"id": "CAP-03", "name": "账单对账", "owner": "财务ERP外接", "state": "后置"},
            ],
            "interfaces": [
                {"id": "IF-01", "from": "抄表App", "to": "财务ERP", "object": "月度抄表数", "mode": "API", "truth_owner": "抄表App", "status": "本轮做"},
                {"id": "IF-02", "from": "抄表App", "to": "报表服务", "object": "抄表记录", "mode": "CDC", "truth_owner": "抄表App", "status": "本轮做"},
            ],
            "flows": [
                {"id": "F-01", "name": "月度抄表到确认", "driver": "抄表员提交", "steps": [
                    {"kind": "system", "actor": "抄表App", "what": "生成抄表记录"},
                    {"kind": "ai", "actor": "校验助手", "what": "提示疑似异常（只读建议）"},
                    {"kind": "human_sign", "actor": "班长", "what": "确认异常处理"},
                    {"kind": "writeback", "actor": "抄表App", "what": "写入确认后的表数"},
                    {"kind": "compensate", "actor": "抄表App", "what": "写失败标记并重放"},
                ], "compensation": "回滚到上一版表数并通知班长"},
            ],
            "scales": {"coupling": "只读副本、单向同步", "consistency": "签字后单号贯穿，失败有补偿", "traceability": "单号+操作人留痕", "resilience": "重试 3 次后告警"},
        },
        "benchmarks": [
            {"name": "ISA-95", "kind": "standard", "borrow": "活动族目录补齐能力清单", "boundary": "不照搬分层架构、不宣称达到某级", "source": "https://www.isa.org/standards/isa-95", "scope": "capability_catalog"},
        ],
        "screenshots": [
            {"id": "S-01", "file": "shots/app-list.png", "system": "抄表App", "module": "记录列表", "screen": "列表页", "proves": ["列表页有状态字段"], "cannot": ["谁在用", "用得多不多", "数据准不准", "是否已废弃"], "captured": "2026-12-03", "redaction": "done", "internal_only": True},
        ],
    }
    (proj / "product.json").write_text(json.dumps(card, ensure_ascii=False), encoding="utf-8")
    (proj / "01-洞察.md").write_text("# 01\n\n## 目标用户\n- 抄表员\n\n## 业务洞察\n| 买家 | 厂长 | 年度预算 | 签采购单 |\n\n## 证据\n| E1 | 2h/天 |\n| E2 | 抄错率高 |\n| E3 | 无系统 |\n\n## 反证信号\n- 若自动采集可用则不成立\n", encoding="utf-8")
    (proj / "02-定形.md").write_text("# 02\n\n## 不做什么\n| 移动端 | 先验证桌面 |\n\n## 验收\n| A1 | 10 分钟 | 计时 |\n\n## 基线\n- 待测：先计时\n", encoding="utf-8")
    (proj / "03-方案.md").write_text(
        "# 03\n\n## 拍板件\n- 做不做：做\n- 先做哪块：录入\n- 谁签字：老板\n\n## 参考与对标\n| 产品 | 做法 | 借鉴 | 来源 |\n|---|---|---|---|\n| 抄表 App | 拍照识别 | 可借鉴 | https://example.com |\n\n## 架构\n- 单机\n\n```mermaid\ngraph LR\nA[录入] --> B[校验] --> C[报表]\n```\n\n## 数据\n- 本地 CSV\n\n## 接口\n| in | out |\n\n## 里程碑\n| M1 | 录入 | 计时 |\n\n## 成本\n- 人力 3 天\n\n## 风险\n| 数据脏 | 加校验 |\n",
        encoding="utf-8")
    (proj / "04-JHC.md").write_text(
        "```yaml\nid: JHC-20261207-demo\nversion: 0.1\ndate: 2026-12-07\nfrom: 聚鲸产品\nto: 聚鲸工作流\ngoal: 抄表自动化\nuser: 抄表员\nacceptance:\n  - 10 分钟内完成\nscope:\n  - 桌面录入\nnot_doing:\n  - 移动端\nbasis:\n  - 纪要1\nassumptions:\n  - 错误率按台账\nopen_questions:\n  - 预算待定\nartifacts:\n  - product.json\ngate: G-P3 pass\nnext: 做原型\n```\n",
        encoding="utf-8")
    return proj


def _mutate(base: Path, root: Path, name: str, fn) -> Path:
    proj = root / name
    shutil.copytree(base, proj)
    fn(proj)
    return proj


def selftest() -> int:
    root = Path(tempfile.mkdtemp(prefix="jujing-product-selftest-"))
    failures: list[str] = []
    try:
        good = _good(root)

        mem = root / "memory"
        mem.mkdir()
        (mem / "VERSION").write_text("0.2.1\n", encoding="utf-8")
        (mem / "wal.jsonl").write_text(json.dumps({"date": "2026-12-08", "text": "教训"}, ensure_ascii=False) + "\n", encoding="utf-8")
        (mem / "sessions.jsonl").write_text(json.dumps({"date": "2026-12-08", "project": "demo", "review_due": "2099-01-01", "outcome": None}, ensure_ascii=False) + "\n", encoding="utf-8")
        (mem / "version-log.jsonl").write_text(json.dumps({"version": "0.2.1", "date": "2026-12-08", "change": "x", "case": "y"}, ensure_ascii=False) + "\n", encoding="utf-8")
        os.environ["JUJING_PRODUCT_DATA"] = str(mem)

        errors = check(good)
        if errors:
            failures.append(f"好样本应全绿，实际：{errors}")

        partial = root / "good-partial"
        shutil.copytree(good, partial)
        path = partial / "product.json"
        card = json.loads(path.read_text(encoding="utf-8"))
        card["gates"].update({"G-P2": "pending", "G-P3": "pending"})
        path.write_text(json.dumps(card, ensure_ascii=False), encoding="utf-8")
        for name in ("03-方案.md", "04-JHC.md"):
            (partial / name).unlink()
        errors = check(partial)
        if errors:
            failures.append(f"诚实未过闸的好样本应全绿（G-P1 通过、G-P2 未过），实际：{errors}")

        def edit_card(proj: Path, fn) -> None:
            path = proj / "product.json"
            card = json.loads(path.read_text(encoding="utf-8"))
            fn(card)
            path.write_text(json.dumps(card, ensure_ascii=False), encoding="utf-8")

        cases = [
            ("E02", "缺接受键", lambda p: edit_card(p, lambda c: c.pop("acceptance"))),
            ("E03", "场景非法", lambda p: edit_card(p, lambda c: c.update(scene_type="sprint"))),
            ("E05", "web 无 URL", lambda p: edit_card(p, lambda c: c["evidence"][2].update(locator="某博客"))),
            ("E06", "P1 通过但证据不足", lambda p: edit_card(p, lambda c: c.update(evidence=c["evidence"][:2]))),
            ("E07", "not_doing 为空", lambda p: edit_card(p, lambda c: c.update(not_doing=[]))),
            ("E08", "验收 check 占位", lambda p: edit_card(p, lambda c: c["acceptance"][0].update(check="测试通过"))),
            ("E10", "待测无测法", lambda p: edit_card(p, lambda c: c["baseline"].update(how=""))),
            ("E11", "md 百分数无出处", lambda p: (p / "01-洞察.md").write_text("# 01\n\n## 目标用户\n- 抄表员\n\n## 证据\n- 效率提升 37%\n\n## 反证信号\n- 无\n", encoding="utf-8")),
            ("E14", "JHC 缺字段", lambda p: (p / "04-JHC.md").write_text("```yaml\nid: x\ngate: G-P3 pass\n```\n", encoding="utf-8")),
            ("E16", "跳门", lambda p: edit_card(p, lambda c: c["gates"].update({"G-P1": "pending"}))),
            ("E18", "AI 产品缺 ai 块", lambda p: edit_card(p, lambda c: c.pop("ai"))),
            ("E19", "评估集太小", lambda p: edit_card(p, lambda c: c["ai"]["eval_set"].update(size=2))),
            ("E20", "不可逆却只通知", lambda p: edit_card(p, lambda c: c["ai"]["autonomy"].update(level="act_notify"))),
            ("E21", "缺 p95 延迟", lambda p: edit_card(p, lambda c: c["ai"]["cost_latency"].pop("p95_ms"))),
            ("E22", "方案无图表", lambda p: (p / "03-方案.md").write_text(
                "# 03\n\n## 拍板件\n- 做不做：做\n\n## 参考与对标\n- 无公开对标：内部先例\n\n## 架构\n- 单机\n\n## 数据\n- CSV\n\n## 接口\n- in/out\n\n## 里程碑\n- M1\n\n## 成本\n- 3 天\n\n## 风险\n- 脏数据\n",
                encoding="utf-8")),
            ("E23", "买家空", lambda p: edit_card(p, lambda c: c["business"].update({"buyers": []}))),
            ("E24", "流程不足三步", lambda p: edit_card(p, lambda c: c["business"].update({"process": c["business"]["process"][:2]}))),
            ("E25", "缺回收期", lambda p: edit_card(p, lambda c: c["business"]["unit_economics"].pop("payback"))),
            ("E26", "缺数据分级", lambda p: edit_card(p, lambda c: c["business"]["constraints"].pop("data"))),
            ("E27", "深度级别非法", lambda p: edit_card(p, lambda c: c["business"]["depth"].update({"level": "D9"}))),
            ("E27", "G-P1 通过但只有 D2", lambda p: edit_card(p, lambda c: c["business"]["depth"].update({"level": "D2", "evidence": ["E1"]}))),
            ("E24", "流程缺现状替代", lambda p: edit_card(p, lambda c: c["business"]["process"][0].pop("workaround"))),
            ("E27", "D4 只有文档证据", lambda p: edit_card(p, lambda c: c["business"]["depth"].update({"level": "D4", "evidence": ["E3"]}))),
            ("E22", "方案无 Mermaid 图", lambda p: (p / "03-方案.md").write_text(
                (p / "03-方案.md").read_text(encoding="utf-8").split("```mermaid")[0], encoding="utf-8")),
            ("E22", "洞察证据不足三行", lambda p: (p / "01-洞察.md").write_text(
                "| # | 证据 |\n|---|---|\n| E1 | 只有一条 |\n", encoding="utf-8")),
            ("E27", "G-P3 通过但只有 D2", lambda p: edit_card(p, lambda c: c["business"]["depth"].update({"level": "D2", "evidence": ["E1"]}))),
            ("E28", "无许可却不写凭据", lambda p: edit_card(p, lambda c: c["business"]["readiness"].update({"permitted": False, "permit_basis": ""}))),
            ("E28", "C 级数据无处置", lambda p: edit_card(p, lambda c: c["business"]["readiness"].update({"data_level": "C"}))),
            ("E29", "价值无指标名", lambda p: edit_card(p, lambda c: c["business"]["value"].pop("metric"))),
            ("E29", "高复杂度无拆法", lambda p: edit_card(p, lambda c: c["business"]["complexity"].update({"level": "high", "split": ""}))),
            ("E30", "验收无测量方案", lambda p: edit_card(p, lambda c: c["business"]["measurement"].pop("pass_line"))),
            ("E04", "门不全", lambda p: edit_card(p, lambda c: c["gates"].pop("G-P2"))),
            ("E12", "未知缺默认值", lambda p: edit_card(p, lambda c: c["unknowns"][0].pop("default"))),
            ("E15", "待补充没写缺什么", lambda p: (p / "01-洞察.md").write_text(
                "# 01\n\n## 目标用户\n- 抄表员\n\n## 待补\n- [待补充]\n\n## 反证信号\n- 无\n",
                encoding="utf-8")),
            # ---- v0.4.0 E34 协作与编排（P-15）
            ("E34", "编排缺能力清单", lambda p: edit_card(p, lambda c: c["orchestration"].update({"capabilities": []}))),
            ("E34", "能力状态词非法", lambda p: edit_card(p, lambda c: c["orchestration"]["capabilities"][0].update({"state": "已上线"}))),
            ("E34", "接口无主数据归属", lambda p: edit_card(p, lambda c: c["orchestration"]["interfaces"][0].pop("truth_owner"))),
            ("E34", "接口自发自收", lambda p: edit_card(p, lambda c: c["orchestration"]["interfaces"][0].update({"to": "抄表App"}))),
            ("E34", "编排缺驱动方", lambda p: edit_card(p, lambda c: c["orchestration"]["flows"][0].pop("driver"))),
            ("E34", "回写前无人工签字", lambda p: edit_card(p, lambda c: c["orchestration"]["flows"][0]["steps"].pop(2))),
            ("E34", "回写无补偿", lambda p: edit_card(p, lambda c: c["orchestration"]["flows"][0].update({"compensation": ""}))),
            ("E34", "四把尺缺弹性", lambda p: edit_card(p, lambda c: c["orchestration"]["scales"].pop("resilience"))),
            ("E34", "步骤类型非法", lambda p: edit_card(p, lambda c: c["orchestration"]["flows"][0]["steps"][0].update({"kind": "magic"}))),
            ("E34", "视图号非法", lambda p: edit_card(p, lambda c: c["orchestration"].update({"views": ["V1", "V5"]}))),
            # ---- v0.4.0 E35 外部对标（P-16）
            ("E35", "对标缺边界", lambda p: edit_card(p, lambda c: c["benchmarks"][0].update({"boundary": ""}))),
            ("E35", "对标类型非法", lambda p: edit_card(p, lambda c: c["benchmarks"][0].update({"kind": "blog"}))),
            ("E35", "对标宣称成熟度", lambda p: edit_card(p, lambda c: c["benchmarks"][0].update({"maturity_claim": "四级"}))),
            ("E35", "对标扩系统清单", lambda p: edit_card(p, lambda c: c["benchmarks"][0].update({"scope": "system_list"}))),
            ("E35", "对标缺出处", lambda p: edit_card(p, lambda c: c["benchmarks"][0].update({"source": ""}))),
            ("E35", "对标来源不是URL", lambda p: edit_card(p, lambda c: c["benchmarks"][0].update({"source": "某博客说"}))),
            # ---- v0.4.0 E36 截图证据（P-17）
            ("E36", "截图不能证明项不全", lambda p: edit_card(p, lambda c: c["screenshots"][0].update({"cannot": ["谁在用"]}))),
            ("E36", "截图 id 重复", lambda p: edit_card(p, lambda c: c["screenshots"].append(dict(c["screenshots"][0], screen="详情页")))),
            ("E36", "截图 proves 为空", lambda p: edit_card(p, lambda c: c["screenshots"][0].update({"proves": []}))),
            ("E36", "截图拍摄日期非法", lambda p: edit_card(p, lambda c: c["screenshots"][0].update({"captured": "昨天"}))),
            ("E36", "截图脱敏口径非法", lambda p: edit_card(p, lambda c: c["screenshots"][0].update({"redaction": "no"}))),
            ("E36", "截图缺 system", lambda p: edit_card(p, lambda c: c["screenshots"][0].pop("system"))),
        ]
        for index, (expected, name, fn) in enumerate(cases):
            proj = _mutate(good, root, f"bad-{index:02d}-{expected}", fn)
            codes = {e.split()[0] for e in check(proj)}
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
                json.dumps({"version": "0.2.0", "date": "2026-01-01", "change": "x", "case": "y"}, ensure_ascii=False) + "\n", encoding="utf-8")),
            ("E33", "版本无催生案例", lambda: (mem / "version-log.jsonl").write_text(
                json.dumps({"version": "0.2.1", "date": "2026-01-01", "change": "x", "case": ""}, ensure_ascii=False) + "\n", encoding="utf-8")),
        ]
        for expected, name, fn in memory_cases:
            reset_memory()
            fn()
            codes = {e.split()[0] for e in check(good)}
            if expected not in codes:
                failures.append(f"坏样本「{name}」应报 {expected}，实际 {sorted(codes) or '全绿'}")
        reset_memory()
    finally:
        os.environ.pop("JUJING_PRODUCT_DATA", None)
        shutil.rmtree(root, ignore_errors=True)

    if failures:
        for item in failures:
            print(f"[selftest] FAIL {item}")
        return 1
    print(f"[selftest] PASS 两只好样本全绿；{len(cases) + len(memory_cases)} 个坏样本全部按预期变红")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="聚鲸产品门禁")
    parser.add_argument("project", nargs="?", help="docs/产品/<slug>/ 的上一级目录（含 product.json）")
    parser.add_argument("--report", action="store_true", help="只报告，不改退出码")
    parser.add_argument("--selftest", action="store_true", help="坏样本必须全红、好样本必须全绿")
    args = parser.parse_args()
    if args.selftest:
        return selftest()
    if not args.project:
        parser.error("需要项目目录或 --selftest")
    errors = check(Path(args.project))
    for item in errors:
        print(f"[gate] FAIL {item}")
    if not errors:
        print("[gate] PASS 四门与判定源一致")
        return 0
    print(f"[gate] 共 {len(errors)} 项未过")
    return 0 if args.report else 1


if __name__ == "__main__":
    raise SystemExit(main())
