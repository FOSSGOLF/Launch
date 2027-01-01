import json,os,sys
from PIL import Image
os.chdir('/home/user/ins');u=open('used.txt').read().split(',')+['m2','m3'];sz={}
th=dict(test='t1',feet='a4',lower='b2',upper='c3',radars='d1',plates='e2',servos='f1',cameras='g2',pi='h2',screen='i4',legbar='j1',back='k8',battery='l5')
for d in('page/pics','pdf/pics'):os.makedirs(d,exist_ok=True)
for i in u:
    a=Image.open(f'out/{i}.png').convert('RGB');sz[i]=a.size
    a.save(f'page/pics/{i}.webp',quality=80,method=6);b=a.resize((1100,a.height*1100//a.width),Image.LANCZOS);b.save(f'pdf/pics/{i}.jpg',quality=84,optimize=True)
json.dump(sz,open('sizes.json','w'))
for c in th:
    a=Image.open(f'out/th-{c}.png').convert('RGB');w,h=a.size;t=min(h,w*5//7);tw=t*7//5;a=a.crop(((w-tw)//2,(h-t)//2,(w+tw)//2,(h+t)//2)).resize((560,400),Image.LANCZOS)
    a.save(f'page/pics/th-{c}.webp',quality=78,method=6);a.save(f'pdf/pics/th-{c}.jpg',quality=84)
