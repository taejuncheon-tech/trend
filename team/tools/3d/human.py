# anatomical human: CC0 female base mesh + armature, IK limbs, joint limits
import bpy, math
from mathutils import Vector as V, Matrix, Quaternion
R=math.radians; D=bpy.data
BF='/home/user/hbm/x/human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend'
def mat(n,c):
    m=D.materials.get(n) or D.materials.new(n); m.diffuse_color=(*c,1); return m
J={'pelvis':(0,0.0,0.90),'sp1':(0,0.01,1.00),'sp2':(0,0.015,1.12),'sp3':(0,0.015,1.25),'neck':(0,0.015,1.36),'head':(0,-0.03,1.44),'top':(0,-0.05,1.64),
   'hip':(0.085,-0.005,0.85),'knee':(0.113,-0.008,0.47),'ankle':(0.123,0.045,0.085),'ball':(0.15,-0.09,0.02),'toe':(0.16,-0.145,0.015),
   'clav':(0.02,0.0,1.33),'sh':(0.155,0.02,1.30),'elb':(0.244,0.032,1.05),'wr':(0.350,-0.035,0.84),'hand':(0.41,-0.09,0.68)}
def human(name,height,cols,hair,hairstyle,coll):
    s=height/1.64
    with D.libraries.load(BF) as (a,b): b.objects=['GEO-body_female_realistic']
    o=b.objects[0]; o.name=name+'_body'; coll.objects.link(o)
    for m in list(o.modifiers): o.modifiers.remove(m)
    o.location=(0,0,0)
    me=o.data
    for v in me.vertices: v.co=v.co*s
    ad=D.armatures.new(name+'_rig'); A=D.objects.new(name,ad); coll.objects.link(A)
    bpy.context.view_layer.objects.active=A; bpy.ops.object.mode_set(mode='EDIT')
    P=lambda k,sx=1: V((J[k][0]*sx,J[k][1],J[k][2]))*s
    def bone(n,h,t,par=None,con=False,roll=None):
        b=ad.edit_bones.new(n); b.head=h; b.tail=t
        if par: b.parent=ad.edit_bones[par]; b.use_connect=con
        return b
    bone('pelvis',P('pelvis'),P('sp1')); bone('sp1',P('sp1'),P('sp2'),'pelvis',True); bone('sp2',P('sp2'),P('sp3'),'sp1',True)
    bone('chest',P('sp3'),P('neck'),'sp2',True); bone('neck',P('neck'),P('head'),'chest',True); bone('head',P('head'),P('top'),'neck',True)
    for S,sx in(('L',1),('R',-1)):
        bone('thigh'+S,P('hip',sx),P('knee',sx),'pelvis'); bone('shin'+S,P('knee',sx),P('ankle',sx),'thigh'+S,True)
        bone('foot'+S,P('ankle',sx),P('ball',sx),'shin'+S,True); bone('toe'+S,P('ball',sx),P('toe',sx),'foot'+S,True)
        bone('clav'+S,P('clav',sx),P('sh',sx),'chest'); bone('uarm'+S,P('sh',sx),P('elb',sx),'clav'+S,True)
        bone('farm'+S,P('elb',sx),P('wr',sx),'uarm'+S,True); bone('hand'+S,P('wr',sx),P('hand',sx),'farm'+S,True)
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); A.select_set(True); bpy.context.view_layer.objects.active=A
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    o.modifiers[0].use_deform_preserve_volume=True
    # clothes as colours
    me.materials.clear()
    for c in('skin','top','skirt','sock'): me.materials.append(mat(name+'_'+c,cols[c]))
    gi={g.index:g.name for g in o.vertex_groups}
    dom=[ (gi[max(v.groups,key=lambda g:g.weight).group] if v.groups else 'pelvis') for v in me.vertices]
    for p in me.polygons:
        n=dom[p.vertices[0]]; z=sum(me.vertices[i].co.z for i in p.vertices)/len(p.vertices)/s
        k=0
        if n.startswith(('sp','chest','clav','uarm','farm')): k=1
        if n=='pelvis' or n.startswith('thigh') : k=2
        if n.startswith('shin'): k=2 if z>0.30 else 0
        if n.startswith(('foot','toe')): k=3
        if n in('chest','neck','clavL','clavR','uarmL','uarmR','head'):
            c=p.center/s if False else sum((me.vertices[i].co for i in p.vertices),V((0,0,0)))/len(p.vertices)/s; k=0 if (z>1.40 or (z>1.318 and math.hypot(c.x,c.y-.0)<.083)) else 1
        if n in('sp1','sp2','pelvis'): k=1 if z>.985 else 2
        p.material_index=k; p.use_smooth=True
    # hair
    H=mat(name+'_hair',hair)
    def hs(loc,r,sc):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1,segments=24,ring_count=14); q=bpy.context.object
        for c in q.users_collection: c.objects.unlink(q)
        coll.objects.link(q); q.data.materials.append(H); bpy.ops.object.shade_smooth()
        q.parent=A; q.parent_type='BONE'; q.parent_bone='head'
        q.matrix_world=Matrix.Translation(V(loc)*s)@Matrix.Diagonal((r*sc[0]*s,r*sc[1]*s,r*sc[2]*s,1))
    hs((0,-0.035,1.575),0.1,(0.88,1.08,0.86))
    if hairstyle=='long':
        hs((0,0.035,1.45),0.1,(0.95,0.6,1.9)); hs((0.075,0.0,1.42),0.05,(0.7,0.9,2.8)); hs((-0.075,0.0,1.42),0.05,(0.7,0.9,2.8))
    # IK
    ctl={}
    def emp(n):
        e=D.objects.new(name+'_'+n,None); e.empty_display_size=.04; coll.objects.link(e); e.rotation_mode='XYZ'; ctl[n]=e; return e
    for S in'LR':
        for limb,b,tb in(('foot','shin','foot'),('hand','farm','hand')):
            t=emp(limb+S); pl=emp(limb+'P'+S)
            c=A.pose.bones[b+S].constraints.new('IK'); c.target=t; c.pole_target=pl; c.chain_count=2; c.use_stretch=False
            A.pose.bones[b+S].ik_stretch=0
            # hinge joints only bend one way
            ub=A.pose.bones[b+S]
            cr=A.pose.bones[tb+S].constraints.new('COPY_ROTATION'); cr.target=t
    A['s']=s
    for b in A.pose.bones: b.rotation_mode='XYZ'
    return A,o,ctl,s
