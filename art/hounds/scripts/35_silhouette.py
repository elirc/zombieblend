"""Black outlines of the hounds (side, three-quarter, front) at 40 studs (70 degree vertical field of view, 1080p = 19.3 px per stud), enlarged 2x, from the exported GLB vertices:  python 35_silhouette.py <out.png>"""
import sys; S='C:/Users/elirc/OneDrive/Pictures/robloxxombie/art/zombies/scripts'; sys.path.insert(0,S)
import cglb, numpy as np; from PIL import Image, ImageDraw
ppu=540/(40*np.tan(np.radians(35))); ims=[]
for n in ('cinderjowl','stakejaw','doublebill'):
    ms,_,_=cglb.load('C:/Users/elirc/OneDrive/Pictures/robloxxombie/art/hounds/glb/hound_%s.glb'%n); row=[]
    for yaw in (90,-38,0):
        a=np.radians(yaw); im=Image.new('L',(210,130),150); d=ImageDraw.Draw(im)
        for V,T,_,_ in ms.values():
            x=V[:,0]*np.cos(a)+V[:,2]*np.sin(a); y=V[:,1]; p=np.c_[105+x*ppu,120-y*ppu]
            for t in T: d.polygon([tuple(p[k]) for k in t],fill=15)
        row.append(np.array(im.resize((420,260),0)))
    ims.append(np.concatenate(row,1))
Image.fromarray(np.concatenate(ims,0)).save(sys.argv[1])
