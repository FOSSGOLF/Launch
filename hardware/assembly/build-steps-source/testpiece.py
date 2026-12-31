# adds the thread test piece (STL) as body "test_piece" to web/geo.bin and web/geo.json. Run after pack.py
import numpy as np,json
b=open('/mnt/project-files/launch-monitor/cad-model-fixed-screen/print-files/test-piece/carbon-nylon_M10-thread-test-piece.stl','rb').read();n=int.from_bytes(b[80:84],'little')
v=np.frombuffer(b,dtype=np.dtype([('n','<3f4'),('v','<9f4'),('a','<u2')]),count=n,offset=84)['v'].reshape(-1,3).astype('<f4')
t=v.reshape(-1,3,3);nn=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);nn/=np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-9);N=np.repeat(nn,3,0).astype('<f4')
g=json.load(open('web/geo.json'));B=open('web/geo.bin','rb').read()
if g[-1]['n']=='test_piece':B=B[:g[-1]['off']];g=g[:-1]
col=[x for x in g if x['n']=='rear_leg'][0]['c'];C=np.tile([((x+.055)/1.055)**2.4 if x>.04045 else x/12.92 for x in [int(col[i:i+2],16)/255 for i in(1,3,5)]],(len(v),1)).astype('<f4')
g.append(dict(n='test_piece',c=col,off=len(B),k=len(v),lo=v.min(0).tolist(),hi=v.max(0).tolist()));open('web/geo.bin','wb').write(B+v.tobytes()+N.tobytes()+C.tobytes());json.dump(g,open('web/geo.json','w'))
