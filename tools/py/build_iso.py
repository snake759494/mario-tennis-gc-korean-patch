"""copy orig iso -> out, write main.dol + replaced files (dict path->bytes in work/build/files)."""
import sys,os,struct,shutil,iso
src,out=sys.argv[1],sys.argv[2]
B='../../work/build'
if not os.path.exists(out) or '--fresh' in sys.argv: shutil.copyfile(src,out)
f=open(out,'r+b');f.seek(0x420);dol_off=struct.unpack('>I',f.read(4))[0]
dol=open(B+'/main.dol','rb').read();f.seek(dol_off);f.write(dol);f.close()
fd=B+'/files'
if os.path.isdir(fd):
    I=iso.ISO(out)
    L=[]
    for r,ds,fs in os.walk(fd):
        for n in fs:
            p=os.path.join(r,n);rel=os.path.relpath(p,fd).replace('\\','/')
            L.append((os.path.getsize(p)-I.info(rel)[1],rel,p))
    for g,rel,p in sorted(L):
        I.replace(rel,open(p,'rb').read())
    I.close()
print('ok')
