"""Official D405 mesh asset and two-bolt wrist mount; run build_asset.py --asset d405.

Preserves source scenes and IK animation; generates new mounted scene files.
All physical settings and file paths are in config/cameras/d405.json.
"""
import bpy, json, math, hashlib
from pathlib import Path
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parents[2]
C=json.loads((ROOT/'config/cameras/d405.json').read_text())

def mat(name,rgb,metal=0,rough=.35):
 m=bpy.data.materials.new(name);m.diffuse_color=(*rgb,1);m.use_nodes=True
 n=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
 n.inputs['Base Color'].default_value=(*rgb,1);n.inputs['Metallic'].default_value=metal;n.inputs['Roughness'].default_value=rough
 return m

def collect(name,scene):
 c=bpy.data.collections.new(name);scene.collection.children.link(c);return c

def finish(o,name,col,parent=None,material=None):
 o.name=name
 for c in list(o.users_collection):c.objects.unlink(o)
 col.objects.link(o);o.parent=parent
 if material:o.data.materials.append(material)
 return o

def empty(name,col,parent=None,loc=(0,0,0)):
 o=bpy.data.objects.new(name,None);col.objects.link(o);o.parent=parent;o.location=loc;o.empty_display_size=.005
 return o

def box(name,loc,dims,col,parent,material,bevel=.0004):
 bpy.ops.mesh.primitive_cube_add(size=1)
 o=bpy.context.object;o.dimensions=dims;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 finish(o,name,col,parent,material);o.location=loc
 if bevel:
  b=o.modifiers.new('Machined edges','BEVEL');b.width=bevel;b.segments=3
  o.modifiers.new('Normals','WEIGHTED_NORMAL')
 return o

def cyl(name,loc,r,d,col,parent,material,rot=(0,0,0),n=48):
 bpy.ops.mesh.primitive_cylinder_add(vertices=n,radius=r,depth=d)
 o=finish(bpy.context.object,name,col,parent,material);o.location=loc;o.rotation_euler=rot
 return o

def bore(obj,loc,r,d,col,parent,rot=(0,0,0)):
 cutter=cyl('temporary bore',loc,r,d,col,parent,None,rot)
 bpy.context.view_layer.update();mod=obj.modifiers.new('Clearance bore','BOOLEAN');mod.operation='DIFFERENCE';mod.object=cutter
 bpy.context.view_layer.objects.active=obj
 while obj.modifiers.find(mod.name)>0:bpy.ops.object.modifier_move_up(modifier=mod.name)
 bpy.ops.object.modifier_apply(modifier=mod.name);bpy.data.objects.remove(cutter,do_unlink=True)

def camera(name,loc,target,scene,col,lens=48):
 d=bpy.data.cameras.new(name);d.lens=lens;d.clip_start=.0001
 o=bpy.data.objects.new(name,d);col.objects.link(o);o.location=loc
 o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
 return o

def viewport(scene,target,distance):
 bpy.context.window.scene=scene
 for screen in bpy.data.screens:
  for a in screen.areas:
   if a.type=='VIEW_3D':
    sp=a.spaces.active;sp.use_local_camera=False;sp.region_3d.view_perspective='PERSP'
    sp.region_3d.view_location=target;sp.region_3d.view_distance=distance
    sp.region_3d.view_rotation=Vector((1,-1,1)).to_track_quat('Z','Y')
    sp.clip_start=.0001;sp.overlay.show_extras=False;sp.shading.type='MATERIAL'
 scene.frame_set(1)

def save(path):
 for im in bpy.data.images:
  if im.source=='FILE' and im.filepath and not im.packed_file:im.pack()
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(path))

def build_camera():
 bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.name='D405_Asset'
 asset=collect('D405_ASSET',s);opt=collect('D405_OPTICS',s);pres=collect('D405_PRESENTATION',s)
 silver=mat('D405 satin aluminum',(.52,.57,.61),.8);black=mat('D405 optical glass',(.006,.013,.022),.35,.14)
 root=empty('D405_Root',asset);root['frame']='Front face midpoint; +X image right, +Y image up, optical forward -Z; metres'
 bpy.ops.wm.stl_import(filepath=str(ROOT/C['mesh']))
 body=bpy.context.object;finish(body,'D405_Official_Housing',asset,root,silver)
 # Official ROS STL is mm, with optical front +Z at z=0; rotate to Blender cameras facing -Z.
 body.scale=(.001,)*3;body.rotation_euler=(0,math.pi,0)
 bpy.context.view_layer.objects.active=body;bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
 body['source']='Official realsense-ros d405.stl, original geometry retained'
 for p in body.data.polygons:p.use_smooth=True
 body.data.set_sharp_from_angle(angle=math.radians(35))
 body.modifiers.new('Normals','WEIGHTED_NORMAL').keep_sharp=True
 for x,side in [(-.009,'Left'),(.009,'Right')]:
  cyl('D405_Lens_'+side,(x,0,-.0001),.00365,.0002,asset,root,black)
  d=bpy.data.cameras.new('D405_'+side);d.sensor_width=36;d.sensor_fit='HORIZONTAL'
  d.lens=36/(2*math.tan(math.radians(84)/2));d.clip_start=.005;d.clip_end=10
  cam=bpy.data.objects.new('D405_'+side,d);opt.objects.link(cam);cam.parent=root;cam.location=(x,0,C['optical_z_from_front_m']);cam['stereo_side']=side
 for i,x in enumerate([-.01,.01]):
  o=empty('D405_M3_Rear_'+str(i+1),asset,root,(x,0,.023));o['thread']='M3 x 0.5';o['max_insert_m']=.004
 empty('D405_USB_MicroB',asset,root,(C['usb_side_x_m'],0,C['usb_z_from_front_m']))
 # Labels on the rear do not cover the two attachment bores.
 d=bpy.data.curves.new('D405_Label','FONT');d.body='RealSense\nD405';d.size=.004;d.align_x='CENTER';d.align_y='CENTER'
 o=bpy.data.objects.new('D405_Rear_Label',d);asset.objects.link(o);o.parent=root;o.location=(0,.010,.02305);d.materials.append(black)
 s.render.resolution_x=1280;s.render.resolution_y=720;s.render.resolution_percentage=100
 s.render.pixel_aspect_x=1;s.render.pixel_aspect_y=math.tan(math.radians(58)/2)/math.tan(math.radians(84)/2)*1280/720
 s.camera=camera('D405_Review',(.085,-.10,.085),(0,0,.0115),s,pres)
 camera('D405_Front_View',(0,0,-.11),(0,0,0),s,pres)
 camera('D405_Rear_View',(0,0,.15),(0,0,.023),s,pres)
 viewport(s,(0,0,.0115),.16);save(ROOT/C['camera_file'])
 return {'mesh_bounds_m':[list(body.dimensions)],'rear_spacing_m':.020,'front_face_z_m':0,'rear_face_z_m':.023}

def add_mount(s,prefix):
 axis=s.objects[prefix+'_D405_Envelope_Axis'];tool=s.objects[prefix+'_Tool_Root'];group=s.objects[prefix+'_05_Camera_Mount']
 # Retain the existing camera objects and all robot animation, replace proxy solids only.
 cameras=[s.objects['D405_Left'],s.objects['D405_Right']]
 original={o.name:o.matrix_world.copy() for o in cameras}
 for o in list(axis.children):
  if o.type in {'MESH','FONT'}:bpy.data.objects.remove(o,do_unlink=True)
 for suffix in ['D405_Bracket_Arm','D405_Bracket_Tab']:
  o=s.objects.get(prefix+'_'+suffix)
  if o:bpy.data.objects.remove(o,do_unlink=True)
 with bpy.data.libraries.load(str(ROOT/C['camera_file']),link=False) as (a,b):b.collections=['D405_ASSET']
 asset=b.collections[0];s.collection.children.link(asset)
 root=next(o for o in asset.objects if o.name.startswith('D405_Root'))
 root.parent=axis;root.location=(0,0,C['front_z_in_existing_axis_m'])
 bpy.context.view_layer.update()
 for cam in cameras:
  world=original[cam.name];cam.parent=root;cam.matrix_world=world;cam.hide_set(False)
  # Pinhole is inside the peripheral shell; clip only the camera's own optical cover.
  cam.data.clip_start=.005
 mount=collect(prefix+'_D405_MOUNT',s);silver=mat(prefix+' bracket aluminum',(.34,.41,.46),.8)
 black=mat(prefix+' fasteners',(.025,.035,.045),.7);blue=mat(prefix+' USB cable',(.025,.23,.32),.1)
 ax=axis.location.x;front=axis.location.z+C['front_z_in_existing_axis_m'];rear=front+C['body_m'][2]
 thick=C['mount_plate_m'][2];plate=box(prefix+'_Rear_M3_Plate',(ax,0,rear+thick/2),C['mount_plate_m'],mount,tool,silver)
 for i,x in enumerate([ax-.01,ax+.01]):
  bore(plate,(x,0,rear+thick/2),C['clearance_hole_radius_m'],thick+.004,mount,tool)
  cyl(prefix+'_Camera_M3x6_Shank_'+str(i),(x,0,rear+thick-C['camera_screw_length_m']/2),.0015,C['camera_screw_length_m'],mount,tool,black)
  head=cyl(prefix+'_Camera_M3x6_Head_'+str(i),(x,0,rear+thick+.0015),.00275,.003,mount,tool,black)
  bore(head,(x,0,rear+thick+.0025),.00125,.002,mount,tool)
 # Two spaced ribs connect the rear plate to a side foot on the fixed upper crosshead.
 z=rear+thick+C['beam_depth_m']/2
 for sign in [-1,1]:
  box(prefix+'_Bridge_Rib_'+str(sign),((.03+ax)/2,sign*C['beam_y_m'],z),(ax-.03,C['beam_width_m'],C['beam_depth_m']),mount,tool,silver)
 foot=box(prefix+'_Fixed_Frame_Foot',(.028,0,-.036),(.004,.034,.015),mount,tool,silver)
 for sign in [-1,1]:
  bore(foot,(.028,sign*.01,-.035),C['clearance_hole_radius_m'],.006,mount,tool,(0,math.pi/2,0))
  crosshead=s.objects[prefix+'_Upper_Crosshead']
  # The proposed matching tool-side pilot bore is explicitly a design change.
  # Its parent's local coordinates match the tool frame in these assemblies.
  bore(crosshead,(.025,sign*.01,-.035),.00125,.006,mount,crosshead.parent,(0,math.pi/2,0))
  cyl(prefix+'_Tool_Fastener_Concept_'+str(sign),(.026,sign*.01,-.035),.0015,.008,mount,tool,black,(0,math.pi/2,0))
  cyl(prefix+'_Tool_Fastener_Head_'+str(sign),(.031,sign*.01,-.035),.00275,.002,mount,tool,black,(0,math.pi/2,0))
 foot['status']='Requires matching tapped tool-frame holes; illustrative tool-side interface'
 if C.get('include_cable', False):
  # Side Micro-B port and plug project away from the needle, leaving rear screws accessible.
  px=ax+C['usb_side_x_m'];pz=front+C['usb_z_from_front_m']
  box(prefix+'_MicroB_Plug_Metal',(px+.002,0,pz),(.006,.013,.0045),mount,tool,silver,.0005)
  box(prefix+'_MicroB_Plug_Boot',(px+.014,0,pz),(.022,.017,.009),mount,tool,blue,.002)
  box(prefix+'_USB_Strain_Boot',(px+.029,0,pz),(.008,.007,.006),mount,tool,blue,.001)
  curve=bpy.data.curves.new(prefix+'_USB_Cable','CURVE');curve.dimensions='3D';curve.bevel_depth=C['cable_radius_m'];curve.bevel_resolution=4
  spline=curve.splines.new('BEZIER');pts=C['cable_points_tool_m'];spline.bezier_points.add(len(pts)-1)
  for b,p in zip(spline.bezier_points,pts):b.co=p;b.handle_left_type='AUTO';b.handle_right_type='AUTO'
  wire=bpy.data.objects.new(prefix+'_USB_Service_Loop',curve);mount.objects.link(wire);wire.parent=tool;curve.materials.append(blue)
  wire['status']='Illustrative service loop to wrist; not simulated flex cable; onward arm routing pending'
  saddle=box(prefix+'_Cable_Strain_Relief',(.034,-.032,-.025),(.012,.008,.008),mount,tool,black,.001)
  box(prefix+'_Cable_Anchor_Support',(.028,-.025,-.027),(.010,.014,.006),mount,tool,silver)
 bpy.context.view_layer.update()
 # Confirm no optical transform changed and both rear mounting axes match the bolts.
 error=max((c.matrix_world.translation-original[c.name].translation).length for c in cameras)
 assert error<1e-6,error
 assert C['camera_screw_length_m']-thick<=C['maximum_thread_engagement_m']
 center=tool.matrix_world@Vector((ax,0,front+.012))
 for name,offset in [('Mount_Rear_View',(.13,-.13,.14)),('Mount_Front_View',(.12,-.14,-.13)),('Mount_Side_View',(.18,-.12,.04))]:
  local=Vector((ax,0,front+.012))+Vector(offset)
  camera(name,tool.matrix_world@local,center,s,mount,52)
 return {'optical_translation_change_m':error,'camera_thread_engagement_m':C['camera_screw_length_m']-thick,'rear_plate_contact_z_tool_m':rear,'camera_root':root.name}

def audit(s,prefix):
 if prefix!='NCELL':return {}
 results=[]
 candy=next(o for o in s.objects if o.name.startswith('V02_REFERENCE_Dalgona'))
 for frame in [1,24,168,192]:
  s.frame_set(frame);bpy.context.view_layer.update();graph=bpy.context.evaluated_depsgraph_get()
  # Sample the actual top surface via downward rays, then test both camera rays.
  mid=candy.matrix_world.translation
  points=[]
  for i in range(-8,9):
   for j in range(-8,9):
    dx=i*.004;dy=j*.004
    if dx*dx+dy*dy>.033**2:continue
    start=Vector((mid.x+dx,mid.y+dy,mid.z+.1))
    hit,loc,_,_,obj,_=s.ray_cast(graph,start,Vector((0,0,-1)),distance=.2)
    if hit and obj.original==candy:points.append(loc)
  assert len(points)>150,len(points)
  for name in ['D405_Left','D405_Right']:
   cam=s.objects[name];origin=cam.matrix_world.translation;bad=[]
   for p in points:
    uv=world_to_camera_view(s,cam,p);ray=p-origin
    direction=ray.normalized();forward=cam.matrix_world.to_quaternion()@Vector((0,0,-1))
    offset=cam.data.clip_start/direction.dot(forward)
    hit,_,_,_,obj,_=s.ray_cast(graph,origin+direction*offset,direction,distance=ray.length-offset+.0002)
    if not (0<=uv.x<=1 and 0<=uv.y<=1 and uv.z>0 and hit and obj.original==candy):bad.append(obj.name if hit else 'miss')
   assert not bad,(frame,name,bad[:5])
   results.append({'frame':frame,'camera':name,'visible_samples':len(points),'blocked':len(bad)})
 s.frame_set(1)
 return {'visibility':results}

def main():
 targets=[ROOT/C['camera_file']]+[ROOT/a['output'] for a in C['assemblies']]
 for p in targets:
  if p.exists():raise FileExistsError(f'Refusing overwrite: {p}')
 hashes={a['source']:hashlib.sha256((ROOT/a['source']).read_bytes()).hexdigest() for a in C['assemblies']}
 report={'camera':build_camera(),'assemblies':[]}
 for a in C['assemblies']:
  bpy.ops.wm.open_mainfile(filepath=str(ROOT/a['source']));s=bpy.data.scenes[a['scene']];bpy.context.window.scene=s;s.frame_set(1);bpy.context.view_layer.update()
  r=add_mount(s,a['prefix']);r.update(audit(s,a['prefix']));r['file']=a['output']
  for saved_scene in bpy.data.scenes:
   saved_scene.render.filepath=str(ROOT/C['assembly_output_dir'])+'/'
  if a['prefix']=='NE01':viewport(s,(.06,0,-.08),.4)
  # Preserve synchronized stereo layout in the workcell; optics remain identical.
  save(ROOT/a['output']);report['assemblies'].append(r)
 for path,h in hashes.items():assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==h
 report['source_hashes']=hashes;report['full_collision_or_force_validation']=False
 p=ROOT/C['validation_file'];p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(report,indent=2))
 info={k:C[k] for k in ['include_cable','body_m','rear_hole_spacing_m','rear_thread','maximum_thread_engagement_m','baseline_m','optical_z_from_front_m','datasheet','assumptions']}
 info['mesh_sha256']=hashlib.sha256((ROOT/C['mesh']).read_bytes()).hexdigest();info['origin']='Front face midpoint, optical forward -Z, rear +Z';info['configuration']='config/cameras/d405.json'
 (ROOT/C['asset_dir']/'asset_info.json').write_text(json.dumps(info,indent=2))
 print('D405_BUILD_OK',json.dumps(report))
if __name__=='__main__':main()
