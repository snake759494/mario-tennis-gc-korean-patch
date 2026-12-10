import struct,charmap
TBL=0xda6ec
def table(d,t=TBL):
    offs=[];j=t
    while True:
        v=struct.unpack_from('>I',d,j)[0];j+=4
        if v==0xffffffff: break
        offs.append(v)
    return offs
def decode(d,o):
    s='';i=o;ctl=[]
    while True:
        b=d[i]
        if b==0: return s,i+1
        if b>=0x80:
            idx=((b&0x7f)<<8)|d[i+1];i+=2
            s+=charmap.JP[idx] if idx<len(charmap.JP) else '{G%X}'%idx
        elif b==1: s+='\n';i+=1
        elif b==7:
            s+='{07:%02X}'%d[i+1];i+=2
        elif b<0x20:
            s+='{%02X}'%b;i+=1
        else: s+=chr(b);i+=1
