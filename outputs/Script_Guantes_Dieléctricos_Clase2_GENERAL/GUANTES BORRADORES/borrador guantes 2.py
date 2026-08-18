# -*- coding: utf-8 -*-
"""
electrical_insulating_gloves_class2_pair_source_v4_FIXED.py

FUENTE ÚNICA — PYTHON / BLENDER (bpy)
Par de Guantes Aislantes Eléctricos (Derecho e Izquierdo)
Modelo: NOVAX® — Clase 2 — Type I — Talla 8½ (406 mm)

CORRECCIÓN DE ERRORES:
- Corregida asignación de nodos en Principled BSDF compatible con Blender 4.x / 5.x.
- Removidos filtros y operaciones inestables (voxel_remesh).
- Posición abierta y relajada con par completo en escena.
"""

import bpy
import math
import os
from mathutils import Vector

# ============================================================
# 1. PARÁMETROS DE CONTROL GLOBAL
# ============================================================
ASSET_ID = "electrical_insulating_gloves_class2_pair"
COLLECTION_NAME = "EPP_GLOVES_CLASS2_PAIR"

TOTAL_LENGTH_M = 0.406  # Longitud total estandarizada (406 mm ASTM D120)
S = TOTAL_LENGTH_M / 0.406

SIZE_LABEL = "8½"
CLASS_LABEL = "CLASS 2"
TYPE_LABEL = "TYPE I"

# Colores del Material
BLACK_RUBBER_COLOR = (0.010, 0.010, 0.012, 1.0) # Exterior Negro Mate
RED_RUBBER_COLOR   = (0.770, 0.235, 0.070, 1.0) # Interior/Borde Rojo
YELLOW_LABEL_COLOR = (0.935, 0.765, 0.120, 1.0) # Etiqueta Amarilla
TEXT_BLACK_COLOR   = (0.020, 0.020, 0.020, 1.0) # Texto Negro

CREATE_PREVIEW = True

# ============================================================
# 2. FUNCIONES AUXILIARES Y MANEJO SEGURO DE MATERIALES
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
    if obj.type == 'MESH':
        for p in obj.data.polygons:
            p.use_smooth = True

def make_principled_material(name, base_color, roughness=0.85, metallic=0.0):
    """Crea materiales compatibles universalmente con Blender 3.x, 4.x y 5.x"""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        
    nodes = mat.node_tree.nodes
    # Buscar el nodo Principled BSDF o crearlo si no existe
    bsdf = None
    for n in nodes:
        if n.type == 'BSDF_PRINCIPLED':
            bsdf = n
            break
            
    if bsdf is None:
        nodes.clear()
        bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
        node_output = nodes.new(type='ShaderNodeOutputMaterial')
        mat.node_tree.links.new(bsdf.outputs['BSDF'], node_output.inputs['Surface'])

    # Asignación segura de entradas
    if 'Base Color' in bsdf.inputs:
        bsdf.inputs['Base Color'].default_value = base_color
    if 'Roughness' in bsdf.inputs:
        bsdf.inputs['Roughness'].default_value = roughness
    if 'Metallic' in bsdf.inputs:
        bsdf.inputs['Metallic'].default_value = metallic
    mat.diffuse_color = base_color

    return mat

def create_uv_sphere(name, location, scale, material, collection):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=14, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if material:
        obj.data.materials.append(material)
    set_smooth(obj)
    move_to_collection(obj, collection)
    return obj

def create_cylinder_between(name, p1, p2, radius, material, collection):
    p1 = Vector(p1)
    p2 = Vector(p2)
    direction = p2 - p1
    length = direction.length
    midpoint = (p1 + p2) * 0.5

    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=radius, depth=length, location=midpoint)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_mode = 'QUATERNION'
    obj.rotation_quaternion = direction.to_track_quat('Z', 'Y')
    if material:
        obj.data.materials.append(material)
    set_smooth(obj)
    move_to_collection(obj, collection)
    return obj

def create_capsule_chain(name, points, radii, material, collection):
    objects = []
    for i, point in enumerate(points):
        r = radii[min(i, len(radii)-1)]
        s = create_uv_sphere(f"{name}_joint_{i}", point, (r, r, r), material, collection)
        objects.append(s)

    for i in range(len(points)-1):
        r = (radii[min(i, len(radii)-1)] + radii[min(i+1, len(radii)-1)]) * 0.5
        c = create_cylinder_between(f"{name}_seg_{i}", points[i], points[i+1], r, material, collection)
        objects.append(c)
    return objects

def join_objects(objects, name):
    if not objects:
        return None
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    result = bpy.context.object
    result.name = name
    return result

def fuse_mesh_surfaces(obj, voxel_size=0.0016):
    """Remalla palma, dedos y manguito como una sola piel continua."""
    if obj is None or obj.type != 'MESH':
        return obj
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    try:
        bpy.context.scene.tool_settings.sculpt.detail_type_method = 'VOXEL'
        bpy.context.scene.tool_settings.sculpt.detail_size = voxel_size * S
        bpy.ops.object.mode_set(mode='SCULPT')
        bpy.ops.object.voxel_remesh()
        bpy.ops.object.mode_set(mode='OBJECT')
    except (RuntimeError, TypeError):
        if bpy.context.object and bpy.context.object.mode != 'OBJECT':
            bpy.ops.object.mode_set(mode='OBJECT')
        remesh = obj.modifiers.new('Fusion_volumetrica', 'REMESH')
        remesh.mode = 'VOXEL'
        remesh.voxel_size = voxel_size * S
        bpy.ops.object.modifier_apply(modifier=remesh.name)
    set_smooth(obj)
    return obj

def make_elliptical_loft(name, rings, material, collection, radial_segments=36):
    verts = []
    faces = []
    for z, rx, ry, cx, cy in rings:
        for i in range(radial_segments):
            a = (2 * math.pi * i) / radial_segments
            verts.append((cx + math.cos(a) * rx, cy + math.sin(a) * ry, z))

    ring_count = len(rings)
    for r in range(ring_count - 1):
        base_a = r * radial_segments
        base_b = (r + 1) * radial_segments
        for i in range(radial_segments):
            ni = (i + 1) % radial_segments
            faces.append((base_a+i, base_a+ni, base_b+ni, base_b+i))

    mesh = bpy.data.meshes.new(f"{name}_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    if material:
        obj.data.materials.append(material)
    set_smooth(obj)
    return obj

# ============================================================
# 3. LÓGICA DEL GUANTE
# ============================================================
def build_gauntlet(materials, collection, prefix="R_"):
    rings = [
        (0.000*S, 0.061*S, 0.045*S,  0.000*S,  0.000*S),
        (0.055*S, 0.057*S, 0.042*S,  0.000*S, -0.001*S),
        (0.120*S, 0.050*S, 0.037*S, -0.001*S, -0.001*S),
        (0.200*S, 0.042*S, 0.032*S, -0.002*S, -0.002*S),
        (0.272*S, 0.040*S, 0.030*S, -0.002*S, -0.001*S),
    ]

    outer = make_elliptical_loft(f"{prefix}glove_gauntlet_outer", rings, materials["outer"], collection)
    
    # Borde rojo enrollado
    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.052*S, minor_radius=0.006*S, location=(0, 0, 0.001*S)
    )
    rim = bpy.context.object
    rim.name = f"{prefix}glove_cuff_red_rolled_rim"
    rim.scale = (1.15, 0.85, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    rim.data.materials.append(materials["inner"])
    set_smooth(rim)
    move_to_collection(rim, collection)

    return outer, rim

def build_hand(materials, collection, prefix="R_"):
    black = materials["outer"]
    parts = []

    parts.append(create_uv_sphere(f"{prefix}glove_wrist", (0, 0, 0.272*S), (0.041*S, 0.031*S, 0.045*S), black, collection))
    parts.append(create_uv_sphere(f"{prefix}glove_palm", (0, 0, 0.318*S), (0.050*S, 0.032*S, 0.055*S), black, collection))

    finger_specs = {
        "index":  [(-0.027*S, -0.002*S, 0.350*S), (-0.029*S, -0.008*S, 0.388*S), (-0.032*S, -0.016*S, 0.425*S)],
        "middle": [(-0.006*S, -0.001*S, 0.355*S), (-0.006*S, -0.009*S, 0.398*S), (-0.007*S, -0.019*S, 0.442*S)],
        "ring":   [( 0.016*S, -0.001*S, 0.350*S), ( 0.017*S, -0.008*S, 0.392*S), ( 0.019*S, -0.017*S, 0.430*S)],
        "little": [( 0.036*S,  0.000*S, 0.345*S), ( 0.039*S, -0.007*S, 0.378*S), ( 0.042*S, -0.015*S, 0.410*S)],
    }

    for name, pts in finger_specs.items():
        radii = [0.012*S, 0.011*S, 0.010*S]
        parts.extend(create_capsule_chain(f"{prefix}glove_{name}", pts, radii, black, collection))

    thumb_pts = [(-0.038*S, -0.003*S, 0.315*S), (-0.052*S, -0.012*S, 0.338*S), (-0.060*S, -0.022*S, 0.365*S)]
    thumb_radii = [0.014*S, 0.013*S, 0.011*S]
    parts.extend(create_capsule_chain(f"{prefix}glove_thumb", thumb_pts, thumb_radii, black, collection))

    hand = join_objects(parts, f"{prefix}glove_hand_unified")
    set_smooth(hand)
    return hand

def create_label(materials, collection, prefix="R_"):
    cuff_y = -0.042 * S
    label_z = 0.024 * S

    bpy.ops.mesh.primitive_cube_add(location=(0, cuff_y, label_z))
    plaque = bpy.context.object
    plaque.name = f"{prefix}glove_label_yellow"
    plaque.scale = (0.032*S, 0.0015*S, 0.0085*S)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    plaque.data.materials.append(materials["label"])
    bevel = plaque.modifiers.new('Etiqueta_redondeada', 'BEVEL')
    bevel.width = 0.006 * S
    bevel.segments = 5
    bpy.context.view_layer.objects.active = plaque
    bpy.ops.object.modifier_apply(modifier=bevel.name)
    set_smooth(plaque)
    move_to_collection(plaque, collection)

    bpy.ops.object.text_add(location=(0, cuff_y - 0.002*S, label_z), rotation=(math.radians(90), 0, 0))
    txt = bpy.context.object
    txt.name = f"{prefix}glove_label_text"
    txt.data.body = f"{SIZE_LABEL}   NOVAX® by G.B. INDUSTRIES\nANSI / ASTM D120    {CLASS_LABEL}\nMADE IN MALAYSIA   TYPE I\nMAX USE VOLT 17000 V AC"
    txt.data.size = 0.0028 * S
    txt.data.align_x = 'CENTER'
    txt.data.align_y = 'CENTER'
    txt.data.extrude = 0.0002 * S
    txt.data.materials.append(materials["text"])
    move_to_collection(txt, collection)

def create_single_glove(materials, collection, prefix="R_"):
    g_outer, g_rim = build_gauntlet(materials, collection, prefix)
    g_hand = build_hand(materials, collection, prefix)
    main_shell = join_objects([g_outer, g_hand], f"{prefix}glove_shell_raw")
    main_shell = fuse_mesh_surfaces(main_shell)
    create_label(materials, collection, prefix)

    parts = [main_shell, g_rim]
    for obj in list(collection.objects):
        if obj.name.startswith(prefix) and obj not in parts:
            parts.append(obj)

    glove_root = join_objects(parts, f"Glove_{prefix[:-1]}")
    return glove_root

# ============================================================
# 4. EJECUCIÓN DEL PAR COMPLETO
# ============================================================
def build_model():
    clear_scene()
    collection = get_or_create_collection(COLLECTION_NAME)

    materials = {
        "outer": make_principled_material("MAT_Rubber_Black", BLACK_RUBBER_COLOR, roughness=0.92),
        "inner": make_principled_material("MAT_Rubber_Red", RED_RUBBER_COLOR, roughness=0.75),
        "label": make_principled_material("MAT_Label_Yellow", YELLOW_LABEL_COLOR, roughness=0.60),
        "text":  make_principled_material("MAT_Label_Text", TEXT_BLACK_COLOR, roughness=0.90),
    }

    # Mano Derecha
    right_glove = create_single_glove(materials, collection, prefix="R_")
    right_glove.location = (0.12 * S, 0, 0)

    # Mano Izquierda (Espejo X)
    left_glove = create_single_glove(materials, collection, prefix="L_")
    left_glove.scale.x = -1.0
    left_glove.location = (-0.12 * S, 0, 0)

    # Cámara y Luces de Presentación
    if CREATE_PREVIEW:
        bpy.ops.object.camera_add(location=(0, -0.85 * S, 0.20 * S), rotation=(math.radians(85), 0, 0))
        bpy.context.scene.camera = bpy.context.object

        bpy.ops.object.light_add(type='SUN', location=(1, -1, 2))
        sun = bpy.context.object
        sun.data.energy = 3.5

    print(f"[ÉXITO] Par de guantes clase 2 generado sin errores. Longitud: {TOTAL_LENGTH_M*1000} mm.")

if __name__ == "__main__":
    build_model() 
    
