"""Export selected scenes as standalone files without modifying the source.

Use scripts/assets/build_asset.py --export-scenes config/<profile>.json.
Each output opens on its chosen scene and retains its cameras and animation.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]


def configure_view(active, profile):
    """Configure the selected camera and saved UI without altering model geometry."""
    bpy.context.window.scene = active
    if profile.get('active_camera'):
        camera = active.objects[profile['active_camera']]
        if camera.type != 'CAMERA':
            raise ValueError(f'Not a camera: {camera.name}')
        active.camera = camera
        camera.hide_set(False)
        camera.data.display_size = profile.get('camera_display_size', .035)
        camera.show_in_front = True
        for obj in active.objects:
            obj.select_set(False)
            if obj.type in {'LIGHT', 'CAMERA'} and obj != camera:
                obj.hide_set(True)  # Viewport helpers only; lights still render.
        camera.select_set(True)
        bpy.context.view_layer.objects.active = camera
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type != 'VIEW_3D':
                continue
            space = area.spaces.active
            space.use_local_camera = False
            space.clip_start = .0001
            space.clip_end = 100
            space.region_3d.view_location = profile['view_target']
            space.region_3d.view_distance = profile['view_distance']
            space.region_3d.view_rotation = Vector(profile.get('view_direction', [.9,-1.8,.9])).to_track_quat('Z','Y')
            modes = space.region_3d.bl_rna.properties['view_perspective'].enum_items
            desired = 'CAMERA' if profile.get('open_in_camera_view') else 'PERSP'
            space.region_3d.view_perspective = next(i.identifier for i in modes if i.identifier == desired)
            space.region_3d.view_camera_zoom = 0
            space.region_3d.view_camera_offset = (0, 0)
            space.lock_camera = False
            space.overlay.show_overlays = True
            space.overlay.show_extras = bool(profile.get('show_camera_helpers'))
            space.overlay.show_relationship_lines = False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', required=True, type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    config = json.loads(args.config.read_text())
    source = (ROOT / config['source']).resolve()
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    outputs = [(ROOT / p['output']).resolve() for p in config['exports']]
    if len(set(outputs)) != len(outputs):
        raise ValueError('Each export must have a distinct output')
    for path in outputs:
        if path == source or path.exists():
            raise FileExistsError(f'Refusing to overwrite: {path}')
    for profile, output in zip(config['exports'], outputs):
        bpy.ops.wm.open_mainfile(filepath=str(source))
        keep = [bpy.data.scenes[name] for name in profile['scenes']]
        active = bpy.data.scenes[profile['active_scene']]
        assert active in keep
        bpy.context.window.scene = active
        for scene in list(bpy.data.scenes):
            if scene not in keep:
                bpy.data.scenes.remove(scene)
        # Exclude physical subassemblies and their descendants, even when a
        # child label or part belongs to a different collection.
        remove = set()
        for name in profile.get('exclude_collections', []):
            collection = bpy.data.collections.get(name)
            if collection is None:
                raise ValueError(f'Excluded collection not found: {name}')
            remove.update(collection.all_objects)
        pending = list(remove)
        while pending:
            for child in pending.pop().children:
                if child not in remove:
                    remove.add(child)
                    pending.append(child)
        for obj in remove:
            bpy.data.objects.remove(obj, do_unlink=True)
        for scene in keep:
            scene.use_fake_user = True
            if profile.get('render_output_dir'):
                scene.render.filepath = str(ROOT / profile['render_output_dir']) + '/'
        members = set(o for scene in keep for o in scene.objects)
        for obj in members:
            if obj.parent is not None and obj.parent not in members:
                raise ValueError(f'Parent outside exported scenes: {obj.name}')
        for obj in list(bpy.data.objects):
            if obj not in members:
                bpy.data.objects.remove(obj, do_unlink=True)
        for image in bpy.data.images:
            if image.source == 'FILE' and image.filepath and not image.packed_file:
                image.pack()
        active.frame_set(profile.get('frame', 1))
        configure_view(active, profile)
        output.parent.mkdir(parents=True, exist_ok=True)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(output))
        assert hashlib.sha256(source.read_bytes()).hexdigest() == source_hash
        print(json.dumps({'output':str(output),'scenes':[s.name for s in keep],
                          'active_scene':active.name,'camera':active.camera.name if active.camera else None,
                          'objects':len(members)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
