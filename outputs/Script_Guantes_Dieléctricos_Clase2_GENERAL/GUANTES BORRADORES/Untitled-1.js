# -*- coding: utf-8 -*-
"""
electrical_insulating_glove_class2_right_source.py

FUENTE ÚNICA — MODELADO PROCEDURAL EN BLENDER
Guante aislante eléctrico derecho — Clase 2 — Type I — talla 8½

Referencia visual:
- Exterior negro mate.
- Interior / labio del puño rojo-anaranjado.
- Puño largo y ensanchado, según fotografías proporcionadas.
- Etiqueta amarilla NOVAX® by G.B. INDUSTRIES.
- Marcado visual: ANSI / ASTM, D120, CLASS 2, TYPE I,
  MAX USE VOLT 17000 V AC.
- Marcado posterior de referencia: APR 2014 / 3045206.

IMPORTANTE:
- Este modelo es una representación visual/didáctica.
- No constituye certificación del EPP ni sustituye documentación del fabricante.
- Las proporciones se ajustan visualmente a las referencias y talla indicada.
- 1 unidad Blender = 1 metro.
- El parámetro TOTAL_LENGTH_M permite corregir la escala global sin
  rediseñar la geometría.

REQUISITOS:
- Blender 4.x recomendado.
- No requiere complementos externos.
- No requiere Three.js Serious Game Suite para modelarse.

USO:
1. Abrir Blender > Scripting.
2. Crear un script nuevo.
3. Pegar este archivo completo.
4. Ejecutar Run Script.
5. Ajustar parámetros únicamente en CONFIG.
6. Para exportar GLB, establecer EXPORT_GLB = True y volver a ejecutar.

SALIDA:
- Colección: EPP_GLOVE_CLASS2_RIGHT
- Objeto raíz: electrical_insulating_glove_class2_right
- GLB opcional: electrical_insulating_glove_class2_right.glb
"""

import bpy
import math
import os
from mathutils import Vector

# ======================================================================
# CONFIGURACIÓN ÚNICA DEL MODELO
# ======================================================================

ASSET_ID = "electrical_insulating_glove_class2_right"
COLLECTION_NAME = "EPP_GLOVE_CLASS2_RIGHT"

# Escala global visual.
# La longitud exacta del producto no se deduce únicamente de la talla/clase.
# 0.405 m se usa como baseline visual fácilmente ajustable.
TOTAL_LENGTH_M = 0.405
BASELINE_LENGTH_M = 0.405
S = TOTAL_LENGTH_M / BASELINE_LENGTH_M

# Identidad visual/técnica tomada de la referencia suministrada.
SIZE_LABEL = "8½"
CLASS_LABEL = "CLASS 2"
TYPE_LABEL = "TYPE I"
STANDARD_LABEL = "ANSI / ASTM"
ASTM_LABEL = "D120"
VOLTAGE_LABEL = "MAX USE VOLT 17000 V AC"
MANUFACTURER_LABEL = "NOVAX® by G.B. INDUSTRIES"
ORIGIN_LABEL = "MADE IN MALAYSIA"
BATCH_TOP = "APR 2014"
BATCH_BOTTOM = "3045206"

# Apariencia
BLACK_RUBBER = (0.018, 0.022, 0.026, 1.0)
RED_RUBBER = (0.62, 0.105, 0.035, 1.0)
YELLOW_LABEL = (0.93, 0.64, 0.055, 1.0)
TEXT_BLACK = (0.008, 0.008, 0.008, 1.0)
STAMP_GREY = (0.62, 0.62, 0.62, 1.0)

# Calidad / optimización
VOXEL_SIZE = 0.00225 * S
HAND_DECIMATE_RATIO = 0.72
BEVEL_SEGMENTS = 4
RADIAL_SEGMENTS = 72

# Exportación
EXPORT_GLB = False
EXPORT_BLEND = False
EXPORT_DIRECTORY = bpy.path.abspath("//")
GLB_NAME = f"{ASSET_ID}.glb"
BLEND_NAME = f"{ASSET_ID}.blend"

# Preview
CREATE_PREVIEW_SCENE = True
ADD_REFERENCE_GRID = True


# ======================================================================
# UTILIDADES
# ======================================================================

def reset_scene():
    """Limpia únicamente la escena Blender actual."""
    if bpy.context.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')

    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)

    for datablocks in (
        bpy.data.meshes,
        bpy.data.curves,
        bpy.data.materials,
        bpy.data.cameras,
        bpy.data.lights,
    ):
        # No eliminamos aquí para evitar invalidar referencias durante ejecución.
        pass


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


def make_principled_material(name, base_color, roughness=0.8, metallic=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True

    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        if bsdf.inputs.get("Base Color"):
            bsdf.inputs["Base Color"].default_value = base_color
        if bsdf.inputs.get("Roughness"):
            bsdf.inputs["Roughness"].default_value = roughness
        if bsdf.inputs.get("Metallic"):
            bsdf.inputs["Metallic"].default_value = metallic

    return mat


def add_bevel(obj, width, segments=3):
    mod = obj.modifiers.new(name="Bevel", type='BEVEL')
    mod.width = width
    mod.segments = segments
    mod.limit_method = 'ANGLE'
    return mod


def set_smooth(obj):
    if obj.type == 'MESH':
        for poly in obj.data.polygons:
            poly.use_smooth = True


def apply_modifier(obj, modifier_name):
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    try:
        bpy.ops.object.modifier_apply(modifier=modifier_name)
    finally:
        obj.select_set(False)


def create_uv_sphere(name, location, scale, material, collection, segments=32, rings=20):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=segments,
        ring_count=rings,
        location=location
    )
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    if material:
        obj.data.materials.append(material)

    set_smooth(obj)
    move_to_collection(obj, collection)
    return obj


def create_cylinder_between(name, p1, p2, radius, material, collection, vertices=24):
    p1 = Vector(p1)
    p2 = Vector(p2)
    direction = p2 - p1
    length = direction.length

    if length <= 1e-8:
        raise ValueError(f"Segmento inválido en {name}")

    midpoint = (p1 + p2) * 0.5

    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices,
        radius=radius,
        depth=length,
        location=midpoint
    )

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
    """
    Crea un dedo como cilindros + esferas solapadas.
    Luego todos los dedos y la palma se fusionan mediante voxel remesh.
    """
    objects = []

    for i, point in enumerate(points):
        radius = radii[min(i, len(radii) - 1)]
        sphere = create_uv_sphere(
            f"{name}_joint_{i:02d}",
            point,
            (radius, radius * 0.98, radius),
            material,
            collection,
            segments=24,
            rings=16
        )
        objects.append(sphere)

    for i in range(len(points) - 1):
        r = (radii[min(i, len(radii)-1)] + radii[min(i+1, len(radii)-1)]) * 0.5
        cyl = create_cylinder_between(
            f"{name}_segment_{i:02d}",
            points[i],
            points[i + 1],
            r,
            material,
            collection,
            vertices=24
        )
        objects.append(cyl)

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


def voxel_union(obj, voxel_size):
    """
    Fusiona las piezas orgánicas del guante.
    Blender utiliza el voxel remesh del propio objeto Mesh.
    """
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)

    if hasattr(obj.data, "remesh_voxel_size"):
        obj.data.remesh_voxel_size = voxel_size

    try:
        bpy.ops.object.voxel_remesh()
    except Exception as exc:
        print(f"[WARN] Voxel remesh no pudo ejecutarse automáticamente: {exc}")

    set_smooth(obj)
    obj.select_set(False)


def decimate(obj, ratio):
    if ratio >= 0.999:
        return

    mod = obj.modifiers.new(name="Runtime_Decimate", type='DECIMATE')
    mod.ratio = ratio
    mod.use_collapse_triangulate = False

    try:
        apply_modifier(obj, mod.name)
    except Exception as exc:
        print(f"[WARN] Decimate no aplicado: {exc}")


def make_elliptical_loft(
    name,
    rings,
    material,
    collection,
    radial_segments=72,
    close_top=False,
    close_bottom=False
):
    """
    rings:
      [(z, radius_x, radius_y, center_x, center_y), ...]
    """
    verts = []
    faces = []

    for z, rx, ry, cx, cy in rings:
        for i in range(radial_segments):
            a = (2.0 * math.pi * i) / radial_segments
            verts.append((
                cx + math.cos(a) * rx,
                cy + math.sin(a) * ry,
                z
            ))

    ring_count = len(rings)

    for r in range(ring_count - 1):
        base_a = r * radial_segments
        base_b = (r + 1) * radial_segments

        for i in range(radial_segments):
            ni = (i + 1) % radial_segments
            faces.append((
                base_a + i,
                base_a + ni,
                base_b + ni,
                base_b + i
            ))

    if close_bottom:
        center_index = len(verts)
        z, rx, ry, cx, cy = rings[0]
        verts.append((cx, cy, z))
        for i in range(radial_segments):
            ni = (i + 1) % radial_segments
            faces.append((center_index, ni, i))

    if close_top:
        center_index = len(verts)
        z, rx, ry, cx, cy = rings[-1]
        verts.append((cx, cy, z))
        base = (ring_count - 1) * radial_segments
        for i in range(radial_segments):
            ni = (i + 1) % radial_segments
            faces.append((center_index, base + i, base + ni))

    mesh = bpy.data.meshes.new(f"{name}_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)

    if material:
        obj.data.materials.append(material)

    set_smooth(obj)
    return obj


def create_elliptical_rim(name, z, rx, ry, tube_radius, material, collection):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=1.0,
        minor_radius=tube_radius,
        major_segments=96,
        minor_segments=16,
        location=(0, 0, z)
    )
    rim = bpy.context.object
    rim.name = name

    # El torus se escala para coincidir con la abertura elíptica.
    rim.scale.x = rx
    rim.scale.y = ry
    rim.scale.z = 1.0
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    if material:
        rim.data.materials.append(material)

    set_smooth(rim)
    move_to_collection(rim, collection)
    return rim


def make_text_mesh(
    text,
    name,
    location,
    rotation,
    size,
    material,
    collection,
    align_x='CENTER',
    align_y='CENTER',
    extrude=0.00012,
    space_character=1.0
):
    bpy.ops.object.text_add(location=location, rotation=rotation)
    obj = bpy.context.object
    obj.name = name

    obj.data.body = text
    obj.data.align_x = align_x
    obj.data.align_y = align_y
    obj.data.size = size
    obj.data.extrude = extrude
    obj.data.bevel_depth = extrude * 0.16
    obj.data.space_character = space_character

    if material:
        obj.data.materials.append(material)

    move_to_collection(obj, collection)

    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.convert(target='MESH')
    obj = bpy.context.object
    obj.name = name
    obj.select_set(False)

    return obj


def look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()


# ======================================================================
# MATERIALES
# ======================================================================

def create_materials():
    outer = make_principled_material(
        "MAT_Rubber_Black_Matte",
        BLACK_RUBBER,
        roughness=0.91,
        metallic=0.0
    )

    inner = make_principled_material(
        "MAT_Rubber_Red_Interior",
        RED_RUBBER,
        roughness=0.78,
        metallic=0.0
    )

    label = make_principled_material(
        "MAT_Label_Yellow",
        YELLOW_LABEL,
        roughness=0.78,
        metallic=0.0
    )

    text = make_principled_material(
        "MAT_Label_Text_Black",
        TEXT_BLACK,
        roughness=0.82,
        metallic=0.0
    )

    stamp = make_principled_material(
        "MAT_Stamp_Grey",
        STAMP_GREY,
        roughness=0.9,
        metallic=0.0
    )

    return {
        "outer": outer,
        "inner": inner,
        "label": label,
        "text": text,
        "stamp": stamp,
    }


# ======================================================================
# GEOMETRÍA DEL PUÑO / GAUNTLET
# ======================================================================

def build_gauntlet(materials, collection):
    """
    Perfil visual basado en las fotografías:
    - abertura muy amplia y elíptica,
    - puño que se estrecha hacia muñeca,
    - transición suave hacia la mano.
    """
    rings = [
        (0.000*S, 0.061*S, 0.045*S,  0.000*S,  0.000*S),
        (0.020*S, 0.060*S, 0.044*S,  0.000*S,  0.000*S),
        (0.055*S, 0.057*S, 0.042*S,  0.000*S, -0.001*S),
        (0.100*S, 0.052*S, 0.038*S, -0.001*S, -0.001*S),
        (0.150*S, 0.047*S, 0.035*S, -0.001*S, -0.002*S),
        (0.200*S, 0.042*S, 0.032*S, -0.002*S, -0.002*S),
        (0.245*S, 0.038*S, 0.030*S, -0.002*S, -0.002*S),
        (0.270*S, 0.040*S, 0.030*S, -0.002*S, -0.001*S),
    ]

    outer = make_elliptical_loft(
        "glove_gauntlet_outer",
        rings,
        materials["outer"],
        collection,
        radial_segments=RADIAL_SEGMENTS,
        close_top=False,
        close_bottom=False
    )

    # Interior rojo visible desde la boca del guante.
    inner_rings = [
        (0.003*S, 0.0555*S, 0.0395*S, 0, 0),
        (0.018*S, 0.0545*S, 0.0385*S, 0, 0),
        (0.045*S, 0.0510*S, 0.0360*S, 0, -0.001*S),
        (0.075*S, 0.0470*S, 0.0330*S, 0, -0.001*S),
    ]

    inner = make_elliptical_loft(
        "glove_gauntlet_inner_red",
        inner_rings,
        materials["inner"],
        collection,
        radial_segments=RADIAL_SEGMENTS,
        close_top=False,
        close_bottom=False
    )

    # Normales invertidas para que el interior sea visible desde la abertura.
    for poly in inner.data.polygons:
        poly.flip()

    rim = create_elliptical_rim(
        "glove_cuff_red_rolled_rim",
        0.0015*S,
        0.0615*S,
        0.0455*S,
        0.0048*S,
        materials["inner"],
        collection
    )

    return outer, inner, rim


# ======================================================================
# MANO DERECHA / PALMA / DEDOS
# ======================================================================

def build_hand(materials, collection):
    black = materials["outer"]
    parts = []

    # Transición muñeca
    parts.append(create_uv_sphere(
        "glove_wrist_volume",
        (-0.002*S, -0.001*S, 0.272*S),
        (0.039*S, 0.030*S, 0.044*S),
        black,
        collection
    ))

    # Palma principal
    parts.append(create_uv_sphere(
        "glove_palm_volume",
        (-0.002*S, -0.001*S, 0.318*S),
        (0.052*S, 0.033*S, 0.061*S),
        black,
        collection
    ))

    # Puente de nudillos
    parts.append(create_uv_sphere(
        "glove_knuckle_volume",
        (0.002*S, -0.002*S, 0.355*S),
        (0.049*S, 0.031*S, 0.035*S),
        black,
        collection
    ))

    # Eminencia tenar de mano derecha: pulgar al lado -X visto desde el dorso frontal.
    parts.append(create_uv_sphere(
        "glove_thenar_volume",
        (-0.040*S, -0.002*S, 0.316*S),
        (0.025*S, 0.029*S, 0.041*S),
        black,
        collection
    ))

    # Dedos. Proporciones visuales talla 8½; no son medidas de certificación.
    finger_specs = {
        "index": {
            "x": -0.027,
            "r": [0.0122, 0.0118, 0.0110, 0.0104],
            "pts": [
                (-0.027, -0.002, 0.353),
                (-0.029, -0.004, 0.383),
                (-0.030, -0.006, 0.414),
                (-0.030, -0.009, 0.438),
            ],
        },
        "middle": {
            "x": -0.006,
            "r": [0.0126, 0.0122, 0.0115, 0.0108],
            "pts": [
                (-0.006, -0.001, 0.356),
                (-0.006, -0.003, 0.390),
                (-0.006, -0.006, 0.425),
                (-0.006, -0.009, 0.452),
            ],
        },
        "ring": {
            "x": 0.016,
            "r": [0.0123, 0.0119, 0.0111, 0.0104],
            "pts": [
                (0.016, -0.001, 0.354),
                (0.017, -0.004, 0.386),
                (0.018, -0.007, 0.418),
                (0.019, -0.010, 0.443),
            ],
        },
        "little": {
            "x": 0.036,
            "r": [0.0112, 0.0108, 0.0101, 0.0094],
            "pts": [
                (0.036, 0.000, 0.348),
                (0.039, -0.004, 0.374),
                (0.041, -0.008, 0.399),
                (0.043, -0.012, 0.419),
            ],
        },
    }

    for finger_name, spec in finger_specs.items():
        pts = [(x*S, y*S, z*S) for x, y, z in spec["pts"]]
        radii = [r*S for r in spec["r"]]
        parts.extend(
            create_capsule_chain(
                f"glove_{finger_name}",
                pts,
                radii,
                black,
                collection
            )
        )

    # Pulgar derecho: oblicuo, adelantado y ligeramente curvado.
    thumb_points = [
        (-0.040*S, -0.003*S, 0.318*S),
        (-0.055*S, -0.009*S, 0.338*S),
        (-0.064*S, -0.014*S, 0.363*S),
        (-0.066*S, -0.018*S, 0.386*S),
    ]
    thumb_radii = [0.0142*S, 0.0135*S, 0.0127*S, 0.0118*S]

    parts.extend(
        create_capsule_chain(
            "glove_thumb",
            thumb_points,
            thumb_radii,
            black,
            collection
        )
    )

    hand = join_objects(parts, "glove_hand_unified")
    voxel_union(hand, VOXEL_SIZE)

    # Suavizado leve sin destruir la separación entre dedos.
    smooth = hand.modifiers.new(name="Surface_Smooth", type='SMOOTH')
    smooth.factor = 0.19
    smooth.iterations = 3
    try:
        apply_modifier(hand, smooth.name)
    except Exception:
        pass

    decimate(hand, HAND_DECIMATE_RATIO)
    set_smooth(hand)

    return hand


# ======================================================================
# ETIQUETA FRONTAL
# ======================================================================

def create_label(materials, collection):
    """
    Plaquita visual separada del cuerpo para facilitar el ajuste en Codex.
    Se coloca sobre la cara frontal (-Y) del puño.
    """
    label_z = 0.051 * S
    cuff_y = -0.0440 * S

    bpy.ops.mesh.primitive_cube_add(
        location=(0.000*S, cuff_y - 0.0010*S, label_z)
    )
    plaque = bpy.context.object
    plaque.name = "glove_label_yellow"

    plaque.scale = (0.033*S, 0.00105*S, 0.0105*S)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    plaque.data.materials.append(materials["label"])
    add_bevel(plaque, 0.0042*S, BEVEL_SEGMENTS)
    try:
        apply_modifier(plaque, "Bevel")
    except Exception:
        pass

    move_to_collection(plaque, collection)

    # Texto normal del objeto Text está en XY y mira hacia +Z.
    # Rotando +90° sobre X, el texto mira hacia -Y.
    rot = (math.radians(90.0), 0.0, 0.0)
    text_y = cuff_y - 0.00225*S

    # Talla grande
    make_text_mesh(
        SIZE_LABEL,
        "label_size_8_half",
        (-0.0205*S, text_y, 0.0520*S),
        rot,
        0.0108*S,
        materials["text"],
        collection,
        align_x='CENTER'
    )

    # Bloque superior de marca
    make_text_mesh(
        MANUFACTURER_LABEL,
        "label_manufacturer",
        (0.0090*S, text_y, 0.0572*S),
        rot,
        0.00275*S,
        materials["text"],
        collection
    )

    make_text_mesh(
        f"{STANDARD_LABEL}       {ASTM_LABEL}",
        "label_standard",
        (0.0090*S, text_y, 0.0533*S),
        rot,
        0.00255*S,
        materials["text"],
        collection
    )

    make_text_mesh(
        f"{CLASS_LABEL}          {TYPE_LABEL}",
        "label_class_type",
        (0.0090*S, text_y, 0.0496*S),
        rot,
        0.00255*S,
        materials["text"],
        collection
    )

    make_text_mesh(
        VOLTAGE_LABEL,
        "label_voltage",
        (0.0090*S, text_y, 0.0462*S),
        rot,
        0.00235*S,
        materials["text"],
        collection
    )

    return plaque


# ======================================================================
# MARCADO POSTERIOR
# ======================================================================

def create_back_stamp(materials, collection):
    # Cara posterior (+Y), por eso el texto mira a +Y usando -90° en X.
    rot = (math.radians(-90.0), 0.0, 0.0)
    y = 0.0440 * S

    make_text_mesh(
        BATCH_TOP,
        "back_stamp_date",
        (0.0, y + 0.0012*S, 0.082*S),
        rot,
        0.0040*S,
        materials["stamp"],
        collection
    )

    make_text_mesh(
        BATCH_BOTTOM,
        "back_stamp_serial",
        (0.0, y + 0.0012*S, 0.074*S),
        rot,
        0.0042*S,
        materials["stamp"],
        collection
    )


# ======================================================================
# METADATOS / RAÍZ
# ======================================================================

def create_root(collection):
    root = bpy.data.objects.new(ASSET_ID, None)
    collection.objects.link(root)

    root["asset_type"] = "electrical_insulating_glove"
    root["hand"] = "right"
    root["size"] = SIZE_LABEL
    root["class"] = "2"
    root["type"] = "I"
    root["standard_visual_reference"] = "ANSI / ASTM D120"
    root["max_use_voltage_visual_label"] = "17000 V AC"
    root["manufacturer_visual_reference"] = MANUFACTURER_LABEL
    root["source_kind"] = "procedural_training_asset"
    root["certification_disclaimer"] = (
        "Visual/didactic model; not a certification or substitute for manufacturer documentation."
    )

    return root


def parent_collection_to_root(collection, root):
    for obj in list(collection.objects):
        if obj != root and obj.parent is None:
            obj.parent = root


# ======================================================================
# VALIDACIÓN DEL MODELO
# ======================================================================

def world_bbox(obj):
    corners = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    xs = [v.x for v in corners]
    ys = [v.y for v in corners]
    zs = [v.z for v in corners]
    return (
        Vector((min(xs), min(ys), min(zs))),
        Vector((max(xs), max(ys), max(zs)))
    )


def validate_model(collection):
    mesh_objects = [obj for obj in collection.objects if obj.type == 'MESH']

    errors = []
    warnings = []

    if not mesh_objects:
        errors.append("No se generaron objetos Mesh.")

    required_names = {
        "glove_gauntlet_outer",
        "glove_gauntlet_inner_red",
        "glove_cuff_red_rolled_rim",
        "glove_hand_unified",
        "glove_label_yellow",
    }

    existing = {obj.name for obj in collection.objects}
    missing = sorted(required_names - existing)

    if missing:
        errors.append("Faltan piezas obligatorias: " + ", ".join(missing))

    total_vertices = sum(len(obj.data.vertices) for obj in mesh_objects)
    total_polygons = sum(len(obj.data.polygons) for obj in mesh_objects)

    if total_vertices > 250000:
        warnings.append(
            f"Conteo de vértices alto para tiempo real: {total_vertices}"
        )

    status = "PASS"
    if warnings:
        status = "PASS_WITH_WARNINGS"
    if errors:
        status = "FAIL"

    report = {
        "status": status,
        "mesh_objects": len(mesh_objects),
        "vertices": total_vertices,
        "polygons": total_polygons,
        "errors": errors,
        "warnings": warnings,
    }

    print("\n======================================================")
    print("EPP MODEL VALIDATION")
    print("======================================================")
    for key, value in report.items():
        print(f"{key}: {value}")
    print("======================================================\n")

    return report


# ======================================================================
# PREVIEW
# ======================================================================

def create_preview_scene(root):
    scene = bpy.context.scene

    # World
    scene.world.color = (0.045, 0.050, 0.058)

    # Suelo
    bpy.ops.mesh.primitive_plane_add(size=1.6, location=(0, 0, -0.008*S))
    floor = bpy.context.object
    floor.name = "PREVIEW_Floor"

    floor_mat = make_principled_material(
        "MAT_Preview_Floor",
        (0.16, 0.17, 0.18, 1),
        roughness=0.96,
        metallic=0
    )
    floor.data.materials.append(floor_mat)

    # Cámara
    bpy.ops.object.camera_add(location=(0.31*S, -0.50*S, 0.30*S))
    camera = bpy.context.object
    camera.name = "PREVIEW_Camera"
    camera.data.lens = 58
    look_at(camera, (0, 0, 0.225*S))
    scene.camera = camera

    # Key
    bpy.ops.object.light_add(
        type='AREA',
        location=(0.34*S, -0.30*S, 0.52*S)
    )
    key = bpy.context.object
    key.name = "PREVIEW_Key"
    key.data.energy = 850
    key.data.shape = 'DISK'
    key.data.size = 0.28*S
    look_at(key, (0, 0, 0.24*S))

    # Fill
    bpy.ops.object.light_add(
        type='AREA',
        location=(-0.30*S, -0.15*S, 0.32*S)
    )
    fill = bpy.context.object
    fill.name = "PREVIEW_Fill"
    fill.data.energy = 420
    fill.data.size = 0.32*S
    look_at(fill, (0, 0, 0.24*S))

    # Rim
    bpy.ops.object.light_add(
        type='AREA',
        location=(-0.18*S, 0.30*S, 0.48*S)
    )
    rim = bpy.context.object
    rim.name = "PREVIEW_Rim"
    rim.data.energy = 600
    rim.data.size = 0.22*S
    look_at(rim, (0, 0, 0.28*S))

    # Render
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
    scene.render.resolution_x = 900
    scene.render.resolution_y = 1200
    scene.render.resolution_percentage = 100

    if ADD_REFERENCE_GRID:
        # Ejes de referencia discretos.
        bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0, 0))
        axes = bpy.context.object
        axes.name = "PREVIEW_Axes"
        axes.empty_display_size = 0.08*S


# ======================================================================
# EXPORTACIÓN
# ======================================================================

def export_glb(collection, filepath):
    os.makedirs(os.path.dirname(filepath) or ".", exist_ok=True)

    bpy.ops.object.select_all(action='DESELECT')

    exportables = [
        obj for obj in collection.all_objects
        if obj.type in {'MESH', 'EMPTY'}
    ]

    for obj in exportables:
        obj.select_set(True)

    if exportables:
        bpy.context.view_layer.objects.active = exportables[0]

    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format='GLB',
        use_selection=True,
        export_apply=True,
        export_yup=True
    )

    bpy.ops.object.select_all(action='DESELECT')
    print(f"[OK] GLB exportado: {filepath}")


def save_blend(filepath):
    os.makedirs(os.path.dirname(filepath) or ".", exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=filepath)
    print(f"[OK] BLEND guardado: {filepath}")


# ======================================================================
# CONSTRUCCIÓN PRINCIPAL
# ======================================================================

def build_model():
    reset_scene()

    collection = get_or_create_collection(COLLECTION_NAME)
    materials = create_materials()

    root = create_root(collection)

    outer, inner, rim = build_gauntlet(materials, collection)
    hand = build_hand(materials, collection)
    label = create_label(materials, collection)
    create_back_stamp(materials, collection)

    parent_collection_to_root(collection, root)

    # Leve inclinación natural del guante completo para coincidir con
    # la lectura visual de las fotografías.
    root.rotation_euler = (
        math.radians(0.0),
        math.radians(-1.5),
        math.radians(-0.8)
    )

    # Origen lógico en el centro de la abertura del puño.
    root.location = (0.0, 0.0, 0.0)

    validation = validate_model(collection)

    if CREATE_PREVIEW_SCENE:
        create_preview_scene(root)

    # Seleccionar raíz al terminar.
    bpy.ops.object.select_all(action='DESELECT')
    root.select_set(True)
    bpy.context.view_layer.objects.active = root

    if EXPORT_GLB:
        export_path = os.path.join(EXPORT_DIRECTORY, GLB_NAME)
        export_glb(collection, export_path)

    if EXPORT_BLEND:
        blend_path = os.path.join(EXPORT_DIRECTORY, BLEND_NAME)
        save_blend(blend_path)

    print("\n[OK] Modelo generado.")
    print(f"Asset: {ASSET_ID}")
    print(f"Collection: {COLLECTION_NAME}")
    print(f"Validation: {validation['status']}")
    print(f"Global target length: {TOTAL_LENGTH_M:.3f} m")
    print("Ajuste recomendado en Codex: silueta, dedos, pulgar, abertura y etiqueta.\n")

    return root, validation


# ======================================================================
# EJECUCIÓN
# ======================================================================

if __name__ == "__main__":
    build_model()