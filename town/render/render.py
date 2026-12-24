"""복셀 장면을 WebGL2 경로 추적기(trace.html)로 그리는 껍데기."""
import sys,os,json,base64,math,numpy as np,time,threading,http.server
from PIL import Image
from playwright.sync_api import sync_playwright
import models as m
HERE=os.path.dirname(os.path.abspath(__file__))
m.FONT=HERE+'/font.ttf';m.LOGO=np.array(Image.open(HERE+'/../../assets/avatar-sw.jpg').convert('RGB').crop((130,150,680,650)))
SIZE=dict(desk=(1024,640),app=(640,400),pcb=(640,640),sheep=(480,640),sheepc=(480,640));ATLAS={}
def atlas():
    """atlas.webp 한 장에 모아 둔 실제 화면 그림의 자리를 계산한다."""
    x=y=rh=0
    for k,s in SIZE.items():
        if x+s[0]>2048: x=0;y+=rh+4;rh=0
        ATLAS[k]=((x+1)/2048,(y+s[1]-1)/1300,(x+s[0]-1)/2048,(y+1)/1300);x+=s[0]+4;rh=max(rh,s[1])
    return 'data:image/webp;base64,'+base64.b64encode(open(HERE+'/atlas.webp','rb').read()).decode()
def dist(a,k=20):
    """가장 가까운 블록까지의 칸 수(최대 k, 대각선도 한 칸). 빈 곳을 건너뛰는 데 쓴다. 축마다 따로 재서 합친다."""
    d=np.where(a>0,np.uint8(0),np.uint8(k))
    for ax in range(3):
        q=np.moveaxis(d,ax,0);o=q.copy()
        for i in range(1,min(k,len(o))): np.minimum(q[i:],np.maximum(o[:-i],np.uint8(i)),out=q[i:]);np.minimum(q[:-i],np.maximum(o[i:],np.uint8(i)),out=q[:-i])
    return d
def compact(a):
    """장면에 실제로 쓰인 재질만 255개 안으로 추린다. 넘치면 빛나지 않는 비슷한 색부터 합친다."""
    c=np.bincount(a.ravel(),minlength=len(m.PAL));u=[i for i in np.nonzero(c)[0] if i];to={i:i for i in u}
    while len(set(to.values()))>254:
        v=sorted(set(to.values()));f=[i for i in v if not m.PAL[i][1] and not m.PAL[i][2] and not m.PAL[i][5]];C=np.array([m.lin(m.PAL[i][0]) for i in f])**.45
        d=((C[:,None]-C[None])**2).sum(-1)+np.eye(len(f))*9;x,y=divmod(int(d.argmin()),len(f));x,y=(f[x],f[y]) if c[f[x]]>=c[f[y]] else (f[y],f[x]);c[x]+=c[y]
        for k in to:
            if to[k]==y: to[k]=x
    v=sorted(set(to.values()));ix={i:k+1 for k,i in enumerate(v)};l=np.zeros(len(m.PAL),np.uint8)
    for i in u: l[i]=ix[to[i]]
    return l[a],[None]+[m.PAL[i] for i in v],len(u)
def lights(a,night,PAL):
    e=np.zeros(256)
    for i,k in enumerate(PAL):
        if i: e[i]=k[2] if night else k[1]
    z=(e>0)[a]
    if not z.any(): return [],0
    pad=np.pad(a>0,1);full=pad[2:,1:-1,1:-1]&pad[:-2,1:-1,1:-1]&pad[1:-1,2:,1:-1]&pad[1:-1,:-2,1:-1]&pad[1:-1,1:-1,2:]&pad[1:-1,1:-1,:-2];z&=~full
    p=np.argwhere(z);
    if len(p)>4096: r=np.random.RandomState(1).choice(len(p),4096,False);sc=len(p)/4096;p=p[np.sort(r)]
    else: sc=1
    L=[]
    for x,y,zz in p: c=PAL[a[x,y,zz]];k=e[a[x,y,zz]]*sc;L+=[float(x),float(y),float(zz)]+[v*k for v in m.lin(c[0])]
    return L,len(p)
# 낮과 밤의 해, 하늘, 노출
LOOK=[dict(sunC=[2.75,2.5,2.2],skyA=[.62,.78,1.05],skyB=[.75,.72,.68],expo=.86),dict(sunC=[1.0,1.12,1.6],skyA=[.07,.11,.3],skyB=[.03,.03,.06],expo=1.2)]
def uv(t,s):
    """그림의 일부만 쓸 때 그 부분의 자리. s=(왼쪽, 아래, 오른쪽, 위) 0~1"""
    if not s: return t
    a,b,c,d=t;return (a+(c-a)*s[0],b+(d-b)*s[1],a+(c-a)*s[2],b+(d-b)*s[3])
class Box(http.server.BaseHTTPRequestHandler):
    """블록 데이터를 이 컴퓨터 안의 브라우저에 날것으로 건넨다. 글자로 바꿔 보내면 큰 장면에서 몇십 배 느리다."""
    data=b''
    def do_GET(s): s.send_response(200);s.send_header('Access-Control-Allow-Origin','*');s.send_header('Access-Control-Allow-Private-Network','true');s.send_header('Content-Length',str(len(Box.data)));s.end_headers();s.wfile.write(Box.data)
    def log_message(s,*a): pass
class R:
    last=(None,)
    def __enter__(s):
        s.h=http.server.ThreadingHTTPServer(('127.0.0.1',0),Box);threading.Thread(target=s.h.serve_forever,daemon=True).start()
        s.p=sync_playwright().start();s.b=s.p.chromium.launch(channel='chrome',args=['--use-angle=metal','--ignore-gpu-blocklist']);s.g=s.b.new_page();s.g.on('console',lambda c:print('js',c.text));s.g.goto('file://'+HERE+'/trace.html');s.g.wait_for_function('window.ready');s.g.evaluate('u=>setAtlas(u)',atlas());return s
    def __exit__(s,*a): 
        try: s.b.close();s.p.stop()
        except Exception: pass
    def sheet(s,A): s.g.evaluate('a=>setGly(a[0],a[1],a[2])',[base64.b64encode(A.tobytes()).decode(),A.shape[1],A.shape[0]])
    def shot(s,a,q,w,h,night,center,half,elev=37,spp=4,passes=32,rects=None,yaw=45,expo=None,seed=0,look=None,aw=1.,flat=1.,gly=(),gS=None,glow=(),unit=1):
        K=dict(LOOK[int(night)],**(look or {}))
        N=a.shape
        if s.last[0] is not a:                             # 낮과 밤이 같은 장면을 쓰면 다시 계산하지 않는다
            c,p,u=compact(a);g=np.empty(N+(2,),np.uint8);g[...,0]=c;g[...,1]=dist(c);s.last=(a,c,p,u,g.tobytes())
        _,a,PAL,s.used,Box.data=s.last;pal=[0]*1024;mat=[0]*1024
        for i,k in enumerate(PAL):
            if i: pal[i*4:i*4+4]=m.lin(k[0])+[1];mat[i*4:i*4+4]=[k[2] if night else k[1],k[3],k[4],k[5]]
        mat[1020:1024]=[0,.035,.2,0];L,nl=lights(a,night,PAL);L=list(L)+[v*unit if i%6<3 else v*unit*unit for i,v in enumerate(glow)];nl=len(L)//6;gly=[dict(g,P=[g['P'][0]*unit,g['P'][1]*unit,g['P'][2],unit],R=[g['R'][0]*unit,g['R'][1]*unit,0,0]) for g in gly];gS=[v*unit for v in gS] if gS else None;e=math.radians(elev);yw=math.radians(yaw);D=np.array([-math.cos(yw)*math.cos(e),-math.sin(yw)*math.cos(e),-math.sin(e)]);Rr=np.cross(D,[0,0,1]);Rr/=np.linalg.norm(Rr);Up=np.cross(Rr,D)
        su=np.array([.78,-.22,.92]) if not night else np.array([.55,-.5,1.0]);su/=np.linalg.norm(su);c=np.array(center,float)*unit;half=half*unit
        st=dict(seed=seed,N=list(N),vox=1,url=f'http://127.0.0.1:{s.h.server_port}/{seed}-{int(night)}',pal=pal,mat=mat,lights=L,nl=nl,w=w,h=h,spp=spp,passes=passes,night=int(night),camO=(c-D*400*unit).tolist(),un=unit,camD=D.tolist(),camR=Rr.tolist(),camU=Up.tolist(),ext=[half,half*h/w*flat],aw=aw,sun=su.tolist(),sunR=.09 if not night else .16,baseZ=0,
          sunC=K['sunC'],skyA=K['skyA'],skyB=K['skyB'],expo=expo or K['expo'],shK=.62 if not night else .55,rects=rects,gly=list(gly),gS=gS,
          quads=[dict(o=[v*unit for v in k['o']],u=[v*unit for v in k['u']],v=[v*unit for v in k['v']],t=uv(ATLAS[k['tex']],k.get('sub')),e=k['e'][1 if night else 0]) for k in q])
        o,er=s.g.evaluate('s=>render(s)',st).split('|');assert er=='0',er
        return np.frombuffer(base64.b64decode(o),np.uint8).reshape(h,w,4)[::-1]
def over(im,bg): im=im.astype(float);al=im[...,3:]/255;return Image.fromarray((im[...,:3]*al+np.array(bg)*(1-al)).astype(np.uint8))
