# Cycles 离线照片级渲染（Blender 5.2 LTS，无界面）。只读源 .blend：不保存、不改原文件。
# blender -b scene.blend --python-exit-code 1 --python twin_render.py -- --out renders [选项]
#   --preset preview|standard|hero   采样档（默认 standard）
#   --shots SHOT_A,SHOT_B            只渲这些机位（默认全部 SHOT_* 相机；PANO 型相机自动出 2:1 全景）
#   --res 1920x1080                  覆盖分辨率（全景取宽度，高=宽/2）
#   --view "AgX" | "Khronos PBR Neutral" | "ACES 2.0" | "Standard"   色调（默认 AgX）
#   --look "AgX - Base Contrast"     --exposure 0.0（档）
#   --device auto|gpu|cpu            auto=有可用 GPU 用 GPU，否则 CPU
#   --exr                            额外输出多层 EXR（含深度/法线/漫反射色等通道，供后期）
#   --anim                           对带关键帧的机位输出 H.264 MP4（浏览器可直接播放）
#   --profile-only                   只写 render-profile.json（给实时端对齐用），不渲染
#   --probe                          只打印可用渲染设备
#   --benchmark                      硬件测速：每个机位实测吞吐与内存，估算各档位/分辨率耗时，写 render-capability.json，不出正式图
#   --best-effort --budget-min 20    先测速，再按“每张图不超过 N 分钟、不超显存”自动挑能达到的最高档并渲染
#   --hardware render-hardware.json  twin-render-check.ps1 的结果（显存/内存），用于判断放不放得下
import bpy, sys, os, json, time, math, hashlib
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def opt(k, d=None):
    return argv[argv.index(k) + 1] if k in argv else d
flag = lambda k: k in argv
sc = bpy.context.scene
cy = sc.cycles

def pick_device(want):
    prefs = bpy.context.preferences.addons['cycles'].preferences
    if want == 'cpu':
        cy.device = 'CPU'; return 'CPU'
    for t in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI', 'METAL'):
        try:
            prefs.compute_device_type = t
        except TypeError:
            continue
        prefs.refresh_devices()
        gpus = [d for d in prefs.devices if d.type == t]
        if gpus:
            for d in prefs.devices: d.use = d.type == t
            cy.device = 'GPU'
            return t + ':' + ','.join(d.name for d in gpus)
    if want == 'gpu':
        print('TWIN_RENDER 未找到可用 GPU（驱动/HIP/OptiX 运行库缺失），已回落 CPU')
    cy.device = 'CPU'; return 'CPU'

if flag('--probe'):
    print('TWIN_RENDER_DEVICE ' + pick_device('auto')); sys.exit(0)

PRESETS = {  # samples 上限 / 自适应噪点阈值 / 最少采样 / 分辨率百分比
    'preview':  dict(samples=64,   threshold=0.10,  min_samples=0,  pct=50),
    'standard': dict(samples=512,  threshold=0.02,  min_samples=32, pct=100),
    'hero':     dict(samples=2048, threshold=0.005, min_samples=64, pct=100),
}
preset = opt('--preset', 'standard'); P = PRESETS[preset]
if opt('--res'): P = dict(P, pct=100)          # 明确给了分辨率就按原尺寸出，不再按预设缩放
out_dir = os.path.abspath(opt('--out', bpy.path.abspath('//renders')))
os.makedirs(out_dir, exist_ok=True)

# 色彩：glTF 规定线性 Rec.709/sRGB，工作空间若被改成 ACEScg/Rec.2020，导出的 GLB 会偏色
ws = bpy.data.colorspace.working_space
if ws != 'Linear Rec.709':
    print('TWIN_RENDER WARNING 工作色彩空间为 ' + ws + '：离线图可用，但与 glTF/实时端不一致')
vs = sc.view_settings
vs.view_transform = opt('--view', 'AgX')
look = opt('--look', None)
vs.look = look if look else 'None'
vs.exposure = float(opt('--exposure', vs.exposure))
sc.display_settings.display_device = 'sRGB'

def v3(v): return [round(float(x), 5) for x in v]
def to_y_up(v): return [v[0], v[2], -v[1]]           # Blender Z-up → glTF/three Y-up
def cam_fov_v(cam, w, h):
    d = cam.data
    fit = d.sensor_fit if d.sensor_fit != 'AUTO' else ('HORIZONTAL' if w >= h else 'VERTICAL')
    if fit == 'HORIZONTAL':
        fh = 2 * math.atan(d.sensor_width / 2 / d.lens); return math.degrees(2 * math.atan(math.tan(fh / 2) * h / w))
    sens = d.sensor_height if d.sensor_fit == 'VERTICAL' else d.sensor_width
    return math.degrees(2 * math.atan(sens / 2 / d.lens))

def profile():
    from mathutils import Matrix, Vector
    C = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))
    tm = {'Khronos PBR Neutral': ('NeutralToneMapping', True), 'AgX': ('AgXToneMapping', False),
          'Standard': ('NoToneMapping', True), 'ACES 1.3': ('ACESFilmicToneMapping', False),
          'ACES 2.0': ('ACESFilmicToneMapping', False), 'Filmic': ('ACESFilmicToneMapping', False)}
    name, exact = tm.get(vs.view_transform, ('ACESFilmicToneMapping', False))
    prof = {'schemaVersion': '1.0.0', 'source': bpy.path.basename(bpy.data.filepath),
            'toneMapping': name, 'toneMappingExact': exact and vs.look in ('None', ''),
            'toneMappingExposure': round(2 ** vs.exposure, 5), 'blenderView': vs.view_transform, 'blenderLook': vs.look,
            'workingSpace': ws, 'environment': None, 'suns': [], 'shots': []}
    w = sc.world
    if w and w.node_tree:
        envs = [n for n in w.node_tree.nodes if n.type == 'TEX_ENVIRONMENT' and n.image]
        bgs = [n for n in w.node_tree.nodes if n.type == 'BACKGROUND']
        maps = [n for n in w.node_tree.nodes if n.type == 'MAPPING']
        if envs:
            rz = maps[0].inputs['Rotation'].default_value[2] if maps else 0.0
            prof['environment'] = {'file': bpy.path.basename(envs[0].image.filepath),
                'intensity': round(bgs[0].inputs['Strength'].default_value, 5) if bgs else 1.0,
                'rotationY': round(-rz, 6)}   # Blender 世界绕 Z 转 θ ⇔ three scene.environmentRotation.y = -θ（已实测）
    for o in sc.objects:
        if o.type == 'LIGHT' and o.data.type == 'SUN':
            d = (o.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
            if o.data.use_temperature: print('TWIN_RENDER WARNING ' + o.name + ' 用了色温：实时端只拿到 color，请改用颜色')
            prof['suns'].append({'name': o.name, 'direction': v3(to_y_up(d)), 'intensity': round(o.data.energy, 5),
                                 'color': v3(o.data.color), 'angleDeg': round(math.degrees(o.data.angle), 3), 'castShadow': o.data.use_shadow})
    W, H = sc.render.resolution_x, sc.render.resolution_y
    for o in sorted(sc.objects, key=lambda x: x.name):
        if o.type == 'CAMERA' and o.name.startswith('SHOT_') and o.data.type == 'PERSP':
            R = C @ o.matrix_world.to_3x3().normalized()
            prof['shots'].append({'name': o.name, 'position': v3(C @ o.matrix_world.translation),
                'quaternion': v3([R.to_quaternion()[i] for i in (1, 2, 3, 0)]),   # three 顺序 x,y,z,w
                'fov': round(cam_fov_v(o, W, H), 5), 'aspect': round(W / H, 6), 'near': o.data.clip_start, 'far': o.data.clip_end})
    return prof

prof = profile()
with open(os.path.join(out_dir, 'render-profile.json'), 'w', encoding='utf-8') as f:
    json.dump(prof, f, ensure_ascii=False, indent=2)
if flag('--profile-only'):
    print('TWIN_PROFILE_OK ' + os.path.join(out_dir, 'render-profile.json')); sys.exit(0)

sc.render.engine = 'CYCLES'
device = pick_device(opt('--device', 'auto'))
cy.samples = P['samples']; cy.use_adaptive_sampling = True
cy.adaptive_threshold = P['threshold']; cy.adaptive_min_samples = P['min_samples']
cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'
cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; cy.denoising_prefilter = 'ACCURATE'
cy.denoising_use_gpu = device != 'CPU'
sc.render.film_transparent = False
sc.render.use_texture_cache = True; sc.render.use_auto_generate_texture_cache = True   # 5.2 新增，贴图多的大场景省内存
sc.render.resolution_percentage = P['pct']
if opt('--res'):
    rx, ry = (int(x) for x in opt('--res').split('x')); sc.render.resolution_x, sc.render.resolution_y = rx, ry
base_res = (sc.render.resolution_x, sc.render.resolution_y)

# ---------- 硬件测速 / 最大努力 ----------
import re
MEM = []
bpy.app.handlers.render_stats.append(lambda s: MEM.append(s))
def peak_mb():
    v = 0.0
    for s in MEM:
        for num, unit in re.findall(r'Mem:\s*([\d.]+)([MG])', s):
            v = max(v, float(num) * (1024 if unit == 'G' else 1))
    return v
def load_hw():
    for p in (opt('--hardware'), os.path.join(out_dir, 'render-hardware.json'), os.path.abspath('render-hardware.json')):
        if p and os.path.exists(p):
            with open(p, encoding='utf-8-sig') as f: return json.load(f)
    return None
def targets(pano):   # 按机位画幅比例给出候选分辨率（全景固定 2:1）
    if pano: return [('4K全景', 4096, 2048), ('8K全景', 8192, 4096)]
    ar = base_res[1] / base_res[0]
    return [('%dx%d' % (w, round(w * ar / 2) * 2), w, round(w * ar / 2) * 2) for w in (1280, 1920, 3840)]
QUALITY = ['hero', 'standard', 'preview']
def timed(samples, pct):
    cy.samples = samples; sc.render.resolution_percentage = pct
    MEM.clear(); t = time.time(); bpy.ops.render.render(write_still=False); return time.time() - t, peak_mb()
def benchmark(cams, device):
    hw = load_hw() or {}
    vram_mb = max([g.get('vramGB', 0) for g in hw.get('gpus', [])] or [0]) * 1024
    ram_mb = (hw.get('ramGB') or 0) * 1024
    limit_mb = (0.85 * vram_mb if device != 'CPU' else 0.7 * ram_mb) or None
    cy.use_adaptive_sampling = False; cy.use_denoising = False
    out = {'device': device, 'limitMB': round(limit_mb) if limit_mb else None, 'shots': []}
    for cam in cams:
        sc.camera = cam; pano = cam.data.type == 'PANO'
        sc.render.resolution_x = base_res[0]; sc.render.resolution_y = base_res[0] // 2 if pano else base_res[1]
        timed(1, 10)                                   # 预热：首次会编译/加载 GPU 内核
        pa, pb = 25, 50
        px = lambda p: (sc.render.resolution_x * p / 100) * (sc.render.resolution_y * p / 100)
        t1a, m1 = timed(1, pa); t1b, _ = timed(1, pb)
        for n in (9, 33, 129, 513):                    # 采样数逐级加大，直到计时差 ≥ 2 秒，避免计时噪声
            tn, m9 = timed(n, pb)
            if tn - t1b >= 2.0: break
        per = max((tn - t1b) / (n - 1), 1e-6) / px(pb)  # 每像素每采样秒数
        over = max(t1b - per * px(pb), 0.0)             # 同步/建 BVH 等固定开销
        cy.use_denoising = True; tda, _ = timed(1, pa); tdb, _ = timed(1, pb); cy.use_denoising = False
        da, db = max(tda - t1a, 0.0), max(tdb - t1b, 0.0)   # 两档分辨率拆出降噪的固定开销与每像素开销
        den = max((db - da) / (px(pb) - px(pa)), 0.0); den0 = max(da - den * px(pa), 0.0)
        scene_mb = max(m1, m9)
        rows = []
        for label, w, h in targets(pano):
            for q in QUALITY:
                est = 1.15 * (over + per * PRESETS[q]['samples'] * w * h + den0 + den * w * h)   # 留 15% 余量（存盘、调度）
                need = scene_mb + w * h * 64 / 1048576       # 场景 + 帧缓冲（合成/反照率/法线/降噪）
                rows.append({'target': label, 'w': w, 'h': h, 'preset': q, 'estSeconds': round(est, 1),
                             'estMB': round(need), 'fits': (need <= limit_mb) if limit_mb else None})
        out['shots'].append({'shot': cam.name, 'panorama': pano, 'sceneMB': round(scene_mb), 'nsPerSppPixel': round(per * 1e9, 2),
                             'syncSeconds': round(over, 2), 'denoiseSecPerMP': round(den * 1e6, 2), 'estimates': rows})
    sc.render.resolution_x, sc.render.resolution_y = base_res
    return out
def fmt_t(s):
    return ('%d 秒' % s) if s < 90 else ('%.1f 分钟' % (s / 60)) if s < 5400 else ('%.1f 小时' % (s / 3600))
def report(cap, budget_s):
    for sh in cap['shots']:
        print('—— 机位 %s（场景约 %d MB，%s）' % (sh['shot'], sh['sceneMB'], cap['device']))
        for r in sh['estimates']:
            ok_mem = r['fits'] is not False
            ok_t = budget_s is None or r['estSeconds'] <= budget_s
            mark = '可以' if ok_mem and ok_t else ('超显存/内存' if not ok_mem else '超出时间预算')
            print('   %-10s %-8s 约 %-10s 需 %5d MB   %s' % (r['target'], r['preset'], fmt_t(r['estSeconds']), r['estMB'], mark))
def choose(sh, budget_s):   # 先在 hero/standard 里按分辨率从高到低挑；都不行才退到 preview（preview 只当兜底，不当成品）
    res = [t[0] for t in reversed(targets(sh['panorama']))]
    order = [(l, q) for l in res for q in ('hero', 'standard')] + [(l, 'preview') for l in res]
    for label, q in order:
        r = next(x for x in sh['estimates'] if x['target'] == label and x['preset'] == q)
        if r['fits'] is not False and (budget_s is None or r['estSeconds'] <= budget_s): return r
    return None

want = opt('--shots')
shots = [o for o in sc.objects if o.type == 'CAMERA' and o.name.startswith('SHOT_') and (not want or o.name in want.split(','))]
shots.sort(key=lambda o: o.name)
if not shots:
    print('TWIN_RENDER FAILED 没有 SHOT_* 相机。在 Blender 里放相机并命名 SHOT_<用途>，如 SHOT_MAIN'); sys.exit(1)
budget_s = float(opt('--budget-min')) * 60 if opt('--budget-min') else None
plan = {}
if flag('--benchmark') or flag('--best-effort'):
    cap = benchmark(shots, device)
    cap['budgetSeconds'] = budget_s; cap['note'] = '估算为上限：正式渲染开启自适应采样，通常更快；首帧另含少量降噪时间'
    with open(os.path.join(out_dir, 'render-capability.json'), 'w', encoding='utf-8') as f:
        json.dump(cap, f, ensure_ascii=False, indent=2)
    report(cap, budget_s)
    if flag('--benchmark'):
        print('TWIN_BENCH_OK ' + os.path.join(out_dir, 'render-capability.json')); sys.exit(0)
    for sh in cap['shots']:
        r = choose(sh, budget_s)
        if not r:   # 最大努力：预算/显存都不够时仍出最低档，并明说
            r = next(x for x in sh['estimates'] if x['target'] == targets(sh['panorama'])[0][0] and x['preset'] == 'preview')
            print('TWIN_RENDER WARNING %s 在预算内达不到任何档位，按最低档 %s/%s 出图（约 %s）' % (sh['shot'], r['target'], r['preset'], fmt_t(r['estSeconds'])))
        plan[sh['shot']] = r
        print('TWIN_PLAN %s -> %s %s，预计 ≤ %s' % (sh['shot'], r['target'], r['preset'], fmt_t(r['estSeconds'])))

def set_still(fmt):
    ims = sc.render.image_settings
    if fmt == 'PNG':
        ims.media_type = 'IMAGE'; ims.file_format = 'PNG'; ims.color_mode = 'RGB'; ims.color_depth = '16'; ims.compression = 15
    else:
        ims.media_type = 'MULTI_LAYER_IMAGE'; ims.file_format = 'OPEN_EXR_MULTILAYER'; ims.color_depth = '32'; ims.exr_codec = 'ZIP'

if flag('--exr'):
    vl = bpy.context.view_layer
    vl.use_pass_z = vl.use_pass_normal = vl.use_pass_diffuse_color = vl.use_pass_glossy_color = True
    vl.use_pass_object_index = vl.use_pass_mist = True

results = []
for cam in shots:
    sc.camera = cam
    pano = cam.data.type == 'PANO'
    sc.render.resolution_x = base_res[0]; sc.render.resolution_y = base_res[0] // 2 if pano else base_res[1]
    Q = P
    if cam.name in plan:
        r = plan[cam.name]; Q = dict(PRESETS[r['preset']], pct=100)
        sc.render.resolution_x, sc.render.resolution_y = r['w'], r['h']
    cy.samples = Q['samples']; cy.use_adaptive_sampling = True
    cy.adaptive_threshold = Q['threshold']; cy.adaptive_min_samples = Q['min_samples']
    cy.use_denoising = True; sc.render.resolution_percentage = Q['pct']
    cy.use_guiding = device == 'CPU' and Q['samples'] >= 2048   # 路径引导只在 CPU 上生效，hero 档对室内/难照明场景收益最大
    animated = bool(cam.animation_data and cam.animation_data.action)
    t0 = time.time()
    if flag('--anim') and animated:
        ims = sc.render.image_settings
        ims.media_type = 'VIDEO'; ims.file_format = 'FFMPEG'
        sc.render.ffmpeg.format = 'MPEG4'; sc.render.ffmpeg.codec = 'H264'
        sc.render.ffmpeg.constant_rate_factor = 'HIGH'; sc.render.ffmpeg.ffmpeg_preset = 'GOOD'
        sc.render.filepath = os.path.join(out_dir, cam.name + '_')
        bpy.ops.render.render(animation=True)
        files = [f for f in os.listdir(out_dir) if f.startswith(cam.name + '_') and f.endswith('.mp4')]
        results.append({'shot': cam.name, 'video': files, 'frames': [sc.frame_start, sc.frame_end], 'fps': sc.render.fps, 'seconds': round(time.time() - t0, 1)})
        continue
    bpy.ops.render.render(write_still=False)
    rr = bpy.data.images['Render Result']
    png = os.path.join(out_dir, cam.name + '.png')
    set_still('PNG'); rr.save_render(filepath=png, scene=sc)
    item = {'shot': cam.name, 'png': os.path.basename(png), 'panorama': pano,
            'res': [sc.render.resolution_x * Q['pct'] // 100, sc.render.resolution_y * Q['pct'] // 100], 'samples': Q['samples'],
            'lensMM': None if pano else cam.data.lens, 'sensorMM': cam.data.sensor_width,
            'seconds': round(time.time() - t0, 1),
            'sha256': hashlib.sha256(open(png, 'rb').read()).hexdigest()[:16]}
    if flag('--exr'):
        exr = os.path.join(out_dir, cam.name + '_layers.exr'); set_still('EXR'); rr.save_render(filepath=exr, scene=sc)
        item['exr'] = os.path.basename(exr)
    results.append(item)
    print('TWIN_RENDER_SHOT ' + json.dumps(item, ensure_ascii=False))

manifest = {'blender': bpy.app.version_string, 'device': device, 'preset': preset, 'samples': P['samples'],
            'adaptiveThreshold': P['threshold'], 'denoiser': 'OIDN', 'view': vs.view_transform, 'look': vs.look,
            'exposure': vs.exposure, 'workingSpace': ws, 'source': bpy.data.filepath, 'shots': results}
with open(os.path.join(out_dir, 'render.manifest.json'), 'w', encoding='utf-8') as f:
    json.dump(manifest, f, ensure_ascii=False, indent=2)
print('TWIN_RENDER_OK ' + out_dir + ' (' + str(len(results)) + ' shots, ' + device + ')')
