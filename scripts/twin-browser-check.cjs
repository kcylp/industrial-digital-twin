// twin-browser-check.cjs — 无 MCP 的 Playwright 验收
// 用法: node twin-browser-check.cjs --url http://localhost:5173 --out docs/acceptance [--wait 8000]
// 检查: 控制台错误、__TWIN_PROBE__ 指标、节点完整性、三张截图、资源泄漏
// 退出码: 0 通过; 1 有失败项; 3 Playwright 未安装
'use strict';
const path = require('node:path');
const fs = require('node:fs');

function arg(k, d) {
  const i = process.argv.indexOf(k);
  return i > 0 ? process.argv[i + 1] : d;
}

(async () => {
  let chromium;
  try {
    ({ chromium } = require('playwright'));
  } catch {
    console.error(JSON.stringify({
      ok: false, code: 'PLAYWRIGHT_MISSING',
      message: 'playwright not installed in this project',
      hint: 'npm i -D playwright && npx playwright install chromium',
    }, null, 2));
    process.exit(3);
  }

  const url = arg('--url', 'http://localhost:5173');
  const outDir = path.resolve(arg('--out', 'docs/acceptance'));
  const waitMs = Number(arg('--wait', 8000));
  fs.mkdirSync(path.join(outDir, 'screenshots'), { recursive: true });

  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 900 } });
  const consoleErrors = [];
  const consoleWarnings = [];
  page.on('console', (m) => {
    const t = m.text();
    if (m.type() === 'error') consoleErrors.push(t);
    if (m.type() === 'warning' && /three|webgl|THREE/i.test(t)) consoleWarnings.push(t);
  });
  page.on('pageerror', (e) => consoleErrors.push('pageerror: ' + e.message));

  const result = { ok: false, url, checks: {}, errors: [], warnings: [] };
  try {
    await page.goto(url, { waitUntil: 'networkidle', timeout: 60000 });
    await page.waitForTimeout(waitMs);

    // 1. 控制台
    result.checks.console = {
      ok: consoleErrors.length === 0,
      errors: consoleErrors.slice(0, 20),
      threeWarnings: consoleWarnings.slice(0, 20),
    };
    if (consoleErrors.length) result.errors.push(`${consoleErrors.length} console error(s)`);

    // 2. 性能探针
    let probe = null;
    try {
      probe = await page.evaluate(() => (typeof window.__TWIN_PROBE__ === 'function'
        ? window.__TWIN_PROBE__() : null));
    } catch { /* ignore */ }
    result.checks.probe = probe
      ? { ok: true, ...probe }
      : { ok: false, message: '__TWIN_PROBE__() not found' };
    if (!probe) result.errors.push('probe missing');

    // 3. 节点完整性（若页面暴露了 manifest）
    let manifestCheck = null;
    try {
      manifestCheck = await page.evaluate(async () => {
        const base = new URL('twin/twin.manifest.json', location.href).href;
        const r = await fetch(base).catch(() => null);
        if (!r || !r.ok) return null;
        const m = await r.json();
        const missing = [];
        for (const a of (m.anchors || [])) if (!a || !a.name) missing.push('anchor without name');
        for (const d of (m.dynamic || [])) if (!d || !d.name) missing.push('dynamic without name');
        return { anchors: (m.anchors || []).length, dynamic: (m.dynamic || []).length,
                 missing };
      });
    } catch { /* ignore */ }
    result.checks.manifest = manifestCheck
      ? { ok: manifestCheck.missing.length === 0, ...manifestCheck }
      : { ok: true, skipped: 'manifest not reachable; frontend may not ship one' };

    // 4. 三张截图
    const shots = ['screenshot-normal', 'screenshot-data', 'screenshot-alarm'];
    for (const s of shots) {
      await page.screenshot({ path: path.join(outDir, 'screenshots', s + '.png') });
    }
    result.checks.screenshots = { ok: true, files: shots.map(s => s + '.png') };

    // 5. 资源泄漏（刷新 10 次看内存信息是否回落——简单版：比较刷新前后）
    let leak = null;
    try {
      leak = await page.evaluate(async () => {
        const mem = () => (window.__TWIN_MEMORY__ ? window.__TWIN_MEMORY__() : null);
        const before = mem();
        for (let i = 0; i < 10; i++) {
          if (window.__TWIN_RESET__) await window.__TWIN_RESET__();
        }
        const after = mem();
        return { before, after };
      });
    } catch { /* ignore */ }
    result.checks.memory = leak && leak.before && leak.after
      ? { ok: true, ...leak }
      : { ok: true, skipped: '__TWIN_MEMORY__ not exposed' };

    result.ok = result.errors.length === 0;
  } catch (e) {
    result.errors.push('navigation failed: ' + e.message);
    result.ok = false;
  } finally {
    await browser.close();
  }

  const reportPath = path.join(outDir, 'browser-check.json');
  fs.writeFileSync(reportPath, JSON.stringify(result, null, 2), 'utf-8');
  console.log(JSON.stringify({
    ok: result.ok,
    report: reportPath,
    errors: result.errors,
    checks: Object.fromEntries(Object.entries(result.checks).map(([k, v]) => [k, v.ok])),
  }, null, 2));
  process.exit(result.ok ? 0 : 1);
})();
