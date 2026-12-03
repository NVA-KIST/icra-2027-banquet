"""Build one robot, a low platform, and a five-face cabinet with right-side buttons."""
import sys, json, math, hashlib
from pathlib import Path
import bpy
from mathutils import Vector, Matrix
sys.path.insert(0, str(Path(__file__).resolve().parent))
# Reuse existing geometry helpers without changing or running the D405 builder.
from build_d405 import mat, collect, empty, box, cyl, camera, viewport, save, audit
ROOT=Path(__file__).resolve().parents[2]
CONFIG=Path(sys.argv[sys.argv.index('--config')+1]) if '--config' in sys.argv else ROOT/'config/booth/robot_station.json'
C=json.loads(CONFIG.read_text())

def apply_edge_material(material):
 rgb=tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in C['edge_color_srgb'])
 material.name='Station neon pink edge';material.diffuse_color=(*rgb,1);material.use_nodes=True
 node=next(n for n in material.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
 node.inputs['Base Color'].default_value=(*rgb,1)
 node.inputs['Emission Color'].default_value=(*rgb,1)
 node.inputs['Emission Strength'].default_value=C['edge_emission_strength']


def label(body, x, y, col, parent, material):
 d=bpy.data.curves.new('Side_Label_'+body,'FONT');d.body=body;d.size=.0055;d.align_x='CENTER';d.align_y='CENTER';d.extrude=.00002
 o=bpy.data.objects.new(d.name,d);col.objects.link(o);o.parent=parent;o.location=(x,y,.005);d.materials.append(material)

def add_zed_backdrop(s):
 cfg=dict(C['backdrop']);lift=C.get('station_lift_m',0)
 cfg['height_m']+=lift;cfg['camera_face_position_m']=[*cfg['camera_face_position_m'][:2],cfg['camera_face_position_m'][2]+lift]
 bpy.context.view_layer.update()
 col=collect('STATION_BACKDROP_ZED',s);root=empty('Backdrop_Root',col)
 frame_mat=mat('Backdrop charcoal frame',(.025,.028,.038),.45,.35)
 wall_mat=mat('Backdrop matte panel',(.023,.017,.031),.02,.65)
 metal=mat('ZED mounting hardware',(.20,.23,.28),.7,.3)
 pink=bpy.data.materials['Station neon pink edge']
 cx=cfg['center_x_m'];y=cfg['rear_y_m'];w=cfg['width_m'];h=cfg['height_m'];t=cfg['panel_thickness_m'];sec=cfg['frame_section_m']
 box('Backdrop_Panel',(cx,y,h/2),(w,t,h),col,root,wall_mat,.003)
 for sign in [-1,1]:
  x=cx+sign*(w/2-sec/2)
  box('Backdrop_Upright_'+str(sign),(x,y,h/2),(sec,sec,h),col,root,frame_mat,.002)
  box('Backdrop_Foot_'+str(sign),(x,y+.035,.015),(.12,.32,.03),col,root,frame_mat,.003)
 for z in [.025,h-.015]:box('Backdrop_Crossbar_'+str(z),(cx,y,z),(w,sec,sec),col,root,frame_mat,.002)
 box('Backdrop_Pink_Header',(cx,y-t/2-.002,h-.045),(w-.07,.003,.004),col,root,pink,.0006)
 fixture=s.objects['V02_Fixture_Root'].matrix_world.translation
 target=fixture+Vector(cfg['target_offset_from_fixture_m']);face=Vector(cfg['camera_face_position_m'])
 rotation=(target-face).to_track_quat('-Z','Y')
 # The pivot is at the mounting cradle: rotating it moves the body and optics together.
 cradle_local=Vector((0,-.020,.022));pivot_pos=face+rotation@cradle_local
 pivot=empty('ZED_Mount_PanTilt',col,root,pivot_pos);pivot.rotation_euler=rotation.to_euler()
 pivot['note']='Adjust rotation for camera tilt/yaw; stereo optics and cradle follow together'
 pivot['aim_target_world']=list(target);pivot['nominal_view_only']=True
 cam_path=ROOT/cfg['camera_asset']
 with bpy.data.libraries.load(str(cam_path),link=False) as (a,b):b.collections=['ZED2I_ASSET']
 model=b.collections[0];col.children.link(model)
 body=next(o for o in model.objects if o.name.startswith('ZED2I_Root'));body.parent=pivot;body.location=-cradle_local;body.rotation_euler=(0,0,0)
 box('ZED_Cradle_Plate',(0,0,0),(.13,.006,.048),col,pivot,metal,.001)
 # Wall plate and short support arm terminate at the pitch pivot.
 wall_anchor=Vector((pivot_pos.x,y-t/2-.006,pivot_pos.z-.025))
 box('ZED_Wall_Plate',wall_anchor,(.125,.008,.125),col,root,metal,.001)
 for dx in [-.045,.045]:
  for dz in [-.043,.043]:cyl('ZED_Wall_Fastener',wall_anchor+Vector((dx,-.007,dz)),.004,.006,col,root,frame_mat,(math.pi/2,0,0),n=6)
 delta=pivot_pos-wall_anchor
 arm=box('ZED_Support_Arm',(wall_anchor+pivot_pos)/2,(.022,.022,delta.length),col,root,metal,.001)
 arm.rotation_euler=delta.to_track_quat('Z','Y').to_euler()
 cyl('ZED_Tilt_Pivot',(0,-.006,0),.010,.15,col,pivot,frame_mat,(0,math.pi/2,0))
 for x in [-.075,.075]:cyl('ZED_Tilt_Lock',(x,-.006,0),.011,.008,col,pivot,metal,(0,math.pi/2,0),n=32)
 cams=[];resx,resy=cfg['resolution']
 for x,side in [(-cfg['baseline_m']/2,'Left'),(cfg['baseline_m']/2,'Right')]:
  d=bpy.data.cameras.new('ZED_'+side);d.type='PERSP';d.sensor_fit='HORIZONTAL';d.sensor_width=36;d.lens=36*cfg['nominal_focal_px']/resx;d.clip_start=.005;d.clip_end=20
  cam=bpy.data.objects.new(d.name,d);col.objects.link(cam);cam.parent=body;cam.location=(x,0,cfg['optical_plane_local_z_m']);cam['intrinsics_status']=cfg['intrinsics_note'];cams.append(cam)
 # Simple look-at target is editable without constraining or changing the source robot.
 aim=empty('ZED_Dalgona_Target',col,root,target);aim.empty_display_type='SPHERE';aim.empty_display_size=.015
 for scene in list(bpy.data.scenes):
  if scene!=s:scene.collection.children.link(col)
 scenes=[]
 for cam,side in zip(cams,['Left','Right']):
  view=s.copy();view.name='ZED_'+side+'_View';view.camera=cam
  view.render.resolution_x=resx;view.render.resolution_y=resy;view.render.resolution_percentage=100;view.render.pixel_aspect_x=view.render.pixel_aspect_y=1
  view.use_fake_user=True;scenes.append(view)
 return {'collection':col,'cameras':cams,'scenes':scenes,'body':body,'target':target,'face_position':face,'config':cfg}


def audit_zed_visibility(state):
 from bpy_extras.object_utils import world_to_camera_view
 s=state['scenes'][0];bpy.context.window.scene=s;s.frame_set(1);bpy.context.view_layer.update()
 candy=next(o for o in s.objects if o.name.startswith('V02_REFERENCE_Dalgona'))
 graph=bpy.context.evaluated_depsgraph_get();evaluated=candy.evaluated_get(graph);inv=candy.matrix_world.inverted();mid=candy.matrix_world.translation
 # Object-local rays find the actual candy surface even where a tool is above it.
 points=[]
 for i in range(-8,9):
  for j in range(-8,9):
   if (i*.004)**2+(j*.004)**2>.033**2:continue
   start=Vector((mid.x+i*.004,mid.y+j*.004,mid.z+.12))
   hit,loc,_,_=evaluated.ray_cast(inv@start,(inv.to_3x3()@Vector((0,0,-1))).normalized())
   if hit:points.append(candy.matrix_world@loc)
 assert len(points)>150
 rows=[]
 for frame in range(1,193):
  s.frame_set(frame);bpy.context.view_layer.update();graph=bpy.context.evaluated_depsgraph_get()
  for cam in state['cameras']:
   origin=cam.matrix_world.translation;forward=cam.matrix_world.to_quaternion()@Vector((0,0,-1));visible=0;blocked={};inside=0
   for point in points:
    uv=world_to_camera_view(s,cam,point)
    if not (0<uv.x<1 and 0<uv.y<1 and uv.z>0):continue
    inside+=1;ray=point-origin;direction=ray.normalized();offset=cam.data.clip_start/direction.dot(forward)
    hit,loc,_,_,obj,_=s.ray_cast(graph,origin+direction*offset,direction,distance=ray.length-offset+.0005)
    if hit and obj.original==candy:visible+=1
    else:
     name=obj.name if hit else 'miss';blocked[name]=blocked.get(name,0)+1
   rows.append({'frame':frame,'camera':cam.name,'samples':len(points),'inside':inside,'visible':visible,'fraction':visible/len(points),'blocked_by':blocked})
   assert inside==len(points),(frame,cam.name,'outside image')
 worst=min(rows,key=lambda r:r['fraction']);s.frame_set(1);bpy.context.view_layer.update()
 # Project a physical disk perimeter to report the native image footprint.
 footprint={}
 for cam in state['cameras']:
  uv=[world_to_camera_view(s,cam,mid+Vector((.0375*math.cos(a),.0375*math.sin(a),.006))) for a in [i*math.tau/72 for i in range(72)]]
  footprint[cam.name]={'width_px':(max(p.x for p in uv)-min(p.x for p in uv))*s.render.resolution_x,'height_px':(max(p.y for p in uv)-min(p.y for p in uv))*s.render.resolution_y}
 return {'frames':192,'points':len(points),'worst':worst,'footprint':footprint,'per_frame':rows,'note':'Geometric surface visibility only; not fracture detection or depth quality validation'}


def main():
 out=ROOT/C['asset_dir'];result=ROOT/C['output_dir']
 if out.exists():raise FileExistsError(f'Use a new version directory: {out}')
 source=ROOT/C['source'];digest=hashlib.sha256(source.read_bytes()).hexdigest()
 bpy.ops.wm.open_mainfile(filepath=str(source));s=bpy.data.scenes[C['source_scene']];bpy.context.window.scene=s;s.frame_set(1);bpy.context.view_layer.update()
 source_top=max((s.objects['NCELL_Work_Table_Top'].matrix_world@Vector(v)).z for v in s.objects['NCELL_Work_Table_Top'].bound_box)
 cx,cy,_=s.objects['V02_Fixture_Root'].matrix_world.translation
 pw,pd,base_ph=C['robot_platform_size_m'];lift=C.get('station_lift_m',0);ph=base_ph+lift;h=source_top+ph
 before=[]
 for f in range(1,193):
  s.frame_set(f);bpy.context.view_layer.update()
  before.append((s.objects['NCELL_needle_tip_actual'].matrix_world.translation-s.objects['NCELL_dalgona_frame'].matrix_world.translation).copy())
 s.frame_set(1)
 for o in list(bpy.data.objects):
  if o.name=='NCELL_Work_Table_Top' or o.name.startswith('NCELL_Table_Leg'):bpy.data.objects.remove(o,do_unlink=True)
 placement=empty('Station_Pose_Offset',s.collection,loc=(0,0,ph))
 for name in ['M1013','NCELL_dalgona_frame','V02_Fixture_Root','V02_REFERENCE_Dalgona_Umbrella_UP']:
  o=s.objects[name];assert o.parent is None;o.parent=placement
 for o in s.objects:
  if o.type in {'LIGHT','CAMERA'} and o.parent is None:o.location.z+=ph
 furniture=collect('STATION_FURNITURE',s);root=empty('Station_Furniture_Root',furniture)
 black=mat('Station matte black',(.008,.010,.014),.12,.48)
 dark=mat('Station platform graphite',(.025,.028,.035),.3,.35)
 red=mat('Station neon pink edge',(1,.08,.39),.1,.36);apply_edge_material(red)
 silver=mat('Button bezels',(.20,.25,.29),.65,.3)
 white=mat('Button labels',(.8,.86,.9),0,.4)
 yellow=mat('E-stop yellow collar',(.95,.6,.012),.05,.4)
 platform=box('Robot_Low_Platform',(0,0,ph/2),(pw,pd,ph),furniture,root,dark,.003)
 platform['role']='Robot pedestal extended from the floor; concept dimensions, not a fabrication drawing'
 w,d=C['cabinet_top_size_m'];th=C['cabinet_top_thickness_m'];t=C['wall_thickness_m'];foot=C['foot_height_m']
 wall_h=h-th-foot
 faces={
 'top':((cx,cy,h-th/2),(w,d,th)),
 'front':((cx,cy-d/2+t/2,foot+wall_h/2),(w,t,wall_h)),
 'back':((cx,cy+d/2-t/2,foot+wall_h/2),(w,t,wall_h)),
 'left':((cx-w/2+t/2,cy,foot+wall_h/2),(t,d-2*t,wall_h)),
 'right':((cx+w/2-t/2,cy,foot+wall_h/2),(t,d-2*t,wall_h))}
 for face,(pos,dims) in faces.items():
  o=box('Cabinet_'+face,pos,dims,furniture,root,black,.0006);o['closed_face']=face
 for sign in [-1,1]:
  box('Red_Top_Edge_Y_'+str(sign),(cx,cy+sign*(d/2+.0002),h-.005),(w,.0018,.0025),furniture,root,red,.0003)
  box('Red_Top_Edge_X_'+str(sign),(cx+sign*(w/2+.0002),cy,h-.005),(.0018,d,.0025),furniture,root,red,.0003)
  for sy in [-1,1]:box('Cabinet_Foot_'+str(sign)+'_'+str(sy),(cx+sign*(w/2-.018),cy+sy*(d/2-.018),foot/2),(.025,.025,foot),furniture,root,dark,.001)
 # Panel local +Z faces the station's right (+X); local +Y is vertical (+Z).
 panel=empty('Right_Side_Controls',furniture,root,(cx+w/2+.004,cy,h-C['panel_drop_from_top_m']))
 panel.rotation_euler=Matrix(((0,0,1),(1,0,0),(0,1,0))).to_euler()
 panel['side']='+X';panel['controls_implemented']=False
 cw,cd,ct=C['panel_size_m'];box('Right_Control_Plate',(0,0,0),(cw,cd,ct),furniture,panel,dark,.002)
 for x,title,rgb in zip(C['button_x_m'],C['button_labels'],C['button_colors']):
  material=mat('Button '+title,tuple(rgb),.05,.3)
  if title=='E-STOP':
   cyl('Estop_Collar',(x,.004,.006),.017,.004,furniture,panel,yellow)
   cyl('Estop_Stem',(x,.004,.012),.007,.008,furniture,panel,black)
   cap=cyl('Button_ESTOP',(x,.004,.022),.014,.012,furniture,panel,material)
  else:
   cyl('Bezel_'+title,(x,.004,.008),.012,.008,furniture,panel,silver)
   cap=cyl('Button_'+title,(x,.004,.014),.0095,.006,furniture,panel,material)
  cap['button_id']=title.lower();b=cap.modifiers.new('Cap bevel','BEVEL');b.width=.001;b.segments=3
  label(title,x,-.020,furniture,panel,white)
 for scene in bpy.data.scenes:
  if scene!=s:
   scene.collection.children.link(furniture)
   if placement.name not in scene.objects:scene.collection.objects.link(placement)
  scene.render.filepath=str(result)+'/'
 presentation=collect('STATION_PRESENTATION',s)
 overview=camera('Station_Overview',(2.1,-3.8,1.8),(.40,0,.50),s,presentation,50);overview.data.type='ORTHO';overview.data.ortho_scale=1.85
 front=camera('Station_Front',(.40,-3,.52),(.40,0,.52),s,presentation,50);front.data.type='ORTHO';front.data.ortho_scale=1.55
 detail=camera('Cabinet_Right',(cx+1.2,cy-.85,h+.35),(cx,cy,h*.66),s,presentation,50);detail.data.type='ORTHO';detail.data.ortho_scale=.70
 s.name='Robot_Station';s.camera=overview;s.render.resolution_x=1600;s.render.resolution_y=1100;s.render.pixel_aspect_x=s.render.pixel_aspect_y=1
 zed_state=add_zed_backdrop(s) if C.get('backdrop',{}).get('enabled') else None
 if zed_state:
  overview.location=(2.3,-3.6,1.8+lift/2);overview.rotation_euler=(Vector((.45,.16,.58+lift/2))-overview.location).to_track_quat('-Z','Y').to_euler();overview.data.ortho_scale=2.4+lift*.6
  front.location=(.45,-3,.57+lift/2);front.data.ortho_scale=1.8+lift
 visitor=camera('Standing_Visitor',(.45,-1.8,1.6),(.55,0,h+.08),s,presentation,40)
 visitor['eye_height_m']=1.6;visitor['purpose']='Standing visitor framing, not ergonomic certification'
 maxerr=0
 for f in range(1,193):
  s.frame_set(f);bpy.context.view_layer.update()
  v=s.objects['NCELL_needle_tip_actual'].matrix_world.translation-s.objects['NCELL_dalgona_frame'].matrix_world.translation
  maxerr=max(maxerr,(v-before[f-1]).length)
 assert maxerr<1e-6
 s.frame_set(1);bpy.context.view_layer.update()
 assert {o.get('closed_face') for o in furniture.objects if o.get('closed_face')}==set(C['closed_faces'])
 assert abs(s.objects['V02_Fixture_Root'].matrix_world.translation.z-h)<1e-6
 assert abs(s.objects['M1013'].matrix_world.translation.z-ph)<1e-6
 assert (panel.matrix_world.to_3x3()@Vector((0,0,1))-Vector((1,0,0))).length<1e-6
 assert len([o for o in furniture.objects if o.get('button_id')])==4
 stereo=bpy.data.scenes['Inspection_Left'];bpy.context.window.scene=stereo;visibility=audit(stereo,'NCELL')
 zed_visibility=audit_zed_visibility(zed_state) if zed_state else {}
 bpy.context.window.scene=s;viewport(s,(.4,.12,.55+lift/2),1.9+lift);s.camera=overview
 if s.world and s.world.use_nodes:
  bg=s.world.node_tree.nodes.get('Background')
  if bg:bg.inputs[0].default_value=(.55,.55,.55,1);bg.inputs[1].default_value=.8
 s.render.film_transparent=False
 out.mkdir(parents=True);save(out/'station.blend')
 assert hashlib.sha256(source.read_bytes()).hexdigest()==digest
 info={'source':C['source'],'source_sha256':digest,'units':'m','robot_count':1,'platform_size_m':[pw,pd,ph],'cabinet_top_size_m':C['cabinet_top_size_m'],'cabinet_height_m':h,'station_lift_m':lift,'previous_platform_height_m':base_ph,'previous_cabinet_height_m':source_top+base_ph,'closed_faces':C['closed_faces'],'buttons_side':'+X (right side from front)','assumption':C['assumption'],'build_config':C}
 if zed_state:info['zed_backdrop']={**zed_state['config'],'surface_visibility_worst_fraction':zed_visibility['worst']['fraction'],'dalgona_native_image_footprint_px':zed_visibility['footprint']}
 (out/'asset_info.json').write_text(json.dumps(info,indent=2)+'\n')
 check={'source_unchanged':True,'relative_tcp_max_error_m':maxerr,'frames_checked':192,'closed_faces_checked':5,'right_side_buttons_checked':4,'stereo':visibility}
 check['zed_visibility']=zed_visibility
 check['equal_height_increase_m']={'cabinet':h-(source_top+base_ph),'robot_pedestal':ph-base_ph}
 assert abs(check['equal_height_increase_m']['cabinet']-lift)<1e-8
 v=ROOT/C.get('validation_file','outputs/validation/robot_station_v01.json');v.parent.mkdir(parents=True,exist_ok=True);v.write_text(json.dumps(check,indent=2)+'\n')
 print('ROBOT_STATION_OK',json.dumps(info))
 if C.get('export_usd'):
  from export_scene_usd import export_scene_usd
  export_scene_usd(out/'station.usdc')
if __name__=='__main__':main()
