# TW-20261230-1  clip A 0-6s, clip B 6-13s (one continuous take). phone propped on the low table = static.
import sys,os,json,random; sys.path.insert(0,'/home/user/rig')
import bpy,bmesh; bpy.ops.wm.read_factory_settings(use_empty=True)
from motion import *
scn=bpy.context.scene; c=scn.collection; FPS=24; T=13.0; N=int(T*FPS); OUT='/home/user/rig/T'; os.makedirs(OUT,exist_ok=True)
Ya,Yo,_,ys=human('Y',1.70,dict(skin=(.90,.75,.68),top=(.72,.70,.66),skirt=(.20,.22,.28),sock=(.95,.95,.92)),(.24,.16,.12),'long',c)
Ga,Go,_,gs=human('G',1.58,dict(skin=(.84,.68,.58),top=(.45,.50,.42),skirt=(.28,.26,.25),sock=(.8,.8,.78)),(.16,.13,.12),'short',c)
YB,GB=Body(Ya,Yo,ys),Body(Ga,Go,gs)
Ya.matrix_world=Matrix.Translation((-.10,0,0)); Ga.matrix_world=Matrix.Translation((.47,1.22,0))@Matrix.Rotation(R(-9),4,'Z')
def yuzu(t):
    s=ys; br=math.sin(t*2*math.pi/3.6)
    P=dict(pel=cur([(0,(0,0,.165)),(1.7,(.003,0,.165)),(5.0,(-.004,0,.165)),(9.5,(.004,0,.165)),(13,(0,0,.165))],t),prot=(-3,0,0))
    # words: 0.3-1.6 / bow 1.65-2.55 / 2.75-4.0 wave / 4.3-5.5 mother / turn 4.95-5.8 // B: 6.3-6.8 / 7.1-8.4 / turn back 8.4-9.1 / 9.2-10.8 / bow 10.8-11.4 hold
    P['spine']=cur([(0,(4,0,0)),(.9,(5,0,0)),(1.65,(3,0,0)),(2.05,(19,0,0)),(2.2,(19,0,0)),(2.65,(4,0,0)),(3.0,(8,3,-2)),(4.0,(7,2,-1)),(4.4,(5,1,0)),(4.95,(5,0,2)),(5.85,(4,-2,38)),(6.9,(4,-2,37)),(7.4,(8,-2,36)),(8.3,(6,-1,30)),(9.05,(2,0,0)),(10.75,(1,0,0)),(11.35,(26,0,0)),(12.2,(28,0,0)),(13,(29,0,1))],t)
    P['spine']=(P['spine'][0]-.9*br,)+tuple(P['spine'][1:])
    P['neck']=cur([(0,(0,0,2)),(.9,(3,0,1)),(1.65,(0,0,0)),(2.05,(15,0,0)),(2.2,(15,0,0)),(2.65,(0,0,0)),(3.0,(-2,7,0)),(3.5,(-1,3,0)),(4.0,(-2,6,0)),(4.4,(1,3,0)),(4.95,(1,2,2)),(5.85,(-3,-3,65)),(6.35,(-6,-5,66)),(6.9,(-2,-4,64)),(7.4,(4,-4,60)),(7.9,(-2,-3,61)),(8.3,(1,-2,52)),(9.05,(4,0,0)),(9.9,(5,0,0)),(10.75,(3,0,0)),(11.35,(20,0,0)),(12.2,(24,0,0)),(13,(25,2,2))],t)
    for S,sx in(('L',1),('R',-1)):
        P['foot'+S]=(-sx*.10,-.24,.06); P['kneeDir'+S]=(sx*1,-.55,.15); P['toe'+S]=(-sx*1,-.35,-.05); P['sole'+S]=(-sx*.1,-.5,.8)
        lap=(sx*.07,-.20,.315); P['elbDir'+S]=(sx*.8,.7,-.2) if S=='L' else cur([(0,(-.8,.7,-.2)),(2.45,(-.8,.7,-.2)),(3.0,(-.45,.15,-1)),(5.0,(-.45,.15,-1)),(5.6,(-.8,.7,-.2)),(13,(-.8,.7,-.2))],t)
        if S=='L': a=[(0,lap),(6.75,lap),(7.1,(.16,-.14,.44)),(7.4,(.20,-.27,.50)),(7.75,(.17,-.27,.47)),(8.15,(.20,-.25,.49)),(8.6,(.15,-.17,.42)),(9.0,lap),(13,lap)]; f=[(0,(-.55,-.8,-.12)),(6.9,(-.55,-.8,-.12)),(7.35,(.15,-1,.25)),(8.15,(.15,-1,.25)),(8.9,(-.55,-.8,-.12)),(13,(-.55,-.8,-.12))]; q=[(0,(0,-.1,-1)),(6.9,(0,-.1,-1)),(7.35,(-.8,0,.4)),(8.15,(-.8,0,.4)),(8.9,(0,-.1,-1)),(13,(0,-.1,-1))]
        else:
            w=(-.165,-.21,.74); a=[(0,lap),(2.45,lap),(3.0,w),(5.0,w),(5.85,lap),(13,lap)]; f=[(0,(.55,-.8,-.12)),(2.45,(.55,-.8,-.12)),(3.0,(0,-.22,1)),(5.0,(0,-.30,1)),(5.45,(.4,-.9,.1)),(5.85,(.55,-.8,-.12)),(13,(.55,-.8,-.12))]; q=[(0,(0,-.1,-1)),(2.45,(0,-.1,-1)),(3.0,(0,-1,-.1)),(5.0,(0,-1,-.3)),(5.55,(0,-.2,-1)),(13,(0,-.1,-1))]
        P['hand'+S]=cur(a,t); fg=cur(f,t)
        if S=='R' and 2.95<t<4.3:
            wv=math.sin((t-2.95)*2*math.pi*2.1)*min(1,(t-2.95)/.15,(4.3-t)/.3); fg=(fg[0]+.18*wv,fg[1],fg[2]); h=P['handR']; P['handR']=(h[0]+.012*wv,h[1],h[2])
        P['fing'+S]=fg; P['palm'+S]=cur(q,t)
    return P
def gma(t):
    s=gs; br=math.sin(t*2*math.pi/4.1+1)
    P=dict(pel=(0,0,.515),prot=(-7,0,0))
    P['spine']=cur([(0,(17,0,0)),(3.1,(16,0,0)),(4.1,(13,0,0)),(5.6,(14,0,0)),(6.4,(17,0,0)),(9.0,(17,0,1)),(10.2,(14,0,0)),(11.4,(12,0,0)),(13,(13,0,0))],t); P['spine']=(P['spine'][0]-.8*br,)+tuple(P['spine'][1:])
    P['neck']=cur([(0,(26,0,3)),(3.0,(25,0,3)),(3.6,(5,0,-16)),(4.3,(4,2,-16)),(5.4,(6,0,-16)),(6.1,(24,0,2)),(7.2,(25,0,3)),(7.8,(10,2,-15)),(8.5,(24,0,3)),(10.2,(23,0,2)),(10.9,(6,0,-16)),(12.0,(5,3,-16)),(12.6,(9,2,-16)),(13,(12,2,-6))],t)
    pe=math.sin(t*2*math.pi*.9); act=1 if not(3.3<t<5.6 or 10.8<t<13) else .25
    for S,sx in(('L',1),('R',-1)):
        P['foot'+S]=(sx*.10,-.44,.085*s); P['kneeDir'+S]=(sx*.12,-1,.6); P['toe'+S]=(sx*.12,-1,-.22); P['sole'+S]=(0,-.2,1)
        P['hand'+S]=(sx*.075,-.285,.70+(.012*pe*act if S=='R' else 0)); P['elbDir'+S]=(sx*.8,.6,-.4); P['fing'+S]=(-sx*.75,-.75,.05+(.06*pe*act if S=='R' else 0)); P['palm'+S]=(-sx*.45,.1,-.6) if S=='R' else (-sx*.2,.2,.9)
    return P
def box(n,sz,loc,col,rz=0):
    bpy.ops.mesh.primitive_cube_add(size=1); q=bpy.context.object; q.scale=sz; q.location=loc; q.rotation_euler=(0,0,R(rz)); q.data.materials.append(mat(n,col)); return q
box('floor',(5,6,.02),(0,1,-.01),(.55,.42,.30)); box('rug',(2.4,1.5,.012),(0,.1,.006),(.60,.57,.52)); box('cush',(.5,.46,.05),(-.10,.03,.03),(.45,.42,.40))
box('table',(.74,1.2,.035),(-.02,-.96,.36),(.40,.27,.18)); box('sofa',(2.0,.8,.40),(.35,1.42,.21),(.52,.47,.42)); box('sofab',(2.0,.22,.42),(.35,1.78,.62),(.50,.45,.40)); box('arm',(.2,.85,.6),(1.42,1.42,.30),(.5,.45,.40))
box('wall',(5,.05,2.6),(0,2.02,1.3),(.80,.78,.73)); box('wallL',(.05,6,2.6),(-1.5,1,1.3),(.82,.80,.75)); box('win',(.04,1.2,1.5),(-1.46,.55,1.35),(1,1,1)); box('cab',(.7,.35,.8),(-1.0,1.8,.4),(.42,.30,.2)); box('pic',(.5,.03,.36),(.55,1.98,1.55),(.45,.42,.38))
bpy.ops.mesh.primitive_uv_sphere_add(radius=.033); mk=bpy.context.object; mk.data.materials.append(mat('mandarin',(.93,.50,.10)))
def shell(o,name,mi,off,it):
    q=o.copy(); q.data=o.data.copy(); q.name=name; c.objects.link(q); bm=bmesh.new(); bm.from_mesh(q.data)
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index!=mi],context='FACES'); bm.to_mesh(q.data); bm.free()
    m=q.modifiers.new('sm','SMOOTH'); m.factor=.6; m.iterations=it; d=q.modifiers.new('d','DISPLACE'); d.strength=off; d.mid_level=0
shell(Yo,'Ys',1,.018,30); shell(Go,'Gs',1,.020,40); shell(Go,'Gp',2,.016,14); shell(Yo,'Yp',2,.012,12)
for o in(Yo,Go):
    bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index==1],context='FACES_ONLY'); bm.to_mesh(o.data); bm.free()
cd=D.cameras.new('phone'); cd.sensor_fit='VERTICAL'; cd.sensor_height=36; cd.lens=31; cam=D.objects.new('phone',cd); c.objects.link(cam); scn.camera=cam
loc=V((.03,-1.36,.72)); q=(V((-.015,0,.675))-loc).to_track_quat('-Z','Y')@Quaternion((0,0,1),R(1.2)); cam.location=loc; cam.rotation_mode='QUATERNION'; cam.rotation_quaternion=q
r=scn.render; r.image_settings.file_format='PNG'
def pose(t):
    iy=YB.solve(yuzu(t)); ig=GB.solve(gma(t)); M=ig['M']['handL']; mk.location=Ga.matrix_world@(M.translation.lerp(ig['M']['handR'].translation,.5)+V((0,-.055,.035))); return iy,ig
if '--measure' in sys.argv:
    from mathutils.bvhtree import BVHTree
    from bpy_extras.object_utils import world_to_camera_view as W2
    GR={o.name:[({g.index:g.name for g in o.vertex_groups}[max(v.groups,key=lambda g:g.weight).group] if v.groups else 'pelvis') for v in o.data.vertices] for o in(Yo,Go)}
    ex={}
    def up(k,v,t,f=max):
        if k not in ex or f(v,ex[k][0])!=ex[k][0]: ex[k]=(v,round(t,2))
    prev={}
    for f in range(0,N,3):
        t=f/FPS; I=dict(zip('YG',pose(t))); bpy.context.view_layer.update()
        for n,o,A_ in(('Y',Yo,Ya),('G',Go,Ga)):
            i=I[n]; dg=bpy.context.evaluated_depsgraph_get(); e=o.evaluated_get(dg); m=e.to_mesh(); vs=[o.matrix_world@v.co for v in m.vertices]; ps=[tuple(p.vertices) for p in m.polygons]; e.to_mesh_clear(); g=GR[o.name]
            for S in 'LR':
                for k in('knee','elbow','wrist','armreach'): up(f'{n}_{k}{S}_max',round(i[k+S],2),t)
                sh=i['M']['foot'+S].translation-i['M']['shin'+S].translation
                LEG=('thighL','thighR','shinL','shinR','pelvis'); tr=BVHTree.FromPolygons(vs,[p for p in ps if g[p[0]] in LEG]); d_=0
                for j,v in enumerate(vs):
                    if g[j]=='hand'+S:
                        l,no,_,d=tr.find_nearest(v,.12)
                        if l and (v-l).dot(no)<0: d_=max(d_,d)
                up(f'{n}_hand{S}InLeg_cm',round(d_*100,1),t); 
                w=A_.matrix_world@i['wr'+S]
                if (n,S) in prev: up(f'{n}_wr{S}_speed',round((w-prev[n,S]).length/(3/FPS),2),t)
                prev[n,S]=w.copy()
            for S in 'LR':
                hv=[W2(scn,cam,v) for v,k in zip(vs,g) if k=='hand'+S]
                if n=='Y': up('Y_hand'+S+'_scrL',round(100*min(v.x for v in hv),1),t,min)
            up(n+'_minz_cm',round(100*min(v.z for v in vs),1),t,min)
            if n=='G':
                fl=[v for v,k in zip(vs,g) if k in('thighL','thighR','pelvis')]; up('G_seat_minz_cm',round(100*min(v.z for v in fl if v.y>1.05),1),t,min)
            else: up('Y_front_y_min(table edge -31)',round(100*min(v.y for v,k in zip(vs,g) if v.z>.30 and v.z<.42),1),t,min)
            hv=[W2(scn,cam,v) for v,k in zip(vs,g) if k=='head']; 
            for nm,val,fn in(('L',min(v.x for v in hv),min),('R',max(v.x for v in hv),max),('top',1-max(v.y for v in hv),min),('bot',1-min(v.y for v in hv),max)): up(n+'_head_'+nm,round(100*val),t,fn)
    for k,v in ex.items(): print('##',k,v)
    sys.exit()
r.engine='CYCLES'; scn.cycles.device='CPU'; scn.cycles.samples=int(os.environ.get('CYC','6')); scn.cycles.use_denoising=True; scn.cycles.max_bounces=2; scn.cycles.diffuse_bounces=1; r.use_persistent_data=True; r.resolution_x=432; r.resolution_y=768; scn.view_settings.view_transform='Standard'
for m in D.materials:
    m.use_nodes=True; b=m.node_tree.nodes.get('Principled BSDF'); cc=m.diffuse_color
    if b: b.inputs['Base Color'].default_value=[*cc[:3],1]; b.inputs['Roughness'].default_value=.85
    if m.name=='win': b.inputs['Emission Color'].default_value=(1,.98,.95,1); b.inputs['Emission Strength'].default_value=1.2
ld=D.lights.new('w','AREA'); ld.shape='RECTANGLE'; ld.size=1.2; ld.size_y=1.4; ld.energy=38; ld.color=(1,.97,.93); lo=D.objects.new('w',ld); c.objects.link(lo); lo.location=(-1.40,.35,1.3); lo.rotation_euler=(V((0,.2,.7))-V(lo.location)).to_track_quat('-Z','Y').to_euler(); lo.visible_camera=False
w=D.worlds.new('w'); scn.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(1,.95,.88,1); w.node_tree.nodes['Background'].inputs[1].default_value=.36
if '--at' in sys.argv: fr=[int(float(x)*FPS) for x in sys.argv[sys.argv.index('--at')+1].split(',')]
else: st=int(sys.argv[sys.argv.index('--step')+1]); fr=range(int(os.environ.get('F0','0')),int(os.environ.get('F1',N)),st)
for f in fr:
    pose(f/FPS); bpy.context.view_layer.update(); r.filepath=f'{OUT}/f_{f:04d}.png'; bpy.ops.render.render(write_still=True)
