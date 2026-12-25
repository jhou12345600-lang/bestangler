import numpy as np, cv2
from rembg import new_session, remove
from PIL import Image
im = Image.open('cover_720.png').convert('RGB')
s = new_session('sam')
def seg(P,N,out):
    pts=[{"type":"point","data":list(p),"label":1} for p in P]+[{"type":"point","data":list(p),"label":0} for p in N]
    m=np.array(remove(im, session=s, sam_prompt=pts, only_mask=True)); cv2.imwrite(out,m); print(out,(m>127).mean(),flush=True)
seg([(520,700),(470,560),(600,820),(440,990),(650,560)],[(200,650),(650,300),(360,1200)],'mask_sam.png')
seg([(520,700),(470,560),(600,820),(440,990),(650,560),(360,760),(330,990),(470,940),(560,640),(690,900),(370,560),(440,500)],[(200,650),(650,300),(360,1200),(150,900),(100,1100),(640,1150),(300,860)],'mask_sam2.png')
seg([(150,480),(100,560),(150,700),(230,760),(90,840),(330,860),(240,600),(70,640)],[(500,700),(300,200),(30,500),(200,1000)],'mask_girl.png')
seg([(560,450),(545,480),(575,430)],[(480,560),(650,400),(620,600)],'mask_lure.png')
