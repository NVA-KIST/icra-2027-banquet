"""Build configurable wrist-stereo inspection and a baked M1013 inspection cycle.

Run via scripts/assets/build_asset.py --asset needle_inspection.
Geometry, paths and camera assumptions live in config/tools/needle/needle_inspection.json.
This is a kinematic and ideal optical review, not force, fracture or depth-SDK simulation.
"""
import hashlib
import json
import math
from pathlib import Path
import runpy

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
C = json.loads((ROOT/'config/tools/needle/needle_inspection.json').read_text())
OUT, RESULTS = ROOT/C['asset_dir'], ROOT/C['output_dir']
if OUT.exists():
    raise FileExistsError(f'Existing version: {OUT}; use a new configured asset_dir.')
HASHES = {key:hashlib.sha256((ROOT/C[key]).read_bytes()).hexdigest()
          for key in ['source_tool','source_workcell']}
IK = runpy.run_path(str(ROOT/'assets/robots/doosan_m1013/3D_demo/build_groove_follow.py'))
WIDTH, HEIGHT = C['resolution']
FX = WIDTH/(2*math.tan(math.radians(C['nominal_fov_deg'][0])/2))
FY = HEIGHT/(2*math.tan(math.radians(C['nominal_fov_deg'][1])/2))


def linear_action(obj):
    if not obj.animation_data or not obj.animation_data.action:
        return
    action=obj.animation_data.action
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:key.interpolation='LINEAR'


def stereo_rig(scene, prefix):
    axis=scene.objects[prefix+'_D405_Envelope_Axis']
    axis.location=C['camera_mount_xyz_m']
    axis.rotation_euler=[math.radians(a) for a in C['camera_mount_rotation_deg']]
    axis['description']='Rigid wrist camera mounting; body and both optical views move together'
    arm=scene.objects[prefix+'_D405_Bracket_Arm']
    arm.location.x=(.026+axis.location.x)/2
    arm.dimensions.x=axis.location.x-.026
    tab=scene.objects[prefix+'_D405_Bracket_Tab'];tab.location.x=axis.location.x
    lenses=sorted([o for o in scene.objects if o.name.startswith(prefix+'_D405_Lens_PROXY_')],key=lambda o:o.location.x)
    assert len(lenses)==2
    for o,sign in zip(lenses,[-1,1]):o.location.x=sign*C['baseline_m']/2
    old=scene.objects.get(prefix+'_Inspection_Camera_APPROX')
    col=old.users_collection[0]
    bpy.data.objects.remove(old,do_unlink=True)
    cameras=[]
    for side,sign in [('Left',-1),('Right',1)]:
        data=bpy.data.cameras.new('D405_'+side+'_Ideal')
        data.type='PERSP';data.sensor_fit='HORIZONTAL'
        data.sensor_width=C['sensor_width_mm'];data.lens=FX*data.sensor_width/WIDTH
        data.clip_start=.001;data.clip_end=10;data.display_size=.025
        cam=bpy.data.objects.new('D405_'+side,data);col.objects.link(cam)
        cam.parent=axis;cam.location=(sign*C['baseline_m']/2,0,C['optical_plane_z_m'])
        cam['optics']=C['intrinsics_status'];cam['stereo_side']=side
        cam['baseline_m']=C['baseline_m'];cam.show_in_front=True
        cameras.append(cam)
    scene.render.resolution_x=WIDTH;scene.render.resolution_y=HEIGHT
    scene.render.resolution_percentage=100
    scene.render.pixel_aspect_x=1;scene.render.pixel_aspect_y=FX/FY
    scene.render.fps=C['fps'];scene.render.fps_base=1
    scene.camera=cameras[0]
    scene['stereo_note']='Parallel views; no toe-in, distortion, hardware depth processing or device calibration'
    bpy.context.view_layer.update()
    return cameras


def make_view_scenes(base):
    """Left/right scene tabs share animated objects; camera selection is independent."""
    pair=[]
    for side in ['Left','Right']:
        s=base.copy();s.name='Inspection_'+side
        s.use_fake_user=True
        s.camera=next(o for o in s.objects if o.type=='CAMERA' and o.get('stereo_side')==side)
        s.frame_set(1);pair.append(s)
    return pair


def setup_view(scene, target, distance, sensor=False):
    bpy.context.window.scene=scene
    for o in scene.objects:
        o.select_set(False)
        if o.type in {'CAMERA','LIGHT'}:
            o.hide_set(o != scene.camera and o.get('stereo_side') not in {'Left','Right'})
    scene.camera.hide_set(False)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type!='VIEW_3D':continue
            sp=area.spaces.active;sp.clip_start=.0001;sp.clip_end=100
            sp.use_local_camera=False
            sp.region_3d.view_location=target;sp.region_3d.view_distance=distance
            sp.region_3d.view_rotation=Vector((.9,-1.8,.9)).to_track_quat('Z','Y')
            sp.region_3d.view_perspective='CAMERA' if sensor else 'PERSP'
            sp.region_3d.view_camera_zoom=0;sp.region_3d.view_camera_offset=(0,0)
            sp.overlay.show_extras=False;sp.overlay.show_relationship_lines=False
            sp.shading.type='MATERIAL'
    scene.frame_set(1)


def save(path):
    for scene in bpy.data.scenes:
        scene.render.filepath=str(RESULTS)+'/'
    for image in bpy.data.images:
        if image.source=='FILE' and image.filepath and not image.packed_file:image.pack()
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path))


def surface_samples(scene,candy):
    """Raycast the actual candy surface, not the photograph's apparent groove depth."""
    center=candy.matrix_world.translation
    inv=candy.matrix_world.inverted()
    samples=[]
    for x in np.linspace(-.036,.036,19):
        for y in np.linspace(-.036,.036,19):
            if x*x+y*y>.036**2:continue
            origin=Vector((center.x+x,center.y+y,center.z+.04))
            hit,point,_,_=candy.ray_cast(inv@origin,inv.to_3x3()@Vector((0,0,-1)))
            if hit:samples.append(candy.matrix_world@point)
    return samples


def optical_audit(scene,cameras,candy,frames):
    reports=[]
    for frame in frames:
        scene.frame_set(frame);bpy.context.view_layer.update()
        graph=bpy.context.evaluated_depsgraph_get();points=surface_samples(scene,candy)
        assert len(points)>200
        for cam in cameras:
            in_frame=visible=0
            blockers={}
            origin=cam.matrix_world.translation
            for point in points:
                uv=world_to_camera_view(scene,cam,point)
                in_frame+=int(0<=uv.x<=1 and 0<=uv.y<=1 and uv.z>0)
                ray=point-origin
                hit,_,_,_,obj,_=scene.ray_cast(graph,origin,ray.normalized(),distance=ray.length+.001)
                if hit and obj.original==candy:visible+=1
                elif hit:blockers[obj.name]=blockers.get(obj.name,0)+1
            visibility=visible/len(points)
            assert in_frame==len(points),(cam.name,frame,in_frame,len(points))
            assert visibility>.97,(cam.name,frame,visibility,blockers)
            reports.append({'frame':frame,'camera':cam.name,'sample_count':len(points),
                            'in_frame':in_frame,'visible':visible,'blockers':blockers,
                            'optical_height_above_nominal_surface_m':float(origin.z-scene.objects['NCELL_dalgona_frame'].location.z)})
        left,right=cameras
        relative=left.matrix_world.inverted()@right.matrix_world
        assert abs(relative.translation.x-C['baseline_m'])<1e-6
        assert abs(relative.translation.y)<1e-6 and abs(relative.translation.z)<1e-6
        # All points should lie on corresponding image rows in this parallel pair.
        vertical_errors=[];disparity_errors=[]
        for p in points:
            l=world_to_camera_view(scene,left,p);r=world_to_camera_view(scene,right,p)
            vertical_errors.append(abs(l.y-r.y)*HEIGHT)
            disparity_errors.append(abs((l.x-r.x)*WIDTH-FX*C['baseline_m']/l.z))
        assert max(vertical_errors)<.01
        assert max(disparity_errors)<.02,(max(disparity_errors),FX)
    return reports


# Build the complete cell first so the tool-only file can share exactly the same mount.
bpy.ops.wm.open_mainfile(filepath=str(ROOT/C['source_workcell']))
scene=bpy.context.scene;scene.name='Needle_V02_Workcell'
bpy.context.window.scene=scene
scene.frame_set(1)
robot=scene.objects['M1013'];tool=scene.objects['NCELL_Tool_Root']
tip=scene.objects['NCELL_needle_tip_actual'];flange=scene.objects['M1013_link_6']
tool.animation_data_clear();tool['compression_mm']=0
# v01 saved a static robot pose with its drivers removed; restore the six joint controls.
initial=np.array([scene.objects[f'M1013_link_{i}'].rotation_euler.z for i in range(1,7)])
robot.animation_data_clear()
for i,angle in enumerate(initial,1):
    joint=scene.objects[f'M1013_link_{i}'];joint.animation_data_clear()
    robot[f'J{i}_deg']=float(math.degrees(angle))
    f=joint.driver_add('rotation_euler',2);v=f.driver.variables.new();v.name='angle'
    v.targets[0].id=robot;v.targets[0].data_path=f'["J{i}_deg"]';f.driver.expression='angle*pi/180'
robot.update_tag();bpy.context.view_layer.update()
cameras=stereo_rig(scene,'NCELL')
root=scene.objects['NCELL_dalgona_frame'];surface=np.array(root.matrix_world.translation)
base=np.array(robot.matrix_world,dtype=float)
origins=[np.array(scene.objects[f'J{i}_origin'].matrix_basis,dtype=float) for i in range(1,7)]
tool_transform=np.array(flange.matrix_world.inverted()@tip.matrix_world,dtype=float)
fk,_=IK['forward_kinematics'](initial,origins,base,tool_transform)
assert np.linalg.norm(fk[:3,3]-np.array(tip.matrix_world.translation))<1e-5
center_camera=sum((o.matrix_world.translation for o in cameras),Vector())/2
offset=np.array(center_camera-tip.matrix_world.translation)
inspection=surface.copy();inspection[:2]-=offset[:2];inspection[2]+=C['inspection_tip_clearance_m']
work=surface+np.array([0,0,C['work_tip_clearance_m']])
raised_inspect=inspection.copy();raised_inspect[2]=surface[2]+C['transfer_tip_clearance_m']
raised_work=work.copy();raised_work[2]=surface[2]+C['transfer_tip_clearance_m']
# Horizontal transfer occurs only at the raised height; endpoint velocities are zero.
waypoints=[(1,inspection),(24,inspection),(36,raised_inspect),(60,raised_work),
           (84,work),(108,work),(132,raised_work),(156,raised_inspect),(168,inspection),(192,inspection)]
targets=[]
for frame in range(1,193):
    i=next((i for i in range(len(waypoints)-1) if waypoints[i][0]<=frame<=waypoints[i+1][0]),len(waypoints)-2)
    f0,p0=waypoints[i];f1,p1=waypoints[i+1];t=(frame-f0)/(f1-f0);t=t*t*(3-2*t)
    targets.append(p0+(p1-p0)*t)
targets=np.array(targets)
solutions,errors=IK['solve_path_ik'](targets,initial,origins,base,tool_transform)
for frame,angles in enumerate(solutions,1):
    for i,a in enumerate(angles,1):
        robot[f'J{i}_deg']=float(math.degrees(a))
        robot.keyframe_insert(data_path=f'["J{i}_deg"]',frame=frame)
linear_action(robot)
scene.frame_start=1;scene.frame_end=192
scene.timeline_markers.clear()
for frame,label in C['phases']:scene.timeline_markers.new(label,frame=frame)
scene['status']='Baked joint IK: inspect -> work pose (path pending) -> retract -> re-inspect; no contact dynamics'
scene['work_tip_clearance_m']=C['work_tip_clearance_m']
scene['inspection_tip_clearance_m']=C['inspection_tip_clearance_m']

# Check saved-rig evaluation across the complete cycle, not just the numeric IK solution.
actual_errors=[]
for frame,position in enumerate(targets,1):
    scene.frame_set(frame);robot.update_tag();bpy.context.view_layer.update()
    actual_errors.append(float(np.linalg.norm(np.array(tip.matrix_world.translation)-position)))
assert max(actual_errors)<.00005,max(actual_errors)
assert np.max(np.abs(np.diff(solutions,axis=0)))<math.radians(3)
candy=next(o for o in scene.objects if o.name.startswith('V02_REFERENCE_Dalgona'))
audit=optical_audit(scene,cameras,candy,[1,24,168,192])
scene.frame_set(1);bpy.context.view_layer.update()
optical_axis=cameras[0].matrix_world.to_3x3()@Vector((0,0,-1))
scan_tilt=math.degrees(math.acos(max(-1,min(1,optical_axis.dot(Vector((0,0,-1)))))))
assert scan_tilt<.1,scan_tilt
inspection_horizontal_offset=float(np.linalg.norm(np.array(tip.matrix_world.translation)[:2]-surface[:2]))
assert inspection_horizontal_offset>.075/2+.025

# Use shared-object scene tabs so users can select Left and Right without moving any camera.
left_scene,right_scene=make_view_scenes(scene)
setup_view(scene,(.43,0,.37),1.65,sensor=True)
for o in scene.objects:
    if o.type=='LIGHT':o.hide_set(False)
OUT.mkdir(parents=True)
save(OUT/'workcell.blend')

# Export a synchronized tool-only asset, retaining the v01 axial spring demonstration.
bpy.ops.wm.open_mainfile(filepath=str(ROOT/C['source_tool']))
assembly=bpy.data.scenes['Needle_V01_Assembly'];assembly.name='Needle_V02_Assembly'
bpy.context.window.scene=assembly
for s in list(bpy.data.scenes):
    if s!=assembly:bpy.data.scenes.remove(s)
members=set(assembly.objects)
for o in list(bpy.data.objects):
    if o not in members:bpy.data.objects.remove(o,do_unlink=True)
stereo_rig(assembly,'NE01')
setup_view(assembly,(.025,0,-.085),.36,sensor=False)
save(OUT/'needle_camera.blend')

assert all(hashlib.sha256((ROOT/C[k]).read_bytes()).hexdigest()==h for k,h in HASHES.items())
report={
    'units':'m','version':'v02','source_sha256':HASHES,'configuration':'config/tools/needle/needle_inspection.json',
    'source_spec':C['spec_source'],'baseline_m':C['baseline_m'],
    'resolution':[WIDTH,HEIGHT],'nominal_fov_deg':C['nominal_fov_deg'],
    'K':[[FX,0,WIDTH/2],[0,FY,HEIGHT/2],[0,0,1]],
    'pixel_aspect_for_blender':[1,FX/FY],'optics':C['intrinsics_status'],
    'camera_names':['D405_Left','D405_Right'],
    'tool_file':'needle_camera.blend','workcell_file':'workcell.blend',
    'phases':C['phases'],'frames':192,'fps':C['fps'],
    'max_ik_position_error_m':float(max(errors)),
    'max_evaluated_tcp_error_m':max(actual_errors),
    'max_joint_step_deg':float(np.rad2deg(np.max(np.abs(np.diff(solutions,axis=0))))),
    'inspection_optical_tilt_deg':scan_tilt,
    'inspection_needle_horizontal_offset_m':inspection_horizontal_offset,
    'visibility_samples':audit,
    'limitations':['Bracket is a visual mounting concept, not fabrication CAD.',
                  'No calibrated device intrinsics, distortion, sensor noise or hardware stereo-depth algorithm.',
                  'Kinematic trajectory respects imported joint limits; full collision and dynamics validation not performed.',
                  'Work phase holds 3 mm above nominal surface; cutting/path generation is pending.',
                  'Only the sampled top-surface region is checked for visibility; clamped edges can be occluded.']}
validation_keys=['max_ik_position_error_m','max_evaluated_tcp_error_m','max_joint_step_deg',
                 'inspection_optical_tilt_deg','inspection_needle_horizontal_offset_m','visibility_samples']
metadata={k:v for k,v in report.items() if k not in validation_keys}
metadata['validation_file']=C['validation_file']
(OUT/'asset_info.json').write_text(json.dumps(metadata,indent=2)+'\n')
RESULTS.mkdir(parents=True,exist_ok=True)
validation=ROOT/C['validation_file'];validation.parent.mkdir(parents=True,exist_ok=True)
validation.write_text(json.dumps({k:report[k] for k in validation_keys},indent=2)+'\n')
print(json.dumps({'saved':str(OUT),'max_tcp_error_m':max(actual_errors),'visibility':audit}))
