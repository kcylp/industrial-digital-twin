# 通用三维交付完整手册

> 与行业无关的通用交付全流程：需求向导、环境体检、资料收口、建模规范、导出瘦身、
> 接入客户系统、验收、交付清单。任何三维对象都走这一套。
> 行业专属的建模卡见 `04-mining-scenarios.md`；照片级渲染见 `11-render-photoreal.md`。
> 引用本篇时按章节号（如「§4.3 面数预算」），不要按行号。

面向"要交付给别人的数字孪生"：模型要立得住，资产要能进别人的系统，且**不改变对方系统任何既有行为**。
覆盖建筑、厂房、设备、市政管网、园区、室内空间；工控只是其中一种数据源，不是前提。

---

## 0. 三条铁律（违反即返工）

1. **先向导、后动手。** 没确认交付模式（第 1 章）之前，不建目录、不装软件、不建模。
2. **先体检、后安装；先授权、后写配置。** 任何 `winget` / `npm` / `pip` 安装、任何 `cordis.patch.yml` 修改，都必须先给出缺项表并得到明确"同意"。
3. **不改客户系统。** 所有产物以"可插拔资产 + 契约"交付；不注册全局变量、不接管路由、不写死接口、不覆盖对方配置。见第 7 章。

**Token 纪律**：`blenderwright` 全量工具 schema 约 48k tokens/请求。非必要时设 `BLENDERWRIGHT_TOOLSETS=core`；不要把整个 `.glb` 或整份日志塞进上下文，用脚本输出摘要（面数、节点名清单、校验结论）。

---

## 1. 阶段 −1：需求向导（强制，先问再干）

一次问完，不挤牙膏。用户已明确的项跳过；五项都明确时直接出"执行方案卡"等确认。

### 1.1 五个问题

**Q1 交付到哪一步？**（决定装什么、写什么）

| 代号 | 模式 | 产物 | 需安装 |
|---|---|---|---|
| A | 仅建模 / 仅资产 | GLB + manifest + 预览图 | Blender、glTF-Transform |
| B | 资产 + 数据 | A + 点位绑定 + 数据契约 + 模拟器 | + MQTT/OPC UA 网关（或客户已有） |
| C | 资产 + 视频 | A + 相机锚点 + WHEP 播放 + 检测框叠加 | + MediaMTX（或客户已有流媒体） |
| D | 全量 | A+B+C + 验收 + 嵌入组件 | 全部 |
| E | 只做集成 | 客户已有模型，只给运行时与契约 | 仅 Node |

**Q2 对象与尺度？**（决定分块、LOD、预算）
单体设备 / 车间或楼层 / 整个厂区或园区 / 城市级线性（管廊、隧道、管线）/ 室内空间 / 混合

**Q3 资料从哪来？**（决定第 3 章走哪条通道）
IFC 模型 / CAD（STEP、DWG、SolidWorks）/ 点云（LAS、E57）/ 照片与视频 / 只有图纸和尺寸 / 无资料凭描述自建

**Q4 进谁的壳？**（决定导出格式与运行时形态）
只要资产 / 网页嵌入（Web Component）/ iframe / 接进客户自己的 three.js 场景（SDK）/ 客户用 UE、Unity、Cesium 等其它引擎

> **Q4 客户自有引擎时，必须额外交付 `*.compat.glb`**：去掉 Draco、KHR_mesh_quantization、EXT_texture_webp，贴图转 PNG/JPG，只保留 `KHR_materials_*` 与 `KHR_lights_punctual`。不少引擎读不了 Draco 与 WebP，只交运行版会直接打不开。

**Q5 渲染要到什么程度？**（决定第 R 章做哪些、要不要先测硬件；可多选，R4 自动包含 R3）

| 代号 | 目标 | 产物 | 额外需要 |
|---|---|---|---|
| R1 | 实时标准（默认） | 第 7 章网页画面 + 预览图（`--preset preview`） | 无 |
| R2 | 实时高写实 | + 烘焙光照 + `render-profile.json`，网页与效果图同灯光、同机位；可选"静止即照片级"浏览器路径追踪 | 无新软件；路径追踪需 npm 包 `three-gpu-pathtracer` 且浏览器支持 WebGPU |
| R3 | 离线照片级 | Cycles 静帧 / 360 全景 / 漫游视频 | 先过硬件向导（R.1）；GPU 渲染要求显卡驱动达标 |
| R4 | 对标实拍（精准还原） | 与现场照片同机位逐张比对的报告 | 现场原图/RAW + 24 色卡 + 拍摄时刻与经纬度 + 焦距/机型 + ≥ 3 个激光实测尺寸 |
| R5 | 实景扫描融合 | 实景重建 + 建模设备叠加 | 照片 / 激光扫描数据；RealityScan 或 COLMAP（或客户已有重建成果） |

> 只说"要好看"时按 R2 + R3 出方案卡；说"要和照片一模一样"必须走 R4——**没有 R4 报告，不许承诺"精准还原"**。R4 缺任何一项输入，方案卡里写明缺什么，先做 R3。

### 1.2 必答的"执行方案卡"（写完等确认，再开工）

```
模式：D 全量            对象：整座泵房（约 40m×18m）
数据源：IFC + 现场照片        目标引擎：客户 three.js（SDK 接入）
模块：建模 ✓  数据 ✓（MQTT over WSS）  视频 ✓（2 路 WHEP）  AI 事件 ✓
渲染：R2 + R3（硬件向导 → 测速 → 方案卡；3 个主机位 hero 4K + 1 张 8K 全景）
预算：≤ 60 万三角面 / ≤ 180 draw calls / 主模型 ≤ 40 MB / 2 路视频下 ≥ 45 FPS
交付：scene.glb、scene.compat.glb、twin.manifest.json、tag-binding.json、
      twin-runtime.js（零侵入）、README-INTEGRATION.md、3 张验收截图
不动：客户的打包器、路由、主题、鉴权、既有 three 场景
```

---

## 2. 阶段 0：分级体检 → 缺项授权 → 安装

### 2.1 依赖分级（只装当前模式需要的）

| 层级 | 组件 | 用途 | A | B | C | D | E |
|---|---|---|---|---|---|---|---|
| T0 | Blender 5.2 LTS | 建模、烘焙、导出 | ● | ● | ● | ● | |
| T0 | Node.js 20+/22 LTS | 优化、校验、运行时 | ● | ● | ● | ● | ● |
| T0 | `@gltf-transform/cli` | 瘦身、校验 | ● | ● | ● | ● | |
| T0 | Python 3.10+ / uv | MCP 服务与工具链 | ● | ● | ● | ● | |
| T1 | `uvx blenderwright` + Blender 扩展 | AI 直控 Blender（主选） | ● | ● | ● | ● | |
| T1 | `npx @playwright/mcp` | 浏览器验收 | | | | ● | |
| T2 | MQTT / OPC UA 网关 | 数据接入 | | ● | | ● | |
| T2 | MediaMTX | RTSP → WebRTC | | | ● | ● | |

**选装不是可选项**：模式 A 的客户不装 MediaMTX、不装网关、不写 MQTT 配置。少装一个，将来就少一处出问题的地方。

**渲染附加依赖（按 Q5；选了才列进 2.3 缺项表，同样先征得同意）**

| 档位 | 组件 | 用途 | 安装方式 |
|---|---|---|---|
| R1–R3 | 无新增（Blender 5.2 自带 Cycles 与 OIDN 降噪） | 离线渲染、烘焙 | — |
| R2 / R3 | Poly Haven HDRI（联网） | 环境光 | `fetch_hdri.mjs` 下载，只要 Node |
| R2 可选 | `three-gpu-pathtracer@0.0.30` + `three-mesh-bvh@0.10` | 浏览器路径追踪 | 项目内 `npm i`（进项目依赖，不装全局） |
| R3 | 显卡驱动（NVIDIA ≥ 575 才能用 OptiX；AMD 需 HIP 运行库） | GPU 渲染 | **只提醒、不代装**：驱动影响整机，由用户或 IT 从厂商官网装 |
| R4 | `flip-evaluator`、`numpy`、`pillow` | 比对报告 | `uv run --with …` 临时环境，不写进系统 Python（仍会下载到 uv 缓存，需同意） |
| R4 | Blender 扩展 Fit the Camera / Perspective Match、Sun Position | 反求机位、还原太阳 | Blender「编辑 > 偏好设置 > 获取扩展」搜索安装 |
| R5 | RealityScan 2.2（Windows）或 COLMAP（跨平台） | 照片/扫描重建 | 官网下载；RealityScan 需 Epic 账号 |

### 2.2 体检：跑脚本，不靠猜

把附录 A-1 存为 `twin-env-check.ps1`，然后：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\twin-env-check.ps1
```

它只读、不安装，输出每项真实版本与路径。**不要用 `??` 运算符**（Windows PowerShell 5.1 不支持，会整段解析失败）；本脚本已按 5.1 / 7 双兼容写死。

### 2.3 缺项表 + 授权门禁

检测到缺失时**停止**，输出下表并提问：

| 检查项 | 状态 | 为什么需要 | 安装方式 |
|---|---|---|---|
| Blender 5.2 LTS | 缺失 / 已装 | 建模与 PBR 烘焙 | `winget --version 5.2.3` 或官网 |
| Node.js / npm | 缺失 / 已装 | 优化、校验、运行时 | `winget` |
| `@gltf-transform/cli` | 缺失 / 已装 | 压缩与体检 | `npm i -g` |
| uv / uvx | 缺失 / 已装 | 启动 MCP | `winget` |
| Blender 扩展 blenderwright | 缺失 / 已装 | AI 直控 Blender | Release zip 装扩展 |
| Playwright MCP | 缺失 / 已装 | 验收截图 | `npx`（仅模式 D） |

> 「以上为当前模式所需。是否同意由我自动安装并写入配置？回复"同意"后执行；已有绿色版路径请直接给我路径。」

**铁律**：未得到"同意/确认"，不执行安装、不改 `cordis.patch.yml`。

### 2.4 安装（Windows 固定版本，别装 latest）

```powershell
# Blender 必须钉 5.2.x：blenderwright 只支持 5.2 LTS 起、且只在 5.2 上测过；
# winget 的 latest 现在是 5.3.0，直接装 latest 会拿到未验证版本。
winget install --id BlenderFoundation.Blender --version 5.2.3 -e --accept-source-agreements --accept-package-agreements
winget install --id OpenJS.NodeJS.LTS -e --accept-source-agreements --accept-package-agreements
winget install --id astral-sh.uv -e --accept-source-agreements --accept-package-agreements
npm install -g @gltf-transform/cli
```

已装 Blender 5.3 且不想降级时：先确认 `blenderwright` 能连上再继续；连不上就装 5.2.3（可与 5.3 并存，扩展按版本目录隔离）。

**macOS / Linux 也要能用（同一套流程，命令不同）**

```bash
# macOS：brew 装的恒为 latest（当前 5.3.0），要 5.2.x 就从官网下 5.2.3 的 dmg
brew install node uv git
# Apple 芯片官方包已核对存在：blender-5.2.3-macos-arm64.dmg（Intel 包请在官网 5.2 LTS 页确认）

# Linux（Debian/Ubuntu 示例；发行版自带的 node 往往过旧，务必确认 ≥ 20）
sudo apt install -y git
curl -LsSf https://astral.sh/uv/install.sh | sh
# Blender 解压即用，加进 PATH：
# https://download.blender.org/release/Blender5.2/blender-5.2.3-linux-x64.tar.xz

npm install -g @gltf-transform/cli
```

- 附录 A-1 的体检脚本是 **Windows PowerShell 版**；macOS/Linux 按同一份清单逐条跑 `node -v`、`uv --version`、`blender --version`，或让 AI 现场逐项确认。
- 内网 / 离线机器：winget、npm、uvx 都要联网。先备好 MSI/PKG/tar.xz、npm 全局包和 uv 缓存再装，否则体检永远报缺项。
- 全程不需要装机人的技术背景：缺项表用干什么用的一栏说明，装完自动复检，失败就用原始报错继续排查，不猜。
### 2.5 Blender 端：两个插件只能二选一（都占 9876）

**主选 blenderwright（Blender 5.2 实测，279 个工具 / 32 个模块）**
1. 从 GitHub Releases 下载 addon zip（v3.1.1）。
2. Blender → `Edit > Preferences > Get Extensions` → 右上 `▾` → **Install from Disk…** → 选 zip → 启用 **blenderwright**。
3. 3D 视口按 `N` → **blenderwright** 标签 → **Start Server**（默认端口 9876）。
4. 开机自启：`Edit > Preferences > Add-ons > blenderwright` 勾 **Start server when Blender opens**。
5. 原始 Python 默认关闭；确需 `execute_blender_code` 时在 N 面板勾 **Allow raw Python**（仅本次会话有效）。

**备选 mcp-for-blender 2.5.0（免费 Poly Haven 材质/HDRI，无需 key）**

```powershell
uvx mcp-for-blender install-addon
```

Blender → `Edit > Preferences > Add-ons` 启用 **Interface: MCP for Blender** → `N` → **MCP for Blender** → **Start MCP Server**。
注意：这是传统插件，Blender 5.x 兼容性需现场确认；Sketchfab 集成要 `BLENDERMCP_SKETCHFAB_API_KEY`，Poly Haven 免费无需 key。

### 2.6 写入 DeepSeek Harness MCP 配置

- 默认目录 `~/.dsh`（Windows 即 `%USERPROFILE%\.dsh`），可用 `DSH_HOME` 覆盖。
- 全局层 `$DSH_HOME/cordis.patch.yml`；单 profile `$DSH_HOME/profiles/<name>/cordis.patch.yml`。
- 语法是**顶层 YAML 数组 + `- insert:`**。先备份再追加；**绝不整文件覆盖**（里面常有用户自己的模型、cookie、其它 MCP）。

```yaml
- insert:
    - id: mcp-blenderwright
      name: '@deepseek-ai/dsh-mcp-client'
      config:
        serverName: blenderwright
        transport: stdio
        # Windows 上 npx 是 .cmd，必须经 cmd /c；uvx 是 exe，这里统一包一层更稳
        command: cmd
        args: ['/c', 'uvx', 'blenderwright']
        env:
          BLENDERWRIGHT_TOOLSETS: core      # 省 token；要用全部工具时删掉这行
        toolCallTimeoutMs: 120000
        reconnect: { enabled: true }
    - id: mcp-three
      name: '@deepseek-ai/dsh-mcp-client'
      config:
        serverName: mcp-three
        transport: stdio
        command: cmd
        args: ['/c', 'npx', '-y', 'mcp-three']
    - id: mcp-playwright
      name: '@deepseek-ai/dsh-mcp-client'
      config:
        serverName: playwright
        transport: stdio
        command: cmd
        args: ['/c', 'npx', '-y', '@playwright/mcp@latest']
```

要点（均来自 DSH 官方 mcp-client 文档）：
- 工具名形如 `mcp__blenderwright__<tool>`；`serverName` 只能 `[A-Za-z0-9_-]{1,32}`，同一作用域不可重名。
- stdio 子进程会**剔除**名字含 `KEY/PASSWORD/SECRET/TOKEN` 的环境变量与所有 `DSH_*`。API key 必须写进该条目的 `config.env`，不能指望继承。
- 工具太多时用 `toolLoading: on-demand`，模型按需 `mcp__<serverName>__load_tools` 加载。
- 保存即热重载，不必重启 DSH。
- 想只在本项目生效：放项目级 profile patch；不要动别人的全局配置。

### 2.7 装完复检（缺一不可）

```powershell
blender --version                  # 必须 5.2.x
gltf-transform --version           # 4.5.x
npx playwright install chromium    # 仅模式 D
```

再确认：Blender N 面板显示 **Running**；DSH 工具列表出现 `mcp__blenderwright__*`。没有就查 9876 端口与 DSH 日志，别往下走。

### 2.8 本技能自己的安装位置

DeepSeek Harness 只认这几个根目录：`<项目>/.dsh/skills`、`<项目>/.agents/skills`、`~/.dsh/skills`、`~/.agents/skills`。
本文件必须落成 **`industrial-digital-twin/SKILL.md`**（目录名 = frontmatter `name`，kebab-case），不能直接叫 `xxx SKILL.md.md`。

```powershell
$d = "$env:USERPROFILE\.dsh\skills\industrial-digital-twin"
New-Item -ItemType Directory -Force $d | Out-Null
Copy-Item ".\DeepSeek Harness 3D孪生建模 SKILL.md.md" "$d\SKILL.md" -Force
```

用安装包时，整个目录一起拷：包里的 `scripts/` 是附录 A-1…A-11 的同一份脚本（逐字一致，已逐个跑通），省去手工落盘：

```powershell
Copy-Item ".\industrial-digital-twin\*" "$d\" -Recurse -Force
```

放好后新开会话即生效；技能正文每次加载都重读，改完不用重启。

---

## 3. 阶段 1：把所有资料收进同一个坐标系

四条通道，最终产物一致：**米制、右手系、+Y up、局部原点、可复现命名**。

### 3.1 通道一：BIM / IFC（建筑、机房、厂房）

```powershell
# IfcConvert 需要 BOM 与大地坐标处理；大坐标建筑必须 --center-model，否则浏览器抖动
IfcConvert --center-model --use-world-coords --include entities IfcWall IfcSlab IfcColumn IfcBeam IfcWindow IfcDoor IfcCovering IfcStair IfcRailing IfcFurnishingElement \
  building.ifc building.glb
IfcConvert --center-model building.ifc building.props.json   # xeokit 属性树，后面做点位映射
```

- `.glb` 输出的节点名来自 IFC 实体，**不受 `--use-element-names` 控制**（该选项只对 OBJ/DAE/STP/SVG 生效）。要做业务映射，就用 `*.props.json` 里的 `GlobalId ↔ 名称` 表，在优化阶段重命名或生成 manifest 映射，别指望导出名直接可用。
- 大坐标（城市坐标系）一定要 `--center-model`，并记下偏移量写进 manifest 的 `site_origin`；否则相机、阴影、拾取精度全出问题。
- 一个 IFC 往往几十万面：先按楼层/系统拆成多个 GLB，做 LOD，再按需加载。

### 3.2 通道二：CAD / STEP（设备、零件、管路）

```powershell
uv pip install cascadio
py -c "import cascadio; cascadio.step_to_glb('part.step','part.glb')"
```

- 函数名随版本可能微调，报错时先跑 `py -c "import cascadio; print(dir(cascadio))"` 确认。
- cascadio 走 OpenCASCADE，保留实体与材质槽；三角形密度高，导入 Blender 后先 `Decimate` 到预算再进管线。
- DWG 先在 CAD 里导出 DXF/STEP；不要用在线转换站（数据出境 + 精度丢失）。
- 装配体按"设备根 + 子部件"分组导入，保留层级，别一键 join。

### 3.3 通道三：扫描 / 照片（既有建筑、异形结构）

- 点云：`LAS/LAZ/E57` → 抽稀到 1–3 cm 间距 → 用 Meshroom / RealityCapture / COLMAP 重建 → Blender 重拓扑。
- 高斯泼溅（.ply/.splat）适合"看得见但不必交互"的背景，用 `@sparkjsdev/spark` + `3d-tiles-renderer` 做叠加层，别当主模型。
- 重建模型必须重拓扑 + 展 UV + 重烘焙，否则既不能拾取也不能压到预算内。

### 3.4 通道四：无资料自建

用尺寸表 + 参考照片建模。**先写 `spec.md`**（总体尺寸、关键部件尺寸、材质、可动件、检修空间），再动手。没有尺寸表就开始建模，最后一定返工。

### 3.5 统一约定（写进 manifest，一次说清）

| 项 | 约定 |
|---|---|
| 单位 | 1 Blender Unit = 1 米；导出前场景 `Unit Scale = 1.0` |
| 轴向 | Blender Z-up → glTF +Y up（导出勾 `+Y Up`）；不要手工旋转根节点 |
| 原点 | 场景原点落在建筑/厂区的一个角点或轴线交点；`site_origin` 写经纬度与高程偏移 |
| 朝向 | `CAM_*__ANCHOR` 的局部 **−Z** 为镜头朝向（Blender 与 glTF 一致，已实测）；three 里用 `−anchor.getWorldDirection(v)` |
| 精度 | 位置保留 4 位小数（0.1 mm）；`fov` 一律写**垂直**视场角（度） |

---

## 4. 阶段 2：建模规范（高标准，专治"塑料积木感"）

### 4.1 命名协议（导出前 100% 合规，脚本会拦）

```
SITE_<场地>_<对象>            场地、道路、围墙、地形
BLD_<建筑>_<构件>             建筑体块、幕墙、屋面
LVL_<建筑>_F<层号>_<构件>      楼层板、吊顶（便于按层显隐/剖切）
RM_<房间号>_<构件>             房间内装
ENV_<区域>_<对象>              静态环境：地面、钢构、管廊、绿化
EQP_<系统>_<位号>              设备根节点（Empty），子物体挂其下
LGT_<用途>                     灯（太阳 / 面光 / 点光），只用于渲染与烘焙，导出时剔除
SHOT_<用途>                    渲染机位相机（含 360 全景），导出时剔除
MAT_ / TEX_                    材质、贴图资源前缀（Blender 内）
```

**动态部件后缀**（必须独立成网格，不能与静态合并）

| 后缀 | 含义 | 示例 |
|---|---|---|
| `__STATUS` | 状态变色/呼吸 | `EQP_PUMP_WP02_LAMP__STATUS` |
| `__ROT_X/Y/Z` | 绕局部轴旋转 | `EQP_BELT_BC01_ROLLER0__ROT_Y` |
| `__MOV_X/Y/Z` | 沿局部轴平移 | `EQP_GATE_GD01_PLATE__MOV_Z` |
| `__FLOW_U/V` | UV 滚动表示流动 | `ENV_PIPE_SLURRY__FLOW_U` |

**空间锚点**（Blender Empty - Plain Axes，导出后是空节点）

| 前缀 | 用途 | extras 必填 |
|---|---|---|
| `CAM_<编号>__ANCHOR` | 摄像头位姿 | `cam_id`、`fov`、`zone` |
| `SEN_<位号>__ANCHOR` | 传感器数据牌挂点 | `tag`、`unit`、`label` |
| `POI_<编号>__ANCHOR` | 巡检/告警飞掠机位 | `poi_id`、`label` |

**禁止**：`Cube.001`、`Sphere.002`、中文名、空格、`-`、大小写混用。层级里出现默认名，一律回 Blender 改。

### 4.2 单位、缩放、轴心

- 导出前对所有对象 `Ctrl+A > Scale`，缩放必须 `1,1,1`；禁止负缩放（法线会翻）。
- `__ROT_*` 的原点必须落在真实机械轴心上（`Origin to 3D Cursor` 对准轴心），否则转起来会甩。
- 门的铰链、阀的阀杆、风机的叶轮轴：轴心错 1 cm，动画就假。
- 父子关系只用 `Ctrl+P > Object (Keep Transform)`；不要用 `Ctrl+J`。

### 4.3 面数预算（按对象类别，超标就 LOD 或减面）

| 对象 | 单体三角面 | 说明 |
|---|---|---|
| 设备主角（需近看） | 5k–50k | 倒角、螺栓、铭牌在这一级 |
| 设备配角 | 1k–8k | 简化到轮廓可辨 |
| 建筑构件（墙/板/柱） | 每构件 < 500 | 靠贴图与法线撑细节 |
| 室内家具 | 300–3k | |
| 环境/地形 | 总计 < 100k | 远景用 impostor |

整场预算：**可见 ≤ 60 万三角面**（城市级 ≤ 150 万，必须分块流式加载）；**draw calls ≤ 180**。这两条比"面数"更致命——draw call 爆炸时降面数没用。

### 4.4 PBR 材质：只用 Principled BSDF

- 所有材质必须是 `Principled BSDF`；程序化纹理（Noise、Musgrave、Pointiness 做锈）**导出前必须烘焙**成贴图，否则 glTF 里只剩一个纯色。
- 金属度只有 0 或 1 的概念：漆面金属基色 + metallic 0，裸金属 metallic 1 + 带色 baseColor。
- 常见材质起点（可按现场照片微调）：

| 材质 | BaseColor (sRGB) | Metallic | Roughness |
|---|---|---|---|
| 工业蓝灰漆面 | `#3E5A6B` | 0 | 0.42 |
| 安全黄漆 | `#E0A81E` | 0 | 0.45 |
| 镀锌钢 | `#A8ADB2` | 1 | 0.55 |
| 拉丝不锈钢 | `#C9CDD1` | 1 | 0.30 |
| 铸铁（旧） | `#4A4A4A` | 0.7 | 0.72 |
| 混凝土 | `#9C9A94` | 0 | 0.88 |
| 环氧地坪 | `#6E7B7F` | 0 | 0.35 |
| 橡胶输送带 | `#1E1F21` | 0 | 0.90 |
| 玻璃（幕墙） | `#DCE6EA` | 0 | 0.05 + 透射 0.9 |
| 铝板幕墙 | `#B9BEC2` | 1 | 0.38 |
| 木饰面 | `#8B6A45` | 0 | 0.55 |
| 沥青路面 | `#2E2F31` | 0 | 0.95 |

- 表里是经验起点。要真实感（第 R 章）就换成**实测值**：`node pbr_lookup.mjs <材料名>`（附录 A-11，数据来自 physicallybased.info，CC0、每条带文献出处），输出的线性 RGB 直接填 Base Color，出处写进 `docs/spec.md`。
- 粗糙度必须有贴图层次（同一面墙也要有脏污、水痕、磨损），全场统一纯色就是"塑料感"的根源。
- 1 mm–3 mm 微倒角（Bevel 修改器，2 段）或烘焙倒角法线；绝对 90° 刀切直角在近景一眼假。

### 4.5 AO 与贴图打包（glTF 只认一种接法）

1. 在 Cycles 里烘焙 `AO`（采样 ≥ 64），得到 AO 贴图。
2. 打开 `Edit > Preferences > Add-ons` 启用 **Shader Editor Add-ons**。
3. Shader Editor → `Add > Output > glTF Material Output`，出现同名节点组，其上有 **Occlusion** 输入。
4. 把 AO 贴图的 **R 通道**接到 `Occlusion`。glTF 规范里 AO 存在 R 通道，可与 Roughness(G)、Metallic(B) 共用一张 ORM 图。
5. 贴图上限 2048（远景 1024），法线贴图不降采样过狠；颜色贴图用 sRGB，AO/ORM/法线用 Non-Color。

### 4.6 实例化：Blender 里关联复制，运行时再合批

- 重复构件（托辊、立柱、灯具、同型柜体）用 `Alt+D` 关联复制，减少 `.blend` 体积。
- **不要**在导出/优化阶段做文件级 `instance` 合并：它会把 N 个同名节点压成 1 个 instanced 节点，名字全丢，`__ROT_*` 直接失效（已实测）。
- 真正的合批放在运行时：同网格同材质的静态件用 `InstancedMesh` 或 `BatchedMesh`。这样名字、拾取、动画都不受影响。

### 4.7 灯光与 HDRI

- 场景照明靠 HDRI（2K 足够），不要堆点光源。
- 导出物里**不要带灯光和相机**（`export_cameras=False`、`export_lights=False`）；灯光由运行端统一控制，否则和客户场景打架。
- 灯和渲染机位可以留在 `.blend` 里，命名 `LGT_*` / `SHOT_*`（门禁认这两个前缀，导出时自动剔除），供第 R 章离线渲染、烘焙和实时端对齐使用。
- 照片级效果走第 R 章（先测硬件再渲染）；实时端不要手调灯光去"凑"效果图，用 `render-profile.json` 对齐。

---

## 5. 阶段 3：导出前门禁 + 导出设置

### 5.1 门禁脚本（先跑，报错就回 Blender 改）

附录 A-2 存为 `twin_check_export.py`：

```powershell
$blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
& $blender -b scene.blend --python-exit-code 1 --python .\twin_check_export.py -- .\raw\scene.glb
```

它检查：默认名/编号后缀、命名前缀、缩放未应用、负缩放、锚点必须是空物体、动态部件必须有 `EQP_` 祖先、`__FLOW_*` 必须有 UV、网格无材质、材质缺 Principled BSDF、三角面统计。有 error 直接退出码 1，不产出 GLB。

### 5.2 导出参数（Blender 5.2 `bpy.ops.export_scene.gltf`）

| 参数 | 值 | 为什么 |
|---|---|---|
| `export_format` | `'GLB'` | 单文件，贴图内嵌 |
| `export_yup` | `True` | +Y up，浏览器约定 |
| `export_extras` | `True` | 锚点/设备的 `extras` 就靠它 |
| `export_apply` | `True` | 应用修改器（倒角、减面） |
| `export_texcoords` / `export_normals` | `True` | |
| `export_tangents` | `False` | 省 30% 体积；需要各向异性时再开 |
| `export_materials` | `'EXPORT'` | |
| `export_image_format` | `'AUTO'` | 保留 PNG 无损，交给阶段 4 压 |
| `export_cameras` / `export_lights` | `False` | 灯光相机归运行端 |
| `export_gpu_instances` | `False` | 开了会把同网格子物体压成一个 instanced 节点，丢名字 |
| `export_draco_mesh_compression_enable` | `False` | 交给阶段 4 统一压，避免二次量化 |

---

## 6. 阶段 4：优化与校验（这一步最容易毁掉模型）

### 6.1 三条禁令

1. **不要用 `gltf-transform optimize`**：它默认 `--flatten true --join true --palette true`，会把层级拍平、网格合并、材质合批，动态部件与锚点全废。
2. **不要用 `gltf-transform prune` 的默认值**：默认 `keepLeaves=false`，会把 `CAM_/SEN_/POI_` 这些只有名字没有网格的空节点**直接删掉**（已实测）。
3. **不要对含 `__ROT_*` 的整包跑 `instance`**：同网格节点会被合成一个 instanced 节点，名字丢失、不能单独动画。

### 6.2 正确管线（脚本版，推荐）

附录 A-3 存为 `optimize_glb.mjs`，在项目里装依赖后运行：

```powershell
npm i -D @gltf-transform/core@^4.5 @gltf-transform/extensions@^4.5 @gltf-transform/functions@^4.5 draco3dgltf sharp gltf-validator
node .\scripts\optimize_glb.mjs .\raw\scene.glb .\public\models\scene.opt.glb --texture-max 2048
```

顺序是：`dedup → weld → prune(keepLeaves/keepExtras) → 贴图 resize+WebP（法线单独 nearLossless）→ Draco → 契约断言 → 写 manifest`。
脚本在写盘前会断言：所有 `__ANCHOR` 还在且 `extras` 未变、所有 `__ROT_*/__MOV_*/__FLOW_*/__STATUS` 还在且有网格。断言失败直接退出 1，不产出坏文件。

### 6.3 CLI 兜底版（没有 Node 依赖时）

```powershell
gltf-transform dedup  raw\scene.glb tmp\1.glb
gltf-transform weld   tmp\1.glb     tmp\2.glb
gltf-transform prune  tmp\2.glb     tmp\3.glb --keep-leaves true
gltf-transform resize tmp\3.glb     tmp\4.glb --width 2048 --height 2048
gltf-transform webp   tmp\4.glb     tmp\5.glb --quality 85
gltf-transform draco  tmp\5.glb     public\models\scene.opt.glb --method edgebreaker --quantize-position 14 --quantize-normal 10
```

### 6.4 校验（附录 A-4）

```powershell
node .\scripts\validate_glb.mjs .\public\models\scene.opt.glb --max-tris 600000 --max-mb 40
```

用 Khronos 官方 `gltf-validator`：有 error 就失败；再断言面数、体积、draw calls 预算。
注意：Draco 压缩后的文件，validator 数不出三角面（返回 0），面数看 `optimize_glb` 输出的 manifest。

### 6.5 WebP 还是 KTX2

| 方案 | 传输体积 | 显存 | 前提 |
|---|---|---|---|
| WebP | 小 | **大（解压后 4–8×）** | 浏览器都支持，零配置 |
| KTX2 (UASTC/ETC1S) | 中 | **小** | 需要 `KTX2Loader` + transcoder；生成需 `toktx` |

设备多、贴图多时用 KTX2；只求体积小、显存富裕时用 WebP。别把 WebP 当"省显存"用。

### 6.6 交付两版

- `scene.opt.glb`：运行版（Draco + WebP），给网页。
- `scene.compat.glb`：兼容版（无 Draco、无 WebP、无 quantization），给 UE/Unity/Cesium/客户自有引擎。

---

## 7. 阶段 5：接入客户系统（零侵入是硬指标）

### 7.1 四种接入形态，按客户要求选，不替客户决定

| 形态 | 适用 | 客户改什么 | 我们给什么 |
|---|---|---|---|
| 仅资产 | 客户已有孪生平台 | 无 | GLB + manifest + 贴图 + 说明 |
| Web Component | 客户是普通 Web 前端 | 加一行标签 | `<twin-viewer>` 自定义元素 |
| iframe | 客户要完全隔离 | 加一个 iframe | 独立页面 + postMessage 协议 |
| SDK | 客户有自己的 three.js 场景 | 调几个函数 | `createTwinRuntime({scene, renderer, camera})` |

**默认推荐 SDK 或仅资产**：客户已有 three.js 时，把我们的模型挂到他们的 scene 上，共用他们的渲染器与相机控制，画面才统一。

### 7.2 资产包契约（这就是"能融合"的全部依据）

```
/public/twin/
  scene.opt.glb            运行版
  scene.compat.glb         兼容版
  twin.manifest.json       节点清单（由优化脚本生成，不要手写）
  tag-binding.json         点位 → 节点/驱动 映射
  twin-runtime.js          运行时（可选）
  README-INTEGRATION.md    给客户开发看的接入说明
```

`twin.manifest.json` 至少包含：

```json
{
  "schemaVersion": "1.0.0",
  "units": "meter", "upAxis": "Y",
  "siteOrigin": { "lat": 0, "lon": 0, "alt": 0, "offset": [0, 0, 0] },
  "stats": { "triangles": 412000, "drawCalls": 96, "sizeMB": 28.4 },
  "anchors": [ { "name": "CAM_BC01_HEAD__ANCHOR", "translation": [1.2, 3.0, -4.5], "extras": { "cam_id": "CAM_BC01_HEAD", "fov": 60 } } ],
  "dynamic": [ { "name": "EQP_BELT_BC01_ROLLER0__ROT_Y", "parent": "EQP_BELT_BC01" } ],
  "extras": { "EQP_BELT_BC01": { "tag_prefix": "BC01" } }
}
```

没有 manifest 的模型，接进别人系统时全靠猜节点名——这就是最常见的不融合。

### 7.3 运行时 API（稳定、可销毁、不抢全局）

```js
const twin = await createTwinRuntime({
  container,            // 必填：宿主给的一个 DOM 容器
  scene, renderer, camera,   // 可选：传了就复用宿主渲染器与场景，不新建 WebGL 上下文
  modelUrl: '/twin/scene.opt.glb',
  basePath: '/twin/',
  dataSource: null,     // null = 纯展示；或 { url, protocol: 'ws' | 'mqtt-wss' }
  interactive: true,
  onEvent: (e) => {}    // 也可以 addEventListener
});

twin.setStatus('EQP_PUMP_WP02', 'alarm');
twin.focus('POI_PUMP_01');
twin.playStream('CAM_BC01_HEAD');
twin.update(telemetryBatch);   // 宿主自己收数时，直接喂进来
twin.dispose();                // 卸载：删场景、停 RAF、断连接、释放贴图
```

**零侵入规则（逐条可验收）**
1. 只有一个导出，不挂 `window`；需要全局时用 `window.__TWIN__`（可关）。
2. 不打包自己的 `three`：作为 `peerDependency`，复用宿主那一份，避免两个 three 实例导致 `instanceof` 失效。
3. 不改宿主的 `renderer` 设置；需要时保存原值，`dispose()` 还原。
4. 不改路由、标题、favicon、主题、localStorage（除非配置显式开启）。
5. 单一 RAF；页面 `visibilitychange` 时暂停；`dispose()` 必须释放 geometry/material/texture/RT。
6. CSS 全部以 `.dtw-` 前缀，或直接进 Shadow DOM；不写内联样式到 `document.head`。
7. 监听 WebGL `contextlost`，恢复后重建材质，别让白屏。
8. 事件用 `CustomEvent('twin:*')`，命名空间化，不与宿主冲突。
9. 不主动发起网络请求：`dataSource: null` 时零请求。
10. 版本号写进 manifest，接口只增不删；破坏性变更升主版本。

### 7.4 渲染基线（three r187 正确写法）

```js
renderer.outputColorSpace = THREE.SRGBColorSpace;

// 不用后处理时：
renderer.toneMapping = THREE.ACESFilmicToneMapping;   // 或 AgXToneMapping / NeutralToneMapping
renderer.toneMappingExposure = 1.05;

// 用 postprocessing（Bloom）时：必须改这两行，否则高光被提前压到 0–1，bloom 阈值永远触发不了
renderer.toneMapping = THREE.NoToneMapping;
const composer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(w, h, {
  type: THREE.HalfFloatType, colorSpace: THREE.LinearSRGBColorSpace
}));
composer.addPass(new RenderPass(scene, camera));
composer.addPass(selectiveBloom);                 // luminanceThreshold ≈ 1.0
composer.addPass(new ToneMappingEffect({ mode: ToneMappingMode.ACES_FILMIC })); // 最后一步
```

阴影：**`PCFSoftShadowMap` 在 r187 已被移除**（会告警并回退）。用：

```js
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
sun.shadow.radius = 3;                 // PCF 下 radius 才有效
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.camera.left = -30; sun.shadow.camera.right = 30;   // 视锥收紧，阴影才不糊
sun.shadow.camera.top = 30;  sun.shadow.camera.bottom = -30;
sun.shadow.normalBias = 0.02;          // 治自阴影条纹
```

IBL：`PMREMGenerator` + 2K HDRI 赋给 `scene.environment`；`scene.background` 用纯色或渐变，别用 HDRI 直接当背景（会抢画面）。

Bloom 只给自发光：把指示灯材质 `emissiveIntensity` 调到 2–6，`toneMapped = false`，其余材质不进 bloom 层。

**与效果图对齐（Q5 选了 R2）**：上面的 tone mapping、曝光、IBL 强度与旋转、太阳方向都不要手调，读第 R 章生成的 `render-profile.json`（附录 A-8 `applyRenderProfile`），烘焙光照用 `applyLightmaps`。SDK 模式默认 `own:false`：只加我们自己的太阳灯，**不改**客户的 renderer 设置与 `scene.environment`。

### 7.5 材质隔离（必须）

报警变色**绝不能**改共享材质：

```js
const Original = new WeakMap();
function setAlarm(mesh, on) {
  if (on && !Original.has(mesh)) {
    Original.set(mesh, mesh.material);
    mesh.material = mesh.material.clone();
    mesh.material.color.set('#ff2d2d');
    mesh.material.emissive?.set('#ff0000');
  } else if (!on && Original.has(mesh)) {
    const orig = Original.get(mesh); mesh.material.dispose(); mesh.material = orig; Original.delete(mesh);
  }
}
```

### 7.6 数据层（模式 B/D 才做）

**网关解耦**：浏览器永不直连 OPC UA TCP / Modbus TCP / S7。统一经边缘网关转 **WebSocket 或 MQTT over WSS** 的 JSON。

可选网关（按现场协议选，别乱推荐）：
- OPC UA：Python `asyncua`（纯 Python 客户端/服务端）、open62541、Kepware。
- Modbus TCP/RTU：Node-RED `node-red-contrib-modbus`、Telegraf `inputs.modbus`。
- 西门子 S7：`node-red-contrib-s7`、Snap7、EMQX NeuronEX（开源版 Neuron 只带 Modbus/MQTT，S7/OPC UA 在 NeuronEX）。
- 多协议整合：EMQX Neuron / NeuronEX、Kepware KEPServerEX。

**消息契约**

```json
{ "type": "telemetry_batch", "schemaVersion": "1.0", "seq": 18342, "ts": 1764864000000,
  "tags": { "BC01.RUN": 1, "BC01.SPEED_MPS": 3.15, "BC01.MOTOR1.TEMP": 64.2 } }
{ "type": "scada_alarm", "schemaVersion": "1.0", "alarmId": "ALM-001",
  "tag": "BC01.MOTOR1.TEMP", "deviceNode": "EQP_BELT_BC01",
  "level": "critical", "message": "主驱电机超温", "ts": 1764864000500, "ack": false }
```

规则：
- 批量推送 5–10 Hz，单条最多 500 点；前端只更新 `Map`，不做渲染。
- 断线重连退避 0.5s→30s；超过 30s 无数据标"数据陈旧"，别显示旧值当实时。
- 数值做死区（温度 0.2℃、速度 0.01 m/s），避免频繁触发 UI 更新。
- 动画用 `requestAnimationFrame` 读目标值做指数插值（`v += (target - v) * 0.15`），不要每包直接改 transform。
- UI 面板独立节流 500–1000ms 刷新，不与渲染循环同步。
- **模式 B 必带 `MockScadaSimulator`**：正常/超温/急停/多点告警四种工况一键切换，否则现场没 PLC 就没法演示。

`tag-binding.json`：

```json
{
  "EQP_BELT_BC01": {
    "status":     { "tag": "BC01.RUN", "on": ["EQP_BELT_BC01_LAMP__STATUS"] },
    "rotate":     { "tag": "BC01.SPEED_MPS", "nodes": ["EQP_BELT_BC01_ROLLER0__ROT_Y"], "axis": "y", "radPerUnit": 6.0 },
    "uvScroll":   { "tag": "BC01.SPEED_MPS", "nodes": ["ENV_PIPE_SLURRY__FLOW_U"], "axis": "u", "scale": 0.1 },
    "translate":  { "tag": "GD01.OPEN_PCT", "nodes": ["EQP_GATE_GD01_PLATE__MOV_Z"], "range": [0, 0.6] },
    "sensorLabel":{ "tag": "BC01.MOTOR1.TEMP", "node": "SEN_BC01_TT01__ANCHOR", "unit": "℃" }
  }
}
```

### 7.7 视频与 AI 事件（模式 C/D 才做）

**MediaMTX**（v1.22.x）默认端口：RTSP `8554`、HLS `8888`、WebRTC `8889`、SRT `8890`、API `9997`（默认 `api: false`，要用先开）。

```yaml
# mediamtx.yml 关键项
hlsVariant: lowLatency          # 默认值，HLS 也能做到 2–4s
webrtcAdditionalHosts: ["192.168.1.50"]   # 局域网/跨网必填，否则只认 localhost
webrtcLocalUDPAddress: :8189              # 防火墙要放 UDP 8189
paths:
  cam_bc01:
    source: rtsp://user:pass@10.0.0.21:554/Streaming/Channels/101
    sourceOnDemand: true                   # 按需拉流，省带宽
```

- 播放地址：WHEP `http://<host>:8889/cam_bc01/whep`；HLS `http://<host>:8888/cam_bc01/index.m3u8`。
- **浏览器只认 H.264**。H.265 的摄像头必须在网关侧转码（`ffmpeg -c:v libx264`），否则 WebRTC/HLS 都黑屏。
- **MediaMTX 没有 WS-FLV**。要 FLV 用 ZLMediaKit；弱网回落就用 HLS（fMP4），别写不存在的协议。
- 3D 场景里的 `THREE.VideoTexture` 并发 **≤ 2**；其余用 2D HUD 悬浮窗播放。
- 关闭视频必须四件事全做：`pc.close()`、`video.pause()`、`video.srcObject = null`、`texture.dispose()`。漏一个就显存泄漏。

**AI 事件**

```json
{ "type": "ai_vision_event", "schemaVersion": "1.0", "eventId": "AI-001",
  "camId": "CAM_BC01_HEAD", "eventType": "person_intrusion", "confidence": 0.94,
  "bbox": [0.42, 0.31, 0.18, 0.25], "snapshotUrl": "/api/snapshots/AI-001.jpg", "ts": 1764864001200 }
```

`bbox` 是归一化 `[x, y, w, h]`（左上角原点），画在 `<video>` 上层独立 `<canvas>`，不要把框画进视频纹理。

### 7.8 大场景（厂区/园区/城市级）

- 按空间网格或楼层切块，每块一个 GLB + 一个 3D Tiles tileset；相机移动时按需加载。
- 远景用 LOD0/1/2（100%/30%/8% 面数），切换阈值按屏幕占比，不要按距离（相机 FOV 变化会跳）。
- 剖切用 `renderer.localClippingEnabled = true` + `Plane`，只作用于建筑层，不影响设备。
- 拾取用 `Raycaster` + 预生成的 BVH（`three-mesh-bvh`），否则 60 万面点击会卡 200ms。
- 实例化：同网格静态件用 `InstancedMesh`；不同网格但同材质用 `BatchedMesh`。

### 7.9 性能探针（验收就靠它）

```js
window.__TWIN_PROBE__ = () => ({
  calls: renderer.info.render.calls,
  tris: renderer.info.render.triangles,
  textures: renderer.info.memory.textures,
  geometries: renderer.info.memory.geometries,
  programs: renderer.info.programs?.length,
  fps: fpsCounter.value
});
```

阈值：`calls ≤ 180`、`tris ≤ 600k`（城市级分块后同样）、`textures` 不持续增长（泄漏检测：进出场景 10 次后数量应回落）。

---


---

> **R 篇（照片级渲染与真实感还原）已拆分到 `11-render-photoreal.md`，此处跳过，编号仍是 R。**

## 8. 阶段 6：验收（Playwright MCP，客观阈值）

用 `playwright` MCP 打开本地服务，逐项过：

1. `browser_console_messages`：无 `WebGL` 报错、无 `THREE.*` 警告（尤其 `PCFSoftShadowMap has been removed`）、无未捕获异常。
2. `browser_evaluate` 调 `__TWIN_PROBE__()`：draw calls / 三角面 / FPS 达标。
3. `browser_evaluate` 数节点：manifest 里的 `anchors` 与 `dynamic` 全部在场景里注册，无 `undefined`、无黑色或洋红（缺贴图）材质。
4. 交互回归：点设备 → 高亮 → 打开详情；切告警 → 变色且**只有该设备**变色（验证材质隔离）；开 2 路视频 → 帧率仍 ≥ 45。
5. `browser_take_screenshot` 出三张：正常巡检、数据运行态、告警联动态（截图存 `docs/acceptance/`）。
6. 资源不泄漏：反复进出视频/详情 10 次，`textures` 与 `geometries` 回落。
7. 渲染（按 Q5）：R2——同机位网页截图与 Cycles 参考图跑 `twin_compare.py`（不给色卡和材质点，只看 FLIP，≤ 0.15；本技能样例实测 0.107）；R3——`renders/render.manifest.json` 齐全，方案卡与渲染日志里的每条 `TWIN_RENDER WARNING` 写进报告；R4——`docs/acceptance/compare/compare.json` 为 `"pass": true`，否则交付物里不得出现"精准还原""与实拍一致"。

**一项不过就不交付**，把失败项、复现步骤、日志写进 `docs/acceptance/report.md`。

---

## 9. 行业适配（选对路线，比堆面数重要）

| 场景 | 主数据源 | 建模路线 | 关键动态件 | 特有验收点 |
|---|---|---|---|---|
| 工业厂房/产线 | CAD + 现场照片 | CAD 导入 + 简化 + 关联复制 | 滚筒、阀门、行车、皮带 | 位号与点表一一对应 |
| 泵站/水厂 | 图纸 + IFC | 设备精细、管道用曲线+扫掠 | 水泵、闸阀、液位 | 液位与流量联动 |
| 变电站 | 一次系统图 | 间隔为单位分组 | 断路器、刀闸、指示灯 | 带电状态色规范（红/绿） |
| 矿山/隧道 | 测量点云 | 线状分块 + LOD | 罐笼、风机、皮带 | 长距离不抖动（局部原点） |
| 市政管网 | GIS + 竣工图 | 管线实例化 + 剖切 | 阀门、泵、监测点 | 地下剖切与埋深 |
| 化工装置 | P&ID + 三维模型 | 按装置分区 | 塔、换热器、火炬 | 泄漏扩散可视化 |
| 建筑/园区 | IFC (BIM) | 按楼层/专业拆块 | 电梯、门、幕墙开启 | 楼层显隐、剖切、室内漫游 |
| 机房/数据中心 | CAD + 机柜表 | 机柜阵列实例化 | 机柜门、指示灯 | U 位映射、热力图 |
| 仓储物流 | CAD + WMS 数据 | 货架实例化 | AGV、堆垛机、输送线 | 货位与库位码一致 |
| 港口/堆场 | 测绘 + 设备模型 | 大坐标转局部 | 岸桥、场桥、集卡 | 米级定位精度 |
| 交通枢纽 | BIM + 客流数据 | 室内精细、室外简化 | 闸机、扶梯、列车 | 客流热力与寻路 |
| 医疗/实验室 | 装修图 | 室内材质优先 | 门、设备、气路 | 洁净区分色 |
| 展馆/古建 | 照片 + 测绘 | 摄影测量 + 重拓扑 | 展项、灯光 | 材质还原度 |
| 农业/粮库 | 图纸 | 筒仓参数化 | 输送机、通风 | 粮面高度联动 |

---

## 10. 交付清单（缺一项都算没交付）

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
renders/                    （R1 预览 / R3 / R4）PNG / EXR / MP4 + render.manifest.json
render-hardware.json        （R2–R4）硬件体检；render-capability.json 测速与可达档位
docs/acceptance/compare/    （R4）对标实拍报告 compare.json / report.html / flip_heatmap.png
public/twin/render-profile.json、lightmaps/、*.hdr + *.hdr.json   （R2）实时端对齐与署名
```

**移交前自检**：换一台干净机器，只按 `README-INTEGRATION.md` 操作，能否在 10 分钟内跑起来？不能就说明文档没写完。

---

## 附录 A：脚本全文（可直接落盘）

### A-1 `twin-env-check.ps1`（只读体检，PS 5.1 / 7 双兼容）

```powershell
param([string]$Project = '')
if (-not $Project) { $Project = (Get-Location).Path }
$rows = New-Object System.Collections.ArrayList
function Add-Row($item, $status, $detail) { [void]$rows.Add([pscustomobject]@{ Item = $item; Status = $status; Detail = $detail }) }
function Find-App($name) {
  Get-Command $name -CommandType Application -ErrorAction SilentlyContinue |
    Where-Object { $_.Source -notlike '*\WindowsApps\*' } | Select-Object -First 1
}
function Check-Cli($item, $name, $verArg) {
  $c = Find-App $name
  if (-not $c) { Add-Row $item 'MISSING' ''; return }
  $v = (& $c.Source $verArg 2>&1 | Select-Object -First 1 | Out-String).Trim()
  Add-Row $item 'OK' ($v + '  <' + $c.Source + '>')
}
Check-Cli 'node' 'node' '-v'
Check-Cli 'npm' 'npm' '-v'
Check-Cli 'py launcher' 'py' '--version'
Check-Cli 'git' 'git' '--version'
Check-Cli 'uv' 'uv' '--version'
Check-Cli 'uvx' 'uvx' '--version'
Check-Cli 'gltf-transform' 'gltf-transform' '--version'

$cands = @()
$p = Find-App 'blender'; if ($p) { $cands += $p.Source }
$roots = @((Join-Path $env:ProgramFiles 'Blender Foundation'),
           (Join-Path $env:LOCALAPPDATA 'Programs\Blender Foundation'),
           'C:\Program Files (x86)\Steam\steamapps\common\Blender')
foreach ($r in $roots) {
  if (Test-Path $r) { $cands += @(Get-ChildItem $r -Recurse -Depth 2 -Filter blender.exe -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName }) }
}
$cands = @($cands | Where-Object { $_ } | Select-Object -Unique)
$b52 = $null
foreach ($b in $cands) {
  $line = (& $b --version 2>$null | Select-Object -First 1 | Out-String).Trim()
  if ($line -match 'Blender\s+(\d+)\.(\d+)\.(\d+)') {
    $is52 = ($Matches[1] -eq '5' -and $Matches[2] -eq '2')
    if ($is52 -and -not $b52) { $b52 = $b }
    $st = 'OTHER'; if ($is52) { $st = 'OK' }
    Add-Row 'blender' $st ($line + '  <' + $b + '>')
  }
}
if ($cands.Count -eq 0) { Add-Row 'blender 5.2' 'MISSING' 'no blender.exe on PATH or in common folders' }
elseif (-not $b52) { Add-Row 'blender 5.2' 'MISSING' 'found Blender but not 5.2.x' }

$bcfg = Join-Path $env:APPDATA 'Blender Foundation\Blender\5.2'
$bw = Get-ChildItem (Join-Path $bcfg 'extensions') -Recurse -Depth 2 -Directory -Filter 'blenderwright' -ErrorAction SilentlyContinue | Select-Object -First 1
if ($bw) { Add-Row 'blenderwright addon' 'OK' $bw.FullName } else { Add-Row 'blenderwright addon' 'MISSING' (Join-Path $bcfg 'extensions') }
$listen = Get-NetTCPConnection -LocalPort 9876 -State Listen -ErrorAction SilentlyContinue
if ($listen) { Add-Row 'port 9876' 'LISTEN' 'add-on server is running' } else { Add-Row 'port 9876' 'NOT-LISTENING' 'click Start Server in Blender N-panel' }

$dshHome = $env:DSH_HOME; if (-not $dshHome) { $dshHome = Join-Path $env:USERPROFILE '.dsh' }
$files = @((Join-Path $dshHome 'cordis.patch.yml'))
$files += @(Get-ChildItem (Join-Path $dshHome 'profiles') -Recurse -Depth 1 -Filter 'cordis.patch.yml' -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName })
$files += @((Join-Path $env:USERPROFILE '.workbuddy\mcp.json'))
foreach ($f in $files) {
  if (-not (Test-Path $f)) { Add-Row 'mcp config' 'ABSENT' $f; continue }
  $t = [IO.File]::ReadAllText($f)
  $hits = @('blenderwright','mcp-for-blender','mcp-three','@playwright/mcp') | Where-Object { $t.Contains($_) }
  Add-Row 'mcp config' 'FOUND' ($f + '  has: ' + ($hits -join ','))
}
$rows | Format-Table -AutoSize -Wrap | Out-String -Width 220
```

### A-2 `twin_check_export.py`（Blender 5.2 导出前门禁）

```python
# blender -b scene.blend --python-exit-code 1 --python twin_check_export.py -- out.glb
import bpy, re, sys, json, os
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
out = argv[0] if argv else bpy.path.abspath('//raw/scene.glb')
PREFIX = re.compile(r'^(SITE|BLD|LVL|RM|ENV|EQP|CAM|SEN|POI|LGT|SHOT|MAT|TEX)_[A-Z0-9][A-Z0-9_]*$')
BAD = re.compile(r'\.\d{3}$|^(Cube|Plane|Cylinder|Sphere|Icosphere|Cone|Torus|Circle|Grid|Suzanne|Empty|Camera|Light|Mesh|Object)')
DYN = re.compile(r'__(STATUS|ROT_[XYZ]|MOV_[XYZ]|FLOW_[UV])$')
err, warn, tris = [], [], 0
dg = bpy.context.evaluated_depsgraph_get()
for o in bpy.context.scene.objects:
    n = o.name
    if BAD.search(n): err.append('default/duplicate name: ' + n)
    elif not PREFIX.match(n): err.append('name violates protocol: ' + n)
    if any(abs(s - 1.0) > 1e-4 for s in o.scale): err.append('scale not applied: ' + n)
    if o.matrix_world.determinant() < 0: err.append('negative scale: ' + n)
    if n.endswith('__ANCHOR') and o.type != 'EMPTY': err.append('anchor must be Empty: ' + n)
    if n.startswith(('CAM_', 'SEN_', 'POI_')) and not n.endswith('__ANCHOR'): err.append('anchor suffix missing: ' + n)
    if DYN.search(n):
        if o.type != 'MESH': err.append('dynamic part must be mesh: ' + n)
        p, ok = o.parent, False
        while p:
            ok = ok or p.name.startswith('EQP_'); p = p.parent
        if not ok: err.append('dynamic part has no EQP_ ancestor: ' + n)
        if n.endswith(('__FLOW_U', '__FLOW_V')) and not o.data.uv_layers: err.append('FLOW part needs UVs: ' + n)
    if o.type == 'MESH':
        if not any(o.data.materials): warn.append('mesh without material: ' + n)
        ev = o.evaluated_get(dg); me = ev.to_mesh()
        tris += sum(len(p.vertices) - 2 for p in me.polygons); ev.to_mesh_clear()
for m in bpy.data.materials:
    if m.users and m.node_tree and not any(nd.type == 'BSDF_PRINCIPLED' for nd in m.node_tree.nodes):
        warn.append('material without Principled BSDF: ' + m.name)
print('TWIN_CHECK ' + json.dumps({'triangles': tris, 'errors': err, 'warnings': warn}, ensure_ascii=False, indent=1))
if err:
    print('TWIN_CHECK FAILED'); sys.exit(1)
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_extras=True,
    export_apply=True, export_texcoords=True, export_normals=True, export_tangents=False,
    export_materials='EXPORT', export_image_format='AUTO', export_cameras=False, export_lights=False,
    export_gpu_instances=False, export_draco_mesh_compression_enable=False, use_selection=False)
print('TWIN_EXPORT_OK ' + out)
```

### A-3 `optimize_glb.mjs`（保留契约的瘦身，核心逻辑）

```js
// node optimize_glb.mjs in.glb out.glb [--texture-max 2048] [--no-draco]
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, KHRDracoMeshCompression } from '@gltf-transform/extensions';
import { dedup, prune, weld, textureCompress } from '@gltf-transform/functions';
import draco3d from 'draco3dgltf';
import sharp from 'sharp';
import { writeFileSync, mkdirSync } from 'node:fs';
import { dirname } from 'node:path';

const [, , inPath, outPath, ...rest] = process.argv;
const arg = (k, d) => { const i = rest.indexOf(k); return i >= 0 ? rest[i + 1] : d; };
const texMax = Number(arg('--texture-max', 2048));
mkdirSync(dirname(outPath), { recursive: true });

const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({
  'draco3d.decoder': await draco3d.createDecoderModule(),
  'draco3d.encoder': await draco3d.createEncoderModule(),
});
const doc = await io.read(inPath); const root = doc.getRoot();
const DYNAMIC = /__(STATUS|ROT_[XYZ]|MOV_[XYZ]|FLOW_[UV])$/;
const ANCHOR = /^(CAM|SEN|POI)_[A-Z0-9_]+__ANCHOR$/;
const snap = new Map();
for (const n of root.listNodes()) if (n.getName()) snap.set(n.getName(), {
  mesh: !!n.getMesh(), extras: JSON.stringify(n.getExtras()), parent: n.getParentNode()?.getName() ?? null });
const contract = [...snap.keys()].filter(n => DYNAMIC.test(n) || ANCHOR.test(n));

await doc.transform(dedup({ keepUniqueNames: true }));
await doc.transform(weld({ tolerance: 0.0001, overwrite: true }));
await doc.transform(prune({ keepLeaves: true, keepExtras: true, keepAttributes: true }));
await doc.transform(textureCompress({ encoder: sharp, targetFormat: 'webp', resize: [texMax, texMax], quality: 85, slots: /^(?!normalTexture).*/ }));
await doc.transform(textureCompress({ encoder: sharp, targetFormat: 'webp', resize: [texMax, texMax], nearLossless: true, slots: /^normalTexture$/ }));

const bad = [];
for (const name of contract) {
  const n = root.listNodes().find(x => x.getName() === name);
  if (!n) { bad.push('lost node: ' + name); continue; }
  const was = snap.get(name);
  if (JSON.stringify(n.getExtras()) !== was.extras) bad.push('extras changed: ' + name);
  if (was.mesh && !n.getMesh()) bad.push('lost mesh: ' + name);
}
if (bad.length) { console.error('CONTRACT BROKEN\n  ' + bad.join('\n  ')); process.exit(1); }

if (!rest.includes('--no-draco')) {
  root.listExtensionsUsed().forEach(e => { if (e.extensionName === 'KHR_draco_mesh_compression') e.dispose(); });
  doc.createExtension(KHRDracoMeshCompression).setRequired(false)
     .setEncoderOptions({ method: 'edgebreaker', quantizePosition: 14, quantizeNormal: 10 });
}
await io.write(outPath, doc);

let tris = 0;
for (const m of root.listMeshes()) for (const p of m.listPrimitives()) {
  const i = p.getIndices(), pos = p.getAttribute('POSITION');
  tris += (i ? i.getCount() : pos ? pos.getCount() : 0) / 3;
}
const manifest = { schemaVersion: '1.0.0', units: 'meter', upAxis: 'Y',
  stats: { triangles: Math.round(tris), nodes: root.listNodes().length, meshes: root.listMeshes().length, materials: root.listMaterials().length },
  anchors: [], dynamic: [], extras: {}, extensionsUsed: root.listExtensionsUsed().map(e => e.extensionName) };
for (const n of root.listNodes()) {
  const name = n.getName(); if (!name) continue;
  const e = n.getExtras();
  if (Object.keys(e).length) manifest.extras[name] = e;
  const item = { name, translation: n.getTranslation().map(v => +v.toFixed(4)), parent: n.getParentNode()?.getName() ?? null };
  if (ANCHOR.test(name)) manifest.anchors.push({ ...item, extras: e });
  if (DYNAMIC.test(name)) manifest.dynamic.push(item);
}
writeFileSync(outPath.replace(/\.glb$/i, '') + '.manifest.json', JSON.stringify(manifest, null, 2));
console.log(JSON.stringify(manifest.stats));
console.log('OK ' + manifest.anchors.length + ' anchors, ' + manifest.dynamic.length + ' dynamic parts preserved');
```

### A-4 `validate_glb.mjs`（Khronos 校验 + 预算断言）

```js
// node validate_glb.mjs file.glb [--max-tris 600000] [--max-mb 40]
import { readFileSync, statSync } from 'node:fs';
import validator from 'gltf-validator';
const file = process.argv[2];
const arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? Number(process.argv[i + 1]) : d; };
const maxTris = arg('--max-tris', 1000000), maxMB = arg('--max-mb', 50);
const report = await validator.validateBytes(new Uint8Array(readFileSync(file)), { maxIssues: 200, uri: file });
const i = report.issues, mb = +(statSync(file).size / 1048576).toFixed(2);
const tris = report.info?.triangleCount ?? 0;
console.log('size ' + mb + ' MB / tris ' + tris + ' / draws ' + report.info?.drawCallCount);
for (const m of i.messages) console.log((m.severity === 0 ? 'ERROR ' : m.severity === 1 ? 'WARN  ' : 'INFO  ') + m.code + ' @ ' + m.pointer + ': ' + m.message);
const fail = [];
if (i.numErrors > 0) fail.push(i.numErrors + ' validator error(s)');
if (mb > maxMB) fail.push('size ' + mb + ' > ' + maxMB);
if (maxTris && tris > maxTris) fail.push('triangles ' + tris + ' > ' + maxTris);
if (fail.length) { console.error('VALIDATION FAILED: ' + fail.join('; ')); process.exit(1); }
console.log('VALIDATION PASSED');
```

> 注：Draco 压缩后的文件 validator 读不出三角面（返回 0），面数以 `*.manifest.json` 为准。

### A-5 `twin-render-check.ps1`（渲染硬件体检，只读，PS 5.1 / 7 双兼容）

```powershell
# twin-render-check.ps1  -- read-only hardware check before offline rendering (PS 5.1 / 7)
# usage: powershell -NoProfile -ExecutionPolicy Bypass -File .\twin-render-check.ps1 [-Blender <path-to-blender.exe>] [-Project <dir>]
param([string]$Blender = '', [string]$Project = '')
if (-not $Project) { $Project = (Get-Location).Path }
$res = [ordered]@{ gpus = @(); ramGB = 0; cpu = ''; threads = 0; diskFreeGB = 0; blender = ''; backend = 'unknown'; tier = ''; notes = @() }

# GPUs: registry qwMemorySize is 64-bit (Win32_VideoController.AdapterRAM caps at 4 GB and is wrong for big cards)
$cls = 'HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}'
Get-ChildItem $cls -ErrorAction SilentlyContinue | Where-Object { $_.PSChildName -match '^\d{4}$' } | ForEach-Object {
  $p = Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue
  if (-not $p.DriverDesc) { return }
  $mem = $p.'HardwareInformation.qwMemorySize'
  if (-not $mem) { $mem = $p.'HardwareInformation.MemorySize' }
  if ($mem -is [byte[]]) { $mem = [BitConverter]::ToUInt64(($mem + (New-Object byte[] 8))[0..7], 0) }
  $vram = 0; if ($mem) { $vram = [math]::Round([double]$mem / 1GB, 1) }
  $drv = [string]$p.DriverVersion; $nv = ''
  if ($p.DriverDesc -match 'NVIDIA' -and $drv -match '\.(\d+)\.(\d+)$') {
    $d = ($Matches[1] + $Matches[2]); $d = $d.Substring($d.Length - 5); $nv = $d.Substring(0, 3) + '.' + $d.Substring(3)
  }
  if ($p.DriverDesc -match 'Virtual|Basic Display|Remote|Parsec|GameViewer|Mirage') { return }
  $res.gpus += [pscustomobject]@{ name = $p.DriverDesc; vramGB = $vram; driver = $drv; nvidiaDriver = $nv }
}
$smi = Get-Command nvidia-smi -ErrorAction SilentlyContinue
if ($smi) {
  & $smi.Source --query-gpu=name,memory.total,driver_version --format=csv,noheader,nounits 2>$null | ForEach-Object {
    $f = $_.Split(',') | ForEach-Object { $_.Trim() }
    foreach ($g in $res.gpus) { if ($g.name -eq $f[0]) { $g.vramGB = [math]::Round([double]$f[1] / 1024, 1); $g.nvidiaDriver = $f[2] } }
  }
}
$cs = Get-CimInstance Win32_ComputerSystem; $res.ramGB = [math]::Round($cs.TotalPhysicalMemory / 1GB, 1)
$cp = Get-CimInstance Win32_Processor | Select-Object -First 1; $res.cpu = $cp.Name.Trim(); $res.threads = $cp.NumberOfLogicalProcessors
$drive = (Get-Item $Project).PSDrive.Name; $res.diskFreeGB = [math]::Round((Get-PSDrive $drive).Free / 1GB, 1)

# Blender 5.2 + which Cycles backend really works (the only reliable test)
if (-not $Blender) {
  $c = Get-Command blender -ErrorAction SilentlyContinue | Where-Object { $_.Source -notlike '*\WindowsApps\*' } | Select-Object -First 1
  if ($c) { $Blender = $c.Source } else {
    $Blender = @(Get-ChildItem (Join-Path $env:ProgramFiles 'Blender Foundation') -Recurse -Depth 2 -Filter blender.exe -ErrorAction SilentlyContinue |
      Where-Object { $_.FullName -match 'Blender 5\.2' } | Select-Object -First 1 | ForEach-Object { $_.FullName })[0]
  }
}
if ($Blender -and (Test-Path $Blender)) {
  $res.blender = ((& $Blender --version 2>$null | Select-Object -First 1) | Out-String).Trim()
  $probe = Join-Path $env:TEMP 'twin_probe_device.py'
  $py = "import bpy`nprefs=bpy.context.preferences.addons['cycles'].preferences`nfound=[]`nfor t in ('OPTIX','CUDA','HIP','ONEAPI','METAL'):`n    try: prefs.compute_device_type=t`n    except TypeError: continue`n    prefs.refresh_devices()`n    g=[d.name for d in prefs.devices if d.type==t]`n    if g: found.append(t+':'+'|'.join(g))`nprint('TWIN_BACKENDS '+(';'.join(found) if found else 'CPU'))"
  [IO.File]::WriteAllText($probe, $py)
  $line = & $Blender -b --factory-startup --python $probe 2>$null | Where-Object { $_ -like 'TWIN_BACKENDS*' } | Select-Object -First 1
  if ($line) { $res.backend = $line.Substring(14) }
  Remove-Item $probe -ErrorAction SilentlyContinue
} else { $res.notes += 'Blender 5.2 not found: offline rendering impossible until installed' }

# tier verdict (thresholds documented in the skill, chapter R)
$gpuOK = $res.backend -ne 'CPU' -and $res.backend -ne 'unknown'
$best = ($res.gpus | Sort-Object vramGB -Descending | Select-Object -First 1)
$vram = 0; if ($best) { $vram = $best.vramGB }
foreach ($g in $res.gpus) {
  if ($g.nvidiaDriver -and [double]$g.nvidiaDriver -lt 575) { $res.notes += ('NVIDIA driver ' + $g.nvidiaDriver + ' < 575: OptiX disabled in Blender 5.2, update driver') }
}
if ($res.backend -match '^HIP' -and $res.gpus.name -match 'RX 6\d\d\d|680M|660M') { $res.notes += 'AMD RDNA2: OIDN denoise runs on CPU in Blender 5.2 (slower, same quality)' }
if (-not $res.blender -or $res.ramGB -lt 8 -or $res.diskFreeGB -lt 5) { $res.tier = 'D' }
elseif (-not $gpuOK) { $res.tier = 'C' }
elseif ($vram -ge 12 -and $res.ramGB -ge 32) { $res.tier = 'A' }
else { $res.tier = 'B' }
if ($res.ramGB -lt 16) { $res.notes += 'RAM < 16 GB: large scenes may fail to load; use Simplify > Texture Resolution 50%' }
if ($res.diskFreeGB -lt 50) { $res.notes += ('disk free ' + $res.diskFreeGB + ' GB: enough for stills; animations/EXR need 50 GB+') }
$desc = @{ A = 'FULL: all presets incl. hero 4K stills, panoramas, animation'; B = 'GOOD: standard presets; hero/4K/animation decided by benchmark';
           C = 'CPU ONLY: stills work, time from benchmark; animation usually impractical'; D = 'NOT READY: no offline render; deliver realtime (R2) screenshots instead' }
"GPU      : " + (($res.gpus | ForEach-Object { $_.name + ' ' + $_.vramGB + 'GB drv ' + $_.driver + $(if ($_.nvidiaDriver) { ' (' + $_.nvidiaDriver + ')' }) }) -join ' ; ')
"Backend  : " + $res.backend
"RAM      : " + $res.ramGB + ' GB   CPU: ' + $res.cpu + ' (' + $res.threads + ' threads)'
"Disk free: " + $res.diskFreeGB + ' GB   Blender: ' + $res.blender
foreach ($n in $res.notes) { "NOTE     : " + $n }
"TIER     : " + $res.tier + ' = ' + $desc[$res.tier]
$res | ConvertTo-Json -Depth 4 | Set-Content -Encoding UTF8 (Join-Path $Project 'render-hardware.json')
"WROTE    : " + (Join-Path $Project 'render-hardware.json')
```

### A-6 `twin_render.py`（Cycles 离线渲染 / 测速 / 最大努力，Blender 5.2）

```python
# Cycles 离线照片级渲染（Blender 5.2 LTS，无界面）。只读源 .blend：不保存、不改原文件。
# blender -b scene.blend --python-exit-code 1 --python twin_render.py -- --out renders [选项]
#   --preset preview|standard|hero   采样档（默认 standard）
#   --shots SHOT_A,SHOT_B            只渲这些机位（默认全部 SHOT_* 相机；PANO 型相机自动出 2:1 全景）
#   --res 1920x1080                  覆盖分辨率（全景取宽度，高=宽/2）
#   --view "AgX" | "Khronos PBR Neutral" | "ACES 2.0" | "Standard"   色调（默认 AgX）
#   --look "AgX - Base Contrast"     --exposure 0.0（档）
#   --device auto|gpu|cpu            auto=有可用 GPU 用 GPU，否则 CPU
#   --exr                            额外输出多层 EXR（含深度/法线/漫反射色等通道，供后期）
#   --anim                           对带关键帧的机位输出 H.264 MP4（浏览器可直接播放）
#   --profile-only                   只写 render-profile.json（给实时端对齐用），不渲染
#   --probe                          只打印可用渲染设备
#   --benchmark                      硬件测速：每个机位实测吞吐与内存，估算各档位/分辨率耗时，写 render-capability.json，不出正式图
#   --best-effort --budget-min 20    先测速，再按“每张图不超过 N 分钟、不超显存”自动挑能达到的最高档并渲染
#   --hardware render-hardware.json  twin-render-check.ps1 的结果（显存/内存），用于判断放不放得下
import bpy, sys, os, json, time, math, hashlib
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def opt(k, d=None):
    return argv[argv.index(k) + 1] if k in argv else d
flag = lambda k: k in argv
sc = bpy.context.scene
cy = sc.cycles

def pick_device(want):
    prefs = bpy.context.preferences.addons['cycles'].preferences
    if want == 'cpu':
        cy.device = 'CPU'; return 'CPU'
    for t in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI', 'METAL'):
        try:
            prefs.compute_device_type = t
        except TypeError:
            continue
        prefs.refresh_devices()
        gpus = [d for d in prefs.devices if d.type == t]
        if gpus:
            for d in prefs.devices: d.use = d.type == t
            cy.device = 'GPU'
            return t + ':' + ','.join(d.name for d in gpus)
    if want == 'gpu':
        print('TWIN_RENDER 未找到可用 GPU（驱动/HIP/OptiX 运行库缺失），已回落 CPU')
    cy.device = 'CPU'; return 'CPU'

if flag('--probe'):
    print('TWIN_RENDER_DEVICE ' + pick_device('auto')); sys.exit(0)

PRESETS = {  # samples 上限 / 自适应噪点阈值 / 最少采样 / 分辨率百分比
    'preview':  dict(samples=64,   threshold=0.10,  min_samples=0,  pct=50),
    'standard': dict(samples=512,  threshold=0.02,  min_samples=32, pct=100),
    'hero':     dict(samples=2048, threshold=0.005, min_samples=64, pct=100),
}
preset = opt('--preset', 'standard'); P = PRESETS[preset]
if opt('--res'): P = dict(P, pct=100)          # 明确给了分辨率就按原尺寸出，不再按预设缩放
out_dir = os.path.abspath(opt('--out', bpy.path.abspath('//renders')))
os.makedirs(out_dir, exist_ok=True)

# 色彩：glTF 规定线性 Rec.709/sRGB，工作空间若被改成 ACEScg/Rec.2020，导出的 GLB 会偏色
ws = bpy.data.colorspace.working_space
if ws != 'Linear Rec.709':
    print('TWIN_RENDER WARNING 工作色彩空间为 ' + ws + '：离线图可用，但与 glTF/实时端不一致')
vs = sc.view_settings
vs.view_transform = opt('--view', 'AgX')
look = opt('--look', None)
vs.look = look if look else 'None'
vs.exposure = float(opt('--exposure', vs.exposure))
sc.display_settings.display_device = 'sRGB'

def v3(v): return [round(float(x), 5) for x in v]
def to_y_up(v): return [v[0], v[2], -v[1]]           # Blender Z-up → glTF/three Y-up
def cam_fov_v(cam, w, h):
    d = cam.data
    fit = d.sensor_fit if d.sensor_fit != 'AUTO' else ('HORIZONTAL' if w >= h else 'VERTICAL')
    if fit == 'HORIZONTAL':
        fh = 2 * math.atan(d.sensor_width / 2 / d.lens); return math.degrees(2 * math.atan(math.tan(fh / 2) * h / w))
    sens = d.sensor_height if d.sensor_fit == 'VERTICAL' else d.sensor_width
    return math.degrees(2 * math.atan(sens / 2 / d.lens))

def profile():
    from mathutils import Matrix, Vector
    C = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))
    tm = {'Khronos PBR Neutral': ('NeutralToneMapping', True), 'AgX': ('AgXToneMapping', False),
          'Standard': ('NoToneMapping', True), 'ACES 1.3': ('ACESFilmicToneMapping', False),
          'ACES 2.0': ('ACESFilmicToneMapping', False), 'Filmic': ('ACESFilmicToneMapping', False)}
    name, exact = tm.get(vs.view_transform, ('ACESFilmicToneMapping', False))
    prof = {'schemaVersion': '1.0.0', 'source': bpy.path.basename(bpy.data.filepath),
            'toneMapping': name, 'toneMappingExact': exact and vs.look in ('None', ''),
            'toneMappingExposure': round(2 ** vs.exposure, 5), 'blenderView': vs.view_transform, 'blenderLook': vs.look,
            'workingSpace': ws, 'environment': None, 'suns': [], 'shots': []}
    w = sc.world
    if w and w.node_tree:
        envs = [n for n in w.node_tree.nodes if n.type == 'TEX_ENVIRONMENT' and n.image]
        bgs = [n for n in w.node_tree.nodes if n.type == 'BACKGROUND']
        maps = [n for n in w.node_tree.nodes if n.type == 'MAPPING']
        if envs:
            rz = maps[0].inputs['Rotation'].default_value[2] if maps else 0.0
            prof['environment'] = {'file': bpy.path.basename(envs[0].image.filepath),
                'intensity': round(bgs[0].inputs['Strength'].default_value, 5) if bgs else 1.0,
                'rotationY': round(-rz, 6)}   # Blender 世界绕 Z 转 θ ⇔ three scene.environmentRotation.y = -θ（已实测）
    for o in sc.objects:
        if o.type == 'LIGHT' and o.data.type == 'SUN':
            d = (o.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
            if o.data.use_temperature: print('TWIN_RENDER WARNING ' + o.name + ' 用了色温：实时端只拿到 color，请改用颜色')
            prof['suns'].append({'name': o.name, 'direction': v3(to_y_up(d)), 'intensity': round(o.data.energy, 5),
                                 'color': v3(o.data.color), 'angleDeg': round(math.degrees(o.data.angle), 3), 'castShadow': o.data.use_shadow})
    W, H = sc.render.resolution_x, sc.render.resolution_y
    for o in sorted(sc.objects, key=lambda x: x.name):
        if o.type == 'CAMERA' and o.name.startswith('SHOT_') and o.data.type == 'PERSP':
            R = C @ o.matrix_world.to_3x3().normalized()
            prof['shots'].append({'name': o.name, 'position': v3(C @ o.matrix_world.translation),
                'quaternion': v3([R.to_quaternion()[i] for i in (1, 2, 3, 0)]),   # three 顺序 x,y,z,w
                'fov': round(cam_fov_v(o, W, H), 5), 'aspect': round(W / H, 6), 'near': o.data.clip_start, 'far': o.data.clip_end})
    return prof

prof = profile()
with open(os.path.join(out_dir, 'render-profile.json'), 'w', encoding='utf-8') as f:
    json.dump(prof, f, ensure_ascii=False, indent=2)
if flag('--profile-only'):
    print('TWIN_PROFILE_OK ' + os.path.join(out_dir, 'render-profile.json')); sys.exit(0)

sc.render.engine = 'CYCLES'
device = pick_device(opt('--device', 'auto'))
cy.samples = P['samples']; cy.use_adaptive_sampling = True
cy.adaptive_threshold = P['threshold']; cy.adaptive_min_samples = P['min_samples']
cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'
cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; cy.denoising_prefilter = 'ACCURATE'
cy.denoising_use_gpu = device != 'CPU'
sc.render.film_transparent = False
sc.render.use_texture_cache = True; sc.render.use_auto_generate_texture_cache = True   # 5.2 新增，贴图多的大场景省内存
sc.render.resolution_percentage = P['pct']
if opt('--res'):
    rx, ry = (int(x) for x in opt('--res').split('x')); sc.render.resolution_x, sc.render.resolution_y = rx, ry
base_res = (sc.render.resolution_x, sc.render.resolution_y)

# ---------- 硬件测速 / 最大努力 ----------
import re
MEM = []
bpy.app.handlers.render_stats.append(lambda s: MEM.append(s))
def peak_mb():
    v = 0.0
    for s in MEM:
        for num, unit in re.findall(r'Mem:\s*([\d.]+)([MG])', s):
            v = max(v, float(num) * (1024 if unit == 'G' else 1))
    return v
def load_hw():
    for p in (opt('--hardware'), os.path.join(out_dir, 'render-hardware.json'), os.path.abspath('render-hardware.json')):
        if p and os.path.exists(p):
            with open(p, encoding='utf-8-sig') as f: return json.load(f)
    return None
def targets(pano):   # 按机位画幅比例给出候选分辨率（全景固定 2:1）
    if pano: return [('4K全景', 4096, 2048), ('8K全景', 8192, 4096)]
    ar = base_res[1] / base_res[0]
    return [('%dx%d' % (w, round(w * ar / 2) * 2), w, round(w * ar / 2) * 2) for w in (1280, 1920, 3840)]
QUALITY = ['hero', 'standard', 'preview']
def timed(samples, pct):
    cy.samples = samples; sc.render.resolution_percentage = pct
    MEM.clear(); t = time.time(); bpy.ops.render.render(write_still=False); return time.time() - t, peak_mb()
def benchmark(cams, device):
    hw = load_hw() or {}
    vram_mb = max([g.get('vramGB', 0) for g in hw.get('gpus', [])] or [0]) * 1024
    ram_mb = (hw.get('ramGB') or 0) * 1024
    limit_mb = (0.85 * vram_mb if device != 'CPU' else 0.7 * ram_mb) or None
    cy.use_adaptive_sampling = False; cy.use_denoising = False
    out = {'device': device, 'limitMB': round(limit_mb) if limit_mb else None, 'shots': []}
    for cam in cams:
        sc.camera = cam; pano = cam.data.type == 'PANO'
        sc.render.resolution_x = base_res[0]; sc.render.resolution_y = base_res[0] // 2 if pano else base_res[1]
        timed(1, 10)                                   # 预热：首次会编译/加载 GPU 内核
        pa, pb = 25, 50
        px = lambda p: (sc.render.resolution_x * p / 100) * (sc.render.resolution_y * p / 100)
        t1a, m1 = timed(1, pa); t1b, _ = timed(1, pb)
        for n in (9, 33, 129, 513):                    # 采样数逐级加大，直到计时差 ≥ 2 秒，避免计时噪声
            tn, m9 = timed(n, pb)
            if tn - t1b >= 2.0: break
        per = max((tn - t1b) / (n - 1), 1e-6) / px(pb)  # 每像素每采样秒数
        over = max(t1b - per * px(pb), 0.0)             # 同步/建 BVH 等固定开销
        cy.use_denoising = True; tda, _ = timed(1, pa); tdb, _ = timed(1, pb); cy.use_denoising = False
        da, db = max(tda - t1a, 0.0), max(tdb - t1b, 0.0)   # 两档分辨率拆出降噪的固定开销与每像素开销
        den = max((db - da) / (px(pb) - px(pa)), 0.0); den0 = max(da - den * px(pa), 0.0)
        scene_mb = max(m1, m9)
        rows = []
        for label, w, h in targets(pano):
            for q in QUALITY:
                est = 1.15 * (over + per * PRESETS[q]['samples'] * w * h + den0 + den * w * h)   # 留 15% 余量（存盘、调度）
                need = scene_mb + w * h * 64 / 1048576       # 场景 + 帧缓冲（合成/反照率/法线/降噪）
                rows.append({'target': label, 'w': w, 'h': h, 'preset': q, 'estSeconds': round(est, 1),
                             'estMB': round(need), 'fits': (need <= limit_mb) if limit_mb else None})
        out['shots'].append({'shot': cam.name, 'panorama': pano, 'sceneMB': round(scene_mb), 'nsPerSppPixel': round(per * 1e9, 2),
                             'syncSeconds': round(over, 2), 'denoiseSecPerMP': round(den * 1e6, 2), 'estimates': rows})
    sc.render.resolution_x, sc.render.resolution_y = base_res
    return out
def fmt_t(s):
    return ('%d 秒' % s) if s < 90 else ('%.1f 分钟' % (s / 60)) if s < 5400 else ('%.1f 小时' % (s / 3600))
def report(cap, budget_s):
    for sh in cap['shots']:
        print('—— 机位 %s（场景约 %d MB，%s）' % (sh['shot'], sh['sceneMB'], cap['device']))
        for r in sh['estimates']:
            ok_mem = r['fits'] is not False
            ok_t = budget_s is None or r['estSeconds'] <= budget_s
            mark = '可以' if ok_mem and ok_t else ('超显存/内存' if not ok_mem else '超出时间预算')
            print('   %-10s %-8s 约 %-10s 需 %5d MB   %s' % (r['target'], r['preset'], fmt_t(r['estSeconds']), r['estMB'], mark))
def choose(sh, budget_s):   # 先在 hero/standard 里按分辨率从高到低挑；都不行才退到 preview（preview 只当兜底，不当成品）
    res = [t[0] for t in reversed(targets(sh['panorama']))]
    order = [(l, q) for l in res for q in ('hero', 'standard')] + [(l, 'preview') for l in res]
    for label, q in order:
        r = next(x for x in sh['estimates'] if x['target'] == label and x['preset'] == q)
        if r['fits'] is not False and (budget_s is None or r['estSeconds'] <= budget_s): return r
    return None

want = opt('--shots')
shots = [o for o in sc.objects if o.type == 'CAMERA' and o.name.startswith('SHOT_') and (not want or o.name in want.split(','))]
shots.sort(key=lambda o: o.name)
if not shots:
    print('TWIN_RENDER FAILED 没有 SHOT_* 相机。在 Blender 里放相机并命名 SHOT_<用途>，如 SHOT_MAIN'); sys.exit(1)
budget_s = float(opt('--budget-min')) * 60 if opt('--budget-min') else None
plan = {}
if flag('--benchmark') or flag('--best-effort'):
    cap = benchmark(shots, device)
    cap['budgetSeconds'] = budget_s; cap['note'] = '估算为上限：正式渲染开启自适应采样，通常更快；首帧另含少量降噪时间'
    with open(os.path.join(out_dir, 'render-capability.json'), 'w', encoding='utf-8') as f:
        json.dump(cap, f, ensure_ascii=False, indent=2)
    report(cap, budget_s)
    if flag('--benchmark'):
        print('TWIN_BENCH_OK ' + os.path.join(out_dir, 'render-capability.json')); sys.exit(0)
    for sh in cap['shots']:
        r = choose(sh, budget_s)
        if not r:   # 最大努力：预算/显存都不够时仍出最低档，并明说
            r = next(x for x in sh['estimates'] if x['target'] == targets(sh['panorama'])[0][0] and x['preset'] == 'preview')
            print('TWIN_RENDER WARNING %s 在预算内达不到任何档位，按最低档 %s/%s 出图（约 %s）' % (sh['shot'], r['target'], r['preset'], fmt_t(r['estSeconds'])))
        plan[sh['shot']] = r
        print('TWIN_PLAN %s -> %s %s，预计 ≤ %s' % (sh['shot'], r['target'], r['preset'], fmt_t(r['estSeconds'])))

def set_still(fmt):
    ims = sc.render.image_settings
    if fmt == 'PNG':
        ims.media_type = 'IMAGE'; ims.file_format = 'PNG'; ims.color_mode = 'RGB'; ims.color_depth = '16'; ims.compression = 15
    else:
        ims.media_type = 'MULTI_LAYER_IMAGE'; ims.file_format = 'OPEN_EXR_MULTILAYER'; ims.color_depth = '32'; ims.exr_codec = 'ZIP'

if flag('--exr'):
    vl = bpy.context.view_layer
    vl.use_pass_z = vl.use_pass_normal = vl.use_pass_diffuse_color = vl.use_pass_glossy_color = True
    vl.use_pass_object_index = vl.use_pass_mist = True

results = []
for cam in shots:
    sc.camera = cam
    pano = cam.data.type == 'PANO'
    sc.render.resolution_x = base_res[0]; sc.render.resolution_y = base_res[0] // 2 if pano else base_res[1]
    Q = P
    if cam.name in plan:
        r = plan[cam.name]; Q = dict(PRESETS[r['preset']], pct=100)
        sc.render.resolution_x, sc.render.resolution_y = r['w'], r['h']
    cy.samples = Q['samples']; cy.use_adaptive_sampling = True
    cy.adaptive_threshold = Q['threshold']; cy.adaptive_min_samples = Q['min_samples']
    cy.use_denoising = True; sc.render.resolution_percentage = Q['pct']
    cy.use_guiding = device == 'CPU' and Q['samples'] >= 2048   # 路径引导只在 CPU 上生效，hero 档对室内/难照明场景收益最大
    animated = bool(cam.animation_data and cam.animation_data.action)
    t0 = time.time()
    if flag('--anim') and animated:
        ims = sc.render.image_settings
        ims.media_type = 'VIDEO'; ims.file_format = 'FFMPEG'
        sc.render.ffmpeg.format = 'MPEG4'; sc.render.ffmpeg.codec = 'H264'
        sc.render.ffmpeg.constant_rate_factor = 'HIGH'; sc.render.ffmpeg.ffmpeg_preset = 'GOOD'
        sc.render.filepath = os.path.join(out_dir, cam.name + '_')
        bpy.ops.render.render(animation=True)
        files = [f for f in os.listdir(out_dir) if f.startswith(cam.name + '_') and f.endswith('.mp4')]
        results.append({'shot': cam.name, 'video': files, 'frames': [sc.frame_start, sc.frame_end], 'fps': sc.render.fps, 'seconds': round(time.time() - t0, 1)})
        continue
    bpy.ops.render.render(write_still=False)
    rr = bpy.data.images['Render Result']
    png = os.path.join(out_dir, cam.name + '.png')
    set_still('PNG'); rr.save_render(filepath=png, scene=sc)
    item = {'shot': cam.name, 'png': os.path.basename(png), 'panorama': pano,
            'res': [sc.render.resolution_x * Q['pct'] // 100, sc.render.resolution_y * Q['pct'] // 100], 'samples': Q['samples'],
            'lensMM': None if pano else cam.data.lens, 'sensorMM': cam.data.sensor_width,
            'seconds': round(time.time() - t0, 1),
            'sha256': hashlib.sha256(open(png, 'rb').read()).hexdigest()[:16]}
    if flag('--exr'):
        exr = os.path.join(out_dir, cam.name + '_layers.exr'); set_still('EXR'); rr.save_render(filepath=exr, scene=sc)
        item['exr'] = os.path.basename(exr)
    results.append(item)
    print('TWIN_RENDER_SHOT ' + json.dumps(item, ensure_ascii=False))

manifest = {'blender': bpy.app.version_string, 'device': device, 'preset': preset, 'samples': P['samples'],
            'adaptiveThreshold': P['threshold'], 'denoiser': 'OIDN', 'view': vs.view_transform, 'look': vs.look,
            'exposure': vs.exposure, 'workingSpace': ws, 'source': bpy.data.filepath, 'shots': results}
with open(os.path.join(out_dir, 'render.manifest.json'), 'w', encoding='utf-8') as f:
    json.dump(manifest, f, ensure_ascii=False, indent=2)
print('TWIN_RENDER_OK ' + out_dir + ' (' + str(len(results)) + ' shots, ' + device + ')')
```

### A-7 `twin_bake_lightmap.py`（烘焙光照 lightmap，Blender 5.2，不改源文件）

```python
# 静态光照烘焙 → lightmap（Blender 5.2 + Cycles）。不改源文件：结果另存为 --out-blend。
# blender -b scene.blend --python-exit-code 1 --python twin_bake_lightmap.py -- --out-blend baked.blend --maps public/twin/lightmaps
#   --mode indirect|full   indirect（默认）= 天空光 + 全部反弹 + 非太阳灯；太阳直射留给运行端实时光（带阴影，可与宿主灯光共存）
#                          full = 全部光照烘进去，运行端静态物体不再需要灯（只适合我们自己掌控灯光的独立页面）
#   --texel 24             每米像素数（默认 24），--min 64 --max 1024 尺寸上下限（2 的幂）
#   --samples 512          烘焙采样，--smooth 1.0 平滑半径（像素，0=关），--device auto|gpu|cpu
#   --only ENV_,BLD_       只烘这些前缀（默认 SITE_/BLD_/LVL_/RM_/ENV_/EQP_ 下的静态网格）
# 规则：动态件（__ROT/__MOV/__FLOW/__STATUS）、关联复制共享网格、透射材质（玻璃）一律跳过——它们靠环境光 + 实时光。
# 产物：<maps>/<对象名>.hdr（线性，Radiance RGBE）+ <maps>/lightmaps.json；对象 extras 写 twin_lightmap / twin_lightmap_intensity。
import bpy, sys, os, re, json, math, time
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
mode = opt('--mode', 'indirect'); texel = float(opt('--texel', 24))
lo, hi = int(opt('--min', 64)), int(opt('--max', 1024)); samples = int(opt('--samples', 512)); smooth = float(opt('--smooth', 1.0))
maps = os.path.abspath(opt('--maps', bpy.path.abspath('//lightmaps')))
out_blend = os.path.abspath(opt('--out-blend', ''))
if not out_blend or os.path.normcase(out_blend) == os.path.normcase(os.path.abspath(bpy.data.filepath)):
    print('TWIN_BAKE FAILED 必须用 --out-blend 指定新文件，不覆盖源 .blend'); sys.exit(1)
prefixes = tuple(opt('--only', 'SITE_,BLD_,LVL_,RM_,ENV_,EQP_').split(','))
DYN = re.compile(r'__(STATUS|ROT_[XYZ]|MOV_[XYZ]|FLOW_[UV])$')
LM_UV = 'UVLightmap'
INTENSITY = math.pi    # Cycles 漫反射光照通道（不含颜色）= 辐照度/π；three 的 lightMap 按辐照度解释，故乘 π（已实测）
sc = bpy.context.scene; cy = sc.cycles; vl = bpy.context.view_layer
os.makedirs(maps, exist_ok=True)

prefs = bpy.context.preferences.addons['cycles'].preferences
device = 'CPU'
if opt('--device', 'auto') != 'cpu':
    for t in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI', 'METAL'):
        try: prefs.compute_device_type = t
        except TypeError: continue
        prefs.refresh_devices(); g = [d for d in prefs.devices if d.type == t]
        if g:
            for d in prefs.devices: d.use = d.type == t
            device = t; break
sc.render.engine = 'CYCLES'; cy.device = 'GPU' if device != 'CPU' else 'CPU'
cy.samples = samples; cy.use_adaptive_sampling = False; cy.use_denoising = False
bk = sc.render.bake; bk.target = 'IMAGE_TEXTURES'; bk.margin = 8; bk.margin_type = 'EXTEND'; bk.use_clear = True
bk.use_selected_to_active = False; bk.use_pass_color = False

def metallic(o):     # 纯金属没有漫反射，lightmap 对它无效，靠环境反射
    ms = [n for m in o.data.materials if m and m.node_tree for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']
    return bool(ms) and all(n.inputs['Metallic'].default_value >= 0.9 and not n.inputs['Metallic'].is_linked for n in ms)
def transmissive(o):
    for m in o.data.materials:
        if m and m.node_tree:
            for n in m.node_tree.nodes:
                if n.type == 'BSDF_PRINCIPLED' and (n.inputs['Transmission Weight'].default_value > 0.5 or n.inputs['Transmission Weight'].is_linked):
                    return True
    return False
cands, skipped = [], []
for o in sc.objects:
    if o.type != 'MESH' or o.hide_render: continue
    if not o.name.startswith(prefixes): continue
    why = ('dynamic part' if DYN.search(o.name) else 'shared mesh (linked duplicate)' if o.data.users > 1
           else 'no material' if not any(o.data.materials) else 'transmissive material' if transmissive(o)
           else 'metallic material' if metallic(o) else None)
    if why: skipped.append({'name': o.name, 'reason': why}); continue
    cands.append(o)
if not cands:
    print('TWIN_BAKE FAILED 没有可烘焙的静态网格'); sys.exit(1)

def area(o):   # 世界空间表面积（m²），决定 lightmap 尺寸
    k = abs(o.matrix_world.determinant()) ** (2 / 3)
    return sum(p.area for p in o.data.polygons) * k
def pow2(n): return 1 << max(0, int(round(math.log2(max(n, 1)))))
def ensure_lightmap_uv(o):
    me = o.data
    if len(me.uv_layers) == 0: me.uv_layers.new(name='UVMap')
    if LM_UV not in me.uv_layers: me.uv_layers.new(name=LM_UV)
    names = [u.name for u in me.uv_layers]
    if names.index(LM_UV) != 1:
        print('TWIN_BAKE WARNING ' + o.name + ' 的 ' + LM_UV + ' 不在第 2 套 UV（导出后不是 TEXCOORD_1），已跳过'); return False
    for x in vl.objects: x.select_set(False)
    o.select_set(True); vl.objects.active = o
    me.uv_layers.active = me.uv_layers[LM_UV]
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02, area_weight=1.0, scale_to_bounds=False)
    bpy.ops.uv.pack_islands(rotate=True, margin=0.01)
    bpy.ops.object.mode_set(mode='OBJECT')
    return True

world_bg = [n for n in (sc.world.node_tree.nodes if sc.world and sc.world.node_tree else []) if n.type == 'BACKGROUND']
suns = [o for o in sc.objects if o.type == 'LIGHT' and o.data.type == 'SUN']
others = [o for o in sc.objects if o.type == 'LIGHT' and o.data.type != 'SUN']
def bake_into(o, img, direct, indirect):
    nodes = []
    for m in o.data.materials:
        n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = img; m.node_tree.nodes.active = n; nodes.append((m, n))
    bk.use_pass_direct, bk.use_pass_indirect = direct, indirect
    bpy.ops.object.bake(type='DIFFUSE')
    for m, n in nodes: m.node_tree.nodes.remove(n)

import numpy as np
def blur(rgb, sigma):    # 间接光是低频的：轻度高斯平滑压掉蒙特卡洛噪点（--smooth 0 关闭）
    if sigma <= 0: return rgb
    r = int(3 * sigma + 0.5); k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2); k /= k.sum()
    pad = np.pad(rgb, ((r, r), (r, r), (0, 0)), mode='edge')
    t = sum(k[i] * pad[:, i:i + rgb.shape[1]] for i in range(2 * r + 1))
    return sum(k[i] * t[i:i + rgb.shape[0]] for i in range(2 * r + 1))
def write_hdr(path, img, sigma=0.0):
    # 自己写 Radiance RGBE：Blender 的 image.save() 存 HDR 时会套显示变换（实测 0.3 → 0.578），lightmap 会整体偏亮约 2 倍
    w, h = img.size; a = np.empty(w * h * 4, dtype=np.float32); img.pixels.foreach_get(a)
    rgb = blur(np.ascontiguousarray(a.reshape(h, w, 4)[::-1, :, :3]), sigma)   # Blender 自下而上 → 文件自上而下
    m = rgb.max(axis=2); nz = m > 1e-32
    mant, ex = np.frexp(np.where(nz, m, 1.0))
    scale = np.where(nz, mant * 256.0 / np.where(nz, m, 1.0), 0.0)
    out = np.zeros((h, w, 4), np.uint8)
    out[..., :3] = np.clip(rgb * scale[..., None], 0, 255).astype(np.uint8)
    out[..., 3] = np.where(nz, ex + 128, 0).astype(np.uint8)
    with open(path, 'wb') as f:
        f.write(b'#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y %d +X %d\n' % (h, w)); f.write(out.tobytes())

done = []; t0 = time.time()
for o in cands:
    if not ensure_lightmap_uv(o): skipped.append({'name': o.name, 'reason': 'uv slot'}); continue
    side = min(hi, max(lo, pow2(math.sqrt(max(area(o), 1e-4)) * texel)))
    img = bpy.data.images.new('LM_' + o.name, side, side, float_buffer=True, alpha=False)
    img.colorspace_settings.name = 'Linear Rec.709'
    bake_into(o, img, True, True)                        # A：全部漫反射光照
    if mode == 'indirect' and suns:
        a = np.empty(side * side * 4, dtype=np.float32); img.pixels.foreach_get(a)
        saved = [(bg, bg.inputs['Strength'].default_value) for bg in world_bg]
        for bg, _ in saved: bg.inputs['Strength'].default_value = 0.0
        for l in others: l.hide_render = True
        emis = [(n, n.inputs['Emission Strength'].default_value) for m in bpy.data.materials if m.node_tree
                for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED' and n.inputs['Emission Strength'].default_value > 0]
        for n, _ in emis: n.inputs['Emission Strength'].default_value = 0.0   # 自发光（灯带、指示灯）要留在 lightmap 里，B 里关掉
        bake_into(o, img, True, False)                   # B：只有太阳直射
        for bg, s in saved: bg.inputs['Strength'].default_value = s
        for l in others: l.hide_render = False
        for n, v in emis: n.inputs['Emission Strength'].default_value = v
        b = np.empty_like(a); img.pixels.foreach_get(b)
        c = np.maximum(a - b, 0.0); c[3::4] = 1.0; img.pixels.foreach_set(c)
    o.data.uv_layers.active = o.data.uv_layers[0]
    o.data.uv_layers[0].active_render = True
    path = os.path.join(maps, o.name + '.hdr')
    write_hdr(path, img, smooth)
    rel = os.path.basename(maps) + '/' + o.name + '.hdr'
    o['twin_lightmap'] = rel; o['twin_lightmap_intensity'] = round(INTENSITY, 6); o['twin_lightmap_mode'] = mode
    done.append({'name': o.name, 'file': rel, 'size': side, 'uv': 'TEXCOORD_1'})
    print('TWIN_BAKE_OBJ %s %dpx' % (o.name, side))

bpy.ops.wm.save_as_mainfile(filepath=out_blend, copy=True)
manifest = {'schemaVersion': '1.0.0', 'mode': mode, 'intensity': round(INTENSITY, 6), 'uv': 'TEXCOORD_1', 'encoding': 'RGBE (.hdr), linear',
            'realtimeSuns': [s.name for s in suns] if mode == 'indirect' else [], 'samples': samples, 'device': device,
            'seconds': round(time.time() - t0, 1), 'objects': done, 'skipped': skipped}
with open(os.path.join(maps, 'lightmaps.json'), 'w', encoding='utf-8') as f: json.dump(manifest, f, ensure_ascii=False, indent=2)
print('TWIN_BAKE_OK %d objects, %d skipped -> %s ; blend -> %s' % (len(done), len(skipped), maps, out_blend))
```

### A-8 `twin-lighting.mjs`（实时端对齐离线渲染：profile + lightmap，three r187）

```js
// twin-lighting.mjs — 实时端对齐离线渲染：环境光 / 太阳 / 色调 + lightmap（three r187，WebGL2）
// 零侵入：默认不改宿主的 renderer 和 scene.environment；只有 own:true（我们自己的独立页面）才接管。
import * as THREE from 'three';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';

// three 的标准材质里，lightMap 走 irradiance、环境漫反射走 iblIrradiance，两者相加 = 天光算两遍。
// 打补丁：有 lightMap 的材质，用 lightMap 取代环境漫反射（环境的镜面反射保留）。补丁失配时不打，并告警。
const LM_FROM = 'irradiance += lightMapIrradiance;';
const IBL_FROM = 'iblIrradiance += getIBLIrradiance( geometryNormal );';
function patchLightmapChunk() {
  const src = THREE.ShaderChunk.lights_fragment_maps;
  if (!src.includes(LM_FROM) || !src.includes(IBL_FROM)) return null;
  return src.replace(LM_FROM, 'iblIrradiance += lightMapIrradiance;').replace(IBL_FROM, '');
}

export async function applyLightmaps(root, { basePath = '', mode = 'replace-ibl' } = {}) {
  const loader = new HDRLoader(); const patched = mode === 'replace-ibl' ? patchLightmapChunk() : null;
  if (mode === 'replace-ibl' && !patched) console.warn('[twin] three 版本的 lights_fragment_maps 已变，lightmap 补丁未生效，天光会偏亮');
  const users = new Map(); root.traverse(o => { if (o.isMesh) users.set(o.material, (users.get(o.material) || 0) + 1); });
  const undo = [], textures = new Map();
  const jobs = [];
  root.traverse(o => {
    const file = o.userData?.twin_lightmap; if (!o.isMesh || !file) return;
    if (!o.geometry.attributes.uv1) { console.warn('[twin] ' + o.name + ' 缺 TEXCOORD_1，跳过 lightmap'); return; }
    jobs.push((async () => {
      let tex = textures.get(file);
      if (!tex) {
        tex = await loader.loadAsync(basePath + file);
        tex.channel = 1; tex.flipY = false; tex.colorSpace = THREE.LinearSRGBColorSpace;
        tex.generateMipmaps = false; tex.minFilter = THREE.LinearFilter; tex.magFilter = THREE.LinearFilter; tex.needsUpdate = true;
        textures.set(file, tex);
      }
      const orig = o.material; const m = users.get(orig) > 1 ? orig.clone() : orig;
      undo.push([o, orig, m, m.lightMap, m.lightMapIntensity, m.onBeforeCompile, m.customProgramCacheKey]);
      m.lightMap = tex; m.lightMapIntensity = o.userData.twin_lightmap_intensity ?? Math.PI;
      if (patched) {
        m.onBeforeCompile = (sh) => { sh.fragmentShader = sh.fragmentShader.replace('#include <lights_fragment_maps>', patched); };
        m.customProgramCacheKey = () => 'twin-lightmap-v1';
      }
      m.needsUpdate = true; o.material = m;
    })());
  });
  await Promise.all(jobs);
  return {
    count: undo.length,
    dispose() {
      for (const [o, orig, m, lm, li, obc, key] of undo) {
        if (m !== orig) m.dispose(); else { m.lightMap = lm; m.lightMapIntensity = li; m.onBeforeCompile = obc; m.customProgramCacheKey = key; m.needsUpdate = true; }
        o.material = orig;
      }
      textures.forEach(t => t.dispose());
    },
  };
}

// profile = render-profile.json（twin_render.py 产出）；parent = 我们的模型根节点（灯挂在它下面，dispose 一并移除）
export async function applyRenderProfile({ profile, scene, renderer, parent, basePath = '', own = false, shadows = true }) {
  const saved = { toneMapping: renderer.toneMapping, exposure: renderer.toneMappingExposure, env: scene.environment,
                  envI: scene.environmentIntensity, envR: scene.environmentRotation.clone(), bg: scene.background,
                  bgR: scene.backgroundRotation.clone(), bgI: scene.backgroundIntensity };
  const created = [];
  if (own) {
    renderer.toneMapping = THREE[profile.toneMapping] ?? THREE.NeutralToneMapping;
    renderer.toneMappingExposure = profile.toneMappingExposure ?? 1;
    if (profile.environment) {
      const hdr = await new HDRLoader().loadAsync(basePath + profile.environment.file);
      hdr.mapping = THREE.EquirectangularReflectionMapping;
      const pm = new THREE.PMREMGenerator(renderer); const env = pm.fromEquirectangular(hdr).texture; pm.dispose();
      scene.environment = env; scene.environmentIntensity = profile.environment.intensity;
      scene.environmentRotation.set(0, profile.environment.rotationY, 0);
      created.push(env, hdr);
      saved.hdr = hdr;
    }
  }
  const lights = (profile.suns || []).map(s => {
    const L = new THREE.DirectionalLight(new THREE.Color().setRGB(...s.color, THREE.LinearSRGBColorSpace), s.intensity);
    L.name = 'TWIN_' + s.name;
    const d = new THREE.Vector3(...s.direction).normalize();
    L.position.copy(d.clone().multiplyScalar(-60)); L.target.position.set(0, 0, 0);
    if (shadows && s.castShadow) {
      L.castShadow = true; L.shadow.mapSize.set(4096, 4096); L.shadow.bias = -0.0002; L.shadow.normalBias = 0.02;
      L.shadow.radius = Math.max(1, s.angleDeg * 2);
      const c = L.shadow.camera; c.left = c.bottom = -20; c.right = c.top = 20; c.near = 1; c.far = 140;
    }
    parent.add(L, L.target); return L;
  });
  return {
    lights, hdr: saved.hdr ?? null,
    dispose() {
      lights.forEach(L => { L.shadow?.map?.dispose(); L.removeFromParent(); L.target.removeFromParent(); L.dispose(); });
      if (own) {
        renderer.toneMapping = saved.toneMapping; renderer.toneMappingExposure = saved.exposure;
        scene.environment = saved.env; scene.environmentIntensity = saved.envI; scene.environmentRotation.copy(saved.envR);
        scene.background = saved.bg; scene.backgroundRotation.copy(saved.bgR); scene.backgroundIntensity = saved.bgI;
        created.forEach(t => t.dispose());
      }
    },
  };
}

// 机位：把 render-profile 里的 SHOT_* 套到相机上（与 Cycles 出图同一视角，可直接做 FLIP 对比）
export function applyShot(camera, shot) {
  camera.position.set(...shot.position); camera.quaternion.set(...shot.quaternion);
  camera.fov = shot.fov; camera.aspect = shot.aspect; camera.near = shot.near; camera.far = shot.far; camera.updateProjectionMatrix();
}

// 阴影：不透明网格投射+接收；玻璃（transmission）与半透明不投影——Cycles 里光会穿过玻璃，shadow map 不会
export function prepareShadows(root) {
  root.traverse(o => {
    if (!o.isMesh) return;
    const ms = Array.isArray(o.material) ? o.material : [o.material];
    const clear = ms.some(m => (m.transmission ?? 0) > 0 || (m.transparent && m.opacity < 0.9));
    o.castShadow = !clear; o.receiveShadow = true;
  });
}
```

### A-9 `twin_compare.py`（对标实拍：色卡校色 + ΔE2000 + FLIP + HTML 报告）

```python
# 对标实拍验收：现场照片 vs 同机位渲染 → 色卡校色 + 材质点 ΔE2000 + NVIDIA FLIP + 可来回切换的 HTML 报告
# uv run --no-project --python 3.12 --with numpy --with pillow --with flip-evaluator python twin_compare.py \
#     --ref photo.jpg --test render.png --out docs/acceptance/compare \
#     [--chart x1,y1,x2,y2,x3,y3,x4,y4]     照片里 24 色卡色块区的 左上、右上、右下、左下（6 列 × 4 行，深肤色在左上）
#     [--points "x,y;x,y;..."]              要比颜色的材质点（墙面、地坪、设备漆面…），照片与渲染同坐标
#     [--roi x,y,w,h] [--max-flip 0.15] [--max-de 3.0]
# 有色卡时：先用 24 块拟合 3×3 校色矩阵把照片校到标准 sRGB（去掉相机白平衡/曝光偏差），再和渲染比。
# 渲染端请用 --view Standard 出对比图（无胶片曲线，和校色后的照片同一映射）。
# uv run ... python twin_compare.py --selftest      ΔE2000 实现自检（Sharma 2005 测试数据）
import sys, os, json, argparse, base64, io
import numpy as np
from PIL import Image
sys.stdout.reconfigure(encoding='utf-8')

# ColorChecker 24 色厂商 sRGB 参考值（Wikipedia ColorChecker 条目，Manufacturer's sRGB）
CC_SRGB = np.array([[115, 82, 68], [194, 150, 130], [98, 122, 157], [87, 108, 67], [133, 128, 177], [103, 189, 170],
                    [214, 126, 44], [80, 91, 166], [193, 90, 99], [94, 60, 108], [157, 188, 64], [224, 163, 46],
                    [56, 61, 150], [70, 148, 73], [175, 54, 60], [231, 199, 31], [187, 86, 149], [8, 133, 161],
                    [243, 243, 242], [200, 200, 200], [160, 160, 160], [122, 122, 121], [85, 85, 85], [52, 52, 52]], float) / 255

def lin(c): return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def enc(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)
def srgb_to_lab(rgb):
    M = np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750], [0.0193339, 0.1191920, 0.9503041]])
    xyz = lin(rgb) @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > (6 / 29) ** 3, np.cbrt(xyz), xyz / (3 * (6 / 29) ** 2) + 4 / 29)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)

def de2000(l1, l2):
    L1, a1, b1 = l1[..., 0], l1[..., 1], l1[..., 2]; L2, a2, b2 = l2[..., 0], l2[..., 1], l2[..., 2]
    C1, C2 = np.hypot(a1, b1), np.hypot(a2, b2); Cb = (C1 + C2) / 2
    G = 0.5 * (1 - np.sqrt(Cb ** 7 / (Cb ** 7 + 25 ** 7)))
    a1p, a2p = (1 + G) * a1, (1 + G) * a2
    C1p, C2p = np.hypot(a1p, b1), np.hypot(a2p, b2)
    h1p = np.degrees(np.arctan2(b1, a1p)) % 360; h2p = np.degrees(np.arctan2(b2, a2p)) % 360
    dLp = L2 - L1; dCp = C2p - C1p
    dh = h2p - h1p; dh = np.where(C1p * C2p == 0, 0, np.where(dh > 180, dh - 360, np.where(dh < -180, dh + 360, dh)))
    dHp = 2 * np.sqrt(C1p * C2p) * np.sin(np.radians(dh / 2))
    Lbp = (L1 + L2) / 2; Cbp = (C1p + C2p) / 2; hs = h1p + h2p
    hbp = np.where(C1p * C2p == 0, hs, np.where(np.abs(h1p - h2p) <= 180, hs / 2, np.where(hs < 360, (hs + 360) / 2, (hs - 360) / 2)))
    T = 1 - 0.17 * np.cos(np.radians(hbp - 30)) + 0.24 * np.cos(np.radians(2 * hbp)) + 0.32 * np.cos(np.radians(3 * hbp + 6)) - 0.20 * np.cos(np.radians(4 * hbp - 63))
    dth = 30 * np.exp(-((hbp - 275) / 25) ** 2); Rc = 2 * np.sqrt(Cbp ** 7 / (Cbp ** 7 + 25 ** 7))
    Sl = 1 + 0.015 * (Lbp - 50) ** 2 / np.sqrt(20 + (Lbp - 50) ** 2); Sc = 1 + 0.045 * Cbp; Sh = 1 + 0.015 * Cbp * T
    Rt = -np.sin(np.radians(2 * dth)) * Rc
    return np.sqrt((dLp / Sl) ** 2 + (dCp / Sc) ** 2 + (dHp / Sh) ** 2 + Rt * (dCp / Sc) * (dHp / Sh))

def selftest():
    T = [(50, 2.6772, -79.7751, 50, 0, -82.7485, 2.0425), (50, 3.1571, -77.2803, 50, 0, -82.7485, 2.8615),
         (50, 2.8361, -74.0200, 50, 0, -82.7485, 3.4412), (50, -1.3802, -84.2814, 50, 0, -82.7485, 1.0000),
         (50, 0, 0, 50, -1, 2, 2.3669), (50, 2.5, 0, 73, 25, -18, 27.1492), (50, 2.5, 0, 50, 3.1736, 0.5854, 1.0000),
         (60.2574, -34.0099, 36.2677, 60.4626, -34.1751, 39.4387, 1.2644), (22.7233, 20.0904, -46.6940, 23.0331, 14.9730, -42.5619, 2.0373)]
    a = np.array([t[:3] for t in T], float); b = np.array([t[3:6] for t in T], float); want = np.array([t[6] for t in T])
    err = np.abs(de2000(a, b) - want).max()
    print('SELFTEST dE2000 max abs error = %.5f (%s)' % (err, 'PASS' if err < 1e-3 else 'FAIL'))
    return err < 1e-3

def load(p): im = Image.open(p).convert('RGB'); return im, np.asarray(im, dtype=np.float32) / 255.0
def patch(img, c, r):
    H, W = img.shape[:2]; x0, x1 = int(max(0, c[0] - r)), int(min(W, c[0] + r + 1)); y0, y1 = int(max(0, c[1] - r)), int(min(H, c[1] + r + 1))
    return np.median(img[y0:y1, x0:x1].reshape(-1, 3), axis=0)
def chart_patches(img, quad):
    q = np.array(quad, float).reshape(4, 2); r = min(np.linalg.norm(q[1] - q[0]) / 6, np.linalg.norm(q[3] - q[0]) / 4) * 0.3; out = []
    for j in range(4):
        for i in range(6):
            u, v = (i + 0.5) / 6, (j + 0.5) / 4
            top = q[0] + (q[1] - q[0]) * u; bot = q[3] + (q[2] - q[3]) * u; out.append(patch(img, top + (bot - top) * v, r))
    return np.array(out)
def b64(im): buf = io.BytesIO(); im.save(buf, 'PNG'); return 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()

def main():
    ap = argparse.ArgumentParser()
    for k in ('--ref', '--test', '--roi', '--chart', '--points'): ap.add_argument(k)
    ap.add_argument('--out', default='acceptance/compare')
    ap.add_argument('--max-flip', type=float, default=0.15); ap.add_argument('--max-de', type=float, default=3.0)
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    if a.selftest: sys.exit(0 if selftest() else 1)
    import flip_evaluator as flip
    os.makedirs(a.out, exist_ok=True)
    ref_im, ref = load(a.ref); tst_im, tst = load(a.test); notes = []; res = {'ref': a.ref, 'test': a.test}
    if ref.shape != tst.shape:
        ra, ta = ref.shape[1] / ref.shape[0], tst.shape[1] / tst.shape[0]
        if abs(ra - ta) > 0.01: print('COMPARE_FAIL 画幅比例不同（%.3f vs %.3f）：渲染分辨率必须与照片同比例' % (ra, ta)); sys.exit(1)
        tst_im = tst_im.resize(ref_im.size, Image.LANCZOS); tst = np.asarray(tst_im, dtype=np.float32) / 255.0
        notes.append('渲染图已缩放到照片尺寸 %dx%d' % ref_im.size)
    ok = True
    if a.chart:
        meas = chart_patches(ref, [float(v) for v in a.chart.split(',')])
        res['chartDeRaw'] = round(float(de2000(srgb_to_lab(meas), srgb_to_lab(CC_SRGB)).mean()), 3)
        A = np.hstack([lin(meas), np.ones((24, 1))]); M, *_ = np.linalg.lstsq(A, lin(CC_SRGB), rcond=None)   # 线性光下 3×3 + 偏移
        ref = enc(np.hstack([lin(ref.reshape(-1, 3)), np.ones((ref.shape[0] * ref.shape[1], 1))]) @ M).reshape(ref.shape).astype(np.float32)
        ref_im = Image.fromarray((ref * 255 + 0.5).astype(np.uint8))
        corr = chart_patches(ref, [float(v) for v in a.chart.split(',')])
        res['chartDeCalibrated'] = round(float(de2000(srgb_to_lab(corr), srgb_to_lab(CC_SRGB)).mean()), 3)
        if res['chartDeCalibrated'] > 3: notes.append('校色后色卡仍有 ΔE %.1f：照片过曝/欠曝、反光或色卡坐标不准，结论不可靠' % res['chartDeCalibrated'])
    else:
        notes.append('未提供色卡：照片未校色，颜色结论受相机白平衡/曝光影响')
    if a.points:
        pts = [tuple(float(v) for v in p.split(',')) for p in a.points.split(';') if p.strip()]
        pr = np.array([patch(ref, p, 6) for p in pts]); pt = np.array([patch(tst, p, 6) for p in pts])
        de = de2000(srgb_to_lab(pr), srgb_to_lab(pt))
        res.update({'pointDe': [round(float(v), 2) for v in de], 'pointDeMean': round(float(de.mean()), 3), 'maxDe': a.max_de})
        ok = ok and float(de.mean()) <= a.max_de
    else:
        notes.append('未提供材质点：没有做颜色（ΔE2000）验收')
    x, y, w, h = (int(v) for v in a.roi.split(',')) if a.roi else (0, 0, ref.shape[1], ref.shape[0])
    R = np.ascontiguousarray(ref[y:y + h, x:x + w]); Tt = np.ascontiguousarray(tst[y:y + h, x:x + w])
    emap = np.squeeze(flip.evaluate(R, Tt, 'LDR', applyMagma=False)[0])
    heat = flip.evaluate(R, Tt, 'LDR', applyMagma=True)[0]
    Image.fromarray((np.clip(heat, 0, 1) * 255).astype(np.uint8)).save(os.path.join(a.out, 'flip_heatmap.png'))
    res.update({'roi': [x, y, w, h], 'flipMean': round(float(emap.mean()), 4), 'flipP95': round(float(np.percentile(emap, 95)), 4), 'maxFlip': a.max_flip})
    ok = ok and res['flipMean'] <= a.max_flip
    res['pass'] = bool(ok); res['notes'] = notes
    json.dump(res, open(os.path.join(a.out, 'compare.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    crop = lambda im: im.crop((x, y, x + w, y + h))
    rows = ''.join('<tr><td>点 %d</td><td>ΔE %.2f</td></tr>' % (i + 1, v) for i, v in enumerate(res.get('pointDe', [])))
    html = f'''<!doctype html><html lang="zh"><meta charset="utf-8"><title>对标实拍报告</title>
<style>body{{font:14px system-ui;margin:16px;background:#111;color:#eee}}img{{max-width:100%;display:block}}.f{{position:relative;cursor:pointer}}
.f img+img{{position:absolute;top:0;left:0;opacity:0}}.f.on img+img{{opacity:1}}td{{padding:2px 10px}}.ok{{color:#4c4}}.ng{{color:#f55}}</style>
<h2>对标实拍：<span class="{'ok' if ok else 'ng'}">{'通过' if ok else '未通过'}</span></h2>
<p>FLIP 均值 {res['flipMean']}（阈值 ≤ {a.max_flip}），95 分位 {res['flipP95']}；材质点 ΔE2000 均值 {res.get('pointDeMean', '—')}（阈值 ≤ {a.max_de}）；
色卡 ΔE 校色前 {res.get('chartDeRaw', '—')} → 校色后 {res.get('chartDeCalibrated', '—')}</p>
<p>{'；'.join(notes)}</p><p>点击图片在 照片（已校色）/ 渲染 之间切换——FLIP 衡量的正是来回切换时人眼看到的差异</p>
<div class="f" onclick="this.classList.toggle('on')"><img src="{b64(crop(ref_im))}"><img src="{b64(crop(tst_im))}"></div>
<h3>FLIP 误差图（越亮差异越大）</h3><img src="flip_heatmap.png"><table>{rows}</table></html>'''
    open(os.path.join(a.out, 'report.html'), 'w', encoding='utf-8').write(html)
    print('COMPARE ' + json.dumps(res, ensure_ascii=False))
    print('COMPARE_PASS' if ok else 'COMPARE_FAIL'); sys.exit(0 if ok else 1)

if __name__ == '__main__':
    main()
```

### A-10 `fetch_hdri.mjs`（Poly Haven HDRI 下载 + MD5 校验 + 署名）

```js
// node fetch_hdri.mjs --list [关键词]                       列出 Poly Haven HDRI（按下载量排序）
// node fetch_hdri.mjs <id> [--res 2k] [--format hdr|exr] [--out assets/hdri]
// Poly Haven：资产 CC0；API 2026-07-18 起免费可商用，但必须带 User-Agent，且在线使用要向用户注明来源。
import { createHash } from 'node:crypto';
import { mkdirSync, writeFileSync, existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

process.on('uncaughtException', (e) => { console.error('HDRI_FAIL ' + e.message); process.exit(1); });
const UA = { 'User-Agent': 'twin-skill-hdri/2.1' };
const API = 'https://api.polyhaven.com';
const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const get = async (u) => { const r = await fetch(u, { headers: UA }); if (!r.ok) throw new Error(r.status + ' ' + u); return r; };

if (!args.length || args[0] === '--list') {
  const q = (args[1] || '').toLowerCase();
  const all = await (await get(API + '/assets?type=hdris')).json();
  const rows = Object.entries(all)
    .filter(([id, a]) => !q || (id + ' ' + a.name + ' ' + (a.tags || []).join(' ') + ' ' + JSON.stringify(a.attributes || {})).toLowerCase().includes(q))
    .sort((x, y) => (y[1].download_count || 0) - (x[1].download_count || 0)).slice(0, 25);
  for (const [id, a] of rows) console.log(id.padEnd(32), (a.attributes?.environment || '').padEnd(8), (a.attributes?.time_of_day || '').padEnd(10), a.name);
  console.log(rows.length + ' shown');
  process.exit(0);
}

const id = args[0], res = opt('--res', '2k'), fmt = opt('--format', 'hdr'), out = opt('--out', 'assets/hdri');
const files = await (await get(API + '/files/' + encodeURIComponent(id))).json();
const f = files?.hdri?.[res]?.[fmt];
if (!f) { console.error('无此分辨率/格式：' + res + '/' + fmt + '，可选：' + Object.keys(files?.hdri || {}).join(',')); process.exit(1); }
mkdirSync(out, { recursive: true });
const dest = join(out, id + '_' + res + '.' + fmt);
const md5 = (b) => createHash('md5').update(b).digest('hex');
if (existsSync(dest) && md5(readFileSync(dest)) === f.md5) console.log('已存在且校验通过：' + dest);
else {
  const buf = Buffer.from(await (await get(f.url)).arrayBuffer());
  if (md5(buf) !== f.md5) { console.error('MD5 不符，已丢弃：' + f.url); process.exit(1); }
  writeFileSync(dest, buf);
}
const info = await (await get(API + '/info/' + encodeURIComponent(id))).json();
const credit = { id, name: info.name, file: dest, res, format: fmt, md5: f.md5, bytes: f.size,
  license: 'CC0-1.0', source: 'https://polyhaven.com/a/' + id, authors: info.authors,
  coords: info.coords ?? null, whitebalance: info.whitebalance ?? null, evs_cap: info.evs_cap ?? null,
  attribution: 'HDRI: ' + info.name + ' by ' + Object.keys(info.authors || {}).join(', ') + ' — Poly Haven (CC0)' };
writeFileSync(dest + '.json', JSON.stringify(credit, null, 2));
console.log('HDRI_OK ' + dest + ' (' + (f.size / 1048576).toFixed(1) + ' MB) ' + credit.attribution);
```

### A-11 `pbr_lookup.mjs`（physicallybased.info 实测材质 / 灯具 / 相机查询）

```js
// node pbr_lookup.mjs <关键词...> [--kind materials|lightsources|cameras] [--json out.json]
// 数据源：physicallybased.info v2（CC0，每条带出处）。颜色取 srgb-linear，直接填 Principled BSDF（线性值），
// 同时给出 sRGB 十六进制，便于和现场照片目测比对。
process.on('uncaughtException', (e) => { console.error('PBR_FAIL ' + e.message); process.exit(1); });
import { writeFileSync } from 'node:fs';
const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf(k); if (i < 0) return d; const v = args[i + 1]; args.splice(i, 2); return v; };
const kind = opt('--kind', 'materials'), jsonOut = opt('--json', null);
const q = args.join(' ').toLowerCase();
const r = await fetch('https://api.physicallybased.info/v2/' + kind, { headers: { 'User-Agent': 'twin-skill-pbr/2.1' } });
if (!r.ok) throw new Error(r.status + ' ' + kind);
const data = (await r.json()).data;
const lin = (arr) => (arr || []).find(c => c.colorSpace === 'srgb-linear')?.color;
const toHex = (c) => '#' + c.map(v => { v = Math.min(1, Math.max(0, v)); v = v <= 0.0031308 ? 12.92 * v : 1.055 * Math.pow(v, 1 / 2.4) - 0.055; return Math.round(v * 255).toString(16).padStart(2, '0'); }).join('').toUpperCase();
const hay = (o) => JSON.stringify([o.name, o.make, o.model, o.category, o.group, o.tags]).toLowerCase();
const hits = data.filter(o => !q || q.split(/\s+/).every(w => hay(o).includes(w)));
const rows = hits.map(o => {
  if (kind === 'materials') {
    const c = lin(o.color);
    return { name: o.name, category: (o.category || []).join('/'), linear: c, srgbHex: c ? toHex(c) : null,
      metalness: o.metalness, roughness: o.roughness, ior: o.ior ?? null, transmission: o.transmission ?? null,
      thinWalled: o.thinWalled ?? null, sources: (o.references || o.sources || []).slice(0, 2).map(s => s.url || s) };
  }
  if (kind === 'lightsources') return { name: o.name, type: o.type, unit: o.unit, category: o.category,
    variants: (o.variants || []).map(v => ({ format: v.format, intensity: v.intensity, temperature: v.temperature, angle: v.angle, linear: lin(v.color) })) };
  return { make: o.make, model: o.model, sensors: (o.sensorSize || []).map(s => ({ format: s.format, sizeMM: s.size, focalMM: s.focalLength })) };
});
if (kind === 'materials') {
  console.log('名称'.padEnd(26) + '线性RGB(填Blender)'.padEnd(26) + 'sRGB'.padEnd(9) + 'Met  Rough  IOR');
  for (const x of rows) console.log(String(x.name).padEnd(26) + (x.linear ? x.linear.map(v => v.toFixed(3)).join(',') : '-').padEnd(26) +
    String(x.srgbHex).padEnd(9) + String(x.metalness ?? '-').padEnd(5) + String(x.roughness ?? '-').padEnd(7) + (Array.isArray(x.ior) ? x.ior[0] : x.ior ?? '-'));
} else console.log(JSON.stringify(rows, null, 1).slice(0, 4000));
console.log(rows.length + ' 条，来源 physicallybased.info（CC0）');
if (jsonOut) writeFileSync(jsonOut, JSON.stringify(rows, null, 2));
```

---

## 附录 B：已验证事实（2026-12 抓取/实测）

| 项 | 事实 | 来源 |
|---|---|---|
| blenderwright | 3.1.1；279 工具 / 32 模块；`uvx blenderwright`；端口 9876；只支持 Blender 5.2 LTS 起，5.1 及更早不支持；全量 schema ≈48k tokens | GitHub README / PyPI / addon manifest |
| mcp-for-blender | 2.5.0；`uvx mcp-for-blender`、`install-addon`；Poly Haven 免 key；与 blenderwright 同占 9876 | GitHub / PyPI |
| mcp-three | 0.1.4（basementstudio）；仅两个工具 `gltfjsx`、`get-model-structure`；只吃本地文件路径 | npm registry / GitHub README |
| @playwright/mcp | 0.0.86；`npx -y @playwright/mcp@latest` | npm registry |
| glTF-Transform | CLI 4.5.1；`prune` 默认删空叶子节点；`instance` 默认 min=5 且会合并同名节点；`optimize` 默认 flatten/join/palette 全开 | 本地 4.5.1 实装 + 实测 |
| Blender 导出 | `export_extras` / `export_yup` / `export_apply` / `export_gpu_instances` 等参数名与语义 | Blender 5.2 Python API |
| AO 导出 | 需要名为 `glTF Material Output` 的节点组及其 `Occlusion` 输入；AO 存 R 通道 | Blender 5.2 手册 |
| 锚点轴向 | 空物体局部 −Z 经导出后仍是 −Z（实测三组旋转） | Blender 5.2 实测 |
| three.js | r187；`PCFSoftShadowMap` 已移除，回退 `PCFShadowMap` | three r187 源码 |
| postprocessing | 6.39.6；peer three `>=0.168 <0.188`；用后处理时 renderer 必须 `NoToneMapping` + `HalfFloatType`，末尾加 `ToneMappingEffect` | 包 README / typings |
| MediaMTX | 1.22.1；8554/8888/8889/8890/9997；`api:false` 默认；WebRTC UDP 8189 | 官方仓库 + mediamtx.yml |
| IfcConvert | 支持 `.glb`；`--center-model` 处理大地坐标；`--use-element-names` **只对 OBJ/DAE/STP/SVG 生效** | IfcOpenShell 文档 |
| cascadio | 0.1.1；STEP → GLB（OpenCASCADE） | PyPI |
| DSH 配置 | `$DSH_HOME`（默认 `~/.dsh`）；patch 为顶层数组 + `- insert:`；stdio 剔除 KEY/PASSWORD/SECRET/TOKEN 与 `DSH_*`；`toolLoading: on-demand` | DSH 官方 mcp-client / skill 文档 |
| DSH 技能目录 | `<项目>/.dsh/skills`、`<项目>/.agents/skills`、`~/.dsh/skills`、`~/.agents/skills`；`<name>/SKILL.md` 或 `<name>.md`，name 必须 kebab-case | DSH skill-filesystem README |
| Blender 5.2 渲染 API | `image_settings.media_type` = IMAGE / MULTI_LAYER_IMAGE / VIDEO；FFmpeg H264 可用；`render.use_texture_cache` / `use_auto_generate_texture_cache`；View Transform 有 AgX、Khronos PBR Neutral、ACES 2.0、ACES 1.3；Look `AgX - Base Contrast` 等；`bpy.data.colorspace.working_space`；Principled 新输入 `Thin Wall`；天空类型含 `MULTIPLE_SCATTERING` | Blender 5.2.1 实机探测 + 5.0/5.2 官方发行说明 |
| Cycles 设备 | Windows 可选 OPTIX / CUDA / HIP / ONEAPI（METAL 仅 macOS）；5.2 OptiX 要求 NVIDIA 驱动 ≥ 575；AMD RDNA2 的 OIDN 不再走 GPU；5.1 起 AMD 默认 HIP RT | 实机探测 + 5.1/5.2 发行说明 |
| 烘焙单位 | DIFFUSE 烘焙（不含颜色）= 辐照度 / π（太阳 2 W/m² 实测 0.6366） | Blender 5.2.1 实测 |
| HDR 存盘 | `image.save()` 存 Radiance HDR 会套显示变换（0.3 → 0.578）；lightmap 必须自己写 RGBE | Blender 5.2.1 实测 |
| three lightmap | r187 标准材质：lightMap 进 `irradiance`，环境漫反射进 `iblIrradiance`，两者相加 → 天光重复；`lightMap` 用 `uv1`（TEXCOORD_1） | three r187 着色器源码 |
| 环境旋转 | Blender 世界绕 Z 转 θ ⇔ three `scene.environmentRotation.y = −θ`；太阳 Strength = `DirectionalLight.intensity` | 同机位对照实验（天空/日照区像素一致，符号反转则不一致） |
| 实时 vs 离线 | 光栅 + lightmap 对 Cycles：FLIP 0.107；WebGPU 路径追踪 512 spp：FLIP 0.049，1280×720 用时 82 s（Radeon 680M 集显） | 本技能样例场景实测 |
| three-gpu-pathtracer | 0.0.30；仅 WebGPU（`three-gpu-pathtracer/webgpu` 的 `WebGPUPathTracer`）；peer three ≥ 0.187、three-mesh-bvh ≥ 0.10；含 OIDN 降噪接口（需另给 oidn-webgpu） | npm + 包源码 |
| three r187 新能力 | `GaussianSplat` + `SPZLoader`/`SPLATLoader`、`LightMapper`、`LightProbeGrid`、VXGI、SSGI、TRAA、SSR 降噪（WebGPU 示例）；GLTFLoader 支持 KHR_materials 全系 + diffuse_roughness，**不支持 KHR_gaussian_splatting** | three r187 examples/files.json + GLTFLoader 源码 |
| Blender glTF 导出 | 支持 transmission/ior/volume/specular/clearcoat/sheen/anisotropy/iridescence/dispersion/emissive_strength/variants；不导出 KTX2；第 2 套 UV 导出为 TEXCOORD_1（实测） | Blender 5.2 手册 + 实测 |
| physicallybased.info | v2 接口：材质 122 / 灯具 25 / 相机 125；CC0；颜色同时给 srgb-linear 与 acescg；每条带文献 | api.physicallybased.info/v2 |
| Poly Haven | 1001 张 HDRI；资产 CC0；API 自 2026-07-18 起免费可商用，须带 User-Agent，在线使用须注明来源 | polyhaven.com/our-api + API 实调 |
| NVIDIA FLIP | `pip install flip-evaluator`（Python ≥ 3.10），LDR/HDR 两种 | NVlabs/flip、PyPI |
| ColorChecker | 24 色厂商 sRGB 值（如深肤色 #735244、白 #f3f3f3） | Wikipedia ColorChecker 条目 |
| 相机匹配扩展 | Fit the Camera 1.1.1、Perspective Match 1.0.1（均要求 5.2 LTS+）；Sun Position 4.4.0（4.2+） | extensions.blender.org |
| RealityScan | 2.2（2026-06）；Windows；年收入 < 100 万美元免费且不限功能 | CG Channel / RealityScan 官方说明 |
| KHR_gaussian_splatting | 2026-09-03 批准；Cesium、Babylon.js、PlayCanvas 已支持；SPZ 压缩扩展未批准 | Khronos glTF 仓库 / radiancefields.com |
| Spark | @sparkjsdev/spark 2.4.0；PLY/SPZ/SPLAT/KSPLAT/SOG；peer three ≥ 0.180 | npm + README |
| 测速估时 | 估算为上限：实测耗时 = 估算的约 70%–92%（3 组） | 本技能样例场景实测 |

---

## 附录 C：勘误（v1 的问题 → v2 的处理）

| v1 写法 | 问题 | v2 |
|---|---|---|
| `gltf-transform prune`（无参数） | 默认 `keepLeaves=false`，**删掉全部 CAM/SEN/POI 空节点**（已实测复现） | 必须 `--keep-leaves true`，或改用脚本的 `prune({keepLeaves:true})` |
| 全包 `gltf-transform instance` | 同网格节点被合成 1 个 instanced 节点，名字全丢，`__ROT_*` 失效（已实测） | 从管线移除；改用运行时 `InstancedMesh` |
| `winget install Blender`（不锁版本） | 现在装到 5.3.0，blenderwright 只在 5.2 测过 | 锁定 `--version 5.2.3` |
| `$blender.Source ?? $blender.FullName` | `??` 在 Windows PowerShell 5.1 是语法错误，整段脚本失败 | 改为版本无关写法 |
| `PCFSoftShadowMap` | r187 已移除，会告警并回退 | 改 `PCFShadowMap` + `shadow.radius` |
| renderer 开 ACES + 又上 Bloom | 高光先被压到 0–1，`luminanceThreshold>1` 永不触发 | 有后处理时 `NoToneMapping` + `HalfFloatType` + 末尾 `ToneMappingEffect` |
| "WebP 降低显存" | WebP 只省传输，显存反而 4–8× | 省显存用 KTX2 |
| "弱网回落 WS-FLV" | MediaMTX 不提供 WS-FLV | 回落 HLS；要 FLV 用 ZLMediaKit |
| `Alt+D` 自动 GPU instancing | 导出默认 `export_gpu_instances=False`，且该扩展只作用于同一 Empty 的子物体 | 关联复制 + 运行时合批 |
| 只交一个 GLB | 客户用 UE/Unity/Cesium 时 Draco/WebP 读不了 | 额外交 `scene.compat.glb` |
| 技能名与文件名不一致 | `xxx SKILL.md.md` 不会被任何平台识别 | 落成 `<kebab-case>/SKILL.md` |

**渲染篇的修正（均已实测）**

| 常见错误写法 | 问题 | 正确做法 |
|---|---|---|
| 门禁前缀不含灯与相机 | 场景里只要有一盏灯或一台渲染相机，门禁就报"命名不合规"，根本导不出 | 前缀加入 `LGT_`、`SHOT_`（导出时本来就不带灯和相机） |
| "预览图单独渲染"一句带过 | 没有渲染流程、没有硬件判断，效果全凭运气 | 新增阶段 R：硬件向导 → 测速 → 方案卡 → 渲染 / 最大努力 |
| 实时端手调灯光去"像"效果图 | 两端灯光、曝光、机位各调各的，永远对不齐 | `render-profile.json` 一份配置两端共用，换算关系已实测 |
| 直接 `image.save()` 存 lightmap | 存盘时被套显示变换，lightmap 亮约 2 倍 | 自己写 Radiance RGBE |
| three 里同时开 lightMap 和环境光 | 天光算两遍，阴影发白 | 材质补丁：lightMap 取代环境漫反射 |
| 把渲染图说成"与实拍一致" | 没有对标数据就是空话 | 只有 R4 报告通过才能这么说 |
| 用 `Win32_VideoController.AdapterRAM` 读显存 | 32 位字段，封顶 4 GB：16 GB 显卡会被当成 4 GB，硬件向导整个判错 | 读注册表 `HardwareInformation.qwMemorySize`（64 位），NVIDIA 再用 nvidia-smi 复核 |
| 浏览器路径追踪照 WebGL 老写法 | three-gpu-pathtracer 0.0.30 只剩 WebGPU 版，老 API 直接报错 | `three-gpu-pathtracer/webgpu` 的 `WebGPUPathTracer` + `WebGPURenderer`，不支持 WebGPU 时回落光栅 |
