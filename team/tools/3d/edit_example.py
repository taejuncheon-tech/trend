import subprocess,sys,numpy as np,wave
from PIL import Image,ImageFilter,ImageDraw
which=sys.argv[1]; rng=np.random.default_rng(7)
def rd(f): w=wave.open(f); return np.frombuffer(w.readframes(9**10),np.int16)/32768.
def meta(f): return [int(v) for v in subprocess.run(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=width,height','-of','csv=p=0',f],capture_output=True,text=True).stdout.split(',')[:2]]
def load(f,need):
    W,H=meta(f); r=subprocess.Popen(['ffmpeg','-v','error','-i',f,'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE); i=0
    while True:
        b=r.stdout.read(W*H*3)
        if len(b)<W*H*3: return
        if i in need: yield i,np.frombuffer(b,np.uint8).reshape(H,W,3)
        i+=1
def lum(x): return .3*x[...,0]+.59*x[...,1]+.11*x[...,2]
def nails(x):
    x=x.astype(np.float32); R,G,B=x[...,0],x[...,1],x[...,2]; k=np.clip((B-G-14)/22,0,1)*np.clip((R-G-45)/35,0,1)*np.clip((R-130)/40,0,1); Y=lum(x)
    return x*(1-k[...,None])+np.stack([Y+(R-Y)*.66,Y+(G-Y)*.62,Y+(B-Y)*.25-6],-1)*k[...,None]
def heat(x):
    x=x.astype(np.float32); R,G,B=x[...,0],x[...,1],x[...,2]; k=np.clip((R-205)/30,0,1)*np.clip((R-G-85)/40,0,1)*np.clip((G-B)/25,0,1)
    return x*(1-k[...,None])+np.stack([R*.72,G*.80,B*.9],-1)*k[...,None]
PATCH=None
def patch(x):
    global PATCH
    H,W=x.shape[:2]; k=W/480; x=x.astype(np.float32)
    if PATCH is None:
        T=np.asarray(Image.open('../tw1v4/T3.png').convert('RGB').resize((W,H),Image.LANCZOS)).astype(np.float32); dy,dx=int(12*k),int(8*k)
        p=np.pad(T,((0,dy),(0,dx),(0,0)),mode='reflect')[dy:dy+H,dx:dx+W]
        m=Image.new('L',(W,H),0); ImageDraw.Draw(m).rounded_rectangle([64*k,756*k,312*k,900*k],26*k,fill=255); a=np.asarray(m.filter(ImageFilter.GaussianBlur(9*k))).astype(np.float32)/255
        y0=int(700*k); ys,xs=np.mgrid[y0:H,0:W]; X,Y=xs/k,ys/k; ok=((X<58)&(Y>780))|((X>316)&(Y>790))|((Y<750)&(Y>725)&(X>130)&(X<255))
        lf=np.stack([np.asarray(Image.fromarray(p[...,c].astype('uint8')).filter(ImageFilter.GaussianBlur(22*k))).astype(np.float32) for c in range(3)],-1); hp=p-lf; fill=p.copy()
        P=np.c_[np.ones(ok.sum()),X[ok],Y[ok]]; G=np.c_[np.ones(xs.size),X.ravel(),Y.ravel()]
        for c in range(3): q=np.linalg.lstsq(P,x[y0:H][...,c][ok],rcond=None)[0]; fill[y0:H][...,c]=(G@q).reshape(xs.shape)+hp[y0:H][...,c]*.9
        PATCH=(np.clip(fill,0,255),a[...,None])
    f,a=PATCH; return x*(1-a)+f*a
def lift(x): x=x.astype(np.float32)/255; return 255*np.power(x,.90)
if which=='jp':
    full=(0,0,480); L=[('jA',i,full) for i in(6,5,4,3,2,1)]+[('jA',i,full) for i in range(142) if not 18<=i<=29]
    for i in range(17,142):
        t=i/24; L.append(('jB',i,(60,86,273) if i<52 else (0,float(np.interp(t,[3.29,3.38,3.46,3.54,3.63,3.75],[50,78,110,142,165,171])),384)))
    G={'jA':nails,'jB':heat}
    AU=[('sil',0,.25,[]),('jA',0,.75,[(0,9,1.5)]),('jA',1.25,142/24,[(2.2,4.35,-3)]),('jB',17/24,142/24,[(.8,2.6,2),(3.9,9,3)])]; ROOM=('jA',.95,1.35); ns=1.6
else:
    full=(0,0,480); L=[('tA',i,full) for i in range(144)]+[('tB',i,(172,42,250)) for i in range(27,60)]+[('tB',i,full) for i in range(60,169) if not 73<=i<=85]+[('tB',168,full)]*7
    G={'tA':patch,'tB':lambda x:x}
    AU=[('tA',0,6.0,[]),('tB',27/24,73/24,[(.9,2.5,2.5)]),('tB',86/24,169/24,[]),('sil',0,7/24,[])]; ROOM=('tA',2.0,2.55); ns=2.0
need={}
for c,i,_ in L: need.setdefault(c,set()).add(i)
import os
os.makedirs('fr',exist_ok=True); F={}
for c in need:
    for i,x in load(c+'.mp4',need[c]): 
        y=np.clip(G[c](x),0,255).astype(np.uint8); F[c,i]=y
w=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','24','-i','-','-c:v','libx264','-crf','12','-preset','fast','-pix_fmt','yuv420p',which+'_v.mp4'],stdin=subprocess.PIPE)
for c,i,(x,y,cw) in L:
    a=F[c,i]; H,W=a.shape[:2]; k=W/480; im=Image.fromarray(a).resize((1080,1920),Image.LANCZOS,box=(x*k,y*k,(x+cw)*k,min(H,(y+cw*16/9)*k))); b=np.asarray(im).astype(np.float32)
    if which=='tw' and c=='tB' and i<60: b=lift(b)
    b+=rng.normal(0,ns,(1920,1080,1)); w.stdin.write(np.clip(b,0,255).astype(np.uint8).tobytes())
w.stdin.close(); w.wait(); T=len(L)/24; sr=48000; o=[]
for c,a,b,g in AU:
    n=round((b-a)*sr)
    if c=='sil': o.append(np.zeros(n)); continue
    s=rd(c+'.wav')[round(a*sr):round(a*sr)+n].copy(); s=np.pad(s,(0,n-len(s))); t=np.arange(n)/sr+a
    db=np.zeros(n)
    for u,v,q in g: db+=q*np.clip(np.minimum((t-u)/.05,(v-t)/.05),0,1)
    s*=10**(db/20); f=int(.012*sr); s[:f]*=np.linspace(0,1,f); s[-f:]*=np.linspace(1,0,f); o.append(s)
o=np.concatenate(o); N=round(T*sr); o=np.pad(o,(0,max(0,N-len(o))))[:N]
c,a,b=ROOM; r=rd(c+'.wav')[round(a*sr):round(b*sr)].copy(); q=int(.05*sr); lp=r[:-q].copy(); lp[:q]=lp[:q]*np.sqrt(np.linspace(0,1,q))+r[-q:]*np.sqrt(np.linspace(1,0,q)); o+=.8*np.tile(lp,N//len(lp)+1)[:N]
W_=wave.open(which+'_m.wav','wb'); W_.setnchannels(2); W_.setsampwidth(2); W_.setframerate(sr); z=(np.clip(o,-1,1)*32767).astype(np.int16); W_.writeframes(np.repeat(z[:,None],2,1).tobytes()); print(which,len(L),T,len(o)/sr)
