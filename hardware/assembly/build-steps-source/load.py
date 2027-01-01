import json,numpy as np,base64,re
def load(p='/home/user/base.json'):
    d=json.load(open(p)); L=[]
    s,c=np.sin(np.radians(10)),np.cos(np.radians(10))
    # case frame axes in world: cx=(0,c,-s) cz=(0,s,c), new axes X=world X, Y=cx, Z=cz
    R=np.array([[1,0,0],[0,c,-s],[0,s,c]]); o=np.array([0,0,31.57])
    for b in d['bodies']:
        n=b['id'].split('#')[1]; S=d['shapes'][b['shape']]; M=np.array(b['matrix']).reshape(4,4).T
        P=np.frombuffer(base64.b64decode(S['positions']),'<f4').reshape(-1,3)@M[:3,:3].T+M[:3,3]
        N=np.frombuffer(base64.b64decode(S['normals']),'<f4').reshape(-1,3)@M[:3,:3].T
        I=np.frombuffer(base64.b64decode(S['indices']),'<u4')
        L.append(dict(n=n,P=(P-o)@R.T,N=N@R.T,I=I,color=b.get('color'),faces=S['faces'],b=b,S=S))
    return L
if __name__=='__main__':
    L=load(); print(len(L), L[0]['b'].keys(), L[0]['S'].keys(), sum(len(x['I'])//3 for x in L))
    print({k:(v if len(str(v))<200 else '...') for k,v in L[0]['S'].items()} .keys(), str(L[0]['faces'][:2])[:400])
    for x in L: print(x['n'],x['color'],len(x['I'])//3,*(x['P'].min(0).round(0).astype(int)),*(x['P'].max(0).round(0).astype(int)))
