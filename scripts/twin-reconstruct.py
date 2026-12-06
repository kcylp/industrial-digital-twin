#!/usr/bin/env python3
"""twin-reconstruct.py — 照片重建调度（引擎可配）

用法:
    python twin-reconstruct.py --engine colmap --input photos --workspace work --out work/model.ply
    python twin-reconstruct.py --engine odm --input photos --workspace work --out work/model.ply
    python twin-reconstruct.py --engine colmap --input photos --workspace work --out work/model.ply --dry-run

不写死引擎：colmap（免费可控）/ odm（Docker 一条命令）/ metashape（需授权）。
本脚本只负责：生成命令、执行、读质量报告、判定注册率与重投影误差。

退出码: 0 重建成功且达标; 1 重建完成但不达标; 3 引擎未安装; 4 输入无效; 5 重建失败
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

EXTS = {'.jpg', '.jpeg', '.png', '.tif', '.tiff'}


def which(name):
    return shutil.which(name)


def colmap_cmds(indir, ws, extra):
    db = ws / 'db.db'
    sparse = ws / 'sparse'
    dense = ws / 'dense'
    over = extra.get('overlap', 15)
    return [
        ['colmap', 'feature_extractor',
         '--database_path', str(db), '--image_path', str(indir),
         '--ImageReader.single_camera', '1',
         '--ImageReader.camera_model', extra.get('camera_model', 'OPENCV'),
         '--SiftExtraction.use_gpu', '1'],
        ['colmap', 'sequential_matcher',
         '--database_path', str(db),
         '--SiftMatching.use_gpu', '1',
         '--SequentialMatching.overlap', str(over),
         '--SequentialMatching.loop_detection', '1'],
        ['colmap', 'mapper',
         '--database_path', str(db), '--image_path', str(indir),
         '--output_path', str(sparse)],
        ['colmap', 'image_undistorter',
         '--image_path', str(indir),
         '--input_path', str(sparse / '0'),
         '--output_path', str(dense),
         '--output_type', 'COLMAP',
         '--max_image_size', str(extra.get('max_image_size', 3200))],
        ['colmap', 'patch_match_stereo',
         '--workspace_path', str(dense),
         '--workspace_format', 'COLMAP',
         '--PatchMatchStereo.geom_consistency', 'true'],
        ['colmap', 'stereo_fusion',
         '--workspace_path', str(dense),
         '--workspace_format', 'COLMAP',
         '--input_type', 'geometric',
         '--output_path', str(ws / 'fused.ply')],
    ]


def odm_cmd(indir, ws, extra):
    return ['docker', 'run', '--rm',
            '-v', f'{indir.parent.resolve()}:/datasets',
            'opendronemap/odm', '--project-path', '/datasets', indir.name,
            '--pc-quality', extra.get('pc_quality', 'high'),
            '--feature-quality', extra.get('feature_quality', 'high')]


def read_colmap_stats(ws):
    """从 COLMAP 的 sparse 模型里读注册相机数与重投影误差（用 colmap 的 model_analyzer）。"""
    sparse = ws / 'sparse' / '0'
    if not sparse.exists():
        return {}
    try:
        r = subprocess.run(['colmap', 'model_analyzer', '--path', str(sparse)],
                           capture_output=True, text=True, timeout=120)
        txt = r.stdout + r.stderr
        out = {}
        for line in txt.splitlines():
            line = line.strip()
            if line.startswith('Cameras:'):
                out['registered_cameras'] = int(line.split(':')[1].split()[0])
            if 'reprojection error' in line.lower() and '=' in line:
                try:
                    out['reprojection_error_px'] = float(line.split('=')[-1].strip())
                except ValueError:
                    pass
        return out
    except Exception:
        return {}


def read_odm_report(ws):
    rep = ws / ws.name / 'odm_report' / 'reconstruction.json'
    if not rep.exists():
        rep = ws / 'odm_report' / 'reconstruction.json'
    if not rep.exists():
        return {}
    try:
        data = json.loads(rep.read_text(encoding='utf-8'))
        # ODM 结构：list of dict，含 cameras / points / gcp_errors
        entry = data[0] if isinstance(data, list) and data else data
        cams = entry.get('cameras', [])
        return {
            'registered_cameras': len(cams),
            'average_reprojection_error': entry.get('average_reprojection_error'),
            'gcp_errors': entry.get('gcp_errors'),
            'point_count': len(entry.get('points', [])),
        }
    except Exception:
        return {}


def main():
    ap = argparse.ArgumentParser(description='照片重建调度')
    ap.add_argument('--engine', default='colmap', choices=['colmap', 'odm', 'metashape'])
    ap.add_argument('--input', required=True)
    ap.add_argument('--workspace', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--min-registration', type=float, default=0.70)
    ap.add_argument('--max-reproj', type=float, default=1.5)
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--timeout', type=int, default=7200)
    args = ap.parse_args()

    indir = Path(args.input).resolve()
    ws = Path(args.workspace).resolve()
    out = Path(args.out).resolve()

    if not indir.is_dir():
        print(json.dumps({'ok': False, 'code': 'BAD_INPUT',
                          'message': f'not a directory: {indir}'}, ensure_ascii=False))
        return 4
    photos = [p for p in indir.rglob('*') if p.suffix.lower() in EXTS]
    if len(photos) < 12:
        print(json.dumps({'ok': False, 'code': 'TOO_FEW_PHOTOS',
                          'message': f'{len(photos)} photos; need >= 12',
                          'hint': 'see 01-photo-pipeline.md §0'}, ensure_ascii=False))
        return 4

    ws.mkdir(parents=True, exist_ok=True)

    if args.engine == 'colmap':
        if not which('colmap'):
            print(json.dumps({'ok': False, 'code': 'ENGINE_MISSING',
                              'message': 'colmap not found in PATH',
                              'hint': 'install COLMAP, or use --engine odm'}, ensure_ascii=False))
            return 3
        cmds = colmap_cmds(indir, ws, {})
    elif args.engine == 'odm':
        if not which('docker'):
            print(json.dumps({'ok': False, 'code': 'ENGINE_MISSING',
                              'message': 'docker not found',
                              'hint': 'install Docker, or use --engine colmap'}, ensure_ascii=False))
            return 3
        cmds = [odm_cmd(indir, ws, {})]
    else:
        print(json.dumps({'ok': False, 'code': 'ENGINE_NOT_IMPLEMENTED',
                          'message': 'metashape requires GUI automation; run it manually and '
                                     'point --out at the exported point cloud',
                          'hint': 'see 03-drone.md §2'}, ensure_ascii=False))
        return 3

    if args.dry_run:
        print(json.dumps({'ok': True, 'engine': args.engine,
                          'commands': [' '.join(c) for c in cmds]}, ensure_ascii=False, indent=2))
        return 0

    for i, cmd in enumerate(cmds, 1):
        print(f'[{i}/{len(cmds)}] {" ".join(cmd[:3])} ...', file=sys.stderr)
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=args.timeout)
        if r.returncode != 0:
            print(json.dumps({'ok': False, 'code': 'RECONSTRUCT_STEP_FAILED',
                              'step': i, 'command': ' '.join(cmd),
                              'stderr_tail': (r.stderr or '')[-2000:]},
                             ensure_ascii=False))
            return 5

    # 质量报告
    if args.engine == 'colmap':
        stats = read_colmap_stats(ws)
        fused = ws / 'fused.ply'
    else:
        stats = read_odm_report(ws)
        fused = ws / ws.name / 'odm_texturing' / 'odm_textured_model_geo.obj'

    registered = stats.get('registered_cameras', 0)
    rate = registered / len(photos) if photos else 0
    reproj = stats.get('reprojection_error_px', stats.get('average_reprojection_error'))

    if fused.exists() and str(fused) != str(out):
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(fused, out)

    ok = (rate >= args.min_registration) and (reproj is None or reproj <= args.max_reproj)
    report = {
        'ok': ok,
        'engine': args.engine,
        'input_photos': len(photos),
        'registered_cameras': registered,
        'registration_rate': round(rate, 4),
        'reprojection_error_px': reproj,
        'output': str(out),
        'thresholds': {'min_registration': args.min_registration, 'max_reproj': args.max_reproj},
        'hint': '' if ok else (
            'registration below 70% -> reject blurred/duplicate/focal-mismatched photos '
            'and rerun; below 50% -> manual modeling. see 01-photo-pipeline.md §8'),
    }
    rp = ws / 'reconstruction-report.json'
    rp.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
