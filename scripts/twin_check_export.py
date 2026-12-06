# blender -b scene.blend --python-exit-code 1 --python twin_check_export.py -- out.glb
import bpy, re, sys, json, os
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
out = argv[0] if argv else bpy.path.abspath('//raw/scene.glb')
PREFIX = re.compile(r'^(SITE|BLD|LVL|RM|ENV|EQP|CAM|SEN|POI|LGT|SHOT|MAT|TEX)_[A-Z0-9][A-Z0-9_]*$')
BAD = re.compile(r'\.\d{3}$|^(Cube|Plane|Cylinder|Sphere|Icosphere|Cone|Torus|Circle|Grid|Suzanne|Empty|Camera|Light|Mesh|Object)')
DYN = re.compile(r'__(STATUS|ROT_[XYZ]|MOV_[XYZ]|FLOW_[UV])$')
err, warn, tris = [], [], 0
dg = bpy.context.evaluated_depsgraph_get()
for o in bpy.context.scene.objects:
    n = o.name
    if BAD.search(n): err.append('default/duplicate name: ' + n)
    elif not PREFIX.match(n): err.append('name violates protocol: ' + n)
    if any(abs(s - 1.0) > 1e-4 for s in o.scale): err.append('scale not applied: ' + n)
    if o.matrix_world.determinant() < 0: err.append('negative scale: ' + n)
    if n.endswith('__ANCHOR') and o.type != 'EMPTY': err.append('anchor must be Empty: ' + n)
    if n.startswith(('CAM_', 'SEN_', 'POI_')) and not n.endswith('__ANCHOR'): err.append('anchor suffix missing: ' + n)
    if DYN.search(n):
        if o.type != 'MESH': err.append('dynamic part must be mesh: ' + n)
        p, ok = o.parent, False
        while p:
            ok = ok or p.name.startswith('EQP_'); p = p.parent
        if not ok: err.append('dynamic part has no EQP_ ancestor: ' + n)
        if n.endswith(('__FLOW_U', '__FLOW_V')) and not o.data.uv_layers: err.append('FLOW part needs UVs: ' + n)
    if o.type == 'MESH':
        if not any(o.data.materials): warn.append('mesh without material: ' + n)
        ev = o.evaluated_get(dg); me = ev.to_mesh()
        tris += sum(len(p.vertices) - 2 for p in me.polygons); ev.to_mesh_clear()
for m in bpy.data.materials:
    if m.users and m.node_tree and not any(nd.type == 'BSDF_PRINCIPLED' for nd in m.node_tree.nodes):
        warn.append('material without Principled BSDF: ' + m.name)
print('TWIN_CHECK ' + json.dumps({'triangles': tris, 'errors': err, 'warnings': warn}, ensure_ascii=False, indent=1))
if err:
    print('TWIN_CHECK FAILED'); sys.exit(1)
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_extras=True,
    export_apply=True, export_texcoords=True, export_normals=True, export_tangents=False,
    export_materials='EXPORT', export_image_format='AUTO', export_cameras=False, export_lights=False,
    export_gpu_instances=False, export_draco_mesh_compression_enable=False, use_selection=False)
print('TWIN_EXPORT_OK ' + out)
