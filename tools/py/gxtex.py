"""GX texture decode/encode + Camelot 0x0020af30 texture archive."""
import struct, numpy as np
BPP={0:4,1:8,2:8,3:16,4:16,5:16,6:32,8:4,9:8,10:16,14:4}
BLK={0:(8,8),1:(8,4),2:(8,4),3:(4,4),4:(4,4),5:(4,4),6:(4,4),8:(8,8),9:(8,4),10:(4,4),14:(8,8)}
def size(fmt,w,h):
    bw,bh=BLK[fmt]; W=(w+bw-1)//bw*bw; H=(h+bh-1)//bh*bh
    return W*H*BPP[fmt]//8
def c565(v):
    r=(v>>11)&31;g=(v>>5)&63;b=v&31
    return np.stack([(r<<3)|(r>>2),(g<<2)|(g>>4),(b<<3)|(b>>2),np.full_like(v,255)],-1)
def c5a3(v):
    o=np.zeros(v.shape+(4,),np.int32)
    op=(v&0x8000)!=0
    r=(v>>10)&31;g=(v>>5)&31;b=v&31
    o[op]=np.stack([(r<<3)|(r>>2),(g<<3)|(g>>2),(b<<3)|(b>>2),np.full_like(v,255)],-1)[op]
    a=(v>>12)&7;r=(v>>8)&15;g=(v>>4)&15;b=v&15
    o[~op]=np.stack([r*17,g*17,b*17,(a<<5)|(a<<2)|(a>>1)],-1)[~op]
    return o
def untile(vals,w,h,bw,bh):
    W=(w+bw-1)//bw*bw;H=(h+bh-1)//bh*bh
    a=vals.reshape(H//bh,W//bw,bh,bw,*vals.shape[1:])
    a=a.swapaxes(1,2).reshape(H,W,*vals.shape[1:])
    return a[:h,:w]
def tile(img,bw,bh):
    h,w=img.shape[:2];W=(w+bw-1)//bw*bw;H=(h+bh-1)//bh*bh
    p=np.zeros((H,W)+img.shape[2:],img.dtype);p[:h,:w]=img
    return p.reshape(H//bh,bh,W//bw,bw,*img.shape[2:]).swapaxes(1,2).reshape(-1,*img.shape[2:])
def decode(d,fmt,w,h,pal=None,palfmt=None):
    bw,bh=BLK[fmt];n=size(fmt,w,h);b=np.frombuffer(d[:n],np.uint8).astype(np.int32)
    if fmt in(0,8):
        v=np.stack([b>>4,b&15],1).reshape(-1)
        if fmt==0: v=v*17; px=np.stack([v,v,v,np.full_like(v,255)],-1)
        else: px=pal[v]
    elif fmt in(1,9):
        if fmt==1: px=np.stack([b,b,b,np.full_like(b,255)],-1)
        else: px=pal[b]
    elif fmt==2:
        i=(b&15)*17;a=(b>>4)*17;px=np.stack([i,i,i,a],-1)
    elif fmt==3:
        a=b[0::2];i=b[1::2];px=np.stack([i,i,i,a],-1)
    elif fmt==4: px=c565((b[0::2]<<8)|b[1::2])
    elif fmt==5: px=c5a3((b[0::2]<<8)|b[1::2])
    elif fmt==6:
        blk=b.reshape(-1,64);ar=blk[:,:32].reshape(-1,16,2);gb=blk[:,32:].reshape(-1,16,2)
        px=np.stack([ar[:,:,1],gb[:,:,0],gb[:,:,1],ar[:,:,0]],-1).reshape(-1,4)
    elif fmt==14:
        W=(w+7)//8*8;H=(h+7)//8*8;out=np.zeros((H,W,4),np.int32);k=0
        for by in range(0,H,8):
            for bx in range(0,W,8):
                for sy in (0,4):
                    for sx in (0,4):
                        s=d[k:k+8];k+=8
                        c0,c1=struct.unpack('>HH',s[:4]);cs=c565(np.array([c0,c1]))
                        cl=[cs[0],cs[1]]
                        if c0>c1: cl+= [(2*cs[0]+cs[1])//3,(cs[0]+2*cs[1])//3]
                        else: cl+=[(cs[0]+cs[1])//2,np.array([0,0,0,0])]
                        bits=struct.unpack('>I',s[4:])[0]
                        for y in range(4):
                            for x in range(4):
                                out[by+sy+y,bx+sx+x]=cl[(bits>>(30-2*(y*4+x)))&3]
        return out[:h,:w].astype(np.uint8)
    return untile(px,w,h,bw,bh).astype(np.uint8)
def palette(d,fmt,n):
    v=np.frombuffer(d[:n*2],'>u2').astype(np.int32)
    if fmt==0: return np.stack([v&0xff,v&0xff,v&0xff,v>>8],-1)
    if fmt==1: return c565(v)
    return c5a3(v)
class Arc:
    MAGIC=0x0020af30
    def __init__(s,d):
        s.d=bytearray(d);s.n=struct.unpack_from('>I',d,4)[0];s.ents=[]
        for i in range(s.n):
            ho=struct.unpack_from('>I',d,8+i*8)[0]+4  # offsets relative to +4? check
            s.ents.append(ho)

def arc_entries(d):
    n=struct.unpack_from('>I',d,4)[0];t=struct.unpack_from('>I',d,8)[0];r=[]
    for i in range(n):
        ho=struct.unpack_from('>I',d,t+i*8)[0]
        h,w=struct.unpack_from('>HH',d,ho);f=struct.unpack_from('>8I',d,ho+4)
        r.append(dict(hdr=ho,w=w,h=h,fmt=f[0],off=f[1],raw=f))
    return r

def _to565(c):
    c=np.clip(np.round(c),0,255).astype(np.int32)
    return ((c[...,0]>>3)<<11)|((c[...,1]>>2)<<5)|(c[...,2]>>3)
def _pal(c0,c1,three):
    a=c565(np.array([c0,c1]))[:,:3].astype(np.float32)
    if three: return np.stack([a[0],a[1],(a[0]+a[1])/2,np.zeros(3,np.float32)])
    return np.stack([a[0],a[1],(2*a[0]+a[1])/3,(a[0]+2*a[1])/3])
def _enc_block(px):
    """px: (16,4) uint8 -> 8 bytes"""
    rgb=px[:,:3].astype(np.float32);op=px[:,3]>=128
    if not op.any(): return b'\x00\x00\x00\x00\xff\xff\xff\xff'
    three=not op.all()
    pts=rgb[op]
    mu=pts.mean(0);d=pts-mu
    if len(pts)>1 and np.abs(d).sum()>0:
        u,s,vt=np.linalg.svd(d,full_matrices=False);ax=vt[0]
    else: ax=np.array([1,1,1],np.float32)
    t=d@ax;lo=mu+ax*t.min();hi=mu+ax*t.max()
    best=None
    cands=[(lo,hi),(pts.min(0),pts.max(0))]
    for it in range(2):
        for a,b in list(cands):
            e0,e1=int(_to565(a)),int(_to565(b))
            for x0,x1 in ((e0,e1),(e1,e0)):
                if three:
                    if x0>x1: x0,x1=x1,x0
                else:
                    if x0==x1:
                        if x0>0: x1=x0-1
                        else: x0=1
                    if x0<x1: x0,x1=x1,x0
                P=_pal(x0,x1,three);n=3 if three else 4
                dd=((pts[:,None,:]-P[None,:n,:])**2).sum(-1);idx=dd.argmin(1);err=dd.min(1).sum()
                if best is None or err<best[0]: best=(err,x0,x1,idx)
        # refit
        err,x0,x1,idx=best
        n=3 if three else 4
        w=np.array([0,1,.5,0])if three else np.array([0,1,1/3,2/3])
        ww=w[idx];A=np.stack([1-ww,ww],1)
        try:
            sol,_,_,_=np.linalg.lstsq(A,pts,rcond=None);cands=[(sol[0],sol[1])]
        except Exception: break
    err,x0,x1,idx=best
    full=np.full(16,3,np.int32);full[op]=idx
    bits=0
    for k in range(16): bits|=int(full[k])<<(30-2*k)
    return struct.pack('>HHI',x0,x1,bits)
def encode_cmpr(img):
    """img: HxWx4 uint8 -> bytes (padded to 8)"""
    h,w=img.shape[:2];W=(w+7)//8*8;H=(h+7)//8*8
    p=np.zeros((H,W,4),np.uint8);p[:h,:w]=img
    out=bytearray()
    for by in range(0,H,8):
        for bx in range(0,W,8):
            for sy in (0,4):
                for sx in (0,4):
                    out+=_enc_block(p[by+sy:by+sy+4,bx+sx:bx+sx+4].reshape(16,4))
    return bytes(out)


def encode_rgb5a3(img):
    a = np.asarray(img).astype(int)
    h, w = a.shape[:2]
    r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    op = ((1 << 15) | ((r >> 3) << 10) | ((g >> 3) << 5) | (b >> 3))
    tr = (((al >> 5) << 12) | ((r >> 4) << 8) | ((g >> 4) << 4) | (b >> 4))
    v = np.where(al >= 224, op, tr).astype('>u2')
    out = bytearray()
    for ty in range(0, h, 4):
        for tx in range(0, w, 4):
            out += v[ty:ty + 4, tx:tx + 4].tobytes()
    return bytes(out)
