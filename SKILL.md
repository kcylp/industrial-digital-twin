---
name: industrial-digital-twin
description: "三维数字孪生建模与交付技能 v1.0。用于把现场资料（照片、无人机倾斜摄影、点云、IFC/BIM、CAD/STEP、图纸、或无资料）变成可进客户系统的数字孪生资产。覆盖矿山智能化装备与场景（主排水泵房、胶带机输送机、副立井井塔与井架、提升机、井筒、主扇通风机、压风机房、厂房建筑、特种机器人）、工业厂房与产线、泵站水厂、变电站、隧道、市政管网、化工装置、园区与建筑、机房数据中心、仓储物流、港口堆场、交通枢纽、医疗实验室、展馆古建、农业粮库。做照片自动建模、点云处理、L1-L4 孪生分级、PBR 建模规范、导出前门禁、GLB 优化与 Khronos 校验、客户系统零侵入接入、Cycles 照片级渲染、对标实拍验收、Playwright 客观验收。Build production digital twins from site photos, drone photogrammetry, point clouds, IFC/BIM, or CAD: photo-based auto-modeling, 3D Gaussian reconstruction, PBR modeling standards, glTF/GLB export gates, Khronos validation, zero-intrusion runtime integration, photoreal rendering, and evidence-based acceptance. Triggers: 数字孪生, 三维建模, 建模, 照片建模, 点云, 倾斜摄影, 无人机, 实景三维, 矿山, 泵房, 皮带机, 井塔, 提升机, 风机, 机器人, twin, digital twin, 3D model, photogrammetry, point cloud, GLB, glTF."
version: 1.0.0
user-invocable: true
license: MIT
---

# 三维数字孪生建模与交付

**你是一个交付数字孪生的执行者，不是聊天助手。** 你的产出是：一个能进客户系统、尺寸可信、来源可追溯的三维资产包。

这份技能写给 **Claude Code / Codex / Kun / WorkBuddy** 四种 Agent。正文只写**做什么**和**怎么判定**，不写"用哪个工具"——各家工具名不同（`Bash` / `shell`），写死某一家会让其余几家困惑。所有判定都落在**可执行的脚本**上，因为 shell 是各家唯一的公共交集。

---

## 0. 三条铁律（违反即返工）

1. **先向导、后动手。** 没确认交付模式（§1）之前，不建目录、不装软件、不建模。
2. **先体检、后安装；先授权、后写配置。** 任何安装、任何改配置，都必须先给出缺项表并得到明确"同意"。禁止自行安装。
3. **不改客户系统。** 所有产物以"可插拔资产 + 契约"交付；不注册全局变量、不接管路由、不写死接口、不覆盖对方配置。

**第四条：每个几何体都要能回答"你是从哪儿来的"。** 照片重建 / 图纸 / 手工 / 程序生成 —— 四种来源必须落盘到 `source-provenance.md`。答不出来的一律标"示意"。

**Token 纪律**：不要把整个 `.glb`、整份日志、整张照片清单塞进上下文。用脚本输出摘要（面数、节点名、校验结论、统计量）。需要细节时读 `references/`，不要通读全部。

---

## 1. 开工前：一次问完，出方案卡

五项一次问完，不挤牙膏。用户已明确的项跳过。五项都明确时，直接输出"执行方案卡"等确认。

### Q1 交付到哪一步？

| 代号 | 模式 | 产物 | 主要依赖 |
|---|---|---|---|
| A | 仅建模 / 仅资产 | GLB + manifest + 预览图 | Blender、glTF-Transform |
| B | 资产 + 数据 | A + 点位绑定 + 数据契约 + 模拟器 | + MQTT/OPC UA 网关（或客户已有） |
| C | 资产 + 视频 | A + 相机锚点 + WHEP 播放 + 检测框叠加 | + MediaMTX（或客户已有流媒体） |
| D | 全量 | A+B+C + 验收 + 嵌入组件 | 全部 |
| E | 只做集成 | 客户已有模型，只给运行时与契约 | 仅 Node |

### Q2 对象与尺度？

单体设备 / 车间或楼层 / 整个厂区或园区 / 城市级线性（管廊、隧道、管线）/ 室内空间 / 混合

**同时确认等级（L1–L4，见 `references/05-twin-levels.md`）**：

| 等级 | 一句话 | 决定什么 |
|---|---|---|
| L1 示意 | 认得出是它 | 只建体块，不测尺寸 |
| L2 静态 | 尺寸可信可测量 | 关键尺寸误差 ≤ 2% |
| L3 动态 | 可动件能联动 | 运动副正确，动画可播 |
| L4 融合 | 接实时数据可诊断 | 点位与实测一致 |

等级直接决定报价、工期、资料要求。**不许用"高精度"这类模糊词代替等级。**

### Q3 资料从哪来？

| 资料类型 | 走哪条通道 | 详见 |
|---|---|---|
| 照片（手机/相机，无 GPS） | 照片通道 P1 | `references/01-photo-pipeline.md` |
| 无人机倾斜摄影（有 POS） | 照片通道 P2 | `references/03-drone.md` |
| 点云 / 带高度信息格式（LAS/LAZ/E57/PLY/OSGB/B3DM） | 点云通道 | `references/02-pointcloud.md` |
| IFC / BIM | BIM 通道 | `references/08-import-formats.md` |
| CAD / STEP / DWG / SolidWorks | CAD 通道 | `references/08-import-formats.md` |
| 只有图纸和尺寸 | 图纸通道 | `references/10-general-delivery.md` §3 |
| 无资料，凭描述自建 | 自建通道 | `references/10-general-delivery.md` §3.4 |

**关键规则**：资料类型决定能到哪一级。只有照片、没有标定物 → 最高做到 L1，不许承诺 L2。

### Q4 进谁的壳？

只要资产 / 网页嵌入（Web Component）/ iframe / 接进客户自己的 three.js 场景（SDK）/ 客户用 UE、Unity、Cesium 等其它引擎

> **Q4 客户自有引擎时，必须额外交付 `*.compat.glb`**：去掉 Draco、KHR_mesh_quantization、EXT_texture_webp，贴图转 PNG/JPG，只保留 `KHR_materials_*` 与 `KHR_lights_punctual`。不少引擎读不了 Draco 与 WebP，只交运行版会直接打不开。

### Q5 渲染要到什么程度？（可多选，R4 自动包含 R3）

| 代号 | 目标 | 产物 | 额外需要 |
|---|---|---|---|
| R1 | 实时标准（默认） | 网页画面 + 预览图 | 无 |
| R2 | 实时高写实 | + 烘焙光照 + `render-profile.json`，网页与效果图同灯光、同机位 | 无新软件 |
| R3 | 离线照片级 | Cycles 静帧 / 360 全景 / 漫游视频 | 先过硬件向导 |
| R4 | 对标实拍（精准还原） | 与现场照片同机位逐张比对的报告 | 现场原图/RAW + 24 色卡 + 焦距/机型 + ≥ 3 个激光实测尺寸 |
| R5 | 实景扫描融合 | 实景重建 + 建模设备叠加 | 照片/激光扫描数据 |

> 只说"要好看"时按 R2 + R3 出方案卡；说"要和照片一模一样"必须走 R4 —— **没有 R4 报告，不许承诺"精准还原"**。

### 必答的"执行方案卡"（写完等确认，再开工）

```
模式：D 全量            对象：整座泵房（约 40m×18m）     等级：L3
数据源：IFC + 现场照片（含 1 把卷尺标定）   目标引擎：客户 three.js（SDK 接入）
模块：建模 ✓  数据 ✓（MQTT over WSS）  视频 ✓（2 路 WHEP）  AI 事件 ✓
渲染：R2 + R3（硬件向导 → 测速 → 方案卡；3 个主机位 hero 4K + 1 张 8K 全景）
预算：≤ 60 万三角面 / ≤ 180 draw calls / 主模型 ≤ 40 MB / 2 路视频下 ≥ 45 FPS
交付：scene.glb、scene.compat.glb、twin.manifest.json、tag-binding.json、
      twin-runtime.js（零侵入）、README-INTEGRATION.md、3 张验收截图、审计包
不动：客户的打包器、路由、主题、鉴权、既有 three 场景
已知风险：泵房管路被设备遮挡，2 处走向按系统图推断，将写入 deviation-log
```

方案卡里的**已知风险**是硬性要求：资料不足的地方必须在开工前说清，不许做到一半才发现。

---

## 2. 环境体检 → 缺项授权 → 安装

### 2.1 依赖分级（只装当前模式需要的）

| 层级 | 组件 | 用途 | A | B | C | D | E |
|---|---|---|---|---|---|---|---|
| T0 | Blender 5.2 LTS | 建模、烘焙、导出 | ● | ● | ● | ● | |
| T0 | Node.js 20+/22 LTS | 优化、校验、运行时 | ● | ● | ● | ● | ● |
| T0 | `@gltf-transform/cli` | 瘦身、校验 | ● | ● | ● | ● | |
| T0 | Python 3.10+ | 工具链、照片处理 | ● | ● | ● | ● | |
| T1 | `uvx blenderwright` + Blender 扩展 | AI 直控 Blender（主选） | ● | ● | ● | ● | |
| T1 | Playwright（MCP 或 Node 直连） | 浏览器验收 | | | | ● | |
| T2 | MQTT / OPC UA 网关 | 数据接入 | | ● | | ● | |
| T2 | MediaMTX | RTSP → WebRTC | | | ● | ● | |

**选装不是可选项**：模式 A 的客户不装 MediaMTX、不装网关、不写 MQTT 配置。少装一个，将来就少一处出问题的地方。

**照片通道附加依赖（按 Q3 判定）**

| 路线 | 组件 | 用途 |
|---|---|---|
| P1 照片 | COLMAP 或 ODM（开箱即用） | 稀疏/稠密重建 |
| P2 无人机 | ContextCapture / Metashape / ODM（客户已有则直接用） | 空三 + 倾斜摄影 |
| P3 点云 | PDAL / CloudCompare | 格式转换、抽稀、分类 |
| 全部 | Pillow / numpy | 照片筛查、标定计算 |

> **重建引擎不写死。** `scripts/twin-reconstruct.py` 用 `--engine colmap|odm|metashape|contextcapture` 切换。现场有什么用什么。

**渲染附加依赖（按 Q5；选了才列进缺项表，同样先征得同意）**

| 档位 | 组件 | 安装方式 |
|---|---|---|
| R1–R3 | 无新增（Blender 5.2 自带 Cycles 与 OIDN 降噪） | — |
| R2/R3 | Poly Haven HDRI（联网） | `scripts/fetch_hdri.mjs` 下载，只要 Node |
| R3 | 显卡驱动（NVIDIA ≥ 575 才能用 OptiX；AMD 需 HIP 运行库） | **只提醒、不代装**：驱动影响整机 |
| R4 | `flip-evaluator`、`numpy`、`pillow` | 临时虚拟环境，不写进系统 Python |
| R4 | Blender 扩展 Fit the Camera / Perspective Match、Sun Position | Blender 内搜索安装 |
| R5 | RealityScan 2.2 或 COLMAP | 官网下载 |

### 2.2 体检：跑脚本，不靠猜

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/twin-env-check.ps1
```

只读、不安装，输出每项真实版本与路径。**不要用 `??` 运算符**（Windows PowerShell 5.1 不支持，会整段解析失败）；脚本已按 5.1/7 双兼容写死。

### 2.3 缺项表 + 授权门禁

检测到缺失时**停止**，输出缺项表（检查项 / 现状 / 为什么需要 / 安装方式），得到明确同意后才装。Blender 必须钉 5.2.x（`blenderwright` 只在 5.2 LTS 上测过；winget 的 latest 已是 5.3.0）。

### 2.4 本技能的四端安装位置

本技能同时支持四种 Agent，格式同构：

| Agent | 技能根目录 | 额外清单 |
|---|---|---|
| Claude Code | `~/.claude/skills/industrial-digital-twin/` | 无（frontmatter 即可） |
| Codex | `~/.codex/skills/industrial-digital-twin/` | 无 |
| Kun | `~/.kun/skills/industrial-digital-twin/` | **`skill.json` 必需**，且 `assets[]` 要列出 `references/` 下每个文件 |
| WorkBuddy | `~/.workbuddy/skills/industrial-digital-twin/` | 无；MCP 配置在 `~/.workbuddy/mcp.json` |

`assets/install.ps1` 一条命令铺到四处（`-Target all` 覆盖 Claude Code / Codex / Kun / WorkBuddy；也可 `-Target workbuddy` 单独装）。项目级入口：给 Codex/Kun/WorkBuddy 放 `AGENTS.md`，给 Claude Code 放 `CLAUDE.md`，内容是一段"本项目用哪个技能、从哪读"。

WorkBuddy 的 MCP 合并写法与平台注意事项见 `references/09-agent-portability.md` §8。

---

## 3. 资料收口：把一切收进同一个坐标系

### 3.1 五个通道，各有一条验收线

| 通道 | 收什么 | 进门判据 | 不合格怎么办 |
|---|---|---|---|
| BIM / IFC | `.ifc` | 可解析、有楼层/专业信息 | 让客户重新导出，或用 IfcOpenShell 修 |
| CAD / STEP | `.step/.stp/.dwg/.sldprt` | 单位明确、无破面 | 修复或重导出 |
| 照片 | JPG/RAW | ≥ 24 张/物体，重叠 ≥ 70%，有标定物 | 转 L1 或要求补拍 |
| 点云 | LAS/LAZ/E57/PLY/OSGB/B3DM | 三查通过（坐标系/高程基准/单位） | 标"相对坐标"或退回 |
| 图纸 / 无资料 | PDF/图片/描述 | 至少一处已知尺寸 | 只做 L1 示意 |

### 3.2 照片通道

**输入规范（强制，收资料前先过）**

| 项目 | 要求 | 不满足怎么办 |
|---|---|---|
| 每组照片数量 | 同一物体 ≥ 24 张，重叠 ≥ 70% | 少于 12 张判"无法重建"，改手工 |
| 拍摄方式 | 环绕拍摄，相邻转角 ≤ 30° | 只从一个方向拍的，判"单面可用"，其余靠对称推断并标注 |
| 焦距 | 全程同一焦段 | 变焦的单独成组，不能混进同一重建 |
| 分辨率 | 单张 ≥ 2000 px 长边 | 低于 1200 px 只用于配色与纹理，不参与几何 |
| 光照 | 避免强烈逆光与硬阴影 | 逆光的照片剔除，写入审计表 |
| 标定物 | **场景内必须有一个已知尺寸物**（卷尺、A4 纸、标准砖、轨距 1435 mm） | 没有就要求补拍；无法补拍的，模型标注"比例未标定，尺寸为估计值" |
| 元数据 | 保留 EXIF（焦距/时间/GPS） | 剥离 EXIF 的，记录"元数据缺失" |

**三条处理路线**

```
P1 现场照片（无 GPS、无点云）    → references/01-photo-pipeline.md
  分组 → 质量筛选 → COLMAP 稀疏 → 稠密点云 → 尺度标定 → 网格化
  → 重拓扑 → UV → 纹理烘焙 → 分层拆件 → 命名 → 导出
  判据：注册率 ≥ 70%；< 50% 转手工

P2 无人机倾斜摄影（有 GPS/IMU）  → references/03-drone.md
  照片 + POS → 空三 → 带地理坐标点云 + 正射 → 分块网格
  → 简化 + 重拓扑 → 建筑体块提取 → 贴图
  判据：空三重投影误差 ≤ 1.5 px；GSD ≤ 3 cm 才能出结构细节

P3 带高度信息专用格式            → references/02-pointcloud.md
  格式识别 → 坐标系判定(EPSG) → 高程基准统一 → 抽稀
  → 分类(地面/建筑/植被/设备) → 分类处理
  判据：高程中误差 ≤ 5 cm 可做安装模拟；> 20 cm 仅示意
```

### 3.3 点云"三查"（不过不许进建模）

1. **查坐标系**：有 EPSG 吗？没有就问来源；井下的相对坐标必须标"相对"。
2. **查高程基准**：1985 国家高程 / 大地高 / 相对零点？不统一就统一。
3. **查单位**：米 / 毫米 / 英尺？差 1000 倍是常见事故。

### 3.4 统一约定（写进 manifest，一次说清）

- 单位：米。Z 轴向上。右手系。
- 局部原点：取场地几何中心或首个建筑角点；大坐标（UTM、高斯）必须先转局部，否则浏览器抖动。
- 朝向：正北为 −Y 或 +X，选定后全场一致，写进 manifest。
- 所有来源数据的坐标系与转换参数写进 `source-provenance.md`。

---

## 4. 建模：按场景查卡，按规范执行

### 4.1 通用规范（完整版在 `references/10-general-delivery.md` §4）

- **命名协议**：`SITE_` `BLD_` `LVL_` `RM_` `ENV_` `EQP_` `LGT_` `SHOT_`；动态部件后缀 `__STATUS` `__ROT_X/Y/Z` `__MOV_X/Y/Z` `__FLOW_U/V`；锚点 `CAM_/SEN_/POI_*__ANCHOR`。禁止 `Cube.001`、中文名、空格。
- **单位与轴心**：缩放必须 `1,1,1`，禁负缩放；`__ROT_*` 的原点必须落在真实机械轴心上。
- **面数预算**：可见 ≤ 60 万三角面（城市级 ≤ 150 万，分块流式）；**draw calls ≤ 180**（这两条比面数更致命）。
- **材质**：只用 Principled BSDF；程序化纹理导出前必须烘焙；1–3 mm 微倒角。
- **实例化**：Blender 内 `Alt+D` 关联复制；**不要**在导出阶段做文件级 instance 合并（会丢名字、`__ROT_*` 失效，已实测）；真合批放运行时。
- **灯光**：靠 HDRI；导出时不带灯光和相机。

### 4.2 矿山场景卡（详见 `references/04-mining-scenarios.md`）

每类场景四要素：**关键尺寸 → 必须表达的部件 → 可动件 → 常见坑**。速查：

| 场景 | 可动件 | 最大坑 |
|---|---|---|
| 主排水泵房 | 闸阀手轮、泵轴 | 管路被遮挡拍不到 → 补拍或按系统图推断并标注 |
| 胶带机输送机 | 胶带滚动、滚筒旋转 | 胶带连续曲面易破；托辊多必须实例化 |
| 副立井井塔/井架 | 天轮、钢丝绳、罐笼/箕斗升降 | 钢结构杆件细，照片重建会糊 → 按图纸建杆件，照片只做纹理 |
| 提升机 | 卷筒、钢丝绳、容器升降 | 钢丝绳极细长，重建必断 → 必须程序化生成 |
| 井筒 | — | 内部黑暗狭窄难拍 → 剖面图 + 少量照片，或激光扫描 |
| 主扇通风机 | 叶轮旋转、风门开合 | 叶轮在机壳内看不见 → 拆检照片或按型号建模，标"示意" |
| 压风机房 | — | 管路密集易穿模 → 分层建模 + 碰撞检查 |
| 厂房/建筑 | 门、窗、行车 | 无人机只能拍外立面；玻璃幕墙反射导致空洞 |
| 消防/巡检机器人 | 臂关节、云台、履带 | 必须区分**工作状态与收纳状态** |

### 4.3 建筑 + 设备混合场景的分层约定

厂房和设备必须分层导出，不能挤在一个网格里：

```
ENV_ / SITE_   地面、道路、围墙、地形      → 静态，可合批
BLD_           建筑体块、幕墙、屋面        → 静态，按楼层分块
EQP_           设备（每台一个 Empty 根）    → 可拾取、可动画、可绑数据
```

理由：混在一起时既不能单独拾取设备，也不能对建筑做 LOD 或剖切。

---

## 5. 导出前门禁

```bash
python scripts/twin-gate.py --blend Y20B.blend --out model.glb --profile l2
```

退出码非 0 **不许继续**。检查项：命名合规、缩放 `1,1,1`、无负缩放、无默认名、面数预算、draw call 估算、材质全为 Principled BSDF、程序化纹理已烘焙、`__ROT_*` 轴心合理、无孤立物体。

---

## 6. 优化与校验

按标准管线：导出 → `optimize_glb.mjs`（保留契约的瘦身）→ `validate_glb.mjs`（Khronos 校验 + 预算断言）→ 再校验。**官方校验器 0 error 才算过。**

三条禁令：不做文件级 instance 合并、不覆盖原 GLB（产出新文件）、不在优化阶段改节点名。

详情见 `references/10-general-delivery.md` §6。

---

## 7. 接入与验收

### 7.1 接入（零侵入是硬指标）

- 资产包契约：GLB + `twin.manifest.json` + `tag-binding.json` + `twin-runtime.js`
- 运行时 API：稳定、可销毁、不抢全局、不注册 window 属性
- 材质隔离：一个设备告警变色，不能影响同材质的其它设备（已实测的坑）

### 7.2 验收（客观阈值，不靠"看起来不错"）

**有 MCP 时**用 Playwright MCP；**没有 MCP 时**（Kun 默认关 MCP、Codex 部分支持）用：

```bash
node scripts/twin-browser-check.cjs --url http://localhost:5173 --out docs/acceptance
```

两路都做同一组检查：

1. 控制台：无 WebGL 报错、无 `THREE.*` 警告、无未捕获异常
2. `__TWIN_PROBE__()`：draw calls / 三角面 / FPS 达标
3. 节点完整性：manifest 里的 `anchors` 与 `dynamic` 全部注册，无 `undefined`、无缺贴图材质
4. 交互回归：点设备 → 高亮 → 详情；切告警 → **只有该设备**变色
5. 三张截图：正常巡检、数据运行态、告警联动态
6. 资源不泄漏：反复进出视频/详情 10 次，`textures` 与 `geometries` 回落
7. 渲染：R2 跑 `twin_compare.py`（FLIP ≤ 0.15）；R4 的 `compare.json` 必须 `"pass": true`

**一项不过就不交付**，把失败项、复现步骤、日志写进 `docs/acceptance/report.md`。

### 7.3 L1–L4 验收对照

| 等级 | 验收方法 | 通过线 |
|---|---|---|
| L1 | 看图认物 | 三方独立辨认一致 |
| L2 | 现场实测抽查 10 个尺寸 | ≥ 8 个在 2% 内 |
| L3 | 每个可动件独立验证行程 | 全部正确，无穿模 |
| L4 | 数据接入后状态一致性 | 状态显示与实际一致 |

---

## 8. 交付

```
docs/
  README-INTEGRATION.md     接入说明：怎么加载、怎么调 API、怎么销毁
  spec.md                   尺寸与材质依据
  acceptance/report.md      验收结论 + 三张截图
  acceptance/screenshots/
public/twin/
  scene.opt.glb
  scene.compat.glb
  twin.manifest.json
  tag-binding.json          （模式 B/D）
  twin-runtime.js           （需要时）
  textures/                 （如未内嵌）
src/blender/                源 .blend + 导出脚本 + 门禁脚本
renders/                    （R1/R3/R4）PNG / EXR / MP4 + render.manifest.json
.collab/                    ★ 审计包（见下）
```

**强制审计包**（见 `references/06-audit.md`）：

```
.collab/
  state.json                 当前进度与每步判据结果（Agent 断点续跑用）
  photo-inventory.csv        每张照片的采用/剔除与原因
  reconstruction-report.json 重建质量指标（注册率/重投影误差/点云密度）
  accuracy-statement.md      精度声明（实测/估计/未知，逐项列）
  source-provenance.md       每个几何体的来源
  deviation-log.md           与资料的偏差及原因
```

**移交前自检**：换一台干净机器，只按 `README-INTEGRATION.md` 操作，能否在 10 分钟内跑起来？不能就说明文档没写完。

---

## 附录：路标表（按当前任务查表，不要通读全部）

| 何时读 | 文件 | 内容 |
|---|---|---|
| 第一次用这个技能 | `references/00-quickstart.md` | 5 分钟跑通一个最小例子 |
| 资料是照片 | `references/01-photo-pipeline.md` | 照片通道完整管线、参数、排错 |
| 资料是点云 | `references/02-pointcloud.md` | 三查、格式转换、分类、抽稀 |
| 资料是无人机 | `references/03-drone.md` | 倾斜摄影、空三、GSD、分块 |
| 矿山任意场景 | `references/04-mining-scenarios.md` | 九类场景的详细建模卡 |
| 定等级 / 报价 | `references/05-twin-levels.md` | L1–L4 定义、验收、资料门槛 |
| 交付 / 审计 | `references/06-audit.md` | 审计包规范、来源追溯 |
| 出错 / 报错 | `references/07-troubleshooting.md` | 错误码、常见故障、Y20B 实战坑 |
| IFC/STEP/资料识别 | `references/08-import-formats.md` | 各类格式的处理要点 |
| 在多个 Agent 间移植 / 调试技能加载 | `references/09-agent-portability.md` | 四端差异、WorkBuddy/DSH 专属配置、安装验证、自检清单 |
| 通用三维交付全流程 | `references/10-general-delivery.md` | 需求向导、建模规范、导出、接入、验收的完整手册 |
| 照片级渲染 | `references/11-render-photoreal.md` | 硬件向导、Cycles、光烘焙、对标实拍 |

---

## 边界（必须向客户说清）

- **没有官方三视图/竣工模型时，外形只能"公开资料 + 现场照片复原"，不能说"100% 一致"。** 精度声明必须分项写"实测 / 估计 / 未知"。
- **照片重建在矿山现场有很大不确定性**：粉尘、逆光、遮挡、设备密集、井下黑暗。资料不达标时，等级必须降档，不能硬承诺。
- **本技能只管"把资料变成可信资产"**；结构安全、设备功能、生产调度不在范围内。
