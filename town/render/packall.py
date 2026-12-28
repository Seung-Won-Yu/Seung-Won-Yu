"""묶을 일을 나눠 동시에 돌린다. packall.py <title|town|big|small|all>"""
import subprocess,os,sys; from concurrent.futures import ThreadPoolExecutor; from pack import box,tips
INK='#14181f'
LB=dict(rune=f'잿빛의 숲|5분짜리 숲 서바이버|#22a565|{INK}',workroom='Workroom Portal|AI가 한 일 나눠 보기|#8450e6|#ffffff',blog=f'하루의 생활연구소|글 준비 자동화|#ffc21f|{INK}',coloring='오늘의 색칠|도안 112장짜리 색칠|#ef3b34|#ffffff',car=f'3D 쇼룸|직접 몰아 보는 차|#ff6a1f|{INK}',apple='사과 팡팡|합이 10이면 팡|#ef3b34|#ffffff',pang=f'말랑|60초 인형 뽑기|#19a7e0|{INK}',pyxis='Pyxis|기업 정보 찾기|#2f7bff|#ffffff')
ST=dict(town=.4,autolabel=.78,hanbatang=.42,pocket=.1,claude=.1,portfolio=.62,sorcerer=.6,blog=.2,coloring=.3,car=.1,apple=.4,pang=.15,pyxis=.4)
BIG='autolabel hanbatang pocket claude codex portfolio sorcerer'.split();CAP='red yellow blue'.split();what=sys.argv[1];jobs=[];os.makedirs('out',exist_ok=True)
if what in('title','all'):
    for k,W,q in [t for t in (('wide','1692',40),('tall','1058',36)) if os.environ.get('ONLY',t[0])==t[0]]: b=box([f'frames/{k}0',f'frames/{k}1']);jobs+=[(k,nt,'15',f'{W}:{q-3*nt}',b) for nt in (0,1)]
if what in('town','all'): y0,y1,_,_=box(['frames/town0','frames/town1']);b=(y0,y1)+tips('frames/town0');jobs+=[('town',nt,'15','1692:%d,1040:%d'%((36,31) if nt==0 else (32,27)),b) for nt in (1,0)]
if what in('big','all'):
    for k in [v for v in BIG if v in os.environ.get('PICK',v).split(',')]: y0,y1,_,_=box([f'frames/{k}0',f'frames/{k}1']);b=(y0,y1)+tips(f'frames/{k}0');jobs+=[(k,nt,'12','820:%d,880:%d'%((42,36) if nt==0 else (38,32)),b) for nt in (0,1)]
SUB={}
if what in('new','all'):
    if 'pano' in os.environ.get('PICK','pano'): y0,y1,_,_=box(['frames/pano0','frames/pano1']);b=(y0,y1-8)+tips('frames/pano0');jobs+=[('pano',nt,'12','1692:%d'%(37,33)[nt],b) for nt in (0,1)]
    if 'machine' in os.environ.get('PICK','machine'): y0,y1,_,_=box(['frames/machine0','frames/machine1']);b=(y0,y1)+tips('frames/machine0');jobs+=[('machine',nt,'12','836:%d,912:%d'%((42,36) if nt==0 else (38,32)),b) for nt in (0,1)]
    if 'cap' in os.environ.get('PICK','cap'):
        y0,y1,_,_=box([f'frames/cap-{k}{nt}' for k in CAP for nt in (0,1)],3);b=(0,y1)+tips('frames/cap-red0');jobs+=[('cap-'+k,nt,'15','836:%d,912:%d'%((40,34) if nt==0 else (36,30)),b) for k in CAP for nt in (0,1)]
if what in('small','all'):
    y0,y1,_,_=box([f'frames/{k}{nt}' for k in LB for nt in (0,1)],12);x0,x1=tips('frames/rune0');t=x1-x0;b=(y0,y1,x0,x1)          # 넷이 한 줄. 첫째는 왼쪽 선에, 넷째는 오른쪽 선에 닿는다
    c=round(t*211.5/((846-60)/4));m=round(t*154/148)
    for i,k in enumerate(LB): SUB[k]=f'{-round((c-t)*(i%4)/3)}:{c},{-round((m-t)*(i%2))}:{m}'
    jobs+=[(k,nt,'12','424:%d,520:%d'%((42,36) if nt==0 else (38,32)),b) for k in LB for nt in (0,1)]
if os.environ.get('PICK'): jobs=[j for j in jobs if j[0] in os.environ['PICK'].split(',')]
def go(j):
    k,nt,fps,sz,b=j;e=dict(os.environ,BOX=','.join(map(str,b)));e.update({'LABEL':LB[k],'SUB':SUB[k]} if k in LB else {})
    r=subprocess.run([sys.executable,'pack.py',f'frames/{k}{nt}',f'out/{k}{nt}',fps,sz,str(ST.get(k,0))],env=dict(e,**({'ONCE':'1'} if k[:4]=='cap-' else {}),**({'EDGE':'0'} if k in('wide','tall') else {}),**({'ROUND':'1'} if k in('hanbatang','sorcerer') and nt else {})),capture_output=True,text=True);print(r.stdout+r.stderr[-400:],end='',flush=True)
with ThreadPoolExecutor(int(os.environ.get('JOBS','3'))) as ex: list(ex.map(go,jobs))
