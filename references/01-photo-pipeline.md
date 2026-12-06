# 01 · 照片建模完整管线（P1：现场照片，无 GPS）

> 矿山现场九成资料是手机照片。这条管线走不通，整个技能就废了。
> 本文件覆盖：收照片 → 筛查 → 重建 → 标定 → 重拓扑 → 纹理 → 拆件 → 验收。

---

## 0. 先说清楚能做什么、不能做什么

| 能做 | 不能做 |
|---|---|
| 设备外形、建筑外立面、大曲面（风机壳、罐体） | 细长杆件（钢结构、钢丝绳、栏杆） |
| 表面纹理与颜色 | 内部结构（看不见的部分） |
| 静态几何（L2 尺寸） | 精确配合尺寸（需要激光扫描） |
| 大型场景的分块重建 | 透明/反光表面（玻璃、镜面） |

**判断口径**：

```
如果目标的"特征尺寸"小于照片里最小可分辨细节的 3 倍
→ 照片重建必然失败，改手工建模
```

例：照片里 1 像素 ≈ 1 cm（GSD 1 cm），那么小于 3 cm 的细节不可靠。钢结构杆件直径 10 cm，勉强能重建；钢丝绳 Φ30 mm，必然断。

---

## 1. 照片入库与筛查

### 1.1 收照片时先问的五个问题

1. **同一个物体有多少张？**（< 12 张：判"无法重建"）
2. **是环绕拍的吗？**（只拍一个方向：判"单面可用"）
3. **有没有变焦？**（中途变焦的必须分组）
4. **画面里有没有标定物？**（没有：只能到 L1）
5. **原图还是压缩过的？**（微信传的会丢 EXIF 和分辨率）

### 1.2 质检清单（逐张过）

| 检查 | 不合格判据 | 处理 |
|---|---|---|
| 分辨率 | 长边 < 1200 px | 只做纹理，不参与几何 |
| 模糊 | 明显运动模糊或失焦 | 剔除 |
| 逆光 | 主体大面积过曝/欠曝 | 剔除，除非是唯一角度 |
| 重叠 | 与前一张视差 < 5° | 可保留但不增加信息 |
| 遮挡 | 主体被前景遮挡 > 30% | 剔除或标注 |
| EXIF | 缺失焦距信息 | 记录"元数据缺失"，可能影响重建 |

### 1.3 生成 inventory

每张照片一行，落 `.collab/photo-inventory.csv`：

```csv
path,width,height,focal_mm,iso,datetime,gps,decision,reason
DSC_0001.jpg,6000,4000,35,200,2026-11-20T10:12:33,,keep,
DSC_0002.jpg,6000,4000,35,200,2026-11-20T10:12:40,,keep,
DSC_0003.jpg,6000,4000,35,400,2026-11-20T10:13:05,,reject,motion_blur
```

脚本：`python scripts/twin-photo-intake.py --in <照片目录> --out .collab/photo-inventory.csv`

---

## 2. 重建路线

### 2.1 路线选择

| 条件 | 用哪个引擎 |
|---|---|
| 有 GPU（NVIDIA 显存 ≥ 8 GB），照片 50–500 张 | **COLMAP**（免费、可控、能调参） |
| 照片多（> 500 张）、要快、接受黑盒 | **ODM**（OpenDroneMap，Docker 一条命令） |
| 客户已有 ContextCapture / Metashape 授权 | 直接用，产出点云接入 |
| 只需要点云、不需要网格 | COLMAP 稀疏 + 稠密 |

**引擎不写死**：`scripts/twin-reconstruct.py --engine colmap|odm|metashape|contextcapture`

### 2.2 COLMAP 标准流程（P1 主路线）

```bash
# 1. 特征提取
colmap feature_extractor \
  --database_path work/db.db \
  --image_path photos/ \
  --ImageReader.single_camera 1 \
  --ImageReader.camera_model OPENCV \
  --SiftExtraction.use_gpu 1

# 2. 特征匹配（顺序匹配适合环绕拍摄）
colmap sequential_matcher \
  --database_path work/db.db \
  --SiftMatching.use_gpu 1 \
  --SequentialMatching.overlap 15 \
  --SequentialMatching.loop_detection 1

# 3. 稀疏重建
colmap mapper \
  --database_path work/db.db \
  --image_path photos/ \
  --output_path work/sparse

# 4. 去畸变（输出给稠密重建）
colmap image_undistorter \
  --image_path photos/ \
  --input_path work/sparse/0 \
  --output_path work/dense \
  --output_type COLMAP \
  --max_image_size 3200

# 5. 稠密重建
colmap patch_match_stereo \
  --workspace_path work/dense \
  --workspace_format COLMAP \
  --PatchMatchStereo.geom_consistency true

# 6. 稠密点云融合
colmap stereo_fusion \
  --workspace_path work/dense \
  --workspace_format COLMAP \
  --input_type geometric \
  --output_path work/dense/fused.ply
```

**关键参数说明**

| 参数 | 取值 | 理由 |
|---|---|---|
| `single_camera 1` | 手机/同一镜头必须 1 | 不同相机内参不同，混了会失败 |
| `camera_model OPENCV` | 手机照片用这个 | 含畸变参数；若是鱼眼用 `OPENCV_FISHEYE` |
| `overlap 15` | 环绕拍摄 | 相邻 15 张参与匹配，对应约 45–60° 覆盖 |
| `loop_detection 1` | 环绕必开 | 首尾能接上，否则会断成两段 |
| `max_image_size 3200` | 平衡质量与显存 | 6000 px 原图在 8 GB 显存下会 OOM |

### 2.3 判据（重建完立刻算）

| 指标 | 合格 | 不合格处理 |
|---|---|---|
| **注册率** = 成功注册的相机数 / 输入照片数 | ≥ 70% | 50–70%：检查是否有重复/模糊照片，重跑；< 50%：判重建失败，转手工 |
| **重投影误差**（COLMAP 输出） | ≤ 1.0 px | > 1.5 px：检查标定/畸变模型 |
| **点数** | 与场景规模匹配 | 太少说明纹理不足（白墙、金属反光） |

注册率低的最常见原因：

1. 照片重叠不足（拍得太稀）
2. 有明显模糊照片混入
3. 变焦照片混在同一组
4. 大面积无纹理表面（白墙、玻璃）

---

## 3. 尺度标定（决定 L1 还是 L2）

**这是照片建模最关键的一步。** 重建出来的点云是无尺度（scale-free）的，必须用已知尺寸物反推。

### 3.1 标定物在画面里

```bash
python scripts/twin-scale-calibrate.py \
  --ply work/dense/fused.ply \
  --marker-a "x1,y1,z1" --marker-b "x2,y2,z2" \
  --known-distance 2.0 \
  --out work/scale.json
```

脚本算出 `scale_factor = known_distance / measured_distance`，写进 `scale.json`。

### 3.2 标定物不在画面里（但有图纸）

用图纸上的已知尺寸（如井筒净径、轨距）反推，但**误差会放大**：

```
标定误差 ≈ 测量误差 / 标定物尺寸 × 100%
例：2 m 标定物测错 2 cm → 误差 1%
    图纸标的未知尺寸 20 m → 绝对误差 20 cm
```

### 3.3 完全没有标定

→ **只能到 L1**。在所有交付物里写"比例未标定，尺寸为估计值"。

### 3.4 标定后必做的一件事

在点云里**复测一个已知尺寸**验证：

```
用标定物 A 定标，然后用另一个已知尺寸 B 验证：
若 |B_measured - B_known| / B_known ≤ 2% → L2 成立
否则 → 标定有问题，重来
```

这一步是 L2 验收的预演，跳过了后面一定翻车。

---

## 4. 网格化与重拓扑

### 4.1 点云 → 网格

| 方法 | 适用 | 工具 |
|---|---|---|
| Poisson 重建 | 封闭/半封闭物体，表面光滑 | Open3D / MeshLab |
| Delaunay / Ball pivoting | 开放曲面、大平面 | MeshLab |
| Screened Poisson | 有噪声的点云 | Open3D |

```python
# Open3D 示例
import open3d as o3d
pcd = o3d.io.read_point_cloud("fused.ply")
pcd.estimate_normals()
mesh, densities = o3d.geometry.TriangleMesh.create_from_point_cloud_poisson(pcd, depth=9)
```

`depth` 越大细节越多，也越容易把噪声当特征：8–10 是常用区间。

### 4.2 重拓扑（把百万面压到可用预算）

照片重建直接出的网格通常是**几十万到几百万面、拓扑混乱**，不能直接用。

**目标**：

| 对象 | 目标面数 |
|---|---|
| 设备主角 | 5k–50k |
| 设备配角 | 1k–8k |
| 建筑构件 | 每构件 < 500 |

**流程**：

1. **减面**：Blender `Decimate` 修改器（Collapse 模式），或 Instant Meshes（自动四边化）
2. **清理**：删除内部面、孤立面、非流形边
3. **重拓扑**（可选，追求质量时）：Quad Remesher / ZRemesher / Blender 手动重拓扑
4. **法线统一**：全部朝外
5. **修复破洞**：照片重建常见的破洞必须补

### 4.3 重拓扑的优先次序

```
1. 先保证轮廓正确（远景看的是剪影）
2. 再保证特征边（倒角、棱线）
3. 最后才是小细节（螺栓、铭牌）
```

细节靠**法线贴图**，不靠几何。这是控制面数的核心策略。

---

## 5. 纹理烘焙

### 5.1 照片纹理直接映射

照片重建自带纹理（COLMAP 的 `mvs_texturing` 或 ODM 的输出），但通常：

- 有接缝
- 曝光不一致
- 有遮挡物（前景、阴影）

**处理**：

1. 用 `mvs_texturing` 输出高质量纹理
2. 手工修补接缝与遮挡区
3. 统一曝光（同一物体用同一组照片的曝光基准）

### 5.2 重新烘焙（重拓扑后必须做）

重拓扑后的 UV 是新的，必须重新烘焙：

```
1. UV 展开（Smart UV Project 或手工）
2. 将照片纹理投影到新 UV（Blender 的 Texture Baking，Bake Type = Diffuse，Color only）
3. 高模 → 低模法线烘焙（Selected to Active）
4. AO 烘焙（采样 ≥ 64）
```

### 5.3 纹理规格

- 贴图上限 2048（远景 1024）
- 颜色贴图 sRGB；AO/ORM/法线 Non-Color
- AO 存 R 通道，与 Roughness(G)/Metallic(B) 共用 ORM 图

---

## 6. 拆件与命名

照片重建出来的是一整块，必须拆成可拾取、可动画的部件。

### 6.1 拆件原则

| 拆 | 不拆 |
|---|---|
| 会动的部件（`__ROT_*` / `__MOV_*`） | 同一刚体的子零件 |
| 需要单独绑数据的部件 | 纯装饰细节 |
| 需要单独高亮的部件 | 材质完全相同的相邻面 |
| 不同材质的部件 | — |

### 6.2 拆件方法

1. **按连通性分离**（`Separate by Loose Parts`）：先看自动分离出来多少块
2. **手工框选分离**（`Separate Selection`）：对粘连的部分
3. **按材质分离**（`Separate by Material`）：兜底

### 6.3 命名

按统一命名协议（`references/10-general-delivery.md` §4.1）：

```
EQP_<系统>_<位号>              设备根节点
EQP_<系统>_<位号>_<部件>       子部件
EQP_<系统>_<位号>_<部件>__ROT_X 会转的部件
```

**禁止**：`Cube.001`、`Object.003`、中文名、空格。

---

## 7. 验收（照片通道专用）

| 检查项 | 判据 |
|---|---|
| 注册率 | ≥ 70%；< 50% 判失败 |
| 重投影误差 | ≤ 1.0 px（可放宽到 1.5） |
| 标定复测 | 已知尺寸 B 的误差 ≤ 2% |
| 面数 | 符合 §4.2 的目标 |
| 破洞 | 主体表面无目视可见破洞 |
| 纹理接缝 | 无目视可见接缝（或已修补） |
| 命名 | 100% 合规（门禁脚本拦） |
| 来源追溯 | 每个部件在 `source-provenance.md` 有记录 |

---

## 8. 常见失败模式与处理

| 症状 | 原因 | 处理 |
|---|---|---|
| 注册率 < 50% | 重叠不足 / 模糊 / 变焦 | 剔除不合格照片，重跑 |
| 点云稀疏、有大空洞 | 无纹理表面、反光 | 补拍；玻璃/镜面单独处理 |
| 点云有"重影"（双层） | 重复照片或移动物体 | 剔除重复照片；移动物体不参与重建 |
| 网格表面波浪状 | Poisson depth 过高，把噪声当特征 | 降低 depth；先滤波 |
| 尺度整体偏大/偏小 | 标定物选错或读数错 | 重标定；用第二个已知尺寸验证 |
| 纹理发灰 | 混入了过曝/欠曝照片 | 按曝光筛选照片 |
| 重拓扑后特征丢失 | 减面过度 | 保留特征边；细节转法线贴图 |
| 拆件后部件悬空 | 原始网格不连通 | 检查连通性；必要时手工桥接 |

---

## 9. 与 L1–L4 的对应关系

| 等级 | 照片通道要做到哪一步 |
|---|---|
| L1 | 点云 → 粗网格 → 减面 → 命名即可 |
| L2 | + 标定 + 复测验证 + 主要部件齐全 |
| L3 | + 拆件 + 轴心对齐 + 运动副 |
| L4 | + 传感器点位锚点 + 数据接口 |

**照片通道的天花板是 L2**（尺寸可信）。L3 需要运动关系资料，L4 需要点位资料，都不是照片能提供的。
