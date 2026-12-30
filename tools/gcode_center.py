"""Toy123D Cura paths. No output file unless --output is explicitly supplied."""
from pathlib import Path
from decimal import Decimal as D
import argparse, csv, hashlib, io, json, re, sys, types
sys.path.insert(0,str(Path(__file__).resolve().parent))
import k10_audit

ROOT=Path(__file__).resolve().parents[1]
SHA=lambda data:hashlib.sha256(data).hexdigest()
XY=re.compile(rb'(?<=\s)([XY])([+-]?\d+(?:\.\d+)?)')
def require(test,reason):
    if not test: raise ValueError(reason)
def read(p):
    require(p.is_file() and p.stat().st_size<=150000000,'Invalid file or over 150 MB')
    return p.read_bytes()
def split(raw):
    i=raw.index(b';Layer count:')
    stops=list(re.finditer(rb'(?m)^M107[ \t]*\r?\nG1 F\d+(?:\.\d+)? E[+-]?\d+(?:\.\d+)?[ \t]*\r?\n',raw[i:]))
    require(stops,'No supported final retraction')
    end=i+stops[-1].end()
    require(not re.search(rb'(?m)^;LAYER:',raw[end:]),'Incomplete body')
    require(re.match(rb'(?:G0 [^\r\n]*\r?\n)?(?:[ \t]*;[^\r\n]*\r?\n)*\s*(?:G92 E0|M104 S0)\b',raw[end:]),'Unrecognized closing block')
    require(not re.search(rb'(?m)^\s*(?:G20|G91|M83)(?:\s|;|$)',raw[:i]),'Unsupported source mode')
    return raw[:i],raw[i:end],raw[end:]
def trace(body):
    x=y=z=feed=None
    e=D(0)
    layer=None
    kind=b''
    for n,line in enumerate(body.splitlines(),1):
        if line.startswith(b';LAYER:'): layer=int(line[7:])
        if line.startswith(b';TYPE:'): kind=line[6:].strip()
        t=line.partition(b';')[0].split()
        if not t: continue
        if t==[b'G92',b'E0']: e=D(0);continue
        if t in ([b'M107'],[b'M106',b'S255']):continue
        require(t[0] in (b'G0',b'G1') and layer is not None,f'Unsupported block line {n}')
        a={}
        for word in t[1:]:
            require(re.fullmatch(rb'[XYZEF][+-]?\d{1,8}(?:\.\d{1,9})?',word) and word[:1] not in a,f'Invalid argument {n}')
            a[word[:1]]=D(word[1:].decode())
        ox,oy,oe=x,y,e
        x,y,z,e,feed=[a.get(k,v) for k,v in zip((b'X',b'Y',b'Z',b'E',b'F'),(x,y,z,e,feed))]
        require(None not in (x,y,z,feed) and feed>0 and (ox is not None or e==0),'Unknown first position/feed')
        vec=None if ox is None else (x-ox,y-oy)
        yield n,x,y,z,e-oe,feed,vec,layer,kind

def plan(body):
    lo=[D('Infinity')]*2; hi=[-D('Infinity')]*2
    count=0;zmax=D(0);speed=D(0)
    for _,x,y,z,de,f,v,layer,kind in trace(body):
        if de>0 and v and v!=(0,0):
            count+=1;zmax=max(zmax,z);speed=max(speed,f)
            for i,t in enumerate((x,y)):
                lo[i]=min(lo[i],t,t-v[i]);hi[i]=max(hi[i],t,t-v[i])
    require(count,'No deposition')
    dx,dy=[50-(l+h)/2 for l,h in zip(lo,hi)]
    return dict(dx=dx,dy=dy,margin=min(*lo,100-max(hi)),centered_margin=min(50-(h-l)/2 for l,h in zip(lo,hi)),zmax=zmax,segments=count,max_feed_mm_min=speed)
def shift(body,dx,dy):
    if not dx and not dy:return body
    def sub(m):
        v=D(m[2].decode())+(dx if m[1]==b'X' else dy)
        return m[1]+format(v,'f').encode()
    formlines=[]
    for line in body.splitlines(True):
        a,b,c=line.partition(b';')
        formlines.append(XY.sub(sub,a)+b+c)
    return b''.join(formlines)
def compare(old,new):
    require(XY.sub(rb'\1',old)==XY.sub(rb'\1',new),'Change outside XY values')
    delta=None;count=0
    for a,b in zip(trace(old),trace(new),strict=True):
        diff=(b[1]-a[1],b[2]-a[2])
        if delta is None:delta=diff
        require(diff==delta and a[0]==b[0] and a[3:]==b[3:],f'Path mismatch at block line {a[0]}')
        count+=1
    require(count,'Empty block')
    return dict(moves=count,dx=delta[0],dy=delta[1],identical_block=old==new,delta_E_equal=True,segment_vectors_equal=True)
START=b'M109 S215.000000|G21|G90|M82|M107|G28 X0 Y0|G28 Z0|G1 Z15.0 F9000|G92 E0|G1 F200 E3|G92 E0||'.replace(b'|',b'\r\n')
END=b'M104 S0|M140 S0|G90|G1 Z100 F300|G1 X100 Y0 F1200|M84|'.replace(b'|',b'\r\n')
def candidate(raw,root):
    h=SHA(raw)
    with (root/'data/repairs.csv').open(encoding='ascii',newline='') as fp:
        rows=[r for r in csv.DictReader(fp) if r['source']==h]
    require(len(rows)==1 and rows[0]['group'] in ('A','B'),'Only exact A/B source hashes accepted')
    ref=rows[0]
    group=ref['group']
    start,end=START,END
    orig,body,_=split(raw)
    require(SHA(body)==ref['block'] and b'Y150' in orig and orig.startswith(b'M109 S215.'),'Unexpected source')
    p=plan(body)
    require(p['max_feed_mm_min']<=2400 and p['zmax']<=95,'Review speed or height')
    shifted=shift(body,p['dx'],p['dy']) if group=='B' else body
    check=compare(body,shifted)
    require(plan(shifted)['margin']>=2,'Insufficient margin')
    data=start+shifted+end
    require(SHA(data)==ref['result'],'Different from recorded repair')
    report=k10_audit.audit(types.SimpleNamespace(name='memory',stat=lambda:types.SimpleNamespace(st_size=len(data)),open=lambda mode:io.BytesIO(data)))
    require(not report['errors_first_line'] and set(report['warnings_first_line'])=={'home_assumed_zero'} and report['final_xyz']==[100,0,100],'Audit failed')
    return data,dict(group=group,comparison=check,sha256=SHA(data),physical='unknown',warnings=report['warnings_first_line'])
def run():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source',type=Path)
    ap.add_argument('--check-repair',action='store_true')
    ap.add_argument('--output',type=Path)
    args=ap.parse_args()
    raw=read(args.source)
    if args.check_repair or args.output:
        require(SHA(raw) in {x['source'] for x in csv.DictReader((ROOT/'data/repairs.csv').read_text('ascii').splitlines())},'Unknown source hash')
    result={'scope':'absolute mm XYZ/E assumed; analysis only','plan':plan(split(raw)[1])}
    if args.check_repair or args.output:
        data,result=candidate(raw,ROOT)
        if args.output:
            require(args.output.suffix.lower()=='.gcode','Use .gcode')
            with args.output.open('xb') as f:f.write(data)
            require(read(args.output)==data,'Readback failed')
            result['output']=str(args.output)
    print(json.dumps(result,default=str))
if __name__=='__main__':
    try:run()
    except Exception as exc:sys.exit('REVIEW: '+str(exc))
