import numpy as np,json
from load import load
def lin(c): 
    v=[int(c[i:i+2],16)/255 for i in(1,3,5)]
    return [((x+.055)/1.055)**2.4 if x>.04045 else x/12.92 for x in v]
import sys
man=[];buf=b''
for x in load(sys.argv[1] if len(sys.argv)>1 else '/home/user/base.json'):
    base=lin(x['color'] or '#999999'); P=[];N=[];C=[]
    for f in x['faces']:
        J=x['I'][3*f['first']:3*(f['first']+f['count'])]
        if len(J)==0: continue
        P.append(x['P'][J]);N.append(x['N'][J]);C.append(np.tile(lin(f['color']) if f.get('color') else base,(len(J),1)))
    P,N,C=[np.concatenate(a).astype('<f4') for a in(P,N,C)]
    man.append(dict(n=x['n'],c=x['color'],off=len(buf),k=len(P),lo=P.min(0).tolist(),hi=P.max(0).tolist())); buf+=P.tobytes()+N.tobytes()+C.tobytes()
o=sys.argv[2] if len(sys.argv)>2 else 'geo'
open(f'web/{o}.bin','wb').write(buf);json.dump(man,open(f'web/{o}.json','w'));print(len(man),len(buf))
