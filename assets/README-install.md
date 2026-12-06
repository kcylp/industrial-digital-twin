# 安装：一条命令铺到三个 Agent

`install.ps1` 把本技能装到 Claude Code、Codex、Kun 三处的技能根目录。

## 用法

```powershell
# 装到全部三个（已存在的会先备份）
powershell -NoProfile -ExecutionPolicy Bypass -File assets/install.ps1 -Target all

# 只装某一个
powershell -NoProfile -ExecutionPolicy Bypass -File assets/install.ps1 -Target claude
powershell -NoProfile -ExecutionPolicy Bypass -File assets/install.ps1 -Target codex
powershell -NoProfile -ExecutionPolicy Bypass -File assets/install.ps1 -Target kun

# 预览，不实际写入
powershell -NoProfile -ExecutionPolicy Bypass -File assets/install.ps1 -Target all -WhatIf

# 卸载
powershell -NoProfile -ExecutionPolicy Bypass -File assets/install.ps1 -Target all -Uninstall
```

## 装到哪

| Target | 目录 |
|---|---|
| claude | `~/.claude/skills/industrial-digital-twin/` |
| codex | `~/.codex/skills/industrial-digital-twin/` |
| kun | `~/.kun/skills/industrial-digital-twin/` |

## 各端额外处理

| Target | 额外动作 |
|---|---|
| claude | 复制 `CLAUDE.md` 到技能目录（作为项目提示） |
| codex | 复制 `AGENTS.md` 到技能目录 |
| kun | 复制 `AGENTS.md`；`skill.json` 已含 `assets[]`，Kun 会按 `references/` 加载 |

## 手动安装（不用脚本）

把整个 `industrial-digital-twin/` 目录复制到目标技能根目录即可。三端格式同构：

```
~/.claude/skills/industrial-digital-twin/
  SKILL.md          ← 必需
  skill.json        ← Kun 必需，其余两端可留可删
  AGENTS.md
  CLAUDE.md
  references/
  scripts/
  assets/
```

## 验证装好了

| Agent | 怎么验证 |
|---|---|
| Claude Code | 输入 `/` 看有没有 `industrial-digital-twin`；或问"我有个泵房要建模"看它是否加载 |
| Codex | 新开会话，问"我有个泵房要建模" |
| Kun | 输入 `/digital-twin` 或 `/twin` |

## 卸载

`-Uninstall` 会删除三个技能目录里的 `industrial-digital-twin` 文件夹。
**不会**删除 `~/.claude`、`~/.codex`、`~/.kun` 里的其它内容。
