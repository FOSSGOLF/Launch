import sys
from PIL import Image,ImageDraw,ImageFont
ids=sys.argv[2].split(',');c=int(sys.argv[3]) if len(sys.argv)>3 else 2;w=int(sys.argv[4]) if len(sys.argv)>4 else 900
F=ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-SemiBoldItalic.otf',26)
ims=[]
for i in ids:
    a=Image.open(f'out/{i}.png').convert('RGB');a=a.resize((w,a.height*w//a.width),Image.LANCZOS);ImageDraw.Draw(a).text((10,8),i,fill='#c00',font=F);ims.append(a)
rows=[ims[i:i+c] for i in range(0,len(ims),c)];H=sum(max(a.height for a in r)+8 for r in rows);o=Image.new('RGB',(c*(w+8),H),'white');y=0
for r in rows:
    for j,a in enumerate(r):o.paste(a,(j*(w+8),y))
    y+=max(a.height for a in r)+8
o.save(sys.argv[1])
