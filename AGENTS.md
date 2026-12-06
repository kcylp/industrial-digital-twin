# 项目说明（Codex / Kun / WorkBuddy 入口）

本项目使用 **`industrial-digital-twin` 技能 v1.0** 做三维数字孪生。

## 技能在哪

已装在三处（不含 Claude Code）：
- Codex：`~/.codex/skills/industrial-digital-twin/`
- Kun：`~/.kun/skills/industrial-digital-twin/`
- WorkBuddy：`~/.workbuddy/skills/industrial-digital-twin/`（MCP 连接器见 `references/09-agent-portability.md` §8，合并写 `~/.workbuddy/mcp.json`）
未装则从项目内的 `industrial-digital-twin/` 直接用，入口是 `SKILL.md`。

## 怎么用

1. 先读 `SKILL.md` 的 §1，用 Q1–Q5 问清交付模式、对象、资料、壳、渲染档位。
2. 输出"执行方案卡"给用户确认，**确认后才能开工**。
3. 按 `SKILL.md` §3–§8 推进；遇到具体场景查 §附录的路标表，只读需要的那一份 `references/`。
4. 每一步的判定都跑 `scripts/` 里的脚本，退出码非 0 不许继续。

## 硬规矩

- 三条铁律 + 第四条（来源可追溯）：见 `SKILL.md` §0。
- 所有安装、所有配置修改，先给缺项表、得到同意再动。
- 不改客户系统；零侵入交付。
- 判定必须可执行，不接受"看起来不错"。

## 不要做

- 不要通读全部 `references/`（约 20 万字），按任务查表。
- 不要把整个 `.glb` 或整份日志塞进上下文，用脚本输出摘要。
- 没有官方三视图/竣工模型时，不要对客户承诺"外形 100% 一致"。
