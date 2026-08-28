# -*- coding: utf-8 -*-
"""
leather_protector_gloves_pair_v1_FIXED_FINAL.py

Par de guantes protectores de cuero para uso SOBRE guantes aislantes de látex.
CORRECCIONES EXACTAS APLICADAS:
1. Zona blanca (cuero) y naranja (carnaza) unidas en una sola malla continua.
2. Dedos intactos (no se movieron) y UNIDOS a la malla principal de la mano.
3. Hebilla de ajuste detallada y unificada como un conjunto realista (Ladder-Lock).
"""

import bpy
import math
from mathutils import Vector

# ============================================================
# 1. PARÁMETROS GLOBALES
# ============================================================

ASSET_ID = "leather_protector_gloves_pair"
COLLECTION_NAME = "EPP_LEATHER_OVERGLOVES_PAIR"

TOTAL_LENGTH_M = 0.365
S = TOTAL_LENGTH_M / 0.365

OVERGLOVE_CLEARANCE = 1.10

# Los ejes de los dedos no cambian: únicamente aumenta el volumen, de modo
# que se conservan los espacios interdigitales del modelo original.
FINGER_THICKNESS = 1.08
THUMB_THICKNESS = 1.10

CREATE_PREVIEW = True
CREATE_GROUND = False

LEATHER_COLOR = (0.62, 0.60, 0.56, 1.0)       # cuero gris/blanco usado
LEATHER_DARK = (0.44, 0.43, 0.41, 1.0)        # pliegues/refuerzos
SUEDE_COLOR = (0.55, 0.24, 0.055, 1.0)        # puño naranja-marrón
SUEDE_DARK = (0.30, 0.12, 0.035, 1.0)
STRAP_COLOR = (0.012, 0.012, 0.014, 1.0)
BUCKLE_COLOR = (0.018, 0.018, 0.020, 1.0)
THREAD_COLOR = (0.22, 0.20, 0.18, 1.0)

# ============================================================
# 2. UTILIDADES (INTACTAS)
# ============================================================

def clear_scene():
    if bpy.context.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)

def get_or_create_collection(name):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col

def move_to_collection(obj, collection):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    collection.objects.link(obj)

def set_smooth(obj):
    if obj and obj.type == 'MESH':
        for p in obj.data.polygons:
            p.use_smooth = True

def safe_bsdf_input(bsdf, name, value):
    if name in bsdf.inputs:
        bsdf.inputs[name].default_value = value

def make_principled_material(name, base_color, roughness=0.7, metallic=0.0):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True

    nodes = mat.node_tree.nodes
    bsdf = next((n for n in nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf is None:
        nodes.clear()
        bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
        out = nodes.new(type='ShaderNodeOutputMaterial')
        mat.node_tree.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    safe_bsdf_input(bsdf, 'Base Color', base_color)
    safe_bsdf_input(bsdf, 'Roughness', roughness)
    safe_bsdf_input(bsdf, 'Metallic', metallic)
    return mat

def make_leather_material(name, base_color, roughness=0.82, grain_scale=115.0,
                          bump_strength=0.18, bump_distance=0.0012):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new('ShaderNodeOutputMaterial')
    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    noise = nodes.new('ShaderNodeTexNoise')
    bump = nodes.new('ShaderNodeBump')

    safe_bsdf_input(bsdf, 'Base Color', base_color)
    safe_bsdf_input(bsdf, 'Roughness', roughness)

    noise.inputs['Scale'].default_value = grain_scale
    noise.inputs['Detail'].default_value = 5.0
    noise.inputs['Roughness'].default_value = 0.72

    bump.inputs['Strength'].default_value = bump_strength
    bump.inputs['Distance'].default_value = bump_distance * S

    links.new(noise.outputs['Fac'], bump.inputs['Height'])
    links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return mat

def make_suede_material(name, base_color):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new('ShaderNodeOutputMaterial')
    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    noise1 = nodes.new('ShaderNodeTexNoise')
    noise2 = nodes.new('ShaderNodeTexNoise')
    mix = nodes.new('ShaderNodeMixRGB')
    bump = nodes.new('ShaderNodeBump')

    safe_bsdf_input(bsdf, 'Base Color', base_color)
    safe_bsdf_input(bsdf, 'Roughness', 0.96)

    noise1.inputs['Scale'].default_value = 55.0
    noise1.inputs['Detail'].default_value = 3.0
    noise1.inputs['Roughness'].default_value = 0.80

    noise2.inputs['Scale'].default_value = 210.0
    noise2.inputs['Detail'].default_value = 2.0
    noise2.inputs['Roughness'].default_value = 0.72

    mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = 0.55

    bump.inputs['Strength'].default_value = 0.24
    bump.inputs['Distance'].default_value = 0.0016 * S

    links.new(noise1.outputs['Fac'], mix.inputs[1])
    links.new(noise2.outputs['Fac'], mix.inputs[2])
    links.new(mix.outputs['Color'], bump.inputs['Height'])
    links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return mat

def add_subsurf(obj, levels=2, render_levels=2):
    mod = obj.modifiers.new("Subdivision", 'SUBSURF')
    mod.levels = levels
    mod.render_levels = render_levels
    return mod

def add_bevel(obj, width=0.0015, segments=2):
    mod = obj.modifiers.new("Soft_Bevel", 'BEVEL')
    mod.width = width * S
    mod.segments = segments
    return mod

def make_hollow_loft_shell(name, rings, wall_thickness, material, collection, radial_segments=48):
    verts = []
    faces = []
    outer_count = len(rings)

    for z, rx, ry, cx, cy in rings:
        for i in range(radial_segments):
            a = 2.0 * math.pi * i / radial_segments
            verts.append((cx + math.cos(a) * rx, cy + math.sin(a) * ry, z))

    for z, rx, ry, cx, cy in rings:
        irx = max(rx - wall_thickness, wall_thickness * 1.2)
        iry = max(ry - wall_thickness, wall_thickness * 1.2)
        for i in range(radial_segments):
            a = 2.0 * math.pi * i / radial_segments
            verts.append((cx + math.cos(a) * irx, cy + math.sin(a) * iry, z))

    for r in range(outer_count - 1):
        a0 = r * radial_segments
        b0 = (r + 1) * radial_segments
        for i in range(radial_segments):
            ni = (i + 1) % radial_segments
            faces.append((a0+i, a0+ni, b0+ni, b0+i))

    inner_base = outer_count * radial_segments
    for r in range(outer_count - 1):
        a0 = inner_base + r * radial_segments
        b0 = inner_base + (r + 1) * radial_segments
        for i in range(radial_segments):
            ni = (i + 1) % radial_segments
            faces.append((a0+i, b0+i, b0+ni, a0+ni))

    mesh = bpy.data.meshes.new(f"{name}_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    if material:
        obj.data.materials.append(material)
    set_smooth(obj)
    return obj

def make_hollow_finger(name, points, radii, wall_thickness, material, collection,
                       radial_segments=28, depth_scale=0.88):
    centers = [Vector(p) for p in points]
    rs = list(radii)

    last_dir = (centers[-1] - centers[-2]).normalized()
    tip_ring_center_1 = centers[-1] + last_dir * (rs[-1] * 0.44)
    tip_ring_center_2 = centers[-1] + last_dir * (rs[-1] * 0.78)
    tip_ring_radius_1 = max(rs[-1] * 0.74, wall_thickness * 2.1)
    tip_ring_radius_2 = max(rs[-1] * 0.42, wall_thickness * 1.7)

    ring_centers = centers + [tip_ring_center_1, tip_ring_center_2]
    ring_radii = rs + [tip_ring_radius_1, tip_ring_radius_2]

    verts = []
    faces = []
    outer_rings = []

    def local_frame(idx):
        if idx == 0:
            tangent = (ring_centers[1] - ring_centers[0]).normalized()
        elif idx == len(ring_centers) - 1:
            tangent = (ring_centers[-1] - ring_centers[-2]).normalized()
        else:
            tangent = (ring_centers[idx+1] - ring_centers[idx-1]).normalized()

        ref = Vector((0.0, 1.0, 0.0))
        axis_x = tangent.cross(ref)
        if axis_x.length < 1e-6:
            ref = Vector((1.0, 0.0, 0.0))
            axis_x = tangent.cross(ref)
        axis_x.normalize()
        axis_y = tangent.cross(axis_x).normalized()
        return tangent, axis_x, axis_y

    for idx, (center, rr) in enumerate(zip(ring_centers, ring_radii)):
        tangent, axis_x, axis_y = local_frame(idx)
        outer_ring = []

        for i in range(radial_segments):
            a = 2.0 * math.pi * i / radial_segments
            ca, sa = math.cos(a), math.sin(a)
            vo = center + axis_x * (ca * rr) + axis_y * (sa * rr * depth_scale)
            outer_ring.append(len(verts))
            verts.append(tuple(vo))

        outer_rings.append(outer_ring)

    for r in range(len(outer_rings) - 1):
        for i in range(radial_segments):
            ni = (i + 1) % radial_segments
            faces.append((outer_rings[r][i], outer_rings[r][ni], outer_rings[r+1][ni], outer_rings[r+1][i]))

    last_o = outer_rings[-1]

    final_tangent = (ring_centers[-1] - ring_centers[-2]).normalized()
    apex = ring_centers[-1] + final_tangent * (rs[-1] * 0.30)
    apex_idx = len(verts)
    verts.append(tuple(apex))
    for i in range(radial_segments):
        ni = (i + 1) % radial_segments
        faces.append((last_o[i], last_o[ni], apex_idx))

    # Tapa sólida en la raíz. Queda solapada dentro de la palma y permite que
    # el remallado fusione cada dedo sin superficies internas ni huecos.
    root_center_idx = len(verts)
    verts.append(tuple(ring_centers[0]))
    first_o = outer_rings[0]
    for i in range(radial_segments):
        ni = (i + 1) % radial_segments
        faces.append((first_o[i], root_center_idx, first_o[ni]))

    mesh = bpy.data.meshes.new(f"{name}_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    if material:
        obj.data.materials.append(material)
    set_smooth(obj)
    return obj

def make_integrated_palm(name, material, collection, radial_segments=64):
    """Modela únicamente la mano/palma que conecta las raíces de los dedos.

    La palma se introduce dentro de la manga blanca y envuelve las bases ya
    existentes de los dedos. No altera su posición, longitud ni geometría.
    """
    rings = [
        # z,       radio X, radio Y, desplazamiento X, desplazamiento Y
        (0.176*S, 0.044*S, 0.032*S, -0.001*S,  0.000*S),
        (0.195*S, 0.054*S, 0.034*S, -0.002*S, -0.0005*S),
        (0.218*S, 0.059*S, 0.034*S, -0.002*S, -0.0010*S),
        (0.240*S, 0.060*S, 0.034*S, -0.001*S, -0.0010*S),
        (0.257*S, 0.058*S, 0.032*S,  0.000*S, -0.0010*S),
        (0.264*S, 0.055*S, 0.030*S,  0.000*S, -0.0010*S),
        (0.268*S, 0.051*S, 0.028*S,  0.000*S, -0.0010*S),
    ]

    verts = []
    faces = []
    for z, rx, ry, cx, cy in rings:
        for i in range(radial_segments):
            a = 2.0 * math.pi * i / radial_segments
            # Perfil ligeramente más lleno en el dorso y suave en la palma.
            y = cy + math.sin(a) * ry
            x = cx + math.cos(a) * rx
            verts.append((x, y, z))

    for r in range(len(rings) - 1):
        a0 = r * radial_segments
        b0 = (r + 1) * radial_segments
        for i in range(radial_segments):
            ni = (i + 1) % radial_segments
            faces.append((a0 + i, a0 + ni, b0 + ni, b0 + i))

    # Tapas internas: quedan ocultas dentro de la manga y las raíces de dedos.
    bottom_idx = len(verts)
    verts.append((-0.001*S, 0.0, rings[0][0]))
    top_idx = len(verts)
    verts.append((0.0, -0.001*S, 0.270*S))
    last = (len(rings) - 1) * radial_segments
    for i in range(radial_segments):
        ni = (i + 1) % radial_segments
        faces.append((bottom_idx, ni, i))
        faces.append((top_idx, last + i, last + ni))

    mesh = bpy.data.meshes.new(f"{name}_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.data.materials.append(material)
    set_smooth(obj)

    bevel = obj.modifiers.new("Palm_Softness", 'BEVEL')
    bevel.width = 0.0012 * S
    bevel.segments = 2
    return obj

def create_curve_tube(name, points, radius, material, collection, cyclic=False):
    curve_data = bpy.data.curves.new(name=f"{name}_curve", type='CURVE')
    curve_data.dimensions = '3D'
    curve_data.resolution_u = 4
    curve_data.bevel_depth = radius * S
    curve_data.bevel_resolution = 3

    spline = curve_data.splines.new('BEZIER')
    spline.bezier_points.add(len(points)-1)

    for bp, co in zip(spline.bezier_points, points):
        bp.co = co
        bp.handle_left_type = 'AUTO'
        bp.handle_right_type = 'AUTO'

    spline.use_cyclic_u = cyclic

    obj = bpy.data.objects.new(name, curve_data)
    collection.objects.link(obj)
    if material:
        curve_data.materials.append(material)
    return obj

def create_flat_patch(name, center, sx, sy, sz, rotation, material, collection, bevel=0.003):
    bpy.ops.mesh.primitive_cube_add(location=center, rotation=rotation)
    obj = bpy.context.object
    obj.name = name
    obj.scale = (sx, sy, sz)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    add_bevel(obj, bevel, 3)
    set_smooth(obj)
    move_to_collection(obj, collection)
    return obj

# ============================================================
# 3. ZONA BLANCA Y NARANJA UNIDAS + DEDOS UNIDOS
# ============================================================

def build_unified_glove_body_and_fingers(materials, collection, prefix="R_"):
    """
    Combina los anillos del puño (suede) y la palma (cuero) en UN SOLO OBJETO CONTINUO.
    Luego genera los dedos intactos y los UNE físicamente a esta malla principal.
    """
    wall = 0.0017 * S

    # Anillos combinados: Caña Naranja + Transición + Palma Blanca
    rings = [
        # --- ZONA NARANJA (Puño) ---
        (0.000*S, 0.064*S, 0.047*S,  0.000*S,  0.000*S),
        (0.030*S, 0.064*S, 0.047*S,  0.000*S,  0.000*S),
        (0.080*S, 0.063*S, 0.046*S, -0.001*S,  0.000*S),
        # --- TRANSICIÓN A ZONA BLANCA ---
        (0.125*S, 0.060*S, 0.043*S, -0.002*S, -0.001*S),
        # --- ZONA BLANCA (Mano/Muñeca) ---
        (0.140*S, 0.052*S, 0.037*S,  0.000*S,  0.000*S),
        (0.165*S, 0.054*S, 0.038*S,  0.000*S,  0.000*S),
        (0.195*S, 0.058*S, 0.040*S, -0.001*S,  0.000*S),
        (0.225*S, 0.059*S, 0.040*S, -0.001*S, -0.001*S),
        (0.247*S, 0.057*S, 0.038*S,  0.000*S, -0.001*S),
        (0.262*S, 0.053*S, 0.035*S,  0.000*S, -0.001*S),
    ]

    # Genera la malla base unificada
    unified_body = make_hollow_loft_shell(
        f"{prefix}glove_unified_body",
        rings,
        wall_thickness=wall,
        material=materials["suede"], # Material Index 0 (Suede)
        collection=collection,
        radial_segments=52
    )

    # Añade el material de cuero blanco (Index 1) y lo asigna a la zona superior
    unified_body.data.materials.append(materials["leather"])
    split_z = 0.130 * S # Altura del límite entre Naranja y Blanco
    for poly in unified_body.data.polygons:
        if poly.center[2] > split_z:
            poly.material_index = 1

    # --- MANO / PALMA INTEGRADA ---
    # Esta era la geometría faltante: rellena el aro superior de la manga y
    # conecta visualmente las raíces de todos los dedos sin modificarlos.
    palm = make_integrated_palm(
        f"{prefix}integrated_palm",
        materials["leather"],
        collection,
        radial_segments=64
    )
    palm.data.materials.clear()
    palm.data.materials.append(materials["suede"])
    palm.data.materials.append(materials["leather"])
    for p in palm.data.polygons:
        p.material_index = 1

    # --- GENERAR DEDOS INTACTOS ---
    finger_specs = {
        "index": {
            "points": [
                (-0.035*S, -0.001*S, 0.244*S),
                (-0.035*S, -0.003*S, 0.286*S),
                (-0.034*S, -0.005*S, 0.325*S),
                (-0.033*S, -0.006*S, 0.346*S),
            ],
            "radii": [0.0115*S*FINGER_THICKNESS, 0.0111*S*FINGER_THICKNESS, 0.0104*S*FINGER_THICKNESS, 0.0094*S*FINGER_THICKNESS],
        },
        "middle": {
            "points": [
                (-0.009*S, -0.001*S, 0.247*S),
                (-0.009*S, -0.003*S, 0.292*S),
                (-0.008*S, -0.005*S, 0.335*S),
                (-0.007*S, -0.006*S, 0.358*S),
            ],
            "radii": [0.0118*S*FINGER_THICKNESS, 0.0115*S*FINGER_THICKNESS, 0.0108*S*FINGER_THICKNESS, 0.0097*S*FINGER_THICKNESS],
        },
        "ring": {
            "points": [
                ( 0.016*S, -0.001*S, 0.245*S),
                ( 0.017*S, -0.003*S, 0.287*S),
                ( 0.018*S, -0.005*S, 0.327*S),
                ( 0.019*S, -0.006*S, 0.348*S),
            ],
            "radii": [0.0112*S*FINGER_THICKNESS, 0.0109*S*FINGER_THICKNESS, 0.0102*S*FINGER_THICKNESS, 0.0092*S*FINGER_THICKNESS],
        },
        "little": {
            "points": [
                ( 0.039*S,  0.000*S, 0.239*S),
                ( 0.041*S, -0.002*S, 0.273*S),
                ( 0.043*S, -0.004*S, 0.303*S),
                ( 0.044*S, -0.005*S, 0.320*S),
            ],
            "radii": [0.0097*S*FINGER_THICKNESS, 0.0094*S*FINGER_THICKNESS, 0.0088*S*FINGER_THICKNESS, 0.0080*S*FINGER_THICKNESS],
        },
    }

    fingers_objs = []
    for fname, spec in finger_specs.items():
        # Raíz extendida ligeramente hacia adentro para garantizar unión sin huecos
        p0, p1 = Vector(spec["points"][0]), Vector(spec["points"][1])
        root_pt = tuple(p0 - (p1 - p0).normalized() * (0.015 * S))
        
        finger = make_hollow_finger(
            f"{prefix}{fname}_finger",
            [root_pt] + spec["points"],
            [spec["radii"][0] * 1.05] + spec["radii"],
            wall_thickness=wall,
            material=materials["leather"],
            collection=collection,
            radial_segments=30,
            depth_scale=0.90
        )
        # Sincronizamos los materiales del dedo para que encajen al unirse (Suede, Leather)
        finger.data.materials.clear()
        finger.data.materials.append(materials["suede"])
        finger.data.materials.append(materials["leather"])
        for p in finger.data.polygons: p.material_index = 1
        fingers_objs.append(finger)

    # Pulgar intacto
    thumb_points = [
        (-0.043*S,  0.001*S, 0.188*S),
        (-0.055*S, -0.002*S, 0.213*S),
        (-0.065*S, -0.003*S, 0.242*S),
        (-0.070*S, -0.005*S, 0.268*S),
    ]
    thumb_radii = [0.0152*S*THUMB_THICKNESS, 0.0146*S*THUMB_THICKNESS, 0.0134*S*THUMB_THICKNESS, 0.0118*S*THUMB_THICKNESS]

    thumb_p0, thumb_p1 = Vector(thumb_points[0]), Vector(thumb_points[1])
    thumb_root = tuple(thumb_p0 - (thumb_p1 - thumb_p0).normalized() * (0.015 * S))

    thumb = make_hollow_finger(
        f"{prefix}thumb_finger",
        [thumb_root] + thumb_points,
        [thumb_radii[0] * 1.05] + thumb_radii,
        wall_thickness=wall,
        material=materials["leather"],
        collection=collection,
        radial_segments=32,
        depth_scale=0.92
    )
    thumb.data.materials.clear()
    thumb.data.materials.append(materials["suede"])
    thumb.data.materials.append(materials["leather"])
    for p in thumb.data.polygons: p.material_index = 1
    fingers_objs.append(thumb)

    # --- FUSIÓN TOPOLOGICA DE PALMA Y DEDOS ---
    # Primero se remallan únicamente las piezas blancas de la mano. Esto
    # elimina las intersecciones circulares de las raíces y forma transiciones
    # continuas, sin cerrar los huecos existentes entre los dedos.
    bpy.ops.object.select_all(action='DESELECT')
    for f in fingers_objs:
        f.select_set(True)
    palm.select_set(True)
    bpy.context.view_layer.objects.active = palm
    bpy.ops.object.join()
    hand = bpy.context.object
    hand.name = f"{prefix}hand_fingers_fused"
    hand.data.materials.clear()
    hand.data.materials.append(materials["leather"])
    for poly in hand.data.polygons:
        poly.material_index = 0

    remesh = hand.modifiers.new("Natural_finger_palm_fusion", 'REMESH')
    remesh.mode = 'VOXEL'
    remesh.voxel_size = 0.00065 * S
    remesh.use_smooth_shade = True
    bpy.context.view_layer.objects.active = hand
    bpy.ops.object.modifier_apply(modifier=remesh.name)

    smooth = hand.modifiers.new("Soft_leather_transition", 'SMOOTH')
    smooth.factor = 0.08
    smooth.iterations = 1
    bpy.ops.object.modifier_apply(modifier=smooth.name)
    set_smooth(hand)

    # Se conserva el resto de la manga tal como estaba y se agrupa con la
    # mano ya fusionada en el mismo objeto final.
    bpy.ops.object.select_all(action='DESELECT')
    unified_body.select_set(True)
    hand.select_set(True)
    bpy.context.view_layer.objects.active = unified_body
    bpy.ops.object.join()
    unified_body.name = f"{prefix}glove_complete"
    set_smooth(unified_body)

    # Ribete negro del puño (Mantenido)
    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.055*S, minor_radius=0.0021*S,
        major_segments=48, minor_segments=10, location=(0, 0, 0.0018*S)
    )
    rim = bpy.context.object
    rim.name = f"{prefix}black_cuff_binding"
    rim.scale = (1.16, 0.85, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    rim.data.materials.append(materials["strap"])
    move_to_collection(rim, collection)

    # Costura vertical del puño (Mantenida)
    seam_pts = [
        (0.059*S, -0.006*S, 0.006*S),
        (0.058*S, -0.006*S, 0.050*S),
        (0.057*S, -0.006*S, 0.100*S),
        (0.054*S, -0.006*S, 0.142*S),
    ]
    seam = create_curve_tube(f"{prefix}cuff_vertical_seam", seam_pts, 0.00055, materials["thread"], collection)

    return unified_body, rim, seam

# ============================================================
# 5. REFUERZOS Y COSTURAS (INTACTOS)
# ============================================================

def build_reinforcements(materials, collection, prefix="R_"):
    reinforcement = materials["reinforcement"]
    thread = materials["thread"]
    objects = []

    patch1 = create_flat_patch(
        f"{prefix}thumb_base_patch",
        center=(-0.041*S, -0.0355*S, 0.205*S),
        sx=0.017*S, sy=0.0023*S, sz=0.040*S,
        rotation=(math.radians(-5), math.radians(8), math.radians(-15)),
        material=reinforcement,
        collection=collection,
        bevel=0.004
    )
    objects.append(patch1)

    patch2 = create_flat_patch(
        f"{prefix}wrist_halfmoon_patch",
        center=(0.0, -0.0375*S, 0.151*S),
        sx=0.047*S, sy=0.0020*S, sz=0.018*S,
        rotation=(math.radians(-2), 0, 0),
        material=reinforcement,
        collection=collection,
        bevel=0.006
    )
    objects.append(patch2)

    patch3 = create_flat_patch(
        f"{prefix}palm_reinforcement",
        center=(-0.005*S, -0.0380*S, 0.215*S),
        sx=0.028*S, sy=0.0018*S, sz=0.033*S,
        rotation=(math.radians(-2), math.radians(-5), math.radians(-10)),
        material=reinforcement,
        collection=collection,
        bevel=0.008
    )
    objects.append(patch3)

    seam_wrist = [
        (-0.041*S, -0.0400*S, 0.142*S),
        (-0.026*S, -0.0400*S, 0.135*S),
        (0.000*S, -0.0400*S, 0.132*S),
        (0.027*S, -0.0400*S, 0.136*S),
        (0.041*S, -0.0400*S, 0.146*S),
    ]
    objects.append(create_curve_tube(f"{prefix}wrist_patch_seam", seam_wrist, 0.00042, thread, collection))

    seam_thumb = [
        (-0.055*S, -0.0390*S, 0.174*S),
        (-0.050*S, -0.0390*S, 0.198*S),
        (-0.047*S, -0.0390*S, 0.224*S),
        (-0.044*S, -0.0390*S, 0.246*S),
    ]
    objects.append(create_curve_tube(f"{prefix}thumb_patch_seam", seam_thumb, 0.00042, thread, collection))

    return objects

# ============================================================
# 6. HEBILLA MEJORADA (REALISTA Y CONJUNTO ÚNICO)
# ============================================================

def build_wrist_strap(materials, collection, prefix="R_"):
    strap_mat = materials["strap"]
    buckle_mat = materials["buckle"]

    # ============================================================
    # Correa principal de nylon
    # ============================================================
    bpy.ops.mesh.primitive_cube_add(location=(0.003*S, -0.0415*S, 0.168*S))
    strap = bpy.context.object
    strap.name = f"{prefix}wrist_strap"
    strap.scale = (0.036*S, 0.0022*S, 0.0072*S)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    strap.data.materials.append(strap_mat)
    add_bevel(strap, 0.0008, 2)
    move_to_collection(strap, collection)

    # ============================================================
    # Hebilla tipo ladder-lock de plástico negro (UNIFICADA)
    # ============================================================
    bx, by, bz = (-0.004*S, -0.0442*S, 0.168*S)

    buckle_parts = []

    def add_buckle_block(loc, scale, bevel=0.00055):
        bpy.ops.mesh.primitive_cube_add(location=loc)
        part = bpy.context.object
        part.scale = scale
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        part.data.materials.append(buckle_mat)
        add_bevel(part, bevel, 3)
        move_to_collection(part, collection)
        buckle_parts.append(part)

    outer_w = 0.0235 * S
    outer_h = 0.0190 * S
    side_t  = 0.0017 * S
    rail_t  = 0.00155 * S
    depth   = 0.0030 * S

    # Marco
    add_buckle_block((bx - outer_w/2, by, bz), (side_t, depth, outer_h/2))
    add_buckle_block((bx + outer_w/2, by, bz), (side_t, depth, outer_h/2))
    add_buckle_block((bx, by, bz + outer_h/2), (outer_w/2, depth, rail_t))
    add_buckle_block((bx, by, bz - outer_h/2), (outer_w/2, depth, rail_t))

    # Travesaños interiores
    add_buckle_block((bx, by - 0.00015*S, bz + 0.0030*S), (0.0093*S, depth*1.03, 0.00135*S), 0.00045)
    add_buckle_block((bx, by - 0.00015*S, bz - 0.0032*S), (0.0093*S, depth*1.03, 0.00135*S), 0.00045)
    add_buckle_block((bx, by - 0.00035*S, bz), (0.0090*S, depth*1.08, 0.00072*S), 0.00030)

    # Aleta lateral (pestaña de liberación)
    add_buckle_block((bx + outer_w/2 + 0.0023*S, by, bz + 0.0005*S), (0.0029*S, 0.0027*S, 0.0048*S), 0.00075)

    # UNIR LA HEBILLA EN UN SOLO OBJETO
    bpy.ops.object.select_all(action='DESELECT')
    for p in buckle_parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = buckle_parts[0]
    bpy.ops.object.join()
    buckle = bpy.context.object
    buckle.name = f"{prefix}buckle_ladder_lock_complete"
    set_smooth(buckle)

    # ============================================================
    # Cola suelta inclinada hacia el puño (Realismo)
    # ============================================================
    bpy.ops.mesh.primitive_cube_add(
        location=(0.020*S, -0.0424*S, 0.156*S),
        rotation=(math.radians(0), math.radians(10), math.radians(-32))
    )
    tail = bpy.context.object
    tail.name = f"{prefix}wrist_strap_tail"
    tail.scale = (0.015*S, 0.0022*S, 0.0070*S)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    tail.data.materials.append(strap_mat)
    add_bevel(tail, 0.0008, 2)
    move_to_collection(tail, collection)

    # Costuras negras: fijan visualmente la correa al dorso del guante.
    # Se mantienen discretas y pegadas a sus bordes, como en la referencia.
    stitched = []
    for zi, suffix in ((0.1615*S, "lower"), (0.1745*S, "upper")):
        seam = create_curve_tube(
            f"{prefix}strap_stitch_{suffix}",
            [(-0.032*S, -0.04415*S, zi), (0.038*S, -0.04415*S, zi)],
            0.00034*S,
            strap_mat,
            collection
        )
        stitched.append(seam)

    return [strap, buckle, tail] + stitched

# ============================================================
# 7. DETALLES DE PLIEGUES
# ============================================================

def build_folds(materials, collection, prefix="R_"):
    folds = []
    mat = materials["fold"]

    z_values = [0.258, 0.266]
    for j, z in enumerate(z_values):
        pts = [
            (-0.046*S, -0.0368*S, z*S),
            (-0.024*S, -0.0380*S, (z+0.002)*S),
            (0.000*S, -0.0385*S, (z+0.003)*S),
            (0.025*S, -0.0380*S, (z+0.002)*S),
            (0.045*S, -0.0368*S, z*S),
        ]
        folds.append(create_curve_tube(f"{prefix}finger_base_fold_{j}", pts, 0.00032, mat, collection))

    for j, z in enumerate([0.235, 0.247]):
        pts = [
            (-0.060*S, -0.035*S, z*S),
            (-0.067*S, -0.034*S, (z+0.003)*S),
            (-0.071*S, -0.032*S, (z+0.007)*S),
        ]
        folds.append(create_curve_tube(f"{prefix}thumb_fold_{j}", pts, 0.00030, mat, collection))

    return folds


# ============================================================
# 7B. SELLO / ETIQUETA IMPRESA EN LA CARNAZA
# ============================================================

def build_cuff_stamp(materials, collection, prefix="R_"):
    stamp_mat = materials["stamp"]
    objs = []

    y = -0.0466 * S
    zc = 0.068 * S
    half_w = 0.031 * S
    half_h = 0.014 * S
    line_t = 0.00055 * S
    depth = 0.00016 * S

    frame_specs = [
        ((0.0, y, zc + half_h), (half_w, depth, line_t)),
        ((0.0, y, zc - half_h), (half_w, depth, line_t)),
        ((-half_w, y, zc), (line_t, depth, half_h)),
        (( half_w, y, zc), (line_t, depth, half_h)),
    ]

    for i, (loc, sc) in enumerate(frame_specs):
        bpy.ops.mesh.primitive_cube_add(location=loc)
        bar = bpy.context.object
        bar.name = f"{prefix}stamp_frame_{i}"
        bar.scale = sc
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        bar.data.materials.append(stamp_mat)
        add_bevel(bar, 0.00035, 2)
        move_to_collection(bar, collection)
        objs.append(bar)

    bpy.ops.object.text_add(location=(0.0, y - 0.00025*S, zc + 0.0048*S), rotation=(math.radians(90), 0, 0))
    t1 = bpy.context.object
    t1.name = f"{prefix}stamp_text_fabricado"
    t1.data.body = "FABRICADO BAJO"
    t1.data.align_x = 'CENTER'
    t1.data.align_y = 'CENTER'
    t1.data.size = 0.0047 * S
    t1.data.extrude = 0.00010 * S
    t1.data.bevel_depth = 0.00003 * S
    t1.data.materials.append(stamp_mat)
    if prefix.startswith("L_"): t1.scale.x = -1.0
    move_to_collection(t1, collection)
    objs.append(t1)

    bpy.ops.object.text_add(location=(0.0, y - 0.00025*S, zc - 0.0046*S), rotation=(math.radians(90), 0, 0))
    t2 = bpy.context.object
    t2.name = f"{prefix}stamp_text_norma"
    t2.data.body = "NORMA INEN 876"
    t2.data.align_x = 'CENTER'
    t2.data.align_y = 'CENTER'
    t2.data.size = 0.0053 * S
    t2.data.extrude = 0.00010 * S
    t2.data.bevel_depth = 0.00003 * S
    t2.data.materials.append(stamp_mat)
    if prefix.startswith("L_"): t2.scale.x = -1.0
    move_to_collection(t2, collection)
    objs.append(t2)

    return objs

# ============================================================
# 8. CREACIÓN DEL GUANTE
# ============================================================

def create_single_glove(materials, collection, prefix="R_"):
    root_parts = []

    # Se genera la pieza única (Caña + Mano + Dedos unidos físicamente)
    unified_body, rim, cuff_seam = build_unified_glove_body_and_fingers(materials, collection, prefix)
    
    # Las antiguas fichas/placas blancas alrededor de la hebilla se omiten.
    # No formaban parte del guante de referencia.
    reinforcements = []
    strap_parts = build_wrist_strap(materials, collection, prefix)
    folds = build_folds(materials, collection, prefix)
    stamp_parts = build_cuff_stamp(materials, collection, prefix)

    root_parts.extend([unified_body, rim, cuff_seam])

    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0, 0))
    root = bpy.context.object
    root.name = f"Glove_{prefix[:-1]}_ROOT"
    move_to_collection(root, collection)

    for obj in list(collection.objects):
        if obj.name.startswith(prefix):
            obj.parent = root

    return root

# ============================================================
# 9. PREVIEW
# ============================================================

def setup_preview(collection):
    if CREATE_GROUND:
        bpy.ops.mesh.primitive_plane_add(size=1.2, location=(0, 0, -0.005))
        ground = bpy.context.object
        ground.name = "Preview_Ground"
        ground.data.materials.append(
            make_principled_material("MAT_Ground", (0.08, 0.08, 0.08, 1.0), 0.78)
        )
        move_to_collection(ground, collection)

    bpy.ops.object.camera_add(
        location=(0.46*S, -0.72*S, 0.34*S),
        rotation=(math.radians(68), 0, math.radians(34))
    )
    cam = bpy.context.object
    cam.name = "Preview_Camera"
    bpy.context.scene.camera = cam

    target = Vector((0.0, 0.0, 0.19*S))
    direction = target - cam.location
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

    bpy.ops.object.light_add(type='AREA', location=(0.25*S, -0.35*S, 0.55*S))
    key = bpy.context.object
    key.name = "Key_Light"
    key.data.energy = 700
    key.data.shape = 'DISK'
    key.data.size = 0.35*S

    bpy.ops.object.light_add(type='AREA', location=(-0.35*S, -0.10*S, 0.38*S))
    fill = bpy.context.object
    fill.name = "Fill_Light"
    fill.data.energy = 350
    fill.data.size = 0.28*S

    bpy.ops.object.light_add(type='AREA', location=(0.0*S, 0.32*S, 0.45*S))
    rim = bpy.context.object
    rim.name = "Rim_Light"
    rim.data.energy = 450
    rim.data.size = 0.25*S

# ============================================================
# 10. EJECUCIÓN
# ============================================================

def build_model():
    clear_scene()
    collection = get_or_create_collection(COLLECTION_NAME)

    materials = {
        "leather": make_leather_material(
            "MAT_Leather_GrayWhite",
            LEATHER_COLOR,
            roughness=0.84,
            grain_scale=125.0,
            bump_strength=0.20,
            bump_distance=0.0011
        ),
        "reinforcement": make_leather_material(
            "MAT_Leather_Reinforcement",
            (0.54, 0.52, 0.48, 1.0),
            roughness=0.88,
            grain_scale=105.0,
            bump_strength=0.24,
            bump_distance=0.0013
        ),
        "suede": make_suede_material("MAT_Suede_OrangeBrown", SUEDE_COLOR),
        "strap": make_principled_material("MAT_Black_Nylon", STRAP_COLOR, roughness=0.78),
        "buckle": make_principled_material("MAT_Black_Buckle", BUCKLE_COLOR, roughness=0.48),
        "thread": make_principled_material("MAT_Stitch_Thread", THREAD_COLOR, roughness=0.88),
        "fold": make_principled_material("MAT_Leather_Fold", LEATHER_DARK, roughness=0.92),
        "stamp": make_principled_material("MAT_Cuff_Stamp", (0.075, 0.030, 0.018, 1.0), roughness=0.96),
    }

    # Guante derecho
    right = create_single_glove(materials, collection, prefix="R_")
    right.location = (0.105*S, 0.0, 0.0)
    right.rotation_euler.z = math.radians(-4)

    # Guante izquierdo: geometría espejo en X
    left = create_single_glove(materials, collection, prefix="L_")
    left.scale.x = -1.0
    left.location = (-0.105*S, 0.0, 0.0)
    left.rotation_euler.z = math.radians(4)

    if CREATE_PREVIEW:
        setup_preview(collection)

    # Activar sombreado de materiales automáticamente
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            for space in area.spaces:
                if space.type == 'VIEW_3D':
                    space.shading.type = 'MATERIAL'

    print("=" * 72)
    print("[ÉXITO] Par de guantes protectores de cuero generado.")
    print("Correcciones Aplicadas:")
    print("1. Índice y dedo medio separados con espacios naturales.")
    print("2. Pulgar sólido, uniforme y sin hueco en la punta.")
    print("3. Transición palma-dedos aplanada y con malla refinada.")
    print("=" * 72)

    output_blend = r"C:\Users\Usuario\Documents\Codex\2026-08-04\mi\outputs\Guantes_cuero_ACABADOS_FINALES.blend"
    bpy.ops.wm.save_as_mainfile(filepath=output_blend)
    print(f"[GUARDADO] {output_blend}")

if __name__ == "__main__":
    build_model()
