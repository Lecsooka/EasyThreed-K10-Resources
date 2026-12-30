"""PNG preview: top, side, isometric. No printer connection."""
from pathlib import Path
import sys,struct,zlib,math,argparse
sys.path.insert(0,str(Path(__file__).resolve().parent))
from gcode_center import trace,split,read,require
def render(raw):
    head,body,_=split(raw)
    require(not any(l.split()[:1] in ([b'M83'],[b'G91'],[b'G20']) for l in head.splitlines()),'Unsupported positioning')
    w=360;W=3*w
    buf=[-1e9]*(W*w)
    def project(x,y,z):
        yield x,-y,z
        yield y,-z,x
        yield (x+y)*.7071,(x-y)*.34-z*.877,(x-y)*.62+z*.48
    def segments():
        for _,x,y,z,de,_,v,layer,kind in trace(body):
            if layer>=0 and kind in (b'WALL-OUTER',b'SKIN') and de>0 and v and v!=(0,0):
                yield (float(x-v[0]),float(y-v[1]),float(z)),(float(x),float(y),float(z))
    bounds=[[math.inf,math.inf,-math.inf,-math.inf] for _ in range(3)]
    for seg in segments():
        for point in seg:
            for b,(x,y,_) in zip(bounds,project(*point)):
                b[:]=min(b[0],x),min(b[1],y),max(b[2],x),max(b[3],y)
    require(math.isfinite(bounds[0][0]),'No labelled outer walls or skin')
    for a,b in segments():
        for i,((x,y,d),(u,v,e)) in enumerate(zip(project(*a),project(*b))):
            l,t,r,h=bounds[i];s=(w-20)/max(1,r-l,h-t)
            n=1+int(max(abs(x-u),abs(y-v))*s)
            for k in range(n+1):
                q=k/n;ax=int(w/2+(x+(u-x)*q-(r+l)/2)*s);ay=int(w/2+(y+(v-y)*q-(h+t)/2)*s)
                pos=ay*W+ax+i*w
                for off in (0,1,-1,W,-W):
                    buf[pos+off]=max(buf[pos+off],d+(e-d)*q)
    pixels=bytearray()
    for y in range(w):
        pixels.append(0)
        for x in range(W):
            p=y*W+x
            if buf[p]<-1e8:pixels.extend((243,247,248))
            else:
                shade=math.tanh((buf[p+1]-buf[p-1]+buf[p+W]-buf[p-W])*2)
                pixels.extend((29,int(122+63*shade),int(140+60*shade)))
    def chunk(tag,b):
        return struct.pack('>I',len(b))+tag+b+struct.pack('>I',zlib.crc32(tag+b))
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',W,w,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(pixels))+chunk(b'IEND',b'')
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source',type=Path);ap.add_argument('png',type=Path)
    args=ap.parse_args()
    try:
        require(args.png.suffix.lower()=='.png','Use .png')
        data=render(read(args.source))
        with args.png.open('xb') as f:f.write(data)
    except Exception as exc:sys.exit('REVIEW: '+str(exc))
