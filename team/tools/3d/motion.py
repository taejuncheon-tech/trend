# analytic hinge IK + per-frame solve in armature space (rest: faces -Y, her left = +X)
from human import *
import math
def rotx(a): return Matrix.Rotation(R(a),3,'X')
def eul(p,r,y): # pitch fwd(+)=lean toward -Y, roll(+)=lean to her left(+X), yaw(+)=turn to her left
    return Matrix.Rotation(R(y),3,'Z')@Matrix.Rotation(R(r),3,'Y')@Matrix.Rotation(R(p),3,'X')
def frame(d,h):
    d=d.normalized(); h=(h-d*h.dot(d)).normalized(); return Matrix((d,h,d.cross(h))).transposed()
class Body:
    def __init__(s,A,o,sc):
        s.A=A;s.o=o;s.s=sc; s.rest={b.name:b.bone.matrix_local.copy() for b in A.pose.bones}
        for b in A.pose.bones:
            b.rotation_mode='QUATERNION'
            for c in list(b.constraints): b.constraints.remove(c)
        s.h={b.name:b.bone.head_local.copy() for b in A.pose.bones}; s.t={b.name:b.bone.tail_local.copy() for b in A.pose.bones}
        s.hc=V((0,s.h['thighL'].y,s.h['thighL'].z)) # hip centre
    def solve(s,P):
        M={}; info={}; A=s.A
        def setR(n,Rm,head): # Rm: rotation delta (armature space) applied to rest, head pos
            r=s.rest[n].to_3x3(); m=(Rm@r).to_4x4(); m.translation=head; M[n]=(m,Rm)
        # pelvis
        Rp=eul(*P['prot']); hc=V(P['pel'])
        setR('pelvis',Rp,hc+Rp@(s.h['pelvis']-s.hc))
        def child(n,par,Rm): 
            mp,rp=M[par]; head=mp.translation+rp@(s.h[n]-s.h[par]); setR(n,Rm,head)
        sp=P['spine']; cur=Rp; par='pelvis'
        for n,w in(('sp1',.30),('sp2',.35),('chest',.35)):
            cur=cur@eul(*[a*w for a in sp]); child(n,par,cur); par=n
        nk=P['neck']
        c2=cur@eul(*[a*.45 for a in nk]); child('neck','chest',c2); c3=c2@eul(*[a*.55 for a in nk]); child('head','neck',c3)
        info['Rchest']=cur; info['Rhead']=c3
        for S,sx in(('L',1),('R',-1)):
            # leg
            hip=hc+Rp@(s.h['thigh'+S]-s.hc); T=V(P['foot'+S]); 
            info['legreach'+S]=s._limb(M,S,'thigh','shin',hip,T,V(P['kneeDir'+S]),V((1,0,0)),+1,info)
            an=M['shin'+S][0].translation+M['shin'+S][1]@(s.t['shin'+S]-s.h['shin'+S])
            # foot: direction of toes
            fd=V(P['toe'+S]).normalized(); up=V(P['sole'+S]).normalized()
            rf=frame(s.t['foot'+S]-s.h['foot'+S],V((0,-.35,1))); Rm=frame(fd,up)@rf.transposed(); setR('foot'+S,Rm,an)
            b=an+Rm@(s.t['foot'+S]-s.h['foot'+S]); setR('toe'+S,Rm,b)
            # clavicle follows reach a little
            ch,rc=M['chest']; T=V(P['hand'+S]); clh=ch.translation+rc@(s.h['clav'+S]-s.h['chest'])
            sh0=ch.translation+rc@(s.t['clav'+S]-s.h['chest']); d0=(sh0-clh).normalized(); d1=(T-clh).normalized()
            q=d0.rotation_difference(d1); L=(T-sh0).length/(.517*s.s); k=max(0,min(.22,(L-.65)*.55)); q=Quaternion().slerp(q,k); rcl=q.to_matrix()@rc
            setR('clav'+S,rcl,clh); sh=clh+rcl@(s.t['clav'+S]-s.h['clav'+S])
            ax=(s.t['uarm'+S]-s.h['uarm'+S]).cross(s.t['farm'+S]-s.h['farm'+S]).normalized()
            info['armreach'+S]=s._limb(M,S,'uarm','farm',sh,T,V(P['elbDir'+S]),ax,-1,info)
            wr=M['farm'+S][0].translation+M['farm'+S][1]@(s.t['farm'+S]-s.h['farm'+S])
            fd=V(P['fing'+S]).normalized(); pn=V(P['palm'+S]).normalized()
            hd=s.t['hand'+S]-s.h['hand'+S]; pr=V((-sx*.80,.25,-.35)) # palm normal at rest (toward thigh/back)
            Rm=frame(fd,pn)@frame(hd,pr).transposed(); setR('hand'+S,Rm,wr)
            fa=M['farm'+S][1]@(s.t['farm'+S]-s.h['farm'+S]); info['wrist'+S]=math.degrees(fa.angle(fd)); info['wr'+S]=wr; info['an'+S]=an
        for b in A.pose.bones:
            m=M[b.name][0]; p=b.parent
            if p: loc=(s.rest[p.name].inverted()@s.rest[b.name]).inverted()@M[p.name][0].inverted()@m
            else: loc=s.rest[b.name].inverted()@m
            b.matrix_basis=loc
        info['M']={k:v[0] for k,v in M.items()}; return info
    def _limb(s,M,S,u,l,root,T,pole,axr,sign,info):
        a=(s.t[u+S]-s.h[u+S]).length; b=(s.t[l+S]-s.h[l+S]).length; D_=T-root; d=D_.length; dm=min(d,(a+b)*.995); dm=max(dm,abs(a-b)+.02); x=D_.normalized()
        ca=(a*a+dm*dm-b*b)/(2*a*dm); ca=max(-1,min(1,ca)); y=(pole-x*pole.dot(x)).normalized()
        J_=root+x*(a*ca)+y*(a*math.sqrt(1-ca*ca)); E=root+x*dm
        ud=(J_-root); ld=(E-J_); h=ud.cross(ld)
        h=h.normalized() if h.length>1e-5 else x.cross(y).normalized()
        # rest hinge: leg flexion axis: knee forward -> cross(thigh,shin) for back-bend = +/-X
        ur=s.t[u+S]-s.h[u+S]; lr=s.t[l+S]-s.h[l+S]
        hr=V((1,0,0)) if u=='thigh' else axr
        R1=frame(ud,h)@frame(ur,hr).transposed(); R2=frame(ld,h)@frame(lr,hr).transposed()
        r=s.rest[u+S].to_3x3(); m=(R1@r).to_4x4(); m.translation=root; M[u+S]=(m,R1)
        r=s.rest[l+S].to_3x3(); m=(R2@r).to_4x4(); m.translation=J_; M[l+S]=(m,R2)
        info[('knee' if u=='thigh' else 'elbow')+S]=math.degrees(ud.angle(ld)); info[('kn' if u=='thigh' else 'el')+S]=J_
        return d/(a+b)
# --- curves: list of (t,value) smooth (minimum-jerk between keys)
def cur(K,t):
    if t<=K[0][0]: return K[0][1]
    for (a,va),(b,vb) in zip(K,K[1:]):
        if t<=b:
            u=(t-a)/(b-a); u=u*u*u*(10-15*u+6*u*u)
            if isinstance(va,(tuple,list,V)): return tuple(p+(q-p)*u for p,q in zip(va,vb))
            return va+(vb-va)*u
    return K[-1][1]
