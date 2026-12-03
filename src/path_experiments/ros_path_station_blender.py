"""Apply a measured camera-frame path to an existing station and bake six-joint IK."""
import argparse
import csv
import json
import math
import os
from pathlib import Path
import runpy
import sys
import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
p = argparse.ArgumentParser()
p.add_argument('--config', default=str(ROOT/'config/path/ros_path_station.json'))
p.add_argument('--shot', help='Render only one named still')
p.add_argument('--mode', choices=['build','stills','video','export'], default='build')
a = p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
C = json.loads(Path(a.config).read_text())
OUT = ROOT/C['output']
OUT.mkdir(parents=True, exist_ok=True)
BLEND = OUT/'station_path.blend'

def save_json(path, value):
    path.write_text(json.dumps(value, indent=2)+'\n')

def camera(name, position, target, scale):
    data = bpy.data.cameras.new(name)
    data.type='ORTHO'; data.ortho_scale=scale; data.clip_start=.001; data.clip_end=100
    obj=bpy.data.objects.new(name,data); scene.collection.objects.link(obj)
    obj.location=position; obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
    return obj

def material(name, color, emission=0):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(*color,1)
    bs.inputs['Roughness'].default_value=.7
    bs.inputs['Emission Color'].default_value=(*color,1); bs.inputs['Emission Strength'].default_value=emission
    return m

def curve(name, points, radius, mat):
    data=bpy.data.curves.new(name,'CURVE');data.dimensions='3D';data.bevel_depth=radius;data.bevel_resolution=2
    sp=data.splines.new('POLY');sp.points.add(len(points)-1)
    for v,co in zip(sp.points,points):v.co=(*co,1)
    obj=bpy.data.objects.new(name,data);scene.collection.objects.link(obj);data.materials.append(mat)
    obj['meaning']='Visualization overlay, not physical raised groove';return obj

if a.mode=='build':
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/C['source_blend']))
    scene=bpy.data.scenes['Robot_Station'];bpy.context.window.scene=scene;scene.frame_set(84);bpy.context.view_layer.update()
    robot=scene.objects['M1013'];tip=scene.objects['NCELL_needle_tip_actual']
    initial=np.array([scene.objects[f'M1013_link_{i}'].rotation_euler.z for i in range(1,7)])
    origins=[np.array(scene.objects[f'J{i}_origin'].matrix_basis) for i in range(1,7)]
    base=np.array(robot.matrix_world)
    tool=np.array(scene.objects['M1013_link_6'].matrix_world.inverted() @ tip.matrix_world)
    surface=np.array(scene.objects['NCELL_dalgona_frame'].matrix_world.translation)
    # Place ideal optical origins in front of the simplified solid housing.
    for name in ['D405_Left','D405_Right']:
        cam=scene.objects[name];cam.location+=cam.rotation_euler.to_matrix() @ Vector((0,0,-.006))
        cam['experimental_optical_origin_adjustment_m']=.006
    bpy.context.view_layer.update()
    optical_offset=np.mean([np.array(scene.objects[n].matrix_world.translation) for n in ['D405_Left','D405_Right']],axis=0)-np.array(tip.matrix_world.translation)
    cap=ROOT/C['capture']; pathdir=ROOT/C['path']
    depth=np.load(sorted(cap.glob('depth/*.npy'))[0]) if (cap/'depth').exists() else np.load(sorted(cap.glob('*depth*.npy'))[0])
    cal=json.loads((cap/'calibration.json').read_text());k=cal['left']
    metrics=json.loads((pathdir/'frame_000/metrics.json').read_text());uv0=np.array(metrics['center_px'])
    raw=np.genfromtxt(pathdir/'path_camera_m.csv',delimiter=',',names=True)
    measured=np.stack([raw[n] for n in ['x_m','y_m','z_m']],axis=1)
    def unproject(uv):
        uv=np.asarray(uv);u=uv[:,0];v=uv[:,1];x=np.floor(u).astype(int);y=np.floor(v).astype(int)
        dx=u-x;dy=v-y
        z=depth[y,x]*(1-dx)*(1-dy)+depth[y,x+1]*dx*(1-dy)+depth[y+1,x]*(1-dx)*dy+depth[y+1,x+1]*dx*dy
        assert np.isfinite(z).all()
        return np.stack([(u-k['cx'])*z/k['fx'],(v-k['cy'])*z/k['fy'],z],axis=1)
    yy,xx=np.mgrid[-65:66:4,-65:66:4];inlier=xx**2+yy**2<65**2
    cloud=unproject(np.column_stack([xx[inlier],yy[inlier]])+uv0)
    _,_,vh=np.linalg.svd(cloud-cloud.mean(0),full_matrices=False);normal=vh[-1]
    if normal[2]>0:normal=-normal
    ex=np.array([1.,0,0]);ex-=normal*np.dot(ex,normal);ex/=np.linalg.norm(ex)
    ey=np.cross(normal,ex);basis=np.column_stack([ex,ey,normal]);origin=unproject(uv0[None])[0]
    def world(points):return (points-origin)@basis+surface
    mapped=world(measured);target_path=mapped+[0,0,C['clearance_m']]
    transform=np.eye(4);transform[:3,:3]=basis.T;transform[:3,3]=surface-basis.T@origin
    save_json(OUT/'registration.json',{'world_from_camera':transform.tolist(),'scale':1,'scope':C['scope'],'source_path':str(pathdir/'path_camera_m.csv'),'surface_origin_world_m':surface.tolist(),'camera_origin_m':origin.tolist()})
    np.savetxt(OUT/'path_world_m.csv',np.column_stack([mapped,target_path]),delimiter=',',header='surface_x,surface_y,surface_z,tcp_x,tcp_y,tcp_z',comments='')
    # Measured RGB-D surface; no invented groove-bottom depth.
    old=scene.objects['V02_REFERENCE_Dalgona_Umbrella_UP'];bpy.data.objects.remove(old,do_unlink=True)
    nr,nt=64,256
    uv=[uv0]
    for r in np.linspace(1/nr,1,nr):
        uv.extend(uv0+C['cookie_radius_px']*r*np.column_stack([np.cos(np.arange(nt)*2*np.pi/nt),np.sin(np.arange(nt)*2*np.pi/nt)]))
    uv=np.array(uv);verts=world(unproject(uv));faces=[]
    for j in range(nt):faces.append((0,1+(j+1)%nt,1+j))
    for ring in range(nr-1):
        s=1+ring*nt;t=s+nt
        for j in range(nt):n=(j+1)%nt;faces.append((s+j,s+n,t+n,t+j))
    topcount=len(verts);rim=verts[-nt:].copy();rim[:,2]=surface[2]-.006;verts=np.vstack([verts,rim])
    for j in range(nt):n=(j+1)%nt;faces.append((topcount-nt+j,topcount-nt+n,topcount+n,topcount+j))
    faces.append(tuple(range(topcount,topcount+nt)))
    mesh=bpy.data.meshes.new('Measured_Cookie_Surface');mesh.from_pydata(verts.tolist(),[],faces);mesh.update()
    candy=bpy.data.objects.new('Measured_Dalgona_RGBD',mesh);scene.collection.objects.link(candy)
    mat=material('Measured_Dalgona_Photo',(.65,.3,.08));tex=mat.node_tree.nodes.new('ShaderNodeTexImage')
    files=sorted(cap.glob('left/*.png')) if (cap/'left').exists() else sorted(cap.glob('*left*.png'))
    tex.image=bpy.data.images.load(str(files[0]));tex.image.pack();mat.node_tree.links.new(tex.outputs['Color'],mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
    mesh.materials.append(mat);uvall=np.vstack([uv,uv[-nt:]]);layer=mesh.uv_layers.new(name='Captured_Left_UV')
    for poly in mesh.polygons:
        for li,vi in zip(poly.loop_indices,poly.vertices):layer.data[li].uv=(uvall[vi,0]/cal['width'],1-uvall[vi,1]/cal['height'])
    candy['scope']='Captured RGB texture and measured depth surface; disk boundary approximated by 95 px radius; no groove relief claimed.'
    curve('Measured_Path_Overlay',mapped+[0,0,.0004],.00012,material('Path_Cyan',(0,.8,1),.7))
    camera('Dalgona_Closeup',surface+np.array([.10,-.13,.16]),surface,.12)
    camera('Dalgona_Top',surface+np.array([0,0,.06]),surface,.15)
    inspect=surface.copy();inspect[:2]-=optical_offset[:2];inspect[2]+=C['inspection_height_m']
    safez=max(float(mapped[:,2].max())+.012,surface[2]+C['transfer_height_m'])
    targets=[];phases=[];events=[]
    def hold(point,n,label):
        for _ in range(n):targets.append(np.array(point));phases.append(label)
    def move(point,label):
        start=targets[-1].copy()
        for t in np.linspace(0,1,C['transition_frames']+1)[1:]:
            s=t*t*(3-2*t);targets.append(start*(1-s)+np.array(point)*s);phases.append(label)
    def raised(pt):return np.array([pt[0],pt[1],safez])
    hold(inspect,C['hold_frames'],'initial_inspection');events.append({'frame':1,'phase':'initial_inspection','camera':'D405_Left'})
    move(raised(inspect),'lift');move(raised(target_path[0]),'transfer');move(target_path[0],'approach')
    for quarter,idxs in enumerate(np.array_split(np.arange(len(target_path)),4)):
        for idx in idxs:hold(target_path[idx],1,f'trace_{quarter+1}')
        events.append({'frame':len(targets),'phase':f'trace_{quarter+1}','path_index':int(idxs[-1])})
        move(raised(targets[-1]),'retract');move(raised(inspect),'inspection_transfer');move(inspect,'inspection_approach')
        hold(inspect,C['hold_frames'],f'inspection_{quarter+1}');events.append({'frame':len(targets),'phase':f'inspection_{quarter+1}','camera':'D405_Left'})
        if quarter<3:
            nxt=target_path[int(idxs[-1])+1];move(raised(inspect),'lift');move(raised(nxt),'return');move(nxt,'approach')
    ik=runpy.run_path(str(ROOT/'assets/robots/doosan_m1013/3D_demo/build_groove_follow.py'))
    solutions,errors=ik['solve_path_ik'](np.array(targets),initial,origins,base,tool)
    robot.animation_data_clear();scene.frame_start=1;scene.frame_end=len(targets);scene.render.fps=C['fps']
    for frame,q in enumerate(solutions,1):
        for i,angle in enumerate(q,1):robot[f'J{i}_deg']=math.degrees(angle);robot.keyframe_insert(data_path=f'["J{i}_deg"]',frame=frame)
    for layer in robot.animation_data.action.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                for fc in cb.fcurves:
                    for key in fc.keyframe_points:key.interpolation='LINEAR'
    actual=[];camera_visibility=[]
    from bpy_extras.object_utils import world_to_camera_view
    for frame,target in enumerate(targets,1):
        scene.frame_set(frame);robot.update_tag();bpy.context.view_layer.update();actual.append(np.array(tip.matrix_world.translation))
    actual=np.array(actual);err=np.linalg.norm(actual-np.array(targets),axis=1)
    assert err.max()<.0001,err.max()
    for e in events:
        if 'inspection' not in e['phase']:continue
        scene.frame_set(e['frame']);robot.update_tag();bpy.context.view_layer.update()
        cam=scene.objects['D405_Left'];inside=0;clear=0;graph=bpy.context.evaluated_depsgraph_get()
        for pt in mapped[::4]:
            ndc=world_to_camera_view(scene,cam,Vector(pt));inside+=int(0<ndc.x<1 and 0<ndc.y<1 and ndc.z>0)
            ray=Vector(pt)-cam.matrix_world.translation
            hit,loc,_,_,obj,_=scene.ray_cast(graph,cam.matrix_world.translation,ray.normalized(),distance=ray.length+.002)
            
            clear+=int(hit and obj.name in [candy.name, 'Measured_Path_Overlay'])
        camera_visibility.append({'frame':e['frame'],'inside_fraction':inside/len(mapped[::4]),'unoccluded_fraction':clear/len(mapped[::4])})
    assert min(v['inside_fraction'] for v in camera_visibility)>.95
    assert min(v['unoccluded_fraction'] for v in camera_visibility)>.95,camera_visibility
    with (OUT/'trajectory.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['frame','phase','target_x','target_y','target_z','actual_x','actual_y','actual_z']+[f'j{i}_rad' for i in range(1,7)])
        for j,(target,act,q) in enumerate(zip(targets,actual,solutions)):w.writerow([j+1,phases[j],*target,*act,*q])
    report={'frames':len(targets),'fps':C['fps'],'duration_s':len(targets)/C['fps'],'max_tcp_error_mm':float(err.max()*1000),'max_joint_step_deg':float(np.abs(np.diff(solutions,axis=0)).max()*180/np.pi),'path_length_mm':float(np.linalg.norm(np.diff(mapped,axis=0),axis=1).sum()*1000),'inspection_visibility':camera_visibility,'events':events,'scope':C['scope']}
    save_json(OUT/'motion_validation.json',report)
    scene['experiment_scope']=C['scope'];scene.camera=scene.objects['Station_Overview'];scene.frame_set(1)
    for s in bpy.data.scenes:s.frame_start=1;s.frame_end=len(targets);s.render.fps=C['fps']
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND));print('BUILD_VALIDATED',json.dumps(report),flush=True)
else:
    bpy.ops.wm.open_mainfile(filepath=str(BLEND));scene=bpy.data.scenes['Robot_Station'];bpy.context.window.scene=scene
    report=json.loads((OUT/'motion_validation.json').read_text())
    if a.mode=='export':
        folder=OUT/'isaacsim';folder.mkdir(exist_ok=True)
        runpy.run_path(str(ROOT/'src/assets/export_scene_usd.py'))['export_scene_usd'](folder/'station_path.usdc')
    else:
        folder=OUT/'blender';folder.mkdir(exist_ok=True)
        scene.render.engine='CYCLES';scene.cycles.device=os.environ.get('ROS_PATH_RENDER_DEVICE','GPU');scene.cycles.samples=16;scene.cycles.use_denoising=True
        if scene.cycles.device=='GPU':
            prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='CUDA';prefs.get_devices()
            for d in prefs.devices:d.use=(d.type=='CUDA')
        scene.render.use_persistent_data=True
        scene.render.image_settings.file_format='PNG';scene.render.resolution_percentage=100
        shots=[('overview','Station_Overview',110),('dalgona_path','Dalgona_Top',1),('dalgona_work','Dalgona_Closeup',110),('zed_left','ZED_Left',1),('zed_right','ZED_Right',1),('zed_work','ZED_Left',110),('wrist_inspection','D405_Left',1),('wrist_reinspection','D405_Left',report['events'][2]['frame'])]
        for name,cam,frame in shots if a.mode=='stills' else []:
            if a.shot and name!=a.shot:continue
            scene.camera=scene.objects[cam];scene.frame_set(frame);scene.objects['M1013'].update_tag();bpy.context.view_layer.update()
            scene.render.resolution_x=1600;scene.render.resolution_y=900;scene.render.filepath=str(folder/(name+'.png'));bpy.ops.render.render(write_still=True)
        if a.mode=='video':
            # A bright presentation panel; source station assets remain untouched.
            if C.get('video_backdrop_color'):
                material=bpy.data.materials.get('Backdrop matte panel')
                if material:
                    material.diffuse_color=C['video_backdrop_color']
                    for node in material.node_tree.nodes:
                        if node.type=='BSDF_PRINCIPLED':node.inputs['Base Color'].default_value=C['video_backdrop_color']
            scene.cycles.samples=8
            scene.render.engine=C.get('video_engine','CYCLES')
            if scene.render.engine=='BLENDER_EEVEE':scene.eevee.taa_render_samples=C.get('video_samples',32)
            for name,cam in [(n,c) for n,c in [('overview','Station_Overview'),('dalgona','Dalgona_Closeup'),('zed_left','ZED_Left'),('wrist','D405_Left')] if n in C.get('video_views',['overview','dalgona','zed_left','wrist'])]:
                dest=folder/'frames'/name;dest.mkdir(parents=True,exist_ok=True);scene.camera=scene.objects[cam]
                scene.render.resolution_x=C['video_width'];scene.render.resolution_y=C['video_height']
                for seq,frame in enumerate(range(1,scene.frame_end+1,C['video_stride'])):
                    image=dest/f'{seq:05d}.png'
                    if image.exists():
                        with image.open('rb') as saved:
                            saved.seek(-12,2); valid=saved.read()==b'\x00\x00\x00\x00IEND\xaeB`\x82'
                        if valid:continue
                    scene.frame_set(frame);scene.objects['M1013'].update_tag();bpy.context.view_layer.update();scene.render.filepath=str(image);bpy.ops.render.render(write_still=True)
                    if seq%20==0:print('VIDEO_PROGRESS',name,seq,frame,flush=True)
