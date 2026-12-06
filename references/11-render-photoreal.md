# 照片级渲染与真实感还原

> 只有渲染档位选了 R2–R5 时才需要读本篇；只做 R1（实时标准）的项目整篇跳过。
> 章节编号为 R.0–R.8，与 `10-general-delivery.md` 的引用对得上。

---

## R. 阶段 R：照片级渲染与真实感还原（按向导 Q5 执行）

模型立住之后，下一步是"看起来和照片一样"。Q5 只选了 R1（默认）的项目，本章只用 R.3 的 `--preset preview` 出预览图，其余整章跳过、不装任何东西；选了 R2–R5 才按下文执行。

### R.0 先把话说清楚：什么情况下能说"和照片一样"

| 档位 | 产出 | 能承诺的话 | 本技能里的验证证据（2026-12 实测） |
|---|---|---|---|
| R1 实时标准 | 第 7 章的网页实时画面 | "流畅、干净" | — |
| R2 实时高写实 | 网页实时 + 烘焙光照 + 与离线同一套灯光/机位 | "接近离线渲染" | 同机位对比 Cycles：FLIP 0.107（光栅 + lightmap） |
| R2+ 静止即照片级 | 相机停下后浏览器内路径追踪收敛 | "静止画面与离线渲染一致" | WebGPU 路径追踪 512 spp：FLIP 0.049，墙面/地面/天空像素与 Cycles 差 ≤1/255 |
| R3 离线照片级 | Cycles 静帧 / 360 全景 / 漫游视频 | "照片级效果图" | 估时为上限：实际耗时 = 估算的约 70%–92% |
| R4 对标实拍 | 与现场照片同机位逐张比对，出报告 | **唯一可以说"精准还原"的档位** | 校色管线：偏色照片色卡 ΔE 5.29 → 0.21（合成数据自检） |
| R5 实景扫描融合 | 照片/激光重建的实景 + 建模设备叠加 | "背景就是现场本身" | 依赖外部重建工具，按 R.6 验收 |

**铁律**：没有 R4 报告（`docs/acceptance/compare/report.html`），交付物里不许出现"精准还原""与实拍一致"字样；R3 只能叫"照片级效果图"。
**物理限制**：网页实时光栅化永远追不上路径追踪——金属上映出的地面、玻璃后面的折射、多次反弹的色溢都会弱一些（上表 0.107 的差距主要来自这里）。要"静止时一样"就走 R2+ 路径追踪，不要靠吹。

### R.1 渲染前硬件向导（强制，先测再渲）

任何离线渲染（R3/R4）、烘焙（R2）之前，必须按顺序走完下面三步。**符合就直接渲；不符合就明说能做到哪一档，再按"最大努力"出图。**

**第 1 步：硬件体检（只读，10 秒）**——附录 A-5 存为 `twin-render-check.ps1`：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\twin-render-check.ps1 -Project .
```

它读显卡型号与**真实显存**（注册表 64 位值；`Win32_VideoController.AdapterRAM` 封顶 4 GB，大显存卡会误报）、NVIDIA 驱动版本、内存、CPU、磁盘余量，并**真的启动一次 Blender 5.2 探测 Cycles 能用哪个后端**（OptiX / CUDA / HIP / oneAPI / Metal / 只有 CPU）——装了显卡不等于 Cycles 能用，驱动或运行库不对就只剩 CPU。结果写入 `render-hardware.json` 并给出档位：

| 档位 | 判定条件 | 能做到 |
|---|---|---|
| **A 完全满足** | Cycles 可用 GPU 后端 + 显存 ≥ 12 GB + 内存 ≥ 32 GB | hero 档 4K 静帧、8K 全景、整段漫游动画、大场景烘焙 |
| **B 基本满足** | Cycles 可用 GPU 后端，但显存 < 12 GB 或内存 < 32 GB | standard 档随便出；hero/4K/动画由第 2 步实测决定；大场景开 5.2 Texture Cache |
| **C 仅 CPU** | 没有可用 GPU 后端（集显、驱动过旧、缺 HIP 运行库） | 静帧能出，时间以第 2 步为准；动画通常不现实；可改走浏览器 WebGPU 路径追踪（R.4.3） |
| **D 不具备** | 没有 Blender 5.2，或内存 < 8 GB，或磁盘 < 5 GB | 不做离线渲染；交付 R2 实时截图，并说明原因 |

附加提示（脚本会自动给出）：NVIDIA 驱动 < 575 时 Blender 5.2 的 OptiX 不可用；AMD RDNA2 在 5.2 里 OIDN 降噪只能走 CPU（画质相同、慢一些）；磁盘 < 50 GB 时不建议出动画和多层 EXR。

> 例：16 GB 显存的 NVIDIA 专业卡工作站，若驱动 ≥ 575、内存 ≥ 32 GB，判 **A 档**；内存只有 16 GB 则判 B 档（显存够、内存是瓶颈）。最终以脚本实测为准，不按型号猜。

**第 2 步：用真实场景测速（30 秒–3 分钟）**——同一个 `.blend`、同一台机器、每个机位实测：

```powershell
& $blender -b scene.blend --python-exit-code 1 --python .\twin_render.py -- --out renders --benchmark --hardware render-hardware.json --budget-min 20
```

脚本对每个 `SHOT_*` 机位做：内核预热 → 两档分辨率 × 多档采样实测吞吐 → 单独测降噪开销 → 读 Cycles 峰值内存，估出"每个档位 × 每个分辨率"要多久、放不放得进显存（GPU 取显存 85%，CPU 取内存 70%），写 `render-capability.json` 并打印：

```
—— 机位 SHOT_MAIN（场景约 82 MB，CPU）
   1280x720   standard 约 4.5 分钟     需   138 MB   可以
   1920x1080  hero     约 39.9 分钟    需   209 MB   超出时间预算
   3840x2160  standard 约 40.4 分钟    需   588 MB   超出时间预算
```

估算是**上限**（正式渲染开自适应采样会更快，另含 15% 余量）。本机三次实测：估 4.5 分钟实际 3.1 分钟、估 40 秒实际 30.6 秒、估 3.6 分钟实际 3.3 分钟。

**第 3 步：出"渲染方案卡"，然后渲染**

```
硬件：A 档（RTX xxxx 16 GB / OptiX / 64 GB 内存）        预算：每张 ≤ 20 分钟
SHOT_MAIN   3840x2160 hero     预计 ≤ 6 分钟     ✓
SHOT_PANO   8192x4096 standard 预计 ≤ 14 分钟    ✓
SHOT_FLY    1920x1080 standard 300 帧，预计 ≤ 2.5 小时   ✓（夜间跑）
结论：全部满足，按上表出图
```

动画的估时 = 单帧估时 × 帧数（测速按单帧做）；超过一晚的动画，方案卡里要单独标出。

- **A 档 / 全部"可以"**：方案卡给出后直接渲染（`--preset hero` 或按表指定 `--res`）。
- **B/C 档或有"超出"**：方案卡逐项写明"能到哪一档、要多久、差在哪（显存/内存/时间）"，然后用最大努力模式自动挑**每个机位在预算内能达到的最高档**：

```powershell
& $blender -b scene.blend --python-exit-code 1 --python .\twin_render.py -- --out renders --best-effort --budget-min 20 --hardware render-hardware.json
```

  挑选顺序：先在 hero/standard 里按分辨率从高到低，都不行才退到 preview（preview 只作兜底，不当成品交付）。连最低档都超预算时仍按最低档出图，并打印 `TWIN_RENDER WARNING … 按最低档出图`——**不静默降级、不假装完成**。
- **D 档**：不渲染，改交 R2 实时截图，方案卡写明缺什么、补上后能到哪一档。

macOS / Linux：没有 PowerShell 体检脚本时，用 `blender -b --python twin_render.py -- --probe` 查后端，`--benchmark` 照常可用（不给 `--hardware` 时只按时间判断，不判断显存）。

### R.2 真实感五要素（每条都可检查）

**① 尺度与微细节**
- 米制、真实尺寸（第 4 章）；所有硬边倒角（4.4）。
- "太干净"是 CG 第一破绽：墙脚积灰、设备边缘磨损、地坪轮迹、金属指纹/划痕，至少用粗糙度贴图体现；同一材质整面纯色 = 塑料感。

**② 材质：用实测值，不凭感觉**
- 反射率 / IOR / 金属颜色查 physicallybased.info（CC0，每条带文献出处，v2 接口 122 种材质）：附录 A-11 `pbr_lookup.mjs`。

```powershell
node .\pbr_lookup.mjs concrete            # 线性 RGB 直接填 Principled BSDF 的 Base Color（Blender 里颜色是线性值）
node .\pbr_lookup.mjs glass
node .\pbr_lookup.mjs sony --kind cameras # 相机传感器尺寸/焦距（对机位用）
node .\pbr_lookup.mjs --kind lightsources # 灯具流明/色温/光束角
```

- 实测库给的是"材料本身"；**粗糙度取决于表面处理**（拉丝、喷砂、磨损），按现场照片定，不要照抄库里的 0。
- 第 4.4 节的材质表是起点；有实测值时以实测值为准，并把出处写进 `docs/spec.md`。
- 窗玻璃、薄膜、纸张：Principled BSDF 勾 **Thin Wall**（Blender 5.2 新增）。导出 glTF 时，"有透射、无体积"在规范里本来就是薄壁，两端一致。
- glTF 能带走的材质能力（Blender 5.2 导出器实测支持）：transmission、ior、volume、specular、clearcoat、sheen、anisotropy、iridescence、dispersion、emissive_strength、variants；three r187 的 GLTFLoader 全部能读，另支持 diffuse_roughness。**KTX2 (basisu) Blender 不导出**，交给 6.5 节的 gltf-transform。

**③ 光：一张 HDRI 两端共用**
- 没有现场数据时用 Poly Haven HDRI（1001 张，CC0；API 自 2026-07-18 起免费可商用，**必须带 User-Agent，在线产品要向用户注明来源**）：附录 A-10 `fetch_hdri.mjs`，自动校验 MD5，并写出署名文件 `*.hdr.json`。

```powershell
node .\fetch_hdri.mjs --list industrial
node .\fetch_hdri.mjs kloofendal_48d_partly_cloudy_puresky --res 2k --format hdr --out assets/hdri
```

- 真实场地：Blender 扩展 **Sun Position**（4.4.0，按经纬度+时刻算太阳）+ 天空纹理 **Multiple Scattering**（5.0 新增，比旧的单次散射准）；或现场用全景相机包围曝光拍 HDRI。
- Blender 里的灯与相机命名：`LGT_<用途>`、`SHOT_<用途>`（门禁接受这两个前缀，导出时不进 GLB）。**`LGT_` 太阳 = 实时光**：运行端会按 `render-profile.json` 重建它（方向、强度、颜色、阴影）；其余 `LGT_` 灯（点/面/聚光）只烘焙。
- 太阳别用色温：实时端只拿得到 RGB 颜色（脚本会告警）。室内灯具强度按灯具资料的流明换算，查 `--kind lightsources`。

**④ 相机：和真机一样**
- 焦距、传感器尺寸取照片 EXIF 或 `pbr_lookup --kind cameras`；画幅比例与照片一致。
- 对标实拍时用 Blender 扩展 **Fit the Camera**（1.1.1）或 **Perspective Match**（1.0.1），按灭点/已知矩形反求机位（两者都要求 Blender 5.2 LTS+，是 fSpy 的原生替代）。
- 机位放 `SHOT_*` 相机；需要 360 全景时相机类型设 Panoramic / Equirectangular，脚本自动出 2:1。

**⑤ 色彩管理：选对映射，锁死工作空间**

| 用途 | Blender View Transform | three 对应 | 说明 |
|---|---|---|---|
| 效果图（照片观感） | AgX（默认） | `AgXToneMapping` | 近似，不完全相同 |
| 材质色准 / 与实时端一致 | **Khronos PBR Neutral** | `NeutralToneMapping` | 两端同一公式，实测天空像素差 ≤ 1/255 |
| 对标实拍 | **Standard** | `NoToneMapping` | 无胶片曲线，与校色后的照片同一映射 |
| 影视/ACES 流程 | ACES 2.0 / ACES 1.3 | `ACESFilmicToneMapping` | 近似 |
| HDR 视频 | 显示设备选 Rec.2100-PQ/HLG | — | 5.0 起支持，需 HDR 显示器核对 |

- **工作色彩空间必须保持 Linear Rec.709**（5.0 起可改 ACEScg / Rec.2020）。glTF 按线性 sRGB 定义颜色，改了工作空间，导出的 GLB 颜色就偏；脚本检测到会告警。
- 曝光：Blender 的 Exposure（档）↔ three `toneMappingExposure = 2^档`，脚本自动换算。

### R.3 R3 离线照片级渲染（Cycles）

附录 A-6 存为 `twin_render.py`。**只读源 `.blend`，从不保存。**

```powershell
& $blender -b scene.blend --python-exit-code 1 --python .\twin_render.py -- --out renders --preset hero --view "AgX"
& $blender -b scene.blend --python-exit-code 1 --python .\twin_render.py -- --out renders --shots SHOT_PANO --res 8192x4096
& $blender -b scene.blend --python-exit-code 1 --python .\twin_render.py -- --out renders --shots SHOT_FLY --anim --preset standard
```

| 预设 | 采样上限 | 自适应噪点阈值 | 用途 |
|---|---|---|---|
| preview | 64 | 0.10（分辨率 50%） | 构图、灯光预览，不交付 |
| standard | 512 | 0.02 | 常规效果图、动画帧 |
| hero | 2048 | 0.005（CPU 上自动开路径引导） | 主视觉、近景、室内难照明 |

固定开启：OIDN 降噪（反照率+法线辅助、Accurate 预滤波）、自适应采样、5.2 **Texture Cache**（贴图多的大场景显著省内存、加快启动；首次会在贴图旁生成 `blender_tx/`）。

产出：每机位 16-bit PNG；`--exr` 另出多层 EXR（深度/法线/漫反射色/镜面色/物体索引/雾，给后期）；带关键帧的相机加 `--anim` 出 **H.264 MP4（yuv420p，浏览器直接播放，已实测）**；`render.manifest.json` 记录版本、设备、采样、色彩、每张耗时与哈希；`render-profile.json` 给实时端对齐用。

### R.4 R2 实时高写实：让网页和离线图一致

#### R.4.1 同一套灯光与机位：`render-profile.json`

```powershell
& $blender -b scene.blend --python .\twin_render.py -- --out public/twin --view "Khronos PBR Neutral" --profile-only
```

生成的配置包含：色调映射与曝光、HDRI 文件名/强度/旋转、每个 `LGT_` 太阳的方向（已转 Y-up）/强度/颜色/阴影、每个 `SHOT_` 机位的位置/四元数/垂直视场角。实测换算关系：
- 太阳强度：Blender Sun Strength（W/m²）= three `DirectionalLight.intensity`，两端同为辐照度。
- HDRI：Background Strength = `scene.environmentIntensity`；Blender 世界绕 Z 转 θ ⇔ `scene.environmentRotation.y = −θ`（符号反了天空像素就对不上，已用对照实验确认）。
- 视场角：按 Blender 的 sensor fit 换算成 three 的垂直 fov。

运行端用附录 A-8 `twin-lighting.mjs`：

```js
import { applyRenderProfile, applyLightmaps, applyShot, prepareShadows } from './twin-lighting.mjs';
const profile = await (await fetch('/twin/render-profile.json')).json();
prepareShadows(twin.root);                                   // 玻璃不投影（Cycles 里光会穿过玻璃）
const light = await applyRenderProfile({ profile, scene, renderer, parent: twin.root, basePath: '/twin/', own: true });
const lm = await applyLightmaps(twin.root, { basePath: '/twin/' });
applyShot(camera, profile.shots[0]);                          // 与离线图同一机位
// 卸载：lm.dispose(); light.dispose();
```

**零侵入**：`own:false`（SDK 接入宿主场景时的默认）只添加太阳灯（挂在我们的根节点下，`dispose()` 一并移除），**不改宿主的 tone mapping、曝光、`scene.environment`**；建议值写在 profile 里由宿主自己决定是否采用。只有独立页面 / iframe / Web Component 才用 `own:true`。

#### R.4.2 烘焙光照（lightmap）：实时端最大的真实感来源

不烘焙时，环境光会把阴影里也照亮——墙脚、设备底下都发白（对照实验：去掉 lightmap 后 FLIP 从 0.107 升到 0.26）。附录 A-7 存为 `twin_bake_lightmap.py`：

```powershell
& $blender -b scene.blend --python-exit-code 1 --python .\twin_bake_lightmap.py -- --out-blend scene_baked.blend --maps public/twin/lightmaps
& $blender -b scene_baked.blend --python-exit-code 1 --python .\twin_check_export.py -- .\raw\scene.glb   # 用烘焙后的文件导出
```

它对每个静态网格新建第 2 套 UV `UVLightmap`（导出为 `TEXCOORD_1`，three 里是 `uv1`），按表面积 × 每米像素数定尺寸，用 Cycles 烘焙漫反射光照，存成线性 `.hdr`，并在对象 `extras` 写 `twin_lightmap`、`twin_lightmap_intensity`。`optimize_glb.mjs` 会保留 `TEXCOORD_1` 与这些 extras（已实测）。

| 模式 | 烘进去的 | 运行端 | 适用 |
|---|---|---|---|
| `indirect`（默认） | 天空光 + 全部反弹 + 非太阳灯 + 自发光 | 太阳由实时光负责（带实时阴影） | SDK 接入宿主场景；可与宿主灯光共存 |
| `full` | 全部光照 | 静态物体不再需要灯 | 我们完全掌控灯光的独立页面 |

自动跳过（记录在 `lightmaps.json` 的 `skipped`）：动态件（`__ROT/__MOV/__FLOW/__STATUS`）、关联复制的共享网格、玻璃等透射材质、纯金属（金属没有漫反射，lightmap 无效）——它们靠环境光 + 实时光。

三处已实测修正（不做就会错，脚本已处理）：
1. **单位**：Cycles "漫反射光照（不含颜色）"= 辐照度 / π（实测 0.6366 = 2/π），three 的 lightMap 按辐照度解释 → `lightMapIntensity = π`（用 1 时 FLIP 0.378）。
2. **Blender `image.save()` 存 HDR 会套显示变换**（实测 0.3 → 0.578，lightmap 整体亮约 2 倍）→ 脚本自己写 Radiance RGBE。
3. **three 会把天光算两遍**：r187 标准材质里 lightMap 进 `irradiance`、环境漫反射进 `iblIrradiance`，两者相加。`twin-lighting.mjs` 给有 lightMap 的材质打补丁，用 lightMap 取代环境漫反射、保留环境镜面反射（不打补丁时 FLIP 0.278）。three 升级后补丁失配会告警并不打，不会白屏。

#### R.4.3 R2+ 静止即照片级：浏览器内路径追踪

`three-gpu-pathtracer` 0.0.30 **只有 WebGPU 版**（`three-gpu-pathtracer/webgpu` 的 `WebGPUPathTracer`；需 three ≥ 0.187、three-mesh-bvh ≥ 0.10）。本技能用同一 GLB + 同一 `render-profile.json` 实测：Radeon 680M 集显、1280×720、512 spp 用时 82 秒，FLIP 0.049，墙面/地面/天空像素与 Cycles 差 ≤ 1/255，金属上映出的地面也对了（光栅化做不到）。

```js
import * as THREE from 'three/webgpu';
import { WebGPUPathTracer } from 'three-gpu-pathtracer/webgpu';
const renderer = new THREE.WebGPURenderer(); await renderer.init();
// scene.environment / background 直接用 equirect HDR（不要 PMREM），太阳用 DirectionalLight，机位用 applyShot
gltf.scene.traverse(o => { if (o.isMesh && (o.material.transmission ?? 0) > 0) o.visibleToShadowRays = false; }); // 与 Cycles 一致：玻璃不挡太阳
const pt = new WebGPUPathTracer(renderer);
pt.maxSamples = 512; pt.renderDelay = 0; pt.fadeDuration = 0;
pt.setScene(scene, camera);
controls.addEventListener('change', () => pt.updateCamera());   // 一动就重来，停下就收敛
renderer.setAnimationLoop(() => pt.renderSample());
```

- 用在：独立页面、iframe、Web Component、"出图"按钮；**不要接管宿主的 WebGL 渲染器**——它需要 WebGPURenderer，和宿主共用一个场景需另行验证。
- 浏览器不支持 WebGPU（`navigator.gpu` 为空）时回落 R2 光栅。
- 路径追踪自己算全局光照，lightmap 在这个模式下不起作用，也不需要。
- 机器只有集显、Cycles 只能用 CPU（C 档）时，这也是出照片级静帧的捷径：本机同画面 Cycles CPU standard 档 185 秒，浏览器路径追踪 82 秒。

#### R.4.4 WebGPU 增强（实验性，按需）

three r187 的 `examples/jsm` 里有 SSGI（屏幕空间全局光照）、TRAA（时间抗锯齿）、SSR 降噪、LightProbeGrid、运行时 LightMapper、VXGI。它们是 examples 级插件、API 还会变：要用就**锁定 three 版本**、做 `navigator.gpu` 检测与回落，不作为默认交付。

### R.5 R4 对标实拍：精准还原的唯一验收

**拍摄规范（缺一项，结论就不可靠）**
1. 三脚架；固定焦距（记下 mm）；关闭机内 HDR、美颜、锐化；手机用专业模式拍 RAW/DNG。
2. 白平衡、曝光、ISO 固定，同一组照片不变；RAW 冲洗时打开镜头畸变校正（对机位需要直线不弯）。
3. 24 色卡（ColorChecker）放在主体旁、与主体同光照、正对镜头、不反光，占画面 ≥ 1/10。
4. 记录拍摄时刻（精确到分钟）、经纬度、朝向；室外用 Sun Position 还原太阳，或当场拍 HDRI。
5. 激光测距复核 ≥ 3 个关键尺寸，误差写进 `docs/spec.md`。

**比对流程**
1. Fit the Camera / Perspective Match 按照片反求 `SHOT_` 机位，分辨率设成与照片同比例。
2. Sun Position 填时刻与经纬度（或换成现场 HDRI）。
3. 出对比图：`twin_render.py --shots SHOT_PHOTO01 --view Standard --preset hero --res <照片宽>x<照片高>`。
4. 比对（附录 A-9 `twin_compare.py`，Python 环境由 uv 临时创建，不污染系统）：

```powershell
uv run --no-project --python 3.12 --with numpy --with pillow --with flip-evaluator python .\twin_compare.py `
  --ref photo.jpg --test renders\SHOT_PHOTO01.png --out docs\acceptance\compare `
  --chart 812,604,1180,604,1180,850,812,850 --points "420,300;1500,820;960,640" --max-de 3 --max-flip 0.15
```

它先用照片里的 24 色卡拟合校色矩阵，把照片校到标准 sRGB（消掉相机白平衡/曝光偏差；校色后色卡 ΔE > 3 会警告"结论不可靠"），再算：
- **材质点 ΔE2000**（`--points` 指定墙面、地坪、设备漆面等）：主指标，均值 ≤ 3 通过（ΔE≈2–3 是行业常用的"肉眼难辨"量级）；
- **FLIP**（NVIDIA 的渲染图感知误差，衡量来回切换时人眼看到的差异）：默认 ≤ 0.15；
- `report.html`：点击图片在照片/渲染之间切换，附误差热力图。

> 阈值说明：ΔE2000 实现已用 Sharma 2005 官方测试数据自检（误差 0.00004）；校色管线用合成偏色数据自检通过。FLIP 0.15 是初始值，尚未用大量真实照片标定——照片里有模型没有的纹理细节，FLIP 天然偏高；以材质点 ΔE 为主、FLIP 为辅，并在报告里写明。

### R.6 R5 实景扫描融合

| 路线 | 工具 | 产出 | 接入 |
|---|---|---|---|
| 摄影测量网格 | RealityScan 2.2（Windows，年收入 < 100 万美元免费且不限功能）/ COLMAP（开源、跨平台） | 带贴图网格 | 走第 3 章通道三 → 重拓扑 → 正常门禁导出 |
| 高斯泼溅（3DGS） | 训练工具产出 PLY → 压成 SPZ | `.spz` | three r187 `GaussianSplat` + `SPZLoader`（WebGPU 示例）或 Spark 2.4（PLY/SPZ/SPLAT/KSPLAT/SOG） |

- `KHR_gaussian_splatting` 已于 **2026-09-03 被 Khronos 批准**，Cesium、Babylon.js、PlayCanvas 已支持；**three r187 的 GLTFLoader 还不能读**，所以和 three 交换先用 SPZ；SPZ 压缩扩展本身尚未批准。
- 泼溅的光照是拍摄时固定的：**不能重新打光、没有碰撞、不能做动态件**。动态件、数据牌、告警高亮一律用建模网格，按命名契约叠在泼溅上。
- 对齐：在现场选 ≥ 4 个控制点（柱脚、设备地脚、墙角），在重建结果和 BIM/CAD 里各取坐标，求刚体变换后写进 manifest 的 `siteOrigin`/`offset`；控制点残差写进 `docs/spec.md`。

### R.7 行业渲染预设（起点，按现场调）

| 场景 | 色调 | 光照 | 机位 | 要点 |
|---|---|---|---|---|
| 建筑外景 | AgX + Base Contrast | Sun Position 真实时刻 + Multiple Scattering 天空 | 24–35 mm，人眼高 1.6 m，竖线保持垂直 | 地面湿度/反射、植被 |
| 室内空间 | AgX | HDRI 窗光 + IES 灯具；hero 档（CPU 自动路径引导） | 16–24 mm，避免大广角畸变 | 墙角积灰、灯具流明按资料 |
| 工厂/产线 | Khronos PBR Neutral | 天窗 HDRI + 面光 | 35 mm 俯视 + 50 mm 近景 | 漆面磨损、地坪轮迹、安全色色准 |
| 仓储物流 | Khronos PBR Neutral | 顶部阵列面光 | 长焦压缩货架纵深 | 实例化货架 + lightmap |
| 展厅/产品 | Khronos PBR Neutral | 三点布光 + 柔光箱 HDRI | 50–85 mm | 材质实测值、色卡对标 |
| 市政/园区 | AgX | 真实太阳 + 天空 | 航拍机位 60–120 m | 大坐标局部原点、远景 LOD |

### R.8 渲染交付物与零侵入

```
renders/                    PNG / EXR / MP4 + render.manifest.json
render-hardware.json        硬件体检结果          render-capability.json   测速与可达档位
public/twin/
  render-profile.json       实时端对齐配置（宿主可采用，可忽略）
  lightmaps/*.hdr           烘焙光照 + lightmaps.json（可选文件：不加载也照常运行）
  *.hdr / *.hdr.json        HDRI 与署名
docs/acceptance/compare/    R4 报告（compare.json / report.html / flip_heatmap.png）
```

- 所有渲染配置都是"建议值"：SDK 模式默认不改宿主渲染器与环境，`dispose()` 能把灯、补丁材质、贴图清干净。
- lightmap 与 HDRI 都是可选文件：缺了只是画面回到 R1，不报错、不白屏。
- 用了 Poly Haven 在线资源的页面，在"关于/版权"处写上 `*.hdr.json` 里的 `attribution`。

---

