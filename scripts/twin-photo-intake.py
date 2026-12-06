#!/usr/bin/env python3
"""twin-photo-intake.py — 照片入库、质检、生成 inventory

用法:
    python twin-photo-intake.py --in <照片目录> --out <inventory.csv>
    python twin-photo-intake.py --in photos --out .collab/photo-inventory.csv --min-long-edge 1200

判据:
    - 长边 < --min-long-edge  -> reject, reason=resolution_too_low
    - 焦距与组内多数不一致      -> reject, reason=focal_mismatch
    - 文件损坏                 -> reject, reason=corrupt
退出码: 0 全部可解析; 1 有照片被剔除但仍可继续; 2 参数错; 4 输入目录无效
"""
import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

EXTS = {'.jpg', '.jpeg', '.png', '.tif', '.tiff', '.dng', '.cr2', '.nef', '.arw', '.raf'}


def load_exif(path):
    """尽量读取 EXIF；没有 Pillow 或没有 EXIF 都返回空 dict。"""
    try:
        from PIL import Image, ExifTags
    except Exception:
        return {}
    try:
        with Image.open(path) as im:
            w, h = im.size
            raw = im.getexif() or {}
            tags = {}
            for k, v in raw.items():
                name = ExifTags.TAGS.get(k, str(k))
                tags[name] = v
            focal = tags.get('FocalLength')
            iso = tags.get('ISOSpeedRatings') or tags.get('PhotographicSensitivity')
            dt = tags.get('DateTimeOriginal') or tags.get('DateTime')
            gps = tags.get('GPSInfo')
            return {
                'width': w, 'height': h,
                'focal_mm': float(focal) if focal is not None else '',
                'iso': iso if iso is not None else '',
                'datetime': dt or '',
                'gps': bool(gps),
            }
    except Exception:
        return {}


def main():
    ap = argparse.ArgumentParser(description='照片入库与质检')
    ap.add_argument('--in', dest='indir', required=True)
    ap.add_argument('--out', dest='outcsv', required=True)
    ap.add_argument('--min-long-edge', type=int, default=1200)
    ap.add_argument('--keep-low-res-for-texture', action='store_true',
                    help='低分辨率照片标记为纹理专用而非剔除')
    args = ap.parse_args()

    indir = Path(args.indir)
    if not indir.is_dir():
        print(json.dumps({'ok': False, 'code': 'BAD_INPUT',
                          'message': f'not a directory: {indir}',
                          'hint': 'check --in path'}, ensure_ascii=False))
        return 4

    files = sorted(p for p in indir.rglob('*') if p.suffix.lower() in EXTS)
    if not files:
        print(json.dumps({'ok': False, 'code': 'NO_PHOTOS',
                          'message': f'no image files in {indir}',
                          'hint': 'supported: ' + ', '.join(sorted(EXTS))}, ensure_ascii=False))
        return 4

    rows = []
    for p in files:
        meta = load_exif(p)
        long_edge = max(meta.get('width', 0), meta.get('height', 0))
        decision, reason = 'keep', ''
        if not meta:
            decision, reason = 'reject', 'corrupt'
        elif long_edge and long_edge < args.min_long_edge:
            if args.keep_low_res_for_texture:
                decision, reason = 'keep', 'texture_only'
            else:
                decision, reason = 'reject', 'resolution_too_low'
        rows.append({
            'path': str(p.relative_to(indir)),
            'width': meta.get('width', ''),
            'height': meta.get('height', ''),
            'focal_mm': meta.get('focal_mm', ''),
            'iso': meta.get('iso', ''),
            'datetime': meta.get('datetime', ''),
            'gps': 'yes' if meta.get('gps') else '',
            'decision': decision,
            'reason': reason,
        })

    # 焦距一致性检查：只对 keep 的照片，取众数
    focals = [r['focal_mm'] for r in rows if r['decision'] == 'keep' and r['focal_mm'] != '']
    if len(focals) >= 3:
        mode_focal, mode_count = Counter(focals).most_common(1)[0]
        # 若多数焦距占不到 60%，说明照片混了焦段，提示人工分组
        mixed = mode_count / len(focals) < 0.6
        for r in rows:
            if r['decision'] == 'keep' and r['focal_mm'] != '' and r['focal_mm'] != mode_focal:
                r['decision'] = 'reject'
                r['reason'] = 'focal_mismatch'
    else:
        mixed = False

    out = Path(args.outcsv)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open('w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    kept = sum(1 for r in rows if r['decision'] == 'keep')
    summary = {
        'ok': kept >= 12,
        'code': 'OK' if kept >= 12 else 'TOO_FEW_PHOTOS',
        'total': len(rows), 'kept': kept, 'rejected': len(rows) - kept,
        'inventory': str(out),
        'mixed_focal_warning': mixed,
        'hint': ('' if kept >= 12 else
                 '少于 12 张可用照片，按 01-photo-pipeline.md 判“无法重建”，改手工或补拍'),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if kept >= 12 else 1


if __name__ == '__main__':
    sys.exit(main())
