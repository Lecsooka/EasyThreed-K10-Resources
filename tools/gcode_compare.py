"""Compare traditional Toy123D Cura blocks, independently of start/end."""
from pathlib import Path
import sys,json,argparse
sys.path.insert(0,str(Path(__file__).resolve().parent))
from gcode_center import compare,split,read,SHA,plan
def run():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('before',type=Path)
    ap.add_argument('after',type=Path)
    a=ap.parse_args()
    x,y=read(a.before),read(a.after)
    h,b,t=split(x);j,c,u=split(y)
    result=compare(b,c)
    result.update(before=SHA(x),after=SHA(y),header_changed=h!=j,footer_changed=t!=u,scope='block only; absolute mm XYZ/E assumed',after_plan=plan(c))
    print(json.dumps(result,default=str))
if __name__=='__main__':
    try:run()
    except Exception as exc:sys.exit('REVIEW: '+str(exc))
