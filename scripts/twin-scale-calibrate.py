#!/usr/bin/env python3
"""twin-scale-calibrate.py — 用标定物反推尺度，并做复测验证

用法:
    # 标定物两端在点云里的坐标 + 已知真实距离
    python twin-scale-calibrate.py --ply work/fused.ply \
        --marker-a "1.20,0.35,0.10" --marker-b "3.15,0.38,0.12" --known-distance 2.0 \
        --out work/scale.json

    # 有第二个已知尺寸可做验证
    python twin-scale-calibrate.py --ply work/fused.ply \
        --marker-a "1.20,0.35,0.10" --marker-b "3.15,0.38,0.12" --known-distance 2.0 \
        --verify-a "0,0,0" --verify-b "5.02,0.1,0" --verify-known 5.0 \
        --out work/scale.json

计算:
    scale_factor = known_distance / measured_distance
    验证误差 = |verify_measured * scale_factor - verify_known| / verify_known

退出码: 0 标定成功且验证 <= 2%; 1 标定成功但验证超标; 2 参数错; 4 输入无效
"""
import argparse
import json
import math
import sys
from pathlib import Path


def parse_vec(s):
    parts = [float(x) for x in s.replace(' ', '').split(',')]
    if len(parts) != 3:
        raise ValueError(f'expected "x,y,z", got {s!r}')
    return tuple(parts)


def dist(a, b):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def main():
    ap = argparse.ArgumentParser(description='尺度标定')
    ap.add_argument('--ply', required=False, help='点云文件（仅记录来源，不解析）')
    ap.add_argument('--marker-a', required=True)
    ap.add_argument('--marker-b', required=True)
    ap.add_argument('--known-distance', type=float, required=True)
    ap.add_argument('--verify-a', default='')
    ap.add_argument('--verify-b', default='')
    ap.add_argument('--verify-known', type=float, default=0.0)
    ap.add_argument('--out', required=True)
    ap.add_argument('--max-verify-error-pct', type=float, default=2.0)
    args = ap.parse_args()

    try:
        a = parse_vec(args.marker_a)
        b = parse_vec(args.marker_b)
    except ValueError as e:
        print(json.dumps({'ok': False, 'code': 'BAD_ARGS', 'message': str(e),
                          'hint': 'pass --marker-a "x,y,z"'}, ensure_ascii=False))
        return 2

    measured = dist(a, b)
    if measured <= 0:
        print(json.dumps({'ok': False, 'code': 'ZERO_DISTANCE',
                          'message': 'marker points are identical'}, ensure_ascii=False))
        return 2

    scale = args.known_distance / measured

    result = {
        'ok': True,
        'source_ply': args.ply or '',
        'marker': {
            'a': a, 'b': b,
            'known_m': args.known_distance,
            'measured_m': round(measured, 6),
            'scale_factor': round(scale, 6),
        },
    }

    if args.verify_a and args.verify_b and args.verify_known > 0:
        va = parse_vec(args.verify_a)
        vb = parse_vec(args.verify_b)
        vm = dist(va, vb) * scale
        err_pct = abs(vm - args.verify_known) / args.verify_known * 100
        result['verification'] = {
            'known_m': args.verify_known,
            'measured_scaled_m': round(vm, 6),
            'error_pct': round(err_pct, 3),
        }
        if err_pct > args.max_verify_error_pct:
            result['ok'] = False
            result['code'] = 'VERIFY_FAILED'
            result['hint'] = (f'verification error {err_pct:.1f}% > {args.max_verify_error_pct}%. '
                              'L2 requires <= 2%. re-measure the marker, or downgrade to L1.')
    else:
        result['verification'] = None
        result['hint'] = ('no verification provided; L2 acceptance requires verifying a '
                          'second known dimension (see 01-photo-pipeline.md §3.4)')

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
