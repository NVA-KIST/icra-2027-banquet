"""Save model.glb as a packed .blend (runs inside Blender: blender -b --python this_file -- --input --output)."""
import bpy
from pathlib import Path
from mathutils import Vector
import argparse,sys
ap=argparse.ArgumentParser();ap.add_argument('--input',required=True);ap.add_argument('--output',required=True);args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.read_factory_settings(use_empty=True)
if Path(args.input).suffix.lower() == '.json':
 import json
 from mathutils.geometry import tessellate_polygon
 spec=json.loads(Path(args.input).read_text())
 image=bpy.data.images.load(spec['image']); image.pack()
 mat=bpy.data.materials.new('Broken_dalgona_photo');mat.use_nodes=True
 nodes=mat.node_tree.nodes;tex=nodes.new('ShaderNodeTexImage');tex.image=image
 shader=nodes.get('Principled BSDF');shader.inputs['Roughness'].default_value=.85
 mat.node_tree.links.new(tex.outputs['Color'],shader.inputs['Base Color'])
 side=bpy.data.materials.new('Fracture_surface_assumed');side.diffuse_color=(.53,.29,.075,1);side.use_nodes=True
 side.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.53,.29,.075,1)
 side.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.9
 width,height=spec['image_size'];scale=spec['meters_per_pixel'];cx,cy=spec['center_px'];thick=spec['thickness_mm']/1000
 for part in spec['pieces']:
  pixels=[list(p) for p in part['contour']]
  # Remove pixel stair-stepping on the original round rim only; keep fracture corners.
  if spec.get('rim_profile') and part.get('outer_rim_indices'):
   selected=set(part['outer_rim_indices'])
   for iteration in range(5):
    previous=[p[:] for p in pixels]
    for i in selected:
     a=(i-1)%len(pixels);b=(i+1)%len(pixels)
     if a in selected and b in selected:
      pixels[i]=[.5*previous[i][axis]+.25*(previous[a][axis]+previous[b][axis]) for axis in (0,1)]
  rim_pixels=[p[:] for p in pixels];n=len(pixels)
  xy=[((x-cx)*scale,(cy-y)*scale) for x,y in pixels]
  # Counterclockwise perimeter as seen from the top.
  if sum(xy[i][0]*xy[(i+1)%n][1]-xy[(i+1)%n][0]*xy[i][1] for i in range(n))<0:
   xy.reverse();pixels=list(reversed(pixels))
  vertices=[(x,y,z) for z in [-thick/2,thick/2] for x,y in xy]
  polygon=[Vector((x,y,0)) for x,y in xy];lookup={tuple(v):i for i,v in enumerate(polygon)}
  triangles=[[(v if isinstance(v,int) else lookup[tuple(v)]) for v in tri] for tri in tessellate_polygon([polygon])]
  faces=[tuple(reversed(t)) for t in triangles]+[tuple(i+n for i in t) for t in triangles]
  faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
  mesh=bpy.data.meshes.new(part['name']);mesh.from_pydata(vertices,[],faces);mesh.update()
  obj=bpy.data.objects.new(part['name'],mesh);bpy.context.collection.objects.link(obj)
  obj.data.materials.append(mat);obj.data.materials.append(side)
  uv=mesh.uv_layers.new(name='PhotoUV')
  for poly in mesh.polygons:
   poly.material_index=0 if all(i>=n for i in poly.vertices) else 1
   for li in poly.loop_indices:
    x,y=pixels[mesh.loops[li].vertex_index%n];uv.data[li].uv=(x/width,1-y/height)
  if spec.get('rim_profile') and part.get('outer_rim_indices'):
   import bmesh, math
   profile=spec['rim_profile']
   original=rim_pixels;indices=set(part['outer_rim_indices'])
   rim=[]
   for i in range(len(original)):
    j=(i+1)%len(original)
    if i in indices and j in indices:
     a,b=original[i],original[j]
     rim.append((Vector(((a[0]-cx)*scale,(cy-a[1])*scale)),Vector(((b[0]-cx)*scale,(cy-b[1])*scale))))
   def rim_distance(co):
    point=Vector((co.x,co.y));best=float('inf')
    for a,b in rim:
     delta=b-a;t=max(0.,min(1.,(point-a).dot(delta)/max(delta.length_squared,1e-20)))
     best=min(best,(point-(a+t*delta)).length)
    return best
   bm=bmesh.new();bm.from_mesh(mesh)
   bmesh.ops.subdivide_edges(bm,edges=list(bm.edges),cuts=profile['subdivision_cuts'],use_grid_fill=True)
   band=profile['transition_width_mm']/1000
   edge_half=profile['edge_thickness_mm']/2000
   center_half=profile['center_thickness_mm']/2000
   for vertex in bm.verts:
    t=min(1.,rim_distance(vertex.co)/band)
    half=edge_half+(center_half-edge_half)*math.sqrt(max(0.,1-(1-t)**2))
    vertex.co.z *= half/(thick/2)
   for face in bm.faces:
    distance=rim_distance(face.calc_center_median())
    if distance<scale*.75 and face.material_index==1:
     face.material_index=0
    face.smooth=face.material_index==0
   bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
   assert all(edge.is_manifold for edge in bm.edges), 'Rim mesh must be closed'
   assert bm.calc_volume(signed=True)>0, 'Rim mesh must have positive volume'
   bm.to_mesh(mesh);bm.free();mesh.update()
   obj['rim_profile']='6 mm interior to 2 mm outer edge over a 3.5 mm rounded band'
  obj['source']=spec['image'];obj['assumed_thickness_mm']=spec['thickness_mm']
  obj['limitation']='Photo outline with assumed rounded outer rim; back and fracture surfaces are not reconstructed.'
  # Independent origin for each movable fragment, preserving photographed placement.
  bpy.context.view_layer.objects.active=obj;obj.select_set(True)
  bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY',center='MEDIAN');obj.select_set(False)
else:
 bpy.ops.import_scene.gltf(filepath=str(Path(args.input).resolve()))
for ob in bpy.context.scene.objects:
 if ob.type=='MESH':
  if Path(args.input).suffix.lower() != '.json': ob.name='Dalgona_pipeline_model'
  if Path(args.input).suffix.lower() != '.json':
   for poly in ob.data.polygons:poly.use_smooth=True
  ob['source']='See adjacent report.json for photo hashes, dimensions and assumptions'
  if Path(args.input).suffix.lower() != '.json': ob['limitation']='Corrected demo asset; umbrella groove mainly texture, not validated geometric depth'
scene=bpy.context.scene;scene.unit_settings.system='METRIC';scene.unit_settings.length_unit='MILLIMETERS'
scene.world=bpy.data.worlds.new('World');scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.15,.15,.15,1)
bpy.ops.object.camera_add(location=(.10,-.10,.16));cam=bpy.context.object;cam.rotation_euler=(-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=.105;cam.data.clip_start=.001;scene.camera=cam
bpy.ops.object.light_add(type='AREA',location=(.05,-.06,.13));bpy.context.object.data.energy=8;bpy.context.object.data.shape='DISK';bpy.context.object.data.size=.15
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   area.spaces.active.shading.type='MATERIAL';area.spaces.active.region_3d.view_distance=.15;area.spaces.active.region_3d.view_location=Vector((0,0,0));area.spaces.active.clip_start=.001
bpy.context.preferences.filepaths.save_version=0
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(Path(args.output).resolve()))
print('BLEND_SAVED')
