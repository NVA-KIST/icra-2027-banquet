"""Build official Doosan M1013 visual meshes and URDF FK in Blender."""
import bpy, math, xml.etree.ElementTree as ET
from pathlib import Path
from mathutils import Matrix, Euler, Vector
ROOT = Path(__file__).resolve().parents[4]
ASSETS = ROOT / 'assets/robots/doosan_m1013'
OUT = ROOT / 'assets/robots/doosan_m1013/3D_demo'
NS = {'c': 'http://www.collada.org/2005/11/COLLADASchema'}
scene = bpy.data.scenes.new('Doosan M1013')
bpy.context.window.scene = scene
robot = bpy.data.collections.new('M1013 • Robot')
scene.collection.children.link(robot)
def empty(name, parent=None):
    obj = bpy.data.objects.new(name, None)
    robot.objects.link(obj)
    obj.parent = parent
    obj.empty_display_size = .035
    return obj
def transform(origin):
    if origin is None: return Matrix.Identity(4)
    xyz = list(map(float, origin.get('xyz', '0 0 0').split()))
    rpy = list(map(float, origin.get('rpy', '0 0 0').split()))
    return Matrix.Translation(Vector(xyz)) @ Euler(rpy).to_matrix().to_4x4()
root = empty('M1013')
root['source'] = 'DoosanRobotics/doosan-robot2 @ 8653b0440dd23d2b0a57fc413b86269c6967a283'
root['instructions'] = 'Set J1_deg through J6_deg in Custom Properties; angles in degrees.'
root['nominal_reach_m'] = 1.3
urdf = ET.parse(ASSETS / 'm1013.white.urdf').getroot()
links = {e.get('name'): empty('M1013_' + e.get('name'), root) for e in urdf.findall('link')}
pose = [0, 25, 65, 0, 0, 0]
for i, joint in enumerate(urdf.findall('joint'), 1):
    fixed = empty('J%d_origin' % i, links[joint.find('parent').get('link')])
    fixed.matrix_basis = transform(joint.find('origin'))
    child = links[joint.find('child').get('link')]
    child.parent = fixed
    child.rotation_mode = 'XYZ'
    key = 'J%d_deg' % i
    root[key] = float(pose[i-1])
    limit = joint.find('limit')
    lo, hi = [math.degrees(float(limit.get(k))) for k in ('lower', 'upper')]
    root.id_properties_ui(key).update(min=lo, max=hi, soft_min=max(-180,lo), soft_max=min(180,hi))
    curve = child.driver_add('rotation_euler', 2)
    var = curve.driver.variables.new(); var.name = 'angle'
    var.targets[0].id = root; var.targets[0].data_path = '["%s"]' % key
    curve.driver.expression = 'angle * pi / 180'
    child['joint_axis'] = joint.find('axis').get('xyz')
    child['limits_rad'] = [float(limit.get(k)) for k in ('lower','upper')]
materials = {}
def material(color):
    key = tuple(color)
    if key in materials: return materials[key]
    mat = bpy.data.materials.new('M1013_' + ('White' if color[0] > .9 else 'Metal'))
    mat.use_nodes = True; mat.diffuse_color = color
    node = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    node.inputs['Base Color'].default_value = color
    node.inputs['Metallic'].default_value = .65 if color[0] < .9 else .05
    node.inputs['Roughness'].default_value = .32
    materials[key] = mat
    return mat
for link in urdf.findall('link'):
    for visual in link.findall('visual'):
        ref = visual.find('geometry/mesh')
        path = ASSETS / Path(ref.get('filename')).name
        doc = ET.parse(path).getroot()
        effects = {e.get('id'): list(map(float,e.find('.//c:diffuse/c:color',NS).text.split())) for e in doc.findall('c:library_effects/c:effect',NS)}
        mats = {e.get('id'): effects[e.find('c:instance_effect',NS).get('url')[1:]] for e in doc.findall('c:library_materials/c:material',NS)}
        geoms = {g.get('id'): g for g in doc.findall('c:library_geometries/c:geometry',NS)}
        for n in doc.findall('.//c:visual_scene//c:node',NS):
            inst = n.find('c:instance_geometry',NS)
            if inst is None: continue
            g = geoms[inst.get('url')[1:]]; meshxml = g.find('c:mesh',NS)
            sources = {}
            for s in meshxml.findall('c:source',NS):
                vals = list(map(float,s.find('c:float_array',NS).text.split()))
                stride = int(s.find('c:technique_common/c:accessor',NS).get('stride'))
                sources[s.get('id')] = [vals[j:j+stride] for j in range(0,len(vals),stride)]
            vertices = {v.get('id'): v.find('c:input',NS).get('source')[1:] for v in meshxml.findall('c:vertices',NS)}
            bindings = {b.get('symbol'): b.get('target')[1:] for b in inst.findall('.//c:instance_material',NS)}
            for tri in meshxml.findall('c:triangles',NS):
                inputs = tri.findall('c:input',NS)
                step = max(int(x.get('offset')) for x in inputs)+1
                vi = next(x for x in inputs if x.get('semantic') == 'VERTEX')
                points = sources[vertices[vi.get('source')[1:]]]
                p = list(map(int,tri.find('c:p',NS).text.split()))
                indices = p[int(vi.get('offset'))::step]
                faces = [indices[j:j+3] for j in range(0,len(indices),3)]
                mesh = bpy.data.meshes.new(n.get('name')); mesh.from_pydata(points,[],faces); mesh.update()
                obj = bpy.data.objects.new(n.get('name'),mesh); robot.objects.link(obj)
                obj.parent = links[link.get('name')]
                mn = n.find('c:matrix',NS)
                vals = list(map(float,mn.text.split())) if mn is not None else list(Matrix.Identity(4))
                matrix = Matrix([vals[j:j+4] for j in range(0,16,4)]) if mn is not None else Matrix.Identity(4)
                scale = list(map(float,ref.get('scale','1 1 1').split()))
                obj.matrix_basis = transform(visual.find('origin')) @ Matrix.Diagonal(Vector((*scale,1))) @ matrix
                mesh.materials.append(material(mats[bindings[tri.get('material')]]))
                normal = next((x for x in inputs if x.get('semantic') == 'NORMAL'),None)
                if normal is not None:
                    normals = sources[normal.get('source')[1:]]
                    for poly in mesh.polygons: poly.use_smooth = True
                    mesh.normals_split_custom_set([normals[j] for j in p[int(normal.get('offset'))::step]])
scene.unit_settings.system = 'METRIC'; scene.unit_settings.scale_length = 1
bpy.context.view_layer.update()
for o in bpy.context.selected_objects: o.select_set(False)
root.select_set(True); bpy.context.view_layer.objects.active = root
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        space = area.spaces.active
        space.shading.color_type = 'MATERIAL'
        space.region_3d.view_location = Vector((.2,0,.7))
        space.region_3d.view_distance = 2.6
        space.region_3d.view_rotation = Vector((2,-3,1.5)).to_track_quat('Z','Y')
        space.clip_end = 100
scene.world = bpy.data.worlds.new('M1013 World')
scene.world.color = (.2,.2,.2)
text = bpy.data.texts.new('M1013_SOURCE_AND_CONTROLS.txt')
text.write('Official Doosan Robotics M1013 meshes and URDF, BSD-3-Clause.\nRepository commit: 8653b0440dd23d2b0a57fc413b86269c6967a283\nSelect M1013 root and edit J1_deg ... J6_deg custom properties to pose.\nDimensions in meters. Joint origins and limits from URDF.\nVisual/FK model only; no physics or robot controller connection.\n')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'doosan_m1013.blend'))
print('CREATED',len([o for o in robot.objects if o.type=='MESH']),'meshes, 6 driven joints; saved',bpy.data.filepath)
