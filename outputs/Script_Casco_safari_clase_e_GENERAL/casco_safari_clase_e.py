"""Casco de proteccion tipo Safari Clase E, en milimetros.

Pegar en el Editor de Texto de Blender y ejecutar con Run Script.
La escena se limpia y se crea una carcasa amarilla, abierta por abajo.
No incluye arnes interior ni logotipo.
"""

import bpy
import math
from mathutils import Vector

# -----------------------------------------------------------------------------
# PARAMETROS MEDIDOS (mm). Blender trabajara en metros mediante MM.
# Ejes: X = ancho; Y = frente/atras (frente = -Y); Z = altura.
# -----------------------------------------------------------------------------
MM = 0.001
LARGO_TOTAL = 318 * MM
ANCHO_TOTAL = 272 * MM
ALTURA_TOTAL = 165 * MM
ALA_FRENTE = 45 * MM
ALA_LATERAL = 40 * MM
ALA_ATRAS = 48 * MM
GROSOR = 2.6 * MM                 # valor medio del rango 2.2--3.0 mm
LARGO_NERVIO = 180 * MM
ANCHO_NERVIO = 25 * MM
ALTURA_NERVIO = 12 * MM

# Ajustes geometricos del casquete y detalles, faciles de retocar.
ESPESOR_ALA = 3.0 * MM
ALTURA_BORDE_ALA = 8.0 * MM
ANCHO_BANDA_BASE = 8.0 * MM
N_SEGMENTOS = 96


def activar(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def aplicar(obj, nombre):
    activar(obj)
    bpy.ops.object.modifier_apply(modifier=nombre)


def asignar_amarillo(obj, mat):
    """Evita la ranura vacía que dejaban los booleanos en la carcasa."""
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    if hasattr(obj, "color"):
        obj.color = (1.0, 0.62, 0.0, 1.0)
    if hasattr(obj.data, "polygons"):
        for poligono in obj.data.polygons:
            poligono.material_index = 0


def limpiar_escena():
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)


def material_amarillo():
    """HDPE amarillo uniforme, igual en exterior, borde e interior."""
    mat = bpy.data.materials.new("HDPE_amarillo_seguridad")
    mat.diffuse_color = (1.0, 0.63, 0.0, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.62, 0.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.27
    bsdf.inputs["Metallic"].default_value = 0.0
    return mat


def perfil_oval(t, rx, ry_frente, ry_atras):
    """Perimetro ovalado con proyeccion frontal y trasera distintas."""
    x = rx * math.cos(t)
    y = (ry_atras if math.sin(t) >= 0 else ry_frente) * math.sin(t)
    return x, y


def crear_ala(rx_base, ry_frente_base, ry_atras_base, mat):
    """Ala continua, ligeramente inclinada y redondeada, sin agujeros."""
    verts, caras = [], []
    for i in range(N_SEGMENTOS):
        t = 2 * math.pi * i / N_SEGMENTOS
        # Contorno interior: enrasado con la pared; exterior: medidas solicitadas.
        xi, yi = perfil_oval(t, rx_base, ry_frente_base, ry_atras_base)
        # El contorno externo conserva exactamente las cotas maximas indicadas:
        # 272 mm de ancho y 318 mm de largo frente--atras.
        xo = (rx_base + ALA_LATERAL) * math.cos(t)
        if math.sin(t) >= 0:
            yo = (ry_atras_base + ALA_ATRAS) * math.sin(t)
        else:
            yo = (ry_frente_base + ALA_FRENTE) * math.sin(t)
        # Visera safari: la parte frontal cae y se curva en sentido transversal.
        # Es el quiebre visible entre el casquete y el borde extendido de la foto.
        frente = max(0.0, -math.sin(t))
        lateral = abs(math.cos(t))
        # La raíz frontal asciende y el borde baja: perfil de visera curvado,
        # claramente visible desde el lateral, no un disco plano.
        z_i = ALTURA_BORDE_ALA + 6.0 * MM * frente
        z_o = ESPESOR_ALA - 3.5 * MM * frente - 0.8 * MM * lateral
        verts += [(xi, yi, z_i), (xo, yo, z_o),
                  (xi, yi, z_i - ESPESOR_ALA), (xo, yo, 0.0)]
    for i in range(N_SEGMENTOS):
        j = (i + 1) % N_SEGMENTOS
        a, b = 4 * i, 4 * j
        caras += [(a, b, b + 1, a + 1),       # superior
                  (a + 2, a + 3, b + 3, b + 2), # inferior
                  (a + 1, b + 1, b + 3, a + 3), # canto externo
                  (a, a + 2, b + 2, b)]        # union al casco
    mesh = bpy.data.meshes.new("Malla_Ala")
    mesh.from_pydata(verts, [], caras)
    ala = bpy.data.objects.new("Ala_perimetral", mesh)
    bpy.context.collection.objects.link(ala)
    bevel = ala.modifiers.new("Cantos_redondeados", "BEVEL")
    bevel.width = 2.2 * MM
    bevel.segments = 3
    aplicar(ala, bevel.name)
    asignar_amarillo(ala, mat)
    for p in ala.data.polygons:
        p.use_smooth = True
    return ala


def crear_casquete(rx, ry, mat):
    """Domo eliptico abierto inferiormente con espesor real."""
    # Centro alto: deja una falda corta, como en las fotos de referencia.
    radio_z = ALTURA_TOTAL - ALTURA_NERVIO - ALTURA_BORDE_ALA
    centro_z = ALTURA_BORDE_ALA
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48,
                                         radius=1.0, location=(0, 0, centro_z))
    casco = bpy.context.object
    casco.name = "Casquete_exterior"
    casco.scale = (rx, ry, radio_z)
    activar(casco)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    # Elimina la mitad inferior de la esfera: queda un casquete abierto por abajo.
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -radio_z / 2))
    cortador = bpy.context.object
    cortador.name = "Cortador_inferior_temporal"
    cortador.dimensions = (LARGO_TOTAL * 2, LARGO_TOTAL * 2, radio_z)
    activar(cortador)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    mod = casco.modifiers.new("Apertura_inferior", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cortador
    aplicar(casco, mod.name)
    bpy.data.objects.remove(cortador, do_unlink=True)

    solido = casco.modifiers.new("Espesor_2_6mm", "SOLIDIFY")
    solido.thickness = GROSOR
    solido.offset = -1.0
    solido.use_even_offset = True
    aplicar(casco, solido.name)
    bevel = casco.modifiers.new("Redondeo", "BEVEL")
    bevel.width = 1.0 * MM
    bevel.segments = 2
    aplicar(casco, bevel.name)
    asignar_amarillo(casco, mat)
    for p in casco.data.polygons:
        p.use_smooth = True
    return casco, centro_z, radio_z


def z_domo(y, ry, cz, rz):
    """Cota de la superficie del domo para x=0."""
    q = max(0.0, 1.0 - (y / ry) ** 2)
    return cz + rz * math.sqrt(q)


def crear_nervio(ry, cz, rz, mat):
    """Nervio central ancho, integrado sobre la curvatura del casquete."""
    ys = [(-LARGO_NERVIO / 2) + LARGO_NERVIO * i / 32 for i in range(33)]
    xs = [-ANCHO_NERVIO / 2, -ANCHO_NERVIO * 0.26, 0,
          ANCHO_NERVIO * 0.26, ANCHO_NERVIO / 2]
    verts = []
    for y in ys:
        base = z_domo(y, ry, cz, rz)
        for x in xs:
            # Se funde con el domo en los laterales; cumbre 12 mm sobre este.
            altura = ALTURA_NERVIO * max(0.0, 1.0 - (x / (ANCHO_NERVIO / 2)) ** 2)
            # Reduccion progresiva en los extremos del nervio.
            extremo = min(1.0, (LARGO_NERVIO / 2 - abs(y)) / (18 * MM))
            verts.append((x, y, base + altura * extremo))
    caras = []
    for fila in range(len(ys) - 1):
        for col in range(len(xs) - 1):
            a = fila * len(xs) + col
            caras.append((a, a + len(xs), a + len(xs) + 1, a + 1))
    mesh = bpy.data.meshes.new("Malla_Nervio_Central")
    mesh.from_pydata(verts, [], caras)
    obj = bpy.data.objects.new("Nervio_central_180x25x12mm", mesh)
    bpy.context.collection.objects.link(obj)
    solido = obj.modifiers.new("Espesor_nervio", "SOLIDIFY")
    solido.thickness = 1.2 * MM
    solido.offset = -1
    aplicar(obj, solido.name)
    bevel = obj.modifiers.new("Bordes_suaves", "BEVEL")
    bevel.width = 2.0 * MM
    bevel.segments = 3
    aplicar(obj, bevel.name)
    asignar_amarillo(obj, mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def crear_nervaduras_laterales(rx, ry, cz, rz, mat):
    """Cuatro nervaduras verticales decorativas visibles en el Safari."""
    for lado in (-1, 1):
        for y in (-45 * MM, 45 * MM):
            # Una curva biselada queda limpia y permite ver las nervaduras en render.
            curva = bpy.data.curves.new("Nervadura_lateral", "CURVE")
            curva.dimensions = "3D"
            curva.resolution_u = 12
            curva.bevel_depth = 3.2 * MM
            curva.bevel_resolution = 3
            spline = curva.splines.new("BEZIER")
            spline.bezier_points.add(2)
            x = lado * rx * 0.82
            for i, z_factor in enumerate((0.05, 0.45, 0.82)):
                p = spline.bezier_points[i]
                # Se acerca al centro al subir para conservar la forma del casco.
                px = x * (1.0 - z_factor * 0.42)
                py = y
                # La nervadura queda sobre la superficie eliptica, no atravesandola.
                superficie = cz + rz * math.sqrt(max(
                    0.0, 1.0 - (px / rx) ** 2 - (py / ry) ** 2))
                p.co = (px, py, superficie + 1.2 * MM)
                p.handle_left_type = p.handle_right_type = "AUTO"
            obj = bpy.data.objects.new("Nervadura_lateral", curva)
            bpy.context.collection.objects.link(obj)
            asignar_amarillo(obj, mat)


def crear_borde_interior_y_anclajes(rx, ry, mat):
    """Borde interno y seis pestañas de fijación del arnés, todos moldeados.

    El casco sigue siendo hueco: estos detalles no cierran la abertura ni forman
    un arnés textil; son únicamente las piezas amarillas visibles en la foto.
    """
    curva = bpy.data.curves.new("Borde_interior_continuo", "CURVE")
    curva.dimensions = "3D"
    curva.resolution_u = 16
    curva.bevel_depth = 2.7 * MM
    curva.bevel_resolution = 3
    spline = curva.splines.new("POLY")
    spline.points.add(N_SEGMENTOS - 1)
    for i, punto in enumerate(spline.points):
        t = 2 * math.pi * i / N_SEGMENTOS
        # El borde está hacia dentro y encima de la abertura, como en referencia.
        x = (rx - 5.5 * MM) * math.cos(t)
        y = (ry - 5.5 * MM) * math.sin(t)
        punto.co = (x, y, 13.0 * MM, 1.0)
    spline.use_cyclic_u = True
    borde = bpy.data.objects.new("Borde_interior_moldeado", curva)
    bpy.context.collection.objects.link(borde)
    asignar_amarillo(borde, mat)

    # Seis lengüetas/soportes que se ven dentro de la carcasa. Sin cinchas.
    for indice, grados in enumerate((18, 75, 135, 198, 255, 315)):
        t = math.radians(grados)
        x = (rx - 7.0 * MM) * math.cos(t)
        y = (ry - 7.0 * MM) * math.sin(t)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, 16.5 * MM),
                                        rotation=(0, 0, t + math.pi / 2))
        lug = bpy.context.object
        lug.name = f"Anclaje_interior_{indice + 1}"
        # x local = tangente; y local = radial. La pieza se dirige hacia dentro.
        lug.dimensions = (18 * MM, 7 * MM, 10 * MM)
        activar(lug)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        bevel = lug.modifiers.new("Redondeo_anclaje", "BEVEL")
        bevel.width = 2.0 * MM
        bevel.segments = 3
        aplicar(lug, bevel.name)
        asignar_amarillo(lug, mat)
        for p in lug.data.polygons:
            p.use_smooth = True


def crear_casco_safari():
    limpiar_escena()
    mat = material_amarillo()
    # El casquete termina donde comienza el ala, para respetar las dimensiones finales.
    rx = ANCHO_TOTAL / 2 - ALA_LATERAL
    ry_frente = LARGO_TOTAL / 2 - ALA_FRENTE
    ry_atras = LARGO_TOTAL / 2 - ALA_ATRAS
    ry = (ry_frente + ry_atras) / 2
    crear_ala(rx, ry_frente, ry_atras, mat)
    _, cz, rz = crear_casquete(rx, ry, mat)
    crear_nervio(ry, cz, rz, mat)
    crear_nervaduras_laterales(rx, ry, cz, rz, mat)
    crear_borde_interior_y_anclajes(rx, ry, mat)

    # Colecciona el resultado para manipularlo facilmente.
    coleccion = bpy.data.collections.new("Casco_Safari_Clase_E")
    bpy.context.scene.collection.children.link(coleccion)
    for obj in list(bpy.context.scene.objects):
        if obj.name != coleccion.name:
            for col in list(obj.users_collection):
                col.objects.unlink(obj)
            coleccion.objects.link(obj)

    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.length_unit = "MILLIMETERS"


crear_casco_safari()
