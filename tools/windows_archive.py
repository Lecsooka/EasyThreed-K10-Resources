"""Stream RAR members in memory using Windows' archive reader."""
import ctypes as c, os
from pathlib import Path
d=c.CDLL(str(Path(os.environ['SystemRoot'])/'system32/archiveint.dll'))
P,I,W=c.c_void_p,c.c_int,c.c_wchar_p
def bind(name,ret,*args):
 fn=getattr(d,'archive_'+name);fn.restype=ret;fn.argtypes=args;return fn
new=bind('read_new',P)
free=bind('read_free',I,P)
enable=bind('read_support_format_all',I,P)
op=bind('read_open_filename_w',I,P,W,c.c_size_t)
nextentry=bind('read_next_header',I,P,c.POINTER(P))
name=bind('entry_pathname_w',W,P)
size=bind('entry_size',c.c_longlong,P)
read=bind('read_data',c.c_ssize_t,P,P,c.c_size_t)
err=bind('error_string',c.c_char_p,P)

def members(path):
    ar=new()
    if not ar: raise MemoryError()
    entry=P()
    buf=c.create_string_buffer(1024*1024)
    try:
        if enable(ar)<0 or op(ar,str(path.resolve()),65536)<0:
            raise ValueError('Cannot open archive')
        total=0
        for _ in range(5000):
            ret=nextentry(ar,c.byref(entry))
            if ret==1: return
            if ret<0: raise ValueError('Archive header error')
            label=Path(name(entry) or '').name
            if not label.lower().endswith(('.gcode','.stl')): continue
            n=size(entry)
            total+=n
            if not 0<n<=220000000 or total>2000000000: raise ValueError('Archive size limit')
            raw=bytearray()
            while len(raw)<n:
                k=read(ar,buf,min(len(buf),n-len(raw)))
                if k<=0: raise ValueError('Truncated member')
                raw.extend(buf[:k])
            yield label,bytes(raw)
        raise ValueError('Too many entries')
    finally:
        free(ar)
