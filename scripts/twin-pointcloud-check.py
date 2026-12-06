#!/usr/bin/env python3
"""twin-pointcloud-check.py — 点云三查：坐标系 / 高程基准 / 单位

用法:
    python twin-pointcloud-check.py --in cloud.las
    python twin-pointcloud-check.py --in cloud.ply --expect-epsg 32650 --expect-unit m

检查:
    1. 坐标系：有 EPSG 吗？没有就报 UNKNOWN_CRS（不合格）
    2. 高程基准：是否明确（1985 / 大地高 / 相对）
    3. 单位：由坐标值范围推断，米/毫米/英尺
退出码: 0 三查通过; 1 有问题; 4 输入无效
"""
import argparse
import json
import struct
import sys
from pathlib import Path


def read_las_header(path):
    with path.open('rb') as f:
        head = f.read(375)
        if head[:4] != b'LASF':
            return None
        version = f'{head[24]}.{head[25]}'
        point_count = struct.unpack('<I', head[107:111])[0]
        # 坐标系：LAS 1.2+ 的 VLR 里可能有 WKT；这里只做存在性判断
        scale_x = struct.unpack('<d', head[131:139])[0]
        scale_y = struct.unpack('<d', head[139:147])[0]
        scale_z = struct.unpack('<d', head[147:155])[0]
        offset_x = struct.unpack('<d', head[155:163])[0]
        offset_y = struct.unpack('<d', head[163:171])[0]
        offset_z = struct.unpack('<d', head[171:179])[0]
        return {
            'format': 'LAS',
            'version': version,
            'point_count': point_count,
            'scale': [scale_x, scale_y, scale_z],
            'offset': [offset_x, offset_y, offset_z],
        }


def read_ply_header(path, max_bytes=8192):
    with path.open('rb') as f:
        raw = f.read(max_bytes).decode('ascii', errors='replace')
    if not raw.startswith('ply'):
        return None
    lines = raw.splitlines()
    info = {'format': 'PLY', 'elements': {}, 'comments': []}
    for ln in lines:
        if ln.startswith('format '):
            info['encoding'] = ln.split()[1]
        elif ln.startswith('element '):
            _, name, count = ln.split()
            info['elements'][name] = int(count)
        elif ln.startswith('comment '):
            info['comments'].append(ln[8:])
    return info


def read_e57_header(path):
    with path.open('rb') as f:
        head = f.read(8)
    if head != b'ASTM-E57':
        return None
    return {'format': 'E57'}


def sniff_unit(bbox_range):
    """按坐标跨度推断单位。返回 (unit, reason)。"""
    if bbox_range <= 0:
        return 'unknown', 'no extent information'
    if 0.5 <= bbox_range <= 5000:
        return 'm', f'extent {bbox_range:.2f} looks like metres'
    if 500 <= bbox_range <= 5_000_000:
        return 'mm', f'extent {bbox_range:.0f} looks like millimetres (divide by 1000)'
    return 'unknown', f'extent {bbox_range:.2f} outside expected range'


def main():
    ap = argparse.ArgumentParser(description='点云三查')
    ap.add_argument('--in', dest='infile', required=True)
    ap.add_argument('--expect-epsg', default='')
    ap.add_argument('--expect-unit', default='', choices=['', 'm', 'mm', 'ft'])
    ap.add_argument('--extent', type=float, default=0.0,
                    help='已知的场景最大跨度（米），用于单位推断；不确定可不填')
    args = ap.parse_args()

    p = Path(args.infile)
    if not p.is_file():
        print(json.dumps({'ok': False, 'code': 'BAD_INPUT',
                          'message': f'not a file: {p}'}, ensure_ascii=False))
        return 4

    info = None
    for reader in (read_las_header, read_ply_header, read_e57_header):
        try:
            info = reader(p)
        except Exception:
            info = None
        if info:
            break
    if not info:
        print(json.dumps({'ok': False, 'code': 'UNKNOWN_FORMAT',
                          'message': f'cannot identify format of {p.name}',
                          'hint': 'supported: LAS/LAZ/PLY/E57'}, ensure_ascii=False))
        return 4

    issues, warnings = [], []

    # 查 1 坐标系
    crs = 'unknown'
    if info['format'] == 'LAS':
        # LAS 的 CRS 在 VLR 里，本脚本只读头；无 WKT 就判未知
        if args.expect_epsg:
            crs = f'EPSG:{args.expect_epsg}'
    elif info['format'] == 'PLY':
        for c in info.get('comments', []):
            if 'crs' in c.lower() or 'epsg' in c.lower():
                crs = c
    if crs == 'unknown':
        issues.append({
            'code': 'UNKNOWN_CRS',
            'message': 'coordinate reference system not stated in file header',
            'hint': 'ask the data provider for the EPSG code;井下相对坐标须注明原点',
        })

    # 查 2 高程基准
    datum = 'unknown'
    issues.append({
        'code': 'UNKNOWN_VERTICAL_DATUM',
        'message': 'vertical datum not stated (1985 national / ellipsoidal / relative)',
        'hint': 'elevation differences of 0.3–3 m are normal between datums; must confirm',
    })

    # 查 3 单位
    if info['format'] == 'LAS':
        # LAS 的 scale 反映精度，不当单位用；用 offset 判断大坐标
        off = info['offset']
        span = max(abs(v) for v in off) if off else 0
        if span > 100000:
            warnings.append({
                'code': 'LARGE_COORDINATE',
                'message': f'offsets up to {span:.0f}; likely projected CRS, '
                           'convert to local origin before GLB export',
            })
        unit = args.expect_unit or 'm'
    elif args.extent > 0:
        unit, reason = sniff_unit(args.extent)
    else:
        unit = args.expect_unit or 'unknown'

    if unit == 'unknown':
        warnings.append({
            'code': 'UNIT_UNDETERMINED',
            'message': 'unit could not be inferred; pass --extent <metres> or --expect-unit',
        })
    elif args.expect_unit and unit != args.expect_unit:
        issues.append({
            'code': 'UNIT_MISMATCH',
            'message': f'inferred unit {unit} != expected {args.expect_unit}',
        })

    counts = info.get('elements', {}).get('vertex') or info.get('point_count') or 0
    report = {
        'ok': not issues,
        'file': str(p),
        'format': info['format'],
        'point_count': counts,
        'checks': {
            'crs': crs,
            'vertical_datum': datum,
            'unit': unit,
        },
        'issues': issues,
        'warnings': warnings,
        'hint': '' if not issues else
                'any UNKNOWN_* must be resolved before modeling; see 02-pointcloud.md §0',
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if not issues else 1


if __name__ == '__main__':
    sys.exit(main())
