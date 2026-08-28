# -*- coding: utf-8 -*-
"""
casco_MSA_blanco_EERSA_v3.py

Modelado procedural en Blender inspirado en las fotografías suministradas:
- Casco de seguridad blanco tipo MSA.
- Carcasa exterior hueca con ala frontal.
- Nervio central y nervaduras laterales moldeadas.
- Logo azul de Empresa Eléctrica Riobamba S.A. en el frente.
- Sistema interior negro con suspensión de 4 puntos en X.
- Banda frontal acolchada gris perforada.
- Sistema trasero de ajuste por ratchet con perilla circular y texto MSA.
- Anclajes internos blancos.

Base estructural adaptada desde el script de casco Safari Clase E compartido
por el usuario. Unidades internas en metros.
"""

import bpy
import math
from mathutils import Vector

MM = 0.001

# ============================================================
# 1. DIMENSIONES PRINCIPALES
# ============================================================

# Proporciones aproximadas a partir de las fotografías.
LARGO_TOTAL = 302 * MM
ANCHO_TOTAL = 247 * MM
ALTURA_TOTAL = 154 * MM

# Ala del casco: claramente más profunda al frente.
ALA_FRENTE = 44 * MM
ALA_LATERAL = 18 * MM
ALA_ATRAS = 14 * MM

GROSOR = 2.5 * MM
N_SEG = 128

# Convención del script: frente del casco hacia -Y.
FRONT = -1

# ============================================================
# 2. UTILIDADES
# ============================================================

def select_only(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def apply_modifier(obj, name):
    select_only(obj)
    bpy.ops.object.modifier_apply(modifier=name)


def assign_material(obj, mat):
    if not hasattr(obj.data, "materials"):
        return
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    if hasattr(obj.data, "polygons"):
        for poly in obj.data.polygons:
            poly.material_index = 0
            poly.use_smooth = True


def clear_scene():
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)

    for datablocks in (
        bpy.data.meshes,
        bpy.data.curves,
        bpy.data.materials,
        bpy.data.cameras,
        bpy.data.lights,
        bpy.data.fonts,
    ):
        for datablock in list(datablocks):
            if datablock.users == 0:
                datablocks.remove(datablock)


def add_bevel(obj, width, segments=3):
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    return mod


def look_at(obj, target):
    obj.rotation_euler = (
        Vector(target) - obj.location
    ).to_track_quat("-Z", "Y").to_euler()


# ============================================================
# 3. MATERIALES
# ============================================================

def make_principled(name, color, roughness=0.35, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")

    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = 1.46

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.diffuse_color = color
    return mat


def mat_shell_white():
    # Blanco brillante tipo HDPE, como el casco fotografiado.
    mat = make_principled(
        "MAT_HDPE_Blanco_MSA",
        (0.93, 0.93, 0.92, 1.0),
        roughness=0.22,
        metallic=0.0,
    )

    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")

    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 90.0
    noise.inputs["Detail"].default_value = 2.0
    noise.inputs["Roughness"].default_value = 0.45

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.025
    bump.inputs["Distance"].default_value = 0.08 * MM

    tex = nodes.new("ShaderNodeTexCoord")
    links.new(tex.outputs["Generated"], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def mat_black_plastic():
    return make_principled(
        "MAT_Plastico_Negro_MSA",
        (0.018, 0.020, 0.023, 1.0),
        roughness=0.42,
        metallic=0.0,
    )


def mat_black_webbing():
    mat = make_principled(
        "MAT_Cinta_Negra_Suspension",
        (0.025, 0.025, 0.030, 1.0),
        roughness=0.86,
        metallic=0.0,
    )

    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")

    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 160.0
    noise.inputs["Detail"].default_value = 1.8
    noise.inputs["Roughness"].default_value = 0.72

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.10
    bump.inputs["Distance"].default_value = 0.12 * MM

    tex = nodes.new("ShaderNodeTexCoord")
    links.new(tex.outputs["Generated"], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def mat_gray_pad():
    return make_principled(
        "MAT_Almohadilla_Gris",
        (0.075, 0.085, 0.100, 1.0),
        roughness=0.72,
        metallic=0.0,
    )


def mat_logo_blue():
    return make_principled(
        "MAT_Logo_EERSA_Azul",
        (0.015, 0.20, 0.52, 1.0),
        roughness=0.38,
        metallic=0.0,
    )


# ============================================================
# 4. CARCASA HUECA
# ============================================================

def ellipse_point(rx, ry_front, ry_back, t, scale=1.0):
    ry = ry_back if math.sin(t) >= 0 else ry_front
    return rx * scale * math.cos(t), ry * scale * math.sin(t)


def rounded_superellipse_point(
    rx,
    ry_front,
    ry_back,
    t,
    exponent=4.4,
    front_exponent=None,
    back_exponent=None,
):
    """Punto del ala con forma frontal cuadrada y parte trasera circular."""
    c = math.cos(t)
    s = math.sin(t)
    ry = ry_back if s >= 0 else ry_front
    local_exponent = (
        front_exponent if s < 0 else back_exponent
    )
    if local_exponent is None:
        local_exponent = exponent
    power = 2.0 / local_exponent
    x = math.copysign(abs(c) ** power, c)
    y = math.copysign(abs(s) ** power, s)
    return rx * x, ry * y


def blended_ala_point(
    crown_rx,
    crown_ryf,
    crown_ryb,
    ala_rx,
    ala_ryf,
    ala_ryb,
    t,
    blend,
):
    """Transición continua desde la cúpula elíptica hacia el ala redondeada."""
    crown_x, crown_y = ellipse_point(
        crown_rx, crown_ryf, crown_ryb, t
    )
    ala_x, ala_y = rounded_superellipse_point(
        ala_rx,
        ala_ryf,
        ala_ryb,
        t,
        # Frente (-Y): cuadrado-circular. Atrás (+Y): circular.
        front_exponent=2.0 + 3.0 * (blend ** 0.75),
        back_exponent=2.0,
    )
    return (
        crown_x + (ala_x - crown_x) * blend,
        crown_y + (ala_y - crown_y) * blend,
    )


def crown_radii():
    return (
        ANCHO_TOTAL / 2 - ALA_LATERAL,
        LARGO_TOTAL / 2 - ALA_FRENTE,
        LARGO_TOTAL / 2 - ALA_ATRAS,
    )


def make_shell(mat):
    crown_rx, crown_ryf, crown_ryb = crown_radii()

    # El ala se prolonga más que la cúpula y adopta un contorno
    # cuadrado-circular, suavemente redondeado, como en las fotografías.
    # La cúpula conserva sus proporciones originales.
    outer_rx = ANCHO_TOTAL / 2 + 4 * MM
    outer_ryf = LARGO_TOTAL / 2 + 10 * MM
    outer_ryb = LARGO_TOTAL / 2 + 3 * MM

    base_z = 18 * MM
    dome_h = 136 * MM

    inner_rx = crown_rx - GROSOR
    inner_ryf = crown_ryf - GROSOR
    inner_ryb = crown_ryb - GROSOR

    verts = []
    faces = []

    def ring(rx, ryf, ryb, scale, z):
        start = len(verts)
        for i in range(N_SEG):
            t = 2 * math.pi * i / N_SEG
            x, y = ellipse_point(rx, ryf, ryb, t, scale)
            verts.append((x, y, z))
        return list(range(start, start + N_SEG))

    def bridge(a, b, reverse=False):
        for i in range(N_SEG):
            j = (i + 1) % N_SEG
            q = (a[i], a[j], b[j], b[i])
            faces.append(tuple(reversed(q)) if reverse else q)

    # Cúpula exterior/interior.
    outer_rings = []
    inner_rings = []

    dome_scales = [1.0, 0.965, 0.90, 0.82, 0.72, 0.60, 0.47, 0.34, 0.22]

    for s in dome_scales:
        q = max(0.0, 1.0 - s * s)
        z = base_z + dome_h * q ** 0.46
        iz = base_z + GROSOR + (dome_h - GROSOR) * q ** 0.46

        outer_rings.append(ring(crown_rx, crown_ryf, crown_ryb, s, z))
        inner_rings.append(ring(inner_rx, inner_ryf, inner_ryb, s, iz))

    outer_pole = len(verts)
    verts.append((0, 0, base_z + dome_h))

    inner_pole = len(verts)
    verts.append((0, 0, base_z + dome_h - GROSOR))

    for i in range(len(outer_rings) - 1):
        bridge(outer_rings[i], outer_rings[i + 1])
        bridge(inner_rings[i], inner_rings[i + 1], reverse=True)

    for i in range(N_SEG):
        j = (i + 1) % N_SEG
        faces.append((outer_rings[-1][i], outer_rings[-1][j], outer_pole))
        faces.append((inner_rings[-1][j], inner_rings[-1][i], inner_pole))

    # Ala del casco.
    top_rings = [outer_rings[0]]
    bottom_rings = [inner_rings[0]]

    profile = [0.0, 0.14, 0.30, 0.50, 0.70, 0.86, 1.0]

    for f in profile[1:]:
        # La caída y el cambio de contorno se hacen en el mismo loft de
        # vértices que la cúpula: no se crea un disco/ala separado.
        drop = (5.0 * MM * f) + (3.0 * MM * f * f)
        z_top = base_z - drop
        z_bottom = z_top - GROSOR

        top_start = len(verts)
        for i in range(N_SEG):
            t = 2 * math.pi * i / N_SEG
            x, y = blended_ala_point(
                crown_rx,
                crown_ryf,
                crown_ryb,
                outer_rx,
                outer_ryf,
                outer_ryb,
                t,
                f,
            )
            verts.append((x, y, z_top))
        top_rings.append(list(range(top_start, top_start + N_SEG)))

        bottom_rx = outer_rx - GROSOR
        bottom_ryf = outer_ryf - GROSOR
        bottom_ryb = outer_ryb - GROSOR
        bottom_start = len(verts)
        for i in range(N_SEG):
            t = 2 * math.pi * i / N_SEG
            x, y = blended_ala_point(
                inner_rx,
                inner_ryf,
                inner_ryb,
                bottom_rx,
                bottom_ryf,
                bottom_ryb,
                t,
                f,
            )
            verts.append((x, y, z_bottom))
        bottom_rings.append(list(range(bottom_start, bottom_start + N_SEG)))

    for i in range(len(top_rings) - 1):
        bridge(top_rings[i], top_rings[i + 1])
        bridge(bottom_rings[i], bottom_rings[i + 1], reverse=True)

    bridge(top_rings[-1], bottom_rings[-1])
    bridge(outer_rings[0], inner_rings[0])

    mesh = bpy.data.meshes.new("Malla_Casco_MSA_Blanco_Hueco")
    mesh.from_pydata(verts, [], faces)
    mesh.update()

    shell = bpy.data.objects.new("Casco_MSA_Blanco_Carcasa_Hueca", mesh)
    bpy.context.collection.objects.link(shell)
    assign_material(shell, mat)

    select_only(shell)
    bpy.ops.object.shade_smooth()

    bevel = shell.modifiers.new("Micro_redondeo", "BEVEL")
    bevel.width = 0.75 * MM
    bevel.segments = 3
    bevel.limit_method = "ANGLE"
    apply_modifier(shell, bevel.name)

    shell["hollow_open_bottom"] = True
    shell["single_continuous_shell_and_ala_mesh"] = True
    shell["ala_outline"] = "elongated rounded square-circular"
    shell["shell_thickness_mm"] = 2.5
    shell["reference_style"] = "MSA white hard hat from user photos"

    return shell, base_z, dome_h, crown_rx, crown_ryf, crown_ryb


def dome_z(x, y, base_z, dome_h, rx, ryf, ryb):
    ry = ryb if y >= 0 else ryf
    q = max(0.0, 1.0 - (x / rx) ** 2 - (y / ry) ** 2)
    return base_z + dome_h * q ** 0.46


# ============================================================
# 5. NERVADURAS EXTERIORES
# ============================================================

def make_central_rib(mat, base_z, dome_h, rx, ryf, ryb):
    stations = 42
    width = 18 * MM
    height = 8.5 * MM
    verts, faces = [], []

    for i in range(stations):
        y = -86 * MM + 176 * MM * i / (stations - 1)
        surface = dome_z(0, y, base_z, dome_h, rx, ryf, ryb)

        # Perfil triangular/redondeado sobre la cúpula.
        for x, z in (
            (-width / 2, surface - 0.8 * MM),
            ( width / 2, surface - 0.8 * MM),
            ( width * 0.32, surface + height),
            (-width * 0.32, surface + height),
        ):
            verts.append((x, y, z))

    for i in range(stations - 1):
        a = i * 4
        b = (i + 1) * 4
        faces += [
            (a, b, b + 1, a + 1),
            (a + 1, b + 1, b + 2, a + 2),
            (a + 2, b + 2, b + 3, a + 3),
            (a + 3, b + 3, b, a),
        ]

    mesh = bpy.data.meshes.new("Malla_Nervio_Central_MSA")
    mesh.from_pydata(verts, [], faces)
    mesh.update()

    rib = bpy.data.objects.new("Nervio_Central_MSA", mesh)
    bpy.context.collection.objects.link(rib)
    assign_material(rib, mat)

    bev = rib.modifiers.new("Redondeo_Nervio_Central", "BEVEL")
    bev.width = 2.0 * MM
    bev.segments = 4
    apply_modifier(rib, bev.name)

    return rib


def make_side_ribs(mat, base_z, dome_h, rx, ryf, ryb):
    objects = []

    # Dos nervaduras visibles por lado, similares a las fotos.
    for side in (-1, 1):
        for y in (-58 * MM, 40 * MM):
            curve = bpy.data.curves.new("Nervadura_Lateral_MSA", "CURVE")
            curve.dimensions = "3D"
            curve.resolution_u = 18
            curve.bevel_depth = 2.5 * MM
            curve.bevel_resolution = 4

            spline = curve.splines.new("BEZIER")
            spline.bezier_points.add(2)

            samples = (0.0, 0.50, 0.92)

            for idx, fac in enumerate(samples):
                x = side * rx * (0.92 - 0.16 * fac)
                yy = y + (10 * MM * fac if y < 0 else -6 * MM * fac)
                surface = dome_z(x, yy, base_z, dome_h, rx, ryf, ryb)
                z = base_z + 4 * MM + (surface - base_z) * fac

                p = spline.bezier_points[idx]
                p.co = (x, yy, z)
                p.handle_left_type = "AUTO"
                p.handle_right_type = "AUTO"

            obj = bpy.data.objects.new("Nervadura_Lateral_MSA", curve)
            bpy.context.collection.objects.link(obj)
            assign_material(obj, mat)

            select_only(obj)
            bpy.ops.object.convert(target="MESH")
            objects.append(bpy.context.object)

    return objects


def try_union(shell, details):
    for detail in details:
        if detail is None or detail.type != "MESH":
            continue

        try:
            select_only(shell)
            mod = shell.modifiers.new("Fusionar_Detalle_Moldeado", "BOOLEAN")
            mod.operation = "UNION"
            mod.solver = "EXACT"
            mod.object = detail
            bpy.ops.object.modifier_apply(modifier=mod.name)
            bpy.data.objects.remove(detail, do_unlink=True)
        except Exception as exc:
            print("UNION_WARNING", detail.name, repr(exc))
            if detail.name in bpy.data.objects:
                detail["not_boolean_fused"] = True


# ============================================================
# 6. LOGO FRONTAL
# ============================================================

def add_text(text, name, location, size, material, extrude=0.20 * MM):
    bpy.ops.object.text_add(
        location=location,
        rotation=(math.pi / 2, 0, 0),
    )
    obj = bpy.context.object
    obj.name = name
    obj.data.body = text
    obj.data.align_x = "CENTER"
    obj.data.align_y = "CENTER"
    obj.data.size = size
    obj.data.extrude = extrude
    obj.data.bevel_depth = 0.04 * MM
    obj.data.bevel_resolution = 2
    obj.data.space_line = 0.80
    assign_material(obj, material)
    return obj


def add_logo(logo_mat):
    # Frente del casco = -Y.
    logo_y = -107.5 * MM
    logo_z = 77 * MM

    add_text(
        "e",
        "Logo_EERSA_emblema",
        (-31 * MM, logo_y, logo_z),
        20 * MM,
        logo_mat,
        0.30 * MM,
    )

    add_text(
        "Empresa Eléctrica\nRIOBAMBA S.A.",
        "Logo_EERSA_texto",
        (11 * MM, logo_y - 0.5 * MM, logo_z),
        7.6 * MM,
        logo_mat,
        0.20 * MM,
    )

    # Aros circulares del isotipo.
    for idx, radius in enumerate((11.5, 15.2), 1):
        curve = bpy.data.curves.new(f"Logo_EERSA_Aro_{idx}", "CURVE")
        curve.dimensions = "3D"
        curve.bevel_depth = 0.55 * MM
        curve.bevel_resolution = 3

        spline = curve.splines.new("POLY")
        spline.points.add(63)

        for i, p in enumerate(spline.points):
            a = 2 * math.pi * i / 63
            p.co = (
                -31 * MM + radius * MM * math.cos(a),
                logo_y - 0.2 * MM,
                logo_z + radius * MM * math.sin(a),
                1.0,
            )

        spline.use_cyclic_u = True
        obj = bpy.data.objects.new(f"Logo_EERSA_Aro_{idx}", curve)
        bpy.context.collection.objects.link(obj)
        assign_material(obj, logo_mat)


# ============================================================
# 7. SISTEMA INTERIOR
# ============================================================

def create_flat_strap(name, p1, p2, width, thickness, mat):
    p1 = Vector(p1)
    p2 = Vector(p2)
    direction = p2 - p1
    length = direction.length
    midpoint = (p1 + p2) * 0.5

    bpy.ops.mesh.primitive_cube_add(location=midpoint)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = (width, thickness, length)
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = direction.to_track_quat("Z", "Y")

    select_only(obj)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    assign_material(obj, mat)
    add_bevel(obj, 0.6 * MM, 2)
    return obj


def create_headband(black_mat):
    curve = bpy.data.curves.new("Banda_Circular_Interior", "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 24
    curve.bevel_depth = 2.5 * MM
    curve.bevel_resolution = 4

    spline = curve.splines.new("POLY")
    n = 96
    spline.points.add(n - 1)

    rx = 96 * MM
    ry = 108 * MM
    z = 7 * MM

    for i, p in enumerate(spline.points):
        a = 2 * math.pi * i / n
        p.co = (
            rx * math.cos(a),
            ry * math.sin(a),
            z,
            1.0,
        )

    spline.use_cyclic_u = True

    obj = bpy.data.objects.new("Banda_Circular_Interior_MSA", curve)
    bpy.context.collection.objects.link(obj)
    assign_material(obj, black_mat)
    return obj


def create_gray_front_pad(gray_mat):
    # Almohadilla acolchada en arco interior frontal.
    curve = bpy.data.curves.new("Almohadilla_Frontal_Gris", "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 32
    curve.bevel_depth = 9.5 * MM
    curve.bevel_resolution = 6

    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(4)

    pts = [
        (-76 * MM, -62 * MM, 6 * MM),
        (-54 * MM, -91 * MM, 6 * MM),
        (0 * MM, -103 * MM, 6 * MM),
        (54 * MM, -91 * MM, 6 * MM),
        (76 * MM, -62 * MM, 6 * MM),
    ]

    for bp, co in zip(spline.bezier_points, pts):
        bp.co = co
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"

    obj = bpy.data.objects.new("Almohadilla_Frontal_Gris_MSA", curve)
    bpy.context.collection.objects.link(obj)
    assign_material(obj, gray_mat)

    # Perforaciones visuales: pequeños puntos oscuros colocados sobre el arco.
    hole_mat = make_principled(
        "MAT_Perforaciones_Almohadilla",
        (0.015, 0.018, 0.023, 1.0),
        roughness=0.85,
    )

    for row in range(2):
        for i in range(24):
            a = math.radians(205 + (130 / 23) * i)
            x = 88 * MM * math.cos(a)
            y = 99 * MM * math.sin(a)
            z = (1.7 + row * 3.0) * MM

            bpy.ops.mesh.primitive_uv_sphere_add(
                segments=10,
                ring_count=6,
                radius=0.7 * MM,
                location=(x, y, z),
            )
            dot = bpy.context.object
            dot.name = "Perforacion_Almohadilla"
            dot.scale.z = 0.25
            assign_material(dot, hole_mat)

    return obj


def create_cross_suspension(webbing_mat):
    # En las fotos se ven cuatro cintas negras cruzadas en X.
    z = 20 * MM

    straps = [
        ((-74 * MM, -72 * MM, z), (72 * MM, 70 * MM, z + 6 * MM)),
        ((74 * MM, -72 * MM, z), (-72 * MM, 70 * MM, z + 6 * MM)),
    ]

    objects = []

    for idx, (p1, p2) in enumerate(straps, 1):
        obj = create_flat_strap(
            f"Cinta_Cruzada_{idx}",
            p1,
            p2,
            width=17 * MM,
            thickness=1.6 * MM,
            mat=webbing_mat,
        )
        objects.append(obj)

    return objects


def create_white_anchors(shell_mat):
    # 6 anclajes blancos distribuidos alrededor del perímetro.
    anchors = []

    positions = [18, 72, 135, 198, 252, 315]

    for idx, deg in enumerate(positions, 1):
        a = math.radians(deg)

        x = 106 * MM * math.cos(a)
        y = 117 * MM * math.sin(a)
        z = 6 * MM

        bpy.ops.mesh.primitive_cube_add(
            location=(x, y, z),
            rotation=(0, 0, a + math.pi / 2),
        )
        lug = bpy.context.object
        lug.name = f"Anclaje_Blanco_MSA_{idx}"
        lug.dimensions = (17 * MM, 6 * MM, 9 * MM)

        select_only(lug)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

        assign_material(lug, shell_mat)
        add_bevel(lug, 1.6 * MM, 3)
        anchors.append(lug)

    return anchors


# ============================================================
# 8. SISTEMA TRASERO DE AJUSTE MSA
# ============================================================

def create_rear_ratchet(black_mat):
    objects = []

    # Arco/carcasa trasera.
    bpy.ops.mesh.primitive_cube_add(
        location=(0, 104 * MM, 10 * MM)
    )
    housing = bpy.context.object
    housing.name = "Ratchet_Carcasa_Trasera_MSA"
    housing.dimensions = (118 * MM, 15 * MM, 35 * MM)
    select_only(housing)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    assign_material(housing, black_mat)
    add_bevel(housing, 6 * MM, 5)
    objects.append(housing)

    # Dos alas laterales.
    for side in (-1, 1):
        bpy.ops.mesh.primitive_cube_add(
            location=(side * 57 * MM, 97 * MM, 8 * MM),
            rotation=(0, 0, side * math.radians(10)),
        )
        wing = bpy.context.object
        wing.name = f"Ratchet_Ala_{'L' if side < 0 else 'R'}"
        wing.dimensions = (45 * MM, 14 * MM, 30 * MM)
        select_only(wing)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        assign_material(wing, black_mat)
        add_bevel(wing, 5 * MM, 4)
        objects.append(wing)

    # Perilla circular.
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=64,
        radius=26 * MM,
        depth=13 * MM,
        location=(0, 120 * MM, 11 * MM),
        rotation=(math.pi / 2, 0, 0),
    )
    dial = bpy.context.object
    dial.name = "Perilla_Ratchet_MSA"
    assign_material(dial, black_mat)
    add_bevel(dial, 2.0 * MM, 4)
    objects.append(dial)

    # Disco frontal interno de la perilla.
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=64,
        radius=20 * MM,
        depth=4.5 * MM,
        location=(0, 127 * MM, 11 * MM),
        rotation=(math.pi / 2, 0, 0),
    )
    cap = bpy.context.object
    cap.name = "Disco_Frontal_Perilla_MSA"
    assign_material(cap, black_mat)
    add_bevel(cap, 1.2 * MM, 3)
    objects.append(cap)

    # Estrías radiales alrededor de la perilla.
    for i in range(24):
        a = 2 * math.pi * i / 24
        x = 25.2 * MM * math.cos(a)
        z = 11 * MM + 25.2 * MM * math.sin(a)

        bpy.ops.mesh.primitive_cube_add(
            location=(x, 126.7 * MM, z),
            rotation=(0, a, 0),
        )
        tooth = bpy.context.object
        tooth.name = "Estria_Perilla"
        tooth.dimensions = (2.0 * MM, 3.5 * MM, 5.0 * MM)
        select_only(tooth)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        assign_material(tooth, black_mat)
        objects.append(tooth)

    # Texto MSA en relieve.
    bpy.ops.object.text_add(
        location=(0, 129.8 * MM, 11 * MM),
        rotation=(math.pi / 2, 0, 0),
    )
    txt = bpy.context.object
    txt.name = "Texto_MSA_Perilla"
    txt.data.body = "MSA"
    txt.data.align_x = "CENTER"
    txt.data.align_y = "CENTER"
    txt.data.size = 14 * MM
    txt.data.extrude = 1.0 * MM
    txt.data.bevel_depth = 0.25 * MM
    assign_material(txt, black_mat)
    objects.append(txt)

    return objects


# ============================================================
# 9. ESCENA
# ============================================================

def setup_scene(shell):
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.length_unit = "MILLIMETERS"
    scene.render.engine = "BLENDER_EEVEE"

    scene.render.resolution_x = 1000
    scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = "casco_MSA_blanco_EERSA_v3.png"

    scene.world.color = (0.045, 0.045, 0.045)

    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass

    scene.view_settings.exposure = 0.25

    bpy.ops.object.camera_add(location=(0, -0.62, 0.20))
    cam = bpy.context.object
    cam.name = "Camara_Frontal_Casco_MSA"
    cam.data.lens = 58
    look_at(cam, (0, 0, 0.075))
    scene.camera = cam

    lights = [
        ("Key", (-0.42, -0.48, 0.46), 950, 0.38),
        ("Fill", (0.38, -0.25, 0.30), 520, 0.30),
        ("Rim", (0.10, 0.32, 0.40), 720, 0.32),
    ]

    for name, loc, energy, size in lights:
        bpy.ops.object.light_add(type="AREA", location=loc)
        light = bpy.context.object
        light.name = f"Luz_{name}"
        light.data.energy = energy
        light.data.shape = "DISK"
        light.data.size = size
        look_at(light, (0, 0, 0.08))

    shell["reference_photos_used"] = 17
    shell["finish"] = "HDPE blanco brillante"
    shell["interior_system"] = "Suspensión negra, pad gris y ratchet MSA"


# ============================================================
# 10. EJECUCIÓN
# ============================================================

def main():
    clear_scene()

    shell_mat = mat_shell_white()
    black_mat = mat_black_plastic()
    webbing_mat = mat_black_webbing()
    gray_mat = mat_gray_pad()
    logo_mat = mat_logo_blue()

    shell, base_z, dome_h, rx, ryf, ryb = make_shell(shell_mat)

    # Detalles externos moldeados.
    molded = [make_central_rib(shell_mat, base_z, dome_h, rx, ryf, ryb)]
    molded += make_side_ribs(shell_mat, base_z, dome_h, rx, ryf, ryb)
    try_union(shell, molded)

    # Logo frontal.
    add_logo(logo_mat)

    # Interior.
    create_headband(black_mat)
    create_gray_front_pad(gray_mat)
    create_cross_suspension(webbing_mat)
    create_white_anchors(shell_mat)
    create_rear_ratchet(black_mat)

    setup_scene(shell)

    select_only(shell)

    print("=" * 72)
    print("CASCO_MSA_BLANCO_EERSA_V3_READY")
    print("Carcasa hueca:", shell["hollow_open_bottom"])
    print("Incluye suspensión interior, pad gris, ratchet y logo frontal.")
    print("=" * 72)


if __name__ == "__main__":
    main()
