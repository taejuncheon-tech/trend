import json,sys,math
R=json.load(open(sys.argv[1])); n=len(R); dt=1/24
d=lambda a,b:math.dist(a,b)
def rng(k): v=[r[k] for r in R]; return min(v),max(v)
lim={'knee':(0,160),'elbow':(0,150),'wrist':(0,80)}
bad=0
for p in'YG':
    for k,(lo,hi) in lim.items():
        for S in'LR':
            a,b=rng(f'{p}_{k}{S}'); ok=lo<=a and b<=hi; bad+=not ok; print(f'{p} {k}{S} {a:.0f}~{b:.0f} (한계 {lo}~{hi}) {"OK" if ok else "FAIL"}')
    a,b=rng(p+'_hipflexL'); print(p,'hipflex',a,b,'OK' if b<=125 else 'FAIL')
    for S in'LR':
        a,b=rng(f'{p}_armreach{S}'); print(p,'armreach'+S,a,b,'OK' if b<=.98 else 'FAIL')
        dr=max(d(r[f'{p}_an{S}'],R[0][f'{p}_an{S}']) for r in R); print(p,'ankle drift cm',round(dr*100,2))
    for k in('hip','head','wrL','wrR','knL','knR'):
        sp=[d(R[i][f'{p}_{k}'],R[i-1][f'{p}_{k}'])/dt for i in range(1,n)]; ac=[abs(sp[i]-sp[i-1])/dt for i in range(1,len(sp))]; i=sp.index(max(sp)); print(p,k,'max speed m/s',round(max(sp),2),'at',R[i+1]['t'],'max acc',round(max(ac),1))
# support check: COM xy inside hull of contacts
def inside(pt,poly):
    def cr(o,a,b): return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    P=sorted(set(poly)); lo=[];up=[]
    for q in P:
        while len(lo)>1 and cr(lo[-2],lo[-1],q)<=0: lo.pop()
        lo.append(q)
    for q in P[::-1]:
        while len(up)>1 and cr(up[-2],up[-1],q)<=0: up.pop()
        up.append(q)
    h=lo[:-1]+up[:-1]; m=9
    for i in range(len(h)):
        a,b=h[i],h[(i+1)%len(h)]; L=math.dist(a,b) or 1; m=min(m,cr(a,b,pt)/L)
    return m
for p in'YG':
    out=[]
    for r in R:
        c=[tuple(r[p+'_'+k][:2]) for k in('anL','anR','knL','knR')]
        for S in'LR':
            if r[p+'_wr'+S][2]<.10: c.append(tuple(r[p+'_wr'+S][:2]))
        if r[p+'_hip'][2]<.17: c.append(tuple(r[p+'_hip'][:2]))
        out.append(inside(tuple(r[p+'_com'][:2]),c))
    i=out.index(min(out)); print(p,'COM margin min cm',round(min(out)*100,1),'at',R[i]['t'],'OK' if min(out)>-.01 else 'FAIL')
pl=[r['t'] for r in R if r['Y_wrR'][2]<.10]; mv=[r['t'] for r in R if d(r['Y_hip'],R[0]['Y_hip'])>.05]
print('손 짚은 시각',pl[:1],'엉덩이 5cm 이동 시각',mv[:1]); print('두 사람 손 최소 거리 cm',round(100*min(d(r['Y_wrR'],r['G_wrR']) for r in R),1))
