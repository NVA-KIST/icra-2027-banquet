"""Blender v2: one rotating slotted cam ring, three guided radial jaws.
Kinematics are constrained analytically; forces and manufacturing are unvalidated.
Run in Blender Python. Never overwrites a previous asset version.
"""
import bpy, bmesh, math, json, hashlib
from pathlib import Path
from mathutils import Vector, Matrix
R=Path(__file__).resolve().parents[2]
OUT=R/'assets/tools/fixtures/three_point_fixture_v02'
LOG=R/'outputs/tools/fixture_v02'
OUT.mkdir(parents=True,exist_ok=True);LOG.mkdir(parents=True,exist_ok=True)
if (OUT/'three_point_fixture.blend').exists():raise RuntimeError('Existing v02; use a new version for a new build.')
if not (LOG/'session_before.blend').exists():bpy.ops.wm.save_as_mainfile(filepath=str(LOG/'session_before.blend'),copy=True)
scene=bpy.data.scenes.new('Fixture_V02_Single_Handle');bpy.context.window.scene=scene
scene.unit_settings.system=next(x.identifier for x in scene.unit_settings.bl_rna.properties['system'].enum_items if x.identifier=='METRIC');scene.unit_settings.scale_length=1

def col(name):
 c=bpy.data.collections.new(name);scene.collection.children.link(c);return c
asset=col('V02_01_FIXTURE');ref=col('V02_02_REFERENCE');studio=col('V02_03_STUDIO')
def put(o,c,parent=None):
 for old in list(o.users_collection):old.objects.unlink(o)
 c.objects.link(o);o.parent=parent;return o

def empty(name,parent=None):
 o=bpy.data.objects.new('V02_'+name,None);asset.objects.link(o);o.parent=parent;o.empty_display_size=.005;return o
root=empty('Fixture_Root');root['open_fraction']=0.;root['concept_status']='Unvalidated concept: no force/contact simulation'
root.id_properties_ui('open_fraction').update(min=0,max=1,description='Single control: 0 closed, 1 open; 22 degree cam rotation, 6 mm jaw travel')
camroot=empty('Cam_Ring_Rotation',root)
THETA=math.radians(22);STROKE=.006;R0=.046

def drive(o,prop,index,expression):
 fc=o.driver_add(prop,index) if index is not None else o.driver_add(prop)
 d=fc.driver;d.expression=expression;v=d.variables.new();v.name='u';v.targets[0].id=root;v.targets[0].data_path='["open_fraction"]'
drive(camroot,'rotation_euler',2,f'{THETA}*u')

def mat(name,rgb,metal=0,rough=.4):
 m=bpy.data.materials.new('V02_'+name);m.diffuse_color=(*rgb,1);m.use_nodes=True
 bs=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED');bs.inputs['Base Color'].default_value=(*rgb,1);bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=rough;return m
base_mat=mat('Graphite',(.055,.075,.085),.7,.33);silver=mat('Satin metal',(.45,.51,.55),.8,.3)
cam_mat=mat('Cam ring',(.17,.22,.26),.75,.28);orange=mat('Handle',(.85,.19,.035),.25,.36)
mint=mat('Handle mint',(.184475,.686685,.533276),.2,.38)  # sRGB #77D8C1
soft=mat('Soft edge pads',(.035,.42,.32),0,.7);rubber=mat('Support',(.04,.06,.06),0,.8);mark=mat('Markings',(.65,.76,.8),0,.45)

def finish(o,name,material,parent=root,c=asset,bevel=.0003):
 o.name='V02_'+name;put(o,c,parent)
 if material:o.data.materials.append(material)
 if bevel:
  mod=o.modifiers.new('Small edge fillet',next(e.identifier for e in bpy.types.Modifier.bl_rna.properties['type'].enum_items if e.identifier=='BEVEL'));mod.width=bevel;mod.segments=3
  n=o.modifiers.new('Weighted normals',next(e.identifier for e in bpy.types.Modifier.bl_rna.properties['type'].enum_items if e.identifier=='WEIGHTED_NORMAL'))
 return o

def box(name,xyz,dim,material,parent=root,bevel=.0003,c=asset):
 bpy.ops.mesh.primitive_cube_add(size=1,location=xyz);o=bpy.context.object;o.dimensions=dim;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 return finish(o,name,material,parent,c,bevel)

def cyl(name,xyz,radius,depth,material,parent=root,n=48):
 bpy.ops.mesh.primitive_cylinder_add(vertices=n,radius=radius,depth=depth,location=xyz);return finish(bpy.context.object,name,material,parent,bevel=.00012)

def mesh(name,vertices,faces,material,parent=root,bevel=.0002):
 me=bpy.data.meshes.new('V02_'+name);me.from_pydata(vertices,[],faces);me.update();bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free();o=bpy.data.objects.new('V02_'+name,me);asset.objects.link(o);o.parent=parent
 if material:me.materials.append(material)
 if bevel:
  mod=o.modifiers.new('Edge radii',next(e.identifier for e in bpy.types.Modifier.bl_rna.properties['type'].enum_items if e.identifier=='BEVEL'));mod.width=bevel;mod.segments=2
 return o

def ring(name,ri,ro,z0,z1,material,parent=root):
 n=192;v=[]
 for z in [z0,z1]:
  for rad in [ri,ro]:
   v += [(rad*math.cos(2*math.pi*i/n),rad*math.sin(2*math.pi*i/n),z) for i in range(n)]
 faces=[]
 for i in range(n):
  j=(i+1)%n
  faces.extend([(i,j,n+j,n+i),(2*n+i,3*n+i,3*n+j,2*n+j),(i,2*n+i,2*n+j,j),(n+i,n+j,3*n+j,3*n+i)])
 return mesh(name,v,faces,material,parent)

def cut(target,cutter):
 bpy.context.view_layer.update()
 bpy.context.view_layer.objects.active=target
 mod=target.modifiers.new('Through slot',next(e.identifier for e in bpy.types.Modifier.bl_rna.properties['type'].enum_items if e.identifier=='BOOLEAN'));mod.operation=next(e.identifier for e in mod.bl_rna.properties['operation'].enum_items if e.identifier=='DIFFERENCE');mod.object=cutter
 
 while target.modifiers.find(mod.name)>0:bpy.ops.object.modifier_move_up(modifier=mod.name)
 bpy.ops.object.modifier_apply(modifier=mod.name);bpy.data.objects.remove(cutter,do_unlink=True)

def extrude_polygon(name,polygon,z0,z1):
 n=len(polygon);v=[(x,y,z) for z in [z0,z1] for x,y in polygon];f=[tuple(reversed(range(n))),tuple(range(n,2*n))]
 for i in range(n):j=(i+1)%n;f.append((i,j,n+j,n+i))
 return mesh(name,v,f,None,parent=None,bevel=0)

def label(text,loc,size,parent=root,angle=0):
 curve=bpy.data.curves.new('V02_Label','FONT');curve.body=text;curve.size=size;curve.extrude=.00001
 o=bpy.data.objects.new('V02_Label_'+text,curve);asset.objects.link(o);o.parent=parent;o.location=loc;o.rotation_euler[2]=angle;curve.materials.append(mark);return o

fixed=ring('Fixed_Annular_Base',.034,.066,0,.003,base_mat)
ring('Inner_Locating_Lip',.0368,.0385,.003,.0075,silver)
cam=ring('Slotted_Cam_Ring',.039,.062,.004,.007,cam_mat,camroot)
# Three true cam slots: local slot polar angle = jaw_angle - theta*u,
# local radius = R0 + stroke*u. After ring rotation, each follower lies on its fixed radial guide.
for i,degree in enumerate([90,210,330],1):
 angle=math.radians(degree);axis=empty(f'Guide_{i}_Axis',root);axis.rotation_euler[2]=angle
 # Extend curve slightly beyond both operating stops to avoid pin/end collision.
 points=[]
 for j in range(65):
  t=-.12+1.24*j/64;rr=R0+STROKE*t;ph=angle-THETA*t;points.append(Vector((rr*math.cos(ph),rr*math.sin(ph))))
 left=[];right=[]
 for j,p in enumerate(points):
  tangent=points[min(j+1,64)]-points[max(j-1,0)];normal=Vector((-tangent.y,tangent.x)).normalized()*.0018
  left.append(tuple(p+normal));right.append(tuple(p-normal))
 cutter=extrude_polygon(f'CamSlot_{i}_Cutter',left+right[::-1],.002,.009);cut(cam,cutter)
 # Fixed slotted bridge stands above the rotating ring. Pads remain close to the rim.
 box(f'Guide_{i}_Outer_Standoff',(.064,0,.006),(.004,.013,.006),base_mat,axis)
 guide=box(f'Guide_{i}_Bridge',(.052,0,.0095),(.028,.012,.003),silver,axis,.0004)
 # Boolean cutter is parented identically, so world alignment matches radial bridge.
 cutter=box(f'Guide_{i}_Slot_Cutter',(.049,0,.0095),(.018,.0032,.009),None,axis,0)
 bpy.context.view_layer.update();cut(guide,cutter)
 slider=empty(f'Jaw_{i}_Slider',axis);drive(slider,'location',0,f'{STROKE}*u')
 box(f'Jaw_{i}_Carriage',(.045,0,.012),(.015,.010,.0015),base_mat,slider)
 box(f'Jaw_{i}_Pad_Holder',(.041,0,.014),(.003,.010,.004),silver,slider)
 pad=box(f'Jaw_{i}_Soft_Pad',(.039,0,.014),(.003,.010,.002),soft,slider,.00015)
 cyl(f'Jaw_{i}_Cam_Follower_Pin',(R0,0,.0085),.00125,.009,silver,slider)
 cyl(f'Jaw_{i}_Follower_Cap',(R0,0,.0135),.0025,.0015,orange,slider,n=32)
 for yy in [-.0038,.0038]:cyl(f'Guide_{i}_Bolt_{yy}',(.064,yy,.0115),.0015,.001,silver,axis,n=6)
 label(str(i),(.057,-.009,.0072),.003,camroot,angle=angle)
# Underside support is a removable three-spoke insert, not a heavy full base plate.
for degree in [90,210,330]:
 axis=empty('Support_Axis_'+str(degree),root);axis.rotation_euler[2]=math.radians(degree)
 box('Support_Spoke_'+str(degree),(.018,0,.0015),(.036,.006,.003),base_mat,axis)
cyl('Support_Stem',(0,0,.0055),.008,.008,silver)
cyl('Back_Support_Disc',(0,0,.01025),.033,.0015,rubber)
# One handle is fixed to the cam ring and rotates all three jaws.
box('Single_Handle_Arm',(.069,0,.0055),(.025,.009,.003),silver,camroot,.001)
box('Single_Pull_Handle',(.083,0,.006),(.017,.019,.005),mint,camroot,.003)
label('PULL',(.076,-.003,.0086),.003,camroot)
# One illustrative extension spring: fixed lug to rotating lever lug.
A=Vector((.071*math.cos(math.radians(-28)),.071*math.sin(math.radians(-28)),.0055))
anchor=empty('Return_Spring_Fixed_Axis',root);anchor.rotation_euler[2]=math.radians(-28)
box('Return_Spring_Fixed_Lug',(.067,0,.004),(.012,.006,.005),base_mat,anchor)
cyl('Return_Spring_Fixed_Pin',tuple(A),.0015,.005,silver)
cyl('Return_Spring_Moving_Pin',(.073,0,.0055),.0015,.004,silver,camroot)
spring_axis=empty('Return_Spring_Axis',root);spring_axis.location=A
x=f'(.073*cos({THETA}*u)-({A.x}))';y=f'(.073*sin({THETA}*u)-({A.y}))'
drive(spring_axis,'rotation_euler',2,f'atan2({y},{x})')
# Fixed-radius wire, with shape-key length driven by exact endpoint distance.
length0=math.hypot(.073-A.x,-A.y);length1=math.hypot(.073*math.cos(THETA)-A.x,.073*math.sin(THETA)-A.y)
v=[];f=[];n=240;kmax=8
for j in range(n+1):
 t=j/n;ang=t*12*2*math.pi
 for k in range(kmax):
  a=k/kmax*2*math.pi;v.append((length0*t+.0003*math.cos(a),(.0018+.0003*math.sin(a))*math.cos(ang),(.0018+.0003*math.sin(a))*math.sin(ang)))
for j in range(n):
 for k in range(kmax):a=j*kmax+k;b=j*kmax+(k+1)%kmax;f.append((a,b,b+kmax,a+kmax))
f+=[tuple(reversed(range(kmax))),tuple(n*kmax+k for k in range(kmax))]
spring=mesh('Single_Return_Spring_VISUAL',v,f,silver,spring_axis,0);spring.shape_key_add(name='Closed');key=spring.shape_key_add(name='Extended')
for j in range(n+1):
 for k in range(kmax):key.data[j*kmax+k].co.x+=(length1-length0)*j/n
drive(key,'value',None,f'(sqrt({x}**2+{y}**2)-{length0})/{length1-length0}')
spring['limitation']='Visual return concept only. Force, preload, fatigue and retention unvalidated.'
# Mechanical travel markers / stops: position 0 and 22 degrees are software limits in this concept.
label('V2 / SINGLE CONTROL',(-.033,-.058,.0032),.0025)
# Reuse measured reference, physically facing upward.
before=set(scene.objects);source=R/'assets/dalgona/intact/umbrella_1/model.glb';bpy.ops.import_scene.gltf(filepath=str(source));new=[o for o in scene.objects if o not in before]
for o in new:put(o,ref)
candy=next(o for o in new if o.type=='MESH');candy.name='V02_REFERENCE_Dalgona_Umbrella_UP'
bpy.context.view_layer.update();mw=candy.matrix_world.copy();candy.parent=None;candy.data.transform(mw);candy.matrix_world=Matrix.Identity(4)
candy.data.transform(Vector((0,-1,0)).rotation_difference(Vector((0,0,1))).to_matrix().to_4x4());candy.data.update()
lo=Vector([min(v.co[i] for v in candy.data.vertices) for i in range(3)]);hi=Vector([max(v.co[i] for v in candy.data.vertices) for i in range(3)])
candy.location=-(lo+hi)/2;candy.location.z+=.014;candy['orientation']='Umbrella front +Z; backside supported'
for o in list(ref.objects):
 if o.type=='EMPTY' and not o.children:bpy.data.objects.remove(o,do_unlink=True)
for image in bpy.data.images:
 if image.filepath and not image.packed_file:
  try:image.pack()
  except RuntimeError:pass
for frame,value in [(1,0.),(45,1.),(90,1.),(135,0.),(165,0.)]:root['open_fraction']=value;root.keyframe_insert(data_path='["open_fraction"]',frame=frame)
scene.frame_end=165;scene.frame_set(1)
for f,s in [(1,'CLOSED'),(45,'OPEN'),(90,'RELEASE'),(135,'CLOSED')]:scene.timeline_markers.new(s,frame=f)
# Lighting and camera: no ground plane, so underside views are unobstructed.
world=bpy.data.worlds.new('V02_Studio_World');world.use_nodes=True;scene.world=world
bg=next(n for n in world.node_tree.nodes if n.type=='BACKGROUND');bg.inputs[0].default_value=(.32,.38,.44,1);bg.inputs[1].default_value=.4
for name,pos,power,size in [('Key',(.08,-.12,.22),1.4,.17),('Fill',(-.18,-.03,.12),.9,.16),('Rim',(.08,.18,.16),1.6,.14),('Under',(-.04,.02,-.18),.7,.14)]:
 data=bpy.data.lights.new('V02_'+name,next(e.identifier for e in bpy.types.Light.bl_rna.properties['type'].enum_items if e.identifier=='AREA'));data.energy=power;data.size=size
 ob=bpy.data.objects.new('V02_'+name,data);studio.objects.link(ob);ob.location=pos;ob.rotation_euler=(Vector((0,0,.008))-ob.location).to_track_quat('-Z','Y').to_euler()
cd=bpy.data.cameras.new('V02_Review_Camera');camera=bpy.data.objects.new('V02_Review_Camera',cd);studio.objects.link(camera);scene.camera=camera
cd.type=next(e.identifier for e in cd.bl_rna.properties['type'].enum_items if e.identifier=='ORTHO');cd.ortho_scale=.21;cd.clip_start=.0005
camera.location=(.16,-.22,.24);camera.rotation_euler=(Vector((.005,0,.007))-camera.location).to_track_quat('-Z','Y').to_euler()
scene.render.resolution_x=1200;scene.render.resolution_y=1000;scene.render.resolution_percentage=100
scene.render.film_transparent=True
scene.render.image_settings.file_format=next(e.identifier for e in scene.render.image_settings.bl_rna.properties['file_format'].enum_items if e.identifier=='PNG')
scene.render.filepath=str(LOG/'perspective.png')
for ob in scene.objects:ob.select_set(False)
root.select_set(True);bpy.context.view_layer.objects.active=root
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   area.spaces.active.clip_start=.0005;area.spaces.active.region_3d.view_location=(0,0,.007);area.spaces.active.region_3d.view_distance=.25;area.spaces.active.region_3d.view_rotation=camera.rotation_euler.to_quaternion()
bpy.data.libraries.write(str(OUT/'three_point_fixture.blend'),{scene},fake_user=True,compress=True)
for ob in scene.objects:ob.select_set(ob.name in asset.objects)
bpy.ops.wm.usd_export(filepath=str(OUT/'three_point_fixture.usdc'),selected_objects_only=True,export_animation=False,export_materials=True,export_cameras=False,export_lights=False,root_prim_path='/FixtureV2')
for ob in scene.objects:ob.select_set(False)
root.select_set(True);bpy.context.view_layer.objects.active=root
meta={'version':'v02','status':'kinematic concept','units':'m','origin':'fixed base bottom centre','up_axis':'Z','base_outer_diameter_mm':132,'base_thickness_mm':3,'cam_ring_outer_diameter_mm':124,'cam_angle_deg':22,'jaw_stroke_mm':6,'jaw_angles_deg':[90,210,330],'reference_candy_diameter_mm':75,'candy_center_z_mm':14,'support_top_z_mm':11,'candy_top_z_mm':17,'single_control':'V02_Fixture_Root.open_fraction','closed_frame':1,'open_frame':45,'cam_slot_formula':'r=0.046+0.006*u; phi=jaw_angle-radians(22)*u; ring rotation=radians(22)*u','limitations':['Design dimensions are assumptions except existing candy dimensions.','Coupled animation and geometric cam relation; no force/contact simulation.','Spring stiffness, preload, pin retention and physical stop details require engineering.','USD contains static fixture geometry/materials only, without reference candy or PhysX configuration.','Reference umbrella groove is texture, not validated geometric groove depth.']}
(OUT/'asset_info.json').write_text(json.dumps(meta,indent=2));print(json.dumps({'scene':scene.name,'asset':str(OUT),'objects':len(asset.objects)}))
