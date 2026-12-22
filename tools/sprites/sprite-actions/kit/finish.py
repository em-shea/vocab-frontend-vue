"""Clean one PixelLab clip into a strip: snap to the character's own colors, hard edges, ground line, checks.
python3 finish.py FRAMES_DIR SPRITE.png OUT.png [--size 64] [--mirror] [--skip-first] [--ground each|last|none]
  each = every frame's lowest pixel sits on the ground (walks); last = only the last frame is used to place
  the whole clip (knock-back); none = leave as generated."""
import argparse,glob
import numpy as np
from PIL import Image
p=argparse.ArgumentParser();p.add_argument('frames');p.add_argument('sprite');p.add_argument('out')
p.add_argument('--size',type=int,default=64);p.add_argument('--mirror',action='store_true');p.add_argument('--skip-first',action='store_true');p.add_argument('--ground',default='last',choices=['each','last','none'])
a=p.parse_args()
def rgba(f):return np.array(Image.open(f).convert('RGBA'))
s=rgba(a.sprite);PAL=np.unique(s[s[...,3]>0][:,:3],axis=0).astype(int)
sy=np.nonzero(s[...,3].any(1))[0];gap=s.shape[0]-1-sy[-1]           # empty rows under the standing sprite's feet
def snap(f):
    o=np.zeros_like(f);m=f[...,3]>=128;c=f[m][:,:3].astype(int)
    d=((c[:,None]-PAL[None])**2*np.array([2,4,3])).sum(-1);o[m,:3]=PAL[d.argmin(1)];o[m,3]=255
    return o,float(np.sqrt(d.min(1)).mean()) if len(c) else 0
fs=[rgba(f) for f in sorted(glob.glob(a.frames+'/*.png'))][a.skip_first:]
N=a.size;out=[];drift=[]
for f in fs:
    f,d=snap(f);drift.append(d);h,w=f.shape[:2];c=np.zeros((N,N,4),np.uint8)
    if h>N or w>N:
        ys,xs=np.nonzero(f[...,3]);assert np.ptp(ys)<N and np.ptp(xs)<N,'body bigger than canvas'
        y0=min(max(0,ys.max()+1+gap-N),h-N);x0=min(max(0,(xs.min()+xs.max()+1-N)//2),w-N);c=f[y0:y0+N,x0:x0+N].copy()
    else:c[N-h:,(N-w)//2:(N-w)//2+w]=f
    out.append(c)
low=lambda c:np.nonzero(c[...,3].any(1))[0].max()
def sh(c,k):
    o=np.zeros_like(c)
    if k>=0:o[k:]=c[:N-k]
    else:o[:k]=c[-k:]
    return o
g=N-1-gap
if a.ground=='each':out=[sh(c,g-low(c)) for c in out]
if a.ground=='last':k=g-low(out[-1]);out=[sh(c,k) for c in out]
if a.mirror:out=[c[:,::-1] for c in out]
Image.fromarray(np.concatenate(out,1)).save(a.out)
n0=int((out[0][...,3]>0).sum())
for i,c in enumerate(out):
    m=c[...,3]>0;edge=m[0].any()or m[-1].any()or m[:,0].any()or m[:,-1].any()
    print(f'frame {i}: ground {low(c)} (target {g}), size {m.sum()/n0:.0%} of frame 0, color drift {drift[i]:.0f}'+('  TOUCHES EDGE' if edge else ''))
