import struct,capstone
class DOL:
    def __init__(s,p):
        d=s.d=open(p,'rb').read();s.sec=[]
        for i in range(18):
            o,a,z=struct.unpack_from('>I',d,i*4)[0],struct.unpack_from('>I',d,0x48+i*4)[0],struct.unpack_from('>I',d,0x90+i*4)[0]
            if z: s.sec.append((o,a,z,i<7))
    def off(s,a):
        for o,b,z,t in s.sec:
            if b<=a<b+z: return o+a-b
    def addr(s,f):
        for o,b,z,t in s.sec:
            if o<=f<o+z: return b+f-o
    def dis(s,a,n=40):
        md=capstone.Cs(capstone.CS_ARCH_PPC,capstone.CS_MODE_32|capstone.CS_MODE_BIG_ENDIAN)
        o=s.off(a);return list(md.disasm(s.d[o:o+n*4],a))
    def text(s):
        for o,b,z,t in s.sec:
            if t: yield o,b,z
