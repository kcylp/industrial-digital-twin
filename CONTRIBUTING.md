# 参与贡献

感谢你愿意改进这个技能。它的设计目标是**给 AI Agent 执行**，所以改动有硬性约束。

---

## 提问题

用 [Issues](https://github.com/kcylp/industrial-digital-twin/issues) 提，请写清：

1. **你用的是哪个 Agent**（Claude Code / Codex / Kun / WorkBuddy）与版本
2. **哪一步出的问题**（能贴脚本名和退出码最好）
3. **你期望什么，实际什么**（附错误输出，不要只说"不工作"）
4. 如果和具体模型 / 场景有关：**拍了多少张照片、什么格式的资料、什么等级**

**不要**在 issue 里贴整个 GLB 文件或整份日志。给结论和关键几行就够。

---

## 改技能前的三条硬规矩

### 1. 不写工具名

技能正文同时给四家 Agent 用，它们 shell 工具名不一样（`Bash` / `shell`）。

| ✗ 错 | ✓ 对 |
|---|---|
| 用 Bash 跑脚本 | 执行 `python scripts/xxx.py` |
| 用 Read 读文件 | 读取该文件 |
| 用 Write 写文件 | 写入该文件 |

### 2. 判定必须能被 shell 验证

| ✗ 错 | ✓ 对 |
|---|---|
| 目视检查模型是否合理 | `python scripts/twin-gate.py --in model.glb --profile l2` |
| 精度要足够 | 尺寸误差 ≤ 2%（脚本判定） |
| 效果要真实 | FLIP ≤ 0.15（`twin_compare.py` 出报告） |

写在文档里的"看起来不错"，Agent 无法执行，也无法自证。

### 3. 不假设 MCP 存在

Kun 默认关 MCP，Codex 部分支持。任何依赖 MCP 的步骤，都必须有一个 Node/Python 直连的替代。

---

## 改文件的规矩

### 版本号

改动 `SKILL.md` 的 frontmatter `version` 时，同步改：

- `skill.json` 的 `version`
- `README.md` 的「版本」节
- `CHANGELOG.md` 加一条

### 新增 references

1. 在 `references/` 下建文件，命名 `<两位编号>-<kebab-case>.md`
2. **必须**把路径加进 `skill.json` 的 `assets[]`（Kun 只按这个清单加载）
3. 在 `SKILL.md` 的「路标表」加一行：什么情况下读它
4. 在 `README.md` 的「文档地图」加一行
5. 在 `docs/GUIDE.md` 的「附录 C · 目录导航」加一行

### 新增 scripts

1. 必须**纯 CLI**，不依赖任何 Agent API
2. 必须有 `--help`
3. 成功 / 失败用退出码区分（0 通过，1 判据不满足，2 参数错）
4. 输出 JSON 摘要，不要把完整数据打屏
5. 在 `README.md` 的「脚本一览」和 `docs/GUIDE.md` 的「附录 B」加一行

### `.ps1` 文件

- **必须有 UTF-8 BOM**（PowerShell 5.1 用 `-File` 运行时，没有 BOM 会按 GBK 解析中文而报错）
- **不能用 `??` 运算符**（5.1 不支持，整段解析失败）
- 写完后必须用 PS 5.1 和 PS 7 各解析一次

---

## 自检清单（提 PR 前逐项过）

```
□ SKILL.md 的 frontmatter 有 name 和 description
□ 正文里没有出现具体工具名（Bash/Read/Write/Agent 等）
□ 每个「判据」都对应一个可执行的脚本或命令
□ 每个脚本都有 --help，且能独立运行
□ 依赖 MCP 的步骤都有非 MCP 替代
□ skill.json 的 assets[] 列出了 references/ 下每一个文件
□ 在四个位置各装一遍，都能被识别
□ 同一任务在各端各跑一遍，产出的审计包结构一致
□ .ps1 都有 BOM，且没有 ??
□ CHANGELOG 有记录
```

四条命令能跑完算基本合格：

```powershell
# 1. 脚本语法
foreach ($f in Get-ChildItem scripts\*.py) { python -c "import ast,sys;ast.parse(open(sys.argv[1],encoding='utf-8').read())" $f.FullName }
foreach ($f in Get-ChildItem scripts\*.mjs, scripts\*.cjs) { node --check $f.FullName }

# 2. PowerShell 语法
foreach ($f in Get-ChildItem scripts\*.ps1, assets\*.ps1, docs\*.ps1) {
  $e = $null; [System.Management.Automation.Language.Parser]::ParseFile($f.FullName, [ref]$null, [ref]$e) | Out-Null
  if ($e.Count) { "$($f.Name): $($e[0].Message)" }
}

# 3. 资产清单一致性
python -c "import json,os;d=json.load(open('skill.json',encoding='utf-8'));a=set(d['assets']);b=set('references/'+f for f in os.listdir('references'));print('缺',sorted(a-b),'多',sorted(b-a))"

# 4. PDF 能重建
powershell -NoProfile -ExecutionPolicy Bypass -File docs/build-pdf.ps1
```

---

## 提交信息格式

```
<类型>: <一句话说明>

<正文：为什么改、怎么验证的>
```

类型：`feat` / `fix` / `docs` / `refactor` / `test` / `chore`

---

## 许可

提交代码即表示同意以 [MIT](LICENSE) 许可发布。
