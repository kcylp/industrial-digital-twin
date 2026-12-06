# 06 · 审计留痕规范

> 开源给外部使用的前提，是"任何结论都能回溯到证据"。
> 这不是合规负担，而是这个技能**区别于普通建模服务**的核心价值。
> 审计留痕：任何几何体都要能回答“你是从哪儿来的”。答不出来的一律标“示意”。

---

## 0. 为什么必须有

客户问：**"你这个模型，这个尺寸是哪儿来的？"**

如果你答不上来，或者只能答"我估计的"，那么这个模型在客户眼里就是一张漂亮的图，不能用于任何工程决策。

审计留痕要回答三件事：

1. **每个几何体从哪儿来？**（照片 / 图纸 / 手工 / 程序生成）
2. **每个数字有多准？**（实测 / 估计 / 未知）
3. **和资料不一致的地方在哪儿、为什么？**（偏差记录）

---

## 1. 审计包结构

项目根目录下建 `.collab/`（沿用公司并行开发流程的约定）：

```
.collab/
  state.json                 当前进度与每步判据结果（断点续跑）
  photo-inventory.csv        每张照片的采用/剔除与原因
  reconstruction-report.json 重建质量指标
  accuracy-statement.md      精度声明
  source-provenance.md       每个几何体的来源
  deviation-log.md           与资料的偏差及原因
```

---

## 2. state.json —— 断点续跑的核心

Agent 会中断（上下文满、任务被停、机器重启）。中断后要能知道"干到哪了"。

```json
{
  "project": "XX矿主排水泵房",
  "skill_version": "1.0.0",
  "level": "L2",
  "mode": "A",
  "started_at": "2026-11-20T09:00:00+08:00",
  "updated_at": "2026-11-22T16:30:00+08:00",
  "steps": {
    "wizard": {
      "status": "done",
      "result": { "mode": "A", "level": "L2", "source": "photo+drawing" }
    },
    "env_check": {
      "status": "done",
      "result": { "blender": "5.2.3", "node": "22.11.0", "missing": [] }
    },
    "photo_intake": {
      "status": "done",
      "result": { "total": 87, "kept": 71, "rejected": 16 }
    },
    "reconstruct": {
      "status": "done",
      "result": { "engine": "colmap", "registration_rate": 0.82, "reproj_error": 0.71 }
    },
    "scale_calibrate": {
      "status": "done",
      "result": { "scale_factor": 1.0234, "verify_error_pct": 1.1 }
    },
    "modeling": { "status": "in_progress", "note": "泵房主体完成，管路进行中" },
    "gate": { "status": "pending" },
    "validate": { "status": "pending" },
    "acceptance": { "status": "pending" }
  }
}
```

**规则**：

- 每完成一步，立即更新（不要攒着最后写）
- `status` 只有四种：`pending` / `in_progress` / `done` / `blocked`
- `blocked` 必须带 `reason`
- 中断后重开：先读 `state.json`，从第一个非 `done` 的步骤继续

**为什么不用聊天记录？** 聊天记录会丢（上下文压缩、会话结束）。文件不会。

---

## 3. photo-inventory.csv —— 每张照片的去向

```csv
path,width,height,focal_mm,iso,datetime,gps_lat,gps_lon,decision,reason
photos/DSC_0001.jpg,6000,4000,35,200,2026-11-20T10:12:33,,,keep,
photos/DSC_0002.jpg,6000,4000,35,200,2026-11-20T10:12:40,,,keep,
photos/DSC_0003.jpg,6000,4000,35,400,2026-11-20T10:13:05,,,reject,motion_blur
photos/DSC_0004.jpg,1080,720,35,800,2026-11-20T10:13:20,,,reject,resolution_too_low
photos/DSC_0005.jpg,6000,4000,70,200,2026-11-20T10:20:00,,,reject,focal_mismatch
```

`decision` 只有 `keep` / `reject`。
`reason` 用固定词表（便于统计）：

| reason | 含义 |
|---|---|
| `motion_blur` | 运动模糊 |
| `out_of_focus` | 失焦 |
| `resolution_too_low` | 分辨率不足 |
| `focal_mismatch` | 焦段不一致 |
| `backlit` | 逆光严重 |
| `occluded` | 遮挡严重 |
| `duplicate` | 重复/视差过小 |
| `unrelated` | 与本物体无关 |

---

## 4. reconstruction-report.json —— 重建质量

```json
{
  "engine": "colmap",
  "engine_version": "3.9.1",
  "input_photos": 71,
  "registered_cameras": 58,
  "registration_rate": 0.817,
  "reprojection_error_px": 0.71,
  "sparse_points": 128443,
  "dense_points": 8420193,
  "camera_model": "OPENCV",
  "single_camera": true,
  "scale": {
    "method": "marker",
    "marker_known_m": 2.0,
    "marker_measured_m": 1.954,
    "scale_factor": 1.0234,
    "verification": {
      "known_m": 5.0,
      "measured_m": 5.055,
      "error_pct": 1.1
    }
  },
  "coordinate_system": "local",
  "notes": "2 张照片因逆光剔除；北侧墙面纹理不足，重建有空洞，已用邻近纹理修补"
}
```

**判据落盘**：这些数字直接对应 L2 的验收条件，验收时不用重跑。

---

## 5. accuracy-statement.md —— 精度声明

这是给客户看的，必须用人话写清"哪些准、哪些不准"。

模板：

```markdown
# 精度声明

项目：XX矿主排水泵房数字孪生
等级：L2（静态孪生）
日期：2026-11-22

## 总体结论

关键尺寸误差 ≤ 2%，可用于空间规划与设备布局展示。
不可用于安装指导（安装需激光扫描，精度要求 ±5 mm）。

## 尺寸来源分类

| 类别 | 数量 | 说明 |
|---|---|---|
| 实测（标定物反推 + 图纸核对） | 18 项 | 误差 ≤ 2% |
| 图纸标注（甲方提供 K-201） | 12 项 | 采信图纸，误差取决于图纸 |
| 估计（按型号经验或对称推断） | 3 项 | 误差可能 > 5%，已标注 |
| 未知 | 1 项 | 泵体内部结构，不做表达 |

## 标定方式

现场放置 2 m 钢卷尺，与泵组同画面。标定后复测 5 m 管路间距，误差 1.1%。

## 已知偏差

- 东侧排水管走向：被泵体遮挡未拍到，按系统图推断，可能偏差 ≤ 30 cm
- 2 号泵电机外形：无铭牌照片，按同型号经验建，高度可能偏差 ≤ 5 cm

## 不可用范围

- 安装配合尺寸
- 结构承载力分析
- 任何需要 ±10 mm 精度的用途
```

---

## 6. source-provenance.md —— 每个几何体的来源

```markdown
# 几何体来源追溯

| 对象名 | 来源 | 具体依据 | 精度 |
|---|---|---|---|
| EQP_PUMP_WP01 | 照片重建 | DSC_0010–0045（35 张） | 实测 L2 |
| EQP_PUMP_WP02 | 照片重建 + 实例化 | 按 WP01 复制，间距实测 | 实测 L2 |
| EQP_PIPE_MAIN | 图纸 | K-201 系统图 | 采信图纸 |
| EQP_PIPE_BRANCH_E | 推断 | 系统图 + 对称假设 | 估计 |
| EQP_CABINET_ARRAY | 照片重建 | DSC_0060–0072 | 实测 L2 |
| EQP_CRANE_BEAM | 程序生成 | 工字梁标准截面 + 实测跨度 | 实测 L2 |
| EQP_VALVE_HANDLE | 手工 | 经验尺寸 | 示意 |
```

**四种来源，必须穷尽**：

| 来源 | 判定 |
|---|---|
| `照片重建` | 有照片 + 重建报告佐证 |
| `图纸` | 有图纸编号 |
| `手工` | 人工建的，需注明依据 |
| `程序生成` | 脚本/参数化生成，需注明参数来源 |

**规则**：找不到来源的，一律写 `推断`，并在 `accuracy-statement.md` 里列为估计项。

---

## 7. deviation-log.md —— 偏差记录

```markdown
# 偏差记录

| 日期 | 对象 | 资料说法 | 模型做法 | 原因 | 影响 |
|---|---|---|---|---|---|
| 2026-11-21 | 东侧排水管 | 系统图显示沿墙敷设 | 模型改为穿梁下方 | 现场照片显示墙上有障碍 | 走向偏差约 0.5 m |
| 2026-11-21 | 2号泵电机 | 图纸标注 H=1.2 m | 模型 H=1.25 m | 现场实测 1.25 m | 无 |
| 2026-11-22 | 集水坑 | 图纸未标 | 按现场照片补建 | 图纸缺失 | 尺寸为估计 |
```

**规则**：**任何**与资料不一致的地方，都必须记录，无论大小。这是审计的核心。

---

## 8. 完工检查

交付前逐项过：

| 检查 | 判据 |
|---|---|
| `state.json` | 所有步骤 `done`，无 `blocked` |
| `photo-inventory.csv` | 每张照片都有 decision |
| `reconstruction-report.json` | 有完整质量指标 + 标定 + 验证 |
| `accuracy-statement.md` | 分项列出实测/图纸/估计/未知 |
| `source-provenance.md` | 每个几何体都有来源 |
| `deviation-log.md` | 所有偏差已记录 |
| 一致性 | 上述文件之间数字一致（如 L2 声明与复测误差一致） |

**自动化**：`python scripts/twin-audit-package.py --project .` 检查完整性，产出摘要。

---

## 9. 与开源的关系

这份技能将来开源。审计包的意义：

1. **别人用你的技能，产出可被审计** —— 不然只是"又一个建模工具"
2. **出问题时能定位** —— 是资料问题、重建问题、还是建模问题
3. **经验可积累** —— 偏差记录多了，就知道哪类场景容易出什么错

所以审计包不是"给客户看的额外文档"，是**技能本身的一部分**。
