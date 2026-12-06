# 00 · 快速开始：5 分钟跑通一个最小例子

> 第一次用这个技能，先花 5 分钟跑一个最小闭环，建立直觉。
> 你要做的是：一个设备、8 张照片、L1 等级、一个 GLB。

---

## 前提

- Blender 5.2.x 已装（`blender --version` 能看到）
- Node.js 20+ 已装（`node -v`）
- Python 3.10+ 已装（`python -V`）

没有就先跑体检：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/twin-env-check.ps1
```

---

## 第 1 步：建工作目录

```bash
mkdir -p demo/{photos,work,.collab,public/twin,docs}
```

---

## 第 2 步：放照片

把 8–30 张同一设备的环绕照片放进 `demo/photos/`。

**最低要求**：能看清轮廓、至少有一个已知尺寸物（哪怕是 A4 纸）。

没有真实照片时，先用一个立方体/圆柱体练手也行——本步骤的目的是跑通流程，不是做出成品。

---

## 第 3 步：信息收口（这一步不能跳）

回答五个问题，写进 `demo/.collab/state.json`：

```json
{
  "project": "demo",
  "skill_version": "1.0.0",
  "level": "L1",
  "mode": "A",
  "steps": {
    "wizard": { "status": "done", "result": { "mode": "A", "level": "L1", "source": "photo" } }
  }
}
```

**为什么 L1**：只有照片、没有可靠标定物，按 `05-twin-levels.md` 只能到 L1。

---

## 第 4 步：照片入库

```bash
python scripts/twin-photo-intake.py --in demo/photos --out demo/.collab/photo-inventory.csv
```

看输出的汇总：多少张采用、多少张剔除、为什么。

**如果剔除超过一半**：说明照片质量有问题，先解决（补拍 / 重新挑），不要硬跑。

---

## 第 5 步：重建

```bash
python scripts/twin-reconstruct.py \
  --engine colmap \
  --input demo/photos \
  --workspace demo/work \
  --out demo/work/model.ply
```

产出：`demo/work/model.ply` + `demo/work/reconstruction-report.json`

**看 `reconstruction-report.json`**：

```json
{ "registration_rate": 0.82, "reprojection_error_px": 0.71 }
```

- 注册率 ≥ 70% → 通过
- 重投影误差 ≤ 1.0 px → 通过
- 不通过就停下来查原因（见 `01-photo-pipeline.md` §8）

---

## 第 6 步：进 Blender 整理

打开 Blender，导入 `model.ply`：

1. `Decimate` 修改器减到 5k–20k 面
2. 法线朝外
3. 改名为 `EQP_DEMO_DEVICE`
4. 赋一个 Principled BSDF 材质
5. 保存为 `demo/work/demo.blend`

**这一步没有脚本**，因为重拓扑和命名需要判断。熟练后可以写脚本。

---

## 第 7 步：导出前门禁

```bash
python scripts/twin-gate.py --blend demo/work/demo.blend --out demo/public/twin/scene.glb --profile l1
```

- 退出码 0 → 通过
- 非 0 → 按 JSON 报告的 `hint` 修

**门禁会拦的典型问题**：名字是 `Cube.001`、缩放不是 1、有孤立物体。

---

## 第 8 步：优化与校验

```bash
node scripts/optimize_glb.mjs demo/public/twin/scene.glb
node scripts/validate_glb.mjs demo/public/twin/scene.glb
```

校验必须 **0 error**。

---

## 第 9 步：看一眼

把 `demo/public/twin/scene.glb` 拖进 https://gltf-viewer.donmccurdy.com/ ，或写个 20 行的 three.js 页面。

**看什么**：

- 形状对不对（L1 的要求：认得出是它）
- 颜色对不对
- 有没有破洞、黑面、翻转的法线

---

## 第 10 步：写审计包

```bash
python scripts/twin-audit-package.py --project demo
```

它会检查 `.collab/` 下六个文件齐不齐，缺什么就提示。

最小 L1 项目也要有：

- `state.json`
- `photo-inventory.csv`
- `reconstruction-report.json`
- `source-provenance.md`（哪怕只有一行）

---

## 完成

你现在有一个 L1 设备模型。**整个流程你已经走通了。**

接下来按真实项目升级：

| 想提升 | 读什么 |
|---|---|
| 尺寸要准（L2） | `05-twin-levels.md` + `01-photo-pipeline.md` §3 尺度标定 |
| 设备要动（L3） | `05-twin-levels.md` + `10-general-delivery.md` §4.1 命名协议 |
| 矿山具体场景 | `04-mining-scenarios.md` |
| 无人机拍建筑 | `03-drone.md` |
| 接客户系统 | `10-general-delivery.md` §7 |

---

## 常见卡点

| 卡在哪 | 看什么 |
|---|---|
| 注册率低 | `01-photo-pipeline.md` §8 |
| 门禁不通过 | `07-troubleshooting.md` §2 |
| 校验报错 | `07-troubleshooting.md` |
| 不知道等级定几 | `05-twin-levels.md` |
| 不知道审计包写什么 | `06-audit.md` |
