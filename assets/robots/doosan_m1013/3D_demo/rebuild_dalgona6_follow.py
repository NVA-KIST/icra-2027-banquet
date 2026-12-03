"""교체된 dalgona_markless 장면에서 새 홈 경로를 계산한다.

Blender에서 dalgona6가 배치된 장면을 연 상태로 실행한다.
기존 M1013 관절 키프레임과 경로 미리보기를 새 경로로 교체한다.
"""
import importlib.util
from pathlib import Path

import bpy
import numpy as np

DIRECTORY = Path(__file__).resolve().parent
ANCHORS = np.array([
    (190, 402), (202, 425), (222, 441), (249, 455), (278, 462),
    (307, 463), (336, 459), (359, 451), (377, 442), (393, 439),
    (401, 422), (416, 401), (430, 377), (441, 350), (448, 320),
    (448, 292), (443, 265), (437, 240), (427, 226), (415, 227),
    (403, 236), (396, 250), (379, 261), (358, 266), (344, 273),
    (338, 287), (325, 298), (311, 301), (300, 293), (287, 276),
    (271, 254), (253, 231), (235, 210), (219, 198), (203, 196),
    (188, 202), (176, 215), (169, 232), (169, 249), (179, 267),
    (192, 274), (204, 269), (207, 257), (199, 248), (194, 237),
    (199, 226), (209, 223), (219, 233), (235, 254), (253, 279),
    (270, 302), (282, 320), (283, 330), (274, 340), (256, 347),
    (244, 354), (238, 371), (226, 386), (211, 394), (198, 396),
], dtype=float)


def main():
    candy = bpy.data.objects['Dalgona_Groove_Up']
    # legacy 자산 폴더 이름 변경(dalgona_markless → 1115_standing_front37) 이전·이후 장면 모두 허용
    assert any(k in candy.get('source_obj', '') for k in ('dalgona_markless/final', '1115_standing_front37/final')), 'Load the replaced dalgona6 scene first'
    root = bpy.data.objects['M1013']
    # 관절 드라이버는 유지하고, 루트 객체의 기존 자세 키프레임만 해제한다.
    if root.animation_data:
        root.animation_data.action = None
    for i, angle in enumerate([0, 25, 65, 0, 90, 0], 1):
        root[f'J{i}_deg'] = float(angle)
    root.update_tag()
    bpy.context.view_layer.update()

    preview = bpy.data.collections.get('Groove Following • Preview')
    if preview:
        for obj in list(preview.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.collections.remove(preview)
    for text in list(bpy.data.texts):
        if text.name.startswith('GROOVE_FOLLOW_README'):
            bpy.data.texts.remove(text)

    spec = importlib.util.spec_from_file_location('groove_follow', DIRECTORY / 'build_groove_follow.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    # 원본 위쪽 이미지의 점을 현재 달고나의 Z 회전에 맞춰 변환한다.
    # 참조 이미지: 600px / 90mm, 오른쪽 +X, 위쪽 +Y.
    meters_per_pixel = module.REFERENCE_WIDTH_M / module.REFERENCE_SIZE_PX
    image_center = module.REFERENCE_SIZE_PX / 2
    local_offsets = np.column_stack((
        (ANCHORS[:, 0] - image_center) * meters_per_pixel,
        (image_center - ANCHORS[:, 1]) * meters_per_pixel,
        np.zeros(len(ANCHORS)),
    ))
    rotation = np.array(candy.matrix_world.to_3x3(), dtype=float)
    assert np.allclose(rotation[:, 2], [0, 0, 1], atol=1e-6), 'Candy must remain face-up'
    world_offsets = local_offsets @ rotation.T
    module.GROOVE_ANCHORS_PX = np.column_stack((
        image_center + world_offsets[:, 0] / meters_per_pixel,
        image_center - world_offsets[:, 1] / meters_per_pixel,
    ))
    module.OUTPUT_DIR = DIRECTORY
    for area in bpy.context.screen.areas if bpy.context.screen else []:
        if area.type == 'PROPERTIES':
            area.spaces.active.pin_id = None
            area.spaces.active.use_pin_id = False
    module.main()

    path = bpy.data.objects['Groove_Path_Approximate']
    path['source'] = 'Manual trace of groove_reference_dalgona6.png, transformed by candy rotation; approximate path on dalgona_markless'
    candy['clearance_to_needle_m'] = module.SURFACE_CLEARANCE_M
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(DIRECTORY / 'doosan_m1013_groove_follow.blend'))


def prepare_reference(config_path):
    """Replace the candy and render a calibrated orthographic image; no IK execution."""
    import json, math
    from mathutils import Matrix, Vector
    cfg_path=Path(config_path).resolve()
    cfg=json.loads(cfg_path.read_text())
    project=(cfg_path.parent/cfg.get('project_root','..')).resolve()
    output=project/cfg['output'];output.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(project/cfg['scene']))
    scene=bpy.context.scene;scene.frame_set(1)
    old=bpy.data.objects['Dalgona_Groove_Up'];xy=old.matrix_world.translation.copy()
    plate=bpy.data.objects.get('Worktable • Top plate')
    support_z=max((plate.matrix_world @ Vector(p)).z for p in plate.bound_box) if plate else xy.z-.003
    with bpy.data.libraries.load(str(project/cfg['candy']),link=False) as (source,target):
        target.objects=['Dalgona_pipeline_model']
    candy=target.objects[0];scene.collection.objects.link(candy)
    candy.parent=None;candy.matrix_world=Matrix.Rotation(-math.pi/2,4,'X')
    candy.location=(xy.x,xy.y,support_z+.003)
    bpy.data.objects.remove(old,do_unlink=True);candy.name='Dalgona_Groove_Up'
    candy['source_model']=cfg['candy'];candy['trajectory_status']='Image extraction review; no IK or contact validation'
    bpy.context.view_layer.update()
    zs=[(candy.matrix_world @ v.co).z for v in candy.data.vertices]
    assert abs(max(zs)-min(zs)-.006)<1e-5, (min(zs),max(zs))
    scene['trajectory_stage']='umbrella/1 replacement and image-path review only'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(project/cfg['assembly']))
    # A separate scene ensures the production assembly retains its materials and cameras.
    ref=bpy.data.scenes.new('Trajectory_Orthographic_Reference')
    obj=candy.copy();obj.data=candy.data.copy();ref.collection.objects.link(obj)
    obj.location=(0,0,0)
    for slot in obj.material_slots:
        mat=slot.material.copy();slot.material=mat
        nodes=mat.node_tree.nodes;photo=next(n for n in nodes if n.type=='TEX_IMAGE')
        emission=nodes.new('ShaderNodeEmission');mat.node_tree.links.new(photo.outputs['Color'],emission.inputs['Color'])
        mat.node_tree.links.new(emission.outputs[0],next(n for n in nodes if n.type=='OUTPUT_MATERIAL').inputs['Surface'])
    cam_data=bpy.data.cameras.new('Calibrated_Orthographic');cam=bpy.data.objects.new('Calibrated_Orthographic',cam_data);ref.collection.objects.link(cam)
    cam.location=(0,0,.2);cam.rotation_euler=(0,0,0);cam_data.type='ORTHO';cam_data.ortho_scale=cfg['reference_width_m'];cam_data.clip_start=.001;ref.camera=cam
    ref.render.engine='CYCLES';ref.cycles.samples=1;ref.render.film_transparent=True
    ref.view_settings.view_transform='Standard';ref.render.resolution_x=ref.render.resolution_y=cfg['reference_size_px'];ref.render.resolution_percentage=100
    ref.render.image_settings.file_format='PNG';ref.render.filepath=str(output/'reference.png')
    bpy.ops.render.render(write_still=True,scene=ref.name)
    meta={'image':'reference.png','size_px':cfg['reference_size_px'],'width_m':cfg['reference_width_m'],'meters_per_pixel':cfg['reference_width_m']/cfg['reference_size_px'],'pixel_convention':'pixel centers; +u right, +v down; local x=(u+0.5-N/2)*mpp, y=(N/2-v-0.5)*mpp','candy_local_to_world':[list(row) for row in Matrix.Translation(candy.location)],'source_model':cfg['candy'],'assembly':cfg['assembly'],'front_plane':'local +Z','stage':'review_only'}
    (output/'reference_calibration.json').write_text(json.dumps(meta,indent=2))
    print('REFERENCE_READY',output)


if __name__ == '__main__':
    import sys
    if '--prepare-config' in sys.argv:
        prepare_reference(sys.argv[sys.argv.index('--prepare-config')+1])
    else:
        main()
