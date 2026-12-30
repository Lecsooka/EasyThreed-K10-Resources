"""Build the offline illustrated catalog. Original files stay untouched."""
from pathlib import Path
import argparse, base64, concurrent.futures as cf, csv, gzip, json, os, shutil, sys, zipfile
from decimal import Decimal
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import gcode_center as center

def table(key):
    with (ROOT/'data'/key).open(encoding='ascii') as f:
        return list(csv.DictReader(f))

INDEX=table('inventory.csv')
KNOWN={r['source']:r for r in INDEX}
FIX={r['source']:r for r in table('repairs.csv')}

def files(p):
    if p.suffix.lower()=='.rar':
        from windows_archive import members
        yield from members(p)
    elif p.suffix.lower()=='.zip':
        with zipfile.ZipFile(p) as z:
            if len(z.infolist())>5000 or sum(i.file_size for i in z.infolist())>2_000_000_000:
                raise ValueError('ZIP exceeds limits')
            for item in z.infolist():
                if item.filename.lower().endswith(('.gcode','.stl')) and item.file_size<=220000000:
                    yield Path(item.filename).name,z.read(item)
    elif p.stat().st_size<=220000000:
        yield p.name,p.read_bytes()

def make_copy(raw,h,row):
    ref=FIX[h]
    _,body,_=center.split(raw)
    center.require(center.SHA(body)==ref['block'],'Unexpected block')
    if ref['group']=='B':
        body=center.shift(body,Decimal(row['dx_mm']),Decimal(row['dy_mm']))
    data=center.START+body+center.END
    center.require(center.SHA(data)==ref['result'],'Unexpected output hash')
    return data

def pack(callback,h,data):
    encoded=base64.b64encode(gzip.compress(data,compresslevel=2,mtime=0))
    return callback.encode()+b'("'+h.encode()+b'","'+encoded+b'");'

def process(job):
    p,dest=job
    found=[]
    try:
        from surfaces import points,thumbnail,np
        for label,raw in files(p):
            h=center.SHA(raw)
            if h not in KNOWN: continue
            row=KNOWN[h]
            if row['status']=='STL':
                found.append([h,label,'',False])
                continue
            if h in FIX: raw=make_copy(raw,h,row)
            key=center.SHA(raw)
            save=row['status'] in ('Screened','Modified A','Modified B')
            cloud=points(raw)
            if cloud is None: raise ValueError('No surface paths')
            thumb=thumbnail(cloud.astype(np.int32),key)
            cloud[1:]=np.diff(cloud,axis=0)
            outputs=[('thumbs',key+'.webp',thumb),('shapes',key+'.js',pack('loadShape',key,cloud.tobytes()))]
            if save: outputs.append(('jobs',key+'.js',pack('jobBytes',key,raw)))
            for folder,name,data in outputs:
                f=dest/folder/name
                if f.is_symlink(): raise ValueError('Unexpected link')
                try:
                    with f.open('xb') as stream:
                        stream.write(data)
                except FileExistsError:
                    # Identical input hashes share one target. Verify after joining.
                    pass
            found.append([h,label,key,save])
        return found,''
    except Exception as exc:
        return found,p.name+' - '+str(exc)

def finish(dest,found):
    names=json.loads((ROOT/'data/labels.json').read_text('utf8'))
    rows=[]
    for _,_,key,enabled in found.values():
        if key:
            paths=[dest/'thumbs'/(key+'.webp'),dest/'shapes'/(key+'.js')]
            if enabled: paths.append(dest/'jobs'/(key+'.js'))
            if any(not p.is_file() or p.stat().st_size==0 for p in paths):
                raise ValueError('Missing gallery data for '+key)
    for r in INDEX:
        h=r['source']
        if h not in found: continue
        _,label,key,save=found[h]
        i=int(r['id'])
        title,grams,minutes=names[str(i)]
        rows.append([i,r['folder'],h,r['status'],r['group'],r['topics'],int(r['uncertain']),
                     r['dx_mm'],r['dy_mm'],label,'thumbs/'+key+'.webp' if key else '',
                     title,key,save,grams,minutes])
    if not rows: raise ValueError('No matching files. Check your extracted input.')
    for file in ('index.html','catalog.js','style.css','viewer.js'):
        shutil.copyfile(ROOT/'catalog'/file,dest/file)
    (dest/'inventory.js').write_text('const inventory='+json.dumps(rows,ensure_ascii=True,separators=(',',':')).replace('<',r'\u003c')+';\n','ascii')
    print(len(rows),'of',len(INDEX),'entries;',sum(bool(r[12]) for r in rows),'views;',sum(r[13] for r in rows),'save buttons.')
    print('Open index.html in your new folder.')

def build(src,dest,workers,archives):
    import surfaces
    if not src.is_dir() or dest.resolve().is_relative_to(ROOT) or dest.resolve().is_relative_to(src.resolve()):
        raise ValueError('Use a new folder outside the repository and input directory.')
    extensions={'.gcode','.stl'}
    if archives:
        extensions.add('.zip')
        if os.name=='nt': extensions.add('.rar')
        else: print('Extract RAR files first on this platform.')
    paths=sorted(p for p in src.rglob('*') if p.suffix.lower() in extensions and p.is_file()
                 and not p.is_symlink() and p.resolve().is_relative_to(src.resolve()))
    if not paths: raise ValueError('No input files. Extract the outer 7z archive first.')
    dest.mkdir(parents=True,exist_ok=False)
    for folder in ('thumbs','shapes','jobs'): (dest/folder).mkdir()
    found={}
    warnings=[]
    with cf.ProcessPoolExecutor(workers) as pool:
        results=pool.map(process,((p,dest) for p in paths))
        with (dest/'matches.jsonl').open('x',encoding='utf8') as fp:
            for n,(items,warning) in enumerate(results,1):
                if warning:
                    print('Skipped:',warning,flush=True)
                    warnings.append(warning)
                for item in items:
                    found.setdefault(item[0],item)
                    fp.write(json.dumps(item)+'\n')
                if n%25==0 or n==len(paths):
                    fp.flush()
                    print(n,'/',len(paths),'inputs;',len(found),'distinct matches',flush=True)
    if warnings: (dest/'skipped.txt').write_text('\n'.join(warnings),'utf8')
    finish(dest,found)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('input',type=Path)
    ap.add_argument('output',type=Path)
    ap.add_argument('--workers',type=int,choices=range(1,13),default=2)
    ap.add_argument('--archives',action='store_true',help='Also read nested ZIP and Windows RAR packages')
    args=ap.parse_args()
    try: build(args.input,args.output,args.workers,args.archives)
    except (OSError,ValueError,ImportError) as err: sys.exit(str(err))
