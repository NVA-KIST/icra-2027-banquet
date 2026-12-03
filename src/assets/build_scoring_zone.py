"""Build an independent scoring booth; use scripts/assets/build_asset.py --asset scoring_zone."""
import sys, json, math
from pathlib import Path
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_d405 import mat, collect, empty, box, cyl, camera, viewport, save, finish
ROOT=Path(__file__).resolve().parents[2]
CONFIG=Path(sys.argv[sys.argv.index('--config')+1]) if '--config' in sys.argv else ROOT/'config/booth/scoring_zone.json'
C=json.loads(CONFIG.read_text())

def text(body, loc, size, col, material, rot=(math.pi/2,0,0)):
 d=bpy.data.curves.new(body,'FONT');d.body=body;d.size=size;d.align_x='CENTER';d.align_y='CENTER';d.extrude=.0001
 o=bpy.data.objects.new(body,d);col.objects.link(o);o.location=loc;o.rotation_euler=rot;d.materials.append(material);return o

def ring(name,loc,r,t,col,material):
 bpy.ops.mesh.primitive_torus_add(major_radius=r,minor_radius=t,major_segments=64,minor_segments=12,location=loc)
 return finish(bpy.context.object,name,col,material=material)

def main():
 out=ROOT/C['asset_dir'];result=ROOT/C['output_dir']
 if out.exists():raise FileExistsError('Use a new version directory: '+str(out))
 bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.name='Scoring_Zone';s.unit_settings.system='METRIC'
 furniture=collect('01_SCORING_TABLE',s);hood=collect('02_CAMERA_HOOD',s);reader=collect('03_RFID_READER_AND_TAG',s);ref=collect('04_REFERENCE_DALGONA',s);pres=collect('05_PRESENTATION',s)
 root=empty('Scoring_Zone_Root',furniture);root['coordinates']='Metres; Z up, front -Y; floor origin';root['concept_only']=True
 black=mat('Scoring matte graphite',(.018,.020,.027),.18,.43)
 interior=mat('Non reflective hood lining',(.008,.010,.014),0,.85)
 metal=mat('Mount satin aluminum',(.32,.37,.42),.7,.3)
 white=mat('Warm white',(.76,.79,.80),0,.45)
 pink=mat('Neon pink trim',(.98,.076,.39),.1,.35)
 mint=mat('RFID mint accent',(.07,.75,.48),.08,.4)
 for material,power in [(pink,.8),(mint,.3)]:
  n=next(n for n in material.node_tree.nodes if n.type=='BSDF_PRINCIPLED');n.inputs['Emission Color'].default_value=(*material.diffuse_color[:3],1);n.inputs['Emission Strength'].default_value=power
 w,d,h=C['table_size_m'];t=C['panel_thickness_m'];hh=C['hood_height_m']
 box('Table_Top',(0,0,h-t/2),(w,d,t),furniture,root,black,.004)
 for name,pos,dim in [('Front',(0,-d/2+t/2,h/2),(w,t,h-.035)),('Back',(0,d/2-t/2,h/2),(w,t,h-.035)),('Left',(-w/2+t/2,0,h/2),(t,d-2*t,h-.035)),('Right',(w/2-t/2,0,h/2),(t,d-2*t,h-.035))]:box('Cabinet_'+name,pos,dim,furniture,root,black,.002)
 for x in [-w/2+.05,w/2-.05]:
  for y in [-d/2+.05,d/2-.05]:cyl('Leveling_Foot',(x,y,.015),.022,.03,furniture,root,black)
 # Inverted-U front profile: top and both sides, with a dark rear baffle.
 for sign in [-1,1]:
  box('Hood_Side_'+str(sign),(sign*(w/2-t/2),0,h+hh/2),(t,d,hh),hood,root,interior,.002)
  box('Pink_Vertical_'+str(sign),(sign*(w/2-.009),-d/2-.001,h+hh/2),(.004,.003,hh),hood,root,pink,.001)
 box('Hood_Roof',(0,0,h+hh-t/2),(w,d,t),hood,root,black,.003)
 box('Hood_Rear_Baffle',(0,d/2-t/2,h+hh/2),(w-2*t,t,hh),hood,root,interior,.001)
 for z in [h-.008,h+hh-.008]:box('Pink_Front_Trim',(0,-d/2-.002,z),(w,.004,.004),hood,root,pink,.001)
 text('SCORING',(0,-d/2-.011,.57),.052,furniture,white)
 text('DALGONA  /  CHECK-IN',(0,-d/2-.011,.51),.012,furniture,white)
 # D435 candidate, independent copy from existing asset.
 tc=Vector(C['tray_center_m']);camz=h+C['camera_optical_height_above_table_m']
 with bpy.data.libraries.load(str(ROOT/C['camera_asset']),link=False) as (a,b):b.collections=[C['camera_collection']]
 model=b.collections[0];hood.children.link(model)
 body=next(o for o in model.objects if o.name=='D435_Root');body.location=(tc.x,tc.y,camz);body['role']='Evaluation camera candidate; front faces -Z'
 box('Camera_Roof_Plate',(tc.x,tc.y,h+hh-t-.005),(.13,.08,.009),hood,root,metal,.001)
 box('Camera_Mount_Stem',(tc.x,tc.y,(camz+.025+h+hh-t)/2),(.025,.025,h+hh-t-camz-.025),hood,root,metal,.001)
 # Ring light below the lens plane, outside its viewing cone.
 ring('Ring_Light_Housing',(tc.x,tc.y,camz-.020),.067,.007,hood,black)
 lamp=mat('Ring diffuser',(.95,.95,.90),0,.35);n=next(n for n in lamp.node_tree.nodes if n.type=='BSDF_PRINCIPLED');n.inputs['Emission Color'].default_value=(1,.94,.82,1);n.inputs['Emission Strength'].default_value=2
 ring('Ring_Light_Diffuser',(tc.x,tc.y,camz-.024),.067,.003,hood,lamp)
 for dx in [-.064,.064]:box('Ring_Light_Support',(tc.x+dx,tc.y,camz+.010),(.005,.009,.060),hood,root,metal,.001)
 light=bpy.data.lights.new('Evaluation soft light','AREA');lo=bpy.data.objects.new(light.name,light);hood.objects.link(lo);lo.location=(tc.x,tc.y,camz-.03);light.energy=8;light.shape='DISK';light.size=.12
 evaluation=camera('Evaluation_Camera', (tc.x,tc.y,camz),tc,s,pres,C['review_focal_length_mm']);evaluation['calibration']='Uncalibrated central framing aid; not D435 RGB or stereo intrinsics'
 cyl('Tray_Base',tc,C['tray_radius_m'],.012,furniture,root,white,n=96)
 ring('Tray_Lip',(tc.x,tc.y,tc.z+.007),C['tray_radius_m']-.003,.003,furniture,metal)
 # Reference candy is a copied mesh, fitted to 75 mm and placed face-up.
 with bpy.data.libraries.load(str(ROOT/C['dalgona_source']),link=False) as (a,b):b.objects=a.objects
 meshes=[o for o in b.objects if o.type=='MESH']
 candy=max(meshes,key=lambda o:len(o.data.vertices));ref.objects.link(candy);candy.name='REFERENCE_Dalgona'
 candy.parent=None;candy.rotation_mode='XYZ';candy.rotation_euler=(-math.pi/2,0,0);candy.location=(0,0,0);bpy.context.view_layer.update()
 bounds=[candy.matrix_world@Vector(v) for v in candy.bound_box];span=max(max(v.x for v in bounds)-min(v.x for v in bounds),max(v.y for v in bounds)-min(v.y for v in bounds));candy.scale*=.075/span;bpy.context.view_layer.update()
 bounds=[candy.matrix_world@Vector(v) for v in candy.bound_box];mid=Vector(((max(v.x for v in bounds)+min(v.x for v in bounds))/2,(max(v.y for v in bounds)+min(v.y for v in bounds))/2,min(v.z for v in bounds)))
 candy.location+=Vector((tc.x,tc.y,tc.z+.007))-mid
 # Reader on the right of the tray; tag is a separate movable sample token.
 rd=empty('RFID_Reader_Root',reader,loc=(.205,-.11,h+.008));rd['implementation']='Visual housing only, protocol and electronics undecided'
 box('RFID_Reader_Base',(0,0,0),(.105,.12,.016),reader,rd,black,.006)
 box('RFID_Tap_Surface',(0,0,.009),(.09,.105,.003),reader,rd,interior,.006)
 rr=ring('RFID_Tap_Ring',(.205,-.11,h+.020),.027,.0015,reader,mint)
 text('TAP',(.205,-.11,h+.022),.012,reader,white,(0,0,0))
 text('RFID',(.205,-.149,h+.022),.010,reader,white,(0,0,0))
 token=cyl('RFID_Tag_Sample',(.205,-.205,h+.004),.027,.006,reader,None,white,n=64);token['tag_id']='SAMPLE-001';token['is_active_reader']=False
 text('001',(.205,-.205,h+.0072),.012,reader,black,(0,0,0))
 # Floor-standing rear panel with a rear-mounted display; no tabletop monitor leg.
 monitor=C.get('monitor',{})
 if monitor.get('enabled'):
  display=collect('06_PANEL_MOUNTED_MONITOR',s)
  pw,pd,ph=monitor['panel_size_m'];py=monitor['panel_center_y_m']
  panel=box('Monitor_Back_Panel',(0,py,ph/2),(pw,pd,ph),display,root,black,.004)
  panel['mounting']='Floor-supported rear panel; concept structure, not fabrication design'
  mw,md,mh=monitor['size_m'];mz=monitor['center_height_m'];my=py-pd/2-monitor['mount_gap_m']-md/2
  mount=box('Monitor_Hidden_Rear_Mount',(0,py-pd/2-monitor['mount_gap_m']/2,mz),(.24,monitor['mount_gap_m'],.16),display,root,metal,.002)
  mount['mounting']='Concealed rear mount, no exposed stem or tabletop stand'
  box('Monitor_Body',(0,my,mz),(mw,md,mh),display,root,black,.008)
  screen=mat('Monitor dark screen',(.006,.018,.025),0,.4)
  box('Monitor_Screen',(0,my-md/2-.001,mz),(mw-.028,.002,mh-.028),display,root,screen,.002)
  for z in [mz-mh/2+.008,mz+mh/2-.008]:box('Monitor_Accent',(0,my-md/2-.003,z),(mw-.02,.002,.002),display,root,mint,.0005)
  text('READY',(0,my-md/2-.004,mz+.025),.067,display,white)
  text('PLACE TRAY  +  TAP TAG',(0,my-md/2-.004,mz-.075),.015,display,white)
  text('DALGONA  /  SCORING',(0,py-pd/2-.002,ph-.08),.025,display,white)
  assert mz-mh/2>h+hh,'Monitor must clear the camera hood'
  assert not any('Monitor_Stand' in o.name or 'Monitor_Leg' in o.name for o in s.objects)
 # Inspectable presentation cameras.
 camera('Scoring_Hardware',(-.20,-.95,1.02),(0,0,1.10),s,pres,48)
 ov=camera('Scoring_Overview',(1.65,-2.65,1.90),(0,0,.67),s,pres,50);ov.data.type='ORTHO';ov.data.ortho_scale=1.65
 front=camera('Scoring_Front',(0,-3,.69),(0,0,.69),s,pres,50);front.data.type='ORTHO';front.data.ortho_scale=1.55
 if monitor.get('enabled'):
  ph=monitor['panel_size_m'][2]
  ov.location=(1.8,-3.2,2.1);ov.rotation_euler=(Vector((0,0,ph/2))-ov.location).to_track_quat('-Z','Y').to_euler();ov.data.ortho_scale=ph*1.18
  front.location=(0,-3,ph/2);front.data.ortho_scale=ph*1.12
  camera('Standing_Visitor',(0,-2.3,1.6),(0,0,1.15),s,pres,40)
 camera('Scoring_Detail',(.95,-1.5,1.75),(0,-.03,.99),s,pres,55)
 for name,loc,energy,size in [('Key',(-1,-1.7,2.4),170,2),('Fill',(1.4,-.7,1.5),100,1.5),('Rim',(0,1.3,2),130,1.2)]:
  data=bpy.data.lights.new(name,'AREA');obj=bpy.data.objects.new(name,data);pres.objects.link(obj);obj.location=loc;obj.rotation_euler=(Vector((0,0,.7))-obj.location).to_track_quat('-Z','Y').to_euler();data.energy=energy;data.shape='DISK';data.size=size
 s.world=bpy.data.worlds.new('Scoring World');s.world.use_nodes=True;s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.55,.55,.55,1);s.world.node_tree.nodes.get('Background').inputs[1].default_value=.8
 s.render.engine='CYCLES';s.cycles.samples=32;s.cycles.use_denoising=True;s.render.resolution_x=1200;s.render.resolution_y=1200;s.render.resolution_percentage=100;s.render.image_settings.file_format='JPEG';s.render.film_transparent=False;s.camera=ov
 bpy.context.view_layer.update();points=[]
 for a in range(32):
  pt=Vector((tc.x+.0375*math.cos(a*math.tau/32),tc.y+.0375*math.sin(a*math.tau/32),tc.z+.015));uv=world_to_camera_view(s,evaluation,pt);assert 0<uv.x<1 and 0<uv.y<1 and uv.z>0;points.append(list(uv))
 # Check actual candy surface visibility, separately from ideal disk framing.
 bpy.context.view_layer.update();graph=bpy.context.evaluated_depsgraph_get();visible=0
 for i in range(-4,5):
  for j in range(-4,5):
   if i*i+j*j>16:continue
   pt=Vector((tc.x+i*.0075,tc.y+j*.0075,tc.z+.013));ray=pt-evaluation.location
   hit,loc,n,idx,obj,m=s.ray_cast(graph,evaluation.location,ray.normalized(),distance=ray.length+.01)
   assert hit and obj==candy,(i,j,obj.name if obj else 'miss')
   visible+=1
 # A separate scene makes the evaluation view easy to select.
 ev=s.copy();ev.name='Evaluation_View';ev.camera=evaluation;ev.use_fake_user=True
 bpy.context.window.scene=s;viewport(s,(0,0,.7),2);s.camera=ov
 out.mkdir(parents=True);result.mkdir(parents=True,exist_ok=True);save(out/'scoring_zone.blend')
 (out/'asset_info.json').write_text(json.dumps({**C,'front':'-Y','camera_review_scene':'Evaluation_View','scope':'Geometry and views only; no scoring/RFID logic or physics'},indent=2)+'\n')
 (result/'validation.json').write_text(json.dumps({'camera_framing_disk_samples':len(points),'all_inside':True,'actual_surface_rays':visible,'all_surface_rays_visible':True,'object_count':len(s.objects),'scenes':[s.name,ev.name],'monitor':monitor,'monitor_has_exposed_stand':False if monitor.get('enabled') else None},indent=2)+'\n')
 if C.get('export_usd'):
  from export_scene_usd import export_scene_usd
  export_scene_usd(out/'scoring_zone.usdc')
 print('SCORING_ZONE_CREATED',out)
if __name__=='__main__':main()
