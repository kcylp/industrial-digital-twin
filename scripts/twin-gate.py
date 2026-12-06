#!/usr/bin/env python3
"""twin-gate.py — 导出前门禁（Blender 内运行）

用法:
    blender -b scene.blend --python-exit-code 1 --python twin-gate.py -- \
        --out model.glb --profile l2 [--max-tris 600000] [--max-draws 200]

在 Blender 里检查：命名、缩放、孤立物体、材质类型、程序化纹理是否烘焙、
可动件轴心、面数与材质数估算。

退出码: 0 通过; 1 判据不满足; 2 参数错。
"""
import argparse
import json
import math
import re
import sys

import bpy

CODE_OK = 'OK'

NAME_OK = re.compile(
    r'^(SITE|BLD|LVL|RM|ENV|EQP|LGT|SHOT)_[A-Za-z0-9_]+'
    r'(__ANCHOR|__(STATUS|ROT_[XYZ]|MOV_[XYZ]|FLOW_[UV]))?$'
)
EXPORT_EXCLUDE_PREFIX = ('LGT_', 'SHOT_')
DYNAMIC_SUFFIX = re.compile(r'__(STATUS|ROT_[XYZ]|MOV_[XYZ]|FLOW_[UV])$')


def get_args():
    argv = sys.argv
    argv = argv[argv.index('--') + 1:] if '--' in argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='')
    ap.add_argument('--profile', default='l2', choices=['l1', 'l2', 'l3', 'l4'])
    ap.add_argument('--max-tris', type=int, default=600000)
    ap.add_argument('--max-draws', type=int, default=200)
    ap.add_argument('--allow-empty-scene', action='store_true')
    return ap.parse_args(argv)


def is_export_object(ob):
    if ob.name.startswith(EXPORT_EXCLUDE_PREFIX):
        return False
    if ob.type in {'CAMERA', 'LIGHT'}:
        return False
    return True


def mesh_tri_count(ob):
    if ob.type != 'MESH':
        return 0
    me = ob.data
    return sum(max(0, len(p.vertices) - 2) for p in me.polygons)


def material_slots_used(objs):
    slots = set()
    for ob in objs:
        if ob.type != 'MESH':
            continue
        for s in ob.material_slots:
            if s.material:
                slots.add(s.material.name)
    return slots


def has_unbaked_procedural(mat):
    """Principled 的 Base Color 若接了非 Image 节点，视为未烘焙的程​​序化纹理。"""
    if not mat or not mat.use_nodes:
        return False
    bsdf = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not bsdf:
        return True
    base = bsdf.inputs.get('Base Color')
    if not base or not base.is_linked:
        return False
    src = base.links[0].from_node
    return src.type not in {'TEX_IMAGE', 'RGB'}


def main():
    args = get_args()
    errors, warnings = [], []

    objs = [o for o in bpy.data.objects if is_export_object(o)]

    if not objs and not args.allow_empty_scene:
        errors.append({'code': 'EMPTY_SCENE', 'message': 'no exportable objects'})

    # 1. 命名
    bad_names = [o.name for o in objs if not NAME_OK.match(o.name)]
    if bad_names:
        errors.append({
            'code': 'NAME_VIOLATION',
            'message': f'{len(bad_names)} object(s) have invalid names',
            'details': bad_names[:20],
            'hint': 'rename to <PREFIX>_<SYSTEM>_<TAG>, see 10-general-delivery.md §4.1',
        })

    # 2. 缩放
    bad_scale = []
    for o in objs:
        sx, sy, sz = o.scale
        if abs(sx - 1) > 1e-4 or abs(sy - 1) > 1e-4 or abs(sz - 1) > 1e-4:
            bad_scale.append(f'{o.name}: {sx:.4f},{sy:.4f},{sz:.4f}')
        if sx < 0 or sy < 0 or sz < 0:
            bad_scale.append(f'{o.name}: NEGATIVE SCALE (normals will flip)')
    if bad_scale:
        errors.append({
            'code': 'SCALE_NOT_APPLIED',
            'message': f'{len(bad_scale)} object(s) have non-identity or negative scale',
            'details': bad_scale[:20],
            'hint': 'Object > Apply > Scale (Ctrl+A) before export',
        })

    # 3. 孤立物体（无父且非顶层容器）
    roots = {o.name for o in bpy.data.objects if o.parent is None}
    orphans = []
    for o in objs:
        if o.parent is None and o.type == 'EMPTY' and not o.children:
            orphans.append(o.name)
    if orphans:
        warnings.append({
            'code': 'EMPTY_WITHOUT_CHILDREN',
            'message': f'{len(orphans)} empty object(s) have no children',
            'details': orphans[:20],
            'hint': 'unused empties will still export as nodes; delete if unintended',
        })

    # 4. 材质：必须 Principled，且程序化纹理已烘焙
    mats = material_slots_used(objs)
    bad_mats = [m for m in mats if has_unbaked_procedural(bpy.data.materials.get(m))]
    if bad_mats:
        errors.append({
            'code': 'UNBAKED_PROCEDURAL',
            'message': f'{len(bad_mats)} material(s) use unbaked procedural textures',
            'details': bad_mats[:20],
            'hint': 'bake Noise/Musgrave/Mix to image before export, see §4.4',
        })

    # 5. 可动件：轴心合理性（只警告）
    moving = [o for o in objs if DYNAMIC_SUFFIX.search(o.name)]
    off_center = []
    for o in moving:
        if o.type != 'MESH':
            continue
        # 轴心离几何包围盒中心超过包围盒尺寸的 50% 时，提示可能有旋转甩动
        bb = [o.matrix_world @ mathutils_vec(c) for c in o.bound_box]
        xs = [v.x for v in bb]; ys = [v.y for v in bb]; zs = [v.z for v in bb]
        size = math.dist((min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs)))
        if size > 0:
            center = ((min(xs)+max(xs))/2, (min(ys)+max(ys))/2, (min(zs)+max(zs))/2)
            origin = tuple(o.matrix_world.translation)
            d = math.dist(center, origin)
            if d > size * 0.5:
                off_center.append(f'{o.name}: origin {d:.2f} from bbox center, size {size:.2f}')
    if off_center:
        warnings.append({
            'code': 'PIVOT_OFF_CENTER',
            'message': f'{len(off_center)} dynamic object(s) have pivot far from geometry',
            'details': off_center[:20],
            'hint': 'verify the pivot is on the real mechanical axis, see §4.2',
        })

    # 6. 面数与材质数（draw call 估算）
    tris = sum(mesh_tri_count(o) for o in objs)
    if tris > args.max_tris:
        errors.append({
            'code': 'TRI_BUDGET',
            'message': f'{tris} triangles > budget {args.max_tris}',
            'hint': 'reduce with LOD or decimate; see §4.3',
        })

    draws = len(mats)
    if draws > args.max_draws:
        errors.append({
            'code': 'DRAW_BUDGET',
            'message': f'{draws} materials ~= {draws} draw calls > budget {args.max_draws}',
            'hint': 'merge materials or use texture atlas; draw calls matter more than tris',
        })

    report = {
        'ok': not errors,
        'profile': args.profile,
        'objects': len(objs),
        'triangles': tris,
        'materials': draws,
        'dynamic_objects': len(moving),
        'errors': errors,
        'warnings': warnings,
    }
    print('GATE_REPORT ' + json.dumps(report, ensure_ascii=False))
    return 0 if not errors else 1


# Blender 的 mathutils 只在内部可用，延迟导入避免 IDE 报错
def mathutils_vec(c):
    from mathutils import Vector
    return Vector(c)


if __name__ == '__main__':
    sys.exit(main())
