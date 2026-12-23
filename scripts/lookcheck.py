"""lookcheck.py: measure how a cartoon or comic picture is drawn: line, paint, shadow. Needs numpy and opencv.

  python3 lookcheck.py line    PICTURE [PICTURE ...] [box=x,y,w,h] [full=W]
  python3 lookcheck.py tones   PICTURE box=x,y,w,h [light=RRGGBB shadow=RRGGBB]
  python3 lookcheck.py share   PICTURE [box=x,y,w,h] [light=RRGGBB,RRGGBB shadow=RRGGBB,RRGGBB]
  python3 lookcheck.py compare PICTURE REFERENCE [REFERENCE ...]      add @x,y,w,h to each name to compare one material too
  python3 lookcheck.py selftest

line     width of the ink lines in pixels of a picture 1920 wide, contour against inner lines, colour of the ink
tones    light and shadow of ONE material: colours, brightness step, turn of hue, factor for red, green, blue
share    how much of the painted area is shadow, how much is nearly black
compare  our picture against the range of the references. Put a box of the same material (skin is best) behind each name:
         ours.png@590,160,300,400   or, when the wrong pair is found, with its colours: ours.png@590,160,300,400,e8c0a0,b08c7c
box      in the picture's own pixels. full=W: if the picture is a cut-out, the width the uncut frame would have in it.
Brightness runs from 0 to 255. How to choose stills and read the numbers: references/look-study.md.
Without references the last line of line, tones and share measures against ONE look: thin even ink, flat paint, daylight (AIM below).
"""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import os,re,sys
import cv2,numpy as np

# Aims for "what to change first" when there is no reference. They describe ONE look (thin even ink, flat paint, daylight).
# For another look measure your own references with `compare` and change them here.
AIM=dict(line=(1.7,2.7),ratio=(.8,1.3),even=1.8,step=(65,80),turn=20,spread=.16,shadow=(2,25),black=3.0)
W=1920
ONE='   what to change first, if thin even ink, flat paint and daylight are wanted: '
lum=lambda c:.3*c[...,2]+.59*c[...,1]+.11*c[...,0]
hexa=lambda c:'%02x%02x%02x'%tuple(int(round(float(v))) for v in c[::-1])
def unhex(s): s=s.lstrip('#'); return np.float32([int(s[4:6],16),int(s[2:4],16),int(s[:2],16)])
def hsv(c): h,s,_=cv2.cvtColor(np.float32([[c]])/255,cv2.COLOR_BGR2HSV)[0,0]; return float(h),100*float(s)
def turn(a,b): return (hsv(b)[0]-hsv(a)[0]+180)%360-180

def load(name,box=None,full=None):
    """picture scaled to a frame width of 1920, then cut to the box"""
    a=cv2.imread(name)
    if a is None: sys.exit('cannot open '+name)
    s=W/float(full or a.shape[1])
    if s!=1: a=cv2.resize(a,None,fx=s,fy=s,interpolation=cv2.INTER_AREA if s<1 else cv2.INTER_CUBIC)
    if box:
        x,y,w,h=[int(round(v*s)) for v in box]; a=a[max(y,0):y+h,max(x,0):x+w]
        if a.size==0: sys.exit('the box lies outside '+name)
    return a

# ---------------------------------------------------------------- line
def lines(a):
    """samples across each dark line: full width at half depth, sub-pixel. Returns None or a dict of measures."""
    g=lum(a.astype(np.float32)); Hh,Ww=g.shape; R=14
    if min(Hh,Ww)<2*R+4: return None
    X=[];Y=[];NX=[];NY=[]
    for sg,th,far in ((1.1,14,1.),(2.6,3.2,2.5)):                       # a fine and a coarse search: thin and thick lines
        G=cv2.GaussianBlur(g,(0,0),sg); xx=cv2.Sobel(G,cv2.CV_32F,2,0); yy=cv2.Sobel(G,cv2.CV_32F,0,2); xy=cv2.Sobel(G,cv2.CV_32F,1,1)
        l=(xx+yy)/2+np.sqrt(((xx-yy)/2)**2+xy**2); t=.5*np.arctan2(2*xy,xx-yy); nx,ny=np.cos(t),np.sin(t)
        gn=cv2.Sobel(G,cv2.CV_32F,1,0)*nx+cv2.Sobel(G,cv2.CV_32F,0,1)*ny     # slope across the line: near zero on its middle
        y,x=np.where((l>th)&(np.abs(gn)<2*far*np.maximum(l,1e-3))); k=(x>=R)&(x<Ww-R)&(y>=R)&(y<Hh-R); x,y=x[k],y[k]
        if len(x)>60000: r=np.random.default_rng(0).choice(len(x),60000,False); x,y=x[r],y[r]
        X.append(x);Y.append(y);NX.append(nx[y,x]);NY.append(ny[y,x])
    n1=len(X[0]); X,Y,NX,NY=map(np.concatenate,(X,Y,NX,NY))
    if len(X)==0: return None
    t=np.arange(-R,R+.01,.25,np.float32); mx=(X[:,None]+NX[:,None]*t).astype(np.float32); my=(Y[:,None]+NY[:,None]*t).astype(np.float32)
    P=np.vstack([cv2.remap(g,mx[i:i+20000],my[i:i+20000],cv2.INTER_LINEAR) for i in range(0,len(X),20000)]); c=len(t)//2
    out=[]
    for i,q in enumerate(P):
        fine=i<n1; hw=3 if fine else 6; j=c-hw+int(np.argmin(q[c-hw:c+hw+1])); m=q[j]; d=[];s=[];ar=0;top=0
        for side,sign in ((q[j:],1),(q[j::-1],-1)):
            pk=side[:49]; b=0
            for z in range(1,len(pk)):
                if pk[z]>pk[b]+.5: b=z
                elif pk[z]<pk[b]-6: break
            if pk[b]-m<28: d=None; break
            hv=(m+pk[b])/2; z=int(np.argmax(pk>=hv)); d.append(.25*(z-(pk[z]-hv)/max(pk[z]-pk[z-1],1e-3))); s.append(sign*min(d[-1]+2.5,b*.25+.5)+(j-c)*.25); e=min(b,12); ar+=.25*float((pk[b]-pk[:e+1]).sum()-(pk[b]-pk[0])/2); top+=pk[b]/2
        if d is None: continue
        w=d[0]+d[1]; off=(d[0]-d[1])/2+(j-c)*.25                         # off: distance of this sample from the middle of the line
        if abs(off)>.75 or (w>=4)==fine: continue                        # one or two samples per step along the line; each search keeps its own range
        out.append((w,m,X[i]+NX[i]*off,Y[i]+NY[i]*off,X[i]+NX[i]*s[0],Y[i]+NY[i]*s[0],X[i]+NX[i]*s[1],Y[i]+NY[i]*s[1],ar,top))
    if len(out)<40: return None
    o=np.array(out,np.float32); w=o[:,0]
    at=lambda u,v:a[np.clip(np.round(v).astype(int),0,Hh-1),np.clip(np.round(u).astype(int),0,Ww-1)].astype(np.float32)
    mid,s1,s2=at(o[:,2],o[:,3]),at(o[:,4],o[:,5]),at(o[:,6],o[:,7])
    # the ink: the darkest quarter of the lines that are wide enough to show their real colour
    k=(w>=1.8)&(w<=3.5) if ((w>=1.8)&(w<=3.5)).sum()>.15*len(w) else w>=1.8
    if k.sum()<20: k=np.ones(len(w),bool)
    L=lum(mid); ink=np.median(mid[k&(L<=np.percentile(L[k],25))],0)
    # a line under 2 px never reaches its full darkness: take its width from the amount of ink instead
    thin=w<2.05; w[thin]=np.minimum(w,o[:,8]/np.maximum(o[:,9]-lum(ink),20))[thin]
    # wide dark things count as line only in the colour of the ink and when they are long: the rest is narrow cloth, brows, gaps
    soft=softness(a); keep=(w<3.5)|((mid-ink).max(1)<=(40 if soft>2.2 else 16))
    canvas=np.zeros((Hh,Ww),np.uint8); canvas[np.clip(np.round(o[keep,3]).astype(int),0,Hh-1),np.clip(np.round(o[keep,2]).astype(int),0,Ww-1)]=1
    n,lab,st,_=cv2.connectedComponentsWithStats(cv2.dilate(canvas,np.ones((5,5),np.uint8)))
    comp=lab[np.clip(np.round(o[:,3]).astype(int),0,Hh-1),np.clip(np.round(o[:,2]).astype(int),0,Ww-1)]; ext=np.hypot(st[:,2],st[:,3])[comp]
    keep&=(ext>=np.where(w<3.5,8,5*w)); rej=100*(1-keep.mean())
    if keep.sum()<40: return None
    same=np.abs(s1-s2).max(1)<=14; w,s=w[keep],same[keep]
    q=lambda v,p:float(np.percentile(v,p)) if len(v)>=30 else float('nan')
    return dict(n=int(keep.sum()),mid=q(w,50),q75=q(w,75),lo=q(w,25),hi=q(w,90),inner=q(w[s],50),edge=q(w[~s],50),ink=ink,rej=rej,soft=soft)
def softness(a):
    """width of the steps between two flat colours, in pixels: about 1 in a clean picture, over 2 in a blurred or enlarged one"""
    g=lum(a.astype(np.float32)); gx=np.abs(np.diff(g,axis=1)); y,x=np.where(gx>12); k=(x>=8)&(x<g.shape[1]-9); y,x=y[k],x[k]
    if len(x)<50: return float('nan')
    if len(x)>40000: r=np.random.default_rng(0).choice(len(x),40000,False); y,x=y[r],x[r]
    p=np.stack([g[y,x+i] for i in range(-7,9)],1); top=np.abs(np.diff(p,axis=1)); k=(top.argmax(1)==7)&(np.abs(p[:,0]-p[:,2])<3)&(np.abs(p[:,-1]-p[:,-3])<3)&(np.abs(p[:,0]-p[:,-1])>40)
    if k.sum()<30: return float('nan')
    return float(np.median(np.abs(p[k,-1]-p[k,0])/top[k,7]))
def advice_line(r):
    lo,hi=AIM['line']; k=r['edge']/r['inner'] if r['inner']==r['inner'] and r['edge']==r['edge'] else 1
    if k>AIM['ratio'][1]: return f"the contour is {k:.1f} times as wide as the inner lines: draw both with one pen of about {min(max(r['inner'],lo),hi):.1f} px"
    if r['hi']>AIM['even']*r['mid']: return f"the pen has several widths ({r['mid']:.1f} and up to {r['hi']:.1f} px): draw everything with one of about {min(max(r['mid'],lo),hi):.1f} px"
    if r['mid']>hi: return f"the pen is too thick: from {r['mid']:.1f} to about {(lo+hi)/2:.1f} px"
    if r['mid']<lo: return f"the pen is very thin: from {r['mid']:.1f} to about {(lo+hi)/2:.1f} px"
    if lum(r['ink'])>60: return 'the lines are pale: use a nearly black ink'
    return 'nothing in the line; look at the paint (tones, share)'
def cmd_line(P,box,full):
    for p in P:
        a=load(p,box,full); r=lines(a); print(os.path.basename(p))
        if r is None: print('   too few lines found'); continue
        s=r['soft']
        print(f"   width at 1920: middle {r['mid']:.1f} px, three quarters under {r['q75']:.1f}, nine tenths under {r['hi']:.1f}")
        print(f"   contour (different paint on the two sides) {r['edge']:.1f} px, inner lines (same paint) {r['inner']:.1f} px")
        print(f"   ink {hexa(r['ink'])}, brightness {lum(r['ink']):.0f};  left out as dark cloth, brows or gaps: {r['rej']:.0f} % of {r['n']} samples"+(f";  SOFT PICTURE (edge {s:.1f} px): real lines are thinner" if s>2.2 else ''))
        print(ONE+advice_line(r))

# ---------------------------------------------------------------- paint
def flats(a,n=14):
    """flat colours of a picture with their share, biggest first; lines and edges are left out"""
    m=cv2.medianBlur(a,5); e=sum(cv2.morphologyEx(m[:,:,i],cv2.MORPH_GRADIENT,np.ones((5,5),np.uint8)).astype(np.int32) for i in range(3)); p=m[e<18].astype(np.float32)
    if len(p)<100: return []
    if len(p)>400000: p=p[np.random.default_rng(0).choice(len(p),400000,False)]
    N=len(p); out=[]
    for _ in range(n):
        if len(p)<max(40,.004*N): break
        q=(p/6).astype(int); u,c=np.unique(q[:,0]*2000+q[:,1]*50+q[:,2],return_counts=True); k=u[c.argmax()]; v=np.median(p[(q[:,0]*2000+q[:,1]*50+q[:,2])==k],0)
        for _ in range(2): v=np.median(p[np.abs(p-v).max(1)<=9],0)
        near=np.abs(p-v).max(1)<=10; s=near.sum()/N
        if s<.004: break
        out.append((float(s),v)); p=p[~near]
    return out
def likely(l,d):
    """0 to 1: can d be the shadow of the paint l, judged by colour alone?"""
    m=(d+1)/(l+1); k=lum(d)/max(lum(l),1); (h,s),(_,z)=hsv(l),hsv(d)
    if not .3<k<.93 or m.max()-m.min()>.45 or lum(l)<25: return 0.
    v=np.exp(-((m.max()-m.min())/.2)**2/2-((s-z)/22)**2/2)*(1 if .45<k<.88 else .4)
    return float(v*np.exp(-(turn(l,d)/30)**2/2)) if min(s,z)>12 else float(v)
def pairs(a,F):
    """(score,light,shadow) for all pairs that touch: a shadow lies on its own paint WITHOUT an ink line between them"""
    p=a.astype(np.float32); low=cv2.erode(lum(p),np.ones((5,5),np.uint8)); k3,k5,k9=[np.ones((k,k),np.uint8) for k in (3,5,9)]
    M=[(np.abs(p-c).max(2)<=10).astype(np.uint8) for _,c in F]; out=[]
    for wide in (0,1):                                                   # second round only for soft pictures, where borders are broad
        A=[cv2.dilate(m,k9 if wide else k5)>0 for m in M]; B=[cv2.dilate(m,k5 if wide else k3)>0 for m in M]
        for i,(s,l) in enumerate(F):
            for j,(z,d) in enumerate(F):
                v=likely(l,d) if i!=j else 0
                if v<.02: continue
                n=(A[i]&B[j]&(low>lum(d)-12)).sum()
                if n>=15: out.append((float(v*n*np.sqrt(s+z)),l,d))
        if out: break
    return sorted(out,key=lambda x:-x[0])
def find_pair(a,F=None):
    o=pairs(a,flats(a) if F is None else F); return o and (o[0][1],o[0][2]) or None
def split(a,l,d):
    """pixels of a that belong to the light and to the shadow colour"""
    p=a.astype(np.float32); x,y=np.abs(p-l).max(2),np.abs(p-d).max(2); return (x<14)&(x<=y),(y<14)&(y<x)
def describe(l,d): return dict(step=100*lum(d)/lum(l),turn=turn(l,d),grey=min(hsv(l)[1],hsv(d)[1])<12,f=(d/np.maximum(l,1))[::-1])
def given(o):
    """light= and shadow= from the command line, one colour each or several with commas"""
    return [(unhex(l),unhex(d)) for l,d in zip(o['light'].split(','),o['shadow'].split(','))] if 'light' in o and 'shadow' in o else None
def advice_tones(r):
    lo,hi=AIM['step']; f=r['f']
    if r['step']<lo: return f"the shadow is too deep ({r['step']:.0f}): lift it to {lo} to {hi}"
    if r['step']>hi: return f"light and shadow are almost the same ({r['step']:.0f}): go to {lo} to {hi}"
    if not r['grey'] and abs(r['turn'])>AIM['turn']: return f"the hue turns {abs(r['turn']):.0f} degrees: multiply with ONE pale grey instead of choosing a new colour"
    if f.max()-f.min()>AIM['spread']: return 'the shadow has a strong colour of its own: bring the three factors closer together'
    return 'nothing in this material; check that other materials have the same three factors'
def cmd_tones(p,box,full,o):
    a=load(p,box,full); F=flats(a); g=(given(o) or [find_pair(a,F)])[0]; print(os.path.basename(p)+': flat colours '+', '.join(f"{hexa(c)} {100*s:.0f} %" for s,c in F[:6]))
    if g is None: return print('   no light and shadow of one material found: take a tighter box, or give light= and shadow=')
    l,d=g; r=describe(l,d); A,B=split(a,l,d); f=r['f']
    print(f"   light  {hexa(l)}  brightness {lum(l):3.0f}  hue {hsv(l)[0]:3.0f}  saturation {hsv(l)[1]:2.0f} %")
    print(f"   shadow {hexa(d)}  brightness {lum(d):3.0f}  hue {hsv(d)[0]:3.0f}  saturation {hsv(d)[1]:2.0f} %   ({100*B.sum()/max(A.sum()+B.sum(),1):.0f} % of this material)")
    print(f"   brightness step: shadow is {r['step']:.0f} when the light is 100")
    print(f"   turn of hue: {r['turn']:+.0f} degrees"+(' (nearly grey paint: the hue says little, use the factors)' if r['grey'] else ''))
    print(f"   factors: red x {f[0]:.2f}, green x {f[1]:.2f}, blue x {f[2]:.2f}  = multiply with {hexa(np.clip(f[::-1]*255,0,255))}")
    print(ONE+advice_tones(r)+'\n   Check with your eye that both colours are the same material. If not, give light= and shadow=.')
def shadow_share(a,P=None):
    """share of shadow in the given pairs, or in the one material that find_pair sees"""
    if not P: g=find_pair(a); P=[g] if g else []
    if not P: return None,[]
    L=np.zeros(a.shape[:2],bool);S=L.copy()
    for l,d in P: x,y=split(a,l,d); L|=x; S|=y&~x
    return 100*S.sum()/max((L|S).sum(),1),P
def black(a): L=lum(a.astype(np.float32)); return 100*(L<20).mean(),100*(L<45).mean()
def cmd_share(p,box,full,o):
    a=load(p,box,full); s,P=shadow_share(a,given(o)) if box or given(o) else (None,[]); n,k=black(a); lo,hi=AIM['shadow']; print(os.path.basename(p))
    if s is None: print('   no light and shadow found: give light= and shadow=' if box else '   for the shadow give a box around one material, or a figure with light= and shadow= for each of its paints')
    else:
        print(f"   shadow: {s:.0f} % of the painted area in which light and shadow were found")
        for l,d in P[:8]: x,y=split(a,l,d); print(f"      {hexa(l)} > {hexa(d)}   {100*y.sum()/max(x.sum()+y.sum(),1):3.0f} % shadow,  {100*(x|y).mean():3.0f} % of the box")
    print(f"   nearly black (brightness under 20): {n:.1f} %    dark (under 45): {k:.1f} %")
    t='nothing in the amounts'
    if s is not None and s>hi: t=f"too much shadow: from {s:.0f} to under {hi} %; keep the big one of each form, drop the small ones"
    if n>AIM['black'] and (s is None or s<=1.6*hi): t=f"too much black for daylight: from {n:.0f} to under {AIM['black']:.0f} %; paint dark cloth and hair as dark grey"
    if s is not None and s<lo: t='almost no shadow: add one clear shape for each form'
    print(ONE+t)

# ---------------------------------------------------------------- compare
ROWS=[('mid','line, middle width (px)','too thick','too thin',3,.3),('q75','line, three quarters under (px)','too thick','too thin',2,.4),('even','widest tenth / middle (1 = one even pen)','too uneven','more even',3,.2),('ratio','contour / inner line','contour too heavy','contour too light',2,.15),
      ('ink','ink, brightness','too pale','blacker',1,10),('step','shadow, light = 100','too weak','too deep',3,3),('turn','turn of hue (degrees)','turns too far','turns less',1.5,4),
      ('spread','colour of the shadow (factors apart)','too coloured','greyer',1,.03),('sat','saturation of the light (%)','too strong','too pale',1.5,5),('share','shadow, share of the material (%)','too much','too little',2,4),
      ('black','nearly black, whole picture (%)','too much','less',2,1),('dark','dark, whole picture (%)','too much','less',.7,4)]
def measure(name,full=None):
    m=re.match(r'(.*)@(\d+,\d+,\d+,\d+)(?:,(\w{6}),(\w{6}))?$',name); p,box=(m[1],[int(v) for v in m[2].split(',')]) if m else (name,None); a=load(p,None,full); v={}; r=lines(a)
    if r: v.update(mid=r['mid'],q75=r['q75'],ratio=r['edge']/r['inner'],even=r['hi']/r['mid'],ink=float(lum(r['ink'])))
    v['black'],v['dark']=black(a)
    if box:
        b=load(p,box,full); g=(unhex(m[3]),unhex(m[4])) if m[3] else find_pair(b)
        if g: q=describe(*g); x,y=split(b,*g); v.update(step=q['step'],spread=float(q['f'].max()-q['f'].min()),sat=hsv(g[0])[1],share=100*y.sum()/max(x.sum()+y.sum(),1),pair=g); v.update({} if q['grey'] else dict(turn=abs(q['turn'])))
    v['soft']=softness(a); return {k:x for k,x in v.items() if not isinstance(x,float) or x==x}
def cmd_compare(P,full):
    if len(P)<2: sys.exit('compare needs our picture and at least one reference')
    o=measure(P[0],full); R=[measure(p) for p in P[1:]]; todo=[]
    print(f"{os.path.basename(P[0]).split('@')[0]} against {len(R)} reference picture(s)\n{'':42s}{'ours':>7s}   {'references':>13s}   in words")
    for k,name,hi,lo,weight,slack in ROWS:
        v=[r[k] for r in R if k in r]
        if k not in o or not v: continue
        a,b=min(v),max(v); n=2 if k in('ratio','spread','even') else 1 if k in('mid','q75','black') else 0; w='inside'
        if o[k]>b+slack: w=hi; todo.append((weight*(o[k]-b)/max(b-a,3*slack),name,k,a,b))
        elif o[k]<a-slack: w=lo; todo.append((weight*.8*(a-o[k])/max(b-a,3*slack)*(lo not in('blacker','greyer','less','turns less','more even')),name,k,a,b))
        elif not a<=o[k]<=b: w='just at the edge'
        print(f"{name:42s}{o[k]:7.{n}f}   {a:5.{n}f} to {b:5.{n}f}   {w}")
    if 'pair' in o: print(f"material measured in ours: {hexa(o['pair'][0])} > {hexa(o['pair'][1])}; in the references: "+', '.join(hexa(r['pair'][0])+' > '+hexa(r['pair'][1]) for r in R[:5] if 'pair' in r))
    s=[os.path.basename(p).split('@')[0] for p,r in zip(P[1:],R) if r.get('soft',0)>2.2]
    if s: print('soft or enlarged, their lines read too wide: '+', '.join(s[:4]))
    todo=[t for t in todo if t[0]>0]
    if not todo: return print('what to change first: nothing that these numbers can see. Now judge with your eye, both pictures side by side.')
    t=max(todo); n=2 if t[2] in('ratio','spread','even') else 1 if t[2] in('mid','q75','black') else 0
    print(f"what to change first: {t[1]}: from {o[t[2]]:.{n}f} into the range {t[3]:.{n}f} to {t[4]:.{n}f}")

# ---------------------------------------------------------------- self test
def draw(items,size=(420,1000),paper=(140,170,210),z=8):
    """items: (x0,y0,x1,y1,width,colour). Exact lines: coverage is computed, no drawing routine is trusted."""
    H,Wd=size; im=np.full((H,Wd,3),paper,np.float32); Y,X=np.mgrid[0:H*z,0:Wd].astype(np.float32); y=(Y+.5)/z
    for x0,y0,x1,y1,w,c in items:
        n=np.hypot(x1-x0,y1-y0); cov=np.zeros((H,Wd),np.float32)
        for i in range(z): d=np.abs((X+(i+.5)/z-x0)*(y1-y0)-(y-y0)*(x1-x0))/n; cov+=((d<=w/2)&(y>=y0)&(y<=y1)).reshape(H,z,Wd).mean(1)/z
        im+=(np.float32(c)-im)*cov[...,None]
    return np.uint8(np.clip(im+.5,0,255))
def selftest():
    ok=True; ink=(20,22,28)
    def say(name,got,want,tol):
        nonlocal ok; g=abs(got-want)<=tol; ok&=bool(g); print(f"{'ok  ' if g else 'FAIL'} {name}: {got:.2f}, should be {want:g} (tolerance {tol:g})")
    fan=lambda w,c=ink:[(60+i*150,30,120+i*150,390,w,c) for i in range(6)]
    for w,tol in ((1,.25),(1.5,.25),(2,.2),(3,.2),(6,.3),(9,.4)):                                                   # one 3 px line beside the 1 px lines shows the real ink
        r=lines(draw(fan(w)[:5]+fan(3 if w==1 else w)[5:])); say(f'line of {w} px',r['mid'] if r else 0,w,tol)
    j=cv2.imdecode(cv2.imencode('.jpg',draw(fan(2)),[1,75])[1],1); say('line of 2 px saved as JPG 75',lines(j)['mid'],2,.25)
    a=draw(fan(2)); a[:,560:]=draw(fan(2),paper=(60,80,190))[:,560:]; a[30:390,556:564]=ink; r=lines(a)                 # one 8 px border between two paints
    say('contour of 8 px between two paints',r['edge'],8,.5); say('inner lines beside it',r['inner'],2,.2)
    r=lines(draw(fan(2)[:4]+[(700,30,740,390,9,(62,60,58)),(860,30,900,390,10,(62,60,58))])); say('narrow dark cloth is not a line: nine tenths under',r['hi'],2,.3)
    l,d=np.float32([165,201,241]),np.float32([124,138,190]); a=np.full((400,400,3),l,np.float32); a[300:]=d; a[295:297]=ink; a=np.uint8(a); q=find_pair(a); r=describe(*q)
    say('two flat tones: brightness step',r['step'],100*float(lum(d)/lum(l)),1); say('turn of hue',r['turn'],turn(l,d),1.5); say('factor for green',float(r['f'][1]),138/201,.01)
    say('share of shadow (%)',shadow_share(a)[0],25,1.5)
    print('all right' if ok else 'something is wrong: do not trust the numbers'); return 0 if ok else 1

def main(v):
    P=[a for a in v if not re.match(r'(box|full|light|shadow)=',a)]; o=dict(a.split('=',1) for a in v if a not in P)
    if not P or P[0] not in ('line','tones','share','compare','selftest') or (P[0]!='selftest' and len(P)<2): print(__doc__); return 1
    try: box=[int(float(x)) for x in o['box'].split(',')] if 'box' in o else None
    except ValueError: box=[]
    if box is not None and (len(box)!=4 or min(box[2:])<1): sys.exit('box needs four numbers: box=x,y,width,height')
    full=float(o['full']) if 'full' in o else None; c=P[0]
    if c=='selftest': return selftest()
    if c=='tones' and not box and not given(o): sys.exit('tones needs box=x,y,w,h around one material')
    if c=='line': cmd_line(P[1:],box,full)
    if c=='tones': cmd_tones(P[1],box,full,o)
    if c=='share': cmd_share(P[1],box,full,o)
    if c=='compare': cmd_compare(P[1:],full)
    return 0
if __name__=='__main__': sys.exit(main(sys.argv[1:]))
