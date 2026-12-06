# 07 · 错误码、故障排查与实战坑

> 这一篇的每一条都来自真实翻车。不是"理论上可能"，是"我们踩过"。
> 常见错误码、判据失败分支，以及实战踩过的坑。

---

## 0. 错误码约定

脚本统一用退出码 + JSON 报告。退出码含义：

| 退出码 | 含义 | 处理 |
|---|---|---|
| 0 | 通过 | 继续 |
| 1 | 判据不满足 | 按报告里的 `hint` 修 |
| 2 | 参数错误 | 看 `--help` |
| 3 | 环境缺失 | 补装依赖 |
| 4 | 输入文件无效 | 检查输入 |

脚本输出统一格式：

```json
{
  "ok": false,
  "code": "GATE_NAME_VIOLATION",
  "message": "3 objects have forbidden names",
  "details": ["Cube.001", "Object.003", "材质 1"],
  "hint": "Rename to EQP_<SYSTEM>_<TAG> per naming protocol"
}
```

---

## 1. 环境与安装

| 症状 | 原因 | 处理 |
|---|---|---|
| `blender` 命令找不到 | 未加 PATH | 用完整路径，或加 PATH |
| Blender 版本是 5.3.x | 装了 `latest` | 必须钉 5.2.x（blenderwright 只测过 5.2） |
| PowerShell 报解析错误 | 用了 `??` 运算符 | Win PS 5.1 不支持，脚本已避开 |
| `npm install` 卡住 | 网络/镜像 | 换镜像源，或离线安装 |
| 中文路径报错 | 部分工具不支持 | 全用英文路径；本技能所有脚本已处理 |

---

## 2. 导出相关

### 2.1 整棵子树丢失（★ Y20B 实测）

**症状**：Blender 里模型完整，导出的 GLB 少了整个部件树（风扇、转子、锚点全丢）。

**原因**：空的 Empty 对象没有父级。glTF 导出器只遍历 root 的 `children_recursive`，**没挂到 root 的孤立空物体被静默丢弃**，连带它的所有子物体。

**排查**：

```python
# 在 Blender 里检查
import bpy
orphans = [o.name for o in bpy.data.objects if o.parent is None and o.name not in ('AIRCRAFT', 'Scene')]
print("orphans:", orphans)
```

**修复**：

```python
def empty(name, loc=(0,0,0), parent=-1):
    ob = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    if parent == -1:
        parent = globals().get('aircraft')   # ★ 默认挂到顶层 aircraft
    if parent is not None:
        ob.parent = parent
    return ob
```

**验证**：导出后数 GLB 里的节点数，与 Blender 里对比。

### 2.2 draw call 超预算

**症状**：`assert material_primitives <= 200` 失败。

**原因**：每个材质分组产生一个 primitive（≈ 一个 draw call）。

**处理顺序**（从便宜到贵）：

1. 合并同材质对象（运行时才能做的不要在这里做）
2. 减少材质数量（同色系合并）
3. 用材质图集（texture atlas）
4. 提高预算（必须是业主同意 + 记录理由）

**不要**做的：在导出阶段做文件级 `instance` 合并 —— 会丢节点名，`__ROT_*` 失效。

### 2.3 材质边界锯齿（★ Y20B 实测）

**症状**：两个材质的分界线上有锯齿状阶梯。

**原因**：按面片中心分配材质。面片宽度 1.2 m 时，边界被量化成 1.2 m 的阶梯。

**修复**：把两部分拆成独立网格，**共用一条曲线边界上的顶点环**，各自向外延伸。边界由曲线定义，不再是面片中心。

```python
# 错误做法：一个网格，按面片中心赋值材质
for face in faces:
    mat_index = 0 if center.x < boundary else 1   # ← 阶梯

# 正确做法：两个网格，共享边界
def boundary(theta): return 20.35 + 1.55*(.5+.5*math.cos(theta))
body = sheet(t_from=0, t_to=boundary)     # 机身侧
radome = sheet(t_from=boundary, t_to=tip) # 雷达罩侧
# 两条 sheet 的边界顶点使用完全相同的 theta 采样 → 无缝
```

### 2.4 尖端"翘起一坨"（★ Y20B 实测）

**症状**：机鼻/圆柱末端有个明显的凸起。

**原因**：封口的尖端顶点用了硬编码坐标，与最后一圈的截面中心不匹配（差 0.56 m）。

**修复**：尖端顶点必须取最后一圈的中心：

```python
tip_center = body_station(nose_x)          # ★ 取实际中心
rad_v.append((nose_x, 0.0, tip_center[0])) # 不是硬编码的数字
```

---

## 3. 材质与渲染

### 3.1 颜色发白/发黑（★ Y20B 实测）

**症状**：Blender 里看正常，渲染出来偏白或偏黑。

**原因**：**sRGB → 线性**。Blender 的 Principled BSDF base color 是线性值，贴图是 sRGB。手工填颜色时要先转换。

```
sRGB (57, 67, 75) / 255 = (0.224, 0.263, 0.294)
转线性：c ≤ 0.04045 ? c/12.92 : ((c+0.055)/1.055)^2.4
     = (0.041, 0.056, 0.070)   ← 填这个
```

**验证**：渲染一张，用取色器量 RGB，与目标色对比。差得远就是没转换。

### 3.2 玻璃像塑料

**症状**：玻璃不透、反光假。

**参数**（Y20B 实测可用）：

```python
bs.inputs['Transmission Weight'].default_value = 0.82
bs.inputs['IOR'].default_value = 1.52
bs.inputs['Specular IOR Level'].default_value = 0.62
bs.inputs['Roughness'].default_value = 0.028
if 'Thin Wall' in bs.inputs:
    bs.inputs['Thin Wall'].default_value = False   # ★ 关掉，否则薄壁玻璃不折射
```

注意 glTF 导出传不传这些参数 —— `KHR_materials_transmission` / `KHR_materials_ior` 需要开启导出。

### 3.3 高转速旋转频闪（★ Y20B 实测，物理结论）

**症状**：风扇/叶轮高转速时看起来不动、倒转或乱跳。

**原因**：**Nyquist 采样**。60 fps 下：

```
3300 RPM = 55 转/秒 = 每帧 330°
32 个叶片 → 每个叶片节距 11.25°
每帧跨 330/11.25 = 29.3 个叶片节距
→ 完全无法分辨，必然频闪
```

32 叶片在 60 fps 下的**真实可分辨上限约 56 RPM**。所以"限速到 300 RPM"也没用（300 RPM = 每帧 30°，跨 2.67 个节距，仍然频闪）。

**正确解法：快门模糊盘**（物理正确）

```
模糊弧长 = (RPM × 2π / 60) × 快门时间
以 1/100 s 快门计，3300 RPM → 模糊弧长 = 3.46 rad ≈ 198°
当模糊弧长 ≥ 叶片节距 × 1.7 时，叶片完全糊成环
→ 此时显示"模糊环"而不是离散叶片
见 web/fan-visuals.js 实现
```

**错误解法**（都试过，都不行）：

- 限速 → 仍然频闪
- 减少叶片数 → 外形不对
- 降低帧率 → 更糟

### 3.4 内存不足静默杀进程（★ Y20B 实测）

**症状**：Blender 构建跑一半消失，日志无错误，进程没了。

**原因**：系统内存不足，OOM killer 静默终止。本机 14.8 GB，Blender 峰值 2–3 GB，浏览器（Edge 曾占 2.87 GB）一多就被杀。

**处理**：

```
1. 构建前关闭浏览器和大内存程序
2. 分批构建（大场景分块建模，再合并）
3. 监控：构建时看内存，接近上限就停
```

**注意**：这种失败**没有错误日志**，只有"进程不见了"。看到构建"莫名结束"且没有 `BUILD_SUMMARY`，先查内存。

### 3.5 反射/透射材质在 GLB 里失效

**原因**：glTF 的 `KHR_materials_transmission` 需要运行时支持；很多引擎不支持。

**处理**：给自有引擎交付时，玻璃降级为不透明深色 + 高光（`*.compat.glb`）。

---

## 4. 照片 / 点云

| 症状 | 原因 | 处理 |
|---|---|---|
| 注册率 < 50% | 重叠不足/模糊/变焦混入 | 按 `photo-inventory` 剔除后重跑 |
| 点云双层重影 | 重复照片/移动物体 | 剔重；移动物体不参与 |
| 模型大小差 1000 倍 | 毫米/米 | 查单位 |
| 位置偏几百米 | 坐标系带号错 | 重查 EPSG |
| 整体抬高几米 | 高程基准不同 | 统一 |
| 大场景抖动 | 大坐标 float32 | 转局部原点 |
| 玻璃/水面建不出 | 透明无纹理 | 不参与重建，用平面替代 |

---

## 5. 浏览器 / 运行时

### 5.1 相机被抢（★ Y20B 实测）

**症状**：自己做动画镜头时画面抖动、来回拉扯。

**原因**：`OrbitControls.update()` 每帧根据缓存的球坐标**重写** camera.position，与自定义镜头打架。

**修复**：

```js
if (!state.filmActive && !mission.active) controls.update();
```

### 5.2 遮罩挡住整个页面（★ Y20B 实测）

**症状**：打开网页看到"开始播放"按钮，点不了任何东西。

**原因**：CSS 里 `.film-gate { display: grid; }` 默认可见。

**修复**：

```css
.film-gate { display: none; }
body.film-mode .film-gate { display: grid; }
```

### 5.3 改分辨率被覆盖

**症状**：设了高分辨率，又被改回默认。

**原因**：先设 `renderer.setPixelRatio` 再开高分辨率开关，开关的 change 事件把它覆盖回去。

**修复**：先开开关，再设像素比。

### 5.4 资源不释放

**症状**：反复进出详情页，显存越来越高。

**修复**：`geometry.dispose()` + `material.dispose()` + `texture.dispose()`，并验证 `renderer.info.memory` 回落。

---

## 6. PowerShell / 脚本

| 症状 | 原因 | 处理 |
|---|---|---|
| `??` 解析失败 | PS 5.1 不支持 | 改用 `if ($null -eq $x)` |
| 中文乱码 | 代码页 | `chcp 65001` 或 `-Encoding UTF8` |
| `Start-Sleep` 被拦 | 工具限制 | 用后台任务，不要 sleep 轮询 |
| 路径含空格 | 未加引号 | 全部加引号 |

---

## 7. 交付前的最后自检

```
□ 换一台干净机器，只按 README-INTEGRATION.md 操作，10 分钟内跑起来
□ GLB 官方校验 0 error
□ 控制台无 WebGL/THREE 报错
□ __TWIN_PROBE__() 指标达标
□ manifest 里所有 anchors/dynamic 都在场景中
□ 三张验收截图已出
□ .collab/ 审计包完整
□ 精度声明与实际验收一致
```

---

## 8. 遇到本篇没写的错误

1. 先看脚本的 JSON 输出里的 `hint`
2. 再看 `10-general-delivery.md` 的对应章节（通用交付完整手册）
3. 如果确认是新坑：**记下来**，追加到本篇，注明日期与复现条件

这篇文档的价值就在于它一直在长。每踩一个坑，技能就厚一分。
