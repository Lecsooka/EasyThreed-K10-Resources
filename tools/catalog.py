"""Build a public metadata index or a private catalog from extracted files."""
import argparse, csv, hashlib, json, shutil, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from gcode_preview import render

def build(output, folder=None, previews=False):
    if previews and not folder:
        raise ValueError('Previews require a local input folder')
    if folder and not folder.is_dir():
        raise ValueError('Expected an extracted folder')
    if folder and output.resolve().is_relative_to(ROOT):
        raise ValueError('Keep private catalogs outside the repository')
    with (ROOT / 'data/inventory.csv').open(encoding='ascii') as fp:
        rows = list(csv.reader(fp))[1:]
    known = {row[2] for row in rows}
    local = {}
    failed = 0
    if folder:
        for p in folder.rglob('*'):
            if p.suffix.lower() not in ('.gcode', '.stl') or p.is_symlink() or not p.is_file():
                continue
            if p.stat().st_size > 150_000_000 or not p.resolve().is_relative_to(folder.resolve()):
                continue
            with p.open('rb') as f:
                h = hashlib.file_digest(f, 'sha256').hexdigest()
            if h in known:
                local.setdefault(h, p)
        if not local:
            raise ValueError('No matching files. Extract archives separately first.')
    output.mkdir(parents=True, exist_ok=False)
    for name in ('index.html','style.css','catalog.js','viewer.js'):
        shutil.copyfile(ROOT / 'catalog' / name, output / name)
    labels=json.loads((ROOT/'data/labels.json').read_text('utf8'))
    records = []
    images = {}
    for row in rows:
        h = row[2]
        row[0], row[6] = int(row[0]), int(row[6])
        if folder:
            if h not in local:
                continue
            p = local[h]
            if previews and h not in images and p.suffix.lower()=='.gcode':
                try:
                    raw = p.read_bytes()
                    if hashlib.sha256(raw).hexdigest()!=h:
                        raise ValueError('Source changed')
                    png = render(raw)
                    with (output / (h+'.png')).open('xb') as f:
                        f.write(png)
                    images[h] = h+'.png'
                except (ValueError, ArithmeticError, IndexError):
                    failed += 1
                    images[h] = ''
            row.extend([p.name,images.get(h,'')])
        if not folder:
            row.extend(['',''])
        name,grams,minutes=labels[str(row[0])]
        row.extend([name,'',False,grams,minutes])
        records.append(row)
    data = json.dumps(records,ensure_ascii=True,separators=(',',':')).replace('<',r'\u003c')
    (output / 'inventory.js').write_text('const inventory='+data+';\n', encoding='ascii')
    print(len(records),'entries;',len(local),'matched hashes;',failed,'unsupported previews')

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('new_folder',type=Path)
    ap.add_argument('--input',type=Path)
    ap.add_argument('--previews',action='store_true')
    args=ap.parse_args()
    try:
        build(args.new_folder,args.input,args.previews)
    except (OSError,ValueError) as err:
        sys.exit(str(err))
