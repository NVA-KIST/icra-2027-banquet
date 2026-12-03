#!/usr/bin/env python3
"""Open the assembled booth in Isaac Sim; optionally capture and validate it.

Run with Isaac Sim's python.sh, not system Python.
Default: visible GUI. --headless --capture: verify and exit after captures.
"""
import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path
import time

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--config', type=Path, default=ROOT / 'config/booth/banquet_booth.json')
parser.add_argument('--headless', action='store_true')
parser.add_argument('--capture', action='store_true')
parser.add_argument('--video', action='store_true', help='Render the configured full-booth timeline to embedded H.264 MP4')
parser.add_argument('--ffmpeg', default=shutil.which('ffmpeg'))
parser.add_argument('--keep-open', action='store_true')
args, unknown = parser.parse_known_args()
C = json.loads(args.config.read_text())
for proc in Path('/proc').iterdir():
    if not proc.name.isdigit() or int(proc.name) == os.getpid():
        continue
    try:
        executable = (proc / 'cmdline').read_bytes().split(b'\0')[0].decode()
    except (OSError, UnicodeError):
        continue
    if Path(executable).name == 'blender' or '/isaacsim/kit/' in executable:
        raise RuntimeError(f'Close the existing Blender/Isaac Sim process first: {proc.name}')
if args.video and not args.ffmpeg:
    parser.error('--video requires --ffmpeg PATH or ffmpeg on PATH')
source = ROOT / C['usd_dir'] / 'banquet.usdc'
stage_file = source.with_name('banquet_isaac.usda')
output = ROOT / C['output_dir'] / 'isaacsim'
output.mkdir(parents=True, exist_ok=True)
if not source.exists():
    raise FileNotFoundError('Build the booth first: ' + str(source))

from isaacsim import SimulationApp
app = SimulationApp({'headless': args.headless, 'width': 1600, 'height': 900,
                     'window_width': 1600, 'window_height': 1000,
                     'renderer': 'RayTracedLighting', 'anti_aliasing': 3, 'limit_cpu_threads': 8})
import carb
import omni.usd
import omni.timeline
from pxr import Usd, UsdGeom, UsdLux, UsdPhysics, Sdf, Gf
from omni.kit.viewport.utility import get_active_viewport

settings = carb.settings.get_settings()
settings.set('/rtx/rendermode', 'RayTracedLighting')
settings.set('/rtx/post/tonemap/op', 4)
settings.set('/rtx/post/tonemap/filmIso', 100.0)
settings.set('/rtx/post/tonemap/whitepoint', 6500.0)
settings.set('/rtx/post/aa/op', 3)

# A small integration layer keeps the exported Blender source separate.
if not stage_file.exists():
    stage = Usd.Stage.CreateNew(str(stage_file))
    stage.GetRootLayer().subLayerPaths = ['banquet.usdc']
    stage.SetDefaultPrim(stage.GetPrimAtPath('/World'))
    UsdGeom.SetStageMetersPerUnit(stage, 1)
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
    stage.SetStartTimeCode(1)
    stage.SetEndTimeCode(C['frames'])
    stage.SetTimeCodesPerSecond(C['fps'])
    stage.SetFramesPerSecond(C['fps'])
    physics = UsdPhysics.Scene.Define(stage, '/World/PhysicsScene')
    physics.CreateGravityDirectionAttr(Gf.Vec3f(0, 0, -1))
    physics.CreateGravityMagnitudeAttr(9.81)
    # Floor collider only: robot links retain authored kinematic transforms.
    for prim in stage.Traverse():
        if prim.IsA(UsdGeom.Mesh) and 'Booth_Floor' in str(prim.GetPath()):
            UsdPhysics.CollisionAPI.Apply(prim)
    dome = UsdLux.DomeLight.Define(stage, '/World/Isaac_Ambient')
    dome.CreateIntensityAttr(180)
    dome.CreateColorAttr(Gf.Vec3f(.65, .73, 1))
    stage.GetRootLayer().customLayerData = {'scope': C['assumptions'], 'source': 'Blender assembly; adopted project assets'}
    stage.GetRootLayer().Save()

# Restore orthographic view cameras omitted by Blender's USD camera exporter.
stage = Usd.Stage.Open(str(stage_file))
for prim in stage.Traverse():
    if prim.IsA(UsdGeom.Mesh) and 'Booth_Floor' in str(prim.GetPath()):
        UsdPhysics.CollisionAPI.Apply(prim)
dome = UsdLux.DomeLight.Define(stage, '/World/Isaac_Ambient')
dome.CreateIntensityAttr(400)
dome.CreateColorAttr(Gf.Vec3f(.9, .93, 1))
key = UsdLux.RectLight.Define(stage, '/World/Isaac_Key')
key.CreateWidthAttr(7)
key.CreateHeightAttr(3)
key.CreateIntensityAttr(1600)
key.CreateColorAttr(Gf.Vec3f(1, .94, .87))
xf = UsdGeom.Xformable(key)
xf.ClearXformOpOrder()
xf.AddTransformOp().Set(Gf.Matrix4d().SetLookAt(Gf.Vec3d(-1, -3, 4.5), Gf.Vec3d(.2, 0, .6), Gf.Vec3d(0, 0, 1)).GetInverse())
score_light = UsdLux.DiskLight.Define(stage, '/World/Isaac_Scoring_Light')
score_light.CreateRadiusAttr(.055)
score_light.CreateIntensityAttr(14000)
score_light.CreateColorAttr(Gf.Vec3f(1, .96, .9))
xf = UsdGeom.Xformable(score_light)
xf.ClearXformOpOrder()
xf.AddTranslateOp().Set(Gf.Vec3d(C['scoring_offset_m'][0] - .06, C['scoring_offset_m'][1] - .03, 1.18))
for entry in json.loads(source.with_suffix('.cameras.json').read_text()):
    if entry['projection'] != 'ORTHO':
        continue
    cam = UsdGeom.Camera.Define(stage, '/World/' + entry['name'] + '/Camera')
    cam.CreateProjectionAttr(UsdGeom.Tokens.orthographic)
    cam.CreateHorizontalApertureAttr(entry['ortho_scale'] * 10)
    cam.CreateVerticalApertureAttr(entry['ortho_scale'] * 10 / entry['aspect'])
    cam.CreateClippingRangeAttr(Gf.Vec2f(*entry['clip']))
for case in C['scoring_cases']:
    prim = stage.GetPrimAtPath('/World/Score_Dalgona_' + case['sample'])
    visibility = UsdGeom.Imageable(prim).CreateVisibilityAttr()
    for frame in range(1, C['frames'] + 1):
        visible = case['first_frame'] <= frame <= case['last_frame']
        visibility.Set(UsdGeom.Tokens.inherited if visible else UsdGeom.Tokens.invisible, frame)
    # Hidden Blender objects can carry stale dependency-graph transforms on export.
    position = Gf.Vec3d(C['scoring_offset_m'][0] - .06, C['scoring_offset_m'][1] - .03, C['scoring_offset_m'][2] + .828)
    prim.GetAttribute('xformOp:translate').Set(position)
stage.GetRootLayer().Save()

print('ISAAC_OPENING_STAGE', flush=True)
context = omni.usd.get_context()
assert context.open_stage(str(stage_file)), 'Failed to open USD stage'
print('ISAAC_STAGE_OPENED', flush=True)
for _ in range(20):
    app.update()
deadline = time.monotonic() + 180
while context.get_stage_loading_status()[2] > 0 and time.monotonic() < deadline:
    app.update()
print('ISAAC_STAGE_SETTLED', flush=True)
stage = context.get_stage()
cameras = [p for p in stage.Traverse() if p.IsA(UsdGeom.Camera)]
def camera_path(name):
    matches = [p for p in cameras if p.GetName() == name or name in str(p.GetPath()).split('/')]
    if len(matches) != 1:
        raise ValueError((name, [str(p.GetPath()) for p in matches]))
    return str(matches[0].GetPath())

front = camera_path('Booth_Front')
viewport = get_active_viewport()
if viewport:
    viewport.set_active_camera(front)
    viewport.set_texture_resolution((1600, 900))
timeline = omni.timeline.get_timeline_interface()
timeline.set_start_time(1 / C['fps'])
timeline.set_end_time(C['frames'] / C['fps'])
timeline.set_current_time(1 / C['fps'])
timeline.set_looping(True)
animated = [str(p.GetPath()) for p in stage.Traverse()
            if any(a.GetNumTimeSamples() > 1 for a in p.GetAttributes())]
report = {'stage': str(stage_file.relative_to(ROOT)), 'source': str(source.relative_to(ROOT)),
          'isaac_version': (Path(os.environ['ISAAC_PATH']) / 'VERSION').read_text().strip(),
          'meters_per_unit': UsdGeom.GetStageMetersPerUnit(stage), 'up_axis': UsdGeom.GetStageUpAxis(stage),
          'prims': sum(1 for _ in stage.Traverse()), 'camera_paths': [str(p.GetPath()) for p in cameras],
          'animated_prim_count': len(animated), 'scope': C['assumptions'], 'captures': []}
assert len(animated) > 10
assert UsdGeom.GetStageMetersPerUnit(stage) == 1
print('BANQUET_ISAAC_STAGE_READY', json.dumps(report), flush=True)

if args.capture or args.video:
    import numpy as np
    from PIL import Image
    import omni.replicator.core as rep
    rep.orchestrator.set_capture_on_play(False)
    product = rep.create.render_product(front, (1600, 900))
    rgb = rep.AnnotatorRegistry.get_annotator('rgb')
    rgb.attach([product])
    depth = rep.AnnotatorRegistry.get_annotator('distance_to_camera')
    depth.attach([product])
    def read_pixels():
        pixels = np.array(rgb.get_data())
        distances = np.asarray(depth.get_data())
        assert pixels.ndim == 3 and pixels.shape[:2] == distances.shape[:2]
        pixels = pixels[:, :, :3].copy()
        background = ~np.isfinite(distances) | (distances <= 0) | (distances > 1000)
        pixels[background] = C.get('video', {}).get('background_rgb', [185, 187, 189])
        return pixels
    for _ in range(200):
        app.update()
    shots = [('front_inspection', 'Booth_Front', 1), ('work_pose', 'Booth_Front', 84),
             ('overview', 'Booth_Overview', 84), ('reinspection', 'Booth_Front', 168),
             ('scoring_umbrella', 'Score_Evaluation_Camera', 1),
             ('scoring_star', 'Score_Evaluation_Camera', 84),
             ('scoring_circle', 'Score_Evaluation_Camera', 168)]
    if not args.capture:
        shots = []
    for name, cam_name, frame in shots:
        cam = camera_path(cam_name)
        stage.GetPrimAtPath(product.path).GetRelationship('camera').SetTargets([Sdf.Path(cam)])
        if viewport:
            viewport.set_active_camera(cam)
        timeline.set_current_time(frame / C['fps'])
        for _ in range(40):
            app.update()
        rep.orchestrator.step(rt_subframes=8, delta_time=0.0, pause_timeline=True)
        pixels = read_pixels()
        assert pixels.ndim == 3 and pixels.shape[0] > 0, (name, pixels.shape)
        mean = float(pixels[:, :, :3].mean())
        assert 15 < mean < 230, (name, mean)
        destination = output / (name + '.png')
        Image.fromarray(pixels).save(destination)
        report['captures'].append({'name': name, 'camera': cam, 'frame': frame, 'rgb_mean': mean,
                                   'file': str(destination.relative_to(ROOT))})
        print('ISAAC_CAPTURE_SAVED', name, mean, flush=True)
    if args.video:
        video = C['video']
        width, height = video['resolution']
        cam = camera_path(video['camera'])
        rgb.detach([product]); depth.detach([product]); product.destroy()
        product = rep.create.render_product(cam, (width, height))
        rgb.attach([product]); depth.attach([product])
        if viewport:
            viewport.set_active_camera(cam)
        for _ in range(40):
            app.update()
        destination = output / video['filename']
        assert destination.suffix == '.mp4' and destination.name == video['filename']
        command = [args.ffmpeg, '-y', '-loglevel', 'warning', '-f', 'rawvideo',
                   '-pix_fmt', 'rgb24', '-s', f'{width}x{height}', '-r', str(C['fps']),
                   '-i', 'pipe:0', '-an', '-c:v', 'libx264', '-preset', 'medium',
                   '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(destination)]
        encoder = subprocess.Popen(command, stdin=subprocess.PIPE)
        try:
            for frame in range(1, C['frames'] + 1):
                timeline.set_current_time(frame / C['fps'])
                for _ in range(3):
                    app.update()
                rep.orchestrator.step(rt_subframes=video.get('subframes', 4), delta_time=0.0, pause_timeline=True)
                pixels = read_pixels()
                encoder.stdin.write(pixels.tobytes())
                if frame in [1, 84, 168]:
                    Image.fromarray(pixels).save(output / f'video_frame_{frame:03}.jpg')
                if frame % 24 == 0:
                    print('ISAAC_VIDEO_FRAME', frame, C['frames'], flush=True)
        finally:
            encoder.stdin.close()
            returncode = encoder.wait()
        assert returncode == 0, returncode
        report['video'] = {'file': str(destination.relative_to(ROOT)), 'frames': C['frames'],
                           'fps': C['fps'], 'resolution': [width, height], 'camera': cam,
                           'background_rgb': video.get('background_rgb', [185, 187, 189])}
    rgb.detach([product]); depth.detach([product]); product.destroy()

timeline.set_current_time(1 / C['fps'])
if viewport:
    viewport.set_active_camera(front)
# Persist startup viewport selection in the integration layer.
layer_data = dict(stage.GetRootLayer().customLayerData)
layer_data['cameraSettings'] = {'boundCamera': front}
stage.GetRootLayer().customLayerData = layer_data
stage.GetRootLayer().Save()
report_name = 'validation.json' if args.capture or args.video else 'preview_validation.json'
(output / report_name).write_text(json.dumps(report, indent=2) + '\n')
print('BANQUET_ISAAC_VERIFIED', flush=True)
if args.keep_open or not (args.capture or args.video):
    while app.is_running():
        app.update()
else:
    app.close()
