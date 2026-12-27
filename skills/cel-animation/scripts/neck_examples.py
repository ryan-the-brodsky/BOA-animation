#!/usr/bin/env python3
"""Eight small drawings, right and wrong necks, made of a few curves: what the reader of the necks compares with (swarm.py).

  neck_examples.py [OUT.jpg]      without a name: assets/neck-examples.jpg. If you change it, measure the reader again (references/joint-swarm.md)
"""
if __name__ == "__main__":
    import right_python; right_python.go()
import cv2,numpy as np,sys
from pathlib import Path
Z,K=300,4; INK=(35,28,25);SKIN,SHADE,HAIR=(178,205,238),(140,165,205),(45,65,95);CLOTH,DARK,BACK,CAPE=(150,130,95),(95,78,55),(222,214,200),(60,60,170)
T=['R1 right: a column','R2 right: open shirt','R3 right: bent head hides it','R4 right: loose collar, whole neck','W1 wrong: wedge in a wide collar','W2 wrong: collar like a ring','W3 wrong: head beside its neck','W4 wrong: collar like a lid']      # the names stand in assets/swarm-form.json too
def curve(P,n=14):
    """through the points, corners stay soft"""
    P=np.array(P,float);Q=np.vstack([P[-1],P,P[0],P[1]]);o=[]
    for a,b,c,d in zip(Q,Q[1:],Q[2:],Q[3:]):
        t=np.linspace(0,1,n,endpoint=False)[:,None];o.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t**2+(3*b-a-3*c+d)*t**3))
    return np.vstack(o)
class Pad:
    def __init__(s):s.i=np.full((Z*K,Z*K,3),BACK,'u1')
    def p(s,P,c,soft=True,ink=True):
        q=np.int32((curve(P) if soft else np.array(P,float))*K)
        if c is not None:cv2.fillPoly(s.i,[q],c,16)
        if ink:cv2.polylines(s.i,[q],True,INK,int(3*K),16)
    def l(s,P,w=3):cv2.polylines(s.i,[np.int32(np.array(P,float)*K)],False,INK,int(w*K),16)
def head(s,x=0,y=0):
    m=lambda P:[(a+x,b+y) for a,b in P]
    s.p(m([(105,60),(150,42),(192,66),(196,110),(186,134),(160,160),(132,170),(112,162),(106,135),(98,118),(106,98)]),SKIN)
    s.p(m([(98,72),(110,42),(150,24),(196,40),(208,84),(198,108),(188,96),(182,72),(150,66),(118,64)]),HAIR)
    s.p(m([(184,96),(196,92),(200,106),(192,120),(185,114)]),SKIN); s.l(m([(118,92),(132,90)]));s.l(m([(150,90),(166,92)]));s.l(m([(122,142),(140,143)]))
def body(s,c=CLOTH):s.p([(30,300),(36,250),(70,226),(120,212),(200,208),(240,222),(272,250),(280,300)],c,False)
def draw(k):
    s=Pad()
    if k==0:   # a column, collar close
        body(s);s.p([(126,150),(128,222),(160,236),(196,212),(194,112)],SKIN,False);s.p([(128,160),(134,182),(194,150),(194,120)],SHADE,False,False);s.l([(196,112),(196,212)]);s.p([(120,212),(130,206),(160,230),(192,202),(204,200),(206,222),(162,250),(122,232)],CLOTH,False);head(s)
    if k==1:   # an open shirt
        body(s);s.p([(126,150),(120,214),(156,272),(204,208),(194,112)],SKIN,False);s.p([(126,160),(132,184),(194,152),(194,120)],SHADE,False,False);s.p([(118,206),(100,232),(136,262),(156,274),(130,224)],CLOTH,False);s.p([(204,198),(222,226),(184,262),(156,274),(188,222)],CLOTH,False);head(s)
    if k==2:   # bent head, the chin hides the neck, the collar touches it
        body(s);s.p([(118,200),(192,176),(214,196),(210,222),(162,246),(120,228)],CLOTH,False);s.p([(186,150),(206,184),(180,200),(160,170)],SKIN,False);head(s,-6,44)
    if k==3:   # a loose roll collar round a whole neck: only behind it one looks inside
        body(s);s.p([(188,164),(206,160),(224,178),(222,204),(192,218)],DARK,False);s.p([(126,150),(128,226),(160,238),(196,216),(194,112)],SKIN,False);s.p([(128,160),(134,182),(194,150),(194,120)],SHADE,False,False);s.l([(196,112),(196,216)]);s.p([(117,206),(128,224),(160,233),(198,214),(224,178),(236,204),(210,246),(162,266),(114,250),(104,222)],CLOTH,False);head(s)
    if k==4:   # a wedge in a wide collar
        s.p([(196,170),(236,190),(262,240),(200,230)],CAPE);body(s);s.p([(84,206),(120,186),(200,170),(232,196),(166,254)],DARK,False);s.p([(126,150),(130,196),(164,244),(168,200),(184,128)],SKIN,False);s.p([(84,206),(76,224),(162,268),(240,214),(232,194),(166,244)],CLOTH,False);head(s)
    if k==5:   # a ring
        body(s);s.p([(128,150),(128,222),(196,214),(194,112)],SKIN,False);s.l([(196,112),(196,214)]);s.p([(112,196),(206,184),(236,232),(160,250),(82,238)],CLOTH,False);s.l([(96,216),(222,208)]);head(s,0,24)
    if k==6:   # the head hangs before the shoulder
        s.p([(196,168),(262,176),(300,230),(300,300),(120,300),(150,226)],CLOTH);s.p([(176,168),(206,166),(214,186),(182,198)],SKIN,False);head(s,-28,56);s.l([(150,226),(186,196),(214,176)])
    if k==7:   # the collar lies like a lid on a body as narrow as itself, and in front the outline begins too late
        s.p([(116,214),(112,262),(108,310),(214,310),(210,262),(204,204)],CLOTH,False,False);s.l([(116,222),(112,262),(108,300)]);s.l([(209,250),(214,300)]);s.l([(150,240),(142,272),(146,300)]);s.p([(128,150),(128,214),(196,206),(194,112)],SKIN,False);s.l([(196,112),(196,206)]);s.p([(100,200),(150,204),(216,178),(224,204),(156,234),(104,228)],CLOTH,False);head(s,0,16)
    return cv2.resize(s.i,(Z,Z),interpolation=cv2.INTER_AREA)
def sheet(out):
    C=[]
    for k,t in enumerate(T):
        o=cv2.copyMakeBorder(draw(k),30,6,3,3,cv2.BORDER_CONSTANT,value=(255,255,255));cv2.putText(o,t,(6,21),0,.52,INK,1,16);C.append(o)
    cv2.imwrite(str(out),np.vstack([np.hstack(C[:4]),np.hstack(C[4:])]),[1,92])
if __name__=='__main__':sheet(sys.argv[1] if len(sys.argv)>1 else Path(__file__).resolve().parent.parent/'assets'/'neck-examples.jpg')
