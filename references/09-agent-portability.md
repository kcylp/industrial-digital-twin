# 09 · 四种 Agent 的差异与协作约定

> 这份技能同时给 **Claude Code / Codex / Kun / WorkBuddy** 四家用。内容一份，四处可跑。
> 本篇讲清楚：哪里一样、哪里不一样、遇到差异怎么处理。
> 四种 Agent 的技能目录、能力差异、安装验证与自检清单。

---

## 1. 一句话结论

**四家的技能格式本质是同一个**：`SKILL.md` + YAML frontmatter + `references/` + `scripts/`。
所以**不需要维护四份内容**——一份 `SKILL.md` 正文，四处通用。

差异只在**入口清单**和**部分能力的有无**。

---

## 2. 安装位置与入口

| 项目 | Claude Code | Codex | Kun | WorkBuddy |
|---|---|---|---|---|
| 全局技能目录 | `~/.claude/skills/<name>/` | `~/.codex/skills/<name>/` | `~/.kun/skills/<name>/` | `~/.workbuddy/skills/<name>/` |
| 入口文件 | `SKILL.md` | `SKILL.md` | `SKILL.md` | `SKILL.md` |
| 额外清单 | 无 | 无 | **`skill.json`（必需）** | 无 |
| 项目级提示 | `CLAUDE.md` | `AGENTS.md` | `AGENTS.md` | `AGENTS.md` |
| 显式调用 | `/industrial-digital-twin` | `/skills` 或自然语言 | `/digital-twin`、`/twin` | 自然语言 |

**`skill.json` 是 Kun 独有的硬要求**，格式：

```json
{
  "id": "industrial-digital-twin",
  "name": "三维数字孪生建模与交付",
  "version": "1.0.0",
  "description": "...",
  "entry": "SKILL.md",
  "triggers": {
    "commands": ["/digital-twin", "/twin"],
    "promptPatterns": ["数字孪生", "建模", "照片建模", "..."],
    "fileTypes": [".ifc", ".las", ".glb", "..."]
  },
  "allowedTools": [],
  "assets": ["references/00-quickstart.md", "..."],
  "priority": 20
}
```

**关键**：`assets[]` 必须列出 `references/` 下**每一个**文件。Kun 只按这个清单加载；漏一个，那个文件就读不到。

---

## 3. 能力差异（决定技能正文怎么写）

| 能力 | Claude Code | Codex | Kun | WorkBuddy | 对技能的影响 |
|---|---|---|---|---|---|
| shell | `Bash` | `shell` | `shell` | shell | 正文只写"执行 `node scripts/x`"，**不写工具名** |
| 文件读 | `Read` | `read` | `read` | read | 正文只写"读取该文件" |
| 文件写 | `Write`/`Edit` | `write`/`edit` | `write`/`edit` | write/edit | 同上 |
| 子代理 | 原生 | 弱 | 无（有 task graph） | 无 | 大任务要拆成明确的步骤 |
| MCP | 原生 | 部分 | **默认关闭** | 支持，配置在 `~/.workbuddy/mcp.json` | 验收必须有非 MCP 路径 |
| 图片理解 | 支持 | 支持 | 视模型配置 | 不要假设一定能看图 |
| 长上下文 | 支持 | 支持 | 支持（100 万 token） | 仍要按需读，别通读 |

---

## 4. 三条硬约定（写技能时必须遵守）

### 约定 1：不写工具名

❌ 错误：
```
用 Read 工具读取 manifest.json
用 Bash 运行校验脚本
```

✅ 正确：
```
读取 manifest.json
执行 node scripts/validate_glb.mjs model.glb
```

理由：各家工具名不同，写死某一家会让其余几家困惑，甚至以为"我没有这个工具"而卡住。

### 约定 2：判定必须能被 shell 验证

❌ 错误：
```
目视检查模型是否合理
确认尺寸是否正确
```

✅ 正确：
```
python scripts/twin-level-check.py --project . --level l2   # 退出码 0 才算达标
```

理由：shell 是各家唯一的公共交集。写在文档里的"看起来不错"，Agent 无法执行，也无法自证。

### 约定 3：不假设 MCP 存在

❌ 错误：
```
用 playwright MCP 打开页面检查
```

✅ 正确：
```
有 MCP 时用 MCP；没有时用 node scripts/twin-browser-check.cjs
```

理由：Kun 的 MCP 默认关闭，Codex 只部分支持。只写 MCP 路径，等于在 Kun 上直接卡死。

---

## 5. 各端的实际差异怎么处理

### 5.1 Kun：MCP 默认关闭

Kun 的 `kun-settings.json` 里 `mcpSearch.enabled` 默认是 `false`。

**影响**：所有依赖 MCP 的步骤必须有 Node/Python 直连的替代。

**已处理**：`scripts/twin-browser-check.cjs` 用 Playwright 的 Node 库直连，不经过 MCP。

### 5.2 Codex：子代理能力弱

Codex 没有原生的多 agent 编排。

**影响**：一个"把整个泵房建完"的大任务，不能指望它自动拆分。

**处理**：把任务显式拆成阶段，每个阶段一个明确的输入输出：

```
阶段 1：照片入库     → photo-inventory.csv
阶段 2：重建         → model.ply + reconstruction-report.json
阶段 3：标定         → scale.json
阶段 4：建模         → scene.blend
阶段 5：门禁 + 校验  → scene.glb（0 error）
阶段 6：审计包       → .collab/ 完整
```

每个阶段都能独立验证，失败了也能定位。

### 5.3 Claude Code：能力最全，但别滥用

Claude Code 支持子代理、MCP、图片理解，是最"顺手"的一家。

**风险**：容易不按流程走，凭感觉跳过判定。

**处理**：技能正文里的"退出码非 0 不许继续"是硬约束，对各端一视同仁。

### 5.4 WorkBuddy：MCP 强，但配置是"合并"不是"覆盖"

WorkBuddy 用户量大、MCP 支持完善，是四家里最依赖 MCP 的一家。

**风险**：把 `mcp.json` 整文件重写，会把用户原有的连接器全部冲掉。

**处理**：`references/09` §8 写死三条——先备份、只加 key、存盘后点"信任"再完全退出重开。
技能正文里所有依赖 MCP 的步骤仍保留非 MCP 路径，配置写坏了也不至于全流程卡死。

---

## 6. 技能作者的自检清单

写完或修改技能后，逐项过：

```
□ SKILL.md 的 frontmatter 有 name 和 description
□ 正文里没有出现具体工具名（Bash/Read/Write/Agent 等）
□ 每个"判据"都对应一个可执行的脚本或命令
□ 每个脚本都有 --help，且能独立运行
□ 依赖 MCP 的步骤都有非 MCP 替代
□ skill.json 的 assets[] 列出了 references/ 下每一个文件
□ 在四个位置各装一遍，都能被识别（见第 7 章）
□ 同一任务在各端跑一遍，产出的审计包结构一致
```

---

## 7. 四端安装验证

```powershell
# 一条命令装到四处
powershell -File assets\install.ps1 -Target all

# 逐项验证
Get-ChildItem "$env:USERPROFILE\.claude\skills\industrial-digital-twin"
Get-ChildItem "$env:USERPROFILE\.codex\skills\industrial-digital-twin"
Get-ChildItem "$env:USERPROFILE\.kun\skills\industrial-digital-twin"
Get-ChildItem "$env:USERPROFILE\.workbuddy\skills\industrial-digital-twin"
```

**功能验证**（最可靠）：

| Agent | 验证方式 | 期望反应 |
|---|---|---|
| Claude Code | 说"我有个泵房要做数字孪生" | 先问五个问题，不直接建模 |
| Codex | 同上 | 同上 |
| Kun | 输入 `/digital-twin` 或同上 | 同上 |
| WorkBuddy | 同上 | 同上 |

**没看到五个问题 = 技能没加载**，回检查路径和 frontmatter。

---
## 8. WorkBuddy 与 DeepSeek Harness 的专属细节

WorkBuddy 与 DeepSeek Harness 的专属安装细节。技能本身只有一份，平台差异只在目录与 MCP 配置。

> **DeepSeek Harness（DSH）** 的完整安装、`cordis.patch.yml` 写法、技能目录规则在
> `references/10-general-delivery.md` §2.6–2.8，此处不重复。

### 8.1 WorkBuddy

| 项目 | 值 |
|---|---|
| 用户级技能目录 | `%USERPROFILE%\.workbuddy\skills\<name>\SKILL.md` |
| 项目级技能目录 | `<项目>\.workbuddy\skills\<name>\SKILL.md` |
| 用户级 MCP 配置 | `%USERPROFILE%\.workbuddy\mcp.json`（推荐，装一次到处能用） |
| 项目级 MCP 配置 | `<项目>\.workbuddy\mcp.json` |
| **不要改** | 项目根自动生成的 `.mcp.json`（带点的那个），程序会覆盖它 |

目录名必须与 frontmatter 的 `name` 一致（kebab-case，不能有空格和中文），改完**完全退出再打开**才重新挂载。

**合并写 MCP 配置（绝不整文件覆盖，同事原有的连接器一个都不能丢）**

1. 先备份 `mcp.json` → `mcp.json.bak`
2. 只往 `mcpServers` 里**加 key**，不要重写整个文件
3. 存盘后到界面里给新连接器点**"信任"**，否则状态灯是红的
4. 也走界面：侧边栏 **插件 → MCP 服务器 → 配置 MCP**

复检：Blender N 面板显示 **Running**、WorkBuddy 连接器状态灯变绿、工具列表里能看到 `mcp__blenderwright__*`。任一项没通就先排查，不要带病开工。

```json
{
  "mcpServers": {
    "blenderwright": {
      "command": "cmd",
      "args": ["/c", "uvx", "blenderwright"],
      "env": { "BLENDERWRIGHT_TOOLSETS": "core" }
    },
    "mcp-three": {
      "command": "cmd",
      "args": ["/c", "npx", "-y", "mcp-three"]
    },
    "playwright": {
      "command": "cmd",
      "args": ["/c", "npx", "-y", "@playwright/mcp@latest"]
    }
  }
}
```

**Windows 上 `npx` 是 `.cmd`，必须用 `cmd /c` 包一层**，否则 GUI 进程找不到命令。
用备选插件时把 `blenderwright` 那条换成 `["/c", "uvx", "mcp-for-blender"]`（两个插件都占 9876，只能开一个）。

### 8.2 装到 WorkBuddy 的目录结构

```powershell
$d = "$env:USERPROFILE\.workbuddy\skills\industrial-digital-twin"
New-Item -ItemType Directory -Force $d | Out-Null
Copy-Item ".\industrial-digital-twin\*" "$d\" -Recurse -Force
```

**注意**：技能目录名统一是 `industrial-digital-twin`。**同一个平台上只装一份**；不同平台可以同名共存，因为根目录不同。


## 9. 未来支持更多 Agent

这份技能的结构是刻意设计成**可移植**的：

```
SKILL.md          ← 任何读 Markdown 的 Agent 都能用
references/       ← 纯 Markdown，无格式依赖
scripts/          ← 纯 CLI，不依赖任何 Agent API
skill.json        ← 只有 Kun 需要；别的 Agent 忽略即可
```

接一个新 Agent，通常只需要：

1. 确认它读哪个目录
2. 如果需要清单（类似 `skill.json`），按它的格式生成一份
3. 确认它的 shell 工具名（写进它的项目级 `AGENTS.md` / `CLAUDE.md`）
4. 跑一遍第 6 章的自检

**正文一个字都不用改。**
