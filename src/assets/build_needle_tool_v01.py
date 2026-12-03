"""Axially compliant needle concept; no force/contact or machining validation.

Build through scripts/assets/build_asset.py --asset needle_tool_v01.
All coordinates are metres. A new asset directory is required for every build.
"""
import hashlib
import json
import math
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
C = json.loads((ROOT / 'config/tools/needle/needle_tool_v01.json').read_text())
OUT = ROOT / C['asset_dir']
USD_OUT = ROOT / C['usd_output']
if OUT.exists():
    raise RuntimeError(f'Refusing to overwrite existing asset: {OUT}')
if USD_OUT.exists():
    raise RuntimeError(f'Refusing to overwrite existing USD: {USD_OUT}')
for key in ['fixture', 'robot']:
    if not (ROOT / C[key]).is_file():
        raise FileNotFoundError(ROOT / C[key])
source_hashes = {key: hashlib.sha256((ROOT / C[key]).read_bytes()).hexdigest() for key in ['fixture', 'robot']}

def collection(scene, name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c

def material(name, color, metal=0, rough=.4):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bs = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value = (*color, 1)
    bs.inputs['Metallic'].default_value = metal
    bs.inputs['Roughness'].default_value = rough
    return m

silver = material('Needle / satin stainless', (.48,.55,.61), .8, .3)
dark = material('Needle / graphite', (.035,.051,.066), .65, .35)
mint = material('Needle / mint #77D8C1', (.184475,.686685,.533276), .25, .35)
gold = material('Needle / bearing bronze', (.5,.29,.085), .75, .35)
black = material('Needle / lens glass proxy', (.008,.018,.026), .3, .17)
white = material('Needle / lettering', (.78,.87,.91), .1, .5)

class Builder:
    def __init__(self, scene, prefix):
        self.scene, self.prefix = scene, prefix
        self.asset = collection(scene, prefix + '_TOOL')
        self.reference = collection(scene, prefix + '_CAMERA_PROXY')
        self.root = self.empty('Tool_Root', None)
        self.root['compression_mm'] = 0.
        self.root['status'] = 'Unvalidated kinematic concept; no contact simulation'
        self.root.id_properties_ui('compression_mm').update(min=0, max=C['compression_travel']*1000)
        self.adapter = self.empty('01_Adapter', self.root)
        self.frame = self.empty('02_Fixed_Frame', self.root)
        self.spring_group = self.empty('03_Spring', self.root)
        self.moving = self.empty('04_Slider', self.root)
        self.camera_group = self.empty('05_Camera_Mount', self.root, self.reference)
        self.drive(self.moving, 'location', 2, 'c/1000')

    def empty(self, name, parent, col=None):
        o = bpy.data.objects.new(self.prefix + '_' + name, None)
        (col or self.asset).objects.link(o)
        o.parent = parent
        o.empty_display_size = .008
        o.empty_display_type = 'PLAIN_AXES'
        return o

    def drive(self, o, prop, index, expr):
        f = o.driver_add(prop, index) if index is not None else o.driver_add(prop)
        d = f.driver
        v = d.variables.new()
        v.name = 'c'
        v.targets[0].id = self.root
        v.targets[0].data_path = '["compression_mm"]'
        d.expression = expr

    def finish(self, o, name, mat, parent, col=None, bevel=.00035):
        o.name = self.prefix + '_' + name
        for old in list(o.users_collection):
            old.objects.unlink(o)
        (col or self.asset).objects.link(o)
        o.parent = parent
        if mat:
            o.data.materials.append(mat)
        if bevel:
            b = o.modifiers.new('Edge fillet', 'BEVEL')
            b.width = bevel
            b.segments = 3
            o.modifiers.new('Weighted normals', 'WEIGHTED_NORMAL')
        return o

    def box(self, name, loc, dim, mat, parent, col=None):
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
        o = bpy.context.object
        o.dimensions = dim
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        return self.finish(o, name, mat, parent, col)

    def cyl(self, name, loc, radius, depth, mat, parent, col=None, n=64):
        bpy.ops.mesh.primitive_cylinder_add(vertices=n, radius=radius, depth=depth, location=loc)
        return self.finish(bpy.context.object, name, mat, parent, col, min(.0002, radius*.1))

    def hole(self, target, loc, radius, depth):
        cutter = self.cyl('TEMP_CUT', loc, radius, depth, None, target.parent)
        bpy.context.view_layer.update()
        mod = target.modifiers.new('Actual bore', 'BOOLEAN')
        mod.operation = 'DIFFERENCE'
        mod.object = cutter
        bpy.context.view_layer.objects.active = target
        while target.modifiers.find(mod.name) > 0:
            bpy.ops.object.modifier_move_up(modifier=mod.name)
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(cutter, do_unlink=True)

    def ring(self, name, loc, ro, ri, depth, mat, parent):
        o = self.cyl(name, loc, ro, depth, mat, parent)
        self.hole(o, loc, ri, depth+.004)
        return o

    def text(self, body, loc, size, parent, col=None):
        data = bpy.data.curves.new(self.prefix+'_Label', 'FONT')
        data.body, data.size, data.align_x = body, size, 'CENTER'
        data.extrude = .00001
        o = bpy.data.objects.new(self.prefix+'_Label_'+body, data)
        (col or self.asset).objects.link(o)
        o.parent, o.location = parent, loc
        o.rotation_euler = (math.pi/2, 0, 0)
        data.materials.append(white)
        return o

    def build(self):
        disk = self.cyl('Adapter_UNVERIFIED_INTERFACE', (0,0,-.004), C['adapter_radius'], C['adapter_depth'], silver, self.adapter)
        disk['status'] = 'Illustrative bolt pattern; must be replaced with verified M1013 interface'
        for i in range(C['illustrative_bolt_count']):
            a = 2*math.pi*i/C['illustrative_bolt_count'] + math.pi/4
            x,y = C['illustrative_bolt_circle_radius']*math.cos(a), C['illustrative_bolt_circle_radius']*math.sin(a)
            self.hole(disk, (x,y,-.004), .0033, .016)
            self.cyl('Adapter_Bolt_Proxy_'+str(i), (x,y,-.01), .0044, .004, dark, self.adapter, n=6)
        self.cyl('Housing_Neck', (0,0,-.019), .014, .022, dark, self.frame)
        # Mint collar indicates a preload-adjustment concept, without claiming a thread specification.
        self.cyl('Preload_Collar_CONCEPT', (0,0,-.026), .019, .007, mint, self.frame)
        for i in range(24):
            a=i*2*math.pi/24
            self.cyl('Collar_Grip_'+str(i), (.019*math.cos(a),.019*math.sin(a),-.026), .00065, .005, mint, self.frame, n=12)
        upper=self.box('Upper_Crosshead',(0,0,-.035),(.052,.034,.01),dark,self.frame)
        lower=self.box('Lower_Crosshead',(0,0,-.13),(.052,.034,.008),dark,self.frame)
        self.hole(lower,(0,0,-.13),.0036,.02)
        self.box('Rear_Spine',(0,.021,-.0825),(.052,.008,.095),dark,self.frame)
        carriage=self.box('Moving_Carriage',(0,0,-.092),(.048,.024,.014),silver,self.moving)
        for side in [-1,1]:
            x=side*C['guide_x']
            self.cyl('Guide_Rod_'+str(side),(x,0,-.083),C['guide_radius'],.096,silver,self.frame)
            self.hole(carriage,(x,0,-.092),.0034,.024)
            self.ring('Upper_Stop_Sleeve_'+str(side),(x,0,-.0595),.0046,.0031,.039,dark,self.frame)
            self.ring('Lower_Stop_Sleeve_'+str(side),(x,0,-.1125),.0046,.0031,.027,dark,self.frame)
            for z in [-.098,-.086]:
                self.ring('Sliding_Bushing_'+str(side)+'_'+str(z),(x,0,z),.0044,.0032,.002,gold,self.moving)
            self.cyl('Crosshead_Bolt_'+str(side),(x,0,-.029),.004,.003,silver,self.frame,n=6)
        self.box('Carriage_Mint_Face',(0,-.0126,-.092),(.026,.0012,.009),mint,self.moving)
        self.text('Z / 6 mm',(0,-.0134,-.094),.0025,self.moving)
        self.cyl('Central_Stem',(0,0,-.121),.003,.044,silver,self.moving)
        self.cyl('Needle_Holder',(0,0,-.15),.008,.014,dark,self.moving)
        self.cyl('Replaceable_Collet',(0,0,-.1615),.006,.009,silver,self.moving)
        # Needle extends to the exact nominal TCP, including a downward-pointing tip.
        self.cyl('Needle_Shaft',(0,0,-.1715),.00065,.011,silver,self.moving)
        bpy.ops.mesh.primitive_cone_add(vertices=32,radius1=0,radius2=.00065,depth=.003,location=(0,0,C['rest_tip_z']+.0015))
        self.finish(bpy.context.object,'Needle_Tip',silver,self.moving,bevel=0)
        self.cyl('Fixed_Spring_Seat',(0,0,-.0415),.009,.003,silver,self.frame)
        # Spring terminates on the top surface of the moving carriage.
        self.make_spring()
        self.mount=self.empty('tool_mount',self.root)
        self.rest=self.empty('needle_tip_rest',self.root)
        self.rest.location.z=C['rest_tip_z']
        self.tip=self.empty('needle_tip_actual',self.moving)
        self.tip.location.z=C['rest_tip_z']
        self.tip.empty_display_size=.003
        self.camera_proxy()
        self.text('NEEDLE / 01',(0,-.0176,-.037),.0032,self.frame)
        self.text('AXIAL COMPLIANCE',(0,-.0176,-.131),.0023,self.frame)
        for frame, value in [(C['animation']['start'],0),(C['animation']['compressed'],C['compression_travel']*1000),(C['animation']['hold'],C['compression_travel']*1000),(C['animation']['end'],0)]:
            self.root['compression_mm']=value
            self.root.keyframe_insert(data_path='["compression_mm"]',frame=frame)
        self.scene.frame_start=C['animation']['start']
        self.scene.frame_end=C['animation']['end']
        for frame,name in [(1,'UNLOADED'),(49,'6mm COMPRESSION - VISUAL ONLY'),(73,'RELEASE'),(121,'UNLOADED')]:
            self.scene.timeline_markers.new(name,frame=frame)
        self.scene.frame_set(1)
        return self

    def make_spring(self):
        verts,faces=[],[]
        n,k=256,10
        top,bottom=C['spring_top_z'],C['spring_bottom_z']
        for j in range(n+1):
            t=j/n
            angle=t*C['spring_turns']*2*math.pi
            for q in range(k):
                b=q*2*math.pi/k
                r=C['spring_radius']+C['spring_wire_radius']*math.cos(b)
                verts.append((r*math.cos(angle),r*math.sin(angle),top+(bottom-top)*t+C['spring_wire_radius']*math.sin(b)))
        for j in range(n):
            for q in range(k):
                a=j*k+q;b=j*k+(q+1)%k
                faces.append((a,b,b+k,a+k))
        faces.extend([tuple(reversed(range(k))),tuple(n*k+q for q in range(k))])
        mesh=bpy.data.meshes.new(self.prefix+'_SpringWire')
        mesh.from_pydata(verts,[],faces);mesh.update()
        spring=bpy.data.objects.new(self.prefix+'_Compression_Spring_VISUAL',mesh)
        self.asset.objects.link(spring);spring.parent=self.spring_group
        mesh.materials.append(silver)
        for p in mesh.polygons:p.use_smooth=True
        spring.shape_key_add(name='Rest')
        key=spring.shape_key_add(name='Compressed_6mm')
        for j in range(n+1):
            for q in range(k):key.data[j*k+q].co.z+=C['compression_travel']*j/n
        self.drive(key,'value',None,f'c/{C["compression_travel"]*1000}')
        spring['force_model']='None; visual deformation only'
        self.spring=spring

    def camera_proxy(self):
        # Camera stays on fixed housing; lens centres and bracket interfaces are illustrative.
        group=self.camera_group
        self.box('D405_Bracket_Arm',(.041,.014,-.035),(.042,.007,.006),silver,group,self.reference)
        self.box('D405_Bracket_Tab',(.061,.014,-.046),(.006,.007,.026),silver,group,self.reference)
        cam=self.empty('D405_Envelope_Axis',group,self.reference)
        cam.location=C['d405_mount_xyz']
        aim=Vector((0,0,C['rest_tip_z']))
        cam.rotation_euler=(aim-cam.location).to_track_quat('-Z','Y').to_euler()
        body=self.box('D405_ENVELOPE_NOT_CALIBRATED',(0,0,0),tuple(C['d405_envelope_m']),silver,cam,self.reference)
        body['status']='42x42x23 mm envelope only; no serial, calibration or verified lens geometry'
        self.box('D405_Face',(0,0,-.012),(.038,.037,.002),dark,cam,self.reference)
        for x in [-.011,.011]:
            self.cyl('D405_Lens_PROXY_'+str(x),(x,0,-.0135),.005,.001,black,cam,self.reference)
        self.camera_mount=self.empty('camera_mount',cam,self.reference)
        self.text('D405 / PROXY',(0,-.0215,-.004),.003,cam,self.reference)
        d=bpy.data.cameras.new(self.prefix+'_Inspection_Camera_APPROX')
        d.type='PERSP';d.lens=18;d.sensor_width=36;d.clip_start=.005
        o=bpy.data.objects.new(d.name,d);self.reference.objects.link(o)
        o.parent=cam;o.location=(0,0,-.014)
        o['status']='Approximate visualization camera; not calibrated intrinsics'

def studio(scene,target,scale):
    scene.render.filepath=str(ROOT/C['output_dir'])+'/'
    scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1
    scene.render.engine='BLENDER_EEVEE'
    scene.render.fps=24
    scene.render.resolution_x=1200;scene.render.resolution_y=1000;scene.render.resolution_percentage=100
    scene.render.film_transparent=True
    c=collection(scene,scene.name+'_STUDIO')
    world=bpy.data.worlds.new(scene.name+'_World');world.use_nodes=True;scene.world=world
    bg=next(n for n in world.node_tree.nodes if n.type=='BACKGROUND')
    bg.inputs[0].default_value=(.25,.3,.35,1);bg.inputs[1].default_value=.5
    target=Vector(target)
    for i,v in enumerate([(1,-2,2),(-2,-1,1),(1,2,2)]):
        data=bpy.data.lights.new(scene.name+'_Light'+str(i),'AREA');data.energy=scale*scale*80;data.size=scale
        o=bpy.data.objects.new(data.name,data);c.objects.link(o)
        o.location=target+Vector(v)*scale
        o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler()
    data=bpy.data.cameras.new(scene.name+'_Review_Camera');data.type='ORTHO';data.ortho_scale=scale*1.3;data.clip_start=.0001
    o=bpy.data.objects.new(data.name,data);c.objects.link(o)
    o.location=target+Vector((.9,-1.8,.9))*scale
    o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler();scene.camera=o

def new_scene(name):
    s=bpy.data.scenes.new(name);bpy.context.window.scene=s
    return s

assembled=new_scene('Needle_V01_Assembly')
tool=Builder(assembled,'NE01').build()
studio(assembled,(.015,0,-.085),.23)

exploded=new_scene('Needle_V01_Exploded')
ex=Builder(exploded,'NEX').build()
ex.root.animation_data_clear();ex.root['compression_mm']=0
ex.adapter.location=(0,0,.06)
ex.frame.location=(-.085,0,0)
ex.spring_group.location=(.02,0,0)
ex.moving.location.x=.095
ex.camera_group.location=(.145,0,.025)
for group,caption,z in [(ex.adapter,'01 / ADAPTER',-.025),(ex.frame,'02 / GUIDES',-.16),(ex.spring_group,'03 / SPRING',-.11),(ex.moving,'04 / NEEDLE',-.20),(ex.camera_group,'05 / CAMERA PROXY',-.105)]:
    ex.text(caption,(.063 if group==ex.camera_group else 0,-.04,z),.004,group)
studio(exploded,(.045,0,-.07),.39)

# Import an independent copy of the robot scene and retain the original model files.
with bpy.data.libraries.load(str(ROOT/C['robot']),link=False) as (source,dest):
    dest.scenes=[C['robot_scene']]
cell=dest.scenes[0];cell.name='Needle_V01_Workcell';bpy.context.window.scene=cell
cell.frame_set(1)
for col in list(cell.collection.children):
    if 'Robot' not in col.name:cell.collection.children.unlink(col)
for o in list(cell.objects):
    if o.name.startswith('Dalgona'):
        for col in list(o.users_collection):col.objects.unlink(o)
flange=next(o for o in cell.objects if o.name=='M1013_link_6')
robot_pose={o: o.matrix_basis.copy() for o in cell.objects}
for o,m in robot_pose.items():
    o.animation_data_clear();o.matrix_basis=m
bpy.context.view_layer.update()
ct=Builder(cell,'NCELL').build()
ct.root.animation_data_clear();ct.root['compression_mm']=0
ct.root.parent=flange
ct.root.matrix_basis=Matrix.Rotation(math.pi,4,'X') @ Matrix.Rotation(math.pi,4,'Z')
bpy.context.view_layer.update()
tip=ct.tip.matrix_world.translation.copy()

with bpy.data.libraries.load(str(ROOT/C['fixture']),link=False) as (source,dest):
    dest.collections=[n for n in source.collections if n in ['V02_01_FIXTURE','V02_02_REFERENCE']]
review=collection(cell,'NE01_CONTACT_REVIEW')
for col in [ct.asset,ct.reference]:
    cell.collection.children.unlink(col);review.children.link(col)
for col in dest.collections:review.children.link(col)
fixture_root=next(o for col in dest.collections for o in col.all_objects if o.name=='V02_Fixture_Root')
fixture_root.animation_data_clear();fixture_root['open_fraction']=0
candy=next(o for col in dest.collections for o in col.all_objects if o.name.startswith('V02_REFERENCE_Dalgona'))
# Position the fixture under the nominal tip with a visible 3 mm approach clearance.
offset=Vector((tip.x,tip.y,tip.z-C['review_tip_clearance']-C['fixture_surface_z']))
for col in dest.collections:
    for o in col.objects:
        if o.parent is None:o.location+=offset
table=ct.box('Work_Table_Top',(tip.x,tip.y,offset.z-.01),(.30,.26,.02),dark,None)
ct.asset.objects.unlink(table)
support=collection(cell,'NE01_WORK_TABLE');support.objects.link(table)
for x in [-.125,.125]:
    for y in [-.105,.105]:
        h=offset.z-.02
        leg=ct.box('Table_Leg',(tip.x+x,tip.y+y,h/2),(.024,.024,h),silver,None)
        ct.asset.objects.unlink(leg);support.objects.link(leg)
coord=ct.empty('dalgona_frame',None)
coord.location=offset+Vector((0,0,C['fixture_surface_z']))
studio(cell,(.43,0,.33),1.15)
cell.frame_start=cell.frame_end=1
cell['status']='Static layout review at existing robot pose; no IK or path/contact validation'
cell['tip_clearance_m']=C['review_tip_clearance']

# Validate meaningful geometric relationships and preserve a concise asset manifest.
bpy.context.window.scene=assembled
samples=[]
for frame,expected in [(1,0.),(49,C['compression_travel']),(73,C['compression_travel']),(121,0.)]:
    assembled.frame_set(frame);bpy.context.view_layer.update()
    z=tool.tip.matrix_world.translation.z
    assert abs(z-(C['rest_tip_z']+expected))<1e-7,(frame,z)
    assert abs(tool.spring.data.shape_keys.key_blocks[1].value-expected/C['compression_travel'])<1e-6
    samples.append({'frame':frame,'compression_m':expected,'actual_tip_z_m':z})
assembled.frame_set(1)
assert all(hashlib.sha256((ROOT/C[key]).read_bytes()).hexdigest()==value for key,value in source_hashes.items())
for other in list(bpy.data.scenes):
    if other not in [assembled,exploded,cell]:bpy.data.scenes.remove(other)
OUT.mkdir(parents=True)
for im in bpy.data.images:
    if im.filepath and not im.packed_file:
        try:im.pack()
        except RuntimeError:pass
for o in assembled.objects:o.select_set(o in set(tool.asset.all_objects))
USD_OUT.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.usd_export(filepath=str(USD_OUT),selected_objects_only=True,export_animation=False,export_materials=True,export_cameras=False,export_lights=False,root_prim_path='/NeedleToolV01')
for o in assembled.objects:o.select_set(False)
tool.root.select_set(True);bpy.context.view_layer.objects.active=tool.root
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.clip_start=.0001
            area.spaces.active.region_3d.view_location=(.015,0,-.085)
            area.spaces.active.region_3d.view_distance=.34
            area.spaces.active.region_3d.view_rotation=assembled.camera.rotation_euler.to_quaternion()
            area.spaces.active.overlay.show_relationship_lines=False
            area.spaces.active.overlay.show_extras=False
            area.spaces.active.overlay.show_floor=False
            area.spaces.active.overlay.show_axis_x=False
            area.spaces.active.overlay.show_axis_y=False
            area.spaces.active.overlay.show_cursor=False
            area.spaces.active.shading.type='MATERIAL'
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'needle_tool.blend'))
meta={
    'version':'v01','status':'kinematic concept','units':'m','origin':'robot mating face',
    'axis':'local -Z toward needle; compression moves tip toward +Z',
    'configuration':'config/tools/needle/needle_tool_v01.json',
    'scenes':{'assembly':assembled.name,'exploded':exploded.name,'workcell':cell.name},
    'controller':'NE01_Tool_Root["compression_mm"]','rest_tip_z_m':C['rest_tip_z'],
    'stroke_m':C['compression_travel'],'validation_samples':samples,
    'source_sha256':source_hashes,'workcell_tip_world_m':list(tip),
    'workcell_nominal_clearance_m':C['review_tip_clearance'],
    'limitations':[
        'All mechanical dimensions and bolt layout are illustrative, not approved machining specifications.',
        'Spring rate and preload are unknown; shape-key animation is not a contact/force simulation.',
        'D405 is an envelope and approximate camera only; lens locations, mounting interface and intrinsics are not calibrated.',
        'Workcell uses the existing robot pose; no new IK, collision clearance or trajectory validation.',
        'USD contains tool-only static geometry at rest; no camera proxy, robot, fixture or PhysX joints.',
        'Umbrella surface texture does not establish groove geometry.'
    ]}
(OUT/'asset_info.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n')
print(json.dumps({'saved':str(OUT),'scenes':meta['scenes'],'validation':samples}))
