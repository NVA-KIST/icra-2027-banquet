"""Blender: concept fixture for the existing 75 mm dalgona; preserves other scenes.
Execute inside Blender. Design dimensions are assumptions, not fabrication approval.
"""
import bpy, math, json
from pathlib import Path
from mathutils import Vector, Matrix

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'assets/tools/fixtures/three_point_fixture_v01'
PREVIEW=ROOT/'outputs/tools/fixture_v01'
CFG=ROOT/'config/tools/fixtures/three_point_fixture_v01.json'
P=json.loads(CFG.read_text())
OUT.mkdir(parents=True,exist_ok=True);PREVIEW.mkdir(parents=True,exist_ok=True)
if (OUT/'three_point_fixture.blend').exists():raise RuntimeError('Version already exists; use a new version before rebuilding.')
scene=bpy.data.scenes.new('Fixture_V01_Review')
bpy.context.window.scene=scene
scene.unit_settings.system=next(e.identifier for e in scene.unit_settings.bl_rna.properties['system'].enum_items if e.identifier=='METRIC')
scene.unit_settings.scale_length=1

def collection(name):
 c=bpy.data.collections.new(name);scene.collection.children.link(c);return c
fixture=collection('01_FIXTURE_ASSET');reference=collection('02_REFERENCE_DALGONA');stage=collection('03_PRESENTATION')

def put(o,c,parent=None):
 for co in list(o.users_collection):co.objects.unlink(o)
 c.objects.link(o)
 if parent:o.parent=parent
 return o

def empty(name,parent=None):
 o=bpy.data.objects.new(name,None);fixture.objects.link(o)
 if parent:o.parent=parent
 o.empty_display_size=.006
 return o
root=empty('Fixture_Root')
root['jaw_open_mm']=0.0
root.id_properties_ui('jaw_open_mm').update(min=0,max=6,description='Visual radial release travel. 0 = closed; 6 = open. No force simulation.')
root['design_status']='CONCEPT; dimensions except reference candy are assumptions'
root['origin']='Base plate bottom centre; metres; Z up'
root['candy_diameter_mm']=P['reference_dalgona']['diameter_mm']
root['spring_stiffness']='UNSPECIFIED - visual representation only'

def mat(name,color,metal=0,rough=.4):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
 node=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
 node.inputs['Base Color'].default_value=(*color,1);node.inputs['Metallic'].default_value=metal;node.inputs['Roughness'].default_value=rough
 return m
black=mat('Graphite anodized concept',(.055,.072,.085),.75,.3)
silver=mat('Brushed metal concept',(.40,.48,.54),.8,.28)
dark=mat('Guide channel',(.018,.025,.031),.5,.38)
teal=mat('Compliant pad concept',(.035,.43,.36),0,.65)
orange=mat('Adjustment orange',(.95,.24,.045),.4,.34)
mint=mat('Handle mint',(.184475,.686685,.533276),.2,.38)  # sRGB #77D8C1
white=mat('Markings',(.68,.77,.80),.1,.48)
rubber=mat('Support pad concept',(.045,.065,.065),0,.8)

def finish(o,name,material,c=fixture,parent=root,bevel=0):
 o.name=name;put(o,c,parent)
 if material:o.data.materials.append(material)
 if bevel:
  mod=o.modifiers.new('Edge radii',next(x.identifier for x in bpy.types.Modifier.bl_rna.properties['type'].enum_items if x.identifier=='BEVEL'))
  mod.width=bevel;mod.segments=3
  for poly in o.data.polygons:poly.use_smooth=True
  n=o.modifiers.new('Face normals',next(x.identifier for x in bpy.types.Modifier.bl_rna.properties['type'].enum_items if x.identifier=='WEIGHTED_NORMAL'))
 return o

def box(name,loc,size,material,parent=root,bevel=.0005,c=fixture):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.dimensions=size
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 return finish(o,name,material,c,parent,bevel)

def cyl(name,loc,radius,depth,material,parent=root,axis='Z',vertices=64,c=fixture):
 bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=radius,depth=depth,location=loc)
 o=bpy.context.object
 if axis=='X':o.rotation_euler[1]=math.pi/2
 if axis=='Y':o.rotation_euler[0]=math.pi/2
 return finish(o,name,material,c,parent,.00015)

def label(name,text,loc,size,material=white,parent=root,c=fixture):
 curve=bpy.data.curves.new(name,'FONT');curve.body=text;curve.size=size;curve.extrude=.000015
 o=bpy.data.objects.new(name,curve);c.objects.link(o);o.location=loc
 if parent:o.parent=parent
 curve.materials.append(material);return o

base_size=P['fixture_assumptions_mm']['base_width']/1000
base=box('Base_Plate',(0,0,.004),(base_size,base_size,.008),black,bevel=.003)
# Real through-holes; boolean modifiers retained for editable construction.
for x in [-.066,.066]:
 for y in [-.066,.066]:
  bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=.0033,depth=.02,location=(x,y,.004));cut=bpy.context.object
  mod=base.modifiers.new('Mounting hole',next(e.identifier for e in bpy.types.Modifier.bl_rna.properties['type'].enum_items if e.identifier=='BOOLEAN'))
  mod.operation=next(e.identifier for e in mod.bl_rna.properties['operation'].enum_items if e.identifier=='DIFFERENCE');mod.object=cut
  bpy.context.view_layer.objects.active=base;bpy.ops.object.modifier_apply(modifier=mod.name);bpy.data.objects.remove(cut,do_unlink=True)
# Four feet define underside and lift nothing: origin remains bottom of the base.
# Support footprint lies within the flat underside of the existing candy.
cyl('Support_Pedestal',(0,0,.012),.0325,.008,silver)
cyl('Support_Soft_Disc',(0,0,.0165),.033,.001,rubber)
label('Base_title','DALGONA / 03',(-.059,-.065,.00815),.005)
label('Base_subtitle','3-POINT FIXTURE   /   V01',(-.059,-.073,.00815),.00225)

# Parent-space x points radially out from the candy centre.
def driver(owner,prop,index,expr):
 curve=owner.driver_add(prop,index) if index is not None else owner.driver_add(prop)
 drv=curve.driver;drv.expression=expr;v=drv.variables.new();v.name='travel';v.targets[0].id=root;v.targets[0].data_path='["jaw_open_mm"]'

for i,deg in enumerate(P['fixture_assumptions_mm']['jaw_angles_deg'],1):
 axis=empty(f'Jaw_{i:02d}_RadialAxis',root);axis.rotation_euler[2]=math.radians(deg)
 box(f'Guide_{i:02d}_Channel',(.055,0,.0085),(.037,.018,.001),dark,axis,.0008)
 for side in [-1,1]:
  box(f'Guide_{i:02d}_Rail_{side}',(.055,side*.0068,.0105),(.033,.0025,.004),silver,axis,.00045)
 stop=box(f'Jaw_{i:02d}_Fixed_Stop',(.071,0,.014),(.006,.018,.012),black,axis,.0006)
 slider=empty(f'Jaw_{i:02d}_Slider',axis)
 driver(slider,'location',0,'travel/1000')
 box(f'Jaw_{i:02d}_Carriage',(.047,0,.012),(.019,.010,.005),silver,slider,.0006)
 box(f'Jaw_{i:02d}_Pad_Holder',(.0415,0,.018),(.007,.012,.012),black,slider,.0006)
 pad=box(f'Jaw_{i:02d}_Soft_Contact_Pad',(.039,0,.020),(.003,.010,.002),teal,slider,.00015)
 pad['contact_face_radius_m']=.0375;pad['material_status']='soft pad assumption; mechanical properties unspecified'
 # Visual guide rod passes through the fixed stop, separate from the sliding jaw.
 cyl(f'Jaw_{i:02d}_Guide_Rod',(.061,0,.017),.0012,.027,silver,axis,'X')
 cyl(f'Jaw_{i:02d}_Thumb_Knob',(.0775,0,.017),.0048,.005,mint,axis,'X',48)
 # Spring mesh has a shape key that shortens its inner end as the slider opens.
 n=216;cross=8;turns=6;coil=.0026;wire=.00035;verts=[];faces=[]
 for j in range(n+1):
  t=j/n;theta=t*turns*2*math.pi
  for k in range(cross):
   a=k/cross*2*math.pi
   verts.append((.057+.011*t+wire*math.cos(a), (coil+wire*math.sin(a))*math.cos(theta),.017+(coil+wire*math.sin(a))*math.sin(theta)))
 for j in range(n):
  for k in range(cross):
   a=j*cross+k;b=j*cross+(k+1)%cross;faces.append((a,b,b+cross,a+cross))
 faces.append(tuple(reversed(range(cross))));faces.append(tuple(n*cross+k for k in range(cross)))
 mesh=bpy.data.meshes.new(f'Jaw_{i:02d}_SpringMesh');mesh.from_pydata(verts,[],faces);mesh.update()
 spring=bpy.data.objects.new(f'Jaw_{i:02d}_Spring_VISUAL',mesh);fixture.objects.link(spring);spring.parent=axis;mesh.materials.append(silver)
 for poly in mesh.polygons:poly.use_smooth=True
 spring.shape_key_add(name='Closed');opened=spring.shape_key_add(name='Released')
 for j in range(n+1):
  for k in range(cross):opened.data[j*cross+k].co.x += .006*(1-j/n)
 driver(opened,'value',None,'travel/6')
 spring['mechanics']='Illustration only; stiffness/preload/material not defined'
 for yy in [-.005,.005]:
  cyl(f'Jaw_{i:02d}_Stop_Bolt_{yy}',(.071,yy,.0205),.0016,.001,silver,axis,vertices=6)
 label(f'Jaw_{i:02d}_Index',f'{i:02d}',(.060,-.012,.0087),.0034,orange,axis)
 # Graduation marks communicate the adjustable 6 mm travel.
 for tick in range(7):
  box(f'Jaw_{i:02d}_Scale_{tick}',(.044+tick*.002,-.011,.00865),(.00025,.002 if tick%3==0 else .001,.0001),white,axis,0)

# Import a copy of the established asset; never alter source blend or textures.
source=ROOT/P['reference_dalgona']['asset_glb']
before=set(scene.objects)
bpy.ops.import_scene.gltf(filepath=str(source))
new=[o for o in scene.objects if o not in before]
for o in new:put(o,reference)
meshes=[o for o in new if o.type=='MESH']
assert len(meshes)==1, 'Expected one reference candy mesh'
candy=meshes[0];candy.name='REFERENCE_Dalgona_75mm'
bpy.context.view_layer.update()
# Bake the imported world transform directly; avoid stale object dimensions.
world_matrix=candy.matrix_world.copy()
candy.parent=None
candy.data.transform(world_matrix)
candy.matrix_world=Matrix.Identity(4)
# This source GLB presents its umbrella front toward world -Y.
normal=Vector(P['reference_dalgona']['front_normal_in_imported_world'])
candy.data.transform(normal.rotation_difference(Vector((0,0,1))).to_matrix().to_4x4())
candy.data.update()
lo=Vector([min(v.co[i] for v in candy.data.vertices) for i in range(3)])
hi=Vector([max(v.co[i] for v in candy.data.vertices) for i in range(3)])
candy.location=-(lo+hi)/2
candy.location.z+=P['fixture_assumptions_mm']['candy_center_height']/1000
candy['orientation']='Umbrella front faces +Z; back rests on support'
for ob in list(reference.objects):
 if ob.type=='EMPTY' and not ob.children:bpy.data.objects.remove(ob,do_unlink=True)
candy['source_asset']=str(source.relative_to(ROOT));candy['role']='reference only; excluded from standalone fixture USD'
for im in bpy.data.images:
 if im.filepath and not im.packed_file:
  try:im.pack()
  except RuntimeError:pass

# Inspectable coordinate references.
work=empty('Work_Surface_Frame',root);work.location=(0,0,.023)
work['description']='Nominal top-centre surface of 6mm candy at z=23mm'
# Release animation is demonstrative kinematics; no physics claims.
for frame,value in [(1,6.0),(45,0.0),(100,0.0),(145,6.0)]:
 root['jaw_open_mm']=value;root.keyframe_insert(data_path='["jaw_open_mm"]',frame=frame)
scene.frame_end=145;scene.frame_set(70)
for frame,name in [(1,'OPEN'),(45,'CLOSED'),(100,'RELEASE'),(145,'OPEN')]:scene.timeline_markers.new(name,frame=frame)

# Presentation objects remain separate from the fixture's export selection.
backdrop=mat('Backdrop',(.28,.32,.35),0,.85)
box('Presentation_Ground',(0,0,-.0015),(.7,.7,.003),backdrop,None,.001,stage)
world=bpy.data.worlds.new('Fixture_Studio');world.use_nodes=True;scene.world=world
bg=next(n for n in world.node_tree.nodes if n.type=='BACKGROUND');bg.inputs[0].default_value=(.3,.35,.42,1);bg.inputs[1].default_value=.35
for name,loc,power,size in [('Key',(.06,-.09,.23),1.17,.18),('Fill',(-.18,-.02,.12),.65,.15),('Rim',(.04,.18,.18),1.3,.12)]:
 ld=bpy.data.lights.new(name,next(e.identifier for e in bpy.types.Light.bl_rna.properties['type'].enum_items if e.identifier=='AREA'));ld.energy=power;ld.shape=next(e.identifier for e in ld.bl_rna.properties['shape'].enum_items if e.identifier=='DISK');ld.size=size
 ob=bpy.data.objects.new(name,ld);stage.objects.link(ob);ob.location=loc;ob.rotation_euler=(Vector((0,0,.01))-ob.location).to_track_quat('-Z','Y').to_euler()
camdata=bpy.data.cameras.new('Fixture_Review_Camera');cam=bpy.data.objects.new('Fixture_Review_Camera',camdata);stage.objects.link(cam)
cam.location=(.19,-.25,.24);cam.rotation_euler=(Vector((0,0,.009))-cam.location).to_track_quat('-Z','Y').to_euler()
camdata.type=next(e.identifier for e in camdata.bl_rna.properties['type'].enum_items if e.identifier=='ORTHO');camdata.ortho_scale=.235;camdata.clip_start=.001;scene.camera=cam
scene.render.resolution_x=1400;scene.render.resolution_y=1100;scene.render.resolution_percentage=100
scene.render.image_settings.file_format=next(e.identifier for e in scene.render.image_settings.bl_rna.properties['file_format'].enum_items if e.identifier=='PNG')
scene.render.filepath=str(PREVIEW/'fixture_perspective.png')
# Use a favourable solid viewport in the live UI; saved camera remains ready for rendering.
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   area.spaces.active.clip_start=.0005
   area.spaces.active.region_3d.view_location=(0,0,.01)
   area.spaces.active.region_3d.view_distance=.28
   area.spaces.active.region_3d.view_rotation=cam.rotation_euler.to_quaternion()
bpy.ops.object.select_all(action=next(e.identifier for e in bpy.ops.object.select_all.get_rna_type().properties['action'].enum_items if e.identifier=='DESELECT'))
root.select_set(True);bpy.context.view_layer.objects.active=root
# Write this scene and its dependencies only, preserving the user's previous live scene.
bpy.data.libraries.write(str(OUT/'three_point_fixture.blend'),{scene},fake_user=True,compress=True)
# Export geometry/materials only; jaws are separate named objects, without physics schemas.
for o in scene.objects:o.select_set(o.name in fixture.objects)
bpy.ops.wm.usd_export(filepath=str(OUT/'three_point_fixture.usdc'),selected_objects_only=True,export_animation=False,export_materials=True,export_lights=False,export_cameras=False,root_prim_path='/Fixture',export_custom_properties=True)
for o in scene.objects:o.select_set(False)
root.select_set(True);bpy.context.view_layer.objects.active=root
metadata={'status':'concept_v01','reference':P['reference_dalgona'],'assumptions':P['fixture_assumptions_mm'],'units':'metres','up_axis':'Z','origin':'base bottom centre','jaw_angles_deg':P['fixture_assumptions_mm']['jaw_angles_deg'],'contact_radius_m':.0375,'support_top_m':.017,'candy_center_m':.020,'nominal_work_surface_m':.023,'frame_closed':70,'frame_open':1,'jaw_open_mm_range':[0,6],'asset_objects':len(fixture.objects),'usd_scope':'Fixture only; reference candy, ground, camera, lights excluded. Static closed pose.','limitations':['Concept dimensions not fabrication drawings.','Spring and soft pad properties not measured; no force/contact/fracture simulation.','USD export has no PhysX collision, rigid-body, joint or controller configuration.','Full bottom support is a design assumption; debris clearance and needle breakthrough need discussion.','75mm reference candy uses photographs for groove detail; groove depth not validated.']}
(OUT/'asset_info.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2))
print(json.dumps({'blend':str(OUT/'three_point_fixture.blend'),'usd':str(OUT/'three_point_fixture.usdc'),'objects':len(fixture.objects),'scene':scene.name},ensure_ascii=False))
