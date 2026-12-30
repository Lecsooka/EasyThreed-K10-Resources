"""Offline checks. No external files or hardware required."""
from pathlib import Path
import collections, csv, hashlib, io, json, sys, tempfile, types, zipfile

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools'))
import gcode_center as center
from k10_audit import audit
from catalog import build

def check(ok, label):
    if not ok:
        raise ValueError(label)

def manifest(name):
    with (root/'data'/name).open(encoding='ascii') as f:
        return list(csv.DictReader(f))

def report(raw):
    return audit(types.SimpleNamespace(name='sample',stat=lambda:types.SimpleNamespace(st_size=len(raw)),open=lambda mode:io.BytesIO(raw)))

rows = manifest('inventory.csv')
repairs = manifest('repairs.csv')
check(len(rows)==3264 and len({r['id'] for r in rows})==3264, 'inventory')
check(len({r['source'] for r in rows})==3127, 'distinct sources')
check(collections.Counter(r['group'] for r in rows if r['group'])==dict(A=462,B=130,C=16,D=14,E=9),'groups')
check(sum(int(r['uncertain']) for r in rows)==174,'uncertainty')
check(len(repairs)==524 and len({r['source'] for r in repairs})==524, 'repair count')
check({(r['source'],r['group']) for r in repairs}=={(r['source'],r['group']) for r in rows if r['group'] in ('A','B')}, 'allowlist')
for r in repairs:
    for key in ('source','block','result'):
        check(len(bytes.fromhex(r[key]))==32,'fingerprint')
with zipfile.ZipFile(root/'cura/K10-PLA-Experimental.curaprofile') as z:
    check(len(z.namelist())==2 and z.testzip() is None,'profile')
    for member,filename in zip(z.namelist(),('global.ini','extruder.ini')):
        check(z.read(member).decode('ascii').splitlines()==(root/'cura'/filename).read_text('ascii').splitlines(),'profile contents')
with tempfile.TemporaryDirectory() as tmp:
    out=Path(tmp)/'catalog'
    build(out)
    check((out/'inventory.js').read_text('ascii')==(root/'catalog/inventory.js').read_text('ascii'),'catalog snapshot')
check('Y_out_of_bounds' in report(b'G21\nG90\nG28\nG1 X20 Y150 Z0.4 F1800\n')['errors_first_line'],'overtravel')
check('unsupported:G2' in report(b'G2 X8\n')['errors_first_line'],'unknown motion')
body=b';Layer count: 1\n;LAYER:0\nG0 X10 Y10 Z1 F1200\nG1 X20 E1\nG1 Y20 E2\nG92 E0\nG1 X10 E1\nM107\nG1 F900 E0\n'
plan=center.plan(body)
check(plan['dx']==35 and plan['dy']==35,'center')
new=center.shift(body,35,35)
check(center.compare(body,new)['moves']==5,'segments')
for bad in (new.replace(b'E2',b'E3'),new.replace(b'Y55',b'Y56')):
    try:
        center.compare(body,bad)
    except ValueError:
        continue
    raise AssertionError('Modified path accepted')
try:
    center.candidate(body,root)
except ValueError as exc:
    check('Only exact A/B source hashes accepted' == str(exc),'wrong rejection')
else:
    raise AssertionError('Unknown source accepted')
print('All offline checks passed.')
