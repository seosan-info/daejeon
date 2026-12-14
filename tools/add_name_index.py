#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""guide/index.html 에 '대표 이름 전체 색인'을 붙인다 — index.html 의 DATA 만 읽는다."""
import html, json, re
from pathlib import Path

root = Path(__file__).resolve().parent.parent
src = (root / 'index.html').read_text(encoding='utf-8')


def _load_data():
    """index.html 인라인 const DATA, 없으면 data/*.json (2026-12-14 경량화) 에서 읽는다."""
    if 'const DATA' in src:
        i = src.index('{', src.index('=', src.index('const DATA')))
        depth = 0
        instr = False
        esc = False
        for j in range(i, len(src)):
            ch = src[j]
            if instr:
                if esc: esc = False
                elif ch == '\\': esc = True
                elif ch == '"': instr = False
                continue
            if ch == '"': instr = True
            elif ch == '{': depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0:
                    return json.loads(src[i:j + 1])
    data = {}
    for f in sorted((root / 'data').glob('*.json'), key=_part_key):
        part = json.loads(f.read_text(encoding='utf-8'))
        if not isinstance(part, dict):
            continue
        for k, v in part.items():
            # places-2.json 처럼 나눠 담은 목록은 이어 붙인다(2026-12-14)
            if isinstance(data.get(k), list) and isinstance(v, list):
                data[k] = data[k] + v
            else:
                data[k] = v
    return data


def _part_key(f):
    """places.json → places-2.json 순서로 읽는다(목록 순서 유지)."""
    m = re.match(r'(.+?)(?:-(\d+))?\.json$', f.name)
    return (m.group(1), int(m.group(2))) if m and m.group(2) else ((m.group(1), 1) if m else (f.name, 1))


DATA = _load_data()

def names(lst):
    out = []
    for it in lst:
        n = (it.get('n') or '').strip()
        if n and n not in out:
            out.append(n)
    return out

CAT = [('병의원·약국', 'hospital', names((DATA.get('places') or [])) + names(_clin := [])),
       ('마트·편의', 'mart', []), ('운동·체육', 'sports', []), ('놀이터·키즈', 'kids', []),
       ('나들이', 'trip', [])]

# places 는 카테고리별로 나눠야 한다
by = {'hospital': [], 'mart': [], 'sports': [], 'kids': []}
for p in DATA.get('places') or []:
    c = p.get('g') or ''
    if c in ('clinic', 'pharm'): by['hospital'].append(p)
    elif c.startswith('mart'): by['mart'].append(p)
    elif c.startswith('fit'): by['sports'].append(p)
    elif c.startswith('park'): by['kids'].append(p)
# 병의원·약국은 data-clinic-1.js·data-clinic-2.js(별도 파일)에 있으므로 index.html 안 값과 합친다
CLINIC = []
for cf in sorted(root.glob('data-clinic*.js')):
    clinic_src = cf.read_text(encoding='utf-8')
    k = clinic_src.index('= [')
    CLINIC += json.loads(clinic_src[k + 1: clinic_src.rindex(';')])

blocks = [('병의원·약국', 'hospital', names(CLINIC) + names(by['hospital'])),
          ('마트·편의', 'mart', names(by['mart'])),
          ('운동·체육', 'sports', names(by['sports'])),
          ('놀이터·키즈', 'kids', names(by['kids'])),
          ('나들이', 'trip', names(DATA.get('kids') or [])),
          ('축제·공연', 'event', names(DATA.get('events') or [])),
          ('내주변할인', 'deal', names((DATA.get('deals') or {}).get('brands') or []))]

parts = ['<h2>대표 이름 전체 색인</h2>',
         '<p class="note">춘천시 사이트에 실제로 들어 있는 이름을 주제별로 모두 적었습니다. 제목을 누르면 그 목록으로 이동합니다.</p>']
tot = 0
for label, page, ns in blocks:
    seen = []
    for n in ns:
        if n not in seen:
            seen.append(n)
    if not seen:
        continue
    tot += len(seen)
    parts.append(f'<h3><a href="{page}/">{html.escape(label)}</a> <span class="n">{len(seen):,}</span></h3>')
    parts.append('<p class="note">' + html.escape(' · '.join(seen)) + '</p>')
section = '\n'.join(parts) + '\n'

gi = root / 'guide' / 'index.html'
s = gi.read_text(encoding='utf-8')
if '대표 이름 전체 색인' in s:
    s = re.sub(r'<h2>대표 이름 전체 색인</h2>.*?(?=<h2>)', '', s, flags=re.S)
anchor = '<h2>야간·휴일에도 진료하는 병원</h2>'
assert anchor in s
s = s.replace(anchor, section + anchor, 1)
gi.write_text(s, encoding='utf-8')
print('index names', tot, 'written', len(s))
