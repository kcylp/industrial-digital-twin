#!/usr/bin/env python3
"""twin-audit-package.py — 审计包完整性检查与摘要

用法:
    python twin-audit-package.py --project .
    python twin-audit-package.py --project . --init      # 生成空模板

检查 .collab/ 下六个文件是否齐全、内容是否可用，输出摘要。
退出码: 0 完整; 1 有缺失; 4 项目目录无效
"""
import argparse
import json
import sys
from pathlib import Path

FILES = {
    'state.json': 'Agent 断点续跑状态',
    'photo-inventory.csv': '每张照片的采用/剔除与原因',
    'reconstruction-report.json': '重建质量指标',
    'accuracy-statement.md': '精度声明',
    'source-provenance.md': '每个几何体的来源',
    'deviation-log.md': '与资料的偏差记录',
}

TEMPLATES = {
    'state.json': json.dumps({
        'project': '', 'skill_version': '1.0.0', 'level': '',
        'mode': '', 'started_at': '', 'updated_at': '', 'steps': {},
    }, ensure_ascii=False, indent=2) + '\n',
    'photo-inventory.csv':
        'path,width,height,focal_mm,iso,datetime,gps,decision,reason\n',
    'reconstruction-report.json': json.dumps({
        'engine': '', 'input_photos': 0, 'registered_cameras': 0,
        'registration_rate': 0.0, 'reprojection_error_px': 0.0,
        'scale': {'method': '', 'scale_factor': 0.0, 'verification': None},
        'coordinate_system': 'local', 'notes': '',
    }, ensure_ascii=False, indent=2) + '\n',
    'accuracy-statement.md':
        '# 精度声明\n\n项目：\n等级：\n日期：\n\n'
        '## 尺寸来源分类\n\n| 类别 | 数量 | 说明 |\n|---|---|---|\n'
        '| 实测 | | 误差 ≤ 2% |\n| 图纸 | | 采信图纸 |\n| 估计 | | 误差可能 > 5% |\n'
        '| 未知 | | 不做表达 |\n\n## 已知偏差\n\n\n## 不可用范围\n\n',
    'source-provenance.md':
        '# 几何体来源追溯\n\n| 对象名 | 来源 | 具体依据 | 精度 |\n|---|---|---|---|\n',
    'deviation-log.md':
        '# 偏差记录\n\n| 日期 | 对象 | 资料说法 | 模型做法 | 原因 | 影响 |\n|---|---|---|---|---|---|\n',
}


def main():
    ap = argparse.ArgumentParser(description='审计包检查')
    ap.add_argument('--project', required=True)
    ap.add_argument('--init', action='store_true', help='生成缺失文件的空模板')
    args = ap.parse_args()

    proj = Path(args.project).resolve()
    if not proj.is_dir():
        print(json.dumps({'ok': False, 'code': 'BAD_PROJECT',
                          'message': f'not a directory: {proj}'}, ensure_ascii=False))
        return 4

    collab = proj / '.collab'
    collab.mkdir(parents=True, exist_ok=True)

    created, missing, empty, details = [], [], [], {}
    for name, desc in FILES.items():
        p = collab / name
        if not p.exists():
            if args.init:
                p.write_text(TEMPLATES[name], encoding='utf-8')
                created.append(name)
            else:
                missing.append(name)
            continue
        size = p.stat().st_size
        # 判"空"：只有表头/骨架，没有实质内容
        text = p.read_text(encoding='utf-8', errors='replace')
        non_header_lines = [ln for ln in text.splitlines() if ln.strip()
                            and not ln.startswith('|') and not ln.startswith('#')
                            and not ln.startswith('---')]
        if size < 40 or (name.endswith('.csv') and len(text.splitlines()) <= 1):
            empty.append(name)
        details[name] = {'size': size, 'desc': desc,
                         'substantive_lines': len(non_header_lines)}

    # state.json 追加：步骤完成情况
    state_summary = None
    sp = collab / 'state.json'
    if sp.exists():
        try:
            st = json.loads(sp.read_text(encoding='utf-8'))
            steps = st.get('steps', {})
            state_summary = {
                'level': st.get('level'),
                'mode': st.get('mode'),
                'done': [k for k, v in steps.items() if v.get('status') == 'done'],
                'in_progress': [k for k, v in steps.items()
                                if v.get('status') == 'in_progress'],
                'blocked': [k for k, v in steps.items() if v.get('status') == 'blocked'],
            }
        except Exception as e:
            empty.append('state.json(unparseable)')

    ok = not missing and not empty
    result = {
        'ok': ok,
        'project': str(proj),
        'collab': str(collab),
        'created': created,
        'missing': missing,
        'empty': empty,
        'details': details,
        'state': state_summary,
        'hint': '' if ok else ('run with --init to scaffold templates, then fill them in; '
                               'see 06-audit.md'),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
