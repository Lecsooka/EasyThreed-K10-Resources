"""Static check for a small, explicit K10 command subset. Never drives hardware."""
import argparse, collections, hashlib, json, math, re, sys
from pathlib import Path

ALLOWED = {'G0':'XYZEF','G1':'XYZEF','G28':'XYZ','G92':'E','G21':'','G90':'','G91':'',
           'M82':'','M83':'','M104':'S','M109':'S','M140':'S','M190':'S','M106':'S',
           'M107':'','M84':'','M117':'','T0':''}

def audit(file):
    if file.stat().st_size>150_000_000:
        raise ValueError('File over 150 MB')
    errors,warnings={},{}
    def mark(group,reason,line=None):
        if len(group)<50:
            group.setdefault(reason,n if line is None else line)
    def fail(reason):
        mark(errors,reason)
    def warn(reason,line=None):
        mark(warnings,reason,line)
    pos=[None]*3
    lo=[math.inf]*3
    hi=[-math.inf]*3
    xyz_abs=mm=e_abs=None
    e=net=feed=0
    peak=0
    nozzle=fan=waited=0
    off=False
    n=moves=layers=raft=last_command=0
    last=None
    tail=[]
    temps=set()
    counts=collections.Counter()
    retracts=collections.Counter()
    h=hashlib.sha256()
    data={}
    with file.open('rb') as stream:
        for n,raw in enumerate(stream,1):
            h.update(raw)
            if len(raw)>100000:
                raise ValueError('Line too long')
            l=raw.decode('utf-8-sig' if n==1 else 'utf-8').strip()
            if l.startswith(';LAYER:'):
                if int(l[7:])<0: raft+=1
                else: layers+=1
            if l.startswith((';TIME:', ';Filament used:', ';Layer height:',';FLAVOR:')):
                k,v=l[1:].split(':',1)
                data[k]=v.strip()[:90]
            tokens=l.partition(';')[0].split()
            if not tokens: continue
            last_command=n
            c=tokens[0].upper()
            if c not in ALLOWED:
                fail('unsupported:'+c[:30])
                continue
            counts[c]+=1
            if c=='M117': continue
            v={}
            for t in tokens[1:]:
                t=t.upper()
                if not re.fullmatch(r'[A-Z][+-]?(?:\d+(?:\.\d*)?|\.\d+)',t) or t[0] not in ALLOWED[c] or t[0] in v:
                    fail('unsupported_argument')
                    break
                v[t[0]]=float(t[1:])
                if not math.isfinite(v[t[0]]):
                    raise ValueError('Non-finite number')
            if c=='G21': mm=True
            elif c in ('G90','G91'):
                xyz_abs=e_abs=(c=='G90')
            elif c in ('M82','M83'):
                e_abs=(c=='M82')
                if not e_abs:warn('M83_verify_firmware')
            elif c=='G92':
                if 'E' not in v:fail('unknown_reset')
                else:e=v['E']
            elif c=='G28':
                if off:fail('motion_after_M84')
                if last:fail('homing_after_deposition')
                warn('home_assumed_zero')
                for i,k in enumerate('XYZ'):
                    if not v or k in v:pos[i]=0
            elif c in ('M140','M190'):
                if c=='M190' or v.get('S')!=0:fail('bed_heat_or_wait')
            elif c in ('M104','M109'):
                nozzle=v.get('S',-1)
                if nozzle:
                    temps.add(nozzle)
                    if not 180<=nozzle<=230:fail('nozzle_outside_range')
                if c=='M109':waited=nozzle
                elif nozzle!=waited:waited=0
                if c=='M109' and not nozzle:fail('wait_for_zero_temperature')
            elif c=='M106':
                fan=v.get('S',255)
                if not 0<=fan<=255:fail('fan_range')
            elif c=='M107':fan=0
            elif c=='M84':off=True
            elif c in ('G0','G1'):
                moves+=1
                if off:fail('motion_after_M84')
                if not mm:fail('missing_G21')
                feed=v.get('F',feed)
                if feed<=0:fail('unknown_feed')
                before=pos[:]
                for i,k in enumerate('XYZ'):
                    if k not in v:continue
                    if xyz_abs is None:fail('missing_xyz_mode_assumed_absolute')
                    if pos[i] is None:fail('motion_before_home')
                    pos[i]=v[k] if xyz_abs is not False else (pos[i] or 0)+v[k]
                    if not 0<=pos[i]<=100:fail(k+'_out_of_bounds')
                de=0
                if 'E' in v:
                    if e_abs is None:fail('unknown_E_mode')
                    de=v['E']-e if e_abs else v['E']
                    e+=de
                    net+=de
                    peak=max(peak,net)
                    if de<0:retracts[round(-de,5)]+=1
                    if de>0 and (not waited or not nozzle):fail('extrusion_before_temperature_wait')
                    if c=='G0' and de:warn('G0_with_extrusion')
                if None in pos:fail('unknown_position')
                if de>0 and before!=pos and None not in pos:
                    for i,x in enumerate(pos):
                        lo[i]=min(x,lo[i])
                        hi[i]=max(x,hi[i])
                    last=(n,pos[:])
                    tail=[]
                elif last and (before!=pos or de):
                    if len(tail)<2000:tail.append((n,pos[:],de,feed))
                    else:fail('long_tail')
    n=last_command or n
    if not last:fail('no_deposition')
    if nozzle:fail('nozzle_left_on')
    if fan:fail('fan_left_on')
    if not off:fail('missing_motor_release')
    if last:
        previous=last[1]
        zmax=hi[2]
        negatives=[]
        for line,point,delta,speed in tail:
            if delta<0: negatives.append(line)
            if point[:2]!=previous[:2] and min(previous[2],point[2])<=zmax:
                if negatives or math.dist(point[:2],last[1][:2])>0.5:
                    mark(errors,'XY_before_clearance',line)
                else:
                    warn('small_XY_adjustment_at_print_height',line)
            previous=point
        if len(negatives)>1:warn('multiple_end_retractions',negatives[1])
        if pos[2] is None or pos[2]<=zmax:fail('no_final_clearance')
        elif pos[2]-zmax<5:warn('limited_Z_clearance')
        if pos!=[100,0,100]:warn('different_from_reference_park')
    return dict(file=file.name,sha256=h.hexdigest(),header=data,counts=counts,moves=moves,
                model_layers=layers,raft_labels=raft,deposition_min=lo if last else None,
                deposition_max=hi if last else None,final_xyz=pos,temperatures=sorted(temps),
                filament_peak_mm=round(peak,5),retractions_mm=retracts,last_deposition=last,
                tail_line_xyz_deltaE_F=tail[-10:],errors_first_line=errors,warnings_first_line=warnings,
                physical_test='unknown',static_status='REVIEW' if errors else 'CHECKED_WITH_LIMITS')

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('file',type=Path)
    ap.add_argument('other',type=Path,nargs='?')
    a=ap.parse_args()
    try:
        reports=[audit(f) for f in (a.file,a.other) if f]
        out={'reports':reports}
        if a.other:
            x,y=reports
            out['differences']={k:[x[k],y[k]] for k in ('header','moves','model_layers','raft_labels',
                'deposition_min','deposition_max','final_xyz','temperatures','filament_peak_mm',
                'retractions_mm','errors_first_line') if x[k]!=y[k]}
        print(json.dumps(out,indent=2,allow_nan=False))
        sys.exit(int(any(r['errors_first_line'] for r in reports)))
    except (OSError,ValueError,TypeError,OverflowError) as err:
        print(json.dumps({'error':str(err)}))
        sys.exit(2)
