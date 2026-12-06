# 静态光照烘焙 → lightmap（Blender 5.2 + Cycles）。不改源文件：结果另存为 --out-blend。
# blender -b scene.blend --python-exit-code 1 --python twin_bake_lightmap.py -- --out-blend baked.blend --maps public/twin/lightmaps
#   --mode indirect|full   indirect（默认）= 天空光 + 全部反弹 + 非太阳灯；太阳直射留给运行端实时光（带阴影，可与宿主灯光共存）
#                          full = 全部光照烘进去，运行端静态物体不再需要灯（只适合我们自己掌控灯光的独立页面）
#   --texel 24             每米像素数（默认 24），--min 64 --max 1024 尺寸上下限（2 的幂）
#   --samples 512          烘焙采样，--smooth 1.0 平滑半径（像素，0=关），--device auto|gpu|cpu
#   --only ENV_,BLD_       只烘这些前缀（默认 SITE_/BLD_/LVL_/RM_/ENV_/EQP_ 下的静态网格）
# 规则：动态件（__ROT/__MOV/__FLOW/__STATUS）、关联复制共享网格、透射材质（玻璃）一律跳过——它们靠环境光 + 实时光。
# 产物：<maps>/<对象名>.hdr（线性，Radiance RGBE）+ <maps>/lightmaps.json；对象 extras 写 twin_lightmap / twin_lightmap_intensity。
import bpy, sys, os, re, json, math, time
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
mode = opt('--mode', 'indirect'); texel = float(opt('--texel', 24))
lo, hi = int(opt('--min', 64)), int(opt('--max', 1024)); samples = int(opt('--samples', 512)); smooth = float(opt('--smooth', 1.0))
maps = os.path.abspath(opt('--maps', bpy.path.abspath('//lightmaps')))
out_blend = os.path.abspath(opt('--out-blend', ''))
if not out_blend or os.path.normcase(out_blend) == os.path.normcase(os.path.abspath(bpy.data.filepath)):
    print('TWIN_BAKE FAILED 必须用 --out-blend 指定新文件，不覆盖源 .blend'); sys.exit(1)
prefixes = tuple(opt('--only', 'SITE_,BLD_,LVL_,RM_,ENV_,EQP_').split(','))
DYN = re.compile(r'__(STATUS|ROT_[XYZ]|MOV_[XYZ]|FLOW_[UV])$')
LM_UV = 'UVLightmap'
INTENSITY = math.pi    # Cycles 漫反射光照通道（不含颜色）= 辐照度/π；three 的 lightMap 按辐照度解释，故乘 π（已实测）
sc = bpy.context.scene; cy = sc.cycles; vl = bpy.context.view_layer
os.makedirs(maps, exist_ok=True)

prefs = bpy.context.preferences.addons['cycles'].preferences
device = 'CPU'
if opt('--device', 'auto') != 'cpu':
    for t in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI', 'METAL'):
        try: prefs.compute_device_type = t
        except TypeError: continue
        prefs.refresh_devices(); g = [d for d in prefs.devices if d.type == t]
        if g:
            for d in prefs.devices: d.use = d.type == t
            device = t; break
sc.render.engine = 'CYCLES'; cy.device = 'GPU' if device != 'CPU' else 'CPU'
cy.samples = samples; cy.use_adaptive_sampling = False; cy.use_denoising = False
bk = sc.render.bake; bk.target = 'IMAGE_TEXTURES'; bk.margin = 8; bk.margin_type = 'EXTEND'; bk.use_clear = True
bk.use_selected_to_active = False; bk.use_pass_color = False

def metallic(o):     # 纯金属没有漫反射，lightmap 对它无效，靠环境反射
    ms = [n for m in o.data.materials if m and m.node_tree for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']
    return bool(ms) and all(n.inputs['Metallic'].default_value >= 0.9 and not n.inputs['Metallic'].is_linked for n in ms)
def transmissive(o):
    for m in o.data.materials:
        if m and m.node_tree:
            for n in m.node_tree.nodes:
                if n.type == 'BSDF_PRINCIPLED' and (n.inputs['Transmission Weight'].default_value > 0.5 or n.inputs['Transmission Weight'].is_linked):
                    return True
    return False
cands, skipped = [], []
for o in sc.objects:
    if o.type != 'MESH' or o.hide_render: continue
    if not o.name.startswith(prefixes): continue
    why = ('dynamic part' if DYN.search(o.name) else 'shared mesh (linked duplicate)' if o.data.users > 1
           else 'no material' if not any(o.data.materials) else 'transmissive material' if transmissive(o)
           else 'metallic material' if metallic(o) else None)
    if why: skipped.append({'name': o.name, 'reason': why}); continue
    cands.append(o)
if not cands:
    print('TWIN_BAKE FAILED 没有可烘焙的静态网格'); sys.exit(1)

def area(o):   # 世界空间表面积（m²），决定 lightmap 尺寸
    k = abs(o.matrix_world.determinant()) ** (2 / 3)
    return sum(p.area for p in o.data.polygons) * k
def pow2(n): return 1 << max(0, int(round(math.log2(max(n, 1)))))
def ensure_lightmap_uv(o):
    me = o.data
    if len(me.uv_layers) == 0: me.uv_layers.new(name='UVMap')
    if LM_UV not in me.uv_layers: me.uv_layers.new(name=LM_UV)
    names = [u.name for u in me.uv_layers]
    if names.index(LM_UV) != 1:
        print('TWIN_BAKE WARNING ' + o.name + ' 的 ' + LM_UV + ' 不在第 2 套 UV（导出后不是 TEXCOORD_1），已跳过'); return False
    for x in vl.objects: x.select_set(False)
    o.select_set(True); vl.objects.active = o
    me.uv_layers.active = me.uv_layers[LM_UV]
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02, area_weight=1.0, scale_to_bounds=False)
    bpy.ops.uv.pack_islands(rotate=True, margin=0.01)
    bpy.ops.object.mode_set(mode='OBJECT')
    return True

world_bg = [n for n in (sc.world.node_tree.nodes if sc.world and sc.world.node_tree else []) if n.type == 'BACKGROUND']
suns = [o for o in sc.objects if o.type == 'LIGHT' and o.data.type == 'SUN']
others = [o for o in sc.objects if o.type == 'LIGHT' and o.data.type != 'SUN']
def bake_into(o, img, direct, indirect):
    nodes = []
    for m in o.data.materials:
        n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = img; m.node_tree.nodes.active = n; nodes.append((m, n))
    bk.use_pass_direct, bk.use_pass_indirect = direct, indirect
    bpy.ops.object.bake(type='DIFFUSE')
    for m, n in nodes: m.node_tree.nodes.remove(n)

import numpy as np
def blur(rgb, sigma):    # 间接光是低频的：轻度高斯平滑压掉蒙特卡洛噪点（--smooth 0 关闭）
    if sigma <= 0: return rgb
    r = int(3 * sigma + 0.5); k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2); k /= k.sum()
    pad = np.pad(rgb, ((r, r), (r, r), (0, 0)), mode='edge')
    t = sum(k[i] * pad[:, i:i + rgb.shape[1]] for i in range(2 * r + 1))
    return sum(k[i] * t[i:i + rgb.shape[0]] for i in range(2 * r + 1))
def write_hdr(path, img, sigma=0.0):
    # 自己写 Radiance RGBE：Blender 的 image.save() 存 HDR 时会套显示变换（实测 0.3 → 0.578），lightmap 会整体偏亮约 2 倍
    w, h = img.size; a = np.empty(w * h * 4, dtype=np.float32); img.pixels.foreach_get(a)
    rgb = blur(np.ascontiguousarray(a.reshape(h, w, 4)[::-1, :, :3]), sigma)   # Blender 自下而上 → 文件自上而下
    m = rgb.max(axis=2); nz = m > 1e-32
    mant, ex = np.frexp(np.where(nz, m, 1.0))
    scale = np.where(nz, mant * 256.0 / np.where(nz, m, 1.0), 0.0)
    out = np.zeros((h, w, 4), np.uint8)
    out[..., :3] = np.clip(rgb * scale[..., None], 0, 255).astype(np.uint8)
    out[..., 3] = np.where(nz, ex + 128, 0).astype(np.uint8)
    with open(path, 'wb') as f:
        f.write(b'#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y %d +X %d\n' % (h, w)); f.write(out.tobytes())

done = []; t0 = time.time()
for o in cands:
    if not ensure_lightmap_uv(o): skipped.append({'name': o.name, 'reason': 'uv slot'}); continue
    side = min(hi, max(lo, pow2(math.sqrt(max(area(o), 1e-4)) * texel)))
    img = bpy.data.images.new('LM_' + o.name, side, side, float_buffer=True, alpha=False)
    img.colorspace_settings.name = 'Linear Rec.709'
    bake_into(o, img, True, True)                        # A：全部漫反射光照
    if mode == 'indirect' and suns:
        a = np.empty(side * side * 4, dtype=np.float32); img.pixels.foreach_get(a)
        saved = [(bg, bg.inputs['Strength'].default_value) for bg in world_bg]
        for bg, _ in saved: bg.inputs['Strength'].default_value = 0.0
        for l in others: l.hide_render = True
        emis = [(n, n.inputs['Emission Strength'].default_value) for m in bpy.data.materials if m.node_tree
                for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED' and n.inputs['Emission Strength'].default_value > 0]
        for n, _ in emis: n.inputs['Emission Strength'].default_value = 0.0   # 自发光（灯带、指示灯）要留在 lightmap 里，B 里关掉
        bake_into(o, img, True, False)                   # B：只有太阳直射
        for bg, s in saved: bg.inputs['Strength'].default_value = s
        for l in others: l.hide_render = False
        for n, v in emis: n.inputs['Emission Strength'].default_value = v
        b = np.empty_like(a); img.pixels.foreach_get(b)
        c = np.maximum(a - b, 0.0); c[3::4] = 1.0; img.pixels.foreach_set(c)
    o.data.uv_layers.active = o.data.uv_layers[0]
    o.data.uv_layers[0].active_render = True
    path = os.path.join(maps, o.name + '.hdr')
    write_hdr(path, img, smooth)
    rel = os.path.basename(maps) + '/' + o.name + '.hdr'
    o['twin_lightmap'] = rel; o['twin_lightmap_intensity'] = round(INTENSITY, 6); o['twin_lightmap_mode'] = mode
    done.append({'name': o.name, 'file': rel, 'size': side, 'uv': 'TEXCOORD_1'})
    print('TWIN_BAKE_OBJ %s %dpx' % (o.name, side))

bpy.ops.wm.save_as_mainfile(filepath=out_blend, copy=True)
manifest = {'schemaVersion': '1.0.0', 'mode': mode, 'intensity': round(INTENSITY, 6), 'uv': 'TEXCOORD_1', 'encoding': 'RGBE (.hdr), linear',
            'realtimeSuns': [s.name for s in suns] if mode == 'indirect' else [], 'samples': samples, 'device': device,
            'seconds': round(time.time() - t0, 1), 'objects': done, 'skipped': skipped}
with open(os.path.join(maps, 'lightmaps.json'), 'w', encoding='utf-8') as f: json.dump(manifest, f, ensure_ascii=False, indent=2)
print('TWIN_BAKE_OK %d objects, %d skipped -> %s ; blend -> %s' % (len(done), len(skipped), maps, out_blend))
