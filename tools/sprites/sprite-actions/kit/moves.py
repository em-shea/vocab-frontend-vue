"""Small sprite movements made from one 48x48 sprite: breathe, talk, hop, turn (and the abbot's plea).
Only moves or mirrors existing pixels, so every color stays the hero's own.
Usage: python3 moves.py SPRITE_DIR OUT_DIR
Per hero: head = boxes that nod; waist = row where the upper body bends; plant = weapon standing on
the ground (stays still); carry = weapons, hands or bags below the waist that move with the upper body.
Boxes are x0,y0,x1,y1, end not included."""
import sys,os,json
import numpy as np
from PIL import Image
H={
'du-qian':dict(head=[(21,4,30,14),(22,14,28,18)],waist=27,plant=[(0,0,13,48)],carry=[(33,23,39,31)]),
'hu-sanniang':dict(head=[(18,4,30,17)],waist=27,carry=[(6,27,17,41),(32,27,43,41)]),
'li-kui':dict(head=[(15,4,34,16),(20,16,30,22)],waist=29,carry=[(4,24,15,38),(34,24,45,38)]),
'lin-chong':dict(head=[(21,6,35,14),(23,14,28,17)],waist=31,plant=[(0,0,13,48)]),
'lu-zhishen':dict(head=[(18,6,31,16),(20,16,29,20)],waist=29,plant=[(0,0,13,48)],carry=[(35,27,41,34)]),
'ruan-xiaoer':dict(head=[(16,3,34,16)],waist=30,carry=[(5,16,15,39),(32,24,40,30)]),
'ruan-xiaoqi':dict(head=[(16,5,32,15),(21,15,28,16)],waist=29,carry=[(4,16,15,37),(31,24,36,33)]),
'ruan-xiaowu':dict(head=[(18,4,32,16)],waist=29,carry=[(35,24,40,33)]),
'song-jiang':dict(head=[(21,6,30,15),(22,15,28,18)],waist=28,plant=[(0,0,14,48),(14,7,15,13)],text=(5,8,12,28)),
'song-wan':dict(head=[(20,4,28,16),(21,16,27,21)],waist=29,plant=[(36,3,42,17),(38,17,48,48)],carry=[(8,20,16,32)]),
'wu-song':dict(head=[(17,5,32,16),(20,16,30,18),(23,18,28,21)],waist=29,carry=[(5,24,17,43),(34,24,38,34)]),
'wu-yong':dict(head=[(20,5,30,16),(22,16,28,18)],waist=31),
'yan-qing':dict(head=[(18,3,34,15),(23,15,31,16)],waist=25),
'zhu-gui':dict(head=[(19,3,29,15)],waist=26,carry=[(8,18,17,34),(33,14,44,36)]),
'marshal-hong':dict(head=[(7,4,39,16),(24,16,27,18)],waist=31,carry=[(10,24,14,33),(35,24,39,33)]),
'the-abbot':dict(head=[(21,4,29,15),(24,15,29,21)],waist=31,carry=[(9,16,17,31)]),
}
def mask(bs):
    m=np.zeros((48,48),bool)
    for a,b,c,d in bs or []:m[b:d,a:c]=1
    return m
def put(out,src,m,dx=0,dy=0):
    ys,xs=np.nonzero(m&(src[...,3]>0))
    Y,X=ys+dy,xs+dx;k=(Y>=0)&(Y<48)&(X>=0)&(X<48)
    out[Y[k],X[k]]=src[ys[k],xs[k]]
def pose(a,h,head=0,body=0,legs=0,plant=0):
    """Offsets in px, positive = down."""
    hd=mask(h['head']);pl=mask(h.get('plant'));ca=mask(h.get('carry'))&~pl&~hd
    yy=np.arange(48)[:,None]+np.zeros((1,48),int)
    leg=(yy>=h['waist'])&~ca&~pl&~hd;tor=~leg&~ca&~pl&~hd
    out=np.zeros_like(a)
    put(out,a,pl,dy=plant);put(out,a,leg,dy=legs);put(out,a,tor,dy=body);put(out,a,ca,dy=body);put(out,a,hd,dy=head)
    # close 1-2 px gaps that opened between parts, using the color just below
    o=out[...,3]>0
    for g in(1,2):
        for y in range(1,48-g):
            hole=(~o[y:y+g]).all(0)&o[y-1]&o[y+g]
            was=np.array([(a[max(0,y-2):y+g+2,x,3]>0).all() for x in range(48)])
            for x in np.nonzero(hole&was)[0]:out[y:y+g,x]=out[y+g,x]
        o=out[...,3]>0
    return out
def squeeze(a,k,axis):
    out=np.zeros_like(a)
    for x in range(48):
        s=axis+(x+.5-axis)/k
        if 0<=s<48:out[:,x]=a[:,int(s)]
        for c in range(max(0,int(axis+(x-axis)/k)),min(48,int(np.ceil(axis+(x+1-axis)/k)))):  # keep thin poles
            e=out[:,x,3]==0;out[e,x]=a[e,c]
    return out
def mirror(a,h):
    b=a.copy()
    if 'text' in h:  # writing must not read backwards
        x0,y0,x1,y1=h['text'];b[y0:y1,x0:x1]=b[y0:y1,x0:x1][:,::-1]
    return b[:,::-1]
def big(a,up=0):  # 64x64, ground the same distance from the bottom edge as on 48x48
    o=np.zeros((64,64,4),np.uint8);o[16-up:64-up,8:56]=a;return o
def moves(a,h):
    P=lambda **k:pose(a,h,**k)
    r={}
    r['breathe']=([a,P(body=1),P(body=1,head=1),P(head=1)],[420,140,420,140])
    r['talk']=([a,P(head=1),P(head=2),P(head=1)],[130,70,130,90])
    r['hop']=([big(a),big(P(head=2,body=2)),big(P(head=-1,body=-1),2),big(a,6),big(P(body=1,head=1),8),big(a,5),big(P(head=2,body=2)),big(P(head=1,body=1))],[80,110,50,60,110,60,100,80])
    m=mirror(a,h)
    c=(a[...,3]>0).any(0).nonzero()[0];ax=24
    r['turn']=([a,squeeze(a,.75,ax),squeeze(a,.5,ax),squeeze(m,.5,ax),squeeze(m,.75,ax),m],[80,60,50,50,60,120])
    return r
def plea(a):
    """Abbot, approved door-blocking pose (candidate 16), turned to face left: palm pushes out while he bows his head."""
    h=dict(head=[(20,4,29,15),(23,15,28,20)],waist=31)
    hand=mask([(31,12,41,32)])
    def f(dx,hd):
        b=a.copy();b[hand]=0;o=pose(b,h,head=hd);
        if dx:put(o,a,mask([(30,12,32,32)]))
        put(o,a,hand,dx=dx);return o[:,::-1]
    return [f(0,0),f(1,0),f(1,1),f(0,1)],[200,120,260,140]
if __name__=='__main__':
    S,O=sys.argv[1:3];man={}
    def save(n,act,fr,ms,loop):
        os.makedirs(f'{O}/{n}',exist_ok=True)
        Image.fromarray(np.concatenate(fr,1)).save(f'{O}/{n}/{n}-{act}.png')
        man.setdefault(n,{})[act]=dict(file=f'{n}/{n}-{act}.png',frames=len(fr),size=fr[0].shape[0],ms=ms,loop=loop)
    for n,h in H.items():
        a=np.array(Image.open(f'{S}/{n}.png').convert('RGBA'));pal={tuple(p) for p in a[a[...,3]>0]}
        for act,(fr,ms) in moves(a,h).items():
            assert all({tuple(p) for p in f[f[...,3]>0]}<=pal for f in fr)
            save(n,act,fr,ms,act in('breathe','talk'))
    a=np.array(Image.open(f'{S}/abbot-16.png').convert('RGBA'));fr,ms=plea(a);save('the-abbot','plead-faces-left',fr,ms,True)
    json.dump(man,open(f'{O}/frames.json','w'),indent=1)
