# ============================================================================
#  GUIDE.pdf 生成脚本 —— 把 docs/GUIDE.md 转成 A4 排版的 PDF
#
#  用法：
#      powershell -NoProfile -ExecutionPolicy Bypass -File docs/build-pdf.ps1
#
#  依赖（都会自动探测）：
#      1. Python 3.10+ 与 `markdown` 包      -> pip install markdown
#      2. Microsoft Edge 或 Google Chrome     -> 用 --headless --print-to-pdf
#
#  产出：
#      docs/GUIDE.html   中间产物（可单独用浏览器打开）
#      docs/GUIDE.pdf    交付物
#
#  设计说明：
#      - 中文字体走「微软雅黑 / 思源黑体 / Noto Sans CJK」降级链，避免方块字
#      - 代码块不加背景色，黑白打印机也能看清
#      - A4、2cm 页边距、表格自动换行
# ============================================================================
param(
    [string]$Source = (Join-Path $PSScriptRoot 'GUIDE.md'),
    [string]$Output = (Join-Path $PSScriptRoot 'GUIDE.pdf')
)

$ErrorActionPreference = 'Stop'

function Find-Python {
    foreach ($c in @('D:\DevTools\Python313\python.exe', 'python', 'py')) {
        try {
            $null = & $c -c "import sys; print(sys.version_info.major)" 2>$null
            if ($LASTEXITCODE -eq 0) { return $c }
        } catch { }
    }
    throw '找不到 Python。请安装 Python 3.10+ 并加入 PATH。'
}

function Find-Browsers {
    # 返回全部候选，按优先级：Chrome 优先（Edge 在某些机器上会打印 QQBrowser 干扰信息到 stderr）
    $cands = @(
        "$env:ProgramFiles\Google\Chrome\Application\chrome.exe",
        "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe",
        "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe",
        "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe",
        "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe"
    )
    $found = @()
    foreach ($c in $cands) { if (Test-Path $c) { $found += $c } }
    if ($found.Count -eq 0) { throw '找不到 Edge 或 Chrome。请安装其一，或手动用浏览器打印为 PDF。' }
    return $found
}

$python = Find-Python
$browsers = Find-Browsers

if (-not (Test-Path $Source)) { throw "找不到 $Source" }

$html = [IO.Path]::ChangeExtension($Source, '.html')

Write-Host '== 1/3  Markdown -> HTML ==' -ForegroundColor Cyan
$py = @'
import sys, pathlib, re
try:
    import markdown
except ImportError:
    sys.exit("缺少 markdown 包：pip install markdown")

src, dst = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
text = src.read_text(encoding="utf-8")

# 目录里的中文锚点先不动；markdown 的 toc 扩展会生成 id
# toc 用默认 slugify（与 GitHub 锚点规则一致：小写、去标点、空格转连字符、保留中文）
md = markdown.Markdown(extensions=["extra", "tables", "fenced_code", "toc", "sane_lists"])
body = md.convert(text)

css = """
@page { size: A4; margin: 18mm 16mm 18mm 16mm; }
* { box-sizing: border-box; }
body {
  font-family: "Microsoft YaHei", "PingFang SC", "Source Han Sans SC", "Noto Sans CJK SC", sans-serif;
  font-size: 10.5pt; line-height: 1.72; color: #1b1f24; margin: 0;
  -webkit-print-color-adjust: exact; print-color-adjust: exact;
}
h1 { font-size: 21pt; border-bottom: 2.5pt solid #1b4a72; padding-bottom: 7pt;
     margin: 0 0 14pt; page-break-after: avoid; color: #14283d; }
h2 { font-size: 15pt; margin: 20pt 0 8pt; padding-left: 7pt; border-left: 4pt solid #1b4a72;
     page-break-after: avoid; color: #14283d; }
h3 { font-size: 12pt; margin: 14pt 0 6pt; page-break-after: avoid; color: #1b4a72; }
h4 { font-size: 11pt; margin: 11pt 0 5pt; page-break-after: avoid; color: #44515f; }
p { margin: 6pt 0; text-align: justify; }
ul, ol { margin: 6pt 0 6pt 0; padding-left: 18pt; }
li { margin: 3pt 0; }
code {
  font-family: "Cascadia Mono", Consolas, "Courier New", monospace; font-size: 9pt;
  background: #f2f4f6; padding: 1pt 3pt; border-radius: 2pt; color: #0f3c5f;
  word-break: break-all;
}
pre {
  background: #f7f8fa; border: 0.6pt solid #d7dce2; border-left: 3pt solid #1b4a72;
  padding: 8pt 10pt; overflow-wrap: break-word; white-space: pre-wrap;
  page-break-inside: avoid; margin: 8pt 0; border-radius: 2pt;
}
pre code { background: none; padding: 0; font-size: 8.6pt; line-height: 1.5; word-break: normal; }
table {
  border-collapse: collapse; width: 100%; margin: 8pt 0; font-size: 9.4pt;
  page-break-inside: auto;
}
th, td { border: 0.6pt solid #c9cfd6; padding: 4pt 6pt; text-align: left; vertical-align: top;
         overflow-wrap: break-word; }
th { background: #e9eef3; font-weight: 600; color: #14283d; }
tr { page-break-inside: avoid; }
tr:nth-child(even) td { background: #fafbfc; }
blockquote {
  margin: 8pt 0; padding: 6pt 10pt; background: #f4f7fa;
  border-left: 3pt solid #6f8aa4; color: #3a464f; font-size: 10pt;
}
blockquote p { margin: 2pt 0; }
hr { border: none; border-top: 0.6pt solid #d0d6dc; margin: 14pt 0; }
a { color: #1264a3; text-decoration: none; }
strong { color: #0d2c44; }
h1, h2 { string-set: chapter content(); }
"""

html = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>工业数字孪生 SKILL · 安装与使用完全手册</title>
<style>{css}</style></head>
<body>{body}</body></html>
"""
dst.write_text(html, encoding="utf-8")
print(f"HTML written: {dst}  ({len(html):,} chars)")
'@

$tmp = Join-Path $env:TEMP 'md2html_guide.py'
Set-Content -Path $tmp -Value $py -Encoding utf8
& $python -I $tmp $Source $html
if ($LASTEXITCODE -ne 0) { throw 'Markdown 转 HTML 失败' }

Write-Host '== 2/3  HTML -> PDF（headless 浏览器） ==' -ForegroundColor Cyan
if (Test-Path $Output) { Remove-Item $Output -Force }

$uri = ([Uri]$html).AbsoluteUri
$ok = $false
foreach ($browser in $browsers) {
    $profile = Join-Path $env:TEMP ('pdf-profile-' + [guid]::NewGuid().ToString('N'))
    Write-Host ("  尝试: " + (Split-Path $browser -Leaf))
    # stderr 一律丢弃：Edge 会打印 QQBrowser 探测告警，被 PowerShell 当成终止错误
    $null = & $browser --headless=new --disable-gpu --no-pdf-header-footer `
        --user-data-dir="$profile" `
        ("--print-to-pdf=" + $Output) $uri 2>&1

    # 浏览器可能在文件写完之前就返回（或转发给已有实例后立即退出），
    # 所以必须轮询等待文件出现并稳定，不能只看一次。
    $deadline = (Get-Date).AddSeconds(40)
    $lastSize = -1
    while ((Get-Date) -lt $deadline) {
        Start-Sleep -Milliseconds 400
        if (Test-Path $Output) {
            $size = (Get-Item $Output -ErrorAction SilentlyContinue).Length
            if ($size -gt 20000 -and $size -eq $lastSize) { $ok = $true; break }
            $lastSize = $size
        }
    }
    Remove-Item -Recurse -Force $profile -ErrorAction SilentlyContinue
    if ($ok) { break }
    if (Test-Path $Output) { Remove-Item $Output -Force -ErrorAction SilentlyContinue }
}

if (-not $ok) { throw 'PDF 生成失败。可手动用浏览器打开 GUIDE.html 后打印为 PDF。' }

Write-Host '== 3/3  校验 ==' -ForegroundColor Cyan
$size = (Get-Item $Output).Length
Write-Host ("  PDF: {0}" -f $Output)
Write-Host ("  大小: {0:N0} KB" -f ($size / 1KB))
if ($size -lt 20000) { Write-Warning '  PDF 偏小，可能排版异常，请目视检查' }
Write-Host '  完成。' -ForegroundColor Green
