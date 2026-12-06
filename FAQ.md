# 常见问题

> 更完整的排查过程见 [`docs/GUIDE.md`](docs/GUIDE.md) 第 9 章与 [`references/07-troubleshooting.md`](references/07-troubleshooting.md)。

---

## 安装与加载

### 装完 Agent 没反应，还是自己乱答

按顺序查这四件事：

1. **路径对不对**：`~/.claude/skills/industrial-digital-twin/SKILL.md` 存在吗
2. **frontmatter 有没有**：`SKILL.md` 开头必须有 `name:` 和 `description:`
3. **目录名一致吗**：目录名必须与 `name` 完全相同（`industrial-digital-twin`）
4. **Agent 重启了吗**：要**完全退出**再打开，不是只关窗口

Claude Code 还可以输入 `/` 看技能列表里有没有。

### Kun 说加载了，但读不到 references

Kun 只按 `skill.json` 的 `assets[]` 清单加载。清单里漏一个文件，那个文件就读不到。

```powershell
$d = "$env:USERPROFILE\.kun\skills\industrial-digital-twin"
$j = Get-Content "$d\skill.json" -Raw | ConvertFrom-Json
$j.assets | ForEach-Object { if (-not (Test-Path "$d\$_")) { "缺: $_" } }
```

任何一行输出"缺: ..."都是错的。

### WorkBuddy 装完 MCP 连接器是红的

- 存盘后要到界面里给新连接器点 **"信任"**
- 然后**完全退出 WorkBuddy 再打开**，MCP 才会重新挂载
- Windows 上 `npx` 是 `.cmd`，`args` 必须写成 `["/c", "npx", "-y", "..."]`
- **不要**改项目根自动生成的 `.mcp.json`（带点的那个），程序会覆盖它

### 同时装多个平台会冲突吗

不会。四家根目录不同，同名技能可以共存。但**同一个平台上只装一份**。

---

## Blender

### 扩展装不上 / AI 连不上 Blender

- **版本必须是 5.2.x**。5.1 及更早不支持，5.3 未验证
- N 面板要显示 **Running**
- 端口 9876 不能被占用（blenderwright 与 mcp-for-blender **只能开一个**）
- `Allow raw Python` 默认关闭，需要 AI 执行脚本时要勾上

### `winget install Blender` 装到了 5.3

`winget` 的 latest 已变成 5.3.x，必须钉版本：

```powershell
winget install --id BlenderFoundation.Blender --version 5.2.3 -e --accept-source-agreements --accept-package-agreements
```

---

## PowerShell

### 运行 .ps1 报"无法识别"或乱码

- 文件**必须有 UTF-8 BOM**（PowerShell 5.1 没有 BOM 会按 GBK 解析中文）
- 别双击运行，用：
  ```powershell
  powershell -NoProfile -ExecutionPolicy Bypass -File xxx.ps1
  ```

### 脚本里 `??` 报语法错

`??` 是 PowerShell 7 才有的运算符，Windows 自带的 5.1 不支持，**整段脚本会解析失败**。改用 `if ($null -eq $x)`。

---

## 建模

### 模型在浏览器里抖动

建筑 / 园区带大地坐标，导出时必须 `--center-model`，并把偏移量写进 manifest 的 `siteOrigin`。

```powershell
IfcConvert --center-model --use-world-coords building.ifc building.glb
```

### 同网格的多个设备转不动 / 名字全丢了

`gltf-transform instance` 会把同名节点合成一个 instanced 节点，名字全丢，`__ROT_*` 直接失效。

**导出和优化阶段都不要做文件级 instance 合并**，真正的合批放运行时（`InstancedMesh` / `BatchedMesh`）。

### 锚点（CAM_ / SEN_ / POI_）导出后不见了

`gltf-transform prune` 默认 `keepLeaves=false`，会把只有名字没网格的锚点直接删掉。
必须加 `--keep-leaves true`，或直接用 `optimize_glb.mjs`（内置断言，少了就退出 1）。

### 告警变色影响了别的设备

材质没隔离。动态件必须有独立材质，或在运行时 `material.clone()`。

---

## 资料与重建

### 照片重建出来是糊的

常见原因：

- 照片不够（< 24 张）或重叠不够（< 70%）
- 混入了变焦照片（必须同一焦段）
- 强逆光、硬阴影
- 移动物体（行人、车辆）没剔除

看 `reconstruction-report.json` 的注册率与重投影误差：
- 注册率 < 70% → 剔除模糊/逆光照片重跑
- 注册率 < 50% → 直接转手工

### 标定完了，尺寸还是不可信

**只有一次标定、没有复测的，只能算 L1。**
必须用第二个已知尺寸做复测，误差 ≤ 2% 才算 L2。

```powershell
python scripts/twin-scale-calibrate.py --ply model.ply `
  --marker-a "x,y,z" --marker-b "x,y,z" --known-distance 1.435 `
  --verify-a "x2,y2,z2" --verify-b "x2,y2,z2" --verify-known 0.8
```

### 点云进来发现单位错了

先跑三查，不要直接建模：

```powershell
python scripts/twin-pointcloud-check.py --in cloud.las --expect-epsg 32650 --expect-unit m
```

---

## 验收与交付

### 客户该报几级

见 [`references/05-twin-levels.md`](references/05-twin-levels.md)。

**不确定时按低一级报价**，并在精度声明里写清"可升级但要补资料"。
禁用"高精度"这类模糊词。

### 浏览器验收没有 MCP 怎么跑

```powershell
node scripts/twin-browser-check.cjs --url http://localhost:5173 --out docs/acceptance
```

它用 Playwright 的 Node 库直连，不经过 MCP。

### 客户用 UE / Unity / Cesium 打不开模型

只交 Draco + WebP 的运行版，那些引擎读不了。**必须额外交一个兼容版**：

- 无 Draco
- 无 `EXT_texture_webp`
- 贴图转 PNG / JPG
- 只留 `KHR_materials_*` 与 `KHR_lights_punctual`

---

## 渲染

### 开了 Bloom 但完全不亮

renderer 的 tone mapping 把高光先压到 0–1，Bloom 阈值永远触发不了。
上后处理时必须 `NoToneMapping` + `HalfFloatType` + 末尾 `ToneMappingEffect`。

### `PCFSoftShadowMap has been removed`

three r187 已移除，改 `PCFShadowMap` + `shadow.radius`。

### WebP 能省显存吗

**不能。** WebP 只省下载体积，解压后显存反而 4–8 倍。要省显存用 KTX2。

### 渲染图和实拍不像

1. 先跑硬件体检：`scripts/twin-render-check.ps1`
2. 再确认两端共用同一份 `render-profile.json`
3. **没有 R4 对标实拍报告，不能说"与实拍一致"**

---

## 边界（必须向客户说清）

- **没有官方三视图 / 竣工模型时，外形只能"公开资料 + 现场照片复原"，不能说 100% 一致。** 精度声明分项写"实测 / 估计 / 未知"。
- 照片重建在矿山现场有很大不确定性（粉尘、逆光、遮挡、设备密集、井下黑暗）。资料不达标时等级必须降档。
- 本技能只管"把资料变成可信资产"，结构安全、设备功能、生产调度不在范围内。
