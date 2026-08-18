# -*- coding: utf-8 -*-
"""
guantes_novax_v10.py
Modelo: Par de Guantes NOVAX® Clase 2 (406 mm)
IMPORTANTE: Ejecutar en la pestaña Scripting dentro de BLENDER.
"""

import bpy
import math
from mathutils import Vector

# ============================================================
# 1. PARÁMETROS GLOBALES
# ============================================================
TOTAL_LENGTH_M = 0.406  # 406 mm exactos ASTM D120
S = TOTAL_LENGTH_M / 0.406

COLOR_NEGRO_EXTERIOR = (0.01, 0.01, 0.01, 1.0)
COLOR_ROJO_INTERIOR  = (0.85, 0.12, 0.03, 1.0)
COLOR_AMARILLO_LABEL = (0.95, 0.75, 0.05, 1.0)
COLOR_NEGRO_TEXTO    = (0.01, 0.01, 0.01, 1.0)

# ============================================================
# 2. FUNCIONES BASE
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

def create_real_material(name, color, roughness=0.85):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        
    nodes = mat.node_tree.nodes
    nodes.clear()
    
    bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
    output = nodes.new(type='ShaderNodeOutputMaterial')
    mat.node_tree.links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])
    
    bsdf.inputs['Base Color'].default_value = color
    bsdf.inputs['Roughness'].default_value = roughness
    return mat

def create_smooth_capsule_finger(name, points, radius, material, collection):
    parts = []
    for i in range(len(points)-1):
        p1, p2 = Vector(points[i]), Vector(points[i+1])
        direction = p2 - p1
        length = direction.length
        midpoint = (p1 + p2) * 0.5
        
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=radius, depth=length, location=midpoint)
        cyl = bpy.context.object
        cyl.rotation_mode = 'QUATERNION'
        cyl.rotation_quaternion = direction.to_track_quat('Z', 'Y')
        parts.append(cyl)
        
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, location=p1)
        sph = bpy.context.object
        sph.scale = (radius, radius, radius)
        bpy.ops.object.transform_apply(scale=True)
        parts.append(sph)
        
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, location=points[-1])
    sph_tip = bpy.context.object
    sph_tip.scale = (radius, radius, radius)
    bpy.ops.object.transform_apply(scale=True)
    parts.append(sph_tip)

    bpy.ops.object.select_all(action='DESELECT')
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    
    finger = bpy.context.object
    finger.name = name
    if material:
        finger.data.materials.append(material)
    move_to_collection(finger, collection)
    return finger

def fuse_body_surface(obj, voxel_size=0.0015):
    """Fusiona palma, manga y dedos manteniendo la silueta organica."""
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    remesh = obj.modifiers.new('Union_piel_continua', 'REMESH')
    remesh.mode = 'VOXEL'
    remesh.voxel_size = voxel_size * S
    bpy.ops.object.modifier_apply(modifier=remesh.name)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj

def build_organic_glove(materials, collection, prefix="R_"):
    black = materials["black"]
    parts = []

    # 1. Manga
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.058*S, depth=0.28*S, location=(0, 0, 0.14*S))
    manga = bpy.context.object
    manga.name = f"{prefix}manga"
    manga.scale = (1.0, 0.72, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    manga.data.materials.append(black)
    parts.append(manga)

    # 2. Palma
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, location=(0, 0, 0.31*S))
    palma = bpy.context.object
    palma.name = f"{prefix}palma"
    palma.scale = (0.052*S, 0.032*S, 0.058*S)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    palma.data.materials.append(black)
    parts.append(palma)

    # 3. Dedos
    finger_data = {
        "index":  [(-0.028*S, -0.003*S, 0.350*S), (-0.031*S, -0.012*S, 0.390*S), (-0.034*S, -0.022*S, 0.425*S)],
        "middle": [(-0.006*S, -0.002*S, 0.355*S), (-0.007*S, -0.012*S, 0.400*S), (-0.008*S, -0.024*S, 0.442*S)],
        "ring":   [( 0.016*S, -0.002*S, 0.350*S), ( 0.018*S, -0.011*S, 0.392*S), ( 0.020*S, -0.021*S, 0.430*S)],
        "little": [( 0.036*S,  0.000*S, 0.342*S), ( 0.039*S, -0.009*S, 0.378*S), ( 0.042*S, -0.018*S, 0.408*S)],
    }

    for fname, pts in finger_data.items():
        f_obj = create_smooth_capsule_finger(f"{prefix}finger_{fname}", pts, 0.0118*S, black, collection)
        parts.append(f_obj)

    thumb_pts = [(-0.038*S, -0.003*S, 0.315*S), (-0.054*S, -0.014*S, 0.338*S), (-0.063*S, -0.025*S, 0.365*S)]
    thumb_obj = create_smooth_capsule_finger(f"{prefix}thumb", thumb_pts, 0.0135*S, black, collection)
    parts.append(thumb_obj)

    bpy.ops.object.select_all(action='DESELECT')
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    
    glove_body = bpy.context.object
    glove_body.name = f"{prefix}Glove_Body"
    glove_body = fuse_body_surface(glove_body)

    # 4. Borde Rojo
    bpy.ops.mesh.primitive_torus_add(major_radius=0.053*S, minor_radius=0.006*S, location=(0, 0, 0.001*S))
    rim = bpy.context.object
    rim.name = f"{prefix}cuff_red_rim"
    rim.scale = (1.0, 0.72, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    rim.data.materials.append(materials["red"])
    move_to_collection(rim, collection)

    # 5. Etiqueta Amarilla NOVAX
    # En la referencia la etiqueta esta pegada al frente, justo encima del aro.
    cuff_y, label_z = -0.041 * S, 0.026 * S
    bpy.ops.mesh.primitive_cube_add(location=(0, cuff_y, label_z))
    plaque = bpy.context.object
    plaque.name = f"{prefix}label_yellow"
    plaque.scale = (0.034*S, 0.001*S, 0.013*S)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    plaque.data.materials.append(materials["yellow"])
    bevel = plaque.modifiers.new('Bordes_redondeados', 'BEVEL')
    bevel.width = 0.006 * S
    bevel.segments = 4
    bpy.context.view_layer.objects.active = plaque
    bpy.ops.object.modifier_apply(modifier=bevel.name)
    move_to_collection(plaque, collection)

    bpy.ops.object.text_add(location=(0, cuff_y - 0.0015*S, label_z), rotation=(math.radians(90), 0, 0))
    txt = bpy.context.object
    txt.name = f"{prefix}label_text"
    txt.data.body = "NOVAX®\n8½ | CLASS 2\n17000 V AC"
    txt.data.size = 0.0028 * S
    txt.data.align_x = 'CENTER'
    txt.data.align_y = 'CENTER'
    txt.data.extrude = 0.0002 * S
    txt.data.materials.append(materials["text"])
    move_to_collection(txt, collection)

    # El aro, la placa y el texto deben seguir al cuerpo al mover cada guante.
    rim.parent = glove_body
    plaque.parent = glove_body
    txt.parent = glove_body

    return glove_body

# ============================================================
# 3. EJECUCIÓN
# ============================================================
def build_model():
    clear_scene()
    collection = get_or_create_collection("EPP_GLOVES_NOVAX")

    materials = {
        "black":  create_real_material("MAT_Black_Rubber", COLOR_NEGRO_EXTERIOR, roughness=0.90),
        "red":    create_real_material("MAT_Red_Rubber", COLOR_ROJO_INTERIOR, roughness=0.70),
        "yellow": create_real_material("MAT_Yellow_Label", COLOR_AMARILLO_LABEL, roughness=0.50),
        "text":   create_real_material("MAT_Text_Black", COLOR_NEGRO_TEXTO, roughness=0.95),
    }

    right = build_organic_glove(materials, collection, prefix="R_")
    right.location = (0.13 * S, 0, 0)

    left = build_organic_glove(materials, collection, prefix="L_")
    left.scale.x = -1.0
    left.location = (-0.13 * S, 0, 0)

    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            for space in area.spaces:
                if space.type == 'VIEW_3D':
                    space.shading.type = 'MATERIAL'

    print("[ÉXITO] Modelo generado.")

if __name__ == "__main__":
    build_model()
