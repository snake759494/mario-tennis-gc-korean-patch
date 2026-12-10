import numpy as np
def glyphs(d,start=0xc794c,count=536):
    b=np.frombuffer(d[start:start+144*count],np.uint8)
    px=np.stack([(b>>6)&3,(b>>4)&3,(b>>2)&3,b&3],1).reshape(-1)
    return px.reshape(count,3,3,8,8).swapaxes(2,3).reshape(count,24,24)
def sheet(g,cols=16,scale=2):
    from PIL import Image
    n=len(g);rows=(n+cols-1)//cols;S=26
    cv=np.full((rows*S,cols*S),40,np.uint8)
    for k in range(n): cv[(k//cols)*S+1:(k//cols)*S+25,(k%cols)*S+1:(k%cols)*S+25]=g[k]*85
    return Image.fromarray(cv).resize((cv.shape[1]*scale,cv.shape[0]*scale),0)
