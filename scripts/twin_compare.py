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
