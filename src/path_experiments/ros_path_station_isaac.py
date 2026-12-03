"""Open/capture a Blender-baked measured-path experiment in Isaac Sim."""
import argparse
import json
import os
from pathlib import Path
import time

ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser()
p.add_argument('--config',default=str(ROOT/'config/path/ros_path_station.json'))
p.add_argument('--headless',action='store_true')
p.add_argument('--video',action='store_true')
p.add_argument('--keep-open',action='store_true')
p.add_argument('--preview-only',action='store_true',help='Open the saved USD without recapturing or rewriting experiment results')
a,unknown=p.parse_known_args()
C=json.loads(Path(a.config).read_text());OUT=ROOT/C['output'];dest=OUT/'isaacsim';dest.mkdir(exist_ok=True)
motion=json.loads((OUT/'motion_validation.json').read_text());source=dest/'station_path.usdc';stagefile=dest/'station_path_isaac.usda'
for proc in Path('/proc').iterdir():
 if not proc.name.isdigit() or int(proc.name)==os.getpid():continue
 try:executable=(proc/'cmdline').read_bytes().split(b'\0')[0].decode()
 except (OSError,UnicodeError):continue
 if Path(executable).name=='blender' or '/isaacsim/kit/' in executable:
  raise RuntimeError(f'Close existing Blender/Isaac Sim process first: {proc.name}')
from isaacsim import SimulationApp
app=SimulationApp({'headless':a.headless,'width':1600,'height':900,'window_width':1600,'window_height':1000,'renderer':'RayTracedLighting','anti_aliasing':3,'limit_cpu_threads':8})
import carb
import omni.usd
import omni.timeline
import omni.replicator.core as rep
from pxr import Usd,UsdGeom,UsdLux,UsdShade,Gf,Sdf
from omni.kit.viewport.utility import get_active_viewport
import numpy as np
from PIL import Image
s=carb.settings.get_settings();s.set('/rtx/rendermode','RayTracedLighting');s.set('/rtx/post/tonemap/op',4);s.set('/rtx/post/tonemap/filmIso',100.0);s.set('/rtx/post/tonemap/whitepoint',6500.0);s.set('/rtx/post/aa/op',3)
if a.preview_only:
 if not stagefile.is_file():raise FileNotFoundError(stagefile)
 context=omni.usd.get_context();assert context.open_stage(str(stagefile))
 for _ in range(30):app.update()
 deadline=time.monotonic()+180
 while context.get_stage_loading_status()[2]>0 and time.monotonic()<deadline:app.update()
 stage=context.get_stage()
 cameras=[pr for pr in stage.Traverse() if pr.IsA(UsdGeom.Camera) and 'Station_Overview' in str(pr.GetPath()).split('/')]
 assert len(cameras)==1
 viewport=get_active_viewport()
 if viewport:
  viewport.set_active_camera(str(cameras[0].GetPath()));viewport.set_texture_resolution((1600,900))
 timeline=omni.timeline.get_timeline_interface();timeline.set_start_time(1/C['fps']);timeline.set_end_time(motion['frames']/C['fps']);timeline.set_current_time(110/C['fps']);timeline.set_looping(True)
 for _ in range(60):app.update()
 print('ISAAC_PREVIEW_READY',stagefile,'frames',motion['frames'],flush=True)
 while app.is_running():app.update()
 app.close()
 raise SystemExit(0)
stage=Usd.Stage.Open(str(stagefile)) if stagefile.exists() else Usd.Stage.CreateNew(str(stagefile))
stage.GetRootLayer().subLayerPaths=['station_path.usdc'];stage.SetDefaultPrim(stage.GetPrimAtPath('/World'))
UsdGeom.SetStageMetersPerUnit(stage,1);UsdGeom.SetStageUpAxis(stage,UsdGeom.Tokens.z)
stage.SetStartTimeCode(1);stage.SetEndTimeCode(motion['frames']);stage.SetTimeCodesPerSecond(C['fps']);stage.SetFramesPerSecond(C['fps'])
dome=UsdLux.DomeLight.Define(stage,'/World/Isaac_Ambient');dome.CreateIntensityAttr(C.get('isaac_ambient_intensity',300));dome.CreateColorAttr(Gf.Vec3f(.9,.93,1))
if C.get('video_backdrop_color'):
 panel_materials=[]
 for prim in stage.Traverse():
  if prim.IsA(UsdShade.Shader) and 'backdrop_matte_panel' in str(prim.GetPath()).lower():
   shader=UsdShade.Shader(prim);color=shader.GetInput('diffuseColor')
   if color:
    color.Set(Gf.Vec3f(*C['video_backdrop_color'][:3]));panel_materials.append(str(prim.GetPath()))
 assert panel_materials,'Missing backdrop material in USD'
 print('ISAAC_BRIGHT_PANEL',panel_materials,flush=True)
sun=UsdLux.DistantLight.Define(stage,'/World/Isaac_Key');sun.CreateIntensityAttr(1200)
xf=UsdGeom.Xformable(sun);xf.ClearXformOpOrder();xf.AddRotateXYZOp().Set(Gf.Vec3f(-35,-25,-30))
for entry in json.loads(source.with_suffix('.cameras.json').read_text()):
 if entry['projection']!='ORTHO':continue
 matches=[pr for pr in stage.Traverse() if pr.GetName()==entry['name']]
 assert len(matches)==1,(entry,matches)
 cam=UsdGeom.Camera.Define(stage,str(matches[0].GetPath())+'/Camera');cam.CreateProjectionAttr(UsdGeom.Tokens.orthographic)
 cam.CreateHorizontalApertureAttr(entry['ortho_scale']*10);cam.CreateVerticalApertureAttr(entry['ortho_scale']*10/(16/9));cam.CreateClippingRangeAttr(Gf.Vec2f(*entry['clip']))
# Virtual detail camera sits below wrist hardware so the entire cookie is visible.
reg=json.loads((OUT/'registration.json').read_text());center=reg['surface_origin_world_m']
top=stage.GetPrimAtPath('/World/Dalgona_Top');xf=UsdGeom.Xformable(top);xf.ClearXformOpOrder();xf.AddTranslateOp().Set(Gf.Vec3d(center[0],center[1],center[2]+.06))
topcam=UsdGeom.Camera(stage.GetPrimAtPath('/World/Dalgona_Top/Camera'));topcam.CreateHorizontalApertureAttr(1.5);topcam.CreateVerticalApertureAttr(1.5/(16/9))
stage.GetRootLayer().customLayerData={'scope':C['scope']};stage.GetRootLayer().Save()
context=omni.usd.get_context();assert context.open_stage(str(stagefile))
for _ in range(20):app.update()
deadline=time.monotonic()+180
while context.get_stage_loading_status()[2]>0 and time.monotonic()<deadline:app.update()
stage=context.get_stage();cams=[pr for pr in stage.Traverse() if pr.IsA(UsdGeom.Camera)]
def campath(name):
 matches=[pr for pr in cams if name in str(pr.GetPath()).split('/')];assert len(matches)==1,(name,matches)
 return str(matches[0].GetPath())
viewport=get_active_viewport();timeline=omni.timeline.get_timeline_interface();timeline.set_start_time(1/C['fps']);timeline.set_end_time(motion['frames']/C['fps']);timeline.set_looping(True)
# Verify exported robot tip at every authored frame, not only a moving marker.
tip=[pr for pr in stage.Traverse() if pr.GetName()=='NCELL_needle_tip_actual'];assert len(tip)==1
traj=np.genfromtxt(OUT/'trajectory.csv',delimiter=',',names=True,dtype=None,encoding='utf8');err=[];matches=[]
for row in traj:
 frame=int(row['frame']);world=UsdGeom.XformCache(Usd.TimeCode(frame)).GetLocalToWorldTransform(tip[0]);pos=np.array(world.ExtractTranslation());target=np.array([row['target_x'],row['target_y'],row['target_z']]);err.append(np.linalg.norm(pos-target))
assert max(err)<.00015,max(err)
report={'scope':C['scope'],'frames':motion['frames'],'max_usd_tcp_error_mm':float(max(err)*1000),'meters_per_unit':UsdGeom.GetStageMetersPerUnit(stage),'camera_paths':{n:campath(n) for n in ['Station_Overview','Dalgona_Top','Dalgona_Closeup','ZED_Left','ZED_Right','D405_Left']},'captures':[]}
print('ISAAC_MOTION_VERIFIED',report,flush=True)
rep.orchestrator.set_capture_on_play(False)
product=rep.create.render_product(campath('Station_Overview'),(1600,900));rgb=rep.AnnotatorRegistry.get_annotator('rgb');rgb.attach([product])
for _ in range(200):app.update()
current_camera=None

def capture(name,camname,frame,path,subframes=4):
 global current_camera
 cam=campath(camname)
 if current_camera!=cam:
  stage.GetPrimAtPath(product.path).GetRelationship('camera').SetTargets([Sdf.Path(cam)])
  if viewport:viewport.set_active_camera(cam)
  current_camera=cam
  for _ in range(12):app.update()
 timeline.set_current_time(frame/C['fps'])
 for _ in range(3):app.update()
 rep.orchestrator.step(rt_subframes=subframes,delta_time=0.0,pause_timeline=True)
 pixels=np.array(rgb.get_data());assert pixels.ndim==3 and pixels.shape[0]>0,(name,pixels.shape)
 mean=float(pixels[:,:,:3].mean());assert 10<mean<240,(name,mean)
 Image.fromarray(pixels).convert('RGB').save(path)
 return {'name':name,'frame':frame,'camera':cam,'rgb_mean':mean,'file':str(path.relative_to(OUT))}
shots=[('overview','Station_Overview',110),('dalgona_path','Dalgona_Top',1),('dalgona_work','Dalgona_Closeup',110),('zed_left','ZED_Left',1),('zed_right','ZED_Right',1),('zed_work','ZED_Left',110),('wrist_inspection','D405_Left',1),('wrist_reinspection','D405_Left',motion['events'][2]['frame'])]
for name,cam,frame in shots:
 report['captures'].append(capture(name,cam,frame,dest/(name+'.png'),8));print('ISAAC_SHOT',name,flush=True)
if a.video:
 # Match Blender's horizontal orthographic field of view at the video aspect ratio.
 with Usd.EditContext(stage,stage.GetSessionLayer()):
  for camera_name in ['Station_Overview','Dalgona_Closeup']:
   camera=UsdGeom.Camera(stage.GetPrimAtPath(campath(camera_name)))
   camera.GetVerticalApertureAttr().Set(camera.GetHorizontalApertureAttr().Get()*C['video_height']/C['video_width'])
 rgb.detach([product]);product.destroy();product=rep.create.render_product(campath('Station_Overview'),(C['video_width'],C['video_height']));rgb.attach([product]);current_camera=None
 for _ in range(30):app.update()
 for name,cam in [(n,c) for n,c in [('overview','Station_Overview'),('dalgona','Dalgona_Closeup'),('zed_left','ZED_Left'),('wrist','D405_Left')] if n in C.get('video_views',['overview','dalgona','zed_left','wrist'])]:
  folder=dest/'frames'/name;folder.mkdir(parents=True,exist_ok=True)
  for seq,frame in enumerate(range(1,motion['frames']+1,C['video_stride'])):
   path=folder/f'{seq:05d}.png'
   if path.exists():
    try:
     with Image.open(path) as previous:previous.verify()
     continue
    except (OSError,ValueError):pass
   capture(name,cam,frame,path,2)
   if seq%20==0:print('ISAAC_VIDEO',name,seq,frame,flush=True)
report['video_frames_per_view']=len(range(1,motion['frames']+1,C['video_stride'])) if a.video else 0
(dest/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
rgb.detach([product]);product.destroy()
timeline.set_current_time(110/C['fps'])
if viewport:viewport.set_active_camera(campath('Station_Overview'))
data=dict(stage.GetRootLayer().customLayerData);data['cameraSettings']={'boundCamera':campath('Station_Overview')};stage.GetRootLayer().customLayerData=data;stage.GetRootLayer().Save()
if not a.headless:
 from window_capture import capture_window
 # Let the restored overview and full app chrome settle before an actual window capture.
 for _ in range(60):app.update()
 report['app_screenshot']=capture_window(r'Isaac.?Sim|Isaac Sim|\("kit"',dest/'app_screenshot.png')
 (dest/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
print('ISAAC_COMPLETE',flush=True)
if a.keep_open:
 while app.is_running():app.update()
else:app.close()
