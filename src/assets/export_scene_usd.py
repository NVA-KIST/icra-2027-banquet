"""Export a presentation scene with beveled curves and text as portable meshes.

Call inside an isolated Blender process after saving its .blend source.
"""
import bpy
import json
from pathlib import Path


def export_scene_usd(destination):
    scene = bpy.context.scene
    scene.frame_set(1)
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    for obj in list(scene.objects):
        if obj.type not in {'FONT', 'CURVE'}:
            continue
        mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(graph), preserve_all_data_layers=True, depsgraph=graph)
        replacement = bpy.data.objects.new(obj.name + '_Mesh', mesh)
        for collection in obj.users_collection:
            collection.objects.link(replacement)
        replacement.matrix_world = obj.matrix_world
        name = obj.name
        bpy.data.objects.remove(obj, do_unlink=True)
        replacement.name = name
    kwargs = dict(filepath=str(destination), export_animation=True,
                  export_materials=True, export_textures_mode='NEW', overwrite_textures=True,
                  export_cameras=True, export_lights=True, selected_objects_only=False,
                  root_prim_path='/World', generate_preview_surface=True,
                  relative_paths=True, use_instancing=True)
    properties = bpy.ops.wm.usd_export.get_rna_type().properties
    if 'visible_objects_only' in properties:
        kwargs['visible_objects_only'] = False
    if 'export_textures' in properties:
        kwargs['export_textures'] = True
    bpy.ops.wm.usd_export(**kwargs)
    # Blender currently omits orthographic Camera schemas while retaining their Xforms.
    # Record projection metadata so the Isaac integration layer can restore them.
    metadata = [{'name': o.name, 'projection': o.data.type,
                 'ortho_scale': o.data.ortho_scale,
                 'clip': [o.data.clip_start, o.data.clip_end],
                 'aspect': scene.render.resolution_x / scene.render.resolution_y}
                for o in scene.objects if o.type == 'CAMERA']
    Path(destination).with_suffix('.cameras.json').write_text(json.dumps(metadata, indent=2) + '\n')
