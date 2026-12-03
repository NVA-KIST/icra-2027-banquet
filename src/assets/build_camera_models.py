"""Build standalone camera geometry from official meshes; no optics or workcell setup.
Run scripts/assets/build_asset.py --asset camera_models.
"""
import sys, json, math, hashlib
import xml.etree.ElementTree as ET
from pathlib import Path
import bpy
from mathutils import Vector, Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_d405 import mat, collect, empty, finish, save, cyl
ROOT=Path(__file__).resolve().parents[2]
CONFIG=json.loads((ROOT/'config/cameras/camera_models.json').read_text())
NS={'c':'http://www.collada.org/2005/11/COLLADASchema'}

def import_d435_dae(path, collection):
 """Read the official untextured D435 triangle meshes without a legacy Collada addon."""
 tree=ET.parse(path).getroot()
 assert float(tree.find('c:asset/c:unit',NS).get('meter'))==1
 # Fail rather than silently drop any future upstream node transforms or textures.
 assert not tree.findall('c:library_images/c:image',NS)
 for node in tree.findall('.//c:node',NS):
  assert all(child.tag.split('}')[-1] not in {'matrix','translate','rotate','scale'} for child in node)
 objects=[]
 for geo in tree.findall('c:library_geometries/c:geometry',NS):
  m=geo.find('c:mesh',NS)
  vertex_source=m.find('c:vertices/c:input[@semantic="POSITION"]',NS).get('source')[1:]
  src=m.find(f'c:source[@id="{vertex_source}"]',NS)
  assert int(src.find('c:technique_common/c:accessor',NS).get('stride'))==3
  values=list(map(float,src.find('c:float_array',NS).text.split()))
  verts=list(zip(values[0::3],values[1::3],values[2::3]));faces=[]
  assert not m.findall('c:polylist',NS)
  for triangles in m.findall('c:triangles',NS):
   ins=triangles.findall('c:input',NS);stride=max(int(i.get('offset')) for i in ins)+1
   offset=int(next(i for i in ins if i.get('semantic')=='VERTEX').get('offset'))
   data=list(map(int,triangles.find('c:p',NS).text.split()))[offset::stride]
   assert len(data)==int(triangles.get('count'))*3
   faces.extend(zip(data[0::3],data[1::3],data[2::3]))
  mesh=bpy.data.meshes.new('D435_'+geo.get('id'));mesh.from_pydata(verts,[],faces);mesh.update()
  o=bpy.data.objects.new(mesh.name,mesh);collection.objects.link(o);o['source_geometry']=geo.get('id');objects.append(o)
 return objects

def finish_appearance(name,objects,col,root):
 front=mat(name+' black front panel',(.006,.008,.012),.12,.3)
 optical=mat(name+' lens glass',(.008,.025,.04),.4,.13)
 ring=mat(name+' lens bezel',(.025,.03,.037),.6,.25)
 if name=='zed2i':
  for o in objects:
   o.data.materials.append(front);index=len(o.data.materials)-1
   for p in o.data.polygons:
    if p.center.z<.003:p.material_index=index
  # Official STL omits optical texture; shallow cosmetic lens discs indicate the stereo pair.
  for x,side in [(-.06,'Left'),(.06,'Right')]:
   for label,radius,z,material in [('Bezel',.010,-.00005,ring),('Glass',.0082,-.00010,optical),('Aperture',.0039,-.00015,front)]:
    o=cyl('ZED2i_'+side+'_'+label,(x,0,z),radius,.00004,col,root,material,n=96)
    o['cosmetic_detail']='Approximate lens appearance, not an optical sensor or calibrated lens'
 else:
  o=next(o for o in objects if o.get('source_geometry')=='ID77')
  o.data.materials.append(front);front_idx=len(o.data.materials)-1
  o.data.materials.append(optical);glass_idx=len(o.data.materials)-1
  nodes=front.node_tree.nodes;links=front.node_tree.links
  coord=nodes.new('ShaderNodeTexCoord');xyz=nodes.new('ShaderNodeSeparateXYZ');links.new(coord.outputs['Object'],xyz.inputs[0])
  ramp=nodes.new('ShaderNodeMapRange');ramp.inputs['From Min'].default_value=.0115;ramp.inputs['From Max'].default_value=.013
  links.new(xyz.outputs['Z'],ramp.inputs['Value'])
  mix=nodes.new('ShaderNodeMixRGB');mix.inputs[1].default_value=(.006,.008,.012,1);mix.inputs[2].default_value=(.38,.42,.46,1)
  links.new(ramp.outputs['Result'],mix.inputs[0]);links.new(mix.outputs[0],next(n for n in nodes if n.type=='BSDF_PRINCIPLED').inputs['Base Color'])
  for p in o.data.polygons:
   p.material_index=front_idx
   x,y,z=p.center
   if z<.0125 and abs(y)<.0098:
    if any((x-cx)**2+y*y<radius**2 for cx,radius in [(.03275,.0048),(.01275,.006),(-.01725,.0048),(-.0325,.0035)]):p.material_index=glass_idx


def build(name,c):
 folder=ROOT/c['asset_dir'];target=folder/(name+'.blend')
 if target.exists():raise FileExistsError(target)
 source=folder/c['source_mesh'];bpy.ops.wm.read_factory_settings(use_empty=True)
 scene=bpy.context.scene;scene.name=name.upper()+'_Model';scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1
 col=collect(name.upper()+'_ASSET',scene);root=empty(name.upper()+'_Root',col)
 root['coordinate_frame']='+X image right, +Y image up, front -Z; origin at front envelope center; metres'
 root['model_only']=True
 if c['format']=='stl':
  bpy.ops.wm.stl_import(filepath=str(source));objects=[finish(bpy.context.object,'ZED2i_Housing',col)]
 else:objects=import_d435_dae(source,col)
 rot=Matrix(c['rotation'])
 for o in objects:
  o.data.transform(rot.to_4x4());o.data.update()
 points=[v.co for o in objects for v in o.data.vertices]
 lo=Vector([min(v[i] for v in points) for i in range(3)]);hi=Vector([max(v[i] for v in points) for i in range(3)])
 offset=Vector((-(lo.x+hi.x)/2,-(lo.y+hi.y)/2,-lo.z))
 silver=mat(name+' satin aluminum',(.38,.42,.46),.72,.3)
 dark=mat(name+' dark housing',(.022,.025,.03),.3,.32)
 glass=mat(name+' optical black',(.004,.009,.014),.2,.18)
 for o in objects:
  o.data.transform(Matrix.Translation(offset));o.parent=root
  o.data.materials.append(dark if name=='zed2i' else silver if o.get('source_geometry')=='ID77' else glass)
  for p in o.data.polygons:p.use_smooth=True
  o.data.set_sharp_from_angle(angle=math.radians(35))
  o.modifiers.new('Surface normals','WEIGHTED_NORMAL').keep_sharp=True
 finish_appearance(name,objects,col,root)
 size=hi-lo
 assert all(abs(size[i]-c['expected_size_m'][i])<.0002 for i in range(3)),(name,list(size))
 # Model-only file: no scene camera, lights, animation, or sensor configuration.
 scene.render.filepath=str(ROOT/'outputs'/Path(c['asset_dir']).relative_to('assets'))+'/'
 for screen in bpy.data.screens:
  for area in screen.areas:
   if area.type=='VIEW_3D':
    sp=area.spaces.active;sp.clip_start=.0001;sp.region_3d.view_location=(0,0,size.z/2);sp.region_3d.view_distance=size.x*1.8
    forward=-Vector((.35,.25,-1)).normalized();right=forward.cross(Vector((0,1,0))).normalized();up=right.cross(forward);sp.region_3d.view_rotation=Matrix((right,up,-forward)).transposed().to_quaternion();sp.overlay.show_extras=False;sp.shading.type='MATERIAL'
 bpy.ops.object.select_all(action='DESELECT');root.select_set(True);bpy.context.view_layer.objects.active=root
 save(target)
 info={'product':name.upper(),'source_mesh':c['source_mesh'],'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'size_m':list(size),'mesh_objects':len(objects),'units':'m','origin':'Front envelope center; front -Z, up +Y, right +X','geometry':'Manufacturer mesh retained; ZED2i adds shallow cosmetic lens discs because its STL omits optical texture','materials':'Visualization approximation, not measured optical properties','optics_configured':False,'source_to_asset_rotation':c['rotation'],'source_to_asset_translation_m':list(offset)}
 (folder/'asset_info.json').write_text(json.dumps(info,indent=2)+'\n')
 print('CAMERA_MODEL_OK',name,json.dumps(info))

if __name__=='__main__':
 for name,c in CONFIG.items():build(name,c)
