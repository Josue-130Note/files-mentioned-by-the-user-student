import bpy
import bmesh
import math
from mathutils import Vector

# =====================================================================
# MÓDULO DE PARÁMETROS - CHALECO REFLECTIVO NARANJA TALLA L (EERSA)
# =====================================================================
TORSO_HEIGHT = 0.68      # Alto total del chaleco (68 cm)
CHEST_RX = 0.285         # Ancho pecho/espalda (Radio X = ~57 cm ancho plano)
TORSO_RY = 0.145         # Profundidad pecho (Radio Y = ~29 cm profundidad)

# Dimensiones de Franjas y Detalles
BAND_WIDTH = 0.05        # Ancho franja reflectiva (5 cm)
BAND_1_Z = 0.14          # Altura banda horizontal inferior
BAND_2_Z = 0.30          # Altura banda horizontal superior
SHOULDER_BAND_X = 0.14   # Posición X de bandas verticales en hombros
TRIM_THICKNESS = 0.0025  # Grosor de la tela (2.5 mm)

# Colores Normalizados EPP High-Vis
COLOR_ORANGE = (1.0, 0.22, 0.0, 1.0)        # Naranja Neón / Alta Visibilidad
COLOR_REFLECTIVE = (0.85, 0.87, 0.90, 1.0)  # Gris Plata Microprismático
COLOR_BINDING = (0.62, 0.055, 0.012, 1.0)   # Ribete naranja oscuro
COLOR_ZIPPER = (0.10, 0.025, 0.012, 1.0)   # Cinta y dientes del zipper

# =====================================================================
# LIMPIEZA DE ESCENA Y MATERIALES
# =====================================================================
def clear_scene():
    if bpy.context.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)

# Helper para asignación de sockets compatible con Blender 3.x / 4.x / 5.x
def set_socket(node, socket_name, value):
    if socket_name in node.inputs:
        node.inputs[socket_name].default_value = value

# =====================================================================
# MATERIALES PROCEDURALES ROBUSTOS
# =====================================================================
def create_materials():
    mats = {}
    
    # 1. Tela Naranja Porosa (Punto Fresco)
    mat_orange = bpy.data.materials.new(name="MAT_OrangeFabric")
    mat_orange.use_nodes = True
    nodes = mat_orange.node_tree.nodes
    nodes.clear()
    
    output = nodes.new(type='ShaderNodeOutputMaterial')
    bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
    set_socket(bsdf, 'Base Color', COLOR_ORANGE)
    set_socket(bsdf, 'Roughness', 0.85)
    
    # Textura Voronoi ligera para porosidad visual
    voronoi = nodes.new(type='ShaderNodeTexVoronoi')
    set_socket(voronoi, 'Scale', 300.0)
    bump = nodes.new(type='ShaderNodeBump')
    set_socket(bump, 'Strength', 0.15)
    
    mat_orange.node_tree.links.new(voronoi.outputs['Distance'], bump.inputs['Height'])
    mat_orange.node_tree.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    mat_orange.node_tree.links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])
    mats['orange'] = mat_orange

    # 2. Cinta Reflectiva (Plata Metalizado)
    mat_refl = bpy.data.materials.new(name="MAT_Reflective")
    mat_refl.use_nodes = True
    nodes = mat_refl.node_tree.nodes
    nodes.clear()
    
    output_r = nodes.new(type='ShaderNodeOutputMaterial')
    bsdf_r = nodes.new(type='ShaderNodeBsdfPrincipled')
    set_socket(bsdf_r, 'Base Color', COLOR_REFLECTIVE)
    set_socket(bsdf_r, 'Metallic', 0.92)
    set_socket(bsdf_r, 'Roughness', 0.18)
    mat_refl.node_tree.links.new(bsdf_r.outputs['BSDF'], output_r.inputs['Surface'])
    mats['reflective'] = mat_refl

    # 3. Ribete de confección naranja oscuro
    mat_trim = bpy.data.materials.new(name="MAT_OrangeBinding")
    mat_trim.use_nodes = True
    nodes = mat_trim.node_tree.nodes
    nodes.clear()
    
    output_t = nodes.new(type='ShaderNodeOutputMaterial')
    bsdf_t = nodes.new(type='ShaderNodeBsdfPrincipled')
    set_socket(bsdf_t, 'Base Color', COLOR_BINDING)
    set_socket(bsdf_t, 'Roughness', 0.72)
    mat_trim.node_tree.links.new(bsdf_t.outputs['BSDF'], output_t.inputs['Surface'])
    mats['trim'] = mat_trim

    # 4. Zipper: cinta textil y dientes de plástico oscuro
    mat_zipper = bpy.data.materials.new(name="MAT_Zipper")
    mat_zipper.use_nodes = True
    nodes = mat_zipper.node_tree.nodes
    nodes.clear()
    output_z = nodes.new(type='ShaderNodeOutputMaterial')
    bsdf_z = nodes.new(type='ShaderNodeBsdfPrincipled')
    set_socket(bsdf_z, 'Base Color', COLOR_ZIPPER)
    set_socket(bsdf_z, 'Roughness', 0.58)
    mat_zipper.node_tree.links.new(bsdf_z.outputs['BSDF'], output_z.inputs['Surface'])
    mats['zipper'] = mat_zipper

    return mats

# =====================================================================
# FUNCIONES DE MÁSCARA ANATÓMICA Y TOPOLOGÍA
# =====================================================================
def is_vest_fabric(u, z):
    """Determina si una coordenada angular (u) y vertical (z) es tela del chaleco o un calado/apertura."""
    # 1. Abertura frontal estrecha para el zipper.
    #    El cierre queda centrado; el escote se resuelve por separado.
    if abs(u) < 0.018:
        return False
        
    rx = CHEST_RX + 0.015 * math.sin(math.pi * z / TORSO_HEIGHT)

    # 2. Sisas: abertura más anatómica, con extremos redondeados.
    if 0.29 <= z <= 0.62:
        arm_t = (z - 0.29) / (0.62 - 0.29)
        arm_w = 0.31 * math.sin(math.pi * arm_t) ** 0.78
        side_gap = min(
            abs(u - math.pi / 2),
            abs(u + math.pi / 2),
        )
        if side_gap < arm_w:
            return False
            
    # 3. Escote frontal en V: abertura controlada por ancho real en X,
    #    no por una máscara angular excesivamente grande.
    if z > 0.39 and math.cos(u) > 0.0:
        v_t = min(1.0, (z - 0.39) / (0.68 - 0.39))
        vneck_x = 0.012 + 0.068 * v_t ** 1.10
        if abs(rx * math.sin(u)) < vneck_x:
            return False
            
    # 4. Espalda continua. Solo se conserva el cuello posterior superficial
    #    y redondeado; ya no existe una abertura profunda tipo V.
    if z > 0.64 and math.cos(u) < 0.0:
        back_t = min(1.0, (z - 0.64) / (0.68 - 0.64))
        backneck_x = 0.025 + 0.045 * back_t ** 0.75
        if abs(rx * math.sin(u)) < backneck_x:
            return False
            
    return True

def get_vertex_co(u, z):
    """Calcula las coordenadas 3D curvadas del torso."""
    # Variación anatómica con la altura (pecho más ancho)
    rx = CHEST_RX + 0.015 * math.sin(math.pi * z / TORSO_HEIGHT)
    ry = TORSO_RY + 0.010 * math.sin(math.pi * z / TORSO_HEIGHT)
    
    x = rx * math.sin(u)
    y = -ry * math.cos(u)
    z_3d = z
    
    # Hombros con volumen: se conserva profundidad y se baja suavemente
    # el extremo lateral para evitar el aspecto de tela flotante.
    if z > 0.60:
        factor = (z - 0.60) / (0.68 - 0.60)
        y = y * (1.0 - 0.45 * factor)
        shoulder_side = abs(math.sin(u)) ** 1.6
        # Caída lateral visible desde el cuello hacia la sisa, siguiendo el
        # corte del chaleco real y evitando una línea superior cilíndrica.
        z_3d -= 0.028 * factor * shoulder_side
        
    return (x, y, z_3d)


def surface_offset_co(u, z, offset):
    """Punto sobre la tela, desplazado siguiendo una normal aproximada."""
    x, y, z_3d = get_vertex_co(u, z)
    rx = CHEST_RX + 0.015 * math.sin(math.pi * z / TORSO_HEIGHT)
    ry = TORSO_RY + 0.010 * math.sin(math.pi * z / TORSO_HEIGHT)
    nx = x / max(rx * rx, 1e-8)
    ny = y / max(ry * ry, 1e-8)
    n_len = max(math.sqrt(nx * nx + ny * ny), 1e-8)
    return (
        x + offset * nx / n_len,
        y + offset * ny / n_len,
        z_3d,
    )


def add_surface_curve(parent_obj, name, points, material, bevel_depth=0.0025, cyclic=False):
    """Crea un ribete 3D continuo siguiendo la superficie del chaleco."""
    curve = bpy.data.curves.new(name, type='CURVE')
    curve.dimensions = '3D'
    curve.resolution_u = 16
    curve.bevel_depth = bevel_depth
    curve.bevel_resolution = 5

    spline = curve.splines.new(type='POLY')
    spline.points.add(len(points) - 1)
    for point, co in zip(spline.points, points):
        point.co = (*co, 1.0)
    spline.use_cyclic_u = cyclic

    obj = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(material)
    obj.parent = parent_obj
    return obj


def armhole_width(z):
    if z <= 0.29 or z >= 0.62:
        return 0.0
    t = (z - 0.29) / (0.62 - 0.29)
    return 0.31 * math.sin(math.pi * t) ** 0.78


def add_edge_bindings(parent_obj, mats):
    """Ribetes suaves para cuello y sisas, como el acabado cosido de las fotos."""
    trim = mats['trim']

    # Dos lados del escote frontal en V.
    for side in (-1, 1):
        points = []
        for i in range(64):
            t = i / 63.0
            z = 0.395 + 0.275 * t
            x = side * (0.012 + 0.068 * t ** 1.10)
            rx = CHEST_RX + 0.015 * math.sin(math.pi * z / TORSO_HEIGHT)
            u = math.asin(max(-0.98, min(0.98, x / rx)))
            points.append(surface_offset_co(u, z, 0.0032))
        add_surface_curve(
            parent_obj,
            f"Ribete_Escote_V_{'Izq' if side < 0 else 'Der'}",
            points,
            trim,
            bevel_depth=0.0022,
        )

    # Escote posterior: una curva baja y redondeada.
    back_points = []
    for i in range(72):
        t = i / 71.0
        x = -0.070 + 0.140 * t
        x_abs = abs(x)
        edge_t = max(0.0, min(1.0, (x_abs - 0.025) / 0.045))
        z = 0.640 + 0.040 * edge_t ** (1.0 / 0.75)
        rx = CHEST_RX + 0.015 * math.sin(math.pi * z / TORSO_HEIGHT)
        u = math.pi - math.asin(max(-0.98, min(0.98, x / rx)))
        back_points.append(surface_offset_co(u, z, 0.0032))
    add_surface_curve(
        parent_obj,
        "Ribete_Escote_Posterior",
        back_points,
        trim,
        bevel_depth=0.0022,
    )

    # Cada sisa se remata con un contorno cerrado de sección redonda.
    for side in (-1, 1):
        points = []
        z_min, z_max = 0.292, 0.618

        for i in range(64):
            z = z_min + (z_max - z_min) * i / 63.0
            u = side * (math.pi / 2.0 - armhole_width(z))
            points.append(surface_offset_co(u, z, 0.0030))

        top_w = armhole_width(z_max)
        for i in range(1, 21):
            u = side * (math.pi / 2.0 - top_w + 2.0 * top_w * i / 20.0)
            points.append(surface_offset_co(u, z_max, 0.0030))

        for i in range(63, -1, -1):
            z = z_min + (z_max - z_min) * i / 63.0
            u = side * (math.pi / 2.0 + armhole_width(z))
            points.append(surface_offset_co(u, z, 0.0030))

        bottom_w = armhole_width(z_min)
        for i in range(1, 21):
            u = side * (math.pi / 2.0 + bottom_w - 2.0 * bottom_w * i / 20.0)
            points.append(surface_offset_co(u, z_min, 0.0030))

        add_surface_curve(
            parent_obj,
            f"Ribete_Sisa_{'Izq' if side < 0 else 'Der'}",
            points,
            trim,
            bevel_depth=0.0022,
            cyclic=True,
        )

def add_shoulder_panels(parent_obj, mats):
    """Construye hombros reales como puentes de tela sobre el torso."""
    orange = mats['orange']
    trim = mats['trim']
    reflective = mats['reflective']

    for side in (-1, 1):
        segments = 32
        y_front = -TORSO_RY * 0.86
        y_back = TORSO_RY * 0.86
        x_inner = side * 0.075
        x_outer = side * 0.270
        verts = []
        faces = []
        top_points = []
        bottom_points = []

        # Prisma de tela: une el panel delantero con el posterior y deja
        # el centro libre para formar el escote en V.
        for i in range(segments):
            t = i / (segments - 1)
            y = y_front + (y_back - y_front) * t
            shoulder_drop = 0.018 * math.sin(math.pi * t) ** 1.25
            top_z = 0.681 - shoulder_drop
            bottom_z = top_z - 0.055

            row = [
                (x_inner, y, top_z),
                (x_outer, y, top_z),
                (x_outer, y, bottom_z),
                (x_inner, y, bottom_z),
            ]
            verts.extend(row)
            top_points.append((x_inner, y, top_z + 0.004))
            bottom_points.append((x_outer, y, bottom_z - 0.002))

        for i in range(segments - 1):
            a = 4 * i
            b = 4 * (i + 1)
            faces.extend(
                [
                    (a, b, b + 1, a + 1),       # superficie superior
                    (a + 3, a + 2, b + 2, b + 3),
                    (a + 1, b + 1, b + 2, a + 2),
                    (a, a + 3, b + 3, b),
                ]
            )

        faces.extend(
            [
                (0, 1, 2, 3),
                (4 * (segments - 1), 4 * (segments - 1) + 3,
                 4 * (segments - 1) + 2, 4 * (segments - 1) + 1),
            ]
        )

        mesh = bpy.data.meshes.new(
            f"Mesh_Hombro_Real_{'Izq' if side < 0 else 'Der'}"
        )
        mesh.from_pydata(verts, [], faces)
        mesh.update()

        panel = bpy.data.objects.new(
            f"Hombro_Real_{'Izq' if side < 0 else 'Der'}",
            mesh,
        )
        bpy.context.scene.collection.objects.link(panel)
        panel.data.materials.append(orange)
        panel.parent = parent_obj

        bevel = panel.modifiers.new(name="Redondeo_Hombro_Real", type='BEVEL')
        bevel.width = 0.0030
        bevel.segments = 4

        for poly in mesh.polygons:
            poly.use_smooth = True

        # Costuras que anclan el panel al cuello y a la sisa.
        add_surface_curve(
            parent_obj,
            f"Borde_Cuello_Hombro_{'Izq' if side < 0 else 'Der'}",
            top_points,
            trim,
            bevel_depth=0.0025,
        )
        add_surface_curve(
            parent_obj,
            f"Borde_Sisa_Hombro_{'Izq' if side < 0 else 'Der'}",
            bottom_points,
            trim,
            bevel_depth=0.0024,
        )

        # Banda reflectiva que continúa sobre cada hombro.
        band_center = side * 0.205
        band_half = 0.026
        band_verts = []
        band_faces = []
        for i in range(segments):
            t = i / (segments - 1)
            y = y_front + (y_back - y_front) * t
            z = 0.684 - 0.018 * math.sin(math.pi * t) ** 1.25
            band_verts.extend(
                [
                    (band_center - side * band_half, y, z),
                    (band_center + side * band_half, y, z),
                ]
            )
        for i in range(segments - 1):
            a = 2 * i
            band_faces.append((a, a + 2, a + 3, a + 1))

        band_mesh = bpy.data.meshes.new(
            f"Mesh_Banda_Reflectiva_Hombro_{'Izq' if side < 0 else 'Der'}"
        )
        band_mesh.from_pydata(band_verts, [], band_faces)
        band_mesh.update()
        band = bpy.data.objects.new(
            f"Banda_Reflectiva_Hombro_{'Izq' if side < 0 else 'Der'}",
            band_mesh,
        )
        bpy.context.scene.collection.objects.link(band)
        band.data.materials.append(reflective)
        band.parent = parent_obj
        band_solidify = band.modifiers.new(name="Espesor_Banda_Hombro", type='SOLIDIFY')
        band_solidify.thickness = 0.0012


def add_front_zipper(parent_obj, zipper_mat, trim_mat):
    """Zipper central con cintas, dientes y cursor tridimensionales."""
    for side in (-1, 1):
        points = []
        for i in range(42):
            z = 0.035 + 0.555 * i / 41.0
            rx = CHEST_RX + 0.015 * math.sin(math.pi * z / TORSO_HEIGHT)
            x = side * 0.0105
            u = math.asin(max(-0.98, min(0.98, x / rx)))
            points.append(surface_offset_co(u, z, 0.0040))
        add_surface_curve(
            parent_obj,
            f"Borde_Zipper_{'Izq' if side < 0 else 'Der'}",
            points,
            trim_mat,
            bevel_depth=0.0030,
        )

    # Dientes alternados a cada lado del cierre.
    for i in range(32):
        z = 0.050 + 0.017 * i
        side = -1 if i % 2 == 0 else 1
        rx = CHEST_RX + 0.015 * math.sin(math.pi * z / TORSO_HEIGHT)
        x = side * 0.0038
        u = math.asin(max(-0.98, min(0.98, x / rx)))
        bpy.ops.mesh.primitive_cube_add(
            size=1.0,
            location=surface_offset_co(u, z, 0.0052),
        )
        tooth = bpy.context.active_object
        tooth.name = f"Diente_Zipper_{i + 1:02d}"
        tooth.dimensions = (0.0045, 0.0035, 0.0060)
        tooth.data.materials.append(zipper_mat)
        tooth.parent = parent_obj
        bevel = tooth.modifiers.new(name="Redondeo_Diente", type='BEVEL')
        bevel.width = 0.0010
        bevel.segments = 2

    # Cursor y tope inferior del zipper.
    for name, z, dims in (
        ("Cursor_Zipper", 0.565, (0.014, 0.006, 0.020)),
        ("Tope_Inferior_Zipper", 0.039, (0.014, 0.005, 0.008)),
    ):
        rx = CHEST_RX + 0.015 * math.sin(math.pi * z / TORSO_HEIGHT)
        u = 0.0
        bpy.ops.mesh.primitive_cube_add(
            size=1.0,
            location=surface_offset_co(u, z, 0.0060),
        )
        obj = bpy.context.active_object
        obj.name = name
        obj.dimensions = dims
        obj.data.materials.append(zipper_mat)
        obj.parent = parent_obj
        bevel = obj.modifiers.new(name="Redondeo_Zipper", type='BEVEL')
        bevel.width = 0.0015
        bevel.segments = 3


# =====================================================================
# CORRECCIONES FINALES: HOMBROS ANATÓMICOS Y ZIPPER FRONTAL CORTO
# =====================================================================
def add_realistic_shoulders(parent_obj, mats):
    """Hombros finos y curvos, unidos de frente a espalda como en las fotos."""
    orange = mats['orange']
    reflective = mats['reflective']
    trim = mats['trim']

    for side in (-1, 1):
        along_count = 34
        across_count = 10
        y_front = -0.153
        y_back = 0.153
        verts = []
        faces = []
        inner_edge = []
        outer_edge = []

        def shoulder_profile(t, q):
            # Arco sobre el hombro: más alto en la parte superior y más bajo
            # donde se cose con los paneles delantero y posterior.
            arch = math.sin(math.pi * t) ** 0.82
            y = y_front + (y_back - y_front) * t
            inner_abs = 0.100 - 0.008 * arch
            outer_abs = 0.225 + 0.010 * arch
            x_abs = inner_abs + (outer_abs - inner_abs) * q
            z_center = 0.585 + 0.075 * arch
            lateral_drop = 0.018 * q ** 1.25
            z = z_center - lateral_drop
            # Curvatura textil muy leve, evitando el antiguo hombro prismático.
            y -= 0.004 * math.sin(math.pi * q) * math.sin(2.0 * math.pi * t)
            return (side * x_abs, y, z)

        for iy in range(along_count):
            t = iy / (along_count - 1)
            for ix in range(across_count):
                q = ix / (across_count - 1)
                verts.append(shoulder_profile(t, q))
            inner_edge.append(shoulder_profile(t, 0.0))
            outer_edge.append(shoulder_profile(t, 1.0))

        for iy in range(along_count - 1):
            for ix in range(across_count - 1):
                a = iy * across_count + ix
                b = a + across_count
                faces.append((a, b, b + 1, a + 1))

        side_name = 'Izq' if side < 0 else 'Der'
        mesh = bpy.data.meshes.new(f"Mesh_Hombro_Anatomico_{side_name}")
        mesh.from_pydata(verts, [], faces)
        mesh.update()
        panel = bpy.data.objects.new(f"Hombro_Anatomico_{side_name}", mesh)
        bpy.context.scene.collection.objects.link(panel)
        panel.data.materials.append(orange)
        panel.parent = parent_obj
        for poly in mesh.polygons:
            poly.use_smooth = True

        solidify = panel.modifiers.new("Espesor_Tela_Hombro", 'SOLIDIFY')
        solidify.thickness = 0.0022
        solidify.offset = 0.0
        bevel = panel.modifiers.new("Suavizado_Hombro", 'BEVEL')
        bevel.width = 0.0015
        bevel.segments = 3

        # Ribetes cosidos que siguen exactamente cuello y sisa.
        add_surface_curve(
            parent_obj,
            f"Costura_Cuello_Hombro_{side_name}",
            [(x, y - 0.0020, z + 0.0012) for x, y, z in inner_edge],
            trim,
            bevel_depth=0.0017,
        )
        add_surface_curve(
            parent_obj,
            f"Costura_Sisa_Hombro_{side_name}",
            [(x, y - 0.0020, z + 0.0012) for x, y, z in outer_edge],
            trim,
            bevel_depth=0.0017,
        )

        # Banda reflectiva vertical continua sobre el hombro, cerca del cuello
        # como en el chaleco fotografiado.
        band_verts = []
        band_faces = []
        for iy in range(along_count):
            t = iy / (along_count - 1)
            arch = math.sin(math.pi * t) ** 0.82
            inner_abs = 0.100 - 0.008 * arch
            outer_abs = 0.225 + 0.010 * arch
            for x_abs in (0.122, 0.166):
                q = (x_abs - inner_abs) / max(outer_abs - inner_abs, 1e-6)
                q = max(0.0, min(1.0, q))
                x, y, z = shoulder_profile(t, q)
                band_verts.append((x, y - 0.0028, z + 0.0020))
        for iy in range(along_count - 1):
            a = 2 * iy
            band_faces.append((a, a + 2, a + 3, a + 1))

        band_mesh = bpy.data.meshes.new(f"Mesh_Banda_Hombro_Real_{side_name}")
        band_mesh.from_pydata(band_verts, [], band_faces)
        band_mesh.update()
        band = bpy.data.objects.new(f"Banda_Hombro_Real_{side_name}", band_mesh)
        bpy.context.scene.collection.objects.link(band)
        band.data.materials.append(reflective)
        band.parent = parent_obj
        band_sol = band.modifiers.new("Espesor_Reflectivo_Hombro", 'SOLIDIFY')
        band_sol.thickness = 0.0010


def add_true_shoulder_bridges(parent_obj, mats):
    """Crea los dos hombros que unen físicamente frente y espalda.

    Cada puente nace exactamente sobre el borde superior delantero y termina
    en el borde superior posterior. Por eso no flota ni parece una cinta.
    """
    orange = mats['orange']
    reflective = mats['reflective']
    trim = mats['trim']
    z_join = TORSO_HEIGHT
    rx_top = CHEST_RX + 0.015 * math.sin(math.pi * z_join / TORSO_HEIGHT)

    def top_edge_point(side, front, x_abs):
        theta = math.asin(max(-0.98, min(0.98, x_abs / rx_top)))
        if front:
            u = side * theta
        else:
            u = math.pi - theta if side > 0 else -math.pi + theta
        return Vector(get_vertex_co(u, z_join))

    def bridge_point(side, t, x_abs):
        p_front = top_edge_point(side, True, x_abs)
        p_back = top_edge_point(side, False, x_abs)
        p = p_front.lerp(p_back, t)
        # Arco textil sobre el hombro, con caída algo mayor en el borde de sisa.
        lateral = max(0.0, min(1.0, (x_abs - 0.078) / (0.245 - 0.078)))
        p.z += (0.020 - 0.006 * lateral) * math.sin(math.pi * t) ** 0.85
        p.z += 0.0012
        return tuple(p)

    for side in (-1, 1):
        side_name = 'Izq' if side < 0 else 'Der'
        along_count = 30
        across_count = 18
        verts = []
        faces = []
        inner_edge = []
        outer_edge = []

        for iy in range(along_count):
            t = iy / (along_count - 1)
            # El borde interior acompaña el cuello frontal y posterior.
            inner_abs = 0.080 - 0.010 * t
            outer_abs = 0.245
            inner_edge.append(bridge_point(side, t, inner_abs))
            outer_edge.append(bridge_point(side, t, outer_abs))
            for ix in range(across_count):
                q = ix / (across_count - 1)
                x_abs = inner_abs + (outer_abs - inner_abs) * q
                verts.append(bridge_point(side, t, x_abs))

        for iy in range(along_count - 1):
            for ix in range(across_count - 1):
                a = iy * across_count + ix
                b = a + across_count
                faces.append((a, b, b + 1, a + 1))

        mesh = bpy.data.meshes.new(f"Mesh_Hombro_Completo_{side_name}")
        mesh.from_pydata(verts, [], faces)
        mesh.update()
        shoulder = bpy.data.objects.new(f"Hombro_Completo_{side_name}", mesh)
        bpy.context.scene.collection.objects.link(shoulder)
        shoulder.data.materials.append(orange)
        shoulder.parent = parent_obj
        for poly in mesh.polygons:
            poly.use_smooth = True

        solid = shoulder.modifiers.new("Espesor_Hombro", 'SOLIDIFY')
        solid.thickness = 0.0025
        solid.offset = 0.0
        bevel = shoulder.modifiers.new("Suavizado_Hombro", 'BEVEL')
        bevel.width = 0.0012
        bevel.segments = 3

        # Ribetes unidos a la tela en cuello y sisa.
        add_surface_curve(
            parent_obj,
            f"Ribete_Interior_Hombro_{side_name}",
            inner_edge,
            trim,
            bevel_depth=0.0017,
        )
        add_surface_curve(
            parent_obj,
            f"Ribete_Exterior_Hombro_{side_name}",
            outer_edge,
            trim,
            bevel_depth=0.0017,
        )

        # Continuación reflectiva sobre toda la superficie del hombro.
        band_verts = []
        band_faces = []
        band_inner = 0.085
        band_outer = 0.145
        for iy in range(along_count):
            t = iy / (along_count - 1)
            band_verts.append(bridge_point(side, t, band_inner))
            band_verts.append(bridge_point(side, t, band_outer))
        for iy in range(along_count - 1):
            a = 2 * iy
            band_faces.append((a, a + 2, a + 3, a + 1))

        band_mesh = bpy.data.meshes.new(f"Mesh_Reflectivo_Hombro_{side_name}")
        band_mesh.from_pydata(band_verts, [], band_faces)
        band_mesh.update()
        band = bpy.data.objects.new(f"Reflectivo_Hombro_{side_name}", band_mesh)
        bpy.context.scene.collection.objects.link(band)
        band.data.materials.append(reflective)
        band.parent = parent_obj
        band_solid = band.modifiers.new("Espesor_Reflectivo", 'SOLIDIFY')
        band_solid.thickness = 0.0010


def add_short_front_zipper(parent_obj, zipper_mat, trim_mat):
    """Zipper frontal realista que termina en la base del escote en V."""
    z_bottom = 0.036
    z_top = 0.425

    # Cintas textiles laterales más finas y cortas.
    for side in (-1, 1):
        points = []
        for i in range(48):
            z = z_bottom + (z_top - z_bottom) * i / 47.0
            rx = CHEST_RX + 0.015 * math.sin(math.pi * z / TORSO_HEIGHT)
            x = side * 0.0090
            u = math.asin(max(-0.98, min(0.98, x / rx)))
            points.append(surface_offset_co(u, z, 0.0042))
        add_surface_curve(
            parent_obj,
            f"Cinta_Zipper_Corta_{'Izq' if side < 0 else 'Der'}",
            points,
            trim_mat,
            bevel_depth=0.0025,
        )

    # Pares de dientes enfrentados e intercalados.
    teeth_count = 34
    for i in range(teeth_count):
        z = z_bottom + 0.010 + (z_top - z_bottom - 0.026) * i / (teeth_count - 1)
        for side in (-1, 1):
            rx = CHEST_RX + 0.015 * math.sin(math.pi * z / TORSO_HEIGHT)
            x = side * (0.0028 + (0.0007 if i % 2 == 0 else 0.0))
            u = math.asin(max(-0.98, min(0.98, x / rx)))
            bpy.ops.mesh.primitive_cube_add(
                size=1.0,
                location=surface_offset_co(u, z, 0.0055),
            )
            tooth = bpy.context.active_object
            tooth.name = f"Diente_Zipper_Corto_{i+1:02d}_{'I' if side < 0 else 'D'}"
            tooth.dimensions = (0.0042, 0.0030, 0.0045)
            tooth.data.materials.append(zipper_mat)
            tooth.parent = parent_obj
            bev = tooth.modifiers.new("Redondeo_Diente", 'BEVEL')
            bev.width = 0.0007
            bev.segments = 2

    # Cursor compacto en la base real del escote.
    slider_z = z_top - 0.006
    bpy.ops.mesh.primitive_cube_add(
        size=1.0,
        location=surface_offset_co(0.0, slider_z, 0.0065),
    )
    slider = bpy.context.active_object
    slider.name = "Cursor_Zipper_Corto"
    slider.dimensions = (0.014, 0.006, 0.018)
    slider.data.materials.append(zipper_mat)
    slider.parent = parent_obj
    slider_bevel = slider.modifiers.new("Redondeo_Cursor", 'BEVEL')
    slider_bevel.width = 0.0015
    slider_bevel.segments = 3

    # Tirador visible del cursor.
    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.0052,
        minor_radius=0.00115,
        major_segments=24,
        minor_segments=8,
        location=surface_offset_co(0.0, slider_z + 0.014, 0.0090),
        rotation=(math.radians(90), 0.0, 0.0),
    )
    pull = bpy.context.active_object
    pull.name = "Tirador_Zipper_Corto"
    pull.data.materials.append(zipper_mat)
    pull.parent = parent_obj

    bpy.ops.mesh.primitive_cube_add(
        size=1.0,
        location=surface_offset_co(0.0, z_bottom + 0.003, 0.0060),
    )
    stop = bpy.context.active_object
    stop.name = "Tope_Inferior_Zipper_Corto"
    stop.dimensions = (0.013, 0.005, 0.007)
    stop.data.materials.append(zipper_mat)
    stop.parent = parent_obj
    stop_bevel = stop.modifiers.new("Redondeo_Tope", 'BEVEL')
    stop_bevel.width = 0.0012
    stop_bevel.segments = 2

# =====================================================================
# CONSTRUCCIÓN DEL MODELO DENSITOMÉTRICO POR PANELES
# =====================================================================
def build_vest_mesh(mats):
    mesh = bpy.data.meshes.new("Mesh_Chaleco_Reflectivo")
    obj = bpy.data.objects.new("Chaleco_Reflectivo_TallaL", mesh)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    
    # Asignar Slots de Materiales en Orden
    obj.data.materials.append(mats['orange'])      # Index 0
    obj.data.materials.append(mats['reflective'])  # Index 1
    obj.data.materials.append(mats['trim'])        # Index 2
    obj.data.materials.append(mats['zipper'])      # Index 3

    bm = bmesh.new()
    
    Nu = 320  # Resolución angular alta: sisas y escotes sin efecto escalonado
    Nz = 180  # Resolución vertical alta para contornos continuos
    
    u_vals = [-math.pi + i * (2 * math.pi / Nu) for i in range(Nu)]
    z_vals = [j * (TORSO_HEIGHT / (Nz - 1)) for j in range(Nz)]
    
    vert_grid = {}
    
    # 1. Generar Vértices
    for j in range(Nz):
        z = z_vals[j]
        for i in range(Nu):
            u = u_vals[i]
            if is_vest_fabric(u, z):
                co = get_vertex_co(u, z)
                vert_grid[(i, j)] = bm.verts.new(co)
                
    bm.verts.ensure_lookup_table()
    
    # 2. Generar Caras Cuadrangulares (Quads)
    for j in range(Nz - 1):
        z_mid = 0.5 * (z_vals[j] + z_vals[j + 1])
        for i in range(Nu):
            i_next = (i + 1) % Nu
            u_mid = 0.5 * (u_vals[i] + u_vals[i_next])
            
            v00 = vert_grid.get((i, j))
            v10 = vert_grid.get((i_next, j))
            v11 = vert_grid.get((i_next, j + 1))
            v01 = vert_grid.get((i, j + 1))
            
            if v00 and v10 and v11 and v01:
                try:
                    face = bm.faces.new((v00, v10, v11, v01))
                    
                    # Determinar si la cara pertenece a Franja Reflectiva
                    is_refl = False
                    
                    # Bandas Horizontales (Inferior y Superior)
                    if (BAND_1_Z <= z_mid <= BAND_1_Z + BAND_WIDTH) or (BAND_2_Z <= z_mid <= BAND_2_Z + BAND_WIDTH):
                        is_refl = True
                    # Bandas Verticales sobre Hombros
                    elif z_mid > BAND_2_Z + BAND_WIDTH:
                        # Tira completa de hombro más ancha hacia el cuello.
                        # El borde exterior se conserva en 0.515 radianes.
                        band_center = 0.39
                        band_half = 0.125
                        if (abs(u_mid - band_center) < band_half or
                            abs(u_mid + band_center) < band_half or
                            abs((math.pi - u_mid) - band_center) < band_half or
                            abs((u_mid + math.pi) - band_center) < band_half):
                            is_refl = True
                            
                    if is_refl:
                        face.material_index = 1  # Reflectivo
                    else:
                        face.material_index = 0  # Naranja
                        
                except ValueError:
                    pass  # Evitar duplicados
                    
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    
    # 3. Los bordes conservan el material naranja. Los ribetes se modelan como
    #    tubos continuos independientes, evitando los antiguos cuadros/gradas.
            
    bm.to_mesh(mesh)
    bm.free()

    # 4. Detalles tridimensionales de confección.
    #    El centro queda abierto en V; no se agrega una platina frontal.
    add_edge_bindings(obj, mats)
    add_true_shoulder_bridges(obj, mats)
    add_short_front_zipper(obj, mats['zipper'], mats['trim'])

    # Modificador de Espesor
    mod_sol = obj.modifiers.new(name="Solidify", type='SOLIDIFY')
    mod_sol.thickness = TRIM_THICKNESS
    mod_sol.offset = 1.0

    mod_bevel = obj.modifiers.new(name="Acabado_Suave_Tela", type='BEVEL')
    mod_bevel.width = 0.0012
    mod_bevel.segments = 3
    mod_bevel.limit_method = 'ANGLE'

    # Sombreado Suave
    for poly in mesh.polygons:
        poly.use_smooth = True
        
    return obj

# =====================================================================
# ENTORNO DE ILUMINACIÓN Y VISTA DE MATERIALES
# =====================================================================
def setup_environment():
    # Luz Frontal
    bpy.ops.object.light_add(type='AREA', location=(0.8, -1.5, 1.2))
    light1 = bpy.context.active_object
    light1.data.energy = 350
    light1.data.size = 1.5
    light1.rotation_euler = (math.radians(65), 0, math.radians(25))

    # Luz de Relleno Espalda
    bpy.ops.object.light_add(type='AREA', location=(-0.8, 1.5, 1.0))
    light2 = bpy.context.active_object
    light2.data.energy = 200
    light2.data.size = 1.5
    
    # Cámara
    bpy.ops.object.camera_add(location=(0.0, -1.8, 0.38), rotation=(math.radians(85), 0, 0))
    bpy.context.scene.camera = bpy.context.active_object

    # Forzar vista de materiales en el visor 3D
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            for space in area.spaces:
                if space.type == 'VIEW_3D':
                    space.shading.type = 'MATERIAL'

# =====================================================================
# EJECUCIÓN PRINCIPAL
# =====================================================================
if __name__ == "__main__":
    clear_scene()
    materials = create_materials()
    chaleco = build_vest_mesh(materials)
    setup_environment()
    output_blend = r"C:\Users\Usuario\Documents\Codex\2026-08-04\mi\outputs\Chaleco_reflectivo_HOMBROS_REALES.blend"
    bpy.ops.wm.save_as_mainfile(filepath=output_blend)
    print("✅ Chaleco reflectivo generado con hombros anatómicos y zipper frontal corto.")
    print(f"✅ Guardado: {output_blend}")
