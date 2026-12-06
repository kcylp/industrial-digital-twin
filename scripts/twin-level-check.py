#!/usr/bin/env python3
"""twin-level-check.py — L1–L4 达标检查

用法:
    python twin-level-check.py --project . --level l2
    python twin-level-check.py --project . --level l3 --report .collab/level-check.json

检查 .collab/ 下的审计包与 manifest，判断是否达到指定等级。
退出码: 0 达标; 1 不达标; 2 参数错; 4 项目目录无效
"""
import argparse
import json
import sys
from pathlib import Path

REQUIRED = {
    'l1': ['state.json', 'photo-inventory.csv', 'source-provenance.md'],
    'l2': ['state.json', 'photo-inventory.csv', 'reconstruction-report.json',
           'accuracy-statement.md', 'source-provenance.md', 'deviation-log.md'],
    'l3': ['state.json', 'photo-inventory.csv', 'reconstruction-report.json',
           'accuracy-statement.md', 'source-provenance.md', 'deviation-log.md'],
    'l4': ['state.json', 'photo-inventory.csv', 'reconstruction-report.json',
           'accuracy-statement.md', 'source-provenance.md', 'deviation-log.md',
           'tag-binding.json'],
}


def check_l1(proj, out):
    ok = True
    prov = proj / '.collab' / 'source-provenance.md'
    if prov.exists() and len(prov.read_text(encoding='utf-8').strip()) < 20:
        out.append({'code': 'PROVENANCE_EMPTY', 'message': 'source-provenance.md is empty'})
        ok = False
    return ok


def check_l2(proj, out):
    ok = True
    rp = proj / '.collab' / 'reconstruction-report.json'
    if rp.exists():
        try:
            d = json.loads(rp.read_text(encoding='utf-8'))
        except Exception as e:
            out.append({'code': 'REPORT_UNPARSEABLE', 'message': str(e)})
            return False
        rate = d.get('registration_rate')
        if rate is not None and rate < 0.70:
            out.append({'code': 'REGISTRATION_LOW',
                        'message': f'registration_rate {rate} < 0.70'})
            ok = False
        scale = d.get('scale') or {}
        ver = (scale.get('verification') or {})
        if scale and not ver:
            out.append({'code': 'NO_SCALE_VERIFICATION',
                        'message': 'L2 requires a second known dimension verified <= 2%',
                        'hint': 'see 01-photo-pipeline.md §3.4'})
            ok = False
        elif ver.get('error_pct') is not None and ver['error_pct'] > 2.0:
            out.append({'code': 'SCALE_VERIFY_FAILED',
                        'message': f"verification error {ver['error_pct']}% > 2%"})
            ok = False
    acc = proj / '.collab' / 'accuracy-statement.md'
    if acc.exists():
        txt = acc.read_text(encoding='utf-8')
        for must in ('实测', '估计'):
            if must not in txt:
                out.append({'code': 'ACCURACY_INCOMPLETE',
                            'message': f'accuracy-statement.md missing "{must}" category'})
                ok = False
    return ok


def check_l3(proj, out):
    ok = check_l2(proj, out)
    manifest = proj / 'public' / 'twin' / 'twin.manifest.json'
    if not manifest.exists():
        out.append({'code': 'NO_MANIFEST', 'message': 'twin.manifest.json missing; '
                                                    'cannot verify dynamic parts'})
        return False
    try:
        m = json.loads(manifest.read_text(encoding='utf-8'))
    except Exception as e:
        out.append({'code': 'MANIFEST_UNPARSEABLE', 'message': str(e)})
        return False
    dyn = m.get('dynamic') or []
    if not dyn:
        out.append({'code': 'NO_DYNAMIC_PARTS',
                    'message': 'L3 requires animated parts; manifest.dynamic is empty'})
        ok = False
    return ok


def check_l4(proj, out):
    ok = check_l3(proj, out)
    tb = proj / '.collab' / 'tag-binding.json'
    if tb.exists():
        try:
            d = json.loads(tb.read_text(encoding='utf-8'))
        except Exception as e:
            out.append({'code': 'BINDING_UNPARSEABLE', 'message': str(e)})
            return False
        if not d.get('bindings'):
            out.append({'code': 'NO_DATA_BINDINGS',
                        'message': 'L4 requires sensor point bindings'})
            ok = False
    return ok


CHECKS = {'l1': check_l1, 'l2': check_l2, 'l3': check_l3, 'l4': check_l4}
LEVEL_ORDER = ['l1', 'l2', 'l3', 'l4']


def main():
    ap = argparse.ArgumentParser(description='L1–L4 达标检查')
    ap.add_argument('--project', required=True)
    ap.add_argument('--level', required=True, choices=LEVEL_ORDER)
    ap.add_argument('--report', default='')
    args = ap.parse_args()

    proj = Path(args.project).resolve()
    if not proj.is_dir():
        print(json.dumps({'ok': False, 'code': 'BAD_PROJECT',
                          'message': f'not a directory: {proj}'}, ensure_ascii=False))
        return 4

    collab = proj / '.collab'
    missing = [f for f in REQUIRED[args.level] if not (collab / f).exists()]
    problems = []
    if missing:
        problems.append({'code': 'AUDIT_FILES_MISSING', 'message': ', '.join(missing),
                         'hint': 'see 06-audit.md'})

    # 逐级检查（L3/L4 内含低级检查）
    ok = True
    idx = LEVEL_ORDER.index(args.level)
    for lv in LEVEL_ORDER[:idx + 1]:
        if not CHECKS[lv](proj, problems):
            ok = False

    ok = ok and not missing
    result = {
        'ok': ok,
        'project': str(proj),
        'requested_level': args.level,
        'missing_files': missing,
        'problems': problems,
        'hint': '' if ok else 'fix the problems above; see 05-twin-levels.md',
    }
    if args.report:
        rp = Path(args.report)
        rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
