# -*- coding: utf-8 -*-
"""
Little Giant Conquest 2.0 - Modelo 17 (17117-001)
Modelo procedural animable para Blender 4.x / 5.x.

Fuentes dimensionales:
- Catálogo oficial Little Giant 84713 v1 3.22.
- Ficha oficial SKU 17117-001.
- Fotografías de referencia suministradas por el usuario.

La propiedad personalizada "APERTURA" del objeto CTRL_ESCALERA controla la
bisagra principal: 0.0 = plegada, 1.0 = abierta en A. La animación incluida
abre y vuelve a cerrar la escalera entre los fotogramas 1 y 170.
"""

import bpy
import bmesh
import math
from mathutils import Vector


# -----------------------------------------------------------------------------
# DIMENSIONES REALES (metros)
# -----------------------------------------------------------------------------
COLLECTION = "LITTLE_GIANT_CONQUEST_17_ANIMABLE"
STORAGE_HEIGHT = 1.397       # 4 ft 7 in
STORAGE_DEPTH = 0.254        # 10 in
BASE_WIDTH = 0.660           # 2 ft 2 in
TOP_WIDTH = 0.450            # 1 ft 5 in
INSIDE_CLEAR = 0.320         # 1 ft aprox.
HALF_LENGTH = 1.335
HINGE_Z = 1.365
OPEN_ANGLE = math.radians(22.5)
CLOSED_ANGLE = math.radians(1.8)
RAIL_W = 0.052
RAIL_D = 0.040
RUNG_D = 0.083
RUNG_H = 0.034
RUNG_LEVELS = (0.305, 0.590, 0.875, 1.160)

GREEN = (0.24, 0.72, 0.035, 1.0)
GREEN_DARK = (0.11, 0.36, 0.018, 1.0)
ALUMINUM = (0.62, 0.66, 0.69, 1.0)
STEEL = (0.31, 0.34, 0.37, 1.0)
BLACK = (0.012, 0.014, 0.015, 1.0)
ORANGE = (1.0, 0.16, 0.015, 1.0)
WHITE = (0.92, 0.92, 0.92, 1.0)


# -----------------------------------------------------------------------------
# UTILIDADES
# -----------------------------------------------------------------------------
def clear_scene():
    if bpy.context.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials,
                       bpy.data.cameras, bpy.data.lights):
        for block in list(datablocks):
            datablocks.remove(block)


def material(name, color, roughness=0.4, metallic=0.0):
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
        for p in obj.data.polygons:
            p.use_smooth = True


def bevel(obj, amount=0.004, segments=3):
    mod = obj.modifiers.new("Bordes_redondeados", 'BEVEL')
    mod.width = amount
    mod.segments = segments


def cube(name, location, scale, mat, col, parent=None, bevel_amount=0.0):
    bpy.ops.mesh.primitive_cube_add(location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    if bevel_amount:
        bevel(obj, bevel_amount)
    if parent:
        obj.parent = parent
    move_to_collection(obj, col)
    return obj


def cylinder(name, location, radius, depth, mat, col, parent=None,
             vertices=32, rotation=(0, 0, 0)):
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


def tapered_box(name, z_top, z_bottom, x_top, x_bottom, y_center,
                width, depth, mat, col, parent):
    """Prisma rectangular inclinado usado para los largueros ensanchados."""
    hw = width * 0.5
    hd = depth * 0.5
    verts = [
        (x_top-hw, y_center-hd, z_top), (x_top+hw, y_center-hd, z_top),
        (x_top+hw, y_center+hd, z_top), (x_top-hw, y_center+hd, z_top),
        (x_bottom-hw, y_center-hd, z_bottom), (x_bottom+hw, y_center-hd, z_bottom),
        (x_bottom+hw, y_center+hd, z_bottom), (x_bottom-hw, y_center+hd, z_bottom),
    ]
    faces = [
        (0,1,2,3), (4,7,6,5), (0,4,5,1),
        (1,5,6,2), (2,6,7,3), (4,0,3,7)
    ]
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    obj.parent = parent
    move_to_collection(obj, col)
    bevel(obj, 0.006, 3)
    return obj


def curve_tube(name, points, radius, mat, col, parent=None):
    data = bpy.data.curves.new(name + "_Curve", 'CURVE')
    data.dimensions = '3D'
    data.bevel_depth = radius
    data.bevel_resolution = 4
    data.resolution_u = 16
    spl = data.splines.new('BEZIER')
    spl.bezier_points.add(len(points)-1)
    for bp, co in zip(spl.bezier_points, points):
        bp.co = co
        bp.handle_left_type = 'AUTO'
        bp.handle_right_type = 'AUTO'
    obj = bpy.data.objects.new(name, data)
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    move_to_collection(obj, col)
    return obj


def add_text(name, body, location, size, color_mat, col, parent, rotation):
    curve = bpy.data.curves.new(name + "_Curve", 'FONT')
    curve.body = body
    curve.align_x = 'CENTER'
    curve.align_y = 'CENTER'
    curve.size = size
    curve.extrude = 0.0004
    obj = bpy.data.objects.new(name, curve)
    obj.location = location
    obj.rotation_euler = rotation
    obj.data.materials.append(color_mat)
    obj.parent = parent
    move_to_collection(obj, col)
    return obj


# -----------------------------------------------------------------------------
# COMPONENTES DE CADA MITAD
# -----------------------------------------------------------------------------
def rail_x(distance_down, side_sign):
    t = max(0.0, min(1.0, distance_down / HALF_LENGTH))
    x_top = (TOP_WIDTH * 0.5 - RAIL_W * 0.5)
    x_bottom = (BASE_WIDTH * 0.5 - RAIL_W * 0.5)
    return side_sign * (x_top + (x_bottom - x_top) * t)


def build_rung(index, distance_down, y, pivot, mats, col, tag):
    xl = rail_x(distance_down, -1)
    xr = rail_x(distance_down, 1)
    span = (xr - xl) - RAIL_W * 0.78
    z = -distance_down
    rung = cube(
        f"{tag}_Peldaño_{index:02d}",
        ((xl+xr)*0.5, y, z),
        (span*0.5, RUNG_D*0.5, RUNG_H*0.5),
        mats['aluminum'], col, pivot, 0.003
    )
    # Tapas negras características de los extremos.
    for s, x in ((-1, xl + RAIL_W*0.52), (1, xr - RAIL_W*0.52)):
        cube(
            f"{tag}_Tapa_Peldaño_{index:02d}_{'I' if s < 0 else 'D'}",
            (x, y, z), (0.020, RUNG_D*0.525, RUNG_H*0.56),
            mats['black'], col, pivot, 0.004
        )
    # Nervaduras longitudinales de la superficie antideslizante.
    for groove in range(-3, 4):
        gy = y + groove * 0.0105
        cube(
            f"{tag}_Estría_{index:02d}_{groove+4:02d}",
            ((xl+xr)*0.5, gy, z + RUNG_H*0.52),
            (span*0.47, 0.0015, 0.0012),
            mats['steel'], col, pivot, 0.0005
        )
    return rung


def build_ladder_half(tag, pivot, y, mats, col, wheels=False, label_front=True):
    parts = []
    x_top = TOP_WIDTH * 0.5 - RAIL_W * 0.5
    x_bottom = BASE_WIDTH * 0.5 - RAIL_W * 0.5

    # Dos largueros verdes de fibra de vidrio con ensanchamiento inferior.
    for s, side_name in ((-1, 'IZQ'), (1, 'DER')):
        rail = tapered_box(
            f"{tag}_Larguero_{side_name}", -0.070, -HALF_LENGTH,
            s*x_top, s*x_bottom, y, RAIL_W, RAIL_D,
            mats['green'], col, pivot
        )
        parts.append(rail)

        # Manguito de aluminio en la zona de solape telescópico.
        d = 0.965
        sx = rail_x(d, s)
        cuff = cube(
            f"{tag}_Manguito_Telescopico_{side_name}",
            (sx, y, -d),
            (RAIL_W*0.57, RAIL_D*0.59, 0.075),
            mats['aluminum'], col, pivot, 0.004
        )
        parts.append(cuff)

        # Rapid Lock negro con pulsador lateral.
        d_lock = 0.395
        lx = rail_x(d_lock, s)
        lock_y = y + (-0.034 if label_front else 0.034)
        lock = cube(
            f"{tag}_Rapid_Lock_{side_name}",
            (lx, lock_y, -d_lock),
            (0.032, 0.021, 0.058), mats['black'], col, pivot, 0.008
        )
        parts.append(lock)
        cylinder(
            f"{tag}_Pivote_Rapid_Lock_{side_name}",
            (lx, lock_y + (-0.020 if label_front else 0.020), -d_lock),
            0.011, 0.012, mats['steel'], col, pivot,
            vertices=20, rotation=(math.radians(90), 0, 0)
        )

        # Zapata negra antideslizante.
        fx = rail_x(HALF_LENGTH, s)
        foot = cube(
            f"{tag}_Zapata_{side_name}",
            (fx, y, -HALF_LENGTH-0.010),
            (RAIL_W*0.62, RAIL_D*0.77, 0.036),
            mats['black'], col, pivot, 0.010
        )
        parts.append(foot)

    # Cuatro peldaños, como en la unidad fotografiada.
    for idx, d in enumerate(RUNG_LEVELS, 1):
        parts.append(build_rung(idx, d, y, pivot, mats, col, tag))

    # Placas laterales de la bisagra, una en cada larguero.
    for s, side_name in ((-1, 'IZQ'), (1, 'DER')):
        hx = s * x_top
        plate = cube(
            f"{tag}_Placa_Bisagra_{side_name}",
            (hx, y, -0.025),
            (0.064, 0.030, 0.085), mats['steel'], col, pivot, 0.014
        )
        plate.rotation_euler.y = s * math.radians(7)
        parts.append(plate)
        cylinder(
            f"{tag}_Remache_Bisagra_{side_name}",
            (hx, y + (-0.034 if label_front else 0.034), -0.043),
            0.010, 0.009, mats['aluminum'], col, pivot,
            vertices=24, rotation=(math.radians(90), 0, 0)
        )

    # Etiquetas negras verticales sobre los largueros frontales.
    face_y = y - 0.0215 if label_front else y + 0.0215
    rot = (math.radians(90), 0, math.radians(90)) if label_front else (math.radians(-90), 0, math.radians(-90))
    for s in (-1, 1):
        d = 0.69
        x = rail_x(d, s)
        cube(
            f"{tag}_Etiqueta_Negra_{'I' if s < 0 else 'D'}",
            (x, face_y, -d),
            (0.019, 0.0012, 0.205), mats['black'], col, pivot, 0.002
        )
    # Franja naranja de identificación sobre la etiqueta negra. El nombre de la
    # marca se mantiene sugerido mediante color para conservar una malla limpia.
    text_x = rail_x(0.69, -1)
    cube(
        f"{tag}_Franja_Marca_Naranja", (text_x, face_y, -0.58),
        (0.012, 0.0016, 0.075), mats['orange'], col, pivot, 0.001
    )

    # Asa de transporte negra curvada, visible en una de las mitades.
    if tag == 'LADO_A':
        hx = rail_x(0.72, 1)
        handle_y = y - 0.055
        points = [
            Vector((hx, handle_y, -0.61)),
            Vector((hx+0.020, handle_y-0.012, -0.66)),
            Vector((hx+0.020, handle_y-0.012, -0.77)),
            Vector((hx, handle_y, -0.82)),
        ]
        parts.append(curve_tube("LADO_A_Asa_Transporte", points, 0.011, mats['black'], col, pivot))
        for z in (-0.61, -0.82):
            cube("LADO_A_Anclaje_Asa", (hx, handle_y+0.010, z),
                 (0.030, 0.016, 0.025), mats['black'], col, pivot, 0.006)

    # Ruedas Tip & Glide en una mitad, tal como se ven en las fotos.
    if wheels:
        for s, side_name in ((-1, 'IZQ'), (1, 'DER')):
            wx = rail_x(1.245, s)
            wy = y + 0.060
            wz = -1.235
            cylinder(
                f"{tag}_Rueda_Naranja_{side_name}", (wx, wy, wz),
                0.052, 0.024, mats['orange'], col, pivot,
                vertices=32, rotation=(0, math.radians(90), 0)
            )
            cylinder(
                f"{tag}_Cubo_Rueda_{side_name}", (wx, wy, wz),
                0.022, 0.030, mats['black'], col, pivot,
                vertices=24, rotation=(0, math.radians(90), 0)
            )
            cube(
                f"{tag}_Soporte_Rueda_{side_name}",
                (wx, y+0.025, wz+0.015),
                (0.035, 0.030, 0.052), mats['black'], col, pivot, 0.008
            )
    return parts


def add_palm_buttons(root, mats, col):
    """Dos conjuntos de botón naranja en los extremos del eje central."""
    for s, side_name in ((-1, 'IZQ'), (1, 'DER')):
        x = s * (TOP_WIDTH*0.5 + 0.030)
        cylinder(
            f"Bisagra_Disco_Acero_{side_name}", (x, 0, HINGE_Z),
            0.083, 0.020, mats['steel'], col, root,
            vertices=48, rotation=(0, math.radians(90), 0)
        )
        cylinder(
            f"Bisagra_Boton_Naranja_{side_name}",
            (x + s*0.018, 0, HINGE_Z),
            0.047, 0.026, mats['orange'], col, root,
            vertices=12, rotation=(0, math.radians(90), 0)
        )
        cylinder(
            f"Bisagra_Centro_Negro_{side_name}",
            (x + s*0.033, 0, HINGE_Z),
            0.032, 0.007, mats['black'], col, root,
            vertices=8, rotation=(0, math.radians(90), 0)
        )
    cylinder("Bisagra_Eje_Principal", (0, 0, HINGE_Z), 0.018,
             TOP_WIDTH+0.105, mats['steel'], col, root,
             vertices=32, rotation=(0, math.radians(90), 0))


def add_drivers_and_animation(root, pivot_a, pivot_b):
    root["APERTURA"] = 0.0
    ui = root.id_properties_ui("APERTURA")
    ui.update(min=0.0, max=1.0, soft_min=0.0, soft_max=1.0,
              description="0 = plegada, 1 = abierta en A")

    for pivot, direction in ((pivot_a, 1.0), (pivot_b, -1.0)):
        fcurve = pivot.driver_add("rotation_euler", 0)
        driver = fcurve.driver
        driver.type = 'SCRIPTED'
        var = driver.variables.new()
        var.name = "apertura"
        var.type = 'SINGLE_PROP'
        var.targets[0].id = root
        var.targets[0].data_path = '["APERTURA"]'
        driver.expression = f"{direction*CLOSED_ANGLE:.8f}+({direction*OPEN_ANGLE:.8f}-{direction*CLOSED_ANGLE:.8f})*apertura"

    # Al separarse las patas el eje central baja; este desplazamiento mantiene
    # las cuatro zapatas apoyadas en el suelo en lugar de hacerlas flotar.
    height_curve = root.driver_add("location", 2).driver
    height_curve.type = 'SCRIPTED'
    height_var = height_curve.variables.new()
    height_var.name = "apertura"
    height_var.type = 'SINGLE_PROP'
    height_var.targets[0].id = root
    height_var.targets[0].data_path = '["APERTURA"]'
    height_curve.expression = "-0.082*apertura"

    # Ciclo claro para videojuego: cerrado -> abierto -> pausa -> cerrado.
    for frame, value in ((1, 0.0), (12, 0.0), (70, 1.0),
                         (110, 1.0), (168, 0.0), (180, 0.0)):
        root["APERTURA"] = value
        root.keyframe_insert(data_path='["APERTURA"]', frame=frame)
    # Blender aplica interpolación Bézier por defecto. Se conserva así para que
    # la aceleración y frenado de la bisagra resulten naturales en 4.x y 5.x.
    root["APERTURA"] = 1.0


def setup_scene(col, root):
    # Piso de presentación.
    floor_mat = material("MAT_Piso", (0.075, 0.080, 0.085, 1), 0.72)
    floor = cube("Piso_Presentacion", (0, 0, -0.055), (1.7, 1.7, 0.04), floor_mat, col, None, 0.01)

    # Iluminación de estudio.
    for name, location, energy, size in (
        ("Luz_Principal", (2.3, -2.8, 3.8), 1000, 2.0),
        ("Luz_Relleno", (-2.4, -1.3, 2.0), 650, 1.8),
        ("Luz_Contorno", (0.8, 2.7, 3.0), 850, 1.5),
    ):
        bpy.ops.object.light_add(type='AREA', location=location)
        light = bpy.context.active_object
        light.name = name
        light.data.energy = energy
        light.data.shape = 'DISK'
        light.data.size = size
        direction = Vector((0, 0, 0.75)) - light.location
        light.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        move_to_collection(light, col)

    bpy.ops.object.camera_add(location=(2.45, -3.30, 2.05))
    cam = bpy.context.active_object
    cam.name = "Camara_Presentacion"
    cam.data.lens = 56
    target = Vector((0, 0, 0.72))
    cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    move_to_collection(cam, col)
    bpy.context.scene.camera = cam

    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = 180
    scene.render.resolution_x = 720
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.fps = 30
    scene.render.engine = 'BLENDER_EEVEE'
    scene.world.color = (0.025, 0.025, 0.030)


def main():
    clear_scene()
    col = bpy.data.collections.new(COLLECTION)
    bpy.context.scene.collection.children.link(col)

    mats = {
        'green': material("MAT_Fibra_Vidrio_HiViz", GREEN, 0.43),
        'green_dark': material("MAT_Fibra_Sombra", GREEN_DARK, 0.55),
        'aluminum': material("MAT_Aluminio_Peldaños", ALUMINUM, 0.24, 0.82),
        'steel': material("MAT_Acero_Bisagras", STEEL, 0.22, 0.88),
        'black': material("MAT_Plástico_Negro", BLACK, 0.58),
        'orange': material("MAT_Naranja_Little_Giant", ORANGE, 0.34),
        'white': material("MAT_Texto_Blanco", WHITE, 0.30),
    }

    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0, 0))
    root = bpy.context.active_object
    root.name = "CTRL_ESCALERA"
    move_to_collection(root, col)

    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0, HINGE_Z))
    pivot_a = bpy.context.active_object
    pivot_a.name = "PIVOTE_LADO_A"
    pivot_a.parent = root
    move_to_collection(pivot_a, col)

    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0, HINGE_Z))
    pivot_b = bpy.context.active_object
    pivot_b.name = "PIVOTE_LADO_B"
    pivot_b.parent = root
    move_to_collection(pivot_b, col)

    build_ladder_half('LADO_A', pivot_a, -0.055, mats, col, wheels=False, label_front=True)
    build_ladder_half('LADO_B', pivot_b,  0.055, mats, col, wheels=True, label_front=False)
    add_palm_buttons(root, mats, col)
    add_drivers_and_animation(root, pivot_a, pivot_b)
    setup_scene(col, root)

    bpy.context.scene.frame_set(70)
    print("="*78)
    print("Little Giant Conquest 2.0 Modelo 17 creada correctamente.")
    print("Control: seleccione CTRL_ESCALERA y cambie APERTURA entre 0.0 y 1.0.")
    print("Animación: fotogramas 1-180, abre y vuelve a cerrar.")
    print("="*78)


if __name__ == "__main__":
    main()
