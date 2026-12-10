"""Camelot LZ02 (Mario Golf TT / Mario Tennis GC)."""
import struct
def decompress(d, ret_end=False):
    typ=d[0]; size=int.from_bytes(d[1:4],'big'); i=4; out=bytearray(); flags=0; nb=0
    while True:
        if nb==0: flags=d[i]; i+=1; nb=8
        bit=flags&0x80; flags=(flags<<1)&0xff; nb-=1
        if not bit:
            out.append(d[i]); i+=1
        else:
            b1,b2=d[i],d[i+1]; i+=2
            dist=((b1&0xf0)<<4)|b2; ln=(b1&0xf)+1
            if ln==2 and False: pass
            if (b1&0xf)==0:
                if dist==0: break
                ln=d[i]+17; i+=1
            p=len(out)-dist
            for k in range(ln): out.append(out[p+k])
    return (bytes(out),i) if ret_end else bytes(out)

def compress(data, typ=1, extra=b''):
    n=len(data); out=bytearray([typ])+n.to_bytes(3,'big')
    head={}; prev=[-1]*n
    def ins(p):
        if p+3<=n:
            k=data[p:p+3]; prev[p]=head.get(k,-1); head[k]=p
    i=0; fpos=len(out); out.append(0); nb=0; fl=0
    def flag(b):
        nonlocal fpos,nb,fl
        if nb==8:
            out[fpos]=fl; fpos=len(out); out.append(0); nb=0; fl=0
        fl|=(b<<(7-nb)); nb+=1
    while i<n:
        bl=0;bd=0
        if i+3<=n:
            c=head.get(data[i:i+3],-1); tries=0
            m=min(272,n-i)
            while c>=0 and i-c<=0xfff and tries<128:
                l=0
                while l<m and data[c+l]==data[i+l]: l+=1
                if l>bl: bl,bd=l,i-c
                if l==m: break
                c=prev[c]; tries+=1
        if bl>=3:
            flag(1)
            if bl<=16: out+=bytes([((bd>>4)&0xf0)|(bl-1), bd&0xff])
            else: out+=bytes([(bd>>4)&0xf0, bd&0xff, bl-17])
            for k in range(bl): ins(i+k)
            i+=bl
        else:
            flag(0); out.append(data[i]); ins(i); i+=1
    flag(1); out+=b'\x00\x00'
    out[fpos]=fl
    return bytes(out)+extra

def compress_opt(data, typ=1, extra=b'', tries=48):
    """optimal-parse LZ02 (bit cost DP)."""
    n=len(data)
    head={}; prev=[-1]*n
    ml=[0]*n; md=[0]*n
    for i in range(n):
        if i+3<=n:
            k=data[i:i+3]; c=head.get(k,-1); bl=0; bd=0; t=0
            m=min(272,n-i)
            while c>=0 and i-c<=0xfff and t<tries:
                if data[c+bl]==data[i+bl] if bl<m else False:
                    l=0
                    while l<m and data[c+l]==data[i+l]: l+=1
                    if l>bl: bl,bd=l,i-c
                    if l==m: break
                c=prev[c]; t+=1
            ml[i]=bl; md[i]=bd
            prev[i]=head.get(k,-1); head[k]=i
    INF=1<<60
    cost=[INF]*(n+1); cost[n]=0; ch=[0]*(n+1)
    for i in range(n-1,-1,-1):
        best=cost[i+1]+9; bc=1
        L=ml[i]
        if L>=3:
            for l in range(3,min(L,16)+1):
                c=cost[i+l]+17
                if c<best: best=c; bc=l
            if L>16:
                for l in (L,17,L-1):
                    if 17<=l<=L:
                        c=cost[i+l]+25
                        if c<best: best=c; bc=l
        cost[i]=best; ch[i]=bc
    out=bytearray([typ])+n.to_bytes(3,'big')
    fpos=len(out); out.append(0); nb=0; fl=0
    def flag(b):
        nonlocal fpos,nb,fl
        if nb==8:
            out[fpos]=fl; fpos=len(out); out.append(0); nb=0; fl=0
        fl|=(b<<(7-nb)); nb+=1
    i=0
    while i<n:
        l=ch[i]
        if l==1:
            flag(0); out.append(data[i]); i+=1
        else:
            bd=md[i]; flag(1)
            if l<=16: out+=bytes([((bd>>4)&0xf0)|(l-1), bd&0xff])
            else: out+=bytes([(bd>>4)&0xf0, bd&0xff, l-17])
            i+=l
    flag(1); out+=b'\x00\x00'
    out[fpos]=fl
    return bytes(out)+extra
