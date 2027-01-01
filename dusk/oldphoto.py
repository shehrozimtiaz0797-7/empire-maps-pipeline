import sys;import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
# python oldphoto.py in.png out.jpg "TEXT"  -> an old brown photograph with a paper edge
f,out,s=sys.argv[1:4];a=np.asarray(Image.open(f).convert('L')).astype(float)/255;h,w=a.shape;r=np.random.default_rng(3);a=np.clip(a*1.45+.05,0,1)**.85;yy,xx=np.mgrid[0:h,0:w];a*=1-.45*(((xx/w-.5)*1.5)**2+((yy/h-.5)*1.5)**2)
a+=cv2.resize(r.standard_normal((h//2,w//2)),(w,h))*.03;rgb=np.stack([a*.93+.06,a*.78+.04,a*.55+.02],2);m=cv2.resize(r.random((7,10)),(w,h),interpolation=cv2.INTER_CUBIC)[...,None];rgb*=(1-.16*np.clip(m,0,1));im=Image.fromarray((np.clip(rgb,0,1)*255).astype(np.uint8));d=ImageDraw.Draw(im)
for _ in range(14):x,y=int(r.integers(0,w)),int(r.integers(0,h));d.line([(x,y),(x+int(r.integers(-30,30)),y+int(r.integers(20,110)))],fill=(226,206,165),width=1)
F=ImageFont.truetype('Nunito.ttf',64);F.set_variation_by_axes([900]);B=34;o=Image.new('RGB',(w,h),(222,204,166));o.paste(im.crop((B,B,w-B,h-110)),(B,B));ImageDraw.Draw(o).text((w/2,h-56),s,font=F,fill=(70,42,20),anchor='mm');o.save(out,quality=92)
