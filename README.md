# 工业数字孪生 SKILL

把**现场资料**变成**可进客户系统的三维数字孪生资产**。

输入：手机照片、无人机倾斜摄影、点云、IFC/BIM、CAD/STEP、图纸，或者什么都没有（凭描述）。
输出：GLB 模型 + 资产契约 + 零侵入运行时 + 精度声明 + 完整审计包。

为四种 AI Agent 而写：**Claude Code · Codex · Kun · WorkBuddy**。

**新用户从这里开始 → [`docs/GUIDE.md`](docs/GUIDE.md)（完整安装与使用手册，也有 [PDF](docs/GUIDE.pdf)）**

| 我想… | 看这个 |
|---|---|
| 从零装好并跑通第一个例子 | [`docs/GUIDE.md`](docs/GUIDE.md) · [PDF](docs/GUIDE.pdf) |
| 报错了 / 不知道怎么办 | [`FAQ.md`](FAQ.md) |
| 改了什么 | [`CHANGELOG.md`](CHANGELOG.md) |
| 想参与改进 | [`CONTRIBUTING.md`](CONTRIBUTING.md) |

---

## 30 秒了解它解决什么问题

现场只给你一沓手机照片，客户要一个"能进我们系统、尺寸能信、以后能接数据"的数字孪生。

传统做法靠老师傅的经验：拍哪些角度、怎么标定、面数控制在多少、哪里该手工建。这些经验**散在人脑子里，不可复制，不可审计**。

这个 SKILL 把经验变成**可执行的判定**：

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

---

## 它覆盖什么

### 矿山智能化装备与场景（九类，每类一张建模卡）

| 场景 | 核心可动件 | 最大坑 |
|---|---|---|
| 主排水泵房 | 闸阀手轮、泵轴 | 管路被遮挡拍不到 |
| 胶带机输送机 | 胶带滚动、滚筒旋转 | 胶带连续曲面易破；托辊要实例化 |
| 副立井井塔 / 井架 | 天轮、钢丝绳、罐笼升降 | 钢结构杆件细，照片会糊 |
| 提升机（本体+天轮+绳+容器） | 卷筒、钢丝绳、容器升降 | 钢丝绳必断，必须程序化生成 |
| 井筒 | — | 内部黑暗狭窄，照片基本没法用 |
| 主扇通风机 | 叶轮、风门 | 叶轮看不见；高速旋转频闪 |
| 压风机房 | 阀门 | 管路密集易穿模 |
| 厂房 / 建筑 | 门、卷帘门、行车 | 无人机只能拍外立面 |
| 消防 / 巡检机器人 | 臂关节、云台、履带 | 要区分工作状态与收纳状态 |

### 通用三维交付

工业厂房与产线、泵站水厂、变电站、隧道、市政管网、化工装置、园区与建筑、机房数据中心、仓储物流、港口堆场、交通枢纽、医疗实验室、展馆古建、农业粮库。

完整手册在 [`references/10-general-delivery.md`](references/10-general-delivery.md)。

---

## 安装

> **完整安装与使用手册：[`docs/GUIDE.md`](docs/GUIDE.md)（也有 PDF：[`docs/GUIDE.pdf`](docs/GUIDE.pdf)）**
> 包含：环境体检、四端安装、工具链清单、装完验证、最小例子、完整项目流程、FAQ。
> 下面只是最常用的三条命令。

### 方式一：一条命令装到四个 Agent（推荐）

```powershell
# 克隆或解压到任意位置后，进入目录
powershell -NoProfile -ExecutionPolicy Bypass -File assets/install.ps1 -Target all
```

它会把本技能铺到四处：

| Agent | 安装位置 |
|---|---|
| Claude Code | `~/.claude/skills/industrial-digital-twin/` |
| Codex | `~/.codex/skills/industrial-digital-twin/` |
| Kun | `~/.kun/skills/industrial-digital-twin/` |
| WorkBuddy | `~/.workbuddy/skills/industrial-digital-twin/` |

只装某一个：`-Target claude` / `-Target codex` / `-Target kun` / `-Target workbuddy`
先看会做什么、不实际写入：加 `-WhatIf`
卸载：加 `-Uninstall`

### 方式二：手动复制

四家的技能格式同构，把整个目录复制到对应位置即可：

```
~/.claude/skills/industrial-digital-twin/
├── SKILL.md          ← 入口（必需）
├── skill.json        ← Kun 必需，其余几家可留可删
├── AGENTS.md         ← Codex / Kun / WorkBuddy 项目级提示
├── CLAUDE.md         ← Claude Code 项目级提示
├── references/       ← 深层文档（按需读）
├── scripts/          ← 可执行脚本
└── assets/           ← 安装脚本
```

### 依赖（按需，不是全都要）

| 层级 | 组件 | 什么时候需要 |
|---|---|---|
| 必需 | Python 3.10+ | 工具链、照片处理 |
| 必需 | Node.js 20+ | GLB 优化与校验 |
| 建模 | Blender 5.2.x | 建模、烘焙、导出 |
| 照片重建 | COLMAP、或 ODM（Docker） | 资料是照片时 |
| 无人机 | ContextCapture / Metashape / ODM | 倾斜摄影数据 |
| 点云 | PDAL / CloudCompare | 点云处理 |
| 验收 | Playwright（MCP 或 Node 直连） | 浏览器验收 |

**先体检，再安装：**

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/twin-env-check.ps1
```

它只读、不装，告诉你缺什么、缺的为什么需要、怎么装。

> **Blender 必须钉 5.2.x。** `blenderwright` 只在 5.2 LTS 上测过；`winget` 的 latest 已经是 5.3.0，直接装 latest 会拿到未验证版本。

---

## 使用

### 在 Claude Code 里

装好后直接说你要做的事，例如：

```
我有个主排水泵房要做数字孪生，现场只有手机照片
```

或者显式调用 `/industrial-digital-twin`。

它会先问你五个问题（交付模式 / 对象与等级 / 资料类型 / 进谁的壳 / 渲染档位），然后输出一张**执行方案卡**等确认。**确认前不会动手。**

### 在 Codex 里

把技能装到 `~/.codex/skills/` 后，新开会话直接描述任务即可。项目里放了 `AGENTS.md` 时，Codex 会自动读取。

### 在 Kun 里

装到 `~/.kun/skills/` 后，输入 `/digital-twin` 或 `/twin`，`skill.json` 里的触发词也会命中自然语言。

### 在 WorkBuddy 里

装到 `~/.workbuddy/skills/` 后，新开会话直接描述任务即可（项目里放了 `AGENTS.md` 会自动读取）。
需要 Blender / 浏览器操控时，按 `references/09-agent-portability.md` §8 把 `blenderwright` 等连接器**合并**写进 `~/.workbuddy/mcp.json`（先备份，只加 key，不要整文件覆盖），存盘后到界面里点"信任"，再完全退出重开。

---

## 最关键的约定：等级

**客户说"要数字孪生"，你必须先落成一个等级**，否则工期和报价无从谈起。

| 等级 | 客户想干什么 | 你能承诺什么 | 资料门槛 |
|---|---|---|---|
| **L1 示意** | 汇报、展示、认得出来 | 外形可辨认、比例大致对 | 照片 ≥ 8 张或草图 |
| **L2 静态** | 量尺寸、做空间规划 | 关键尺寸误差 ≤ 2% | **必须有标定物或图纸** |
| **L3 动态** | 看设备怎么动 | 可动件行程正确、能播 | L2 + 运动关系说明 |
| **L4 融合** | 接实时数据做诊断 | 点位与实测一致 | L3 + 点位表 + 数据接口 |

**只能降不能升**：资料不达标时当场降级并告知，不能硬承诺。

详见 [`references/05-twin-levels.md`](references/05-twin-levels.md)。

---

## 核心原则：每个几何体都要能回答"你从哪儿来的"

这是这个 SKILL 区别于普通建模服务的核心。每个项目强制产出审计包：

```
.collab/
├── state.json                 断点续跑状态（Agent 中断后能接上）
├── photo-inventory.csv        每张照片的采用/剔除与原因
├── reconstruction-report.json 重建质量指标（注册率/误差/标定）
├── accuracy-statement.md      精度声明（实测/图纸/估计/未知，逐项列）
├── source-provenance.md       每个几何体的来源
└── deviation-log.md           与资料的偏差及原因
```

四种来源，必须穷尽：**照片重建 / 图纸 / 手工 / 程序生成**。答不出来的一律标"示意"。

详见 [`references/06-audit.md`](references/06-audit.md)。

---

## 脚本一览

所有脚本都是**纯命令行**，参数化，不依赖任何 Agent 的 API。退出码 0 通过、非 0 按 `hint` 修。

| 脚本 | 作用 |
|---|---|
| `twin-env-check.ps1` | 环境体检（只读） |
| `twin-photo-intake.py` | 照片入库、质检、生成 inventory |
| `twin-reconstruct.py` | 照片重建调度（引擎可配） |
| `twin-scale-calibrate.py` | 尺度标定 + 复测验证 |
| `twin-pointcloud-check.py` | 点云三查：坐标系 / 高程基准 / 单位 |
| `twin-gate.py` | 导出前门禁（Blender 内运行） |
| `optimize_glb.mjs` | GLB 保留契约的瘦身 |
| `validate_glb.mjs` | Khronos 校验 + 预算断言 |
| `twin-level-check.py` | L1–L4 达标检查 |
| `twin-audit-package.py` | 审计包完整性检查 / 生成模板 |
| `twin-browser-check.cjs` | 无 MCP 时的 Playwright 验收 |
| `twin_render.py` | Cycles 离线渲染 / 测速 |
| `twin_bake_lightmap.py` | lightmap 烘焙 |
| `twin_compare.py` | 对标实拍：色卡校色 + ΔE2000 + FLIP |
| `twin-lighting.mjs` | 实时端与离线渲染对齐 |
| `fetch_hdri.mjs` | HDRI 下载 + 校验 + 署名 |
| `pbr_lookup.mjs` | 实测材质查询 |

---

## 文档地图（按任务查，不要通读）

| 我在做什么 | 读哪篇 |
|---|---|
| **装软件、装技能、跑第一个例子** | **[`docs/GUIDE.md`](docs/GUIDE.md)**（PDF：[`docs/GUIDE.pdf`](docs/GUIDE.pdf)） |
| **报错、不知道怎么办** | [`FAQ.md`](FAQ.md) · [`references/07-troubleshooting.md`](references/07-troubleshooting.md) |
| 想知道改了什么 | [`CHANGELOG.md`](CHANGELOG.md) |
| 想参与改进 | [`CONTRIBUTING.md`](CONTRIBUTING.md) |
| 第一次用，想跑个最小例子 | [`references/00-quickstart.md`](references/00-quickstart.md) |
| 资料是照片 | [`references/01-photo-pipeline.md`](references/01-photo-pipeline.md) |
| 资料是点云 | [`references/02-pointcloud.md`](references/02-pointcloud.md) |
| 资料是无人机 | [`references/03-drone.md`](references/03-drone.md) |
| 矿山任意场景 | [`references/04-mining-scenarios.md`](references/04-mining-scenarios.md) |
| 定等级 / 报价 | [`references/05-twin-levels.md`](references/05-twin-levels.md) |
| 交付 / 审计 | [`references/06-audit.md`](references/06-audit.md) |
| 出错 / 报错 | [`references/07-troubleshooting.md`](references/07-troubleshooting.md) |
| IFC / STEP / 资料识别 | [`references/08-import-formats.md`](references/08-import-formats.md) |
| 在多个 Agent 间移植 / 调试加载 | [`references/09-agent-portability.md`](references/09-agent-portability.md) |
| 通用三维交付全流程 | [`references/10-general-delivery.md`](references/10-general-delivery.md) |
| 照片级渲染 | [`references/11-render-photoreal.md`](references/11-render-photoreal.md) |

全部文档约 20 万字。**按需读，不要通读。** 主文件 `SKILL.md` 只有 395 行，它的职责是路由与判定。

---

## 版本

当前版本 **1.0.0**。变更记录见 [CHANGELOG.md](CHANGELOG.md)。

---

## 边界（必须向客户说清）

- **没有官方三视图 / 竣工模型时，外形只能"公开资料 + 现场照片复原"，不能说 100% 一致。** 精度声明必须分项写"实测 / 估计 / 未知"。
- **照片重建在矿山现场有很大不确定性**：粉尘、逆光、遮挡、设备密集、井下黑暗。资料不达标时等级必须降档。
- **这个 SKILL 只管"把资料变成可信资产"**，结构安全、设备功能、生产调度不在范围内。

---

## 许可

MIT。见 [LICENSE](LICENSE)。
