"""Photo-inspired visual tool, not manufacturing CAD; units: meters."""
import bpy, math
from pathlib import Path
from mathutils import Vector, Matrix
HERE=Path(__file__).resolve().parent
scene=bpy.context.scene
flange=bpy.data.objects['M1013_link_6']
dalgona=bpy.data.objects['Dalgona_Groove_Up']
collection=bpy.data.collections.new('Dalgona • Piercing Tool')
scene.collection.children.link(collection)
mount=bpy.data.objects.new('PiercingTool_FlangeMount',None);collection.objects.link(mount)
mount.parent=flange;mount.matrix_basis=Matrix.Identity(4);mount.empty_display_size=.015
mount['description']='Photo-inspired camera-free linear piercing tool; illustrative dimensions, not fabrication CAD.'
mount['tool_length_m']=.265
mount['stroke_m']=.025
mount['stroke_mm']=0.
mount.id_properties_ui('stroke_mm').update(min=0,max=25,description='Visual downward stroke in mm; no contact simulation')
def material(name,color,metal,rough):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
 n=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
 n.inputs['Base Color'].default_value=(*color,1);n.inputs['Metallic'].default_value=metal;n.inputs['Roughness'].default_value=rough
 return m
silver=material('Tool • Brushed stainless',(.48,.52,.57),.85,.27)
black=material('Tool • Anodized black',(.025,.032,.043),.6,.3)
gold=material('Tool • Brass slider',(.55,.33,.09),.72,.28)
rubber=material('Tool • Dark grip',(.012,.015,.019),.05,.65)
def finish(obj,name,pos,mat,parent=mount):
 obj.name=name
 for c in list(obj.users_collection): c.objects.unlink(obj)
 collection.objects.link(obj);obj.parent=parent;obj.location=pos
 obj.data.materials.append(mat)
 return obj
def cylinder(name,radius,depth,pos,mat,parent=mount):
 bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=radius,depth=depth)
 obj=finish(bpy.context.object,name,pos,mat,parent)
 for p in obj.data.polygons: p.use_smooth=len(p.vertices)==4
 bevel=obj.modifiers.new('Machined edge','BEVEL');bevel.width=min(.0007,radius*.1);bevel.segments=2
 return obj
def box(name,size,pos,mat,parent=mount):
 bpy.ops.mesh.primitive_cube_add(size=1)
 obj=finish(bpy.context.object,name,pos,mat,parent)
 for v in obj.data.vertices: v.co=Vector((v.co.x*size[0],v.co.y*size[1],v.co.z*size[2]))
 b=obj.modifiers.new('Soft machined edges','BEVEL');b.width=.0012;b.segments=3
 return obj
cylinder('Tool • Flange adapter',.038,.012,(0,0,.006),silver)
cylinder('Tool • Insulating collar',.032,.012,(0,0,.018),black)
for i in range(6):
 a=2*math.pi*i/6
 cylinder('Tool • Flange bolt %d'%(i+1),.003,.003,(.03*math.cos(a),.03*math.sin(a),.0135),black)
box('Tool • Upper actuator housing',(.065,.052,.054),(0,0,.051),silver)
box('Tool • Black housing band',(.068,.055,.013),(0,0,.052),black)
box('Tool • Rear actuator spine',(.048,.018,.112),(0,.023,.133),black)
for x in [-.025,.025]:
 cylinder('Tool • Precision guide rod',.0035,.119,(x,-.009,.1335),silver)
 box('Tool • Rod end bracket',(.016,.04,.017),(x,0,.190),black)
box('Tool • Upper guide crosshead',(.068,.046,.015),(0,0,.083),black)
cylinder('Tool • Central piston',.006,.103,(0,0,.133),silver)
slider=bpy.data.objects.new('Tool_LinearSlider',None);collection.objects.link(slider);slider.parent=mount;slider.empty_display_size=.012
f=slider.driver_add('location',2);var=f.driver.variables.new();var.name='stroke';var.targets[0].id=mount;var.targets[0].data_path='["stroke_mm"]';f.driver.expression='stroke/1000'
box('Tool • Brass moving carriage',(.035,.037,.033),(0,0,.191),gold,slider)
box('Tool • Black needle holder',(.024,.027,.024),(0,0,.218),black,slider)
cylinder('Tool • Collet',.0075,.014,(0,0,.237),silver,slider)
cylinder('Tool • Fine piercing needle shaft',.0008,.015,(0,0,.2515),silver,slider)
bpy.ops.mesh.primitive_cone_add(vertices=32,radius1=.0008,radius2=0,depth=.006)
finish(bpy.context.object,'Tool • Sharp needle tip',(0,0,.262),silver,slider)
tcp=bpy.data.objects.new('Piercing_TCP',None);collection.objects.link(tcp);tcp.parent=slider;tcp.location=(0,0,.265);tcp.empty_display_size=.003
bpy.context.view_layer.update()
tip=tcp.matrix_world.translation.copy()
# Keep the highest reconstructed surface 3 mm below the needle.
height=max(v.co.z for v in dalgona.data.vertices)
dalgona.location=(tip.x,tip.y,tip.z-.003-height)
dalgona['orientation']='Original front plane normal rotated to +Z; grooved face up'
dalgona['source_obj']='assets/dalgona/intact/legacy/1114_merged_2takes/final/textured_mesh.obj'  # project-relative
dalgona['clearance_to_needle_m']=.003
support=bpy.data.collections.new('Dalgona • Work Support');scene.collection.children.link(support)
plate=material('Support • Satin aluminium',(.22,.25,.29),.65,.4)
def unparent_support(o):
 o.parent=None
 for c in list(o.users_collection): c.objects.unlink(o)
 support.objects.link(o)
 return o
z=dalgona.location.z
unparent_support(box('Worktable • Top plate',(.22,.18,.012),(tip.x,tip.y,z-.006),plate))
for dx in [-.085,.085]:
 for dy in [-.065,.065]:
  unparent_support(box('Worktable • Leg',(.018,.018,z-.012),(tip.x+dx,tip.y+dy,(z-.012)/2),black))
# Material preview makes the imported photograph texture visible.
for area in bpy.context.screen.areas:
 if area.type=='VIEW_3D':
  space=area.spaces.active
  types=[i.identifier for i in space.shading.bl_rna.properties['type'].enum_items]
  if 'MATERIAL' in types: space.shading.type='MATERIAL'
  space.region_3d.view_location=Vector((.48,.015,.4))
  space.region_3d.view_distance=1.65
  space.region_3d.view_rotation=Vector((1.7,-3,1.3)).to_track_quat('Z','Y')
  space.overlay.show_relationship_lines=False
for obj in bpy.context.selected_objects: obj.select_set(False)
mount.select_set(True);bpy.context.view_layer.objects.active=mount
bpy.context.view_layer.update()
assert abs(tip.x-dalgona.location.x)<1e-6 and abs(tip.y-dalgona.location.y)<1e-6
assert abs(tip.z-(dalgona.location.z+height)-.003)<1e-6
assert not [o for o in scene.objects if o.type=='CAMERA']
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'doosan_m1013_dalgona.blend'))
print('Saved assembly. TCP:',list(tip),'dalgona:',list(dalgona.location),'top clearance: 3mm. Textures packed. No camera.')
