"""장면을 프레임으로 렌더해 raw로 남긴다. anim.py <이름|town> <낮밤 0,1> <폭> <높이> <프레임수> <전체 프레임> <패스>"""
import sys,os,time; from render import *
CAM=dict(portfolio=11,autolabel=9.5,hanbatang=15.5,sorcerer=15.5,pocket=15.5,claude=11,codex=11,workroom=19,rune=15,car=15,apple=15,pang=15,coloring=15,pyxis=15,blog=15)
def view(name,n):
    if name=='town': return dict(center=(n/2,n/2,12),half=122.)
    return dict(center=(n/2,n/2,CAM[name]),half=30.5)
if __name__=='__main__':
    names,nts,w,h,k0,k1,F,P=sys.argv[1].split(','),[int(x) for x in sys.argv[2].split(',')],*[int(x) for x in sys.argv[3:9]]
    with R() as r:
        for name in names:
            m.FN=2 if name=='town' else 3       # 둥근 것이 매끈하도록 칸을 잘게 쪼갠다
            t0=time.time();out={nt:[] for nt in nts}
            for k in range(k0,k1):
                t=k/F
                for nt in nts:
                    m.NIGHT=bool(nt);a,q=m.town(t) if name=='town' else m.single(getattr(m,name),t);n=a.shape[0]/m.FN
                    im=r.shot(a,q,w,h,nt,passes=round(P*1.6) if nt else P,seed=k,unit=m.FN,**view(name,n));os.makedirs(f'{sys.argv[9]}/{name}{nt}',exist_ok=True);Image.fromarray(im).save(f'{sys.argv[9]}/{name}{nt}/{k:03d}.png',compress_level=1)
            print(name,round(time.time()-t0,1),flush=True)
        os._exit(0)              # 브라우저를 닫다가 멈추는 일이 있어 바로 끝낸다
