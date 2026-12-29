import sys,os,json,random; sys.path.insert(0,'/home/user/rig')
import bpy,bmesh; bpy.ops.wm.read_factory_settings(use_empty=True)
from motion import *
scn=bpy.context.scene; c=scn.collection; FPS=24; T=6.0; N=int(T*FPS)
OUT='/home/user/rig/B'; os.makedirs(OUT,exist_ok=True)
Ya,Yo,_,ys=human('Y',1.66,dict(skin=(.86,.67,.57),top=(.74,.64,.50),skirt=(.58,.50,.40),sock=(.95,.95,.92)),(.80,.62,.38),'long',c)
Ga,Go,_,gs=human('G',1.52,dict(skin=(.80,.62,.52),top=(.42,.27,.36),skirt=(.16,.16,.18),sock=(.95,.95,.92)),(.78,.78,.76),'short',c)
YB,GB=Body(Ya,Yo,ys),Body(Ga,Go,gs)
Ya.matrix_world=Matrix.Translation((-.47,0,0))@Matrix.Rotation(R(90-8),4,'Z')
Ga.matrix_world=Matrix.Translation((.50,.09,.06))@Matrix.Rotation(R(-90-10),4,'Z')
def base(s,tall):
    P=dict(pel=(0,0,.215*s/1.012),prot=(-4,0,0),spine=(6,0,0),neck=(4,0,0))
    for S,sx in(('L',1),('R',-1)):
        P['foot'+S]=(sx*.075,.045*s,.055); P['kneeDir'+S]=(sx*.12,-1,0); P['toe'+S]=(-sx*.25,1,-.12); P['sole'+S]=(0,-.1,-1)
        P['hand'+S]=(sx*.12*s,-.17*s,.315*s); P['elbDir'+S]=(sx*.8,.8,-.2); P['fing'+S]=(-sx*.35,-1,-.25); P['palm'+S]=(0,-.2,-1)
    return P
H=lambda s,sx:(sx*.12*s,-.17*s,.315*s)
# ---------------- YUZU (local: forward=-Y, her left=+X ; camera is on her RIGHT? see below)
def yuzu(t):
    s=ys; P=base(s,1); br=math.sin(t*2*math.pi/3.4); k=max(0,min(1,(t-3.45)/.5)); tr=k*math.sin(t*2*math.pi*1.15); tr2=k*math.sin(t*2*math.pi*.7+1)
    P['pel']=cur([(0,(0,0,.219)),(1.2,(.006,0,.219)),(2.15,(-.003,0,.219)),(2.62,(0,-.030,.272)),(2.80,(0,-.030,.270)),(3.02,(.004,-.010,.240)),(3.42,(.010,-.014,.249)),(4.4,(.018,-.017,.253)),(5.2,(.004,-.013,.248)),(6,(.014,-.016,.251))],t)
    P['pel']=(P['pel'][0]+.004*tr,P['pel'][1],P['pel'][2]+.003*tr2)
    P['prot']=cur([(0,(-4,0,0)),(2.15,(-3,0,0)),(2.6,(9,0,0)),(2.85,(8,0,0)),(3.32,(37,-1,0)),(4.4,(37.5,-1,0)),(5.2,(39,1,0)),(6,(38,-1,0))],t)
    P['spine']=cur([(0,(10,0,2)),(.55,(15,0,2)),(1.3,(12,0,2)),(1.95,(6,0,0)),(2.55,(13,0,0)),(2.85,(12,2,0)),(3.30,(27,-2,0)),(4.4,(27,-1.5,1)),(5.2,(29,1.5,-1)),(6,(27,-1,0))],t); P['spine']=(P['spine'][0]-1.0*br+.8*tr2,P['spine'][1]+.9*tr,P['spine'][2])
    P['neck']=cur([(0,(14,0,6)),(.5,(18,0,6)),(1.05,(15,0,6)),(1.45,(-3,2,2)),(2.1,(0,-3,3)),(2.6,(2,0,0)),(2.85,(12,3,0)),(3.35,(-10,3,0)),(3.9,(-33,-3,-4)),(4.6,(-31,4,4)),(5.0,(-27,3,2)),(5.45,(-34,-3,-3)),(6,(-32,-2,-2))],t)
    for S,sx in(('L',1),('R',-1)):
        h=(sx*.13,-.15,.330); fl=(sx*.155,-.375,.040)
        if S=='R': a=[(0,h),(1.95,h)]
        else: a=[(0,h),(1.95,h)]
        d=0 if S=='R' else .07
        P['hand'+S]=cur(a+[(2.55,(sx*.13,-.165,.335)),(2.86+d,(sx*.135,-.175,.330)),(3.36+d,fl),(6,fl)],t)
        if 2.86+d<t<3.36+d:
            q_=math.sin(math.pi*(t-2.86-d)/.5); w=P['hand'+S]; P['hand'+S]=(w[0]+sx*.035*q_,w[1]-.01*q_,w[2]+.055*q_)
        P['fing'+S]=cur([(0,(-sx*.25,-1,-.25)),(1.2,(-sx*.25,-1,-.25)),(1.95,(-sx*.25,-1,-.25)),(2.86+d,(-sx*.25,-1,-.25)),(3.36+d,(sx*.10,-1,-.10)),(6,(sx*.10,-1,-.10))],t)
        P['palm'+S]=(0,-.05,-1)
        P['elbDir'+S]=cur([(0,(sx*.8,.8,-.2)),(2.86,(sx*.8,.8,-.2)),(3.36,(sx*1,.5,.1)),(6,(sx*1,.5,.1))],t)
    return P
def gma(t):
    s=gs; P=base(s,0); br=math.sin(t*2*math.pi/3.9+1)
    lau=lambda a,b,amp:(amp*math.sin((t-a)*2*math.pi*3.0)*math.sin(math.pi*(t-a)/(b-a)) if a<t<b else 0)
    L=lau(1.5,2.3,1.0)+lau(3.8,5.8,1.7)
    P['pel']=cur([(0,(0,-.01,.206)),(1.6,(.004,0,.205)),(3.3,(-.004,0,.205)),(4.2,(.006,-.012,.206)),(5.2,(-.006,0,.205)),(6,(.004,-.004,.205))],t)
    P['spine']=cur([(0,(21,0,0)),(.5,(24,0,0)),(1.5,(19,0,0)),(2.6,(16,0,0)),(3.3,(20,0,0)),(3.9,(27,2,3)),(4.7,(20,-3,2)),(5.4,(25,2,2)),(6,(22,0,2))],t); P['spine']=(P['spine'][0]-br+L,P['spine'][1],P['spine'][2])
    P['neck']=cur([(0,(8,0,-3)),(.5,(13,0,-3)),(1.1,(-3,0,0)),(2.4,(-4,3,0)),(3.0,(6,0,2)),(3.8,(9,-3,4)),(4.5,(-4,5,4)),(5.2,(5,3,4)),(6,(2,2,4))],t); P['neck']=(P['neck'][0]+.5*L,P['neck'][1],P['neck'][2])
    tl=(.10,-.20,.315); r0=(.115,-.345,.505); P['handR']=(-.115,-.15,.315)
    P['handL']=cur([(0,r0),(.12,r0),(.5,(.105,-.36,.52)),(1.0,(.115,-.35,.51)),(1.45,(.11,-.348,.508)),(2.15,tl),(6,tl)],t)
    P['fingL']=cur([(0,(-.02,-1,.06)),(.5,(.08,-1,.10)),(1.0,(-.08,-1,.05)),(1.45,(0,-1,.05)),(2.15,(-.30,-1,-.22)),(6,(-.30,-1,-.22))],t)
    P['palmL']=cur([(0,(0,.05,-1)),(1.45,(0,.05,-1)),(2.15,(0,-.2,-1)),(6,(0,-.2,-1))],t)
    P['elbDirL']=cur([(0,(.9,.5,-.6)),(1.45,(.9,.5,-.6)),(2.15,(.8,.8,-.2)),(6,(.8,.8,-.2))],t)
    return P
# ---------------- set
def box(n,sz,loc,col,rz=0):
    bpy.ops.mesh.primitive_cube_add(size=1); q=bpy.context.object; q.scale=sz; q.location=loc; q.rotation_euler=(0,0,R(rz)); q.data.materials.append(mat(n,col)); return q
box('tatami',(4.2,4.2,.02),(0,0,-.01),(.62,.57,.36))
for x in(-1.0,-.1,.8): box('heri',(.02,4.2,.004),(x,0,.001),(.25,.28,.2))
for y in(-.75,.9): box('heri2',(4.2,.012,.004),(0,y,.001),(.4,.38,.25))
box('zabu',(.52,.56,.06),(.56,.05,.03),(.36,.26,.42),-10)
box('wallback',(4.2,.05,2.3),(0,1.75,1.15),(.80,.75,.64))
box('shoji',(1.5,.04,1.8),(-1.05,1.71,.92),(.96,.95,.9))
for i in range(5): box('kumi',(.02,.05,1.8),(-1.75+i*.35,1.69,.92),(.4,.27,.16))
for j in range(5): box('kumi',(1.5,.05,.02),(-1.05,1.69,.1+j*.42),(.4,.27,.16))
box('wall_left',(.05,4.2,2.3),(-1.95,0,1.15),(.80,.75,.64)); box('fusuma',(.03,.9,1.8),(-1.91,.35,.9),(.88,.84,.74)); box('fusuma2',(.03,.9,1.8),(-1.90,-.57,.9),(.86,.82,.72)); box('tansu',(.8,.4,.75),(.95,1.5,.375),(.33,.21,.13)); box('cloth',(.3,.3,.12),(.75,1.45,.81),(.6,.6,.62)); box('tissue',(.24,.12,.08),(1.1,1.4,.79),(.75,.82,.88))
box('table',(.75,.5,.03),(.25,-.98,.33),(.42,.28,.17),12); 
for x,y in((.02,-1.1),(.02,-.8),(.5,-.85)): box('leg',(.04,.04,.32),(x,y,.16),(.35,.23,.14))
bpy.ops.mesh.primitive_cylinder_add(radius=.036,depth=.075); q=bpy.context.object; q.location=(.12,-.86,.385); q.data.materials.append(mat('cup',(.78,.75,.66)))
# ---------------- clothing: smoothed sweater shell + draped skirt hull
def shell(o,name,mi,off,it):
    q=o.copy(); q.data=o.data.copy(); q.name=name; c.objects.link(q); bm=bmesh.new(); bm.from_mesh(q.data)
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index!=mi],context='FACES'); bm.to_mesh(q.data); bm.free()
    m=q.modifiers.new('sm','SMOOTH'); m.factor=.6; m.iterations=it; d=q.modifiers.new('d','DISPLACE'); d.strength=off; d.mid_level=0; return q
shell(Yo,'Yknit',1,.022,38); shell(Go,'Gknit',1,.020,45)
for o in(Yo,Go):   # hide body under the knit
    bm=bmesh.new(); bm.from_mesh(o.data)
    dl=bm.verts.layers.deform.active; gi={g.index:g.name for g in o.vertex_groups}
    kill=[f for f in bm.faces if f.material_index==1]
    o['keep']=1; me=o.data
    bmesh.ops.delete(bm,geom=kill,context='FACES_ONLY')
    bm.to_mesh(me); bm.free()

def hullobj(n,col):
    me=D.meshes.new(n); q=D.objects.new(n,me); c.objects.link(q); me.materials.append(mat(n,col)); return q
Yh=hullobj('Yskirt',(.58,.50,.40)); Gh=hullobj('Gskirt',(.16,.16,.18))
def legverts(o):
    gi={g.index:g.name for g in o.vertex_groups}; r=[]
    for v in o.data.vertices:
        if not v.groups: continue
        n=gi[max(v.groups,key=lambda g:g.weight).group]
        if n in('pelvis','thighL','thighR','shinL','shinR'): r.append((v.index,n))
        elif n in('sp1','sp2') and v.co.z<o.data['wz']: r.append((v.index,'pelvis'))
    return r
Yo.data['wz']=1.03*ys; Go.data['wz']=1.03*gs
LV={o.name:legverts(o) for o in(Yo,Go)}
def drape(o,hq,A):
    dg=bpy.context.evaluated_depsgraph_get(); e=o.evaluated_get(dg); m=e.to_mesh(); bm=bmesh.new(); mw=o.matrix_world
    for part in(('pelvis','thighL','thighR'),('thighL','thighR','shinL','shinR')):
        vs=[bm.verts.new(mw@m.vertices[i].co) for i,n in LV[o.name] if n in part]
        r=bmesh.ops.convex_hull(bm,input=vs); bad=[g for g in r['geom_interior'] if isinstance(g,bmesh.types.BMVert)]+[g for g in r['geom_unused'] if isinstance(g,bmesh.types.BMVert)]
        bmesh.ops.delete(bm,geom=list(set(bad)),context='VERTS')
    for v in bm.verts:
        if v.co.z<.012: v.co.z=.012
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    bm.to_mesh(hq.data); bm.free(); e.to_mesh_clear(); hq.data.materials.clear(); hq.data.materials.append(D.materials[hq.name])
    for p in hq.data.polygons: p.use_smooth=True
# ---------------- camera : boyfriend sits beside the low table, phone at chest height
cd=D.cameras.new('phone'); cd.sensor_fit='VERTICAL'; cd.sensor_height=36; cd.lens=31; cam=D.objects.new('phone',cd); c.objects.link(cam); scn.camera=cam
random.seed(4); W=[(random.uniform(.15,.9),random.uniform(0,6.28),random.uniform(.4,1)) for _ in range(12)]
nz=lambda t,k:sum(a*math.sin(2*math.pi*f*t+p) for f,p,a in W[k:k+4])/2.2
def camera(t):
    loc=V((1.16,-.70,.93))+V((nz(t,0)*.006,nz(t,2)*.005,nz(t,4)*.007))
    tgt=V(cur([(0,(.05,.0,.60)),(2.9,(.05,.0,.60)),(3.8,(.06,.0,.555)),(6,(.06,.0,.56))],t))+V((nz(t,5)*.010,0,nz(t,7)*.010))
    cam.location=loc; q=(tgt-loc).to_track_quat('-Z','Y')@Quaternion((0,0,1),R(-1.6+nz(t,8)*.5)); cam.rotation_mode='QUATERNION'; cam.rotation_quaternion=q
r=scn.render; r.engine='BLENDER_WORKBENCH'; r.resolution_x=486; r.resolution_y=864; r.image_settings.file_format='PNG'
sh=scn.display.shading; sh.light='STUDIO'; sh.color_type='MATERIAL'; sh.show_shadows=True; sh.show_cavity=True; sh.shadow_intensity=.4; sh.studio_light='Default'; sh.use_world_space_lighting=True; sh.studiolight_rotate_z=R(float(os.environ.get('ROT','0'))); scn.display.light_direction=(-.45,.72,.53)
if '--measure' in sys.argv:
    from mathutils.bvhtree import BVHTree
    from bpy_extras.object_utils import world_to_camera_view as W2
    GR={}
    for o in (Yo,Go):
        gi={g.index:g.name for g in o.vertex_groups}
        GR[o.name]=[(gi[max(v.groups,key=lambda g:g.weight).group] if v.groups else 'pelvis') for v in o.data.vertices]
    def ev(o):
        dg=bpy.context.evaluated_depsgraph_get(); e=o.evaluated_get(dg); m=e.to_mesh(); vs=[o.matrix_world@v.co for v in m.vertices]; ps=[tuple(p.vertices) for p in m.polygons]; e.to_mesh_clear(); return vs,ps
    def depth(vs,ps,g,A_,B_):
        pp=[p for p in ps if g[p[0]] in B_]; t=BVHTree.FromPolygons(vs,pp); m=0;n=0
        for i,v in enumerate(vs):
            if g[i] in A_:
                l,no,_,d=t.find_nearest(v,.12) 
                if l and (v-l).dot(no)<0 and d>.0:
                    n+=d>.01; m=max(m,d)
        return round(m*100,1),n
    LEG=('thighL','thighR','shinL','shinR','pelvis')
    out=[]
    for f in range(0,N,3):
        t=f/FPS; iy=YB.solve(yuzu(t)); ig=GB.solve(gma(t)); camera(t); bpy.context.view_layer.update(); r={'t':round(t,2)}
        for n,o,A_,I in(('Y',Yo,Ya,iy),('G',Go,Ga,ig)):
            vs,ps=ev(o); g=GR[o.name]; M=I['M']; B=YB if n=='Y' else GB
            for S in 'LR':
                sh=(M['foot'+S].translation-M['shin'+S].translation); ft=M['toe'+S].translation-M['foot'+S].translation
                r0=(B.h['foot'+S]-B.h['shin'+S]).angle(B.h['toe'+S]-B.h['foot'+S]); r[n+'ank'+S]=round(math.degrees(r0-sh.angle(ft)))
                r[n+'hMinz'+S]=round(100*min(vs[i].z for i in range(len(vs)) if g[i]=='hand'+S),1)
                r[n+'hInLeg'+S]=depth(vs,ps,g,('hand'+S,),LEG)
                r[n+'hInHead'+S]=depth(vs,ps,g,('hand'+S,),('head','neck'))[0]
                r[n+'ftInPel'+S]=depth(vs,ps,g,('foot'+S,'toe'+S),('pelvis','thighL','thighR'))
                r[n+'knee'+S]=[round(100*c) for c in (A_.matrix_world@I['kn'+S])]
                hv=[W2(scn,cam,vs[i]) for i in range(len(vs)) if g[i]=='hand'+S]; r[n+'hs'+S]=[round(100*min(v.x for v in hv)),round(100*max(v.x for v in hv)),round(100-100*max(v.y for v in hv)),round(100-100*min(v.y for v in hv))]
            r[n+'pelMinz']=round(100*min(v.z for v,k in zip(vs,g) if k in('pelvis','thighL','thighR')),1)
            r[n+'bodyMinz']=round(100*min(v.z for v in vs),1)
            hv=[W2(scn,cam,v) for v,k in zip(vs,g) if k=='head']; r[n+'head']=[round(100*min(v.x for v in hv)),round(100*max(v.x for v in hv)),round(100-100*max(v.y for v in hv)),round(100-100*min(v.y for v in hv))]
            if n=='Y':
                hv=[W2(scn,cam,v) for v in vs]; r['Ybody']=[round(100*min(v.x for v in hv)),round(100*max(v.x for v in hv)),round(100-100*max(v.y for v in hv)),round(100-100*min(v.y for v in hv))]
            r[n+'pitch']=round(math.degrees(math.asin(max(-1,min(1,-(I['Rhead']@V((0,-1,0))).z)))))
            fm=[v for v,k in zip(vs,g) if k=='head']; r[n+'handHead']=round(100*min((vs[i]-h).length for i in range(0,len(vs),6) if g[i]=='handR' for h in fm[::4]),1)
        out.append(r)
    ks=[k for k in out[0] if k!='t']
    for k in ks:
        print('##',k); print(' | '.join(f"{r['t']}:{r[k]}" for r in out))
    sys.exit()
if os.environ.get('CYC'):   # window light from the shoji (screen right, back)
    r.engine='CYCLES'; scn.cycles.device='CPU'; scn.cycles.samples=int(os.environ['CYC']); scn.cycles.use_denoising=True; scn.cycles.max_bounces=2; scn.cycles.diffuse_bounces=1; r.use_persistent_data=True
    r.resolution_x=432; r.resolution_y=768; scn.view_settings.view_transform='Standard'
    for m in D.materials:
        m.use_nodes=True; b=m.node_tree.nodes.get('Principled BSDF'); cc=m.diffuse_color
        if b: b.inputs['Base Color'].default_value=[*cc[:3],1]; b.inputs['Roughness'].default_value=.85
        if m.name=='shoji' and b: b.inputs['Emission Color'].default_value=(1,.98,.95,1); b.inputs['Emission Strength'].default_value=1.1
    ld=D.lights.new('win','AREA'); ld.shape='RECTANGLE'; ld.size=1.5; ld.size_y=1.7; ld.energy=55; ld.color=(1,.97,.92); lo=D.objects.new('win',ld); c.objects.link(lo); lo.location=(-.55,1.62,1.0); lo.rotation_euler=(V((.05,-.2,.45))-V(lo.location)).to_track_quat('-Z','Y').to_euler()
    lo.visible_camera=False
    w=D.worlds.new('w'); scn.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.9,.95,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=.32
frames=range(N) if ('--all' in sys.argv or '--norender' in sys.argv) else range(0,N,int(sys.argv[sys.argv.index('--step')+1]))
rend='--norender' not in sys.argv; REC=[]
for f in range(N):
    if f not in frames and rend and '--all' not in sys.argv: 
        pass
    t=f/FPS; iy=YB.solve(yuzu(t)); ig=GB.solve(gma(t))
    row={'f':f,'t':round(t,3)}
    for n,I,A,B_ in(('Y',iy,Ya,YB),('G',ig,Ga,GB)):
        for k,v in I.items():
            if isinstance(v,float): row[n+'_'+k]=round(v,2)
        for k in('wrL','wrR','anL','anR','knL','knR','elL','elR'): row[n+'_'+k]=[round(x,4) for x in A.matrix_world@I[k]]
        # segment COM (de Leva female mass %)
        M=I['M']; seg=[('pelvis','sp2',.147),('sp2','neck',.279),('head',None,.067),('thighL','shinL',.148),('thighR','shinR',.148),('shinL','footL',.048),('shinR','footR',.048),('footL','toeL',.013),('footR','toeR',.013),('uarmL','farmL',.026),('uarmR','farmR',.026),('farmL','handL',.014),('farmR','handR',.014),('handL',None,.006),('handR',None,.006)]
        cm=V((0,0,0)); mm=0
        for a,b,w in seg:
            p=M[a].translation; q=M[b].translation if b else M[a]@V((0,.1,0)); cm+=(p+q)/2*w; mm+=w
        row[n+'_com']=[round(x,4) for x in A.matrix_world@(cm/mm)]; row[n+'_hip']=[round(x,4) for x in A.matrix_world@V(M['thighL'].translation.lerp(M['thighR'].translation,.5))]
        row[n+'_head']=[round(x,4) for x in A.matrix_world@M['head'].translation]
        th=(M['shinL'].translation-M['thighL'].translation); up=(M['sp1'].translation-M['pelvis'].translation); row[n+'_hipflexL']=round(180-math.degrees(th.angle(up)),1)
    REC.append(row)
    if rend and f in frames:
        bpy.context.view_layer.update(); drape(Yo,Yh,Ya); drape(Go,Gh,Ga); camera(t); r.filepath=f'{OUT}/f_{f:04d}.png'; bpy.ops.render.render(write_still=True)
json.dump(REC,open(OUT+'/rec.json','w'))
