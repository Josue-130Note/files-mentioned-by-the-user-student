"""
KLEINER DIELECTRICO - generador paramétrico para Blender 4.3+

Modelo basado en las 11 fotografías suministradas el 24-08-2026.
Ejes: +X punta, -X talón, +Y lado izquierdo, +Z arriba.
Unidades: metros. Longitud aproximada exterior: 0.31 m.

Ejecutar desde Blender:
  blender --background --python kleiner_dielectrico_modelo.py

El script crea mallas editables, materiales, cámaras, luces, guarda un .blend
y genera tres vistas PNG en la misma carpeta del script.
"""

import bpy
import math
import os
from mathutils import Vector


# -----------------------------------------------------------------------------
# Configuración
# -----------------------------------------------------------------------------

ROOT = os.path.dirname(os.path.abspath(__file__))
BLEND_PATH = os.path.join(ROOT, "KLEINER_DIELECTRICO_FINAL.blend")
TAU = math.tau


def limpiar_escena():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials,
                       bpy.data.cameras, bpy.data.lights):
        for block in list(datablocks):
            if block.users == 0:
                datablocks.remove(block)


def coleccion(nombre):
    col = bpy.data.collections.get(nombre)
    if col is None:
        col = bpy.data.collections.new(nombre)
        bpy.context.scene.collection.children.link(col)
    return col


def mover_a_coleccion(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def material(nombre, color, roughness=.55, metallic=0.0):
    mat = bpy.data.materials.get(nombre) or bpy.data.materials.new(nombre)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    bsdf = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf is None:
        bsdf = mat.node_tree.nodes.new('ShaderNodeBsdfPrincipled')
    salida = next((n for n in mat.node_tree.nodes if n.type == 'OUTPUT_MATERIAL'), None)
    if salida is None:
        salida = mat.node_tree.nodes.new('ShaderNodeOutputMaterial')
    # Blender 5.2 puede inicializar un material sin enlace de superficie.
    for enlace in list(mat.node_tree.links):
        if enlace.to_node == salida and enlace.to_socket == salida.inputs['Surface']:
            mat.node_tree.links.remove(enlace)
    mat.node_tree.links.new(bsdf.outputs['BSDF'], salida.inputs['Surface'])
    bsdf.inputs['Base Color'].default_value = (*color, 1)
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Metallic'].default_value = metallic
    return mat


def crear_materiales():
    return {
        'goma': material('Goma negra mate', (0.018, .015, .013), .78),
        'goma_clara': material('Goma puntera', (.038, .035, .032), .88),
        'cuero_cafe': material('Cuero nobuck cafe', (.20, .095, .045), .82),
        'cuero_oscuro': material('Cuero cafe oscuro', (.085, .040, .025), .60),
        'textil': material('Textil negro', (.020, .018, .017), .95),
        'textil_cafe': material('Textil exterior cafe', (.115, .055, .030), .96),
        'forro': material('Forro negro', (.012, .016, .017), 1.0),
        'amarillo': material('Acento amarillo', (.95, .47, .015), .48),
        'naranja': material('Insertos naranja', (.96, .22, .035), .70),
        'metal': material('Herrajes bronce', (.18, .105, .055), .28, .72),
        'cordon': material('Cordon cafe', (.075, .027, .016), .92),
        'hilo': material('Hilo beige', (.69, .52, .34), .64),
        'hilo_cafe': material('Hilo cafe industrial', (.20, .075, .030), .72),
        'blanco': material('Marca blanca', (.82, .82, .76), .52),
    }


def mesh_obj(nombre, verts, faces, mat, col, bevel=0.0, smooth=True):
    me = bpy.data.meshes.new(nombre + '_MESH')
    me.from_pydata(verts, [], faces)
    me.update()
    obj = bpy.data.objects.new(nombre, me)
    col.objects.link(obj)
    if mat:
        obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new('Bisel suave', 'BEVEL')
        mod.width = bevel
        mod.segments = 2
        mod.limit_method = 'ANGLE'
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return obj


def loft(nombre, estaciones, mat, col, n=40, bevel=.0015, fase=0.0):
    """Volumen elíptico por estaciones (x, semiancho, z_centro, semialto)."""
    verts = []
    for x, w, zc, h in estaciones:
        for j in range(n):
            a = fase + TAU*j/n
            # sección más cuadrada en la base y suavemente domada arriba
            y = w * math.copysign(abs(math.cos(a))**.82, math.cos(a))
            z = zc + h * math.copysign(abs(math.sin(a))**.92, math.sin(a))
            verts.append((x, y, z))
    faces = []
    faces.append(tuple(range(n-1, -1, -1)))
    for i in range(len(estaciones)-1):
        for j in range(n):
            k = (j+1) % n
            faces.append((i*n+j, i*n+k, (i+1)*n+k, (i+1)*n+j))
    faces.append(tuple((len(estaciones)-1)*n+j for j in range(n)))
    return mesh_obj(nombre, verts, faces, mat, col, bevel)


def suela_bloque(nombre, estaciones, mat, col, bevel=.002):
    """Bloque longitudinal con fondo y tapa planos; evita volúmenes tipo salchicha."""
    # estaciones: (x, semiancho, z_inferior, z_superior)
    verts=[]
    for x,w,zb,zt in estaciones:
        verts.extend([(x,-w,zb),(x,w,zb),(x,w,zt),(x,-w,zt)])
    faces=[]; n=len(estaciones)
    faces.append((3,2,1,0))
    for i in range(n-1):
        a=i*4;b=(i+1)*4
        faces.extend([(a,b,b+1,a+1), (a+1,b+1,b+2,a+2),
                      (a+2,b+2,b+3,a+3), (a+3,b+3,b,a)])
    k=(n-1)*4; faces.append((k,k+1,k+2,k+3))
    return mesh_obj(nombre,verts,faces,mat,col,bevel,False)


def panel_acolchado(nombre, estaciones, mat, col, bevel=.0015):
    """Cinta cerrada: (x, semiancho, z, espesor); ideal para lengüeta/plantilla."""
    verts=[]
    for x,w,z,e in estaciones:
        verts.extend([(x,-w,z-e/2),(x,w,z-e/2),(x,w,z+e/2),(x,-w,z+e/2)])
    faces=[]; n=len(estaciones)
    faces.append((3,2,1,0))
    for i in range(n-1):
        a=i*4;b=(i+1)*4
        faces.extend([(a,b,b+1,a+1),(a+1,b+1,b+2,a+2),
                      (a+2,b+2,b+3,a+3),(a+3,b+3,b,a)])
    k=(n-1)*4;faces.append((k,k+1,k+2,k+3))
    return mesh_obj(nombre,verts,faces,mat,col,bevel,True)


def cubierta_arqueada(nombre, estaciones, mat, col, pasos=22, espesor=.0018):
    """Piel superior continua entre ambos costados: (x, ancho, zc, altura)."""
    verts=[]
    for x,w,zc,h in estaciones:
        for j in range(pasos):
            a=math.pi*j/(pasos-1)
            verts.append((x,w*math.cos(a),zc+h*math.sin(a)))
    faces=[]
    for i in range(len(estaciones)-1):
        for j in range(pasos-1):
            a=i*pasos+j;b=a+pasos
            faces.append((a,a+1,b+1,b))
    obj=mesh_obj(nombre,verts,faces,mat,col,0,True)
    sol=obj.modifiers.new('Espesor textil','SOLIDIFY');sol.thickness=espesor;sol.offset=0
    bis=obj.modifiers.new('Borde suave','BEVEL');bis.width=.0007;bis.segments=2
    return obj


def lengueta_volumen(nombre, estaciones, mat, col, pasos=24):
    """Volumen acolchado siguiendo una línea inclinada: (x,z,ancho,semigrosor)."""
    centers=[Vector((x,0,z)) for x,z,w,t in estaciones]
    verts=[]
    for i,(x,z,w,t) in enumerate(estaciones):
        if i==0: tang=(centers[1]-centers[0]).normalized()
        elif i==len(estaciones)-1: tang=(centers[-1]-centers[-2]).normalized()
        else: tang=(centers[i+1]-centers[i-1]).normalized()
        normal=Vector((-tang.z,0,tang.x)).normalized()
        lateral=Vector((0,1,0))
        for j in range(pasos):
            a=TAU*j/pasos
            p=centers[i]+lateral*(w*math.cos(a))+normal*(t*math.sin(a))
            verts.append(tuple(p))
    faces=[tuple(range(pasos-1,-1,-1))]
    for i in range(len(estaciones)-1):
        for j in range(pasos):
            k=(j+1)%pasos;a=i*pasos+j;b=(i+1)*pasos+j
            faces.append((a,i*pasos+k,(i+1)*pasos+k,b))
    faces.append(tuple((len(estaciones)-1)*pasos+j for j in range(pasos)))
    return mesh_obj(nombre,verts,faces,mat,col,.0013,True)


def ojal_anular(nombre, loc, mat, col, major=.0031, minor=.00085):
    bpy.ops.mesh.primitive_torus_add(major_radius=major,minor_radius=minor,
                                     major_segments=28,minor_segments=10,
                                     location=loc,rotation=(math.pi/2,0,0))
    o=bpy.context.object;o.name=nombre;mover_a_coleccion(o,col);o.data.materials.append(mat)
    for p in o.data.polygons:p.use_smooth=True
    return o


def prisma(nombre, puntos_xy, z0, altura, mat, col, bevel=.0015):
    n = len(puntos_xy)
    verts = [(x,y,z0) for x,y in puntos_xy] + [(x,y,z0+altura) for x,y in puntos_xy]
    faces = [tuple(range(n-1,-1,-1)), tuple(range(n,2*n))]
    for i in range(n):
        j=(i+1)%n
        faces.append((i,j,n+j,n+i))
    return mesh_obj(nombre, verts, faces, mat, col, bevel, False)


def taco_rotado(nombre, x, y, ancho, largo, angulo, z, altura, mat, col, forma='rect'):
    hw, hl = ancho/2, largo/2
    formas = {
        'rect':[(-hl,-hw),(hl,-hw),(hl,hw),(-hl,hw)],
        'trapecio':[(-hl,-hw*.70),(hl,-hw),(hl,hw),(-hl,hw*.70)],
        'punta':[(-hl,-hw*.70),(hl*.72,-hw),(hl,0),(hl*.72,hw),(-hl,hw*.70)],
        'rombo':[(-hl,0),(0,-hw),(hl,0),(0,hw)],
    }
    a=math.radians(angulo); ca,sa=math.cos(a),math.sin(a)
    pts=[]
    for px,py in formas[forma]:
        pts.append((x+px*ca-py*sa, y+px*sa+py*ca))
    return prisma(nombre,pts,z,altura,mat,col,.0014)


def curva(nombre, puntos, mat, col, grosor=.0012, bevel_res=3, cyclic=False):
    cu=bpy.data.curves.new(nombre+'_CURVE','CURVE')
    cu.dimensions='3D'; cu.resolution_u=2
    cu.bevel_depth=grosor; cu.bevel_resolution=bevel_res
    sp=cu.splines.new('BEZIER'); sp.bezier_points.add(len(puntos)-1)
    for bp,p in zip(sp.bezier_points,puntos):
        bp.co=p; bp.handle_left_type='AUTO'; bp.handle_right_type='AUTO'
    sp.use_cyclic_u=cyclic
    obj=bpy.data.objects.new(nombre,cu); col.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def uv_esfera(nombre, loc, escala, mat, col, segmentos=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segmentos, ring_count=16, location=loc)
    o=bpy.context.object; o.name=nombre; o.scale=escala
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    mover_a_coleccion(o,col); o.data.materials.append(mat)
    for p in o.data.polygons:p.use_smooth=True
    return o


def cilindro(nombre, loc, radio, profundidad, mat, col, rot=(0,0,0), vertices=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=radio,depth=profundidad,
                                       location=loc,rotation=rot)
    o=bpy.context.object;o.name=nombre;mover_a_coleccion(o,col);o.data.materials.append(mat)
    b=o.modifiers.new('Bisel','BEVEL');b.width=min(radio*.18,.001);b.segments=2
    return o


def panel_lateral(nombre, puntos_xz, lado, y_func, espesor, mat, col, bevel=.001):
    """Panel vertical levemente curvo, pegado al costado del volumen."""
    n=len(puntos_xz); verts=[]
    for x,z in puntos_xz:
        y=lado*(y_func(x,z)+.0007)
        verts.append((x,y,z))
    for x,z in puntos_xz:
        y=lado*(y_func(x,z)+.0007+espesor)
        verts.append((x,y,z))
    if lado>0:
        faces=[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]
    else:
        faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
    for i in range(n):
        j=(i+1)%n;faces.append((i,j,n+j,n+i))
    return mesh_obj(nombre,verts,faces,mat,col,bevel,True)


# -----------------------------------------------------------------------------
# Suela basada en la fotografía inferior
# -----------------------------------------------------------------------------

def ancho_suela(x):
    claves=[(-.154,.036),(-.135,.046),(-.095,.050),(-.045,.046),(0,.045),
            (.045,.053),(.090,.058),(.130,.052),(.154,.032)]
    for (x0,w0),(x1,w1) in zip(claves,claves[1:]):
        if x0<=x<=x1:
            t=(x-x0)/(x1-x0);return w0*(1-t)+w1*t
    return claves[0][1] if x<claves[0][0] else claves[-1][1]


def crear_suela(m, cols):
    # Dos bloques unidos, de costado continuo. Fondo/tapa planos y tacos embebidos.
    perfil=[(-.154,.031),(-.145,.044),(-.115,.050),(-.075,.050),(-.035,.046),
            (.005,.045),(.045,.053),(.090,.058),(.130,.052),(.154,.031)]
    outsole=[(x,w,.000,.018+(0.003 if x<-.070 else 0)) for x,w in perfil]
    base=suela_bloque('OUTSOLE_BASE_INTEGRADA',outsole,m['goma'],cols['SUELA'],.0023)
    mid=[(x,w-.0015,.016+(0.003 if x<-.070 else 0),.036+(0.004 if x<-.070 else 0)) for x,w in perfil]
    suela_bloque('MIDSOLE_CONTINUA',mid,m['goma_clara'],cols['SUELA'],.0020)
    # Nervaduras perimetrales visibles.
    for dz in (0,.0045,.0085):
        pts=[]
        for x in [(-.150+i*.008) for i in range(38)]:
            pts.append((x,-ancho_suela(x)+.0008,.021+dz+(.004 if x<-.06 else 0)))
        curva('NERVIO_LATERAL_EXT_'+str(dz),pts,m['goma_clara'],cols['SUELA'],.0011,2)
        curva('NERVIO_LATERAL_INT_'+str(dz),[(x,-y,z) for x,y,z in pts],m['goma_clara'],cols['SUELA'],.0011,2)

    # Tacos: distribución observada, no una cuadrícula genérica.
    datos=[
      (-.140,-.023,.021,.021,-30,'trapecio'),(-.140,.023,.021,.021,30,'trapecio'),
      (-.112,-.034,.021,.024,-18,'punta'),(-.112,.034,.021,.024,18,'punta'),
      (-.080,-.035,.018,.025,12,'trapecio'),(-.080,.035,.018,.025,-12,'trapecio'),
      (-.044,-.033,.017,.023,-8,'punta'),(-.044,.033,.017,.023,8,'punta'),
      (-.005,-.032,.016,.023,15,'trapecio'),(-.005,.032,.016,.023,-15,'trapecio'),
      (.034,-.039,.018,.025,-18,'punta'),(.034,.039,.018,.025,18,'punta'),
      (.070,-.041,.018,.024,-25,'trapecio'),(.070,.041,.018,.024,25,'trapecio'),
      (.104,-.036,.020,.023,-33,'punta'),(.104,.036,.020,.023,33,'punta'),
      (.135,-.022,.022,.021,-42,'trapecio'),(.135,.022,.022,.021,42,'trapecio')]
    for i,(x,y,w,l,a,forma) in enumerate(datos):
        taco_rotado(f'TACO_PERIMETRAL_{i:02d}',x,y,w,l,a,-.007,.009,m['goma'],cols['HUELLA'],forma)
    centro=[(-.110,-.014,.018,.023,22,'rombo'),(-.105,.016,.018,.023,-22,'rombo'),
            (-.066,-.017,.018,.025,-12,'punta'),(-.060,.017,.018,.025,12,'punta'),
            (-.020,-.016,.017,.023,18,'trapecio'),(-.012,.017,.017,.023,-18,'trapecio'),
            (.032,-.019,.019,.024,-20,'rombo'),(.039,.019,.019,.024,20,'rombo'),
            (.078,-.019,.019,.022,15,'punta'),(.082,.020,.019,.022,-15,'punta'),
            (.116,-.016,.019,.021,-10,'trapecio'),(.120,.017,.019,.021,10,'trapecio')]
    for i,(x,y,w,l,a,forma) in enumerate(centro):
        taco_rotado(f'TACO_CENTRAL_{i:02d}',x,y,w,l,a,-.0065,.0085,m['goma'],cols['HUELLA'],forma)
    for i,(x,y) in enumerate([(-.128,0),(-.090,-.027),(-.052,.027),(-.010,-.026),
                              (.030,.027),(.070,-.027),(.110,.026)]):
        cilindro(f'PIVOTE_{i:02d}',(x,y,-.003),.0047,.008,m['goma'],cols['HUELLA'])
    inserts=[(-.100,-.029,.014,.022,-20),(-.060,.026,.015,.024,18),
             (-.018,-.027,.016,.025,-12),(.035,.027,.015,.022,20),
             (.078,-.027,.016,.024,-18),(.112,.027,.014,.020,24)]
    for i,(x,y,w,l,a) in enumerate(inserts):
        taco_rotado(f'INSERTO_NARANJA_{i:02d}',x,y,w*.88,l*.90,a,-.0068,.0088,m['naranja'],cols['HUELLA'],'trapecio')
    # Placa central KLEINER.
    taco_rotado('PLACA_KLEINER',.000,0,.022,.038,0,-.0068,.0088,m['naranja'],cols['HUELLA'],'trapecio')
    return base


# -----------------------------------------------------------------------------
# Empeine, puntera y caña
# -----------------------------------------------------------------------------

def ancho_upper(x,z):
    # Aproximación del costado exterior del cuerpo.
    w=ancho_suela(x)-.006
    if z>.080: w*=.78
    elif z>.055: w*=.88
    return max(.020,w)


def crear_cuerpo(m,cols):
    # Horma visible: pala y empeine, no llega al cuello para mantener abertura real.
    est=[(-.132,.033,.050,.018),(-.110,.041,.052,.022),(-.075,.044,.057,.026),
         (-.035,.041,.064,.031),(.010,.041,.061,.030),(.050,.047,.055,.027),
         (.090,.048,.049,.024),(.125,.041,.044,.020),(.148,.026,.042,.015)]
    loft('CUERPO_BASE_EMPEINE',est,m['cuero_cafe'],cols['EMPEINE'],44,.0014)

    # Puntera envolvente de caucho, ancha y alta como en vistas frontal/lateral.
    toe=[(.100,.049,.050,.025),(.126,.043,.050,.025),(.149,.027,.048,.021),(.156,.014,.045,.016)]
    loft('PUNTERA_CAUCHO_ENVOLVENTE',toe,m['goma_clara'],cols['EMPEINE'],44,.0018)
    # Línea posterior de la puntera.
    for lado in (-1,1):
        curva('COSTURA_PUNTERA_'+str(lado),[(.095,lado*.046,.039),(.100,lado*.048,.054),(.108,lado*.044,.069)],
              m['hilo'],cols['COSTURAS'],.00055,1)

    # Caña alta, construida por tres volúmenes acolchados y dejando la boca abierta.
    # Laterales oscuros.
    cana=[(-.132,.076),(-.112,.071),(-.078,.073),(-.056,.091),(-.063,.126),(-.086,.143),
          (-.121,.141),(-.145,.120),(-.151,.091)]
    for lado in (-1,1):
        panel_lateral('CANA_CUERO_'+str(lado),cana,lado,ancho_upper,.004,m['cuero_oscuro'],cols['CANA'],.0018)
    # Collar auténtico en U: rodea talón y cuartos, abierto hacia la lengüeta.
    collar_pts=[]
    for i in range(33):
        a=math.radians(-112 + i*(224/32))
        x=-.111-.040*math.cos(a); y=.035*math.sin(a)
        z=.130+.006*math.cos(a)
        collar_pts.append((x,y,z))
    curva('COLLAR_U_ACOLCHADO',collar_pts,m['cuero_oscuro'],cols['CANA'],.007,4,False)
    curva('BORDE_U_FORRO_INTERIOR',[(x,y*.78,z-.001) for x,y,z in collar_pts],m['forro'],cols['CANA'],.0032,3,False)

    # Acento amarillo lateral en V.
    for lado in (-1,1):
        y=lado*(ancho_upper(-.105,.103)+.006)
        curva('ACENTO_AMARILLO_'+str(lado),[(-.142,y,.096),(-.118,y,.101),(-.073,y,.115)],
              m['amarillo'],cols['PANELES'],.0027,2)

    # Tirador unido a la nueva envolvente trasera industrial.
    curva('TIRADOR_TRASERO',[(-.146,0,.101),(-.159,0,.116),(-.145,0,.126)],m['textil'],cols['CANA'],.0032,2)

    # Forros interiores: plantilla, pala/empeine, cuartos y talón.
    panel_acolchado('PLANTILLA_INTERIOR',[
        (-.132,.026,.040,.003),(-.090,.034,.041,.003),(-.040,.036,.043,.003),
        (.020,.036,.044,.003),(.070,.039,.043,.003),(.112,.032,.042,.003)],m['forro'],cols['FORRO'],.0008)
    for lado in (-1,1):
        cuarto=[(-.142,.054),(-.126,.047),(-.088,.052),(-.063,.076),(-.069,.116),
                (-.090,.127),(-.124,.126),(-.146,.103)]
        panel_lateral('FORRO_CUARTO_'+str(lado),cuarto,lado,lambda x,z:.026,.0018,m['forro'],cols['FORRO'],.0008)
        pala=[(-.061,.050),(-.020,.051),(.026,.050),(.070,.046),(.093,.050),
              (.071,.064),(.028,.073),(-.018,.079),(-.057,.071)]
        panel_lateral('FORRO_PALA_EMPEINE_'+str(lado),pala,lado,lambda x,z:.029,.0016,m['forro'],cols['FORRO'],.0008)
    curva('FORRO_TALON_U',[(-.080,-.026,.111),(-.115,-.030,.122),(-.147,0,.120),
                            (-.115,.030,.122),(-.080,.026,.111)],m['forro'],cols['FORRO'],.0045,3,False)


def crear_cobertura_exterior(m,cols):
    """Cobertura industrial limpia: una garganta, dos cuartos y contrafuerte envolvente."""
    # La capellada café ya es CUERPO_BASE_EMPEINE; no se duplica su superficie.
    # Única garganta textil, ligeramente elevada y continua bajo lengüeta/cordón.
    cubierta_arqueada('GARGANTA_TEXTIL_CONTINUA',[
        (.080,.030,.059,.022),(.052,.032,.064,.027),(.022,.033,.071,.032),
        (-.010,.033,.081,.035),(-.040,.032,.094,.037),(-.064,.030,.108,.035)],
        m['textil_cafe'],cols['COBERTURA_EXTERIOR'],24,.0017)

    # Panel de capellada industrial grande, con pocas piezas y tres refuerzos cosidos.
    capellada=[(.092,.047),(.073,.044),(.035,.050),(-.005,.061),(-.043,.077),
               (-.055,.091),(-.034,.099),(.005,.088),(.045,.071),(.083,.058)]
    for lado in (-1,1):
        panel_lateral('PANEL_CAPELLADA_INDUSTRIAL_'+str(lado),capellada,lado,ancho_upper,.0017,
                      m['cuero_cafe'],cols['COBERTURA_EXTERIOR'],.0013)
        curva('COSTURA_PERIMETRAL_CAPELLADA_'+str(lado),
              [(x,lado*(ancho_upper(x,z)+.0042),z+.001) for x,z in capellada],
              m['hilo_cafe'],cols['COSTURAS'],.00047,1,True)
        for i,(x,z0,z1) in enumerate([(.052,.054,.075),(.021,.058,.083),(-.010,.064,.090)]):
            y=lado*(ancho_upper(x,(z0+z1)/2)+.0044)
            curva(f'REFUERZO_VERTICAL_CAPELLADA_{lado}_{i}',[(x+.004,y,z0),(x,y,z1)],
                  m['hilo_cafe'],cols['COSTURAS'],.00055,1,False)

    # Envolvente café continua: cierra talón/caña por detrás, pero mantiene libre la boca superior.
    talon_u=[(-.057,-.035,.074,.116),(-.084,-.041,.064,.130),(-.116,-.041,.058,.136),
             (-.145,-.026,.054,.132),(-.153,0,.052,.126),(-.145,.026,.054,.132),
             (-.116,.041,.058,.136),(-.084,.041,.064,.130),(-.057,.035,.074,.116)]
    verts=[]
    for x,y,z0,z1 in talon_u:
        verts.extend([(x,y,z0),(x,y,z1)])
    faces=[]
    for i in range(len(talon_u)-1):
        a=i*2;faces.append((a,a+2,a+3,a+1))
    env=mesh_obj('COBERTURA_CAFE_TALON_CANA',verts,faces,m['cuero_cafe'],
                 cols['COBERTURA_EXTERIOR'],0,True)
    sol=env.modifiers.new('Espesor cuero talon','SOLIDIFY');sol.thickness=.0025;sol.offset=0
    bis=env.modifiers.new('Suavidad cuero talon','BEVEL');bis.width=.0014;bis.segments=3
    curva('COSTURA_SUPERIOR_COBERTURA_TALON',[(x,y,z1-.001) for x,y,z0,z1 in talon_u],
          m['hilo_cafe'],cols['COSTURAS'],.00050,1,False)
    curva('COSTURA_CENTRAL_COBERTURA_TALON',[(-.154,0,.054),(-.153,0,.125)],
          m['hilo_cafe'],cols['COSTURAS'],.00050,1,False)

    # Grandes paneles de cuarto, como las imágenes modelo: sin polígonos pequeños superpuestos.
    cuarto=[(-.137,.064),(-.124,.058),(-.087,.065),(-.055,.083),(-.055,.121),
            (-.078,.137),(-.112,.139),(-.139,.119)]
    for lado in (-1,1):
        panel_lateral('CUARTO_TEXTIL_INDUSTRIAL_'+str(lado),cuarto,lado,ancho_upper,.0022,
                      m['textil_cafe'],cols['COBERTURA_EXTERIOR'],.0012)
        curva('COSTURA_CUARTO_INDUSTRIAL_'+str(lado),[(x,lado*(ancho_upper(x,z)+.004),z+.001) for x,z in cuarto],
              m['hilo_cafe'],cols['COSTURAS'],.00045,1,True)

    # Contrafuerte negro envolvente, apoyado desde z=.038 sobre el borde superior de la suela.
    camino=[(-.082,-.043,.090),(-.116,-.043,.082),(-.143,-.027,.074),(-.153,0,.068),
            (-.143,.027,.074),(-.116,.043,.082),(-.082,.043,.090)]
    verts=[]
    for x,y,z1 in camino:
        z0=.038
        verts.extend([(x,y,z0),(x,y,z1)])
    faces=[]
    for i in range(len(camino)-1):
        a=i*2;faces.append((a,a+2,a+3,a+1))
    cf=mesh_obj('CONTRAFUERTE_ENVOLVENTE_ANCLADO',verts,faces,m['cuero_oscuro'],
                cols['COBERTURA_EXTERIOR'],0,True)
    sol=cf.modifiers.new('Espesor contrafuerte','SOLIDIFY');sol.thickness=.0030;sol.offset=0
    bis=cf.modifiers.new('Borde contrafuerte','BEVEL');bis.width=.0015;bis.segments=3
    curva('COSTURA_SUPERIOR_CONTRAFUERTE',[(x,y,z+.001) for x,y,z in camino],
          m['hilo_cafe'],cols['COSTURAS'],.00052,1,False)


# -----------------------------------------------------------------------------
# Lengüeta, ojales, ganchos y cordones
# -----------------------------------------------------------------------------

def crear_lengüeta_y_cordones(m,cols):
    # Lengüeta de espuma: sección elíptica, borde redondeado y espesor variable.
    lengua=[(.060,.064,.024,.0045),(.035,.074,.028,.0055),(.008,.088,.030,.0065),
            (-.020,.106,.032,.0070),(-.047,.129,.034,.0075),(-.069,.148,.033,.0070),
            (-.078,.158,.028,.0055)]
    lengueta_volumen('LENGUETA_ACOLCHADA_FLEXIBLE',lengua,m['cuero_oscuro'],cols['CORDONES'],28)
    curva('COSTURA_BORDE_LENGUETA',[(-.072,-.027,.164),(-.080,0,.174),(-.072,.027,.164)],
          m['hilo'],cols['COSTURAS'],.00055,1,False)
    # Tres líneas suaves de compresión sugieren almohadillas internas, no una paleta rígida.
    for i,(x,z,w) in enumerate([(.020,.095,.026),(-.018,.117,.029),(-.052,.140,.030)]):
        curva('CANAL_ACOLCHADO_LENGUETA_'+str(i),[(x,-w,z),(x-.003,0,z+.002),(x,w,z)],
              m['hilo'],cols['COSTURAS'],.00048,1,False)

    # Carrilleras estructurales con doble costura alrededor de toda la pieza.
    carrillera=[(.082,.064),(.060,.067),(.030,.076),(.000,.087),(-.030,.101),
                (-.052,.122),(-.043,.132),(-.015,.113),(.018,.099),(.050,.087),(.078,.076)]
    for lado in (-1,1):
        panel_lateral('CARRILLERA_ESTRUCTURAL_'+str(lado),carrillera,lado,lambda x,z:.033,
                      .0028,m['cuero_cafe'],cols['CORDONES'],.0011)
        for offset in (0,.0018):
            curva(f'COSTURA_CARRILLERA_{lado}_{offset}',[(x,lado*(.0365+offset),z+.001) for x,z in carrillera],
                  m['hilo'],cols['COSTURAS'],.00043,1,True)

    # Cinco ojales: parche hexagonal + aro metálico + hueco central real.
    puntos=[(.066,.075),(.040,.083),(.014,.092),(-.012,.103),(-.036,.116)]
    for lado in (-1,1):
        for i,(x,z) in enumerate(puntos):
            y=lado*.037
            cilindro(f'PARCHE_OJAL_{lado}_{i}',(x,y,z),.0055,.0022,m['cuero_oscuro'],cols['HERRAJES'],
                     rot=(math.pi/2,0,0),vertices=6)
            ojal_anular(f'ARO_OJAL_{lado}_{i}',(x,y+lado*.0017,z),m['metal'],cols['HERRAJES'],.0030,.00082)
            cilindro(f'ABERTURA_OJAL_{lado}_{i}',(x,y+lado*.0010,z),.0020,.0030,m['forro'],cols['HERRAJES'],
                     rot=(math.pi/2,0,0),vertices=28)
    hooks=[(-.055,.132),(-.068,.150)]
    for lado in (-1,1):
        for i,(x,z) in enumerate(hooks):
            y=lado*.035
            cilindro(f'BASE_GANCHO_{lado}_{i}',(x,y,z),.0048,.0020,m['cuero_oscuro'],cols['HERRAJES'],
                     rot=(math.pi/2,0,0),vertices=6)
            curva(f'GANCHO_RAPIDO_{lado}_{i}',[(x-.006,y+lado*.002,z+.006),(x,y+lado*.003,z),
                  (x+.007,y+lado*.002,z+.004)],m['metal'],cols['HERRAJES'],.0022,2)
            cilindro(f'REMACHE_AMARILLO_{lado}_{i}',(x,y+lado*.0035,z),.0027,.0018,m['amarillo'],cols['HERRAJES'],
                     rot=(math.pi/2,0,0),vertices=24)

    # Lazado clásico: una X limpia por intervalo; una rama pasa 2 mm sobre la otra.
    seq=puntos+hooks
    for i in range(len(seq)-1):
        x0,z0=seq[i];x1,z1=seq[i+1]
        izq=(x0,-.039,z0+.005);der=(x0,.039,z0+.005)
        izq_sig=(x1,-.037,z1+.005);der_sig=(x1,.037,z1+.005)
        curva(f'CORDON_X_INFERIOR_{i}',[izq,((x0+x1)/2,0,max(z0,z1)+.014),der_sig],
              m['cordon'],cols['CORDONES'],.00145,3)
        curva(f'CORDON_X_SUPERIOR_{i}',[der,((x0+x1)/2,0,max(z0,z1)+.016),izq_sig],
              m['cordon'],cols['CORDONES'],.00145,3)

    nudo=(-.071,0,.163)
    uv_esfera('NUDO_CORDON',nudo,(.0048,.0053,.0038),m['cordon'],cols['CORDONES'],22)
    curva('LAZO_IZQUIERDO',[nudo,(-.080,-.026,.171),(-.061,-.038,.162),nudo],
          m['cordon'],cols['CORDONES'],.0014,3,True)
    curva('LAZO_DERECHO',[nudo,(-.080,.026,.171),(-.061,.038,.162),nudo],
          m['cordon'],cols['CORDONES'],.0014,3,True)
    curva('CABO_IZQUIERDO',[nudo,(-.087,-.032,.145)],m['cordon'],cols['CORDONES'],.0014,3)
    curva('CABO_DERECHO',[nudo,(-.085,.032,.145)],m['cordon'],cols['CORDONES'],.0014,3)


def crear_costuras_y_marca(m,cols):
    # Costuras principales paralelas a los paneles, como lectura visual de las fotos.
    tray=[(-.126,.057),(-.092,.054),(-.052,.057),(-.010,.067),(.035,.072),(.075,.061)]
    for lado in (-1,1):
        for dz in (0,.003):
            curva(f'COSTURA_LATERAL_{lado}_{dz}',[(x,lado*(ancho_upper(x,z)+.004),z+dz) for x,z in tray],
                  m['hilo_cafe'],cols['COSTURAS'],.00048,1)
        curva(f'COSTURA_CANA_{lado}',[(-.145,lado*.032,.091),(-.118,lado*.033,.105),(-.080,lado*.031,.126)],
              m['hilo_cafe'],cols['COSTURAS'],.00048,1)
    # Marca KLEINER exterior (texto convertido en geometría al guardar).
    bpy.ops.object.text_add(location=(-.095,-.044,.093),rotation=(math.pi/2,0,0))
    t=bpy.context.object;t.name='LOGO_KLEINER_LATERAL';t.data.body='KLEINER';t.data.align_x='CENTER'
    t.data.size=.011;t.data.extrude=.00025;t.data.bevel_depth=.00015;t.data.materials.append(m['blanco'])
    mover_a_coleccion(t,cols['DETALLES'])


# -----------------------------------------------------------------------------
# Presentación y salida
# -----------------------------------------------------------------------------

def apuntar(obj,punto):
    obj.rotation_euler=(Vector(punto)-obj.location).to_track_quat('-Z','Y').to_euler()


def crear_estudio(m,cols):
    # Estudio sin plataforma. Luces/cámara ocultas en viewport para revisar el zapato limpio.
    for nombre,loc,energia,size in [('KEY',(.35,-.48,.48),120,1.8),('FILL',(-.35,.38,.30),55,1.5),('RIM',(-.25,-.15,.55),85,1.2)]:
        data=bpy.data.lights.new(nombre,'AREA');data.energy=energia;data.shape='DISK';data.size=size
        o=bpy.data.objects.new(nombre,data);cols['ESTUDIO'].objects.link(o);o.location=loc;apuntar(o,(0,0,.06));o.hide_set(True)
    cam_data=bpy.data.cameras.new('CAMERA_DATA');cam=bpy.data.objects.new('CAMERA',cam_data);cols['ESTUDIO'].objects.link(cam)
    cam.data.lens=62;cam.data.sensor_width=36;bpy.context.scene.camera=cam;cam.hide_set(True)
    return cam


def configurar_render():
    sc=bpy.context.scene
    sc.render.engine='BLENDER_EEVEE'
    sc.render.resolution_x=900;sc.render.resolution_y=700;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG';sc.render.film_transparent=False
    sc.render.image_settings.color_mode='RGBA'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.view_settings.exposure=-1.0
    sc.render.resolution_percentage=100
    sc.world.color=(.055,.060,.065)


def render_vistas(cam):
    sc=bpy.context.scene
    vistas={
      'KLEINER_vista_exterior.png':((.42,-.48,.245),(0,0,.068),65),
      'KLEINER_vista_frontal.png':((.48,0,.205),(.035,0,.070),68),
      'KLEINER_vista_posterior.png':((-.43,.04,.215),(-.075,0,.080),68),
      'KLEINER_vista_superior.png':((-.005,0,.52),(-.005,0,.070),62),
      'KLEINER_detalle_cordones.png':((.22,-.29,.33),(-.010,0,.105),74),
      'KLEINER_vista_suela.png':((0,-.04,-.48),(0,0,0),58),
    }
    for nombre,(loc,target,lens) in vistas.items():
        cam.location=loc;cam.data.lens=lens;apuntar(cam,target)
        sc.render.filepath=os.path.join(ROOT,nombre)
        bpy.ops.render.render(write_still=True)


def main():
    limpiar_escena();m=crear_materiales()
    nombres=['SUELA','HUELLA','EMPEINE','COBERTURA_EXTERIOR','PANELES','CANA','FORRO','CORDONES','HERRAJES','COSTURAS','DETALLES','ESTUDIO']
    cols={n:coleccion(n) for n in nombres}
    crear_suela(m,cols)
    crear_cuerpo(m,cols)
    crear_cobertura_exterior(m,cols)
    crear_lengüeta_y_cordones(m,cols)
    crear_costuras_y_marca(m,cols)
    cam=crear_estudio(m,cols)
    configurar_render()
    bpy.context.scene['MODELO']='KLEINER dielectrico de cana alta basado en fotografias'
    bpy.context.scene['ESCALA_REFERENCIA']='Longitud exterior aproximada 0.31 m'
    bpy.context.scene['AUTOR_SCRIPT']='OpenAI Codex para el usuario'
    bpy.context.scene['REVISION']='Final: cobertura industrial continua y talon cafe cerrado'
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    render_vistas(cam)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print('KLEINER COMPLETO:',BLEND_PATH)


if __name__=='__main__':
    main()
