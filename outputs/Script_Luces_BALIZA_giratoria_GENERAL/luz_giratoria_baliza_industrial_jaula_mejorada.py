# -*- coding: utf-8 -*-
"""
luz_giratoria_baliza_industrial.py

Script procedural en Python (bpy) para Blender 3.x / 4.x / 5.x.
Modelo: Baliza / Luz Giratoria Estroboscópica de Señalización con Jaula Protectora.
Basado estrictamente en las fotografías adjuntas.

Componentes incluidos:
  1. Base inferior circular negra con brida cónica, 3 orificios de fijación y perno/tuerca lateral de tierra.
  2. Placa base interna inferior con pasacables central y cables de conexión (amarillo, rojo/rosa, negro).
  3. Domo/lente cilíndrico de policarbonato ámbar/naranja translúcido con textura de ranuras Fresnel/escalonadas.
  4. Núcleo reflector interno y bombillo emisor giratorio.
  5. Jaula protectora de varilla de acero negro: 5 barras verticales curvadas unidas en la parte superior
     en un diseño de bucles entrelazados en forma de estrella de 5 puntas/flor.
  6. Etiquetas técnicas adheridas (código de barras superior y etiqueta técnica blanca en la base inferior).
"""

import bpy
import bmesh
import math
from mathutils import Vector

# ============================================================
# 1. PARÁMETROS GLOBALES Y DIMENSIONES (Escala real en metros)
# ============================================================
COLLECTION_NAME = "EPP_LUZ_GIRATORIA_SENALIZACION"

# Dimensiones base y cúpula
BASE_RADIUS_BOTTOM = 0.082   # Radio de la pestaña inferior (~16.4 cm diámetro)
BASE_RADIUS_TOP    = 0.068   # Radio superior de la base donde asienta la lente
BASE_HEIGHT        = 0.030   # Altura de la base plástica negra

DOME_RADIUS        = 0.064   # Radio del domo ámbar (~12.8 cm diámetro)
DOME_HEIGHT        = 0.135   # Altura del domo
DOME_TOP_FILLET    = 0.015   # Curvatura superior del domo

# Jaula de varilla de acero protectora
WIRE_RADIUS        = 0.0035  # Espesor de la varilla (~7 mm diámetro)
CAGE_OUTER_R       = 0.076   # Radio perimetral de las barras verticales
CAGE_NUM_BARS      = 5       # 5 barras distribuidas radialmente (estrella pentagonal)

# Colores sRGB Procedurales basados en las imágenes
COLOR_BLACK_HOUSING = (0.03, 0.03, 0.03, 1.0)   # Plástico negro mate texturizado
COLOR_AMBER_DOME    = (1.00, 0.38, 0.01, 1.0)   # Ámbar/Naranja translúcido brillante
COLOR_REFLECTOR_CHR = (0.90, 0.90, 0.92, 1.0)   # Cromo/Espejo del reflector interno
COLOR_STEEL_BOLT    = (0.75, 0.77, 0.80, 1.0)   # Perno y tuerca de acero cincado
COLOR_WIRE_YELLOW   = (0.90, 0.75, 0.05, 1.0)   # Cable eléctrico amarillo
COLOR_WIRE_RED      = (0.85, 0.08, 0.20, 1.0)   # Cable eléctrico rojo/rosa
COLOR_WIRE_BLACK    = (0.01, 0.01, 0.01, 1.0)   # Cable eléctrico negro
COLOR_LABEL_WHITE   = (0.92, 0.92, 0.94, 1.0)   # Fondo de etiquetas técnicas

# ============================================================
# 2. LIMPIEZA Y MATERIALES PROCEDURALES PBR
# ============================================================
def clear_scene():
    if bpy.context.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for mat in list(bpy.data.materials): bpy.data.materials.remove(mat)
    for mesh in list(bpy.data.meshes): bpy.data.meshes.remove(mesh)
    for curve in list(bpy.data.curves): bpy.data.curves.remove(curve)

def get_or_create_collection(name):
    col = bpy.data.collections.get(name)
    if not col:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col

def move_to_collection(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)

def set_smooth(obj):
    if obj and obj.type == 'MESH':
        for p in obj.data.polygons:
            p.use_smooth = True

def make_principled_material(name, base_color, roughness=0.35, metallic=0.0, transmission=0.0, ior=1.45, emission_color=None, emission_strength=0.0):
    mat = bpy.data.materials.get(name)
    if not mat:
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        
    nodes = mat.node_tree.nodes
    bsdf = next((n for n in nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not bsdf:
        nodes.clear()
        bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
        out = nodes.new(type='ShaderNodeOutputMaterial')
        mat.node_tree.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
        
    if 'Base Color' in bsdf.inputs:
        bsdf.inputs['Base Color'].default_value = base_color
    if 'Roughness' in bsdf.inputs:
        bsdf.inputs['Roughness'].default_value = roughness
    if 'Metallic' in bsdf.inputs:
        bsdf.inputs['Metallic'].default_value = metallic
    if 'Transmission' in bsdf.inputs:
        bsdf.inputs['Transmission'].default_value = transmission
    elif 'Transmission Weight' in bsdf.inputs:
        bsdf.inputs['Transmission Weight'].default_value = transmission
    if 'IOR' in bsdf.inputs:
        bsdf.inputs['IOR'].default_value = ior
        
    if emission_color:
        if 'Emission Color' in bsdf.inputs:
            bsdf.inputs['Emission Color'].default_value = emission_color
        if 'Emission Strength' in bsdf.inputs:
            bsdf.inputs['Emission Strength'].default_value = emission_strength
            
    return mat

def create_dome_material():
    """Crea el material ámbar/naranja con textura interna estriada tipo Fresnel."""
    mat = bpy.data.materials.new(name="MAT_Domo_Fresnel_Ambar")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new(type='ShaderNodeOutputMaterial')
    bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
    
    bsdf.inputs['Base Color'].default_value = COLOR_AMBER_DOME
    bsdf.inputs['Roughness'].default_value = 0.12
    if 'Transmission' in bsdf.inputs:
        bsdf.inputs['Transmission'].default_value = 0.88
    elif 'Transmission Weight' in bsdf.inputs:
        bsdf.inputs['Transmission Weight'].default_value = 0.88
    bsdf.inputs['IOR'].default_value = 1.54

    # Textura de ranuras Fresnel concéntricas/escalonadas mediante coordenadas de onda
    tex_coord = nodes.new(type='ShaderNodeTexCoord')
    wave = nodes.new(type='ShaderNodeTexWave')
    wave.wave_type = 'BANDS'
    wave.bands_direction = 'Z'
    wave.inputs['Scale'].default_value = 75.0
    wave.inputs['Distortion'].default_value = 0.0
    
    bump = nodes.new(type='ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.25
    bump.inputs['Distance'].default_value = 0.002
    
    links.new(tex_coord.outputs['Object'], wave.inputs['Vector'])
    links.new(wave.outputs['Color'], bump.inputs['Height'])
    links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    
    return mat

def create_materials():
    return {
        "black_plastic": make_principled_material("MAT_Plastico_Negro", COLOR_BLACK_HOUSING, roughness=0.65),
        "cage_wire":     make_principled_material("MAT_Varilla_Jaula_Negra", COLOR_BLACK_HOUSING, roughness=0.75),
        "steel":         make_principled_material("MAT_Acero_Tornilleria", COLOR_STEEL_BOLT, roughness=0.20, metallic=0.95),
        "chrome":        make_principled_material("MAT_Reflector_Cromo", COLOR_REFLECTOR_CHR, roughness=0.08, metallic=0.98),
        "bulb_light":    make_principled_material("MAT_Bombillo_Luz", (1.0, 0.9, 0.6, 1.0), roughness=0.1, emission_color=(1.0, 0.85, 0.4, 1.0), emission_strength=3.0),
        "dome_amber":    create_dome_material(),
        "wire_y":        make_principled_material("MAT_Cable_Amarillo", COLOR_WIRE_YELLOW, roughness=0.5),
        "wire_r":        make_principled_material("MAT_Cable_Rojo", COLOR_WIRE_RED, roughness=0.5),
        "wire_b":        make_principled_material("MAT_Cable_Negro", COLOR_WIRE_BLACK, roughness=0.5),
        "label":         make_principled_material("MAT_Etiqueta_Blanca", COLOR_LABEL_WHITE, roughness=0.4)
    }

# ============================================================
# 3. CONSTRUCCIÓN GEOMÉTRICA DE COMPONENTES
# ============================================================

def build_base_housing(mats, col):
    """Base circular escalonada negra, brida de montaje, ranuras para varillas y perno de masa."""
    parts = []
    
    # 1. Cuerpo cónico de la base
    bm = bmesh.new()
    segments = 48
    z_profile = [
        (0.000, BASE_RADIUS_BOTTOM),
        (0.006, BASE_RADIUS_BOTTOM),
        (0.012, BASE_RADIUS_BOTTOM * 0.92),
        (0.024, BASE_RADIUS_TOP),
        (BASE_HEIGHT, BASE_RADIUS_TOP)
    ]
    
    rings = []
    for z, r in z_profile:
        ring = []
        for i in range(segments):
            angle = (2.0 * math.pi * i) / segments
            ring.append(bm.verts.new((r * math.cos(angle), r * math.sin(angle), z)))
        rings.append(ring)
        
    for idx in range(len(rings) - 1):
        r1 = rings[idx]
        r2 = rings[idx + 1]
        for i in range(segments):
            ni = (i + 1) % segments
            bm.faces.new((r1[i], r1[ni], r2[ni], r2[i]))
            
    # Tapa inferior y aro superior
    bm.faces.new(reversed(rings[0]))
    
    mesh = bpy.data.meshes.new("Mesh_Base_Baliza")
    bm.to_mesh(mesh)
    bm.free()
    
    base_obj = bpy.data.objects.new("Baliza_Base_Plastica", mesh)
    base_obj.data.materials.append(mats["black_plastic"])
    set_smooth(base_obj)
    parts.append(base_obj)
    
    # 2. Orificios de montaje en la brida inferior (3 perforaciones a 120°)
    for i in range(3):
        angle = math.radians(i * 120 + 30)
        hx = math.cos(angle) * (BASE_RADIUS_BOTTOM * 0.90)
        hy = math.sin(angle) * (BASE_RADIUS_BOTTOM * 0.90)
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=16, radius=0.0042, depth=0.009,
            location=(hx, hy, 0.004)
        )
        hole_rim = bpy.context.active_object
        hole_rim.name = f"Base_Orificio_Montaje_{i+1}"
        hole_rim.data.materials.append(mats["black_plastic"])
        set_smooth(hole_rim)
        parts.append(hole_rim)

    # 3. Perno y tuerca metálica lateral de puesta a tierra (visible en la foto)
    ang_bolt = math.radians(-35)
    bx = math.cos(ang_bolt) * (BASE_RADIUS_BOTTOM * 0.88)
    by = math.sin(ang_bolt) * (BASE_RADIUS_BOTTOM * 0.88)
    
    # Perno vertical roscado
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=16, radius=0.0028, depth=0.016,
        location=(bx, by, 0.012)
    )
    bolt = bpy.context.active_object
    bolt.name = "Perno_Puesta_Tierra"
    bolt.data.materials.append(mats["steel"])
    set_smooth(bolt)
    parts.append(bolt)
    
    # Tuerca hexagonal
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=6, radius=0.0055, depth=0.0045,
        location=(bx, by, 0.015)
    )
    nut = bpy.context.active_object
    nut.name = "Tuerca_Puesta_Tierra"
    nut.data.materials.append(mats["steel"])
    set_smooth(nut)
    parts.append(nut)

    # 4. Reborde interno de la base (soporte inferior con cavidad cuadrada para el circuito)
    bpy.ops.mesh.primitive_cube_add(location=(0, 0, 0.005))
    inner_box = bpy.context.active_object
    inner_box.name = "Base_Cavidad_Inferior_Circuito"
    inner_box.scale = (0.042, 0.042, 0.006)
    inner_box.rotation_euler = (0, 0, math.radians(45))
    bpy.ops.object.transform_apply(scale=True, rotation=True)
    inner_box.data.materials.append(mats["black_plastic"])
    set_smooth(inner_box)
    parts.append(inner_box)

    # Boquilla roscada central pasacables
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=24, radius=0.013, depth=0.012,
        location=(0, 0, 0.004)
    )
    hub = bpy.context.active_object
    hub.name = "Base_Pasacables_Central"
    hub.data.materials.append(mats["black_plastic"])
    set_smooth(hub)
    parts.append(hub)

    # Etiqueta de especificaciones de la base inferior (140-7945-03)
    bpy.ops.mesh.primitive_plane_add(
        size=1.0, location=(-0.018, -0.010, -0.0005),
        rotation=(math.radians(180), 0, math.radians(35))
    )
    lbl_base = bpy.context.active_object
    lbl_base.name = "Etiqueta_Inferior_Datos"
    lbl_base.scale = (0.024, 0.013, 1.0)
    lbl_base.data.materials.append(mats["label"])
    parts.append(lbl_base)

    for p in parts:
        move_to_collection(p, col)
    return parts

def build_dome_and_lighting(mats, col):
    """Cúpula translúcida ámbar con borde redondeado superior, reflector interior y bombillo."""
    parts = []
    z_dome_base = BASE_HEIGHT
    
    # 1. Domo ámbar acrílico
    bm = bmesh.new()
    segments = 48
    h_cyl = DOME_HEIGHT - DOME_TOP_FILLET
    
    # Anillos cilíndricos verticales
    rings = []
    z_dome_steps = [0.0, h_cyl * 0.35, h_cyl * 0.70, h_cyl]
    for z_off in z_dome_steps:
        ring = []
        for i in range(segments):
            angle = (2.0 * math.pi * i) / segments
            ring.append(bm.verts.new((DOME_RADIUS * math.cos(angle), DOME_RADIUS * math.sin(angle), z_dome_base + z_off)))
        rings.append(ring)
        
    for idx in range(len(rings) - 1):
        r1 = rings[idx]
        r2 = rings[idx + 1]
        for i in range(segments):
            ni = (i + 1) % segments
            bm.faces.new((r1[i], r1[ni], r2[ni], r2[i]))
            
    # Cúpula / redondeo del borde superior
    fillet_steps = 6
    prev_ring = rings[-1]
    for step in range(1, fillet_steps + 1):
        phi = (math.pi * 0.5) * (step / fillet_steps)
        r_f = DOME_RADIUS - DOME_TOP_FILLET * (1.0 - math.cos(phi))
        z_f = z_dome_base + h_cyl + DOME_TOP_FILLET * math.sin(phi)
        
        curr_ring = []
        for i in range(segments):
            angle = (2.0 * math.pi * i) / segments
            curr_ring.append(bm.verts.new((r_f * math.cos(angle), r_f * math.sin(angle), z_f)))
            
        for i in range(segments):
            ni = (i + 1) % segments
            bm.faces.new((prev_ring[i], prev_ring[ni], curr_ring[ni], curr_ring[i]))
        prev_ring = curr_ring
        
    # Cara superior plana del domo
    bm.faces.new(prev_ring)
    
    mesh_dome = bpy.data.meshes.new("Mesh_Domo_Ambar")
    bm.to_mesh(mesh_dome)
    bm.free()
    
    dome_obj = bpy.data.objects.new("Baliza_Domo_Ambar", mesh_dome)
    dome_obj.data.materials.append(mats["dome_amber"])
    set_smooth(dome_obj)
    
    # Espesor del policarbonato
    mod_sol = dome_obj.modifiers.new("Espesor_Domo", 'SOLIDIFY')
    mod_sol.thickness = 0.003
    parts.append(dome_obj)

    # 2. Mecanismo interior: Reflector parabólico cromo giratorio
    z_center = z_dome_base + (DOME_HEIGHT * 0.45)
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=32, radius=0.026, depth=0.040,
        location=(0.006, 0, z_center),
        rotation=(0, math.radians(45), 0)
    )
    reflector = bpy.context.active_object
    reflector.name = "Reflector_Cromo_Interno"
    reflector.data.materials.append(mats["chrome"])
    set_smooth(reflector)
    parts.append(reflector)

    # Bombillo/foco halógeno emisor interior
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=16, ring_count=12, radius=0.011,
        location=(0, 0, z_center)
    )
    bulb = bpy.context.active_object
    bulb.name = "Bombillo_Emisor_Luz"
    bulb.data.materials.append(mats["bulb_light"])
    set_smooth(bulb)
    parts.append(bulb)

    # Luz puntual interna para generar la dispersión física a través del cristal ámbar
    bpy.ops.object.light_add(type='POINT', radius=0.015, location=(0, 0, z_center))
    beacon_light = bpy.context.active_object
    beacon_light.name = "Luz_Fisica_Baliza"
    beacon_light.data.energy = 85.0
    beacon_light.data.color = (1.0, 0.42, 0.02)
    parts.append(beacon_light)

    # 3. Etiqueta superior con código de barras adhesiva (como se observa en la parte superior)
    bpy.ops.mesh.primitive_plane_add(
        size=1.0, 
        location=(-0.016, -0.015, z_dome_base + DOME_HEIGHT + 0.0003),
        rotation=(0, 0, math.radians(-35))
    )
    lbl_top = bpy.context.active_object
    lbl_top.name = "Etiqueta_Superior_Codigo_Barras"
    lbl_top.scale = (0.024, 0.012, 1.0)
    lbl_top.data.materials.append(mats["label"])
    parts.append(lbl_top)

    for p in parts:
        move_to_collection(p, col)
    return parts

def build_protective_cage(mats, col):
    """
    Construye solamente la estructura metálica observada en las fotografías:
    cinco varillas independientes, casi verticales en los laterales, que se
    redondean por encima del domo y convergen con un ligero giro en una soldadura
    central. La jaula queda separada del policarbonato para que no lo atraviese.

    También genera el zuncho metálico plano de la base y los cinco manguitos de
    soldadura en los que nacen las varillas.
    """
    curve_data = bpy.data.curves.new('Protective_Cage_Curves', type='CURVE')
    curve_data.dimensions = '3D'
    curve_data.bevel_depth = WIRE_RADIUS
    curve_data.bevel_resolution = 5
    curve_data.resolution_u = 24

    z_bottom = 0.010
    z_side_top = BASE_HEIGHT + DOME_HEIGHT - 0.020
    z_dome_top = BASE_HEIGHT + DOME_HEIGHT
    z_crown = z_dome_top + 0.015
    
    # Las fotos muestran cinco brazos con aspecto de flor/molino, no radios rectos.
    # El giro aumenta progresivamente al acercarse al nudo central.
    for i in range(CAGE_NUM_BARS):
        ang_main = (2.0 * math.pi * i) / CAGE_NUM_BARS

        def polar_point(radius, angle_offset_deg, z):
            a = ang_main + math.radians(angle_offset_deg)
            return Vector((radius * math.cos(a), radius * math.sin(a), z))

        # Mayor densidad de puntos en el codo superior para obtener una curva
        # continua similar al doblado real de la varilla de acero.
        points = [
            polar_point(CAGE_OUTER_R,  0.0, z_bottom),
            polar_point(CAGE_OUTER_R,  0.0, 0.040),
            polar_point(CAGE_OUTER_R,  0.0, 0.095),
            polar_point(CAGE_OUTER_R,  0.0, z_side_top),
            polar_point(0.075,         0.7, z_dome_top - 0.006),
            polar_point(0.069,         2.5, z_dome_top + 0.007),
            polar_point(0.056,         6.0, z_crown - 0.002),
            polar_point(0.040,        11.0, z_crown + 0.001),
            polar_point(0.023,        18.0, z_crown + 0.002),
            polar_point(0.006,        27.0, z_crown + 0.002)
        ]
        
        spline = curve_data.splines.new('BEZIER')
        spline.bezier_points.add(len(points) - 1)
        for p_idx, pt in enumerate(points):
            bp = spline.bezier_points[p_idx]
            bp.co = pt
            bp.handle_left_type = 'AUTO'
            bp.handle_right_type = 'AUTO'

    cage_obj = bpy.data.objects.new("Baliza_Jaula_Protectora", curve_data)
    cage_obj.data.materials.append(mats["cage_wire"])
    move_to_collection(cage_obj, col)

    cage_parts = [cage_obj]

    # Zuncho inferior plano. En las fotos es una banda anular, no un tubo toroidal.
    bm = bmesh.new()
    segments = 80
    r_outer = BASE_RADIUS_BOTTOM * 0.995
    r_inner = BASE_RADIUS_TOP * 1.015
    z_low = 0.008
    z_high = 0.014
    rings = []
    for z, radius in ((z_low, r_outer), (z_low, r_inner),
                      (z_high, r_outer), (z_high, r_inner)):
        rings.append([
            bm.verts.new((radius * math.cos(2.0 * math.pi * j / segments),
                          radius * math.sin(2.0 * math.pi * j / segments), z))
            for j in range(segments)
        ])

    outer_low, inner_low, outer_high, inner_high = rings
    for j in range(segments):
        n = (j + 1) % segments
        bm.faces.new((outer_low[j], outer_low[n], outer_high[n], outer_high[j]))
        bm.faces.new((inner_low[n], inner_low[j], inner_high[j], inner_high[n]))
        bm.faces.new((outer_high[j], outer_high[n], inner_high[n], inner_high[j]))
        bm.faces.new((outer_low[n], outer_low[j], inner_low[j], inner_low[n]))

    ring_mesh = bpy.data.meshes.new("Mesh_Jaula_Zuncho_Inferior")
    bm.to_mesh(ring_mesh)
    bm.free()
    ring = bpy.data.objects.new("Jaula_Zuncho_Inferior", ring_mesh)
    ring.data.materials.append(mats["cage_wire"])
    set_smooth(ring)
    move_to_collection(ring, col)
    cage_parts.append(ring)

    # Cinco refuerzos/soldaduras visibles en la unión de cada poste con el zuncho.
    for i in range(CAGE_NUM_BARS):
        a = (2.0 * math.pi * i) / CAGE_NUM_BARS
        x = CAGE_OUTER_R * math.cos(a)
        y = CAGE_OUTER_R * math.sin(a)
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=20,
            radius=WIRE_RADIUS * 1.45,
            depth=0.018,
            location=(x, y, 0.018)
        )
        socket = bpy.context.active_object
        socket.name = f"Jaula_Soldadura_Base_{i+1:02d}"
        socket.data.materials.append(mats["cage_wire"])
        set_smooth(socket)
        move_to_collection(socket, col)
        cage_parts.append(socket)

    # Cordón compacto que une los cinco extremos en la corona.
    bpy.ops.mesh.primitive_ico_sphere_add(
        subdivisions=2, radius=WIRE_RADIUS * 1.45,
        location=(0, 0, z_crown + 0.002)
    )
    crown_weld = bpy.context.active_object
    crown_weld.name = "Jaula_Soldadura_Central_Superior"
    crown_weld.scale.z = 0.65
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    crown_weld.data.materials.append(mats["cage_wire"])
    set_smooth(crown_weld)
    move_to_collection(crown_weld, col)
    cage_parts.append(crown_weld)

    return cage_parts

def build_wiring_harness(mats, col):
    """Cables flexibles inferiores (amarillo, rojo/rosa, negro) que salen del pasacables."""
    cables = []
    wire_specs = [
        ("Cable_Amarillo", mats["wire_y"], Vector((-0.014, -0.045, -0.065)), Vector((-0.025, -0.075, -0.080))),
        ("Cable_Rojo",     mats["wire_r"], Vector(( 0.012, -0.038, -0.055)), Vector(( 0.018, -0.068, -0.075))),
        ("Cable_Negro",    mats["wire_b"], Vector((-0.008, -0.025, -0.045)), Vector((-0.010, -0.050, -0.070)))
    ]
    
    for name, mat, mid_pt, end_pt in wire_specs:
        curve_data = bpy.data.curves.new(f'{name}_Curve', type='CURVE')
        curve_data.dimensions = '3D'
        curve_data.bevel_depth = 0.0016
        curve_data.bevel_resolution = 3
        
        spline = curve_data.splines.new('BEZIER')
        pts = [Vector((0, 0, 0.002)), mid_pt, end_pt]
        spline.bezier_points.add(len(pts) - 1)
        for i, pt in enumerate(pts):
            bp = spline.bezier_points[i]
            bp.co = pt
            bp.handle_left_type = 'AUTO'
            bp.handle_right_type = 'AUTO'
            
        c_obj = bpy.data.objects.new(name, curve_data)
        c_obj.data.materials.append(mat)
        move_to_collection(c_obj, col)
        cables.append(c_obj)
        
    return cables

# ============================================================
# 4. ENTORNO, ILUMINACIÓN Y CÁMARA
# ============================================================
def setup_studio_environment(col):
    # Luz Principal (Key Light)
    bpy.ops.object.light_add(type='AREA', location=(0.7, -0.9, 0.6))
    key = bpy.context.active_object
    key.name = "Luz_Estudio_Principal"
    key.data.energy = 220
    key.data.size = 0.9
    key.rotation_euler = (math.radians(58), 0, math.radians(40))
    move_to_collection(key, col)
    
    # Luz de Relleno (Fill Light)
    bpy.ops.object.light_add(type='AREA', location=(-0.7, -0.6, 0.3))
    fill = bpy.context.active_object
    fill.name = "Luz_Estudio_Relleno"
    fill.data.energy = 110
    fill.data.size = 0.8
    move_to_collection(fill, col)
    
    # Luz de Contorno (Rim Light)
    bpy.ops.object.light_add(type='POINT', location=(0.0, 0.7, 0.5))
    rim = bpy.context.active_object
    rim.name = "Luz_Estudio_Contorno"
    rim.data.energy = 160
    move_to_collection(rim, col)
    
    # Cámara en perspectiva isométrica inclinada para apreciar la jaula y el domo
    bpy.ops.object.camera_add(location=(0.0, -0.58, 0.26), rotation=(math.radians(72), 0, 0))
    cam = bpy.context.active_object
    cam.name = "Camara_Presentacion_Baliza"
    bpy.context.scene.camera = cam
    move_to_collection(cam, col)
    
    # Activar sombreado Material Preview en el visor 3D
    try:
        for area in bpy.context.screen.areas:
            if area.type == 'VIEW_3D':
                for space in area.spaces:
                    if space.type == 'VIEW_3D':
                        space.shading.type = 'MATERIAL'
    except Exception:
        pass

# ============================================================
# 5. EJECUCIÓN MAESTRA
# ============================================================
def main():
    clear_scene()
    col = get_or_create_collection(COLLECTION_NAME)
    mats = create_materials()
    
    all_objects = []
    all_objects.extend(build_base_housing(mats, col))
    all_objects.extend(build_dome_and_lighting(mats, col))
    all_objects.extend(build_protective_cage(mats, col))
    all_objects.extend(build_wiring_harness(mats, col))
    
    # Nodo Raíz (Empty) para manipular o exportar todo el conjunto
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0, 0))
    root = bpy.context.active_object
    root.name = "Luz_Giratoria_Baliza_Senalizacion_Master"
    move_to_collection(root, col)
    
    for obj in all_objects:
        obj.parent = root
        
    setup_studio_environment(col)
    
    print("=" * 80)
    print("✅ Luz Giratoria de Señalización (Baliza con Jaula) modelada exitosamente.")
    print("   - Base circular plástica negra con brida de fijación y perno de tierra.")
    print("   - Domo translúcido ámbar con estrías Fresnel, reflector y bombillo interior.")
    print("   - Jaula de 5 varillas con patrón superior estrellado entrelazado.")
    print("   - Arnés de cables de conexión inferiores (amarillo, rojo y negro).")
    print("=" * 80)

if __name__ == "__main__":
    main()
