"""Version 2 del casco Safari Clase E: carcasa hueca y ala unificadas.

Unidades: metros internamente, medidas definidas en milimetros.
La carcasa principal se construye como una malla unica con superficies
exterior/interior y una apertura inferior. Los detalles se fusionan cuando
la operacion booleana es valida; el logo y el desgaste permanecen como capas
visuales editables.
"""

import bpy
import math
from mathutils import Vector

MM = 0.001
LARGO_TOTAL = 318 * MM
ANCHO_TOTAL = 272 * MM
ALTURA_TOTAL = 165 * MM
ALA_FRENTE = 45 * MM
ALA_LATERAL = 40 * MM
ALA_ATRAS = 48 * MM
GROSOR = 2.6 * MM
TRANSICION = 12 * MM
N_SEG = 128

FRONT = -1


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
    for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials,
                       bpy.data.cameras, bpy.data.lights):
        for datablock in list(datablocks):
            if datablock.users == 0:
                datablocks.remove(datablock)


def mat_hdpe_worn():
    mat = bpy.data.materials.new("HDPE_amarillo_desgastado")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.34
    bsdf.inputs["Metallic"].default_value = 0.0
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = 1.46

    tex = nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = 5.5
    tex.inputs["Detail"].default_value = 5.0
    tex.inputs["Roughness"].default_value = 0.72
    tex.inputs["Distortion"].default_value = 0.18

    scratches = nodes.new("ShaderNodeTexNoise")
    scratches.inputs["Scale"].default_value = 32.0
    scratches.inputs["Detail"].default_value = 2.0
    scratches.inputs["Roughness"].default_value = 0.8

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.22
    ramp.color_ramp.elements[0].color = (0.12, 0.035, 0.008, 1)
    ramp.color_ramp.elements[1].position = 0.82
    ramp.color_ramp.elements[1].color = (1.0, 0.60, 0.005, 1)

    mix = nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 0.52
    mix.inputs[2].default_value = (1.0, 0.60, 0.005, 1)

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.10
    bump.inputs["Distance"].default_value = 0.35 * MM

    coord = nodes.new("ShaderNodeTexCoord")
    links.new(coord.outputs["Generated"], tex.inputs["Vector"])
    links.new(coord.outputs["Generated"], scratches.inputs["Vector"])
    links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], mix.inputs[1])
    links.new(scratches.outputs["Fac"], bump.inputs["Height"])
    links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.diffuse_color = (1.0, 0.60, 0.005, 1.0)
    return mat


def mat_logo():
    mat = bpy.data.materials.new("Logo_EERSA_azul")
    mat.diffuse_color = (0.005, 0.025, 0.13, 1.0)
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    bsdf = mat.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
    out = mat.node_tree.nodes.new("ShaderNodeOutputMaterial")
    mat.node_tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = (0.004, 0.018, 0.10, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.28
    return mat


def mat_wear():
    mat = bpy.data.materials.new("Rayones_y_suciedad")
    mat.diffuse_color = (0.07, 0.035, 0.012, 1.0)
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    bsdf = mat.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
    out = mat.node_tree.nodes.new("ShaderNodeOutputMaterial")
    mat.node_tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = (0.055, 0.018, 0.006, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.75
    return mat


def ellipse_point(rx, ry_front, ry_back, t, scale=1.0):
    ry = ry_back if math.sin(t) >= 0 else ry_front
    return rx * scale * math.cos(t), ry * scale * math.sin(t)


def crown_radii():
    return (ANCHO_TOTAL / 2 - ALA_LATERAL,
            LARGO_TOTAL / 2 - ALA_FRENTE,
            LARGO_TOTAL / 2 - ALA_ATRAS)


def make_unified_shell(mat):
    crown_rx, crown_ryf, crown_ryb = crown_radii()
    outer_rx, outer_ryf, outer_ryb = ANCHO_TOTAL / 2, LARGO_TOTAL / 2, LARGO_TOTAL / 2
    # The lowest point of the brim is approximately z=0 and the integrated
    # central rib reaches the requested 165 mm total height.
    base_z = 15 * MM
    dome_h = 136.2 * MM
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

    # Dome exterior and interior. The two poles are separated by the real wall.
    outer_rings = []
    inner_rings = []
    dome_scales = [1.0, 0.965, 0.90, 0.80, 0.67, 0.52, 0.36, 0.20]
    for s in dome_scales:
        z = base_z + dome_h * max(0.0, 1.0 - s * s) ** 0.44
        outer_rings.append(ring(crown_rx, crown_ryf, crown_ryb, s, z))
        iz = base_z + GROSOR + (dome_h - GROSOR) * max(0.0, 1.0 - s * s) ** 0.44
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

    # Broad 12 mm curved transition and safari brim, sharing the crown ring.
    top_rings = [outer_rings[0]]
    bottom_rings = [inner_rings[0]]
    profile = [0.0, 0.10, 0.22, 0.38, 0.58, 0.78, 0.92, 1.0]
    for f in profile[1:]:
        # The first 12 mm of drop is the requested rounded transition.
        drop = TRANSICION * (f ** 1.38) + 2.5 * MM * f
        z_top = base_z - drop
        top_rings.append(ring(crown_rx + (outer_rx - crown_rx) * f,
                              crown_ryf + (outer_ryf - crown_ryf) * f,
                              crown_ryb + (outer_ryb - crown_ryb) * f,
                              1.0, z_top))
        # underside rises into the inner crown, leaving the opening unobstructed.
        z_bottom = z_top - GROSOR
        bottom_rings.append(ring(inner_rx + (outer_rx - inner_rx) * f,
                                 inner_ryf + (outer_ryf - inner_ryf) * f,
                                 inner_ryb + (outer_ryb - inner_ryb) * f,
                                 1.0, z_bottom))
    for i in range(len(top_rings) - 1):
        bridge(top_rings[i], top_rings[i + 1])
        bridge(bottom_rings[i], bottom_rings[i + 1], reverse=True)
    # Rounded lip at the outer perimeter.
    bridge(top_rings[-1], bottom_rings[-1])
    # Crown wall closes the shell thickness at the dome/underbrim junction.
    bridge(outer_rings[0], inner_rings[0])

    mesh = bpy.data.meshes.new("Malla_Carcasa_Hueca_Unificada")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    shell = bpy.data.objects.new("Carcasa_hueca_unificada_una_malla", mesh)
    bpy.context.collection.objects.link(shell)
    assign_material(shell, mat)
    select_only(shell)
    bpy.ops.object.shade_smooth()
    bevel = shell.modifiers.new("Micro_redondeo_moldeado", "BEVEL")
    bevel.width = 0.85 * MM
    bevel.segments = 3
    bevel.limit_method = "ANGLE"
    apply_modifier(shell, bevel.name)
    shell["shell_thickness_mm"] = 2.6
    shell["transition_radius_mm"] = 12.0
    shell["overall_dimensions_mm"] = "318 x 272 x 165"
    shell["hollow_open_bottom"] = True
    return shell, base_z, dome_h, crown_rx, crown_ryf, crown_ryb


def dome_z(x, y, base_z, dome_h, rx, ryf, ryb):
    ry = ryb if y >= 0 else ryf
    q = max(0.0, 1.0 - (x / rx) ** 2 - (y / ry) ** 2)
    return base_z + dome_h * q ** 0.44


def make_central_rib(mat, base_z, dome_h, rx, ryf, ryb):
    stations = 36
    width = 25 * MM
    height = 12 * MM
    verts, faces = [], []
    for i in range(stations):
        y = -90 * MM + 180 * MM * i / (stations - 1)
        surface = dome_z(0, y, base_z, dome_h, rx, ryf, ryb)
        # four corners; the bottom deliberately intersects the shell for fusion.
        for x, z in ((-width / 2, surface - 1.2 * MM),
                     (width / 2, surface - 1.2 * MM),
                     (width / 2, surface + height),
                     (-width / 2, surface + height)):
            verts.append((x, y, z))
    for i in range(stations - 1):
        a = i * 4
        b = (i + 1) * 4
        faces += [(a, b, b + 1, a + 1), (a + 1, b + 1, b + 2, a + 2),
                  (a + 2, b + 2, b + 3, a + 3), (a + 3, b + 3, b, a),
                  (a, a + 3, a + 2, a + 1)]
    a = (stations - 1) * 4
    faces.append((a, a + 1, a + 2, a + 3))
    mesh = bpy.data.meshes.new("Malla_Nervio_Central_Integrable")
    mesh.from_pydata(verts, [], faces)
    rib = bpy.data.objects.new("Nervio_central_integrable_180x25x12mm", mesh)
    bpy.context.collection.objects.link(rib)
    assign_material(rib, mat)
    bevel = rib.modifiers.new("Bordes_nervio", "BEVEL")
    bevel.width = 2.4 * MM
    bevel.segments = 4
    apply_modifier(rib, bevel.name)
    return rib


def make_side_ribs(mat, base_z, dome_h, rx, ryf, ryb):
    objects = []
    for side in (-1, 1):
        for y in (-47 * MM, 47 * MM):
            curve = bpy.data.curves.new("Nervadura_lateral_integrable", "CURVE")
            curve.dimensions = "3D"
            curve.resolution_u = 16
            curve.bevel_depth = 3.1 * MM
            curve.bevel_resolution = 4
            spline = curve.splines.new("BEZIER")
            spline.bezier_points.add(2)
            for idx, fac in enumerate((0.0, 0.48, 0.90)):
                x = side * rx * (0.88 - 0.18 * fac)
                z = base_z + 4 * MM + (dome_z(x, y, base_z, dome_h, rx, ryf, ryb) - base_z) * fac
                p = spline.bezier_points[idx]
                p.co = (x, y, z)
                p.handle_left_type = p.handle_right_type = "AUTO"
            obj = bpy.data.objects.new("Nervadura_lateral_integrable", curve)
            bpy.context.collection.objects.link(obj)
            assign_material(obj, mat)
            select_only(obj)
            bpy.ops.object.convert(target="MESH")
            objects.append(bpy.context.object)
    return objects


def make_anchors(mat, rx, ryf, ryb):
    objects = []
    # These are visible molded tabs, not a textile harness.
    positions = (18, 75, 135, 198, 255, 315)
    for idx, deg in enumerate(positions, 1):
        t = math.radians(deg)
        ry = ryb if math.sin(t) >= 0 else ryf
        x = (rx - 7 * MM) * math.cos(t)
        y = (ry - 7 * MM) * math.sin(t)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, 45 * MM),
                                        rotation=(0, 0, t + math.pi / 2))
        lug = bpy.context.object
        lug.name = f"Anclaje_interior_{idx}_integrable"
        lug.dimensions = (18 * MM, 7 * MM, 10 * MM)
        select_only(lug)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        bevel = lug.modifiers.new("Redondeo_anclaje", "BEVEL")
        bevel.width = 2 * MM
        bevel.segments = 3
        apply_modifier(lug, bevel.name)
        assign_material(lug, mat)
        objects.append(lug)
    return objects


def try_union(shell, details):
    # Boolean union leaves one editable mesh object while retaining the hollow.
    unioned = 0
    for detail in details:
        if detail is None or detail == shell or detail.type != "MESH":
            continue
        try:
            select_only(shell)
            mod = shell.modifiers.new("Fusionar_detalle", "BOOLEAN")
            mod.operation = "UNION"
            mod.solver = "EXACT"
            mod.object = detail
            bpy.context.view_layer.objects.active = shell
            bpy.ops.object.modifier_apply(modifier=mod.name)
            bpy.data.objects.remove(detail, do_unlink=True)
            unioned += 1
        except Exception as exc:
            print("UNION_WARNING", detail.name, repr(exc))
            if detail.name in bpy.data.objects:
                detail["not_boolean_fused"] = True
    shell["details_fused_into_shell"] = unioned
    shell["continuous_shell_object"] = True


def add_text(text, name, location, size, material, extrude=0.28 * MM):
    bpy.ops.object.text_add(location=location, rotation=(math.pi / 2, 0, 0))
    obj = bpy.context.object
    obj.name = name
    obj.data.body = text
    obj.data.align_x = "CENTER"
    obj.data.align_y = "CENTER"
    obj.data.size = size
    obj.data.extrude = extrude
    obj.data.bevel_depth = 0.08 * MM
    obj.data.bevel_resolution = 2
    obj.data.space_line = 0.75
    assign_material(obj, material)
    return obj


def add_logo(logo_mat):
    # Front is -Y. The emblem and lettering are deliberately legible in the viewport.
    emblem = add_text("e", "Logo_EERSA_emblema", (-36 * MM, -108 * MM, 82 * MM),
                      21 * MM, logo_mat, 0.38 * MM)
    text = add_text("Empresa Electrica\nRIOBAMBA S.A.", "Logo_EERSA_texto",
                    (8 * MM, -108.5 * MM, 82 * MM), 8.5 * MM, logo_mat, 0.22 * MM)
    # Circular rings around the e imitate the photographed EERSA emblem.
    for idx, radius in enumerate((12.5, 16.0) ):
        curve = bpy.data.curves.new(f"Logo_EERSA_circulo_{idx+1}", "CURVE")
        curve.dimensions = "3D"
        curve.bevel_depth = 0.65 * MM
        curve.bevel_resolution = 3
        spline = curve.splines.new("POLY")
        spline.points.add(63)
        for i, p in enumerate(spline.points):
            a = 2 * math.pi * i / 63
            p.co = (-36 * MM + radius * MM * math.cos(a),
                    -108.3 * MM,
                    82 * MM + radius * MM * math.sin(a), 1.0)
        spline.use_cyclic_u = True
        obj = bpy.data.objects.new(f"Logo_EERSA_circulo_{idx+1}", curve)
        bpy.context.collection.objects.link(obj)
        assign_material(obj, logo_mat)


def add_wear_strokes(wear_mat, base_z, dome_h, rx, ryf, ryb):
    # A few visible directional scuffs supplement the procedural material.
    strokes = [(-30, -107, 76, -20, -108, 74), (22, -105, 96, 35, -103, 93),
               (-48, -96, 106, -42, -95, 101), (42, -91, 117, 48, -89, 114),
               (-12, -111, 68, 3, -111, 66)]
    for idx, (x1, y1, z1, x2, y2, z2) in enumerate(strokes, 1):
        curve = bpy.data.curves.new(f"Raspadura_visible_{idx}", "CURVE")
        curve.dimensions = "3D"
        curve.bevel_depth = 0.45 * MM
        curve.bevel_resolution = 2
        spline = curve.splines.new("BEZIER")
        spline.bezier_points.add(1)
        for p, co in zip(spline.bezier_points,
                         ((x1 * MM, y1 * MM, z1 * MM), (x2 * MM, y2 * MM, z2 * MM))):
            p.co = co
            p.handle_left_type = p.handle_right_type = "AUTO"
        obj = bpy.data.objects.new(f"Raspadura_visible_{idx}", curve)
        bpy.context.collection.objects.link(obj)
        assign_material(obj, wear_mat)


def setup_scene(shell):
    # Keep a clean studio scene for immediate inspection in Blender.
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.length_unit = "MILLIMETERS"
    # Blender 5.2 exposes the Eevee engine under this enum name.
    bpy.context.scene.render.engine = "BLENDER_EEVEE"
    bpy.context.scene.render.resolution_x = 900
    bpy.context.scene.render.resolution_y = 900
    bpy.context.scene.render.resolution_percentage = 100
    bpy.context.scene.render.image_settings.file_format = "PNG"
    bpy.context.scene.render.filepath = "casco_safari_clase_e_v2_frontal.png"
    bpy.context.scene.world.color = (0.018, 0.018, 0.018)
    try:
        bpy.context.scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    bpy.context.scene.view_settings.exposure = -1.0

    def look_at(obj, target):
        obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()

    bpy.ops.object.camera_add(location=(0, -0.62, 0.22))
    cam = bpy.context.object
    cam.name = "Camara_revision_frontal"
    cam.data.lens = 58
    look_at(cam, (0, 0, 0.085))
    bpy.context.scene.camera = cam

    for name, loc, energy, size in (("Luz_key", (-0.45, -0.55, 0.52), 22, 0.45),
                                    ("Luz_fill", (0.42, -0.28, 0.32), 12, 0.30),
                                    ("Luz_rim", (0.1, 0.35, 0.45), 18, 0.35)):
        bpy.ops.object.light_add(type="AREA", location=loc)
        light = bpy.context.object
        light.name = name
        light.data.energy = energy
        light.data.shape = "DISK"
        light.data.size = size
        look_at(light, (0, 0, 0.09))

    shell["reference_photos_used"] = 6
    shell["logo_visible"] = True
    shell["finish"] = "HDPE amarillo con suciedad y raspones procedurales"


def main():
    clear_scene()
    shell_mat = mat_hdpe_worn()
    logo_mat = mat_logo()
    wear_mat = mat_wear()
    shell, base_z, dome_h, rx, ryf, ryb = make_unified_shell(shell_mat)
    details = [make_central_rib(shell_mat, base_z, dome_h, rx, ryf, ryb)]
    details += make_side_ribs(shell_mat, base_z, dome_h, rx, ryf, ryb)
    details += make_anchors(shell_mat, rx, ryf, ryb)
    try_union(shell, details)
    add_logo(logo_mat)
    add_wear_strokes(wear_mat, base_z, dome_h, rx, ryf, ryb)
    setup_scene(shell)
    bpy.context.view_layer.objects.active = shell
    shell.select_set(True)
    print("CASCO_V2_READY", shell.name, "dims", tuple(round(v, 6) for v in shell.dimensions))


main()
