"""복셀 장면을 WebGL2 경로 추적기(trace.html)로 그리는 껍데기."""
import sys,os,json,base64,math,numpy as np,time
from PIL import Image
from playwright.sync_api import sync_playwright
import models as m
HERE=os.path.dirname(os.path.abspath(__file__))
m.FONT=HERE+'/font.ttf';m.LOGO=np.array(Image.open(HERE+'/../../assets/avatar-sw.jpg').convert('RGB').crop((130,150,680,650)))
SIZE=dict(desk=(1024,640),app=(640,400),pcb=(640,640),sheep=(480,640));ATLAS={}
def atlas():
    """atlas.webp 한 장에 모아 둔 실제 화면 그림의 자리를 계산한다."""
    x=y=rh=0
    for k,s in SIZE.items():
        if x+s[0]>2048: x=0;y+=rh+4;rh=0
        ATLAS[k]=((x+1)/2048,(y+s[1]-1)/1300,(x+s[0]-1)/2048,(y+1)/1300);x+=s[0]+4;rh=max(rh,s[1])
    return 'data:image/webp;base64,'+base64.b64encode(open(HERE+'/atlas.webp','rb').read()).decode()
def dist(a,k=7):
    d=np.full(a.shape,k,np.uint8);o=a>0;d[o]=0
    for i in range(1,k):
        for ax in range(3):
            p=o.copy();sl=[slice(None)]*3;sr=[slice(None)]*3;sl[ax]=slice(1,None);sr[ax]=slice(None,-1);p[tuple(sl)]|=o[tuple(sr)];p[tuple(sr)]|=o[tuple(sl)];o=p
        d[(d==k)&o]=i
    return d
def lights(a,night):
    e=np.zeros(256)
    for i,k in enumerate(m.PAL):
        if i: e[i]=k[2] if night else k[1]
    z=e[a]>0;pad=np.pad(a>0,1);full=pad[2:,1:-1,1:-1]&pad[:-2,1:-1,1:-1]&pad[1:-1,2:,1:-1]&pad[1:-1,:-2,1:-1]&pad[1:-1,1:-1,2:]&pad[1:-1,1:-1,:-2];z&=~full
    p=np.argwhere(z);
    if len(p)>4096: r=np.random.RandomState(1).choice(len(p),4096,False);sc=len(p)/4096;p=p[np.sort(r)]
    else: sc=1
    L=[]
    for x,y,zz in p: c=m.PAL[a[x,y,zz]];k=e[a[x,y,zz]]*sc;L+=[float(x),float(y),float(zz)]+[v*k for v in m.lin(c[0])]
    return L,len(p)
class R:
    def __enter__(s):
        s.p=sync_playwright().start();s.b=s.p.chromium.launch(channel='chrome',args=['--use-angle=metal','--ignore-gpu-blocklist']);s.g=s.b.new_page();s.g.on('console',lambda c:print('js',c.text));s.g.goto('file://'+HERE+'/trace.html');s.g.wait_for_function('window.ready');s.g.evaluate('u=>setAtlas(u)',atlas());return s
    def __exit__(s,*a): 
        try: s.b.close();s.p.stop()
        except Exception: pass
    def shot(s,a,q,w,h,night,center,half,elev=37,spp=4,passes=32,rects=None,yaw=45,expo=None,seed=0):
        N=a.shape;g=np.stack([a,dist(a)],-1).transpose(2,1,0,3).astype(np.uint8);pal=[0]*1024;mat=[0]*1024
        for i,k in enumerate(m.PAL):
            if i: pal[i*4:i*4+4]=m.lin(k[0])+[1];mat[i*4:i*4+4]=[k[2] if night else k[1],k[3],k[4],k[5]]
        L,nl=lights(a,night);e=math.radians(elev);yw=math.radians(yaw);D=np.array([-math.cos(yw)*math.cos(e),-math.sin(yw)*math.cos(e),-math.sin(e)]);Rr=np.cross(D,[0,0,1]);Rr/=np.linalg.norm(Rr);Up=np.cross(Rr,D)
        su=np.array([.78,-.22,.92]) if not night else np.array([.55,-.5,1.0]);su/=np.linalg.norm(su);c=np.array(center,float)
        st=dict(seed=seed,N=list(N),vox=base64.b64encode(g.tobytes()).decode(),pal=pal,mat=mat,lights=L,nl=nl,w=w,h=h,spp=spp,passes=passes,night=int(night),camO=(c-D*400).tolist(),camD=D.tolist(),camR=Rr.tolist(),camU=Up.tolist(),ext=[half,half*h/w],sun=su.tolist(),sunR=.09 if not night else .16,baseZ=0,
          sunC=[2.75,2.5,2.2] if not night else [.17,.23,.42],skyA=[.62,.78,1.05] if not night else [.05,.07,.16],skyB=[.75,.72,.68] if not night else [.03,.03,.06],expo=expo or (.86 if not night else 1.7),shK=.62 if not night else .55,rects=rects,
          quads=[dict(o=k['o'],u=k['u'],v=k['v'],t=ATLAS[k['tex']],e=k['e'][1 if night else 0]) for k in q])
        o,er=s.g.evaluate('s=>render(s)',st).split('|');assert er=='0',er
        return np.frombuffer(base64.b64decode(o),np.uint8).reshape(h,w,4)[::-1]
def over(im,bg): im=im.astype(float);al=im[...,3:]/255;return Image.fromarray((im[...,:3]*al+np.array(bg)*(1-al)).astype(np.uint8))
