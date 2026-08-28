# -*- coding: utf-8 -*-
"""
Escalera articulada multipropósito de aluminio 4x3.
Cuatro tramos rígidos, tres articulaciones y doce peldaños.

Controles del objeto CTRL_ESCALERA_ALUMINIO:
  DESPLEGADO : 0 = plegada, 1 = completamente recta/extendida.
  FORMA_M    : 0 = usa DESPLEGADO, 1 = configuración quebrada tipo M/W.

Animación incluida (1-300): plegada -> M/W -> recta -> plegada.
Modelo procedural compatible con Blender 4.x y 5.x.
"""

import bpy
import math
from mathutils import Vector


# -----------------------------------------------------------------------------
# MEDIDAS DE REFERENCIA 4x3 (metros)
# -----------------------------------------------------------------------------
COLLECTION = "ESCALERA_ALUMINIO_4X3_ANIMABLE"
SECTION_LENGTH = 0.855
EXTENDED_LENGTH = 3.52
FOLDED_HEIGHT = 0.96
OUTER_WIDTH = 0.355
INNER_WIDTH = 0.300
RAIL_W = (OUTER_WIDTH - INNER_WIDTH) * 0.5
RAIL_D = 0.066
RUNG_W = INNER_WIDTH
RUNG_D = 0.032
RUNG_H = 0.032
RUNG_POSITIONS = (0.205, 0.455, 0.705)
HINGE_RADIUS = 0.073
STABILIZER_WIDTH = 0.690

ALUMINUM = (0.64, 0.67, 0.70, 1.0)
ALUMINUM_LIGHT = (0.80, 0.82, 0.84, 1.0)
GALVANIZED = (0.40, 0.43, 0.46, 1.0)
DARK_STEEL = (0.12, 0.13, 0.14, 1.0)
BLACK_RUBBER = (0.012, 0.013, 0.014, 1.0)
SPRING = (0.20, 0.21, 0.22, 1.0)


# -----------------------------------------------------------------------------
# UTILIDADES
# -----------------------------------------------------------------------------
def clear_scene():
    if bpy.context.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for group in (bpy.data.meshes, bpy.data.curves, bpy.data.materials,
                  bpy.data.cameras, bpy.data.lights):
        for item in list(group):
            group.remove(item)


def make_material(name, color, roughness=0.35, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = color
    mat.use_nodes = True
    bsdf = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf:
        bsdf.inputs['Base Color'].default_value = color
        bsdf.inputs['Roughness'].default_value = roughness
        bsdf.inputs['Metallic'].default_value = metallic
    return mat


def move_to_collection(obj, col):
    for old in list(obj.users_collection):
        old.objects.unlink(obj)
    col.objects.link(obj)


def smooth(obj):
    if obj.type == 'MESH':
        for poly in obj.data.polygons:
            poly.use_smooth = True


def add_bevel(obj, width=0.003, segments=3):
    mod = obj.modifiers.new("Bordes_Redondeados", 'BEVEL')
    mod.width = width
    mod.segments = segments


def add_cube(name, location, scale, mat, col, parent=None, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    if bevel:
        add_bevel(obj, bevel)
    if parent:
        obj.parent = parent
    move_to_collection(obj, col)
    return obj


def add_cylinder(name, location, radius, depth, mat, col, parent=None,
                 rotation=(0, 0, 0), vertices=32):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices, radius=radius, depth=depth,
        location=location, rotation=rotation
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    smooth(obj)
    if parent:
        obj.parent = parent
    move_to_collection(obj, col)
    return obj


def add_torus(name, location, major_radius, minor_radius, mat, col,
              parent=None, rotation=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major_radius, minor_radius=minor_radius,
        major_segments=32, minor_segments=8,
        location=location, rotation=rotation
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    smooth(obj)
    if parent:
        obj.parent = parent
    move_to_collection(obj, col)
    return obj


def add_curve(name, points, radius, mat, col, parent=None):
    data = bpy.data.curves.new(name + "_Curve", 'CURVE')
    data.dimensions = '3D'
    data.bevel_depth = radius
    data.bevel_resolution = 3
    data.resolution_u = 12
    spline = data.splines.new('BEZIER')
    spline.bezier_points.add(len(points) - 1)
    for bp, co in zip(spline.bezier_points, points):
        bp.co = co
        bp.handle_left_type = 'AUTO'
        bp.handle_right_type = 'AUTO'
    obj = bpy.data.objects.new(name, data)
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    move_to_collection(obj, col)
    return obj


def add_rivet(name, x, y, z, face_sign, parent, mats, col, radius=0.006):
    return add_cylinder(
        name, (x, y + face_sign*(RAIL_D*0.5+0.003), z),
        radius, 0.006, mats['galvanized'], col, parent,
        rotation=(math.radians(90), 0, 0), vertices=20
    )


# -----------------------------------------------------------------------------
# TRAMOS Y HERRAJES
# -----------------------------------------------------------------------------
def build_section(index, section_root, mats, col, first=False, last=False):
    tag = f"TRAMO_{index}"
    xrail = INNER_WIDTH*0.5 + RAIL_W*0.5

    # Dos perfiles de aluminio longitudinales.
    for side, sx in (("IZQ", -xrail), ("DER", xrail)):
        rail = add_cube(
            f"{tag}_Larguero_{side}", (sx, 0, SECTION_LENGTH*0.5),
            (RAIL_W*0.5, RAIL_D*0.5, SECTION_LENGTH*0.5),
            mats['aluminum'], col, section_root, 0.005
        )

        # Canal interior ligeramente oscuro, visible en los perfiles extruidos.
        add_cube(
            f"{tag}_Canal_{side}",
            (sx + (-1 if sx < 0 else 1)*(RAIL_W*0.40), 0, SECTION_LENGTH*0.5),
            (0.002, RAIL_D*0.36, SECTION_LENGTH*0.47),
            mats['dark'], col, section_root, 0.001
        )

        # Cuatro hendiduras rectangulares estampadas por larguero.
        face_sign = -1 if index % 2 else 1
        for hole_i, hz in enumerate((0.125, 0.325, 0.535, 0.735), 1):
            recess = add_cube(
                f"{tag}_Embute_{side}_{hole_i}",
                (sx, face_sign*(RAIL_D*0.5+0.0015), hz),
                (RAIL_W*0.30, 0.0025, 0.020),
                mats['galvanized'], col, section_root, 0.006
            )
            recess.rotation_euler.y = math.radians(4)

        # Remaches visibles a lo largo de la cara lateral.
        for rv_i, rz in enumerate((0.075, 0.785), 1):
            add_rivet(f"{tag}_Remache_{side}_{rv_i}", sx, 0, rz,
                      face_sign, section_root, mats, col, 0.005)

    # Tres peldaños cuadrados antideslizantes por tramo.
    for rung_i, z in enumerate(RUNG_POSITIONS, 1):
        rung = add_cube(
            f"{tag}_Peldaño_{rung_i}", (0, 0, z),
            (RUNG_W*0.5, RUNG_D*0.5, RUNG_H*0.5),
            mats['light'], col, section_root, 0.006
        )
        # Estrías longitudinales del peldaño.
        for groove in range(-3, 4):
            add_cube(
                f"{tag}_Estria_{rung_i}_{groove+4}",
                (0, groove*0.0042, z + RUNG_H*0.52),
                (RUNG_W*0.48, 0.0008, 0.0011),
                mats['galvanized'], col, section_root, 0.0004
            )

    # Barras estabilizadoras sólo en los dos extremos del conjunto.
    if first:
        build_stabilizer(f"{tag}_Estabilizador_Inferior", section_root,
                         -0.015, mats, col)
    if last:
        build_stabilizer(f"{tag}_Estabilizador_Exterior", section_root,
                         SECTION_LENGTH+0.015, mats, col)


def build_stabilizer(name, parent, z, mats, col):
    bar = add_cube(
        name, (0, 0, z),
        (STABILIZER_WIDTH*0.5, 0.027, 0.022),
        mats['aluminum'], col, parent, 0.005
    )
    for side, x in (("IZQ", -STABILIZER_WIDTH*0.5),
                    ("DER", STABILIZER_WIDTH*0.5)):
        foot = add_cube(
            f"{name}_Taco_{side}", (x, 0, z-0.002),
            (0.052, 0.050, 0.038), mats['rubber'], col, parent, 0.012
        )
        # Labio exterior del taco de goma como en las fotos.
        add_cube(
            f"{name}_Labio_{side}",
            (x + (-0.022 if x < 0 else 0.022), -0.020, z-0.030),
            (0.042, 0.028, 0.010), mats['rubber'], col, parent, 0.006
        )
    return bar


def build_hinge(joint_index, hinge_root, mats, col):
    """Par de bisagras circulares con seguro automático y resorte."""
    xrail = INNER_WIDTH*0.5 + RAIL_W*0.5
    for side, sx in (("IZQ", -xrail), ("DER", xrail)):
        # Placas circulares gemelas y aro estampado.
        for face_name, face_sign in (("Frontal", -1), ("Posterior", 1)):
            add_cylinder(
                f"BISAGRA_{joint_index}_{side}_Disco_{face_name}",
                (sx, face_sign*(RAIL_D*0.5+0.008), 0),
                HINGE_RADIUS, 0.014,
                mats['galvanized'], col, hinge_root,
                rotation=(math.radians(90), 0, 0), vertices=48
            )
        add_torus(
            f"BISAGRA_{joint_index}_{side}_Aro",
            (sx, -RAIL_D*0.5-0.013, 0),
            HINGE_RADIUS*0.69, 0.006,
            mats['light'], col, hinge_root,
            rotation=(math.radians(90), 0, 0)
        )
        add_cylinder(
            f"BISAGRA_{joint_index}_{side}_Eje",
            (sx, 0, 0),
            0.017, RAIL_D+0.045, mats['dark'], col, hinge_root,
            rotation=(math.radians(90), 0, 0), vertices=24
        )

        # Gatillo semicircular exterior y pasador deslizante.
        trigger_x = sx + (-0.047 if sx < 0 else 0.047)
        add_cube(
            f"BISAGRA_{joint_index}_{side}_Gatillo",
            (trigger_x, -RAIL_D*0.5-0.025, -0.025),
            (0.020, 0.008, 0.041),
            mats['galvanized'], col, hinge_root, 0.008
        )
        add_cube(
            f"BISAGRA_{joint_index}_{side}_Pestillo",
            (sx, -RAIL_D*0.5-0.031, -0.040),
            (0.012, 0.008, 0.017),
            mats['dark'], col, hinge_root, 0.003
        )

        # Resorte helicoidal simplificado pero claramente legible.
        spring_pts = []
        for i in range(22):
            t = i / 21.0
            angle = t * math.pi * 7.0
            spring_pts.append(Vector((
                trigger_x + 0.006*math.cos(angle),
                -RAIL_D*0.5-0.037 + 0.003*math.sin(angle),
                -0.058 + 0.052*t
            )))
        add_curve(
            f"BISAGRA_{joint_index}_{side}_Resorte",
            spring_pts, 0.0018, mats['spring'], col, hinge_root
        )

        # Remaches de fijación de la carcasa.
        for ri, (rx, rz) in enumerate(((-0.032, -0.068), (0.032, -0.068)), 1):
            add_rivet(
                f"BISAGRA_{joint_index}_{side}_Remache_{ri}",
                sx+rx, 0, rz, -1, hinge_root, mats, col, 0.0055
            )


# -----------------------------------------------------------------------------
# JERARQUÍA Y ANIMACIÓN
# -----------------------------------------------------------------------------
def driver_from_controls(obj, data_path, index, controller, fold_angle, m_angle):
    fc = obj.driver_add(data_path, index)
    drv = fc.driver
    drv.type = 'SCRIPTED'

    d = drv.variables.new()
    d.name = "desplegado"
    d.type = 'SINGLE_PROP'
    d.targets[0].id = controller
    d.targets[0].data_path = '["DESPLEGADO"]'

    m = drv.variables.new()
    m.name = "forma_m"
    m.type = 'SINGLE_PROP'
    m.targets[0].id = controller
    m.targets[0].data_path = '["FORMA_M"]'

    drv.expression = (
        f"(1-forma_m)*(1-desplegado)*({fold_angle:.8f})"
        f"+forma_m*({m_angle:.8f})"
    )


def build_chain(controller, mats, col):
    sections = []
    joints = []

    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0, 0.055))
    sec1 = bpy.context.active_object
    sec1.name = "PIVOTE_TRAMO_1"
    sec1.parent = controller
    move_to_collection(sec1, col)
    sections.append(sec1)
    build_section(1, sec1, mats, col, first=True)

    # En la configuración M/W el primer tramo arranca a 60° respecto del piso.
    # Al volver a plegado o extensión queda nuevamente vertical.
    base_fc = sec1.driver_add("rotation_euler", 0)
    base_drv = base_fc.driver
    base_drv.type = 'SCRIPTED'
    base_var = base_drv.variables.new()
    base_var.name = "forma_m"
    base_var.type = 'SINGLE_PROP'
    base_var.targets[0].id = controller
    base_var.targets[0].data_path = '["FORMA_M"]'
    base_drv.expression = f"forma_m*({math.radians(-30):.8f})"

    parent_section = sec1
    for i in range(1, 4):
        bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0, SECTION_LENGTH))
        joint = bpy.context.active_object
        joint.name = f"PIVOTE_BISAGRA_{i}"
        joint.parent = parent_section
        move_to_collection(joint, col)
        joints.append(joint)
        build_hinge(i, joint, mats, col)

        bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0, 0))
        next_section = bpy.context.active_object
        next_section.name = f"PIVOTE_TRAMO_{i+1}"
        next_section.parent = joint
        move_to_collection(next_section, col)
        sections.append(next_section)
        build_section(i+1, next_section, mats, col, last=(i == 3))
        parent_section = next_section

    # Alternancia observada al plegar: zigzag compacto de cuatro capas.
    fold_angles = (math.radians(173), math.radians(-173), math.radians(173))
    m_angles = (math.radians(-120), math.radians(120), math.radians(-120))
    for joint, fold, m_ang in zip(joints, fold_angles, m_angles):
        driver_from_controls(joint, "rotation_euler", 0, controller, fold, m_ang)
    return sections, joints


def animate_controller(controller):
    controller["DESPLEGADO"] = 0.0
    controller["FORMA_M"] = 0.0
    controller.id_properties_ui("DESPLEGADO").update(
        min=0.0, max=1.0, soft_min=0.0, soft_max=1.0,
        description="0 plegada, 1 recta y completamente extendida"
    )
    controller.id_properties_ui("FORMA_M").update(
        min=0.0, max=1.0, soft_min=0.0, soft_max=1.0,
        description="1 activa la configuración quebrada M/W"
    )

    keys = (
        (1,   0.0, 0.0),
        (20,  0.0, 0.0),
        (85,  0.0, 1.0),
        (125, 0.0, 1.0),
        (190, 1.0, 0.0),
        (225, 1.0, 0.0),
        (290, 0.0, 0.0),
        (300, 0.0, 0.0),
    )
    for frame, deployed, m_shape in keys:
        controller["DESPLEGADO"] = deployed
        controller["FORMA_M"] = m_shape
        controller.keyframe_insert(data_path='["DESPLEGADO"]', frame=frame)
        controller.keyframe_insert(data_path='["FORMA_M"]', frame=frame)
    controller["DESPLEGADO"] = 0.0
    controller["FORMA_M"] = 0.0


# -----------------------------------------------------------------------------
# ESCENA
# -----------------------------------------------------------------------------
def setup_scene(col):
    floor_mat = make_material("MAT_Piso", (0.055, 0.060, 0.065, 1), 0.76)
    add_cube("Piso", (0, 0, -0.055), (2.3, 2.3, 0.050), floor_mat, col, bevel=0.01)

    for name, loc, energy, size in (
        ("Luz_Principal", (3.0, -3.8, 4.6), 1150, 2.4),
        ("Luz_Relleno", (-2.8, -1.8, 2.8), 700, 2.0),
        ("Luz_Contorno", (0.5, 3.3, 3.5), 900, 1.8),
    ):
        bpy.ops.object.light_add(type='AREA', location=loc)
        light = bpy.context.active_object
        light.name = name
        light.data.energy = energy
        light.data.shape = 'DISK'
        light.data.size = size
        light.rotation_euler = (Vector((0, 0, 1.55))-light.location).to_track_quat('-Z', 'Y').to_euler()
        move_to_collection(light, col)

    bpy.ops.object.camera_add(location=(3.7, -5.4, 2.75))
    cam = bpy.context.active_object
    cam.name = "Camara_Presentacion"
    cam.data.lens = 58
    cam.rotation_euler = (Vector((0, 0, 1.62))-cam.location).to_track_quat('-Z', 'Y').to_euler()
    move_to_collection(cam, col)
    bpy.context.scene.camera = cam

    # La cámara acompaña el cambio de volumen: cerca al plegarse, panorámica
    # para la forma W y encuadre alto durante la extensión completa.
    camera_keys = (
        (1,   (2.1, -3.0, 1.45), (0, 0, 0.55)),
        (20,  (2.1, -3.0, 1.45), (0, 0, 0.55)),
        (85,  (2.6, -3.1, 1.65), (0, 0.82, 0.40)),
        (125, (2.6, -3.1, 1.65), (0, 0.82, 0.40)),
        (190, (3.7, -5.4, 2.75), (0, 0, 1.70)),
        (225, (3.7, -5.4, 2.75), (0, 0, 1.70)),
        (290, (2.1, -3.0, 1.45), (0, 0, 0.55)),
        (300, (2.1, -3.0, 1.45), (0, 0, 0.55)),
    )
    for frame, location, target in camera_keys:
        cam.location = location
        cam.rotation_euler = (Vector(target)-cam.location).to_track_quat('-Z', 'Y').to_euler()
        cam.keyframe_insert(data_path='location', frame=frame)
        cam.keyframe_insert(data_path='rotation_euler', frame=frame)

    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = 300
    scene.render.resolution_x = 720
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.fps = 30
    scene.render.engine = 'BLENDER_EEVEE'
    scene.world.color = (0.020, 0.022, 0.026)


def main():
    clear_scene()
    col = bpy.data.collections.new(COLLECTION)
    bpy.context.scene.collection.children.link(col)

    mats = {
        'aluminum': make_material("MAT_Aluminio_Estructural", ALUMINUM, 0.27, 0.88),
        'light': make_material("MAT_Aluminio_Peldaños", ALUMINUM_LIGHT, 0.22, 0.92),
        'galvanized': make_material("MAT_Acero_Galvanizado", GALVANIZED, 0.30, 0.84),
        'dark': make_material("MAT_Acero_Oscuro", DARK_STEEL, 0.38, 0.68),
        'rubber': make_material("MAT_Goma_Negra", BLACK_RUBBER, 0.72, 0.0),
        'spring': make_material("MAT_Resortes", SPRING, 0.28, 0.92),
    }

    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0, 0))
    controller = bpy.context.active_object
    controller.name = "CTRL_ESCALERA_ALUMINIO"
    move_to_collection(controller, col)

    animate_controller(controller)
    build_chain(controller, mats, col)
    setup_scene(col)
    bpy.context.scene.frame_set(1)

    print("="*78)
    print("Escalera de aluminio 4x3 generada: 4 tramos, 3 bisagras, 12 peldaños.")
    print("Controles: CTRL_ESCALERA_ALUMINIO > DESPLEGADO y FORMA_M.")
    print("Animación completa: fotogramas 1-300.")
    print("="*78)


if __name__ == '__main__':
    main()
