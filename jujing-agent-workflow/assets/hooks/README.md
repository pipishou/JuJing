# PreToolUse 钩子模板（G5，v2.7.0）

`pre-tool.py` 读取 stdin 的 JSON（`tool_name` + `tool_input.command` 或 `arguments`），命中 `assets/params.json#enforcement.deny_patterns` 时按档位处理：

| 档位 | 行为 |
|---|---|
| shadow（默认） | 只记 `data/hook-log.jsonl`，放行 |
| warn | 同上并 stderr 提示，放行 |
| ask | 输出 `permissionDecision: ask` |
| enforce | 输出 `permissionDecision: deny` |

档位由环境变量 `JUJING_HOOK_LEVEL` 覆盖；升级前按 `promote_criteria` 评估 shadow 窗口误报。

```bash
python assets/hooks/pre-tool.py --selftest
echo '{"tool_name":"pwsh","tool_input":{"command":"git push --force"}}' | python assets/hooks/pre-tool.py
```

接入点：支持 PreToolUse stdin/stdout JSON 的宿主（如 Claude Code 风格 hooks 配置）把命令指到本脚本即可；不支持该协议的宿主只作为自动检查模板，不假装已接线。