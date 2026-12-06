# 工业数字孪生 SKILL · 安装与使用完全手册

> **版本 1.0.0**
>
> 这份手册的目标只有一个：**一个从没接触过这个技能的人，照着做完，能跑出第一个能交付的数字孪生资产。**
>
> 通读约 40 分钟。动手约 90 分钟（含装依赖）。装完之后，日常用起来每次都只要几分钟。

---

## 目录

- [第 0 章 · 这到底是什么](#第-0-章--这到底是什么)
- [第 1 章 · 开工前：三个问题](#第-1-章--开工前三个问题)
- [第 2 章 · 装之前先体检](#第-2-章--装之前先体检)
- [第 3 章 · 装技能本体（四种 Agent）](#第-3-章--装技能本体四种-agent)
- [第 4 章 · 装工具链（按需，不是全都要）](#第-4-章--装工具链按需不是全都要)
- [第 5 章 · 验证装好了](#第-5-章--验证装好了)
- [第 6 章 · 跑通第一个最小例子](#第-6-章--跑通第一个最小例子)
- [第 7 章 · 做一个真实项目](#第-7-章--做一个真实项目)
- [第 8 章 · 四种 Agent 的差异](#第-8-章--四种-agent-的差异)
- [第 9 章 · 常见问题](#第-9-章--常见问题)
- [附录 A · 一页速查](#附录-a--一页速查)
- [附录 B · 脚本全表](#附录-b--脚本全表)

---

## 第 0 章 · 这到底是什么

### 0.1 一句话

这是一份**给 AI Agent 用的技能包**，不是能双击运行的软件。

它做的事：把**现场资料**变成**可进客户系统的三维数字孪生资产**。

```
输入：手机照片 / 无人机倾斜摄影 / 点云 / IFC / CAD / STEP / 图纸 / 什么都没有（凭描述）
输出：GLB 模型 + 资产契约 + 零侵入运行时 + 精度声明 + 完整审计包
```

### 0.2 你需要什么

| 你需要 | 说明 |
|---|---|
| 一个 AI Agent | Claude Code / Codex / Kun / WorkBuddy，任选其一或都装 |
| 这个技能（本仓库） | 装进 Agent 的技能目录 |
| 做具体项目时的工具 | Blender 必装；照片重建、点云处理按项目需要 |

### 0.3 它为什么需要"技能"而不是"提示词"

现场只给你一沓手机照片，客户要一个"能进我们系统、尺寸能信、以后能接数据"的数字孪生。

传统做法靠老师傅的经验：拍哪些角度、怎么标定、面数控制在多少、哪里该手工建。这些经验**散在人脑子里，不可复制，不可审计**。

这个技能把经验变成**可执行的判定**：

```
照片 ≥ 24 张、重叠 ≥ 70%、环绕 ≤ 30°/张、必须有标定物
        ↓ 不满足就降级，不硬承诺
COLMAP 重建 → 注册率 ≥ 70%、重投影误差 ≤ 1.0 px
        ↓ 不过就剔除照片重跑，或转手工
标定 → 用第二个已知尺寸复测，误差 ≤ 2% 才算 L2
        ↓ 超了就是 L1，写进精度声明
建模 → 命名/面数/draw call/材质 全部脚本门禁
        ↓ 退出码非 0 不许导出
导出 → Khronos 官方校验 0 error
        ↓
验收 → Playwright 客观阈值 + 审计包完整性
```

**每一步都有脚本，每一步都有退出码。** 不靠"看起来不错"。

### 0.4 什么时候不该用它

- 只是想要一张好看的渲染图 → 直接用 Blender，不需要孪生这一套
- 需要结构计算、设备功能验证、生产调度 → 那不属于三维孪生，找专业软件
- 资料完全不达标（少于 8 张照片、无标定物）且客户要求 L2 以上 → 先谈降级，不要硬承诺

---

## 第 1 章 · 开工前：三个问题

技能被触发后会先问你，你也可以先想清楚。**这三个答案决定后面全部工作量**。

### Q1 · 场景类型

| 类型 | 典型对象 | 去哪里看细节 |
|---|---|---|
| 矿山智能化装备 | 主排水泵房、胶带机、井塔、提升机、主扇风机、压风机房 | `references/04-mining-scenarios.md` |
| 通用工业 | 厂房产线、泵站水厂、变电站、化工装置、机房、仓储、港口 | `references/10-general-delivery.md` |
| 建筑 / 园区 | 园区、单体建筑、室内、展馆古建 | `references/10-general-delivery.md` |
| 线性工程 | 隧道、市政管网、交通枢纽 | `references/10-general-delivery.md` |

### Q2 · 资料类型

| 资料 | 走哪条路 | 判据 |
|---|---|---|
| 现场手机照片 | `references/01-photo-pipeline.md` | 注册率 ≥ 70% |
| 无人机倾斜摄影 | `references/03-drone.md` | 重投影误差 ≤ 1.5 px，GSD ≤ 3 cm |
| 点云（LAS/LAZ/E57/PLY） | `references/02-pointcloud.md` | 三查全过才进建模 |
| IFC / BIM | `references/08-import-formats.md` | 必须 `--center-model` |
| CAD / STEP / DWG | `references/08-import-formats.md` | 先减面到预算 |
| 只有图纸 | `references/10-general-delivery.md` §3.4 | 必须先写 `spec.md` |
| 什么都没有 | `references/10-general-delivery.md` §3.4 | 只能做 L1，且标"示意" |

### Q3 · 孪生等级

**客户说"要数字孪生"，你必须先落成一个等级**，否则工期和报价无从谈起。

| 等级 | 定义 | 资料门槛 | 建模要求 | 验收方式 |
|---|---|---|---|---|
| **L1 示意** | 有形状能看 | 照片 ≥ 8 张或草图 | 体块模型 | 认得出是它 |
| **L2 静态** | 尺寸可信可测量 | 有标定物或图纸 | 关键尺寸误差 ≤ 2% | 现场抽查 10 个尺寸，8 个达标 |
| **L3 动态** | 可动件联动 | L2 + 运动关系 | 运动副正确，动画可播 | 每个可动件独立验证行程 |
| **L4 融合** | 接实时数据可诊断 | L3 + 传感器点位 | 点位与实测一致 | 数据接入后状态一致 |

**禁用"高精度"这类模糊词**。报价与工期必须按等级说清。

---

## 第 2 章 · 装之前先体检

### 2.1 跑体检脚本

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/twin-env-check.ps1
```

**它只读不装**，输出每项的版本、路径、状态：

```
Name                 State    Detail
----                 -----    ------
python               OK       3.12.10  C:\...\python.exe
node                 OK       22.x     D:\DevTools\nodejs\node.exe
blender 5.2          OK       5.2.3
blenderwright addon  MISSING  C:\Users\<你>\AppData\Roaming\Blender Foundation\Blender\5.2\extensions
port 9876            NOT-LISTENING  click Start Server in Blender N-panel
mcp config           ABSENT   C:\Users\<你>\.dsh\cordis.patch.yml
```

### 2.2 怎么读结果

| State | 含义 | 要做什么 |
|---|---|---|
| `OK` | 已装且版本对 | 不用动 |
| `MISSING` | 没装或版本不对 | 看第 4 章对应项 |
| `ABSENT` | 配置文件不存在 | 正常，第一次装 |
| `NOT-LISTENING` | 插件装了但服务没开 | 到 Blender 里点 Start Server |

### 2.3 三个硬性版本要求

| 组件 | 要求 | 原因 |
|---|---|---|
| **Blender** | **必须 5.2.x** | 扩展只支持 5.2 LTS 起，且只在 5.2 上验证过。`winget` 的 latest 是 5.3.x，会装到未验证版本 |
| **Node.js** | ≥ 20 | GLB 优化与校验脚本用到 `node:fs` 新 API |
| **Python** | ≥ 3.10 | 类型注解语法 |

---

## 第 3 章 · 装技能本体（四种 Agent）

技能就是一堆 Markdown 和脚本，**复制到对应目录即可**。

### 3.1 一条命令装到四处（推荐）

```powershell
# 进入仓库目录
cd industrial-digital-twin

# 先预演：只打印计划，不写任何文件
powershell -NoProfile -ExecutionPolicy Bypass -File assets/install.ps1 -Target all -WhatIf

# 确认无误后真装
powershell -NoProfile -ExecutionPolicy Bypass -File assets/install.ps1 -Target all
```

**它做四件事：**

1. 检查四个目标目录是否存在
2. 目标位置已有同名技能 → **先备份**成 `industrial-digital-twin.bak-<时间戳>`
3. 复制技能内容（自动排除 `.git`、`__pycache__`、备份目录）
4. 按平台补上入口文件（`CLAUDE.md` 或 `AGENTS.md`）

**装到哪：**

| Agent | 目录 | 额外文件 |
|---|---|---|
| Claude Code | `%USERPROFILE%\.claude\skills\industrial-digital-twin\` | `CLAUDE.md` |
| Codex | `%USERPROFILE%\.codex\skills\industrial-digital-twin\` | `AGENTS.md` |
| Kun | `%USERPROFILE%\.kun\skills\industrial-digital-twin\` | `AGENTS.md` + `skill.json` |
| WorkBuddy | `%USERPROFILE%\.workbuddy\skills\industrial-digital-twin\` | `AGENTS.md` |

### 3.2 只装某一个

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File assets/install.ps1 -Target claude
powershell -NoProfile -ExecutionPolicy Bypass -File assets/install.ps1 -Target codex
powershell -NoProfile -ExecutionPolicy Bypass -File assets/install.ps1 -Target kun
powershell -NoProfile -ExecutionPolicy Bypass -File assets/install.ps1 -Target workbuddy
```

### 3.3 卸载

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File assets/install.ps1 -Target all -Uninstall
```

### 3.4 手动装（不用脚本）

技能格式在四家是**同构**的，自己复制也可以：

```powershell
# 以 Claude Code 为例
$d = "$env:USERPROFILE\.claude\skills\industrial-digital-twin"
New-Item -ItemType Directory -Force $d | Out-Null
Copy-Item ".\*" "$d\" -Recurse -Force
```

**目录结构（装好后应该长这样）：**

```
industrial-digital-twin/
├── SKILL.md            ← 入口（必需），frontmatter 有 name + description
├── skill.json          ← Kun 必需，其余平台可留
├── AGENTS.md           ← Codex / Kun / WorkBuddy 项目级提示
├── CLAUDE.md           ← Claude Code 项目级提示
├── LICENSE
├── README.md
├── CHANGELOG.md
├── references/         ← 12 篇深层文档（按需读）
├── scripts/            ← 19 个可执行脚本
├── assets/
│   └── install.ps1     ← 安装脚本
└── docs/
    ├── GUIDE.md        ← 本手册
    └── GUIDE.pdf
```

**注意**：目录名必须与 `SKILL.md` frontmatter 的 `name` 一致（kebab-case），不能有空格和中文。

### 3.5 装到项目里（而非全局）

只想让某个项目用这个技能：

```
你的项目/
├── CLAUDE.md                    ← 复制本仓库的 CLAUDE.md
├── industrial-digital-twin/     ← 整个技能目录放这里
└── ...你的代码
```

Claude Code 读项目根 `CLAUDE.md`；Codex / Kun / WorkBuddy 读 `AGENTS.md`。

### 3.6 WorkBuddy 的额外一步：MCP 配置

WorkBuddy 用户量大、MCP 支持完善，是四家里最依赖 MCP 的。**配置必须"合并"而不是"覆盖"**，否则同事原有的连接器全丢。

**步骤：**

1. 先备份 `%USERPROFILE%\.workbuddy\mcp.json` → `mcp.json.bak`
2. 只往 `mcpServers` 里**加 key**，不要重写整个文件
3. 存盘后到界面里给新连接器点**"信任"**，否则状态灯是红的
4. 也走界面：侧边栏 **插件 → MCP 服务器 → 配置 MCP**
5. **完全退出 WorkBuddy 再打开**，MCP 才会重新挂载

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

**不要改**项目根自动生成的 `.mcp.json`（带点的那个），程序会覆盖它。

### 3.7 DeepSeek Harness 的额外一步：MCP 配置

- 默认目录 `~/.dsh`（Windows 即 `%USERPROFILE%\.dsh`），可用 `DSH_HOME` 覆盖
- 全局层 `$DSH_HOME/cordis.patch.yml`；单 profile `$DSH_HOME/profiles/<name>/cordis.patch.yml`
- 语法是**顶层 YAML 数组 + `- insert:`**。先备份再追加；**绝不整文件覆盖**（里面常有你自己的模型、cookie、其它 MCP）

```yaml
- insert:
    - id: mcp-blenderwright
      name: '@deepseek-ai/dsh-mcp-client'
      config:
        serverName: blenderwright
        transport: stdio
        command: cmd
        args: ['/c', 'uvx', 'blenderwright']
        env:
          BLENDERWRIGHT_TOOLSETS: core      # 省 token；要用全部工具时删掉这行
        toolCallTimeoutMs: 120000
        reconnect: { enabled: true }
```

技能目录：`~/.dsh/skills/industrial-digital-twin/SKILL.md`（或项目级 `<项目>/.dsh/skills/`）。

---

## 第 4 章 · 装工具链（按需，不是全都要）

### 4.1 依赖分级总表

| 层级 | 组件 | 什么时候需要 | 安装方式 |
|---|---|---|---|
| **必需** | Python 3.10+ | 所有脚本 | 官网 / `winget` |
| **必需** | Node.js 20+ | GLB 优化与校验 | 官网 / `winget` |
| **建模** | Blender 5.2.x | 建模、烘焙、导出 | `winget --version 5.2.3` 或官网 |
| **增强** | blenderwright 扩展 | 让 AI 直接操控 Blender | GitHub Release |
| **照片重建** | COLMAP 或 ODM | 资料是照片时 | `winget` / Docker |
| **无人机** | ContextCapture / Metashape / ODM | 倾斜摄影数据 | 商业 / Docker |
| **点云** | PDAL / CloudCompare | 点云处理 | `winget` / 官网 |
| **验收** | Playwright（MCP 或 Node 直连） | 浏览器验收 | `npx` |
| **渲染** | 见 4.6 | 只有做照片级渲染时 | — |

**不选的模块不装。** 只做 L1 体块的项目不需要 COLMAP、不需要 Playwright、不需要渲染工具链。少装一个，将来少一处坏点。

### 4.2 Blender（必须）

```powershell
# Windows：版本必须钉死
winget install --id BlenderFoundation.Blender --version 5.2.3 -e --accept-source-agreements --accept-package-agreements
```

```bash
# macOS：brew 装的恒为 latest（会装到 5.3.x），要 5.2.x 就从官网下 dmg
# 官网：https://download.blender.org/release/Blender5.2/  → blender-5.2.3-macos-arm64.dmg

# Linux：解压即用
# https://download.blender.org/release/Blender5.2/blender-5.2.3-linux-x64.tar.xz
tar -xf blender-5.2.3-linux-x64.tar.xz
export PATH="$PWD/blender-5.2.3-linux-x64:$PATH"
```

**验证：** `blender --version` 必须输出 `Blender 5.2.x`。

### 4.3 blenderwright（强烈建议）

让 AI 直接操控 Blender 的扩展，279 个工具 / 32 个模块。

1. 从 GitHub Releases 下载 addon 压缩包
2. Blender → `Edit > Preferences > Get Extensions` → 右上 `▾` → **Install from Disk…** → 选压缩包 → 启用 **blenderwright**
3. 3D 视口按 `N` → **blenderwright** 标签 → **Start Server**（默认端口 9876）
4. 想每次自动启动：`Edit > Preferences > Add-ons > blenderwright` 勾 **Start server when Blender opens**
5. 原始 Python 默认关闭；确需执行任意脚本时在 N 面板勾 **Allow raw Python**（仅本次会话有效）

**备选**：mcp-for-blender 2.5.0（免费 Poly Haven 材质 / HDRI，无需 key）。
**两个插件只能二选一**，都占 9876 端口。

### 4.4 照片重建

| 引擎 | 装法 | 适合 |
|---|---|---|
| **COLMAP** | `winget install COLMAP.COLMAP` 或官网 | 免费、跨平台、脚本可调，照片通道首选 |
| **ODM** | Docker：`docker run ... opendronemap/odm` | 无人机整批处理 |
| **Metashape** | 商业软件 | 精度要求高的商业项目 |

**验证：** `colmap -h` 有输出。

### 4.5 点云与格式转换

| 工具 | 用途 | 装法 |
|---|---|---|
| PDAL | 点云格式转换与抽稀 | `winget install PDAL.PDAL` |
| CloudCompare | 点云目视检查、分类 | 官网 |
| IfcOpenShell（IfcConvert） | IFC → GLB | `pip install ifcopenshell` |

### 4.6 渲染工具链（只有做照片级渲染时）

| 档位 | 组件 | 说明 |
|---|---|---|
| R1 实时标准（默认） | 无新增 | 网页实时画面，Blender 自带 |
| R2 实时高写实 | Poly Haven HDRI | `fetch_hdri.mjs` 下载，只要 Node |
| R3 离线照片级 | Blender Cycles + OIDN | Blender 自带，CPU 可跑 |
| R4 对标实拍 | `flip-evaluator` `numpy` `pillow` + Blender 扩展（Perspective Match） | 比对报告 |
| R5 实景融合 | RealityScan 2.2 / COLMAP | 照片重建叠加 |

**R3 的显卡驱动**：NVIDIA ≥ 575 才能用 OptiX；AMD 需 HIP 运行库。**驱动只提醒、不代装**——它影响整机，由你或 IT 从厂商官网装。

**渲染前先测硬件：**

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/twin-render-check.ps1
python scripts/twin_render.py --benchmark
```

够格就直接渲；不够格就写清每个机位能到哪一档、要多久、差在哪，再按最大努力出图。

---

## 第 5 章 · 验证装好了

**不要相信"应该装好了"，要亲眼验证。**

### 5.1 验证文件在

```powershell
Get-ChildItem "$env:USERPROFILE\.claude\skills\industrial-digital-twin"
```

应该看到 `SKILL.md`、`references\`、`scripts\`、`skill.json`。

```powershell
# 四端一起查
foreach ($a in 'claude','codex','kun','workbuddy') {
  $p = "$env:USERPROFILE\.$a\skills\industrial-digital-twin\SKILL.md"
  "{0,-10} {1}" -f $a, (Test-Path $p)
}
```

### 5.2 验证 frontmatter

```powershell
Get-Content "$env:USERPROFILE\.claude\skills\industrial-digital-twin\SKILL.md" -TotalCount 5
```

必须看到：

```
---
name: industrial-digital-twin
description: "三维数字孪生建模与交付技能 v1.0..."
version: 1.0.0
```

### 5.3 验证 Agent 真的识别（最可靠）

| Agent | 怎么试 | 期望反应 |
|---|---|---|
| Claude Code | 说"我有个泵房要做数字孪生" | **先问五个问题**，不直接建模 |
| Codex | 同上 | 同上 |
| Kun | 输入 `/digital-twin` 或同上 | 同上 |
| WorkBuddy | 同上 | 同上 |

**没看到它先问你问题 = 技能没加载。** 回第 3 章查路径和 frontmatter。

### 5.4 验证 Kun 的清单

Kun 只按 `skill.json` 的 `assets[]` 加载 references：

```powershell
$d = "$env:USERPROFILE\.kun\skills\industrial-digital-twin"
$j = Get-Content "$d\skill.json" -Raw | ConvertFrom-Json
"version: $($j.version)"
"assets 数: $($j.assets.Count)"
$j.assets | ForEach-Object { if (-not (Test-Path "$d\$_")) { "缺: $_" } }
```

**任何一行输出"缺: ..." 都是错的**，说明 `assets[]` 与实际文件不一致。

### 5.5 验证脚本能跑

```powershell
$d = "$env:USERPROFILE\.claude\skills\industrial-digital-twin"
python "$d\scripts\twin-photo-intake.py" --help
python "$d\scripts\twin-level-check.py" --help
node   "$d\scripts\optimize_glb.mjs" --help
```

三个都有正常输出 = 脚本可用。

---

## 第 6 章 · 跑通第一个最小例子

**目标：从零到一份完整的审计包，约 20 分钟。** 不建模，只走流程，目的是确认工具链通。

### 6.1 建工作目录

```powershell
mkdir D:\twin-demo
cd D:\twin-demo
```

### 6.2 初始化审计包

```powershell
python "$env:USERPROFILE\.claude\skills\industrial-digital-twin\scripts\twin-audit-package.py" --project D:\twin-demo --init
```

生成六个文件：

```
.collab/
├── state.json                 当前进度与每步判据结果
├── photo-inventory.csv        每张照片的采用/剔除与原因
├── reconstruction-report.json 重建质量指标
├── accuracy-statement.md      精度声明
├── source-provenance.md       每个几何体的来源
└── deviation-log.md           与资料的偏差及原因
```

### 6.3 填一个最小的 L1 项目

```powershell
# state.json：声明等级
@'
{"project":"demo","skill_version":"1.0.0","level":"L1","mode":"A","steps":{"wizard":{"status":"done"}}}
'@ | Set-Content D:\twin-demo\.collab\state.json -Encoding utf8

# 照片清单：一行代表一张
@'
path,width,decision,reason
DSC_1.jpg,6000,keep,
'@ | Set-Content D:\twin-demo\.collab\photo-inventory.csv -Encoding utf8

# 来源声明
@'
| obj | source | accuracy |
|---|---|---|
| EQP_PUMP_WP01 | photo | L1 |
'@ | Set-Content D:\twin-demo\.collab\source-provenance.md -Encoding utf8
```

### 6.4 跑等级检查

```powershell
python "...\scripts\twin-level-check.py" --project D:\twin-demo --level l1
```

期望：`"ok": true`

**再试一次 L2 —— 应该失败**，因为它缺标定数据。这正好证明判据是真的在检查：

```powershell
python "...\scripts\twin-level-check.py" --project D:\twin-demo --level l2
```

### 6.5 检查审计包完整性

```powershell
python "...\scripts\twin-audit-package.py" --project D:\twin-demo
```

它会列出还缺哪几个文件。**L1 只需要三个文件，完整审计包需要六个** —— 这是有意的严格度分级。

### 6.6 最小例子完成

到这里你已经验证了：技能装好了、脚本能跑、判定生效、审计包会生成。

---

## 第 7 章 · 做一个真实项目

以一个**主排水泵房、只有手机照片**的项目为例，走完整流程。

### 7.1 先定等级

```powershell
# 客户要"数字孪生"，但只有手机照片 + 一份图纸
# 有图纸能标定 → 可以够到 L2
# 没有可动件要求 → 不需要 L3
```

**结论：L2 静态。** 写进 `state.json` 和 `accuracy-statement.md`。

### 7.2 出执行方案卡给客户确认

```
资料：手机照片 46 张 + 设备布置图 1 份（含尺寸标注）
目标：客户 three.js 场景，SDK 接入
等级：L2（关键尺寸误差 ≤ 2%）
模块：建模 ✓  数据 ✗  视频 ✗  渲染 R1
交付：GLB + manifest + twin-runtime.js + 精度声明 + 审计包
不动：客户的打包器、路由、主题、鉴权、原有 three 场景
```

**确认前不动手。** 这是铁律。

### 7.3 照片入库

```powershell
python "...\scripts\twin-photo-intake.py" --in photos --out .collab\photo-inventory.csv
```

它逐张读长边、判是否够分辨率，输出采用/剔除清单。

**门槛：** 长边 ≥ 2000 px 才参与几何；< 1200 px 只用于配色纹理。

### 7.4 重建

```powershell
python "...\scripts\twin-reconstruct.py" --engine colmap --input photos --workspace work --out work\model.ply
```

**判据（脚本会检查）：**

| 指标 | 门槛 | 不过怎么办 |
|---|---|---|
| 注册率 | ≥ 70% | 剔除模糊/逆光照片重跑；< 50% 直接转手工 |
| 重投影误差 | ≤ 1.0 px | 检查是否有变焦照片混入 |
| 点云密度 | ≥ 要求值 | 补拍 |

### 7.5 尺度标定（L2 的命门）

```powershell
python "...\scripts\twin-scale-calibrate.py" --ply work\model.ply ^
  --marker-a "x,y,z" --marker-b "x,y,z" --known-distance 1.435 ^
  --verify-a "x2,y2,z2" --verify-b "x2,y2,z2" --verify-known 0.8
```

**必须用第二个已知尺寸复测。** 只有一次标定、没有复测的，只能算 L1。

误差 ≤ 2% 才算 L2 达标；超了就是 L1，写进精度声明。

### 7.6 建模

在 Blender 里按规范建，关键是三条：

1. **命名协议**（脚本会强制检查）：
   ```
   EQP_<系统>_<位号>       设备根节点（Empty）
   LVL_<建筑>_F<层号>_<构件>  楼板、吊顶
   ```

2. **可动件后缀必须写对**，且独立成网格：
   ```
   __STATUS        运行/停机/报警变色
   __ROT_X/Y/Z     绕局部轴转
   __MOV_X/Y/Z     沿局部轴移动
   __FLOW_U/V      UV 滚动做流动
   ```

3. **不许出现** `Cube.001`、`Sphere.002`、中文名、空格。

**面数预算：**

| 对象 | 预算 |
|---|---|
| 主角设备（要近看） | 5k–50k |
| 配角设备 | 1k–8k |
| 建筑构件（墙/板/柱） | 每个 < 500 |
| 整场可见 | ≤ 60 万三角面、≤ 180 draw calls |

### 7.7 导出前门禁

```powershell
blender -b scene.blend --python-exit-code 1 --python "...\scripts\twin-gate.py" -- --out model.glb --profile l2
```

**退出码非 0 不许继续。** 它检查：命名、缩放没应用、负缩放、锚点类型、可动件有没有 `EQP_` 祖先、`__FLOW_*` 有没有 UV、材质有没有 Principled BSDF、面数与 draw call 估算。

### 7.8 优化与官方校验

```powershell
node "...\scripts\optimize_glb.mjs" raw\scene.glb public\model.glb
node "...\scripts\validate_glb.mjs" public\model.glb
```

**三条禁令：**

1. 不用 `gltf-transform optimize`（默认 flatten/join/palette 全开，层级被拍平、动态件全废）
2. 不用默认参数的 `prune`（默认删空叶子节点，`CAM_/SEN_/POI_` 锚点全没）
3. 不对含 `__ROT_*` 的整包跑 `instance`（同网格节点被合成一个，名字丢失）

**Khronos 官方校验 0 error 才算过。** 注意：Draco 压过的文件校验器数不出三角面（返回 0），面数以 `*.manifest.json` 为准。

**客户用 UE / Unity / Cesium 时，必须额外交一个兼容版**（无 Draco、无 WebP）。

### 7.9 接入客户系统

零侵入是硬指标。四条要求逐条可验收：

1. 只暴露一个入口，不往 `window` 上乱挂
2. 不打包自己的 `three`，用 `peerDependency` 复用宿主那份
3. 不改宿主的 `renderer` 配置；改了要保存原值，`dispose()` 还原
4. `dispose()` 必须释放 geometry / material / texture / RT，停 RAF，断连接

默认不发网络请求：`dataSource: null` 时零请求。

### 7.10 验收

**有 MCP 时**用 Playwright MCP；**没有 MCP 时**（Kun 默认关 MCP、Codex 部分支持）：

```powershell
node "...\scripts\twin-browser-check.cjs" --url http://localhost:5173 --out docs\acceptance
```

**七项全过才算交付：**

1. 控制台没有 `WebGL` 报错、没有 `THREE.*` 警告、没有未捕获异常
2. draw calls / 三角面 / FPS 都在预算内
3. manifest 里的 anchors 和 dynamic 全部注册成功，没有黑块或洋红材质
4. 点设备 → 高亮 → 详情；切告警 → **只有该设备**变色
5. 截图三张：正常巡检、数据运行态、告警联动
6. 反复进出视频/详情 10 次，textures 与 geometries 能回落（查泄漏）
7. 渲染档位对应的比对报告（R2/R3/R4 各有要求）

### 7.11 交付

```powershell
python "...\scripts\twin-audit-package.py" --project D:\project --init   # 补齐模板
# 逐项填写全部六个文件，然后：
python "...\scripts\twin-audit-package.py" --project D:\project          # 检查完整性
```

**移交前自检：换一台干净电脑，只照 `README-INTEGRATION.md` 操作，10 分钟内能不能跑起来？** 跑不起来就是文档没写完。

---

## 第 8 章 · 四种 Agent 的差异

技能内容**一份**，四处通用。差异只在入口：

| | Claude Code | Codex | Kun | WorkBuddy |
|---|---|---|---|---|
| 技能目录 | `~/.claude/skills/` | `~/.codex/skills/` | `~/.kun/skills/` | `~/.workbuddy/skills/` |
| 必需文件 | `SKILL.md` | `SKILL.md` | `SKILL.md` + **`skill.json`** | `SKILL.md` |
| 项目级提示 | `CLAUDE.md` | `AGENTS.md` | `AGENTS.md` | `AGENTS.md` |
| 显式调用 | `/industrial-digital-twin` | `/skills` 或自然语言 | `/digital-twin`、`/twin` | 自然语言 |
| MCP | 原生 | 部分支持 | **默认关闭** | 支持，配置在 `~/.workbuddy/mcp.json` |
| shell 工具名 | `Bash` | `shell` | `shell` | shell |

**对使用的影响：**

- **Kun 默认关 MCP** → 浏览器验收必须用 `twin-browser-check.cjs`（Node 直连）
- **Codex 子代理能力弱** → 大任务要自己拆成明确步骤给它
- **WorkBuddy 的 MCP 是合并写** → 只加 key、先备份、点"信任"、完全退出重开
- **各家 shell 工具名不同** → 所以技能正文只写"执行 `node scripts/xxx`"，不写"用 Bash 执行"

完整细节见 `references/09-agent-portability.md`。

---

## 第 9 章 · 常见问题

### Q1：装完 Agent 没反应，还是自己乱答

1. 确认路径对（第 5.1）
2. 确认 `SKILL.md` frontmatter 有 `name` 和 `description`
3. 确认目录名与 `name` 一致（都是 `industrial-digital-twin`）
4. **完全退出 Agent 再打开**（不是只关窗口）
5. Claude Code 用 `/` 看技能列表里有没有

### Q2：Kun 读不到 references

`skill.json` 的 `assets[]` 必须列出 `references/` 下**每一个**文件。Kun 只按这个清单加载，漏一个就读不到。

```powershell
# 核对
$d = "$env:USERPROFILE\.kun\skills\industrial-digital-twin"
$j = Get-Content "$d\skill.json" -Raw | ConvertFrom-Json
$j.assets | ForEach-Object { if (-not (Test-Path "$d\$_")) { "缺: $_" } }
```

### Q3：Blender 扩展装不上 / AI 连不上 Blender

- 版本必须是 5.2.x（5.1 及更早不支持，5.3 未验证）
- N 面板要显示 **Running**
- 端口 9876 不能被别的程序占用（两个 Blender 插件只能开一个）
- `Allow raw Python` 默认关，需要执行脚本时要勾上

### Q4：PowerShell 报"无法识别"或脚本整段失败

- `.ps1` 文件**必须有 UTF-8 BOM**，否则 PowerShell 5.1 按 GBK 解析中文会报错
- 脚本里**不能用 `??` 运算符**（5.1 不支持）
- 用 `-File` 方式运行：`powershell -NoProfile -ExecutionPolicy Bypass -File xxx.ps1`

### Q5：模型在浏览器里抖动

建筑 / 园区带大地坐标，导出时必须 `--center-model`，并把偏移量写进 manifest 的 `siteOrigin`。

### Q6：同网格的多个设备转不动

`gltf-transform instance` 会把同名节点合成一个 instanced 节点，名字全丢，`__ROT_*` 直接失效。
**导出和优化阶段都不要做文件级 instance 合并**，真正的合批放运行时（`InstancedMesh` / `BatchedMesh`）。

### Q7：锚点（CAM_/SEN_/POI_）导出后不见了

`gltf-transform prune` 默认 `keepLeaves=false`，会把只有名字没网格的锚点直接删掉。
必须加 `--keep-leaves true`，或直接用 `optimize_glb.mjs`（已内置断言）。

### Q8：告警变色影响了别的设备

材质没隔离。动态件必须有独立材质，或者在运行时做材质克隆（`material.clone()`）。

### Q9：WebP 能省显存吗

**不能。** WebP 只省下载体积，解压后显存反而 4–8 倍。要省显存用 KTX2。

### Q10：开了 Bloom 但完全不亮

renderer 的 tone mapping 把高光先压到 0–1，Bloom 阈值永远触发不了。
上后处理时必须 `NoToneMapping` + `HalfFloatType` + 末尾 `ToneMappingEffect`。

### Q11：`three` 报 `PCFSoftShadowMap has been removed`

three r187 已移除。改用 `PCFShadowMap` + `shadow.radius`。

### Q12：照片重建出来是糊的

- 照片不够（< 24 张）或重叠不够（< 70%）
- 混入了变焦照片（必须同一焦段）
- 有强逆光或硬阴影
- 移动物体（行人、车辆）没剔除

看 `reconstruction-report.json` 的注册率与重投影误差。

### Q13：不知道客户该报几级

看第 1 章的 Q3 表。**不能确定时按低一级报价**，并在精度声明里写清"可升级但要补资料"。

### Q14：渲染出来和照片不像

先看硬件档位（`twin-render-check.ps1`），再看 `render-profile.json` 是否两端共用。
**没有 R4 对标实拍报告，不能说"与实拍一致"。**

### Q15：能同时装两个平台吗

能。四家的根目录不同，同名技能可以共存。但**同一个平台上只装一份**。

---

## 附录 A · 一页速查

```powershell
# ── 安装 ──────────────────────────────────────
powershell -File assets\install.ps1 -Target all             # 装到四个 Agent
powershell -File assets\install.ps1 -Target all -WhatIf     # 预演，不写文件
powershell -File assets\install.ps1 -Target workbuddy       # 只装 WorkBuddy
powershell -File assets\install.ps1 -Target all -Uninstall  # 卸载

# ── 体检 ──────────────────────────────────────
powershell -File scripts\twin-env-check.ps1        # 环境体检（只读）
powershell -File scripts\twin-render-check.ps1     # 渲染硬件体检（只读）

# ── 照片流程 ──────────────────────────────────
python scripts\twin-photo-intake.py --in photos --out .collab\photo-inventory.csv
python scripts\twin-reconstruct.py --engine colmap --input photos --workspace work --out work\model.ply
python scripts\twin-scale-calibrate.py --ply work\model.ply --marker-a A --marker-b B --known-distance 1.435

# ── 点云 ──────────────────────────────────────
python scripts\twin-pointcloud-check.py --in cloud.las --expect-epsg 32650 --expect-unit m

# ── 门禁与校验 ────────────────────────────────
blender -b scene.blend --python-exit-code 1 --python scripts\twin-gate.py -- --out model.glb --profile l2
node scripts\optimize_glb.mjs raw\scene.glb public\model.glb
node scripts\validate_glb.mjs public\model.glb

# ── 等级与审计 ────────────────────────────────
python scripts\twin-level-check.py --project . --level l2
python scripts\twin-audit-package.py --project . --init
python scripts\twin-audit-package.py --project .

# ── 验收 ──────────────────────────────────────
node scripts\twin-browser-check.cjs --url http://localhost:5173 --out docs\acceptance

# ── 渲染（只有做 R2–R5 时）────────────────────
python scripts\twin_render.py --help
node scripts\fetch_hdri.mjs
```

---

## 附录 B · 脚本全表

| 脚本 | 作用 | 运行环境 |
|---|---|---|
| `twin-env-check.ps1` | 环境体检（只读） | PowerShell |
| `twin-render-check.ps1` | 渲染硬件体检（显存/驱动/内存） | PowerShell |
| `twin-photo-intake.py` | 照片入库与质量筛查 | Python |
| `twin-reconstruct.py` | 重建调度（COLMAP / ODM / Metashape） | Python |
| `twin-scale-calibrate.py` | 尺度标定与复测 | Python |
| `twin-pointcloud-check.py` | 点云三查（坐标系/高程/单位） | Python |
| `twin-gate.py` | 导出前门禁 | Blender 内 |
| `optimize_glb.mjs` | GLB 瘦身（保留契约） | Node |
| `validate_glb.mjs` | Khronos 官方校验 + 预算断言 | Node |
| `twin-level-check.py` | L1–L4 达标检查 | Python |
| `twin-audit-package.py` | 审计包生成与完整性检查 | Python |
| `twin-browser-check.cjs` | 无 MCP 时的 Playwright 验收 | Node |
| `twin_render.py` | Cycles 离线渲染 | Blender 内 |
| `twin_bake_lightmap.py` | lightmap 烘焙 | Blender 内 |
| `twin_compare.py` | 对标实拍（ΔE2000 / FLIP） | Python + Blender |
| `twin-lighting.mjs` | 实时端灯光对齐 | Node |
| `fetch_hdri.mjs` | HDRI 下载 | Node |
| `pbr_lookup.mjs` | 实测 PBR 材质查询 | Node |
| `twin_check_export.py` | 旧版门禁（保留兼容） | Blender 内 |

---

## 附录 C · 目录导航

| 我想… | 读哪篇 |
|---|---|
| 5 分钟跑通 | `references/00-quickstart.md` |
| 用手机照片建模 | `references/01-photo-pipeline.md` |
| 处理点云 | `references/02-pointcloud.md` |
| 无人机倾斜摄影 | `references/03-drone.md` |
| 矿山某类场景怎么建 | `references/04-mining-scenarios.md` |
| 客户该报几级 | `references/05-twin-levels.md` |
| 写审计包 | `references/06-audit.md` |
| 报错了 | `references/07-troubleshooting.md` |
| 导 IFC / STEP / DWG | `references/08-import-formats.md` |
| 换 Agent / 调试加载 | `references/09-agent-portability.md` |
| 通用交付全流程 | `references/10-general-delivery.md` |
| 照片级渲染 | `references/11-render-photoreal.md` |

---

**许可证**：MIT。见 [LICENSE](../LICENSE)。
