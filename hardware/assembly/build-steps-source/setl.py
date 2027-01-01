# replace one scene's label list or whole line: setl.py uses dict edits
import re,sys
def apply(ed,full={}):
    L=open('scenes.mjs').read().split('\n');seen=set()
    for i,l in enumerate(L):
        m=re.match(r"\s*e\('(\w+)'",l)
        if not m: continue
        k=m[1]
        if k in full: L[i]=full[k];seen.add(k)
        if k in ed:
            seen.add(k)
            t=ed[k].replace('\n','\\n')
            if 'labels:[' in l:
                a=l.index('labels:[');d=0;j=a+7
                while True:
                    if l[j]=='[':d+=1
                    if l[j]==']':
                        d-=1
                        if d==0:break
                    j+=1
                L[i]=l[:a]+'labels:['+t+']'+l[j+1:]
            else:
                a=l.rindex('}');L[i]=l[:a]+(',' if l[a-1] not in '{' else '')+'labels:['+t+']'+l[a:]
    print('missing',(set(ed)|set(full))-seen);open('scenes.mjs','w').write('\n'.join(L))
