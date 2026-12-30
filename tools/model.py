"""Read-only mesh inventory. Python 3.11+, no third-party dependencies."""
import argparse, collections, json, math, re, struct, sys, zipfile
from pathlib import Path, PurePosixPath
import xml.etree.ElementTree as ET

LIMIT = 300_000

def require(test, message):
    if not test:
        raise ValueError(message)

def stl(path):
    require(path.stat().st_size <= 80_000_000, 'STL exceeds size limit')
    data = path.read_bytes()
    if len(data) >= 84 and 84 + 50 * struct.unpack_from('<I', data, 80)[0] == len(data):
        for rec in struct.iter_unpack('<12fH', memoryview(data)[84:]):
            yield rec[3:6], rec[6:9], rec[9:12]
    else:
        verts = []
        for line in data.decode('ascii').splitlines():
            tokens = line.lower().split()
            if tokens and tokens[0] == 'vertex':
                require(len(tokens) == 4, 'STL vertex')
                verts.append(tuple(map(float, tokens[1:])))
            if tokens and tokens[0] == 'endfacet':
                require(len(verts) == 3, 'STL facet')
                yield tuple(verts)
                verts = []
        require(not verts, 'Incomplete STL')

def xml(data):
    s = data.decode('utf-8-sig')
    require('<!DOCTYPE' not in s and '<!ENTITY' not in s, 'DTD unsupported')
    return ET.fromstring(s)

def items(z):
    names = z.namelist()
    require(len(names) <= 5000 and len(set(names)) == len(names), 'Too many ZIP entries or duplicate name')
    for n in names:
        require(not n.startswith('/') and '\\' not in n and ':' not in n and '..' not in PurePosixPath(n).parts, 'Invalid ZIP path')
    return [n for n in names if n.lower().endswith(('.stl','.3mf','.obj','.step','.scad','.gcode','.model'))]

def matrix(el):
    m = tuple(map(float, el.get('transform','1 0 0 0 1 0 0 0 1 0 0 0').split()))
    require(len(m)==12 and all(map(math.isfinite,m)), 'Invalid 3MF transform')
    return m

def three(z, files, info):
    models = [n for n in files if n.lower().endswith('.model')]
    require(len(models)==1, 'Expected one model')
    f = z.getinfo(models[0])
    require(f.file_size <= 40_000_000, '3MF XML too large')
    root = xml(z.read(f))
    require(not root.get('requiredextensions'), 'Required extensions unsupported')
    unit = root.get('unit','millimeter')
    scale = {'micron':.001,'millimeter':1,'centimeter':10,'meter':1000,'inch':25.4,'foot':304.8}[unit]
    info['unit'] = unit
    objs = root.findall('./{*}resources/{*}object')
    objects = {o.attrib['id']:o for o in objs}
    require(len(objects)==len(objs), 'Duplicate object ID')
    count = 0
    def walk(el, chain, seen):
        nonlocal count
        count += 1
        oid = el.attrib['objectid']
        require(count<=5000 and oid not in seen and len(chain)<30, 'Invalid 3MF reference')
        require(not any(k.endswith('}path') for k in el.attrib), 'External reference')
        obj = objects[oid]
        chain = [matrix(el)] + chain
        mesh = obj.find('{*}mesh')
        if mesh is None:
            components = obj.findall('./{*}components/{*}component')
            require(components, 'Unsupported object')
            for comp in components:
                yield from walk(comp, chain, seen | {oid})
            return
        vertices = []
        for v in mesh.findall('./{*}vertices/{*}vertex'):
            pt = tuple(float(v.attrib[k]) for k in 'xyz')
            for m in chain:
                pt = tuple(m[9+i]+sum(pt[j]*m[j*3+i] for j in range(3)) for i in range(3))
            vertices.append(tuple(x*scale for x in pt))
        for t in mesh.findall('./{*}triangles/{*}triangle'):
            ids = [int(t.attrib[k]) for k in ('v1','v2','v3')]
            require(all(0<=i<len(vertices) for i in ids),'3MF vertex index')
            yield tuple(vertices[i] for i in ids)
    build = root.findall('./{*}build/{*}item')
    info['build_items'] = len(build)
    for it in build:
        yield from walk(it, [], set())

def measure(tris, margin):
    lo, hi = [math.inf]*3, [-math.inf]*3
    edges = collections.Counter()
    balance = collections.Counter()
    n = bad = 0
    for n, (a,b,c) in enumerate(tris,1):
        require(n<=LIMIT,'Too many triangles')
        for i,col in enumerate(zip(a,b,c)):
            require(all(math.isfinite(x) and abs(x)<1e9 for x in col),'Invalid coordinate')
            lo[i],hi[i] = min(lo[i],*col),max(hi[i],*col)
        u,v = [[x-y for x,y in zip(p,a)] for p in (b,c)]
        if all(u[i]*v[i-1]==u[i-1]*v[i] for i in range(3)):
            bad += 1
        for x,y in ((a,b),(b,c),(c,a)):
            edge = (x,y) if x<y else (y,x)
            edges[edge]+=1
            balance[edge]+=1 if x<y else -1
    require(n>0,'No triangles')
    size = [round(y-x,5) for x,y in zip(lo,hi)]
    return dict(triangles=n,min_mm=lo,max_mm=hi,size_mm=size,
                xy_with_margin_mm=[round(x+2*margin,5) for x in size[:2]],
                degenerate=bad,open_edges=sum(v==1 for v in edges.values()),
                nonmanifold_edges=sum(v>2 for v in edges.values()),
                winding_conflicts=sum(v==2 and balance[k]!=0 for k,v in edges.items()))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('file',type=Path)
    ap.add_argument('--margin',type=float,default=0)
    args=ap.parse_args()
    require(math.isfinite(args.margin) and args.margin>=0,'Invalid margin')
    f=args.file
    info={'file':f.name,'margin_mm':args.margin}
    ext=f.suffix.lower()
    if ext=='.stl':
        info['unit']='assumed_mm'
        info.update(measure(stl(f),args.margin))
    elif ext in ('.3mf','.zip'):
        with zipfile.ZipFile(f) as z:
            files=items(z)
            if ext=='.zip':
                info['inventory_only']=files[:100]
                info['matching_files']=len(files)
            else:
                info.update(measure(three(z,files,info),args.margin))
    else:
        raise ValueError('Expected STL, 3MF or ZIP')
    print(json.dumps(info,indent=2))
    return int(any(info.get(k) for k in ('degenerate','open_edges','nonmanifold_edges','winding_conflicts')))

if __name__=='__main__':
    try:
        sys.exit(main())
    except (OSError,ValueError,KeyError,ET.ParseError,zipfile.BadZipFile,RuntimeError) as e:
        print(json.dumps({'error':str(e)}))
        sys.exit(2)
