# -*- coding: utf-8 -*-
"""Convert a filled expert re-coding template into the input files of agreement.py.

Usage: python template_to_json.py <filled_template.xlsx> <out_dir>
Writes <out_dir>/expert.json (the expert's codes) and <out_dir>/key_classes_final.json and
<out_dir>/key_components_final.json (the final codes after adjudication, from the template's hidden sheet).
Then, for example:
  python agreement.py key_classes_final.json key_components_final.json expert.json coder_B_final.json stats.json final
reports the expert and model re-coder B against the final codes, and the expert against re-coder B.
"""
import json, os, sys
import openpyxl

SRC, OUT = sys.argv[1:3]
os.makedirs(OUT, exist_ok=True)
wb = openpyxl.load_workbook(SRC, data_only=True)


def rows(ws):
    return [[c.value for c in r] for r in ws.iter_rows(min_row=2)]


def clean(v):
    return ('' if v is None else str(v)).strip()


stm = {r[0]: clean(r[5]).upper() for r in rows(wb['Statements']) if r[0]}
com = {r[0]: {'outcome': clean(r[6]).upper(), 'cond': clean(r[7]) or '—'} for r in rows(wb['Components']) if r[0]}
for k, v in com.items():
    if v['outcome'] != 'C':
        v['cond'] = '—'
miss = [k for k, v in stm.items() if v not in ('N', 'I', 'G', 'V')] + [k for k, v in com.items() if v['outcome'] not in ('D', 'C', 'U')]
bad = [k for k, v in com.items() if v['outcome'] == 'C' and v['cond'] not in ('f', 'i', 'f, i')]
if miss or bad:
    raise SystemExit('uncoded or invalid rows: %s; C without a valid source: %s' % (', '.join(miss[:20]), ', '.join(bad[:20])))
ref = rows(wb['Reference'])
key_c = {r[0]: r[1] for r in ref if r[0]}
key_o = {r[3]: {'outcome': r[4], 'cond': (r[5] or '—') if r[4] == 'C' else '—'} for r in ref if r[3]}
assert set(key_c) == set(stm) and set(key_o) == set(com)
note = ' '.join(clean(r[6]) for r in rows(wb['Statements']) if r[0] and clean(r[6]))
json.dump({'statements': stm, 'components': com, 'comments': note}, open(os.path.join(OUT, 'expert.json'), 'w'), indent=1, ensure_ascii=False)
json.dump(key_c, open(os.path.join(OUT, 'key_classes_final.json'), 'w'), indent=1, ensure_ascii=False)
json.dump(key_o, open(os.path.join(OUT, 'key_components_final.json'), 'w'), indent=1, ensure_ascii=False)
print('statements', len(stm), 'component outcomes', len(com), '->', OUT)
